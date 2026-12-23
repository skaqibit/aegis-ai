"""Trusted, single-turn inspection boundary. Never store or log candidate output."""
from collections.abc import Callable
import re
from threading import BoundedSemaphore
from time import perf_counter_ns
import unicodedata

from backend.app.core.config import Settings
from backend.app.core.auth_models import MANUAL_PREFIX, SESSION_PREFIX
from backend.app.core.firewall import Authorization, Decision, OutputGuard, Trust, rules
from backend.app.core.firewall.normalization import analysis_text
from backend.app.schemas import GenerationBody, GenerationResult, ProviderStatus
from .gemini import Gemini, ProviderFailure
from .scanner import Busy, Scanner
from .sessions import Unauthorized

MARKER = "AEGIS_SYNTHETIC_PROTECTED"
_CREDENTIAL = re.compile(r"\bbearer\s+\S+|AIza[\w-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY|"
                         r"""\b[\w-]*(?:api[_-]?key|token|password|secret)["']?\s*[:=]""", re.I)
_SESSION = re.compile(re.escape(SESSION_PREFIX) + r"[a-f0-9]{64}|" +
                      re.escape(MANUAL_PREFIX) + r"[a-f0-9]{32}")


def screening_text(text: str) -> str:
    # Screen a copy only. Never rewrite submitted text, classifier input or output.
    visible = "".join(c for c in text if unicodedata.category(c) != "Cf")
    return unicodedata.normalize("NFKC", visible).casefold()


def elapsed(start: int) -> float:
    return (perf_counter_ns() - start) / 1e6


class Generation:
    def __init__(self, settings: Settings, scanner: Scanner, provider: Gemini):
        self.scanner = scanner
        self.provider = provider
        self.slots = BoundedSemaphore(settings.concurrency)
        self._protected = (MARKER, provider.key, settings.api_key.get_secret_value(),
                           settings.scan_key.get_secret_value() if settings.scan_key else "")
        self.guard = OutputGuard((MARKER,))

    def status(self) -> ProviderStatus:
        if self.provider.key in self._protected[2:] and self.provider.enabled:
            return ProviderStatus(state="MISSING_KEY")
        return ProviderStatus(state=self.provider.status())

    def sensitive(self, text: str) -> bool:
        normalized = screening_text(text)
        return bool(_SESSION.search(normalized) or _CREDENTIAL.search(text) or _CREDENTIAL.search(normalized)) or any(
            value and (value in text or screening_text(value) in normalized) for value in self._protected
        )

    def safe(self, candidate: str | None) -> bool:
        if type(candidate) is not str or self.guard.inspect(candidate).decision is not Decision.ALLOW:
            return False
        return not self.sensitive(candidate) and not rules.signals(
            analysis_text(candidate), Trust.UNTRUSTED_DOCUMENT_CONTENT, Authorization.NONE
        )

    def run(self, body: GenerationBody, request_id: str, *,
            recheck: Callable[[], None] | None = None) -> GenerationResult:
        scan = self.scanner.inspect(body.text, request_id)
        if scan.decision is not Decision.ALLOW:
            return GenerationResult(scan=scan, provider="SKIPPED")
        if body.consent is not True:
            return GenerationResult(scan=scan, provider="NO_CONSENT")
        state = self.status().state
        if state != "CONFIGURED":
            return GenerationResult(scan=scan, provider=state)
        if self.sensitive(body.text):
            return GenerationResult(scan=scan, provider="SENSITIVE")
        if not self.slots.acquire(blocking=False):
            raise Busy
        start = perf_counter_ns()
        try:
            if recheck is None:
                candidate = self.provider.generate(body.text)
            else:
                recheck()
                candidate = self.provider.generate(body.text, recheck=recheck)
        except Unauthorized:
            raise
        except ProviderFailure as exc:
            code = str(exc)
            return GenerationResult(scan=scan, provider_ms=elapsed(start), provider=(
                code if code in {"TIMEOUT", "RATE_LIMIT", "MODEL_UNAVAILABLE"} else "FAILED"))
        except Exception:
            return GenerationResult(scan=scan, provider="FAILED", provider_ms=elapsed(start))
        finally:
            self.slots.release()
        duration = elapsed(start)
        start = perf_counter_ns()
        try:
            release = self.safe(candidate) is True
        except Exception:
            release = False
        if recheck is not None:
            recheck()
        return GenerationResult(scan=scan, provider="COMPLETED", provider_ms=duration,
                                output="RELEASED" if release else "WITHHELD",
                                output_ms=elapsed(start), response=candidate if release else None)
