"""No real credentials, operator state, production DB or provider connections."""
from concurrent.futures import ThreadPoolExecutor
import ctypes
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import time
from threading import Barrier, Event
from unittest.mock import Mock

import pytest
import httpx

import aegis
from launcher import LaunchError, hosting, runtime
from launcher.control import Control, installation_id
from launcher.vault import Provider, WindowsStore, configure, optional_provider

ROOT = Path(__file__).resolve().parents[1]
windows = pytest.mark.skipif(sys.platform != "win32", reason="Windows process and lock tests")


class MemoryStore:
    value = None

    def read(self):
        return self.value

    def write(self, value):
        self.value = value

    def remove(self):
        self.value = None


def setup(store, *answers, key=""):
    responses = iter(answers)
    configure(store, ask=lambda _: next(responses), secret=lambda _: key)


def test_credential_lifecycle_and_no_disclosure(capsys):
    store = MemoryStore()
    one, two = secrets.token_hex(24), secrets.token_hex(24)
    setup(store, "S", "gemini-test", "ENABLE", "", key=one)
    assert store.read() is None
    setup(store, "S", "gemini-test", "", "SAVE", key=one)
    assert not store.read().enabled
    setup(store, "E", "SAVE")
    assert optional_provider(store).enabled
    assert optional_provider(store).key == one
    setup(store, "D", "SAVE")
    assert not store.read().enabled
    setup(store, "S", "gemini-test", "ENABLE", "SAVE", key=two)
    assert store.read().key == two
    assert two not in repr(store.read())
    setup(store, "R", "")
    assert store.read() is not None
    setup(store, "R", "REMOVE")
    assert store.read() is None
    log = capsys.readouterr()
    assert not any(key in log.out + log.err for key in (one, two))


def test_rejected_arguments_are_private(capsys):
    marker = secrets.token_hex(24)
    with pytest.raises(SystemExit):
        aegis.Arguments().parse_args([marker])
    assert marker not in capsys.readouterr().err


@windows
def test_repeated_default_start_and_explicit_reveal(monkeypatch, tmp_path, capsys):
    from backend.app.services.gemini import Gemini
    store = MemoryStore()
    marker = secrets.token_hex(24)
    setup(store, "S", "gemini-test", "ENABLE", "SAVE", key=marker)
    remote = Mock(side_effect=AssertionError("Provider forbidden"))
    monkeypatch.setattr(Gemini, "generate", remote)
    monkeypatch.setattr(aegis, "WindowsStore", lambda _: store)
    monkeypatch.setattr(aegis, "user_home", lambda _: tmp_path)
    monkeypatch.setattr(sys, "argv", ["aegis.py", "start"])
    monkeypatch.setattr(os, "environ", os.environ.copy())
    monkeypatch.setattr(aegis.logging, "disable", lambda _: None)
    seen = set()
    original = runtime.supervise

    def supervise(service):
        opened, revealed = Event(), Event()
        dialog = Mock(side_effect=lambda *args: revealed.set() or 1)
        monkeypatch.setattr(ctypes.windll.user32, "MessageBoxW", dialog)
        deadline = time.monotonic() + 45

        def press():
            if revealed.is_set() or time.monotonic() > deadline:
                return "q"
            return "r" if opened.is_set() else ""

        original(service, browser=lambda _: opened.set(), key=press)
        assert opened.is_set() and revealed.is_set()
        dialog.assert_called_once()
        assert service.dashboard in dialog.call_args.args[1] and marker not in dialog.call_args.args[1]
        seen.add(service.dashboard)
        return service.provider_state

    states = []
    monkeypatch.setattr(runtime, "supervise", lambda service: states.append(supervise(service)))
    for _ in range(2):
        assert aegis.main() == 0
    monkeypatch.setattr(store, "read", Mock(side_effect=OSError(marker)))
    assert aegis.main() == 0
    assert states == ["CONFIGURED", "CONFIGURED", "DISABLED"]
    assert len(seen) == 3
    remote.assert_not_called()
    log = capsys.readouterr()
    assert all(secret not in log.out + log.err for secret in seen | {marker})


