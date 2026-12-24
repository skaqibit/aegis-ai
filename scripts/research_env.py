"""Run from the primary checkout with its Python -IBS. All mutable state is private."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from email.parser import BytesParser
from importlib import metadata
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import unquote, urlsplit
import zipfile

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from scripts.research_wheels import GIB, TORCH_HASH, TORCH_URL, fetch, sha

REV = "5c88a683eba7d54ebbc8b908a1446fb3254b8057"
LAB = ROOT.with_name("AEGIS-AI-research")
VENV = LAB / ".venv-train"
PY = VENV / "Scripts/python.exe"
PRIVATE = LAB / ".research"
WHEELS = PRIVATE / "wheelhouse"
LOCK = ROOT / "requirements-m17.lock"
PINS = {"torch": "2.16.0+cu132", "transformers": "5.27.1", "numpy": "2.5.5",
        "safetensors": "0.8.0", "tokenizers": "0.23.3", "huggingface-hub": "2.8.0"}
BASE_SHA = "4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a"
APP_SHA = "6c1746eaf2436c4c3d675c1abab94a9ba08f2c7415882946524c6cda37f7d9a5"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_application():
    packages = sorted(canonical(d.metadata["Name"]) + "==" + d.version for d in
                      metadata.distributions(path=[str(ROOT / ".venv/Lib/site-packages")]))
    require(hashlib.sha256("\n".join(packages).encode()).hexdigest() == APP_SHA,
            "Application environment changed")
    baseline = subprocess.check_output(["git", "show", REV + ":docs/V2_FOUNDATION.md"], text=True,
                                       encoding="utf8")
    entries = re.findall(r"\| `((?:models/\w+\.joblib|benchmarks/\w+_report\.json))` \| "
                         r"(\d+) \| `([a-f0-9]{64})`", baseline)
    require(len(entries) == 6, "Bad release inventory")
    for name, size, digest in entries:
        path = ROOT / name
        require(path.stat().st_size == int(size) and sha(path) == digest, "Frozen file mismatch")
    print("PASS application inventory and six release artifacts", flush=True)


def check_workspace():
    require(Path.cwd() == ROOT and ROOT.name == "AEGIS-AI", "Run from primary AEGIS-AI")
    require(sys.version_info[:3] == (3, 12, 10) and sys.platform == 'win32'
            and Path(sys.executable) == ROOT / ".venv/Scripts/python.exe"
            and sha(Path(sys._base_executable)) == BASE_SHA, "Unexpected bootstrap interpreter")
    for path in (LAB, PRIVATE, VENV, PY, WHEELS, LOCK, *(PRIVATE / name for name in
                 ('profile', 'tmp', 'hf', 'runs', 'torch', 'cuda', 'inductor', 'resolved.json'))):
        require(path.resolve() == path, "Refuse redirected workspace")
    def git(path, *args):
        return subprocess.check_output(["git", "--no-optional-locks", "-C", str(path), *args],
                                       text=True).strip()
    require(git(ROOT, "branch", "--show-current") == "develop/v2.0", "Wrong development branch")
    require(Path(git(LAB, "rev-parse", "--show-toplevel")) == LAB
            and git(LAB, "rev-parse", "HEAD") == REV and not git(LAB, "branch", "--show-current")
            and not git(LAB, "status", "--porcelain"), "Expected clean detached research checkout")
    require(shutil.disk_usage(LAB).free > 30 * GIB, "Keep 30 GiB free before setup")
    check_application()


def isolated():
    profile = str(PRIVATE / "profile")
    tmp = str(PRIVATE / "tmp")
    # On this Windows driver NVML needs PROGRAMFILES even for a read-only query.
    env = {k: v for k, v in os.environ.items() if k.upper() in
           {"SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "PROCESSOR_ARCHITECTURE", "PROGRAMFILES"}}
    env.update(PATH=str(Path(env["SYSTEMROOT"]) / "System32"), TEMP=tmp, TMP=tmp,
               USERPROFILE=profile, HOME=profile, APPDATA=profile, LOCALAPPDATA=profile,
               PIP_CONFIG_FILE=os.devnull, HF_HOME=str(PRIVATE / "hf"), HF_HUB_OFFLINE="1",
               HF_HUB_DISABLE_IMPLICIT_TOKEN="1", HF_HUB_DISABLE_TELEMETRY="1",
               HF_HUB_DISABLE_UPDATE_CHECK="1", DO_NOT_TRACK="1", TOKENIZERS_PARALLELISM="false",
               USE_HUB_KERNELS="0", HF_HUB_DISABLE_XET="1",
               TORCH_HOME=str(PRIVATE / "torch"), CUDA_CACHE_PATH=str(PRIVATE / "cuda"),
               TORCHINDUCTOR_CACHE_DIR=str(PRIVATE / "inductor"), CUBLAS_WORKSPACE_CONFIG=":4096:8",
               OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    return env


def run(*args, interpreter=PY, timeout=600):
    subprocess.run([interpreter, "-IB", *args], check=True, cwd=LAB, env=isolated(), timeout=timeout)


def pip(*args):
    run("-m", "pip", "--isolated", "--no-input", "--disable-pip-version-check", "--no-cache-dir",
        *args, timeout=1800)


def create():
    require(not VENV.exists() and not PRIVATE.exists(), "Do not overwrite a workspace")
    PRIVATE.mkdir()
    for name in ('tmp', 'profile', 'hf', 'runs', 'wheelhouse'):
        (PRIVATE / name).mkdir()
    run("-m", "venv", VENV, interpreter=Path(sys._base_executable))


def verify_python():
    require(PY.is_file() and 'include-system-site-packages = false' in
            (VENV / 'pyvenv.cfg').read_text().lower(), "Need an isolated training venv")
    run("-c", "import sys, sysconfig, pathlib,hashlib,importlib.metadata as md; "
        f"assert hashlib.sha256(pathlib.Path(sys._base_executable).read_bytes()).hexdigest()=={BASE_SHA!r}; "
        "assert md.version('pip')=='25.0.1' and sys.version_info[:3]==(3,12,10) and "
        "sysconfig.get_platform()=='win-amd64' and pathlib.Path(sys.prefix)==pathlib.Path.cwd()/'.venv-train'"
        " and sys.prefix != sys.base_prefix; print(sys.version,sys.prefix)", timeout=30)
    pip("--version")


def canonical(name):
    return re.sub('[-_.]+', '-', name).lower()


def verify_closure(rows):
    """Have pip resolve only the six roots, then compare its whole dependency graph."""
    report = PRIVATE / "resolved.json"
    if not report.exists():
        pip("install", "--dry-run", "--ignore-installed", "--report", report, "--only-binary=:all:",
            "--no-index", "--find-links", WHEELS, *(f"{k}=={v}" for k, v in PINS.items()))
    found = {}
    for item in json.loads(report.read_bytes())["install"]:
        data = item["metadata"]
        name = canonical(data["name"])
        info = item["download_info"]
        version, url, digest = rows[name]
        path = WHEELS / unquote(urlsplit(url).path.split('/')[-1])
        require(not item.get("is_yanked") and name not in found and not item["is_direct"]
                and data["version"] == version and unquote(info["url"]) == unquote(path.as_uri())
                and info["archive_info"]["hashes"]["sha256"] == digest, "Dependency mismatch")
        found[name] = version
    require(found.keys() == rows.keys(), "Lock does not match complete dependency closure")
    print("Verified complete offline resolution:", len(found), flush=True)


def inventory(lock):
    urls = []
    rows = {}
    lines = lock.read_text(encoding="ascii").splitlines()
    require(lines[0].startswith("# "), "Missing lock header")
    for line in lines[1:]:
        if line.startswith("# https://") and not urls:
            urls.append(line[2:])
            continue
        match = re.fullmatch(r'([a-z0-9-]+)==([\w.+-]+) --hash=sha256:([a-f0-9]{64})', line)
        require(match and urls, "Malformed lock")
        name, version, digest = match.groups()
        url = urls.pop()
        require(name not in rows and re.fullmatch(r'https://(?:files\.pythonhosted\.org/packages/|'
                r'download-r2\.pytorch\.org/whl/cu132/)[a-zA-Z0-9%._/+-]+\.whl',url), "Invalid origin")
        fname = unquote(urlsplit(url).path.split('/')[-1])
        require(canonical(fname.split('-')[0]) == name and fname.split('-')[1] == version,
                "Wheel identity mismatch")
        if name == 'torch':
            require((url, digest) == (TORCH_URL, TORCH_HASH), "Wrong CUDA variant")
        else:
            require(urlsplit(url).netloc == "files.pythonhosted.org", "Wrong index")
        rows[name] = (version,url,digest)
    require(not urls and all(rows[name][0]==v for name,v in PINS.items()), "Wrong lock")
    return rows


def acquire(dependencies_only=False):
    rows = inventory(LOCK)
    with ThreadPoolExecutor(max_workers=5) as pool:
        jobs = [pool.submit(fetch, WHEELS, url, digest) for name,(_,url,digest) in rows.items()
                if name != "torch" or not dependencies_only]
        for job in jobs:
            job.result()


def verify_wheels():
    rows = inventory(LOCK)
    files = {unquote(urlsplit(url).path.split('/')[-1]):digest for _,url,digest in rows.values()}
    require({p.name for p in WHEELS.iterdir()} == set(files), "Wheelhouse inventory mismatch")
    for name,digest in files.items():
        path = WHEELS / name
        require(path.resolve() == path and sha(path) == digest, "Wheel hash mismatch")
        with zipfile.ZipFile(path) as archive:
            # Only the root distribution describes this wheel. Setuptools
            # also ships nested metadata for its vendored libraries.
            [member] = [n for n in archive.namelist() if n.count("/") == 1
                        and n.endswith(".dist-info/METADATA")]
            info = BytesParser().parsebytes(archive.read(member))
            require(canonical(info['Name']) == canonical(name.split('-')[0])
                    and info['Version'] == name.split('-')[1], "Package metadata mismatch")
            require(all('@' not in dep for dep in info.get_all('Requires-Dist', [])),
                    "Refuse direct dependency URLs")
    verify_closure(rows)
    return rows


def install():
    rows = verify_wheels()
    pip("install", "--no-index", "--find-links", WHEELS, "--only-binary=:all:", "--require-hashes",
        "--no-compile", "-r", LOCK)
    pip("check")
    expected = {name:row[0] for name,row in rows.items()} | {"pip":"25.0.1"}
    run("-c", "import importlib.metadata as md,re; "
        "found={re.sub('[-_.]+','-',d.metadata['Name']).lower():d.version for d in md.distributions()}; "
        f"assert found=={expected!r}; "
        "import torch,transformers,numpy,tokenizers,safetensors,huggingface_hub; "
        "from transformers import BertForSequenceClassification,DistilBertForSequenceClassification; "
        "print('Imports OK',torch.__version__,torch.version.cuda,transformers.__version__)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['create','resolve','fetch','fetch-deps','install','gpu'])
    action = parser.parse_args().action
    check_workspace()
    if action == 'create':
        create()
    verify_python()
    if action == 'resolve':
        verify_wheels()
    elif action in ('fetch','fetch-deps'):
        acquire(action == 'fetch-deps')
    elif action == 'install':
        install()
    elif action == 'gpu':
        revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
        status = subprocess.check_output(['git', '--no-optional-locks', 'status', '--porcelain'])
        run(ROOT / "scripts/research_gpu.py", revision, "dirty" if status else "clean", timeout=240)
    check_application()


if __name__ == '__main__':
    main()
