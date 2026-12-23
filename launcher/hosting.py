"""Verify the release detector and serve only reviewed console bytes on the API socket."""
import hashlib
from importlib import metadata
import json
from pathlib import Path
import re
import socket
import sys

from . import LaunchError

HOST = "127.0.0.1"
TYPES = {".html": "text/html", ".js": "text/javascript", ".css": "text/css",
         ".woff2": "font/woff2", ".svg": "image/svg+xml"}
BUILD_ERROR = ("Missing or unverified frontend. Run npm.cmd --prefix frontend run build "
               "in the trusted checkout. If still rejected, check launcher/assets.json and versions.")


def validate_runtime(root: Path) -> None:
    exe = root / ".venv/Scripts/python.exe"
    if (sys.platform != "win32" or sys.version_info[:3] != (3, 12, 10)
            or Path(sys.executable).absolute() != exe or exe.resolve() != exe
            or not (root / "backend/app/api/application.py").is_file()):
        raise LaunchError("Run the trusted Windows checkout using its .venv Python 3.12.10.")
    try:
        for name in ("m02", "m03", "m06"):
            for line in (root / f"requirements-{name}.txt").read_text().splitlines():
                if "==" in line:
                    package, version = line.split("==")
                    if metadata.version(package) != version:
                        raise ValueError
    except (OSError, ValueError, metadata.PackageNotFoundError):
        raise LaunchError("Runtime pins unavailable. Verify the existing .venv against requirements-m06.txt.") from None


def check_model(root: Path) -> None:
    # The existing serving loader independently verifies the exact bytes it loads.
    try:
        path = root / "models/aegis_detector.joblib"
        info = json.loads((root / "models/model_metadata.json").read_bytes())
        trusted = json.loads((root / "benchmarks/training_report.json").read_bytes())["selected"]
        if (path.resolve() != path or info != trusted or path.stat().st_size != trusted["artifact_bytes"]
                or hashlib.sha256(path.read_bytes()).hexdigest() != trusted["artifact_sha256"]):
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError):
        raise LaunchError("Detector missing or damaged. Restore verified v1 files per docs/V2_FOUNDATION.md.") from None


def console_files(root: Path, generation: str) -> dict[str, bytes]:
    try:
        manifest = json.loads((root / "launcher/assets.json").read_bytes())
        files = {}
        for name, digest in manifest.items():
            path = root / "frontend/dist" / name
            if (not re.fullmatch(r"(?:assets/)?[\w.-]+", name) or path.resolve() != path
                    or path.suffix not in TYPES or path.stat().st_size > 4_000_000):
                raise ValueError
            blob = path.read_bytes()
            if path.suffix != ".woff2":
                blob = blob.replace(b"\r\n", b"\n")
            if hashlib.sha256(blob).hexdigest() != digest:
                raise ValueError
            files["/" + name] = blob
        marker = f'<meta name="aegis-instance" content="{generation}">'.encode()
        files["/index.html"] = files["/index.html"].replace(b"<head>", b"<head>" + marker, 1)
        return files
    except (OSError, AttributeError, ValueError, TypeError, KeyError):
        raise LaunchError(BUILD_ERROR) from None


def bind(port: int) -> socket.socket:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        sock.bind((HOST, port))
        sock.listen()
        return sock
    except OSError:
        sock.close()
        raise LaunchError("Cannot reserve loopback port. Leave other services running and retry with port 0.") from None


def hosted_app(database: Path, port: int, generation: str, files: dict[str, bytes],
               dashboard: str, scan: str | None, provider):
    from fastapi import Request
    from starlette.responses import Response
    from backend.app.api.application import create_app
    from backend.app.api.pairing import router
    from backend.app.core.config import Settings

    origin = f"http://{HOST}:{port}"
    settings = Settings(api_key=dashboard, scan_key=scan, database=database, port=port,
                        environment="production", origins=())
    app = create_app(settings, provider=provider)
    app.state.instance = generation
    app.state.pairing = None
    app.include_router(router)

    class Console:
        def __init__(self, app):
            self.app = app

        async def __call__(self, scope, receive, send):
            if scope["type"] != "http":
                return await self.app(scope, receive, send)
            request = Request(scope)
            if (request.headers.getlist("host") != [f"{HOST}:{port}"] or
                    request.headers.getlist("origin") not in ([], [origin])):
                return await Response(status_code=403)(scope, receive, send)
            path = "/index.html" if scope["path"] == "/" else scope["path"]
            if path in files and request.method in ("GET", "HEAD"):
                headers = {
                    "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                    "Referrer-Policy": "no-referrer", "Cross-Origin-Resource-Policy": "same-origin",
                    "Content-Security-Policy": (
                        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                        "img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; "
                        "form-action 'none'; frame-ancestors 'none'; worker-src 'none'"
                    ),
                }
                return await Response(files[path], media_type=TYPES[Path(path).suffix],
                                      headers=headers)(scope, receive, send)

            async def respond(message):
                if message["type"] == "http.response.start":
                    message["headers"].append((b"x-aegis-instance", generation.encode()))
                await send(message)

            await self.app(scope, receive, respond)

    app.add_middleware(Console)
    return app
