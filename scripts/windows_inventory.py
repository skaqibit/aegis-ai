"""Offline, read-only M29 inventory for the accepted Windows checkout."""
from __future__ import annotations

from dataclasses import asdict
from email.parser import BytesHeaderParser
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).absolute().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

import diagnose
from launcher import hosting
from scripts.windows_package import Pin, application, check_detector, directory, require

# Exact local M29 reference, including checkout line endings and the venv redirector.
# A mismatch requires a separate provenance review, never automatic regeneration.
APPLICATION = "659340916ba8df3c3be385321da0b356fb6c7b7bbe7d6d52fcf4e5f8f42978cf"
REFERENCE = "be3f8252d7c92463a748b6a10bcac306a160c89903644b4efefcd5f1dc409063"
INTERPRETER = Pin(274424, "0b471133e110cfb53a061cad528ce8e517d7b9ac41a0a396c39ad795a487fc14")


def fingerprint(value: object) -> str:
    return sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def python_packages(root: Path) -> dict[str, dict[str, str]]:
    site = root / ".venv/Lib/site-packages"
    directory(site)
    pins = hosting.runtime_pins(root)
    optional = hosting.read_local(root / "requirements-m08.txt", 16384).decode().splitlines()
    require(optional[0] == "-r requirements-m06.txt")
    extra = dict(line.split("==") for line in optional[1:])
    require(len(pins) == 35 and len(extra) == 17 and pins.keys().isdisjoint(extra))
    result = {}
    for name, version in sorted((pins | extra).items()):
        stem = name.lower().replace("-", "_")
        require(re.fullmatch(r"[\w.]+", stem, re.ASCII) is not None
                and re.fullmatch(r"[\d.]+", version) is not None)
        path = site / f"{stem}-{version}.dist-info/METADATA"
        raw = hosting.read_local(path, 524288)
        meta = BytesHeaderParser().parsebytes(raw)
        require(meta["Name"].lower().replace("-", "_") == stem and meta["Version"] == version)
        label = meta.get("License-Expression") or meta.get("License", "")
        if not label or len(label) > 100:
            label = next((v.split(" :: ")[-1] for v in meta.get_all("Classifier", [])
                          if v.startswith("License :: ")), "UNKNOWN")
        result[name] = dict(version=version, scope="launcher" if name in pins else "optional",
                            license=label, metadata_sha256=sha256(raw).hexdigest())
    return result


def frontend_packages(root: Path) -> dict[str, dict[str, str]]:
    folder = root / "frontend"
    raw = hosting.read_local(folder / "package-lock.json", 2_000_000)
    require(sha256(raw).hexdigest() == "d21b36ed511feb27614907a5bcb607245210c845396f93c624604aa4c66043dc")
    packages = json.loads(raw)["packages"]
    package = json.loads(hosting.read_local(folder / "package.json", 65536))
    for key in ("dependencies", "devDependencies"):
        require(package[key] == packages[""][key])
    result = {}
    for path, entry in sorted(packages.items()):
        if not path:
            continue
        scope = "development" if entry.get("dev") else "production-candidate"
        if scope == "production-candidate":
            installed = json.loads(hosting.read_local(folder / path / "package.json", 262144))
            require(installed["version"] == entry["version"])
        result[path] = dict(scope=scope, version=entry["version"], license=entry.get("license", "UNKNOWN"))
    return result


def inventory(root: Path) -> dict[str, object]:
    require(sys.platform == "win32" and sys.version_info[:3] == hosting.PYTHON and sys.maxsize > 2**32)
    files = {name: asdict(pin) for name, pin in application(root).items()}
    require(fingerprint(files) == APPLICATION)
    diagnose.interpreter(root)
    INTERPRETER.read(root / hosting.INTERPRETER)
    require(diagnose.dependencies(root).status == "PASS")
    return {"application": files, "python": python_packages(root), "frontend": frontend_packages(root),
            "interpreter": asdict(INTERPRETER), "python_version": "3.12.10"}


def main(args: list[str]) -> int:
    if args not in ([], ["--json"]) and not (len(args) == 2 and args[0] == "--check-detector"):
        print("Use no options, --json or --check-detector with a dedicated absolute directory.")
        return 2
    try:
        report = inventory(ROOT)
        identity = fingerprint(report)
        require(identity == REFERENCE)
    except Exception:
        print("Inventory unverified. Check the prepared runtime, source, lock and assets against M29.")
        return 1
    if args == ["--json"]:
        print(json.dumps(report, sort_keys=True, indent=2))
    elif args:
        try:
            check_detector(ROOT, Path(args[1]))
        except Exception:
            print("Detector unverified. Check the dedicated directory and trusted V1 recovery record.")
            return 1
        print("Selected V1 detector bytes verified. No files installed.")
    else:
        print(f"M29 inventory verified | SHA-256 {identity} | distribution not approved")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