@pytest.mark.parametrize("operation", ["read", "write", "remove"])
def test_vault_failures_are_sanitized(monkeypatch, operation, capsys):
    marker = secrets.token_hex(32)
    store = MemoryStore()
    monkeypatch.setattr(store, operation, Mock(side_effect=OSError(marker)))
    with pytest.raises(LaunchError) as caught:
        if operation == "remove":
            setup(store, "R", "REMOVE")
        else:
            setup(store, "S", "gemini-test", "ENABLE", "SAVE", key=marker)
    if operation == "read":
        assert optional_provider(store) is None
    log = capsys.readouterr()
    assert marker not in str(caught.value) + log.out + log.err


@windows
def test_native_adapter_with_mocked_advapi(monkeypatch):
    # Exercise the real structure/encoding with a fake DLL. No Windows store calls.
    import launcher.vault as vault
    dll = Mock()
    monkeypatch.setattr(ctypes, "WinDLL", Mock(return_value=dll))
    store = WindowsStore("synthetic")
    blob = None
    record = vault._Credential()

    def write(ptr, flags):
        nonlocal blob
        value = ptr._obj
        assert value.kind == 1 and value.persist == 2 and flags == 0
        blob = ctypes.create_string_buffer(ctypes.string_at(value.blob, value.size))
        record.size, record.blob = value.size, ctypes.addressof(blob)
        return True

    def read(target, kind, flags, ptr):
        assert target == store.target
        ctypes.cast(ptr, ctypes.POINTER(ctypes.POINTER(vault._Credential)))[0] = ctypes.pointer(record)
        return True

    dll.CredWriteW.side_effect = write
    dll.CredReadW.side_effect = read
    synthetic = Provider(secrets.token_hex(32), "gemini-test", True)
    store.write(synthetic)
    assert store.read() == synthetic
    dll.CredFree.assert_called_once()
    store.remove()
    dll.CredDeleteW.assert_called_once_with(store.target, 1, 0)


@pytest.mark.parametrize("mode", [True, False])
def test_environment_isolation(monkeypatch, mode):
    key = secrets.token_hex(32)
    values = dict(GEMINI_API_KEY=key, GEMINI_MODEL="gemini-test", AEGIS_GEMINI_ENABLED="1",
                  AEGIS_SCAN_KEY=secrets.token_hex(32), AEGIS_API_KEY=key, GOOGLE_API_KEY=key,
                  AEGIS_DATABASE="unused", PYTHONPATH="unused", BROWSER="unused", TEMP="keep")
    monkeypatch.setattr(os, "environ", values.copy())
    provider, scan = aegis.isolate_environment(mode)
    assert os.environ == {"TEMP": "keep"}
    assert (provider is not None) == mode and (scan is not None) == mode
    if mode:
        assert provider.enabled and provider.key == key and scan == values["AEGIS_SCAN_KEY"]


