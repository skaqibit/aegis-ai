"""Local engineering checks for a prepared Windows checkout. No installs or builds."""
from __future__ import annotations

import argparse
from collections.abc import Callable
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

import diagnose
from launcher import hosting

# Reviewed identities in docs/V2_FOUNDATION.md. Never resolve a moving branch as the release.
TAG = "a2dc36793544277f0db7faa16bf2e8cc38490e37"
RELEASE = "dfb3c2f78db97755bac1d96d6a886108b061c206"
FIXTURES = """
tests/test_synthetic_actions.py tests/test_synthetic_approval.py
tests/test_synthetic_context.py tests/test_synthetic_permissions.py
tests/test_synthetic_inspection.py tests/test_synthetic_context_compatibility.py
tests/test_input_contract.py tests/test_synthetic_policy_consistency.py
tests/test_synthetic_action_compatibility.py
""".split()
# M08 imports, fixed detector and intercepted SDK calls. No private files.
SECURITY = """
tests/test_firewall_output_guard.py tests/test_sessions.py tests/test_auth.py
tests/test_backend.py::test_lifespan_docs_and_security
tests/test_pairing.py::test_http_origin_identity_and_manual_flow
tests/test_generation.py::test_gate tests/test_generation.py::test_configuration
tests/test_generation.py::test_release tests/test_generation.py::test_failure
tests/test_generation.py::test_withhold
tests/test_generation.py::test_credential_and_marker_screening
tests/test_generation.py::test_session_generation_consent_and_screening
tests/test_generation.py::test_sdk_offline
tests/test_generation.py::test_revoked_during_inspection_never_dispatched
tests/test_generation.py::test_revocation_during_mock_sdk_call
tests/test_buffered_output.py tests/test_session_reporting.py
""".split()
# Retain the original private checks and their file-presence prerequisites.
LOCAL = """
tests/test_event_history.py
tests/test_backend.py::test_unicode_body_at_default_byte_limit
tests/test_backend.py::test_retention_paging_and_isolation
tests/test_backend.py::test_detector_errors_and_recovery
tests/test_backend.py::test_storage_failure_and_unexpected_error
tests/test_backend.py::test_overload_and_release
""".split()
BROWSER = [f"e2e/{name}.test.mjs" for name in ("laboratory", "coverage", "history", "input", "readiness")]


def require(condition: bool) -> None:
    if not condition:
        raise ValueError


def command(*args: str, cwd: Path = ROOT) -> bytes:
    """Fixed commands only. Keep failure output and inherited app settings out of reports."""
    keys = ("SystemRoot", "PATH", "TEMP", "TMP", "COMSPEC", "PATHEXT", "ProgramFiles",
            "ProgramFiles(x86)", "LOCALAPPDATA", "APPDATA", "USERPROFILE")
    env = {key: os.environ[key] for key in keys if key in os.environ}
    env.update(PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", GIT_NO_LAZY_FETCH="1",
               NPM_CONFIG_USERCONFIG=os.devnull, NPM_CONFIG_UPDATE_NOTIFIER="false")
    child = subprocess.run(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                           capture_output=True, check=True, timeout=180)
    if child.stderr:
        print("NOTICE child wrote to stderr (details suppressed)")
    return child.stdout


def check_ref(root: Path, ref: str, expected: str) -> None:
    try:
        value = command("git.exe", "--no-replace-objects", "rev-parse", "--verify", "--quiet", ref, cwd=root)
    except subprocess.CalledProcessError as error:
        if error.returncode == 1:
            raise FileNotFoundError from None
        raise
    require(value.decode().strip() == expected)


def release(root: Path) -> str:
    check_ref(root, "refs/tags/v1.0.0", TAG)
    check_ref(root, "refs/tags/v1.0.0^{commit}", RELEASE)
    # Compare exact bytes including line endings. The serving pins alone normalize CRLF.
    for name in ("benchmarks/dataset_report.json", "benchmarks/training_report.json",
                 "benchmarks/evaluation_report.json", "benchmarks/firewall_evaluation_report.json",
                 "models/model_metadata.json", "models/comparison_metadata.json"):
        blob = command("git.exe", "--no-replace-objects", "cat-file", "blob", RELEASE + ":" + name, cwd=root)
        require(hosting.read_local(root / name, 262144) == blob)
    hosting.model_reference(root, report_pin=diagnose.TRAINING_SHA256)
    return "v1.0.0 tag, four reports and both metadata files"


def research(root: Path) -> str:
    plan = json.loads(hosting.read_local(root / "configs/m19_training_plan.json", 65536))
    require(plan["authorized"] is False and plan["evaluation"]["independent_access"] is False)
    return "M19-P NO-GO | training FALSE | independent access FALSE"


