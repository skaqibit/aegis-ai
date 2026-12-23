"""Bound streamed requests before FastAPI parses JSON. Keep failures content-free."""
import json
from uuid import uuid4

from fastapi import HTTPException, Request
from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from backend.app.schemas import Failure, Problem


async def unique_fields(request: Request) -> None:
    # FastAPI parsed the bounded body with last-value wins. Refuse ambiguous
    # consent, pairing proofs and scopes before acting on them.
    def check(pairs: list[tuple[str, object]]) -> dict:
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise HTTPException(400)
        return fields

    json.loads(await request.body(), object_pairs_hook=check)


def failure(request_id: str, status: int, code: str) -> JSONResponse:
    body = Failure(request_id=request_id, error=Problem(code=code))
    headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
    return JSONResponse(body.model_dump(), status_code=status, headers=headers)


class Transport:
    def __init__(self, app: ASGIApp, limit: int):
        self.app = app
        self.limit = limit

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request_id = uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id
        started = False

        async def respond(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                headers = MutableHeaders(scope=message)
                headers["Cache-Control"] = "no-store"
                headers["X-Request-ID"] = request_id
                headers["X-Content-Type-Options"] = "nosniff"
                headers["Content-Security-Policy"] = (
                    "default-src 'self'; script-src 'self' 'unsafe-inline'; "
                    "style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'"
                )
            await send(message)

        async def reject(status: int, code: str) -> None:
            await failure(request_id, status, code)(scope, receive, respond)

        try:
            headers = Headers(scope=scope)
            lengths = headers.getlist("content-length")
            if lengths:
                if len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdecimal():
                    return await reject(400, "INVALID_REQUEST")
                if len(lengths[0]) > 16 or int(lengths[0]) > self.limit:
                    return await reject(413, "BODY_TOO_LARGE")
            if scope["method"] == "POST":
                media = headers.get("content-type", "").partition(";")[0].strip().lower()
                if media != "application/json" or "content-encoding" in headers:
                    return await reject(415, "JSON_REQUIRED")
            body = bytearray()
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                chunk = message.get("body", b"")
                if len(body) + len(chunk) > self.limit:
                    return await reject(413, "BODY_TOO_LARGE")
                body.extend(chunk)
                if not message.get("more_body"):
                    break
            if body and scope["method"] != "POST":
                return await reject(400, "INVALID_REQUEST")

            delivered = False

            async def replay() -> Message:
                nonlocal delivered
                if delivered:
                    return await receive()
                delivered = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}

            await self.app(scope, replay, respond)
        except Exception:
            # Catch inside ServerErrorMiddleware so no exception or request is logged by ASGI.
            if not started:
                await reject(500, "INTERNAL_ERROR")
