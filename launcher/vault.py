"""Windows generic credentials. Only the exact per-installation target is touched."""
import ctypes as c
from ctypes import wintypes as w
from dataclasses import dataclass, field
import json
import re
import sys
from typing import Protocol

from . import LaunchError


@dataclass(frozen=True)
class Provider:
    key: str = field(repr=False)
    model: str = field(repr=False)
    enabled: bool

    def __post_init__(self) -> None:
        if (type(self.enabled) is not bool or type(self.key) is not str or
                type(self.model) is not str or not re.fullmatch(r"[!-~]{1,1024}", self.key) or
                not re.fullmatch(r"gemini-[a-z0-9][a-z0-9._-]{0,99}", self.model)):
            raise ValueError("Invalid provider settings")


class Store(Protocol):
    def read(self) -> Provider | None: ...
    def write(self, value: Provider) -> None: ...
    def remove(self) -> None: ...


class _Credential(c.Structure):
    _fields_ = [
        ("flags", w.DWORD), ("kind", w.DWORD), ("target", w.LPWSTR),
        ("comment", w.LPWSTR), ("modified", w.FILETIME), ("size", w.DWORD),
        ("blob", c.c_void_p), ("persist", w.DWORD), ("count", w.DWORD),
        ("attributes", c.c_void_p), ("alias", w.LPWSTR), ("user", w.LPWSTR),
    ]


_GENERIC, _LOCAL_MACHINE, _NOT_FOUND = 1, 2, 1168


class WindowsStore:
    def __init__(self, installation: str):
        self.target = "AEGIS-AI/Gemini/" + installation
        api = c.WinDLL("advapi32", use_last_error=True)
        pointer = c.POINTER(_Credential)
        self._read = api.CredReadW
        self._read.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, c.POINTER(pointer)]
        self._write = api.CredWriteW
        self._write.argtypes = [pointer, w.DWORD]
        self._delete = api.CredDeleteW
        self._delete.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD]
        self._free = api.CredFree
        self._free.argtypes = [c.c_void_p]
        self._free.restype = None

    def read(self) -> Provider | None:
        entry = c.POINTER(_Credential)()
        if not self._read(self.target, _GENERIC, 0, c.byref(entry)):
            if c.get_last_error() == _NOT_FOUND:
                return None
            raise OSError("Credential read failed")
        try:
            value = entry.contents
            if not value.blob or not 0 < value.size <= 2560:
                raise ValueError("Invalid record")
            return Provider(**json.loads(c.string_at(value.blob, value.size)))
        finally:
            self._free(entry)

    def write(self, value: Provider) -> None:
        data = json.dumps(dict(key=value.key, model=value.model, enabled=value.enabled)).encode()
        buf = c.create_string_buffer(data)
        try:
            entry = _Credential(kind=_GENERIC, target=self.target, size=len(data),
                                blob=c.addressof(buf), persist=_LOCAL_MACHINE, user="AEGIS AI")
            if not self._write(c.byref(entry), 0):
                raise OSError("Credential write failed")
        finally:
            c.memset(buf, 0, len(buf))

    def remove(self) -> None:
        if not self._delete(self.target, _GENERIC, 0) and c.get_last_error() != _NOT_FOUND:
            raise OSError("Credential removal failed")


def optional_provider(store: Store) -> Provider | None:
    try:
        return store.read()
    except Exception:
        print("Gemini storage unavailable. Starting local-only. Check Configure-AEGIS.cmd.")
        return None


def masked(prompt: str) -> str:
    import msvcrt

    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise LaunchError("Configuration requires a private interactive console.")
    print(prompt, end="", flush=True)
    chars: list[str] = []
    while True:
        ch = msvcrt.getwch()
        if ch == "\r":
            print()
            return "".join(chars)
        if ch in ("\x00", "\xe0"):
            msvcrt.getwch()
        elif ch in ("\x03", "\x1b"):
            raise KeyboardInterrupt
        elif ch == "\b":
            if chars:
                chars.pop()
                print("\b \b", end="", flush=True)
        elif ch.isprintable():
            chars.append(ch)
            print("*", end="", flush=True)


def configure(store: Store, ask=input, secret=masked) -> None:
    try:
        current = store.read()
        print("Gemini credential:", ("enabled" if current.enabled else "disabled") if current else "absent")
        choice = ask("[S]et/replace, [E]nable, [D]isable, [R]emove, Enter to cancel: ").strip().upper()
        if choice == "R":
            if ask("Type REMOVE to delete only the remembered Gemini record: ") == "REMOVE":
                store.remove()
                if store.read() is not None:
                    raise OSError
                print("Removed locally. Restart AEGIS. This does not revoke the Google key.")
            return
        if choice == "S":
            model = ask("Bare Gemini model ID: ").strip()
            key = secret("Gemini API key (Esc cancels): ")
            enabled = ask("Type ENABLE to allow consent-gated use on startup, or Enter for disabled: ") == "ENABLE"
            try:
                value = Provider(key, model, enabled)
            except ValueError:
                raise LaunchError("Invalid model ID or key format. Nothing saved.") from None
        elif choice in ("E", "D") and current:
            value = Provider(current.key, current.model, choice == "E")
        else:
            print("No change. Choose Set first if no credential exists.")
            return
        if ask("Type SAVE to store or replace this record in Windows Credential Manager: ") != "SAVE":
            print("Nothing saved.")
            return
        store.write(value)
        if store.read() != value:
            raise OSError
        print("Saved and verified locally. Restart AEGIS to apply. Each external request still requires consent.")
    except LaunchError:
        raise
    except Exception:
        raise LaunchError("Credential operation could not be verified. Check Windows Credential Manager.") from None
