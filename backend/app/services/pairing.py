"""Launcher-owned, runtime-local approval. Only the owning process can decide."""
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from hashlib import sha256
from hmac import compare_digest
from threading import Lock
from time import monotonic
import secrets

from backend.app.core.auth_models import MANUAL_PREFIX, Principal, Scope
from backend.app.schemas import SessionGrant
from .sessions import Forbidden, SessionLimit, SessionManager, Unauthorized

LIFETIME = 60


@dataclass(frozen=True, slots=True)
class Prompt:
    request_id: str
    code: str
    scope: Scope


@dataclass(slots=True)
class _Pending:
    prompt: Prompt
    challenge: str = field(repr=False)
    deadline: float
    approved: bool = False
    failures: int = 0


class Pairing:
    def __init__(self, manager: SessionManager, dashboard: Principal, live: Callable[[], bool],
                 clock: Callable[[], float] = monotonic):
        self._manager = manager
        self._dashboard = dashboard
        self._live = live
        self._clock = clock
        self._lock = Lock()
        self._closed = False
        self._pending: dict[str, _Pending] = {}
        self._starts: deque[float] = deque()
        self._manual: bytes | None = None
        self._manual_until = 0.0
        self._misses = 0

    def _prune(self) -> float:
        if self._closed or not self._live():
            raise Forbidden
        now = self._clock()
        for identity, item in list(self._pending.items()):
            if now >= item.deadline:
                del self._pending[identity]
        if now >= self._manual_until:
            self._manual = None
        while self._starts and self._starts[0] <= now - LIFETIME:
            self._starts.popleft()
        return now

    def start(self, challenge: str, scope: Scope) -> Prompt:
        with self._lock:
            now = self._prune()
            if len(self._pending) >= 3 or len(self._starts) >= 8:
                raise SessionLimit
            if any(p.challenge == challenge for p in self._pending.values()):
                raise Forbidden
            self._starts.append(now)
            code = f"{secrets.randbelow(100_000_000):08d}"
            if any(p.prompt.code == code for p in self._pending.values()):
                raise SessionLimit
            prompt = Prompt(secrets.token_hex(16), code, scope)
            self._pending[prompt.request_id] = _Pending(prompt, challenge, now + LIFETIME)
            return prompt

    def next_prompt(self) -> Prompt | None:
        with self._lock:
            self._prune()
            return next((p.prompt for p in self._pending.values() if not p.approved), None)

    def decide(self, prompt: Prompt, allow: bool) -> None:
        with self._lock:
            self._prune()
            item = self._pending.get(prompt.request_id)
            if item is None or item.prompt is not prompt or item.approved:
                raise Unauthorized
            if allow:
                item.approved = True
            else:
                del self._pending[prompt.request_id]

    def approved(self, identity: str) -> bool:
        with self._lock:
            self._prune()
            if identity not in self._pending:
                raise Unauthorized
            return self._pending[identity].approved

    def _verify(self, identity: str, verifier: str) -> _Pending:
        self._prune()
        item = self._pending.get(identity)
        if item is None:
            raise Unauthorized
        if not compare_digest(item.challenge, sha256(verifier.encode("ascii")).hexdigest()):
            item.failures += 1
            if item.failures >= 3:
                del self._pending[identity]
            raise Unauthorized
        return item

    def cancel(self, identity: str, verifier: str) -> None:
        with self._lock:
            self._verify(identity, verifier)
            del self._pending[identity]

    def claim(self, identity: str, verifier: str) -> SessionGrant:
        with self._lock:
            item = self._verify(identity, verifier)
            if not item.approved:
                raise Forbidden
            del self._pending[identity]
            return self._manager.issue(self._dashboard, scope=item.prompt.scope)

    def manual_code(self) -> str:
        with self._lock:
            self._manual_until = self._prune() + LIFETIME
            value = MANUAL_PREFIX + secrets.token_hex(16)
            self._manual = sha256(value.encode("ascii")).digest()
            self._misses = 0
            return value

    def manual(self, value: str) -> SessionGrant:
        with self._lock:
            self._prune()
            if self._manual is None or not compare_digest(self._manual, sha256(value.encode("ascii")).digest()):
                self._misses += 1
                if self._misses >= 3:
                    self._manual = None
                raise Unauthorized
            self._manual = None
            return self._manager.issue(self._dashboard)

    def revoke_all(self, *, close: bool = False) -> None:
        with self._lock:
            self._closed |= close
            self._pending.clear()
            self._manual = None
            self._manager.revoke_all()
