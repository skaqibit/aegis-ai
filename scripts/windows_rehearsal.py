"""Windows fixture rehearsal only. No entry point, live installation or arbitrary removal target."""
from __future__ import annotations

import ctypes
from dataclasses import dataclass
from functools import wraps
import os
from pathlib import Path
from typing import Callable, ParamSpec

from launcher import hosting
from scripts.windows_package import Pin, directory, layout, private_detector, require, verify_tree

P = ParamSpec("P")
DETECTOR = b"inert M29 private fixture"


def reject_named_streams(path: Path) -> None:
    """NTFS directory enumeration misses data streams that unlink would also destroy."""
    class Stream(ctypes.Structure):
        _fields_ = [("size", ctypes.c_longlong), ("name", ctypes.c_wchar * 296)]

    api = ctypes.WinDLL("kernel32", use_last_error=True)
    api.FindFirstStreamW.restype = ctypes.c_void_p
    data = Stream()
    handle = ctypes.c_void_p(api.FindFirstStreamW(str(path), 0, ctypes.byref(data), 0))
    if handle.value == ctypes.c_void_p(-1).value:
        require(ctypes.get_last_error() == 38 and path.is_dir())  # ERROR_HANDLE_EOF
        return
    try:
        require(data.name == "::$DATA")
        require(not api.FindNextStreamW(handle, ctypes.byref(data)) and ctypes.get_last_error() == 38)
    finally:
        api.FindClose(handle)


class RehearsalError(Exception):
    """Report only the operation, even for OS failures containing private paths."""


def operation(action: Callable[P, None]) -> Callable[P, None]:
    @wraps(action)
    def checked(*args: P.args, **kwargs: P.kwargs) -> None:
        try:
            action(*args, **kwargs)
        except (OSError, ValueError, TypeError, OverflowError):
            raise RehearsalError(f"{action.__name__} stopped. Preserve the fixture and verify its state.") from None

    return checked


@dataclass(frozen=True)
class Release:
    revision: int
    compatibility: int = 1

    def __post_init__(self) -> None:
        require(type(self.revision) is int and 0 < self.revision <= 2**31 - 1
                and type(self.compatibility) is int and self.compatibility == 1)

    def payload(self) -> dict[str, bytes]:
        """Independent catalog of inert substitutes. Input directories cannot supply their own pins."""
        return {
            "aegis.py": f"# fixture revision {self.revision}".encode(),
            "frontend/dist/index.html": f"<title>Fixture {self.revision}</title>".encode(),
            "launcher/assets.json": b'{"fixture":true}',
            "models/model_metadata.json": b'{"fixture":true}',
            "compatibility.txt": str(self.compatibility).encode(),
        }

    def manifest(self, *, installed: bool) -> dict[str, Pin]:
        files = self.payload()
        if installed:
            files[hosting.ARTIFACT] = DETECTOR
            files[hosting.INTERPRETER] = b"inert Python 3.12.10 fixture"
        return {name: Pin.measure(data) for name, data in files.items()}


class Rehearsal:
    """Create an exclusive child of a private test directory. Never adopt an existing installation."""

    @operation
    def __init__(self, parent: Path) -> None:
        directory(parent)
        self._root = parent / "M29 rehearsal"
        self._root.mkdir()
        self._identity = self._root.lstat()
        self._app = self._root / "app"
        self._stage = self._root / "staged"
        self._backup = self._root / "previous"

    def _state(self) -> set[str]:
        directory(self._root)
        require(os.path.samestat(self._identity, self._root.lstat()))
        entries = {path.name for path in self._root.iterdir()}
        require(entries <= {"app", "staged", "previous"})
        for name in entries:
            directory(self._root / name)
        return entries

    def _prepare(self, release: Release, source: Path, runtime: Path, inbox: Path) -> None:
        # All inputs checked before creating the first staging path.
        files = verify_tree(source, release.manifest(installed=False))
        pins = release.manifest(installed=True)
        directory(runtime.parent)
        require(runtime.name == "python.exe")
        files[hosting.INTERPRETER] = pins[hosting.INTERPRETER].read(runtime)
        files[hosting.ARTIFACT] = private_detector(inbox, pins[hosting.ARTIFACT])
        self._stage.mkdir()
        for folder in layout(pins):
            (self._stage / folder).mkdir()
        for name, data in files.items():
            with (self._stage / name).open("xb") as stream:
                require(stream.write(data) == len(data))
        verify_tree(self._stage, pins)

    @operation
    def install(self, release: Release, source: Path, runtime: Path, inbox: Path) -> None:
        require(not self._state())
        self._prepare(release, source, runtime, inbox)
        self._stage.rename(self._app)

    @operation
    def upgrade(self, current: Release, target: Release, source: Path, runtime: Path, inbox: Path) -> None:
        require(target.revision > current.revision and target.compatibility == current.compatibility)
        require(self._state() == {"app"})
        verify_tree(self._app, current.manifest(installed=True))
        self._prepare(target, source, runtime, inbox)
        self._app.rename(self._backup)
        self._stage.rename(self._app)

    @operation
    def recover(self, previous: Release, target: Release) -> None:
        """Explicit rollback or resumption after a failed rename. Preserve the displaced bytes."""
        require(previous.revision < target.revision)
        entries = self._state()
        verify_tree(self._backup, previous.manifest(installed=True))
        if entries == {"previous", "app"}:
            verify_tree(self._app, target.manifest(installed=True))
            self._app.rename(self._stage)
        else:
            require(entries in ({"previous"}, {"previous", "staged"}))
        self._backup.rename(self._app)

    def _remove(self, slot: Path, release: Release) -> None:
        pins = release.manifest(installed=True)
        verify_tree(slot, pins)
        for name in [".", *layout(pins), *pins]:
            reject_named_streams(slot / name)
        for name in pins:
            (slot / name).unlink()
        for folder in reversed(layout(pins)):
            (slot / folder).rmdir()
        slot.rmdir()

    @operation
    def retire(self, current: Release, other: Release) -> None:
        """Explicitly retire a verified previous or displaced copy, keeping the active copy."""
        entries = self._state()
        verify_tree(self._app, current.manifest(installed=True))
        if entries == {"app", "previous"}:
            require(other.revision < current.revision)
            self._remove(self._backup, other)
        else:
            require(entries == {"app", "staged"} and other.revision > current.revision)
            self._remove(self._stage, other)

    @operation
    def uninstall(self, current: Release) -> None:
        require(self._state() == {"app"})
        self._remove(self._app, current)