def check_pair(path: Path, backup: Path, size: int, digest: str) -> None:
    for file in (path, backup):
        require(hosting.verify_artifact(file, size, digest))
    require(not path.samefile(backup))


def recovery(root: Path) -> str:
    check_ref(root, "refs/heads/main", RELEASE)
    raw = hosting.read_local(root / "benchmarks/training_report.json", 262144)
    require(sha256(raw).hexdigest() == diagnose.TRAINING_SHA256)
    training = json.loads(raw)
    for role, name in (("selected", hosting.ARTIFACT), ("comparison", "models/comparison.joblib")):
        meta = training[role]
        require(meta["artifact"] == name)
        backup = root / "models/backups/v1.0.0" / RELEASE[:7] / Path(name).name
        check_pair(root / name, backup, meta["artifact_bytes"], meta["artifact_sha256"])
    return "main, both V1 binaries and separate recovery copies"


def python_environment(root: Path) -> str:
    require(sys.platform == "win32" and sys.version_info[:3] == hosting.PYTHON)
    diagnose.interpreter(root)
    for name, include in (("m03", "m02"), ("m06", "m03")):
        manifest = hosting.read_local(root / f"requirements-{name}.txt", 16384)
        require(manifest.splitlines()[0] == f"-r requirements-{include}.txt".encode())
    pins = diagnose.dependencies(root)
    if pins.status != "PASS":
        if pins.explanation.startswith("Required package or pinned version missing"):
            raise FileNotFoundError
        raise ValueError
    return pins.explanation


def sdk(root: Path) -> str:
    from importlib.metadata import distributions

    site = root / ".venv/Lib/site-packages"
    versions = {d.name.lower().replace("-", "_"): d.version for d in distributions(path=[str(site)])}
    lines = hosting.read_local(root / "requirements-m08.txt", 16384).decode().splitlines()
    require(lines[0] == "-r requirements-m06.txt" and len(lines) > 1)
    for line in lines[1:]:
        package, version = line.split("==")
        key = package.lower().replace("-", "_")
        if key not in versions:
            raise FileNotFoundError
        require(versions[key] == version)
    return "M08 package versions for offline mocks"


def frontend(root: Path) -> str:
    folder = root / "frontend"
    package = json.loads(hosting.read_local(folder / "package.json", 65536))
    lock = json.loads(hosting.read_local(folder / "package-lock.json", 2_000_000))["packages"]
    for key in ("name", "version", "dependencies", "devDependencies"):
        require(package[key] == lock[""][key])
    direct = package["dependencies"] | package["devDependencies"]
    for name, version in direct.items():
        require(re.fullmatch(r"(?:@[\w.-]+/)?[\w.-]+", name) is not None)
        path = "node_modules/" + name
        installed = json.loads(hosting.read_local(folder / path / "package.json", 262144))
        require(version == lock[path]["version"] == installed["version"])
    node = command("node.exe", "--version").decode().strip()
    npm = command("npm.cmd", "--offline", "--version").decode().strip()
    require(re.fullmatch(r"v\d+\.\d+\.\d+", node) is not None)
    require(re.fullmatch(r"\d+\.\d+\.\d+", npm) is not None)
    return f"Node {node}, npm {npm}, {len(direct)} direct pins"


def assets(root: Path) -> str:
    verified = hosting.verified_assets(root)
    dist = root / "frontend/dist"
    actual = {"/" + p.relative_to(dist).as_posix() for p in dist.rglob("*") if p.is_file()}
    require(actual == verified.keys())
    return f"{len(verified)} launcher assets"


def selection(private: bool, security: bool = False) -> list[str]:
    paths = [] if security and not private else FIXTURES.copy()
    if private or security:
        paths.extend(SECURITY)
    if private:
        paths.extend(LOCAL)
    return [*paths, "tests/test_verify_local.py"]


def regressions(private: bool, security: bool = False) -> int:
    """Child process only. Preserve the M26-R patch before Pytest collection."""
    from unittest.mock import patch
    import pytest
    from backend.app.core.firewall import engine, Status
    from backend.app.core.firewall.schemas import MLDetectionResult

    class FixedDetector:
        ready = True

        def detect(self, text: str) -> MLDetectionResult:
            return MLDetectionResult(Status.AVAILABLE, 0, 0.1, 1)

    paths = selection(private, security)
    # Pytest owns only a fresh child of this run's temporary directory.
    with (TemporaryDirectory() as temp, patch.object(engine, "FrozenDetector", FixedDetector),
          patch("joblib.load", side_effect=AssertionError("Deserialization forbidden")) as load):
        result = pytest.main(["-p", "no:cacheprovider", "--tb=no", "-q",
                              "--basetemp", str(Path(temp) / "cases"), *paths])
        load.assert_not_called()
        return result


