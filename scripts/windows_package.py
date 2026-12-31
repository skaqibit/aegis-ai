"""Read-only Windows packaging checks. No installation or model imports."""
from __future__ import annotations

import ctypes
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import re
import stat
import sys

import diagnose
from launcher import hosting


def require(ok: bool) -> None:
    if not ok:
        raise ValueError


def directory(path: Path) -> None:
    """Check each existing ancestor before resolving. Reject device and stream names."""
    require(path.is_absolute() and not path.anchor.startswith("\\\\") and path != path.parent)
    if sys.platform == "win32":
        require(ctypes.windll.kernel32.GetDriveTypeW(path.anchor) == 3)  # DRIVE_FIXED
    for part in path.parts[1:]:
        require(not PureWindowsPath(part).is_reserved() and not part.endswith((" ", "."))
                and not re.search(r'[<>:"|?*\x00-\x1f]', part))
    require(stat.S_ISDIR(hosting.local_stat(path).st_mode) and path.resolve(strict=True) == path)


def member(name: str) -> None:
    # Package-controlled names are a smaller vocabulary than owner directory names.
    for part in name.split("/"):
        require(re.fullmatch(r"[a-zA-Z0-9_.-]+", part) is not None
                and not part.endswith(".") and not PureWindowsPath(part).is_reserved())


@dataclass(frozen=True)
class Pin:
    size: int
    digest: str

    def __post_init__(self) -> None:
        require(type(self.size) is int and 0 < self.size <= 4_000_000
                and re.fullmatch("[0-9a-f]{64}", self.digest) is not None)

    @classmethod
    def measure(cls, data: bytes) -> Pin:
        return cls(len(data), sha256(data).hexdigest())

    def read(self, file: Path) -> bytes:
        info = hosting.local_stat(file)
        require(info.st_nlink == 1 and info.st_size == self.size)
        data = hosting.read_local(file, self.size)
        require(self == Pin.measure(data))
        return data


def layout(pins: dict[str, Pin]) -> list[str]:
    """Check Windows aliases and file/directory conflicts before any I/O."""
    require(0 < len(pins) <= 256)
    folders = set()
    for name, pin in pins.items():
        member(name)
        require(isinstance(pin, Pin))
        folders.update(p.as_posix() for p in Path(name).parents if p != Path("."))
    names = [*pins, *folders]
    require(len({name.lower() for name in names}) == len(names))
    return sorted(folders)


def verify_tree(root: Path, pins: dict[str, Pin]) -> dict[str, bytes]:
    """Verify an exact tree without recursing through unrecognized entries."""
    folders = layout(pins)
    children: dict[str, set[str]] = {folder: set() for folder in [".", *folders]}
    for name in [*folders, *pins]:
        children[Path(name).parent.as_posix()].add(Path(name).name)
    for folder, expected in children.items():
        parent = root / folder
        directory(parent)
        require({p.name for p in parent.iterdir()} == expected)
    return {name: pin.read(root / name) for name, pin in pins.items()}


def private_detector(inbox: Path, pin: Pin) -> bytes:
    """Only a dedicated owner inbox, never a search, download or fallback."""
    name = Path(hosting.ARTIFACT).name
    return verify_tree(inbox, {name: pin})[name]


def check_detector(root: Path, inbox: Path) -> None:
    pin = Pin(*hosting.model_reference(root, report_pin=diagnose.TRAINING_SHA256))
    private_detector(inbox, pin)


def application(root: Path) -> dict[str, Pin]:
    """Measure explicit desktop inputs only. Never walk a checkout for a payload."""
    directory(root)
    names = [
        "diagnose.py", "launcher/assets.json", "models/model_metadata.json",
        "benchmarks/training_report.json", "benchmarks/evaluation_report.json",
        "benchmarks/firewall_evaluation_report.json",
        *(f"{action}-AEGIS.cmd" for action in ("Start", "Stop", "Status", "Configure")),
        *(f"requirements-{level}.txt" for level in ("m02", "m03", "m06", "m08")),
        *(f"ml/{part}/__init__.py" for part in ("data_processing", "evaluation", "inference", "training")),
    ]
    for folder, modules in diagnose.SOURCES.items():
        names.extend((Path(folder) / (module + ".py")).as_posix() for module in modules.split())
    # Check manifest spelling before the launcher reads the files.
    raw = hosting.read_local(root / "launcher/assets.json", 65536)
    require(sha256(raw).hexdigest() == "d15f740a6fc49e1549099b3ef5372d4880defef767b327749f7e621996394667")
    assets = json.loads(raw)
    require(len(assets) == 19)
    for name in assets:
        member(name)
    verified = hosting.verified_assets(root)
    pins = {name: Pin.measure(hosting.read_local(root / name, 4_000_000)) for name in names}
    # These assets also match the raw pins. Do not normalize bytes for packaging.
    dist = {name[1:]: Pin.measure(data) for name, data in verified.items()}
    verify_tree(root / "frontend/dist", dist)
    pins.update({"frontend/dist/" + name: pin for name, pin in dist.items()})
    layout(pins)
    return pins
