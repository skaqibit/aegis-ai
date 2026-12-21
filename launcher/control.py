"""Cooperative control in a private per-user directory. No PID or kill interface."""
from contextlib import contextmanager
import ctypes
import errno
import hashlib
import os
from pathlib import Path
import re
import secrets
import time
from typing import BinaryIO, Iterator

from . import LaunchError


def installation_id(root: Path) -> str:
    return hashlib.sha256(os.path.normcase(str(root.resolve())).encode()).hexdigest()[:32]


def user_home(installation: str) -> Path:
    # CSIDL_LOCAL_APPDATA, independent of the working directory and shell variables.
    buf = ctypes.create_unicode_buffer(260)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 28, None, 0, buf) != 0 or not buf.value:
        raise LaunchError("Cannot locate the Windows user profile.")
    return Path(buf.value) / "AEGIS-AI" / installation


def _lock(file: BinaryIO, offset: int) -> bool:
    import msvcrt
    file.seek(offset)
    try:
        msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
        return True
    except OSError as exc:
        if exc.errno not in (errno.EACCES, errno.EDEADLK):
            raise
        return False


class Control:
    """Byte 0 serializes changes. The winning supervisor holds byte 1 until exit."""

    def __init__(self, home: Path):
        if not home.is_absolute() or home.resolve() != home or home.anchor.startswith("\\\\"):
            raise LaunchError("Use a private local launcher directory without redirects.")
        self.home = home
        self.state = home / "instance"
        self.lock = home / "control.lock"
        self.owner: BinaryIO | None = None
        self.generation = secrets.token_hex(16)

    @contextmanager
    def _guard(self) -> Iterator[None]:
        self.home.mkdir(parents=True, exist_ok=True)
        for path in (self.lock, self.state, self.home / "events.sqlite3"):
            if path.resolve() != path or (path.exists() and path.stat().st_nlink != 1):
                raise LaunchError("Redirected launcher file. Check the private installation directory.")
        with self.lock.open("a+b", buffering=0) as file:
            deadline = time.monotonic() + 2
            while not _lock(file, 0):
                if time.monotonic() >= deadline:
                    raise LaunchError("Launcher control busy. Retry Status-AEGIS.cmd.")
                time.sleep(.025)
            yield

    def _write(self, identity: str, state: str) -> None:
        self.state.write_text(f"{identity} {state}", encoding="ascii")

    def _read(self) -> tuple[str, str]:
        with self.state.open("rb") as file:
            raw = file.read(128)
        match = re.fullmatch(rb"([a-f0-9]{32}) (starting|ready|reopen|stop|stopping)", raw)
        if not match:
            raise LaunchError("Unverified launcher state. Check the original console.")
        return match[1].decode(), match[2].decode()

    def request(self, action: str) -> tuple[str, str]:
        """Only a live lock owner can act on its own generation's requests."""
        with self._guard():
            probe = self.lock.open("a+b", buffering=0)
            try:
                if _lock(probe, 1):
                    # A crash releases the kernel lock. Old state is never consulted.
                    if action != "start":
                        self.state.unlink(missing_ok=True)
                        return "", "stopped"
                    self._write(self.generation, "starting")
                    self.owner = probe
                    return self.generation, "starting"
                identity, state = self._read()
                if action == "stop" and state != "stopping":
                    self._write(identity, "stop")
                elif action == "start" and state == "ready":
                    self._write(identity, "reopen")
                return identity, state
            finally:
                if self.owner is not probe:
                    probe.close()

    def poll(self, *, ready: bool = False) -> str:
        if self.owner is None or self.owner.closed:
            raise LaunchError("No live launcher ownership.")
        with self._guard():
            identity, state = self._read()
            if identity != self.generation:
                raise LaunchError("Launcher state changed. Closing only this instance.")
            if state == "stop":
                self._write(identity, "stopping")
            elif state == "reopen" or (ready and state == "starting"):
                self._write(identity, "ready")
            return state

    def stop(self, timeout: float = 18) -> None:
        identity, _ = self.request("stop")
        deadline = time.monotonic() + timeout
        while identity and self.request("status")[0] == identity:
            if time.monotonic() >= deadline:
                raise LaunchError("Stop pending. Check the original launcher window. No process was killed.")
            time.sleep(.12)

    def close(self) -> None:
        if self.owner is not None:
            try:
                with self._guard():
                    if self.state.exists() and self._read()[0] == self.generation:
                        self.state.unlink()
                    self.owner.close()
            finally:
                self.owner.close()
                self.owner = None