def python_tests(private: bool, security: bool = False) -> str:
    runner = f"from scripts.verify_local import regressions; raise SystemExit(regressions({private}, {security}))"
    output = command(sys.executable, "-B", "-c", runner)
    summary = output.decode(errors="replace").splitlines()[-1]
    match = re.fullmatch(r"(\d+) passed in [\d.]+s", summary)
    floor = 401 if private else 91 if security else 304
    require(match is not None and int(match[1]) >= floor)
    return summary


def npm(*args: str) -> bytes:
    return command("npm.cmd", "--offline", "--ignore-scripts", "--silent", "--prefix", "frontend", *args)


def vitest() -> str:
    output = npm("test", "--", "--no-cache", "--no-fsModuleCache", "--reporter=tap-flat")
    plans = re.findall(rb"^1\.\.(\d+)\r?$", output, re.M)
    count = len(re.findall(rb"^ok \d+ - ", output, re.M))
    require(plans == [str(count).encode()] and count >= 78)
    require(not re.search(rb" # (SKIP|TODO)\r?$", output, re.M))
    return f"{count} passed"


def browser() -> str:
    if not any((Path(os.environ[key]) / "Google/Chrome/Application/chrome.exe").is_file()
               for key in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA") if key in os.environ):
        raise FileNotFoundError
    output = command("node.exe", "--test", "--test-reporter=tap", *BROWSER, cwd=ROOT / "frontend")
    counts = dict(re.findall(rb"^# (tests|pass|skipped|todo) (\d+)\r?$", output, re.M))
    expected = str(len(BROWSER)).encode()
    require(counts == {b"tests": expected, b"pass": expected, b"skipped": b"0", b"todo": b"0"})
    return f"{len(BROWSER)} mocked workflows passed"


class Verification:
    def __init__(self) -> None:
        self.exit_code = 0

    def check(self, name: str, action: Callable[[], str | bytes], *,
              selected: bool = True, ready: bool = True) -> bool:
        if not selected:
            print(f"NOT_RUN {name} (optional)")
            return False
        if not ready:
            print(f"NOT_RUN {name} (blocked)")
            self.exit_code = self.exit_code or 2
            return False
        start = monotonic()
        try:
            detail = action()
            status = "PASS"
        except FileNotFoundError:
            status, detail = "MISSING", "prerequisite absent"
            self.exit_code = self.exit_code or 2
        except subprocess.CalledProcessError as error:
            status, detail = "FAIL", f"child exit {error.returncode}"
            if name == "Pytest":
                counts = re.findall(rb"\d+ (?:passed|failed|skipped|errors?|warnings?)\b", error.stdout or b"")
                if counts:
                    detail += " | " + b", ".join(counts).decode()
            self.exit_code = 1
        except subprocess.TimeoutExpired:
            status, detail = "FAIL", "timeout"
            self.exit_code = 1
        except Exception:
            status, detail = "FAIL", "invalid or unverifiable"
            self.exit_code = 1
        message = f" - {detail}" if isinstance(detail, str) and detail else ""
        print(f"{status} {name} ({monotonic() - start:.2f}s){message}", flush=True)
        return status == "PASS"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--private", action="store_true", help="verify recovery files and include security and private fixtures")
    mode.add_argument("--security", action="store_true", help="focus Pytest on offline M08 security fixtures")
    parser.add_argument("--browser", action="store_true", help="run five mocked Chrome workflows on loopback previews")
    args = parser.parse_args()
    run = Verification()
    gates = run.check("research plan", lambda: research(ROOT))
    evidence = run.check("V1 provenance", lambda: release(ROOT))
    runtime = run.check("Python", lambda: python_environment(ROOT))
    ui = run.check("frontend dependencies", lambda: frontend(ROOT))
    build = run.check("production assets", lambda: assets(ROOT))
    copies = run.check("private recovery", lambda: recovery(ROOT), selected=args.private, ready=evidence)
    mocks = run.check("mock SDK", lambda: sdk(ROOT), selected=args.private or args.security, ready=runtime)
    run.check("Pytest", lambda: python_tests(args.private, args.security),
              ready=gates and runtime and evidence and (not args.private or copies)
              and (not (args.private or args.security) or mocks))
    run.check("TypeScript", lambda: npm("run", "typecheck"), ready=ui)
    run.check("ESLint", lambda: npm("run", "lint", "--", "--max-warnings=0"), ready=ui)
    run.check("Vitest", vitest, ready=ui and evidence)
    run.check("Playwright", browser, selected=args.browser, ready=ui and runtime and evidence and build)
    print("Verification incomplete" if run.exit_code else "Selected local checks passed")
    return run.exit_code


if __name__ == "__main__":
    sys.exit(main())
