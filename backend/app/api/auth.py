"""Only the Authorization header can establish a principal. Cookies are ignored."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.app.core.auth_models import Principal, SESSION_PREFIX
from backend.app.schemas import AuthAction, AuthStatus, LogoutResult, SessionGrant
from backend.app.services.sessions import Forbidden, SessionManager, Unauthorized


def sessions(request: Request) -> SessionManager:
    return request.app.state.sessions


def check_origin(request: Request) -> None:
    authority = request.app.state.auth_authority
    origins = request.headers.getlist("origin")
    if request.headers.getlist("host") != [authority]:
        raise Forbidden
    if request.method == "POST" or origins:
        if origins != ["http://" + authority]:
            raise Forbidden
    if request.headers.getlist("sec-fetch-site") not in ([], ["same-origin"]):
        raise Forbidden


def authenticate(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))],
) -> Principal:
    if not credentials or len(request.headers.getlist("authorization")) != 1:
        raise Unauthorized
    token = credentials.credentials
    path = request.scope["path"]
    if token.startswith(SESSION_PREFIX):
        check_origin(request)
        instance = getattr(request.app.state, "instance", None)
        if instance is not None and request.headers.getlist("x-aegis-instance") != [instance]:
            raise Forbidden
    principal = sessions(request).authenticate(token)
    if path != "/api/v1/events" and request.query_params:
        raise HTTPException(400)
    if len(request.query_params) != len(request.query_params.multi_items()):
        raise HTTPException(400)
    return principal


Authenticated = Annotated[Principal, Depends(authenticate)]


def dashboard_access(principal: Authenticated) -> None:
    if principal.scope != "dashboard":
        raise Forbidden


def activity(request: Request, principal: Principal) -> None:
    if principal.family is not None:
        sessions(request).check(principal, activity=True)


# Enforce the boundary even when the caller presents a legacy API key.
router = APIRouter(prefix="/auth", dependencies=[Depends(check_origin)])


@router.get("/me")
def me(request: Request, principal: Authenticated) -> AuthStatus:
    return sessions(request).status(principal)


@router.post("/login")
def login(body: AuthAction, request: Request, principal: Authenticated) -> SessionGrant:
    return sessions(request).issue(principal)


@router.post("/rotate")
def rotate(body: AuthAction, request: Request, principal: Authenticated) -> SessionGrant:
    return sessions(request).rotate(principal)


@router.post("/logout")
def logout(body: AuthAction, request: Request, principal: Authenticated) -> LogoutResult:
    sessions(request).revoke(principal)
    return LogoutResult()
