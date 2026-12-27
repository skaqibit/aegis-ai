"""Read-only Windows launcher preflight. Run from the checkout with Python -IBS."""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import re
import stat
import sys
from typing import Callable, Literal

ROOT = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

# Published V1 training report (docs/V2_FOUNDATION.md, normalized as in services.metrics).
# This binds the complete selected metadata even when both local JSON files agree.
TRAINING_SHA256 = "feec6d872d208fdbfef1e389c985e5b14abad61036c0a2bc3f1f107422c93c34"
RESTORE = "Stop and follow docs/V2_FOUNDATION.md with an authorized V1 archive. Never repin."
SETUP = "Check the trusted checkout and .venv setup in README.md."
STORAGE = "Check private local profile access and free space. Preserve the database."
BUILD = "Verify the matching trusted build and launcher/assets.json. Never repin a mismatch."
PINS = "Check the prepared .venv against requirements-m06.txt and its includes."
OPTION = "Use start --offline or review optional Gemini setup privately."

# Only these public distribution names may appear in diagnostics. Versions stay in the manifests.
PACKAGES = (
    "colorama iniconfig packaging pluggy Pygments pytest cloudpickle joblib narwhals numpy "
    "scikit-learn scipy threadpoolctl annotated-doc annotated-types anyio certifi click fastapi "
    "h11 httpcore httpx idna Jinja2 MarkupSafe opentelemetry-api pydantic pydantic_core PyYAML "
    "SQLAlchemy starlette swagger-ui-py typing-inspection typing_extensions uvicorn"
).split()

SOURCES = {
    "": "aegis",
    "launcher": "__init__ approval control hosting runtime vault",
    "backend/app": "schemas",
    "backend/app/api": "application auth pairing transport",
    "backend/app/core": "auth_models config",
    "backend/app/core/firewall": "__init__ engine events ml_detector normalization output_guard policy rules schemas",
    "backend/app/repositories": "events",
    "backend/app/services": "gemini generation metrics pairing scanner sessions",
    "ml/inference": "predictor",
    "ml/evaluation": "models",
    "ml/training": "candidates config data_loader features metrics",
    "ml/data_processing": "source validation",
}

Status = Literal["PASS", "WARNING", "FAIL", "UNKNOWN", "NOT_REQUIRED"]
Category = Literal["runtime", "development", "optional"]


@dataclass(frozen=True)
class Check:
    id: str
    category: Category
    status: Status
    explanation: str
    recovery: str = ""


def outcome(checks: list[Check]) -> tuple[str, int]:
    required = [c for c in checks if c.category == "runtime"]
    if not required or any(c.status != "PASS" for c in required):
        return "UNUSABLE", 2
    if any(c.status not in ("PASS", "NOT_REQUIRED") for c in checks):
        return "DEGRADED", 1
    return "HEALTHY", 0


def probe(name: str, test: Callable[[], str], recovery: str, *,
          missing: str, invalid: str, category: Category = "runtime") -> Check:
    """Never expose exception details, filesystem names or parsed input."""
    try:
        return Check(name, category, "PASS", test())
    except FileNotFoundError:
        message = missing
    except (ValueError, TypeError, KeyError, RecursionError, PermissionError, NotADirectoryError):
        message = invalid
    except Exception:
        return Check(name, category, "UNKNOWN", "Could not verify this prerequisite.", recovery)
    return Check(name, category, "FAIL" if category == "runtime" else "WARNING", message, recovery)


def interpreter(root: Path) -> str:
    from launcher.hosting import INTERPRETER, local_stat, read_local

    exe = root / INTERPRETER
    cfg = read_local(root / ".venv/pyvenv.cfg", 16384)
    if (not stat.S_ISREG(local_stat(exe).st_mode) or Path(sys.executable).absolute() != exe
            or exe.resolve() != exe or not re.search(rb"^home[ \t]*=[ \t]*\S", cfg, re.M | re.I)):
        raise ValueError
    return "Running the checkout's .venv interpreter."


def sources(root: Path) -> str:
    from launcher.hosting import local_stat

    for folder, modules in SOURCES.items():
        for module in modules.split():
            path = root / folder / (module + ".py")
            info = local_stat(path)
            if not stat.S_ISREG(info.st_mode) or not info.st_size or not os.access(path, os.R_OK):
                raise ValueError
    return "Launcher, API and detector source files present."


