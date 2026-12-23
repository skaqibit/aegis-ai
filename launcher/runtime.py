"""Serve the verified build and API together. Only the owning process can stop itself."""
import asyncio
import ctypes
import os
from pathlib import Path
import secrets
import socket
import sys
from threading import Event, Thread
import time
from typing import TYPE_CHECKING, Callable

from . import LaunchError
from .approval import review
from .control import Control
from .hosting import HOST, bind, check_model, console_files, hosted_app, validate_runtime
from .vault import Provider

if TYPE_CHECKING:
    from backend.app.services.pairing import Pairing

START_SECONDS = 45
DRAIN_SECONDS = 10
STOP_SECONDS = 15
UNAVAILABLE = "Startup failed. Check the runtime, model pins, private database and build."


def owns(server, sock: socket.socket, port: int) -> bool:
    try:
        return (server.started and not server.should_exit and sock.fileno() >= 0
                and sock.getsockname() == (HOST, port)
                and any(listener.is_serving() and any(s.fileno() == sock.fileno()
                        for s in listener.sockets) for listener in server.servers))
    except OSError:
        return False


async def verify(app, server, sock: socket.socket, port: int, generation: str,
                 index: bytes, dashboard: str) -> None:
    import httpx
    from backend.app.core.firewall.schemas import ENGINE_VERSION
    from ml.training.config import VERSION

    if not owns(server, sock, port):
        raise LaunchError("Cannot verify the owned listener.")
    origin = f"http://{HOST}:{port}"
    async with httpx.AsyncClient(base_url=origin, timeout=3, trust_env=False,
                                 follow_redirects=False) as client:
        health = await client.get("/api/v1/health")
        if (health.status_code != 200 or health.json() != {"status": "alive"}
                or health.headers.get("X-Aegis-Instance") != generation):
            raise LaunchError("Local health verification failed.")
        entry = await client.get("/")
        if entry.status_code != 200 or entry.content != index:
            raise LaunchError("Local console verification failed.")

    # Authenticate through the real v1 dependency inside the exact app object.
    # No dashboard credential goes out to a probed HTTP listener.
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=origin,
                                 trust_env=False, follow_redirects=False) as client:
        reply = await client.get("/api/v1/models/status", headers={"Authorization": "Bearer " + dashboard})
        if reply.status_code != 200 or reply.json() != dict(
            ready=True, detector_status="AVAILABLE", heuristic_status="AVAILABLE",
            model_version=VERSION, engine_version=ENGINE_VERSION,
        ):
            raise LaunchError("Model not ready. Verify the trusted detector and runtime pins.")
    if not owns(server, sock, port):
        raise LaunchError("Listener ownership lost.")


class Service:
    """The console thread supervises a single in-process Uvicorn event loop."""
    def __init__(self, root: Path, control: Control, port: int,
                 load: Callable[[], Provider | None], scan: str | None):
        self.root = root
        self.control = control
        self.port = port
        self.load = load
        self.scan = scan
        self.dashboard = secrets.token_hex(16)
        self.pairing: Pairing | None = None
        self.stop = Event()
        self.ready = Event()
        self.reopen = Event()
        self.open_browser = Event()
        self.error: str | None = None
        self.thread = Thread(target=self._run, daemon=True)

    def _run(self) -> None:
        try:
            check_model(self.root)
            files = console_files(self.root, self.control.generation)
            with bind(self.port) as sock:
                self.port = sock.getsockname()[1]
                if not self.stop.is_set():
                    asyncio.run(self._serve(sock, files))
        except LaunchError as exc:
            self.error = str(exc)
        except (Exception, SystemExit):
            self.error = UNAVAILABLE
        finally:
            self.ready.clear()

    async def _serve(self, sock: socket.socket, files: dict[str, bytes]) -> None:
        import uvicorn
        from backend.app.services.gemini import Gemini
        from backend.app.services.pairing import Pairing

        value = self.load()
        provider = Gemini(value.enabled, value.key, value.model) if value else Gemini(False, "", "")
        if value and value.key in (self.dashboard, self.scan):
            raise LaunchError("Configure separate dashboard, scanner and provider credentials.")
        app = hosted_app(self.control.home / "events.sqlite3", self.port,
                         self.control.generation, files, self.dashboard, self.scan, provider)
        config = uvicorn.Config(app, host=HOST, port=self.port, ws="none", access_log=False,
                                proxy_headers=False, server_header=False, log_config=None,
                                timeout_graceful_shutdown=DRAIN_SECONDS, lifespan="on")
        server = uvicorn.Server(config)

        async def run_server() -> None:
            try:
                await server.serve(sockets=[sock])
            except SystemExit:
                raise LaunchError("Application startup failed. Check storage and runtime.") from None

        task = asyncio.create_task(run_server())
        try:
            while not server.started and not task.done():
                await asyncio.sleep(.05)
            while not self.stop.is_set() and not task.done():
                if not self.ready.is_set() or self.reopen.is_set():
                    self.reopen.clear()
                    async with asyncio.timeout(8):
                        await verify(app, server, sock, self.port, self.control.generation,
                                     files["/index.html"], self.dashboard)
                    if self.stop.is_set():
                        break
                    self.provider_state = app.state.generation.status().state
                    if self.pairing is None:
                        manager = app.state.sessions
                        self.pairing = Pairing(
                            manager, manager.authenticate(self.dashboard),
                            lambda: self.ready.is_set() and not self.stop.is_set()
                            and owns(server, sock, self.port),
                        )
                        app.state.pairing = self.pairing
                    self.ready.set()
                    self.open_browser.set()
                if not owns(server, sock, self.port):
                    raise LaunchError("Listener closed unexpectedly.")
                await asyncio.sleep(.1)
            if task.done() and not self.stop.is_set():
                raise LaunchError("Owned server exited unexpectedly.")
        finally:
            self.ready.clear()
            app.state.pairing = None
            if self.pairing is not None:
                self.pairing.revoke_all(close=True)
                self.pairing = None
            server.should_exit = True
            await task


