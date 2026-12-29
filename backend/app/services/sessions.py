"""One in-memory session registry per FastAPI lifespan, shared by request threads."""
from collections.abc import Callable
from dataclasses import dataclass, field
from hashlib import sha256
from hmac import compare_digest
from math import ceil
import re
import secrets
from threading import Lock
from time import monotonic

from backend.app.core.auth_models import Principal, Scope, SESSION_PREFIX
from backend.app.core.config import Settings
from backend.app.schemas import AuthStatus, SessionGrant


class Unauthorized(Exception):
    """Uniform failure for unknown, expired, rotated or revoked credentials."""


class Forbidden(Exception):
    """Authenticated with the wrong credential kind or scope."""


class SessionLimit(Exception):
    """Issuance cannot evict another session."""


@dataclass(slots=True)
class _Record:
    principal: Principal
    digest: bytes = field(repr=False)
    idle_until: float
    absolute_until: float


def _remaining(deadline: float, now: float, limit: int) -> int:
    # Float subtraction can put a full interval just above its limit. Bound only the report.
    return min(limit, ceil(deadline - now))


class SessionManager:
    def __init__(self, settings: Settings, clock: Callable[[], float] = monotonic):
        self._clock = clock
        self._lock = Lock()
        self._idle = settings.session_idle_seconds
        self._absolute = settings.session_absolute_seconds
        self._limit = settings.session_limit_per_scope
        self._enabled = settings.sessions_enabled
        self._records: dict[object, _Record] = {}
        self._bearers = [
            (sha256(settings.api_key.get_secret_value().encode()).digest(), Principal("dashboard")),
        ]
        if settings.scan_key:
            digest = sha256(settings.scan_key.get_secret_value().encode()).digest()
            self._bearers.append((digest, Principal("scan")))

    def _prune(self) -> float:
        """Called only under the lock. Expiry is inclusive at both boundaries."""
        now = self._clock()
        for family, record in list(self._records.items()):
            if now >= min(record.idle_until, record.absolute_until):
                del self._records[family]
        return now

    def authenticate(self, credential: str) -> Principal:
        session = credential.startswith(SESSION_PREFIX)
        if session:
            if not re.fullmatch(r"[0-9a-f]{64}", credential[len(SESSION_PREFIX):]):
                raise Unauthorized
        elif not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", credential):
            raise Unauthorized
        digest = sha256(credential.encode("ascii")).digest()
        with self._lock:
            self._prune()
            if session:
                for record in self._records.values():
                    if compare_digest(digest, record.digest):
                        return record.principal
            else:
                for expected, principal in self._bearers:
                    if compare_digest(digest, expected):
                        return principal
        raise Unauthorized

    def _current(self, principal: Principal) -> _Record:
        # Object identity binds a verified request to this registry and version.
        if principal.family is None:
            raise Forbidden
        record = self._records.get(principal.family)
        if record is None or record.principal is not principal:
            raise Unauthorized
        return record

    def _grant(self, principal: Principal, now: float, idle: float, absolute: float) -> SessionGrant:
        token = SESSION_PREFIX + secrets.token_hex(32)
        grant = SessionGrant(scope=principal.scope, token=token,
                             idle_remaining_seconds=_remaining(idle, now, self._idle),
                             absolute_remaining_seconds=_remaining(absolute, now, self._absolute))
        digest = sha256(token.encode("ascii")).digest()
        self._records[principal.family] = _Record(principal, digest, idle, absolute)
        return grant

    def issue(self, principal: Principal, *, scope: Scope | None = None) -> SessionGrant:
        with self._lock:
            now = self._prune()
            # Only a root credential verified here may create a new family.
            if not self._enabled or not any(principal is root for _, root in self._bearers):
                raise Forbidden
            requested = scope if scope is not None else principal.scope
            if requested not in ("scan", principal.scope):
                raise Forbidden
            if sum(r.principal.scope == requested for r in self._records.values()) >= self._limit:
                raise SessionLimit
            return self._grant(Principal(requested, object()), now, now + self._idle,
                               now + self._absolute)

    def status(self, principal: Principal) -> AuthStatus:
        if principal.family is None:
            return AuthStatus(scope=principal.scope, authentication_type="bearer")
        with self._lock:
            now = self._prune()
            record = self._current(principal)
            return AuthStatus(scope=principal.scope, authentication_type="session",
                              idle_remaining_seconds=_remaining(record.idle_until, now, self._idle),
                              absolute_remaining_seconds=_remaining(record.absolute_until, now, self._absolute))

    def check(self, principal: Principal, *, activity: bool = False) -> None:
        with self._lock:
            now = self._prune()
            record = self._current(principal)
            if activity:
                record.idle_until = min(record.absolute_until, now + self._idle)

    def rotate(self, principal: Principal) -> SessionGrant:
        with self._lock:
            now = self._prune()
            record = self._current(principal)
            successor = Principal(principal.scope, principal.family, principal.version + 1)
            return self._grant(successor, now, record.idle_until, record.absolute_until)

    def revoke(self, principal: Principal) -> None:
        # A logout authenticated before a concurrent rotation still revokes its
        # successor. A retired token presented after rotation cannot authenticate.
        if principal.family is None:
            raise Forbidden
        with self._lock:
            self._prune()
            if self._records.pop(principal.family, None) is None:
                raise Unauthorized

    def revoke_all(self) -> None:
        with self._lock:
            self._records.clear()

    def close(self) -> None:
        with self._lock:
            self._enabled = False
            self._bearers.clear()
            self._records.clear()
