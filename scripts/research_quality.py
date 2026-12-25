"""Isolated entry point for offline quality work. Run from the primary root with -IBS."""
import argparse
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
from datetime import datetime, timezone

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import research_env as env, research_gpu as gpu
from scripts.research_env import require
from scripts.research_batches import CANDIDATE

RUNS = env.PRIVATE / "runs"
ID = r"(?:expansion|triage|review|agreement|overlap|subset|sparse|windows)-\d{8}T\d{6}Z-[a-f0-9]{12}"
APP = env.ROOT / ".venv/Scripts/python.exe"


def create(action: str) -> Path:
    name = action + datetime.now(timezone.utc).strftime("-%Y%m%dT%H%M%SZ-") + secrets.token_hex(6)
    require(re.fullmatch(ID, name) and RUNS.resolve() == RUNS and RUNS.is_dir(), "Run identity")
    folder = RUNS / name
    folder.mkdir()
    return folder


def encoded(item) -> bytes:
    return (json.dumps(item, ensure_ascii=True, sort_keys=True, allow_nan=False) + "\n").encode()


def write(path: Path, payload: bytes) -> str:
    require(path.resolve() == path and path.is_relative_to(RUNS), "Run path")
    with path.open("xb") as stream:
        stream.write(payload)
    return hashlib.sha256(payload).hexdigest()


def reference(ref: str, action: str) -> tuple[Path, dict]:
    require(re.fullmatch(ID + ":[a-f0-9]{64}", ref) and ref.startswith(action+"-"), "Reference")
    name, digest = ref.split(":")
    root = RUNS / name
    file = root / "manifest.json"
    marker = root / "COMPLETE"
    require(root.resolve() == root and file.resolve() == file and marker.resolve() == marker
            and marker.read_bytes() == (digest + "\n").encode() and env.sha(file) == digest, "Manifest")
    report = json.loads(file.read_bytes())
    require(report["candidate"] == CANDIDATE and report["action"] == action, "Stale input")
    return root, report["result"]


def dispatch(action, refs, commit):
    require(Path.cwd() == env.LAB and sys.flags.isolated and sys.dont_write_bytecode
            and Path(sys.executable) == (APP if action == "sparse" else env.PY)
            and os.environ.get("HF_HUB_OFFLINE") == "1" and os.environ.get("CUDA_VISIBLE_DEVICES") == "-1",
            "Unexpected worker")
    logging.disable(logging.CRITICAL)
    sys.addaudithook(gpu.deny_remote)
    root = create(action)
    if action in ("review", "agreement"):
        from scripts import research_review as module
    elif action == "expansion":
        from scripts import research_expansion as module
    elif action == "triage":
        from scripts import research_triage as module
    elif action == "overlap":
        from scripts import research_overlap as module
    elif action == "subset":
        from scripts import research_subset as module
    elif action == "sparse":
        from scripts import research_sparse as module
    else:
        from scripts import research_windows as module
    result = module.execute(root, refs)
    report = dict(action=action, candidate=CANDIDATE, revision=commit, result=result,
                  python=sys.version.split()[0], inputs=refs, lock=env.sha(env.LOCK),
                  scripts={p.name: env.sha(p) for p in sorted((env.ROOT / "scripts").glob("research_*.py"))})
    digest = write(root / "manifest.json", encoded(report))
    write(root / "COMPLETE", (digest + "\n").encode())
    print("Verified", root.name + ":" + digest, flush=True)


def main():
    if sys.argv[1:2] == ["--worker"]:
        dispatch(sys.argv[3], sys.argv[4:], sys.argv[2])
        return
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["expansion", "triage", "review", "agreement", "overlap", "subset", "sparse", "windows"])
    parser.add_argument("refs", nargs="*")
    args = parser.parse_args()
    require(len(args.refs) == int(args.action in ("agreement", "subset", "sparse")), "Reference count")
    env.check_workspace()
    names = env.inventory(env.LOCK)
    found = {env.canonical(d.metadata["Name"]): d.version for d in
             env.metadata.distributions(path=[str(env.VENV / "Lib/site-packages")])}
    require(found == {n: v[0] for n, v in names.items()} | {"pip": "25.0.1"}, "Environment drift")
    child = env.isolated()
    child.update(CUDA_VISIBLE_DEVICES="-1", OPENBLAS_NUM_THREADS="1", NUMEXPR_NUM_THREADS="1")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    exe = APP if args.action == "sparse" else env.PY
    try:
        subprocess.run([exe, "-IB", Path(__file__).resolve(), "--worker", head, *sys.argv[1:]],
                       cwd=env.LAB, env=child, timeout=600, check=True)
    finally:
        env.check_application()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        raise SystemExit(f"Stopped {type(exc).__name__} at {Path(tb.tb_frame.f_code.co_filename).name}:{tb.tb_lineno}") from None
