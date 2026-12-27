"""Verify the release detector and serve only reviewed console bytes on the API socket."""
import hashlib
from importlib import metadata
import json
from os import stat_result
from pathlib import Path
import re
import socket
import stat
import sys

from . import LaunchError

HOST = "127.0.0.1"
PYTHON = (3, 12, 10)
INTERPRETER = ".venv/Scripts/python.exe"
ARTIFACT = "models/aegis_detector.joblib"
TYPES = {".html": "text/html", ".js": "text/javascript", ".css": "text/css",
         ".woff2": "font/woff2", ".svg": "image/svg+xml"}
BUILD_ERROR = ("Missing or unverified frontend. Run npm.cmd --prefix frontend run build "
               "in the trusted checkout. If still rejected, check launcher/assets.json and versions.")


def local_stat(path: Path) -> stat_result:
    """Reject redirects before descending into a local checkout or profile."""
    if not path.is_absolute() or path.anchor.startswith("\\\\") or ".." in path.parts:
        raise ValueError
    for part in (*reversed(path.parents), path):
        info = part.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError
    return info


def read_local(path: Path, limit: int) -> bytes:
    info = local_stat(path)
    if not stat.S_ISREG(info.st_mode) or info.st_size > limit or path.resolve() != path:
        raise ValueError
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError
    return data


def runtime_pins(root: Path) -> dict[str, str]:
    pins = {}
    for name in ("m02", "m03", "m06"):
        data = read_local(root / f"requirements-{name}.txt", 16384)
        for line in data.decode("utf8").splitlines():
            if "==" in line:
                package, version = line.split("==")
                if package in pins or not re.fullmatch(r"[\w.-]+==[\d.]+", line, re.ASCII):
                    raise ValueError
                pins[package] = version
    return pins


def validate_runtime(root: Path) -> None:
    exe = root / INTERPRETER
    if (sys.platform != "win32" or sys.version_info[:3] != PYTHON
            or Path(sys.executable).absolute() != exe or exe.resolve() != exe
            or not (root / "backend/app/api/application.py").is_file()):
        raise LaunchError("Run the trusted Windows checkout using its .venv Python 3.12.10.")
    try:
        for package, version in runtime_pins(root).items():
            if metadata.version(package) != version:
                raise ValueError
    except (OSError, ValueError, metadata.PackageNotFoundError):
        raise LaunchError("Runtime pins unavailable. Verify the existing .venv against requirements-m06.txt.") from None


def model_reference(root: Path, *, report_pin: str | None = None) -> tuple[int, str]:
    info = json.loads(read_local(root / "models/model_metadata.json", 262144))
    report = read_local(root / "benchmarks/training_report.json", 262144)
    if report_pin and hashlib.sha256(report.replace(b"\r\n", b"\n")).hexdigest() != report_pin:
        raise ValueError
    trusted = json.loads(report)["selected"]
    if json.dumps(info, sort_keys=True) != json.dumps(trusted, sort_keys=True):
        raise ValueError
    size, digest = trusted["artifact_bytes"], trusted["artifact_sha256"]
    if (type(size) is not int or not 0 < size <= 4_000_000
            or not re.fullmatch(r"[0-9a-f]{64}", digest)):
        raise ValueError
    return size, digest


def verify_artifact(path: Path, size: int, digest: str) -> bool:
    return (local_stat(path).st_size == size
            and hashlib.sha256(read_local(path, size)).hexdigest() == digest)


def check_model(root: Path) -> None:
    # The existing serving loader independently verifies the exact bytes it loads.
    try:
        if not verify_artifact(root / ARTIFACT, *model_reference(root)):
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        raise LaunchError("Detector missing or damaged. Restore verified v1 files per docs/V2_FOUNDATION.md.") from None


def verified_assets(root: Path) -> dict[str, bytes]:
    manifest = json.loads(read_local(root / "launcher/assets.json", 65536))
    if not isinstance(manifest, dict) or len(manifest) > 128 or "index.html" not in manifest:
        raise ValueError
    files = {}
    for name, digest in manifest.items():
        path = root / "frontend/dist" / name
        if (not re.fullmatch(r"(?:assets/)?[\w.-]+", name) or path.is_reserved()
                or path.suffix not in TYPES):
            raise ValueError
        blob = read_local(path, 4_000_000)
        if path.suffix != ".woff2":
            blob = blob.replace(b"\r\n", b"\n")
        if hashlib.sha256(blob).hexdigest() != digest:
            raise ValueError
        files["/" + name] = blob
    return files


def console_files(root: Path, generation: str) -> dict[str, bytes]:
    try:
        files = verified_assets(root)
        marker = f'<meta name="aegis-instance" content="{generation}">'.encode()
        files["/index.html"] = files["/index.html"].replace(b"<head>", b"<head>" + marker, 1)
        return files
    except (OSError, AttributeError, ValueError, TypeError, KeyError, RecursionError):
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