def _show(dashboard: str, origin: str) -> None:
    # No stdout, clipboard write, URL parameter, browser injection or persisted file.
    try:
        if ctypes.windll.user32.MessageBoxW(
            None, f"API clients only at {origin}\n\n{dashboard}\n\n"
            "Never enter this key in the browser. Use A or M for sign-in.", "AEGIS AI | Private API key", 0x40000
        ):
            return
    except OSError:
        pass
    print("Cannot show the private login dialog. Use an interactive Windows desktop.")


def _open(origin: str) -> None:
    try:
        os.startfile(origin)
    except OSError:
        print("Browser launch failed. Open the address shown in this window.")


def _console_key() -> str:
    import msvcrt
    if sys.stdin.isatty() and msvcrt.kbhit():
        return msvcrt.getwch().lower()
    return ""


def supervise(service: Service, browser: Callable[[str], None] = _open,
              key: Callable[[], str] = _console_key) -> None:
    deadline = time.monotonic() + START_SECONDS
    announced = False
    dialog: Thread | None = None
    service.thread.start()
    try:
        while service.thread.is_alive():
            state = service.control.poll(ready=service.ready.is_set())
            if state in ("stop", "stopping"):
                break
            if state == "reopen":
                service.reopen.set()
            if not announced and time.monotonic() >= deadline:
                raise LaunchError("Startup timed out. Check the runtime and local storage.")
            command = key()
            if command == "q":
                break
            if service.ready.is_set():
                origin = f"http://{HOST}:{service.port}/"
                if not announced:
                    print(f"AEGIS ready at {origin}  |  Gemini {service.provider_state}", flush=True)
                    print("Keep this window open. A reviews sign-in. M shows a one-use manual code.\n"
                          "L revokes all sessions. R reveals the API key for API clients only. Q stops AEGIS.",
                          flush=True)
                    announced = True
                if service.open_browser.is_set():
                    service.open_browser.clear()
                    Thread(target=browser, args=(origin,), daemon=True).start()
                if dialog is None or not dialog.is_alive():
                    if command == "r":
                        dialog = Thread(target=_show, args=(service.dashboard, origin), daemon=True)
                        dialog.start()
                    elif command in ("a", "m", "l") and service.pairing is not None:
                        dialog = Thread(target=review, args=(service.pairing, origin, command), daemon=True)
                        dialog.start()
            time.sleep(.1)
    except KeyboardInterrupt:
        pass
    finally:
        service.stop.set()
        service.thread.join(STOP_SECONDS)
        if service.thread.is_alive():
            # Only this CLI process. A hung worker cannot outlive the supervisor.
            print("Shutdown deadline exceeded. Closing this runtime. Check pending requests.", flush=True)
            os._exit(1)
    if service.error:
        raise LaunchError(service.error)
    print("AEGIS stopped. Close the dashboard tab.")


def start(service: Service) -> None:
    validate_runtime(service.root)
    control = service.control
    try:
        _, state = control.request("start")
        if control.owner is None:
            print("Existing launcher:", state, "- use the original launcher window.")
            return
        print("Starting AEGIS on IPv4 loopback...", flush=True)
        supervise(service)
    finally:
        control.close()
