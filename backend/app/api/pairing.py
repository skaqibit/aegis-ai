"""Mounted exclusively by the verified single-process Windows host."""
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import Field

from backend.app.core.auth_models import Scope
from backend.app.schemas import Schema, SessionGrant
from backend.app.services.pairing import Pairing
from backend.app.services.sessions import Forbidden
from .auth import check_origin
from .transport import unique_fields


class Start(Schema):
    challenge: str = Field(pattern=r"^[a-f0-9]{64}$", repr=False)
    scope: Scope


class Ticket(Schema):
    request_id: str = Field(pattern=r"^[a-f0-9]{32}$")


class Proof(Ticket):
    verifier: str = Field(pattern=r"^[a-f0-9]{64}$", repr=False)


class Manual(Schema):
    code: str = Field(min_length=37, max_length=37, pattern=r"^agm1\.[0-9a-f]{32}$", repr=False)


class Challenge(Ticket):
    code: str
    scope: Scope


def pending(request: Request) -> Pairing:
    check_origin(request)
    state = request.app.state
    if (request.headers.getlist("x-aegis-instance") != [state.instance]
            or "authorization" in request.headers or request.query_params or state.pairing is None):
        raise Forbidden
    return state.pairing


Owner = Annotated[Pairing, Depends(pending)]
router = APIRouter(prefix="/api/v1/auth/pair", dependencies=[Depends(unique_fields)])


@router.post("/start")
def start(body: Start, owner: Owner) -> Challenge:
    prompt = owner.start(body.challenge, body.scope)
    return Challenge(request_id=prompt.request_id, code=prompt.code, scope=prompt.scope)


@router.post("/status")
def status(body: Ticket, owner: Owner) -> dict[str, bool]:
    return {"approved": owner.approved(body.request_id)}


@router.post("/claim")
def claim(body: Proof, owner: Owner) -> SessionGrant:
    return owner.claim(body.request_id, body.verifier)


@router.post("/cancel")
def cancel(body: Proof, owner: Owner) -> dict[str, bool]:
    owner.cancel(body.request_id, body.verifier)
    return {"cancelled": True}


@router.post("/manual")
def manual(body: Manual, owner: Owner) -> SessionGrant:
    return owner.manual(body.code)