def package_entry(site: Path, package: str) -> Path:
    name = package.lower().replace("-", "_")
    if name in ("threadpoolctl", "typing_extensions"):
        return site / (name + ".py")
    modules = {"scikit_learn": "sklearn", "pyyaml": "yaml", "swagger_ui_py": "swagger_ui",
               "opentelemetry_api": "opentelemetry/trace"}
    return site / modules.get(name, name) / "__init__.py"


def dependencies(root: Path) -> Check:
    from launcher.hosting import local_stat, read_local, runtime_pins

    site = root / ".venv/Lib/site-packages"
    try:
        pins = runtime_pins(root)
        if pins.keys() != set(PACKAGES):
            raise ValueError
    except (OSError, ValueError):
        return Check("dependencies", "runtime", "FAIL", "Required pin manifests missing or invalid.", PINS)

    def verify(package: str) -> str:
        name = package.lower().replace("-", "_")
        # Inspect the pinned wheel's headers, never import packages or execute .pth files.
        version = pins[package]
        path = site / f"{name}-{version}.dist-info/METADATA"
        headers = read_local(path, 512 * 1024).replace(b"\r\n", b"\n").split(b"\n\n", 1)[0]
        if (re.findall(rb"^Version: (.+)$", headers, re.M) != [version.encode()]
                or re.findall(rb"^name: (.+)$", headers.lower().replace(b"-", b"_"), re.M) != [name.encode()]
                or not stat.S_ISREG(local_stat(package_entry(site, package)).st_mode)):
            raise ValueError
        return package

    for package in PACKAGES:
        check = probe("dependencies", lambda: verify(package), PINS,
                      missing=f"Required package or pinned version missing ({package}).",
                      invalid=f"Invalid or inaccessible package ({package}).")
        if check.status != "PASS":
            return check
    return Check("dependencies", "runtime", "PASS", f"{len(pins)} launcher pins and package entry files present.")


def storage(root: Path) -> str:
    from launcher.control import installation_id, user_home
    from launcher.hosting import local_stat

    home = user_home(installation_id(root))
    # Start creates up to two directories. Inspect only the nearest existing parent.
    for directory in (home, home.parent, home.parent.parent):
        try:
            info = local_stat(directory)
        except FileNotFoundError:
            continue
        if not stat.S_ISDIR(info.st_mode) or not os.access(directory, os.R_OK | os.W_OK):
            raise PermissionError
        break
    else:
        raise FileNotFoundError
    for name in ("events.sqlite3", "control.lock", "instance"):
        path = home / name
        try:
            info = local_stat(path)
        except FileNotFoundError:
            continue
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or not os.access(path, os.R_OK | os.W_OK)):
            raise ValueError
    import sqlite3
    if not sqlite3.sqlite_version:
        raise ValueError
    return "Profile paths and SQLite driver checked. Writes and database startup untested."


def detector(root: Path) -> list[Check]:
    from launcher.hosting import ARTIFACT, local_stat, model_reference, verify_artifact

    reference = None

    def metadata() -> str:
        nonlocal reference
        reference = model_reference(root, report_pin=TRAINING_SHA256)
        return "Selected metadata matches the frozen V1 training record."

    result = probe("detector.metadata", metadata, RESTORE,
                   missing="Required detector metadata or training record missing.",
                   invalid="Unsupported, inconsistent or unverified V1 metadata or training record.")
    path = root / ARTIFACT
    try:
        if not stat.S_ISREG(local_stat(path).st_mode):
            raise ValueError
        if reference is None:
            artifact = Check("detector.artifact", "runtime", "UNKNOWN", "Detector present but unverified.", RESTORE)
        elif not verify_artifact(path, *reference):
            artifact = Check("detector.artifact", "runtime", "FAIL", "Detector size or digest mismatch.", RESTORE)
        else:
            artifact = Check("detector.artifact", "runtime", "PASS", "Verified V1 detector bytes. No model loaded.")
    except FileNotFoundError:
        artifact = Check("detector.artifact", "runtime", "FAIL", "Private V1 detector absent.", RESTORE)
    except (PermissionError, ValueError, NotADirectoryError):
        artifact = Check("detector.artifact", "runtime", "FAIL", "Unsafe or inaccessible detector path.", RESTORE)
    except Exception:
        artifact = Check("detector.artifact", "runtime", "UNKNOWN", "Detector could not be verified.", RESTORE)
    return [result, artifact]


