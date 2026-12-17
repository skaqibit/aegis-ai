"""FastAPI v1 factory. Secrets stay in server configuration."""
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from hmac import compare_digest
from importlib.metadata import distribution
import json
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app.core.config import Settings
from backend.app.core.firewall import Policy
from backend.app.repositories.events import EventStore, InvalidCursor, StorageUnavailable
from backend.app.schemas import (
    Analytics, ComparisonBody, ComparisonResult, EventsPage, Failure, Health, Metrics, PageQuery, PolicySummary, Readiness,
    ScanBody, ScanResult, GenerationBody, GenerationResult, ProviderStatus,
)
from backend.app.services.metrics import ReportsUnavailable, metrics
from backend.app.services.scanner import Busy, DetectorUnavailable, Scanner
from backend.app.services.generation import Generation
from backend.app.services.gemini import Gemini
from .transport import Transport, failure


def _local_docs(app: FastAPI) -> None:
    assets = distribution("swagger-ui-py").locate_file("swagger_ui/static")

    @app.get("/docs", include_in_schema=False)
    async def docs() -> HTMLResponse:
        return get_swagger_ui_html(
            openapi_url="/openapi.json", title="AEGIS AI v1",
            swagger_js_url="/docs/bundle.js", swagger_css_url="/docs/style.css",
            swagger_favicon_url="data:,", swagger_ui_parameters={"validatorUrl": None},
        )

    @app.get("/docs/bundle.js", include_in_schema=False)
    async def bundle() -> FileResponse:
        return FileResponse(assets / "swagger-ui-bundle.js", media_type="application/javascript")

    @app.get("/docs/style.css", include_in_schema=False)
    async def style() -> FileResponse:
        return FileResponse(assets / "swagger-ui.css", media_type="text/css")


def create_app(settings: Settings | None = None, *, policy: Policy = Policy(),
               provider: Gemini | None = None) -> FastAPI:
    config = settings or Settings.from_env()
    development = config.environment == "development"

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        store = EventStore(config.database, config.retention_days)
        try:
            try:
                store.start()
            except StorageUnavailable:
                raise RuntimeError("Event storage initialization failed") from None
            app.state.scanner = Scanner(policy, config.concurrency, store)
            app.state.generation = Generation(config, app.state.scanner, provider or Gemini.from_env())
            yield
        finally:
            app.state.generation = None
            app.state.scanner = None
            store.close()

    app = FastAPI(
        title="AEGIS AI", version="1.0.0", lifespan=lifespan, redirect_slashes=False,
        docs_url=None, redoc_url=None, openapi_url="/openapi.json" if development else None,
    )
    if development:
        _local_docs(app)
    app.add_middleware(Transport, limit=config.max_body_bytes)
    app.add_middleware(
        CORSMiddleware, allow_origins=list(config.origins), allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"], expose_headers=["X-Request-ID"],
    )

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = {400: "INVALID_REQUEST", 401: "UNAUTHORIZED", 403: "FORBIDDEN",
                404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}.get(exc.status_code, "REQUEST_ERROR")
        return failure(request.state.request_id, exc.status_code, code)

    errors = {
        RequestValidationError: (422, "INVALID_REQUEST"), InvalidCursor: (422, "INVALID_CURSOR"),
        Busy: (429, "BUSY"), DetectorUnavailable: (503, "DETECTOR_UNAVAILABLE"),
        ReportsUnavailable: (503, "REPORTS_UNAVAILABLE"), StorageUnavailable: (503, "STORAGE_UNAVAILABLE"),
    }

    async def known_error(request: Request, exc: Exception) -> JSONResponse:
        return failure(request.state.request_id, *errors[type(exc)])

    for kind in errors:
        app.add_exception_handler(kind, known_error)

    def authenticate(
        request: Request,
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))],
    ) -> bool:
        if not credentials or len(request.headers.getlist("authorization")) != 1:
            raise HTTPException(401)
        supplied = credentials.credentials.encode()
        dashboard = compare_digest(supplied, config.api_key.get_secret_value().encode())
        scanner = config.scan_key and compare_digest(supplied, config.scan_key.get_secret_value().encode())
        if not dashboard and not scanner:
            raise HTTPException(401)
        if request.scope["path"] != "/api/v1/events" and request.query_params:
            raise HTTPException(400)
        if len(request.query_params) != len(request.query_params.multi_items()):
            raise HTTPException(400)
        return dashboard

    def dashboard_access(dashboard: Annotated[bool, Depends(authenticate)]) -> None:
        if not dashboard:
            raise HTTPException(403)

    @app.get("/api/v1/health")
    async def health() -> Health:
        return Health()

    router = APIRouter(
        prefix="/api/v1", dependencies=[Depends(authenticate)],
        responses={status: {"model": Failure} for status in (400, 401, 403, 413, 415, 422, 429, 500, 503)},
    )

    @router.get("/models/status")
    def status(request: Request) -> Readiness:
        return request.app.state.scanner.readiness()

    @router.post("/scan")
    def scan(body: ScanBody, request: Request) -> ScanResult:
        """Inspect untrusted text. No decision grants permissions or executes operations."""
        return request.app.state.scanner.inspect(body.text, request.state.request_id)

    dashboard_only = [Depends(dashboard_access)]

    @router.get("/events", dependencies=dashboard_only)
    def events(request: Request, page: Annotated[PageQuery, Query()]) -> EventsPage:
        return request.app.state.scanner.store.page(page)

    @router.get("/analytics", dependencies=dashboard_only)
    def analytics(request: Request) -> Analytics:
        return request.app.state.scanner.store.analytics()

    @router.get("/models/metrics", dependencies=dashboard_only)
    def benchmarks() -> Metrics:
        return metrics()

    @router.get("/policies", dependencies=dashboard_only)
    def policies() -> PolicySummary:
        return PolicySummary(
            policy_id=policy.policy_id, policy_version=policy.version,
            default_decision=policy.default, failure_decision=policy.failure,
        )

    @router.post("/comparison", dependencies=dashboard_only)
    def comparison(body: ComparisonBody, request: Request) -> ComparisonResult:
        """Inspect a fixed synthetic case locally without writing an event."""
        return request.app.state.scanner.compare(body, request.state.request_id)

    @router.get("/gemini/status", dependencies=dashboard_only)
    def provider_status(request: Request) -> ProviderStatus:
        return request.app.state.generation.status()

    async def unique_fields(request: Request) -> None:
        # Refuse ambiguous consent or prompt fields before dispatch. FastAPI
        # has already parsed the bounded JSON body using last-value wins.
        def check(pairs: list[tuple[str, object]]) -> dict:
            fields = dict(pairs)
            if len(fields) != len(pairs):
                raise HTTPException(400)
            return fields

        json.loads(await request.body(), object_pairs_hook=check)

    @router.post("/generate", dependencies=[*dashboard_only, Depends(unique_fields)])
    def generate(body: GenerationBody, request: Request) -> GenerationResult:
        return request.app.state.generation.run(body, request.state.request_id)

    app.include_router(router)
    return app