def test_root_resolution_and_spaced_paths(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert aegis.ROOT == ROOT
    home = tmp_path / "trusted path with spaces"
    for file in ["launcher/assets.json", "models/model_metadata.json",
                 "models/aegis_detector.joblib", "benchmarks/training_report.json"]:
        (home / file).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(ROOT / file, home / file)
    shutil.copytree(ROOT / "frontend/dist", home / "frontend/dist")
    hosting.check_model(home)
    assert b'aegis-instance' in hosting.console_files(home, "1"*32)["/index.html"]
    (home / "frontend/dist/index.html").write_bytes(b"untrusted")
    with pytest.raises(LaunchError, match="frontend"):
        hosting.console_files(home, "1"*32)
    # Tamper with the disposable copy only.
    (home / "models/aegis_detector.joblib").write_bytes(b"x"*113558)
    with pytest.raises(LaunchError, match="Detector"):
        hosting.check_model(home)
    assert installation_id(home) != installation_id(ROOT)


def test_missing_files(tmp_path):
    with pytest.raises(LaunchError, match="frontend"):
        hosting.console_files(tmp_path, "1"*32)
    with pytest.raises(LaunchError, match="Detector"):
        hosting.check_model(tmp_path)
    with pytest.raises(LaunchError, match="Python"):
        hosting.validate_runtime(tmp_path)


@windows
def test_missing_dependency(monkeypatch):
    monkeypatch.setattr(hosting.metadata, "version", Mock(side_effect=hosting.metadata.PackageNotFoundError))
    with pytest.raises(LaunchError, match="requirements"):
        hosting.validate_runtime(ROOT)


@windows
def test_concurrent_start_reuse_and_stale_metadata(tmp_path):
    directory = tmp_path / "private profile"
    directory.mkdir()
    # A dead instance and even a reused PID cannot identify a live owner.
    (directory / "instance").write_text(str(os.getpid()))
    controls = [Control(directory) for _ in range(4)]
    gate = Barrier(len(controls))

    def launch(control):
        gate.wait(timeout=5)
        return control.request("start")

    with ThreadPoolExecutor(max_workers=4) as pool:
        states = list(pool.map(launch, controls))
    try:
        assert len(set(states)) == 1
        owner, = [c for c in controls if c.owner is not None]
        owner.poll(ready=True)
        assert Control(directory).request("start") == (owner.generation, "ready")
        assert owner.poll() == "reopen"
        Control(directory).request("stop")
        assert owner.poll() == "stop"
        # A simulated crash releases the lock while leaving the old record.
        owner.owner.close()
        owner.owner = None
        replacement = Control(directory)
        try:
            assert replacement.request("start")[0] != owner.generation
            assert replacement.poll() == "starting"
            with pytest.raises(LaunchError):
                owner.poll()
        finally:
            replacement.close()
        Control(directory).stop()
        Control(directory).stop()
    finally:
        for control in controls:
            control.close()


@windows
def test_foreign_port_never_contacted(tmp_path):
    with hosting.bind(0) as foreign:
        port = foreign.getsockname()[1]
        control = Control(tmp_path)
        load = Mock()
        service = runtime.Service(ROOT, control, port, load, None)
        with pytest.raises(LaunchError, match="port"):
            runtime.start(service)
        load.assert_not_called()
        foreign.settimeout(.1)
        with pytest.raises(socket.timeout):
            foreign.accept()
        assert control.request("status")[1] == "stopped"


@windows
def test_partial_startup_and_sanitized_failure(tmp_path, capsys):
    marker = secrets.token_hex(24)
    service = runtime.Service(ROOT, Control(tmp_path), 0, Mock(side_effect=RuntimeError(marker)), None)
    with pytest.raises(LaunchError) as error:
        runtime.start(service)
    log = capsys.readouterr()
    assert marker not in log.out + log.err + str(error.value)
    assert not service.thread.is_alive() and service.port
    with hosting.bind(service.port):
        assert Control(tmp_path).request("status")[1] == "stopped"


def test_unverified_listener_rejected_before_probe(monkeypatch):
    import asyncio
    import httpx
    client = Mock()
    monkeypatch.setattr(httpx, "AsyncClient", client)
    with pytest.raises(LaunchError, match="listener"):
        asyncio.run(runtime.verify(None, Mock(started=False), None, 8000, "id", b"", ""))
    client.assert_not_called()


@windows
def test_browser_failure_sanitized(monkeypatch, capsys):
    marker = secrets.token_hex(32)
    opener = Mock(side_effect=OSError(marker))
    monkeypatch.setattr(os, "startfile", opener)
    runtime._open("http://127.0.0.1:8000/")
    opener.assert_called_once_with("http://127.0.0.1:8000/")
    log = capsys.readouterr()
    assert "Browser launch failed" in log.out and marker not in log.out + log.err


@windows
def test_masked_input_never_echoes_secret(monkeypatch, capsys):
    import msvcrt
    import launcher.vault as vault
    marker = secrets.token_hex(24)
    keys = iter("z\b" + marker + "\r")
    monkeypatch.setattr(msvcrt, "getwch", lambda: next(keys))
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    assert vault.masked("Key: ") == marker
    output = capsys.readouterr()
    assert marker not in output.out + output.err and "*" in output.out


@windows
def test_unready_model_prevents_browser_and_releases_lock(tmp_path, monkeypatch):
    from backend.app.services.scanner import Scanner
    original = Scanner.readiness
    monkeypatch.setattr(Scanner, "readiness",
                        lambda self: original(self).model_copy(update={"ready": False}))
    service = runtime.Service(ROOT, Control(tmp_path), 0, lambda: None, None)
    service.control.request("start")
    opened = Event()
    try:
        with pytest.raises(LaunchError, match="Model not ready"):
            runtime.supervise(service, browser=lambda _: opened.set(), key=lambda: "")
        assert not opened.is_set() and not service.thread.is_alive()
    finally:
        service.control.close()
    assert Control(tmp_path).request("status")[1] == "stopped"


@windows
def test_live_scope_host_protection_and_drain(tmp_path, monkeypatch, capsys):
    from backend.app.services.scanner import Scanner
    from backend.app.services.gemini import Gemini
    original = Scanner.inspect
    entered, release = Event(), Event()
    remote = Mock(side_effect=AssertionError("External requests forbidden"))
    monkeypatch.setattr(Gemini, "generate", remote)

    def slow(self, text, request_id):
        entered.set()
        if not release.wait(6):
            raise RuntimeError
        return original(self, text, request_id)

    monkeypatch.setattr(Scanner, "inspect", slow)
    scan = secrets.token_hex(24)
    config = Provider(secrets.token_hex(24), "gemini-test", True)
    service = runtime.Service(ROOT, Control(tmp_path), 0, lambda: config, scan)
    service.control.request("start")
    try:
        service.thread.start()
        assert service.ready.wait(25)
        origin = f"http://127.0.0.1:{service.port}"
        with httpx.Client(base_url=origin, trust_env=False, timeout=10) as client:
            assert client.get("/docs").status_code == 404
            assert client.get("/models/model_metadata.json").status_code == 404
            assert client.get("/", headers={"Host":"localhost"}).status_code == 403
            assert client.get("/", headers={"Origin":"https://example.invalid"}).status_code == 403
            assert "frame-ancestors 'none'" in client.get("/").headers["content-security-policy"]
            assert client.get("/api/v1/models/status").status_code == 401
            client.headers["Authorization"] = "Bearer " + scan
            assert client.get("/api/v1/models/status").json()["ready"]
            assert client.get("/api/v1/analytics").status_code == 403
            client.headers["Authorization"] = "Bearer " + service.dashboard
            assert client.get("/api/v1/analytics").json()["total_scans"] == 0
            assert client.post("/api/v1/auth/login", json={}).status_code == 403
            grant = client.post("/api/v1/auth/login", headers={"Origin": origin}, json={})
            assert grant.status_code == 200 and "set-cookie" not in grant.headers
            token = grant.json()["token"]
            session = {"Authorization": "Bearer " + token, "Origin": origin,
                       "X-Aegis-Instance": service.control.generation}
            assert client.get("/api/v1/auth/me", headers=session).json()["scope"] == "dashboard"
            assert client.post("/api/v1/auth/logout", headers=session, json={}).status_code == 200
            assert client.get("/api/v1/analytics", headers=session).status_code == 401
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(client.post, "/api/v1/generate",
                                     json={"text":"Explain stable sorting with fruit names."})
                assert entered.wait(5)
                service.stop.set()
                time.sleep(.4)
                assert service.thread.is_alive()
                release.set()
                reply = future.result(timeout=8)
                assert reply.status_code == 200 and reply.json()["provider"] == "NO_CONSENT"
        remote.assert_not_called()
    finally:
        release.set()
        service.stop.set()
        service.thread.join(15)
        service.control.close()
    assert not service.thread.is_alive() and not service.error
    output = capsys.readouterr()
    assert not any(value in output.out + output.err for value in (config.key, scan, service.dashboard, token))


@windows
def test_windows_cli_cycles(tmp_path):
    home = tmp_path / "aegis-test-CLI with spaces"
    home.mkdir()
    command = [sys.executable, "-IB", str(ROOT / "tests/launcher_cli.py"), str(home)]
    env = {k: v for k, v in os.environ.items()
           if k.upper() in {"SYSTEMROOT", "TEMP", "TMP", "WINDIR", "USERPROFILE", "APPDATA", "LOCALAPPDATA"}}
    options = dict(cwd=home, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                   stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)

    def invoke(*args):
        result = subprocess.run([*command, *args], timeout=25, **options)
        assert result.returncode == 0
        return result.stdout

    observer = Control(home / "test profile")
    for _ in range(2):
        with subprocess.Popen([*command, "start", "--offline"], **options) as child:
            try:
                deadline = time.monotonic() + 50
                while observer.request("status")[1] != "ready":
                    assert child.poll() is None and time.monotonic() < deadline
                    time.sleep(.1)
                assert b"ready" in invoke("status")
                assert b"Existing launcher" in invoke("start", "--offline")
                invoke("stop")
                output, _ = child.communicate(timeout=20)
                assert child.returncode == 0 and b"AEGIS stopped" in output
                assert b"OPEN http://127.0.0.1:" in output and b"Gemini DISABLED" in output
                assert b"stopped" in invoke("status")
                invoke("stop")
            finally:
                if child.poll() is None:
                    child.terminate()
                    child.wait(timeout=5)
    assert not observer.state.exists()
    assert (observer.home / "events.sqlite3").is_file()