def configuration(root: Path, environment: bool) -> list[Check]:
    from launcher.hosting import local_stat

    def sdk() -> str:
        if not stat.S_ISREG(local_stat(root / ".venv/Lib/site-packages/google/genai/__init__.py").st_mode):
            raise ValueError
        return "Gemini SDK entry file present. Import and provider access untested."

    scan = os.getenv("AEGIS_SCAN_KEY", "") if environment else ""
    key = os.getenv("GEMINI_API_KEY", "").strip() if environment else ""
    model = os.getenv("GEMINI_MODEL", "").strip() if environment else ""
    enabled = os.getenv("AEGIS_GEMINI_ENABLED", "") if environment else ""
    if scan and (not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", scan) or scan == key):
        config = Check("configuration", "runtime", "FAIL", "Invalid or reused environment scan credential.",
                       "Use separate valid credentials or start --offline.")
    else:
        config = Check("configuration", "runtime", "PASS",
                       "Environment scan settings checked." if environment else "Launcher defaults. Environment ignored.")
    if not (key or model or enabled):
        return [config, Check("gemini", "optional", "NOT_REQUIRED",
                              "No environment settings." if environment else "Credential Manager not inspected.")]
    try:
        from launcher.vault import Provider

        if enabled not in ("", "0", "1"):
            raise ValueError
        if key or model or enabled == "1":
            Provider(key, model, enabled == "1")
    except ValueError:
        return [config, Check("gemini", "optional", "WARNING", "Invalid or incomplete Gemini settings.", OPTION)]
    if enabled != "1":
        return [config, Check("gemini", "optional", "NOT_REQUIRED", "Environment provider disabled.")]
    return [config, probe("gemini", sdk, OPTION, category="optional",
                          missing="Gemini SDK missing.", invalid="Gemini SDK inaccessible.")]


def collect(root: Path, environment: bool = False) -> list[Check]:
    from launcher.hosting import PYTHON, verified_assets

    def assets() -> str:
        return f"{len(verified_assets(root))} production assets verified."

    supported = sys.platform == "win32" and sys.version_info[:3] == PYTHON
    return [
        Check("python", "runtime", "PASS", "Windows Python 3.12.10.") if supported else
        Check("python", "runtime", "FAIL", "Unsupported platform or Python.", "Use Windows Python 3.12.10."),
        probe("interpreter", lambda: interpreter(root), SETUP,
              missing="Missing .venv interpreter or configuration.", invalid="Wrong or invalid .venv interpreter."),
        probe("application", lambda: sources(root), SETUP,
              missing="Required source file missing.", invalid="Required source file inaccessible or invalid."),
        dependencies(root),
        probe("frontend", assets, BUILD, missing="Production asset or manifest missing.",
              invalid="Production asset integrity or manifest check failed."),
        *detector(root),
        probe("storage", lambda: storage(root), STORAGE, missing="Local profile unavailable.",
              invalid="Inaccessible or unsafe profile, control or database path."),
        *configuration(root, environment),
        Check("build_tools", "development", "NOT_REQUIRED", "Prebuilt launch skips Node, npm and Git checks."),
    ]


class Arguments(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        self.exit(3, "Invalid diagnostic options. Use --help. Never pass credentials.\n")


def main() -> int:
    parser = Arguments(prog="diagnose.py", description=__doc__, allow_abbrev=False)
    parser.add_argument("--json", action="store_true", help="Emit one JSON report")
    parser.add_argument("--environment", action="store_true", help="Check settings for start --environment")
    args = parser.parse_args()
    try:
        checks = collect(ROOT, args.environment)
    except Exception:
        checks = [Check("diagnostics", "runtime", "UNKNOWN", "Could not complete launcher checks.", SETUP)]
    state, code = outcome(checks)
    if args.json:
        print(json.dumps(dict(state=state, exit_code=code, checks=[asdict(c) for c in checks])))
    else:
        print(f"AEGIS installation {state} (static checks only)")
        for check in checks:
            print(f"{check.status} [{check.category}] {check.id} - {check.explanation}")
            if check.recovery:
                print("  " + check.recovery)
    return code


if __name__ == "__main__":
    sys.exit(main())
