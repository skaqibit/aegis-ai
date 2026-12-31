"""Optional Gemini Developer API. No chat history, streaming, tools or automatic retries."""
from collections.abc import Callable
from dataclasses import dataclass, field
from importlib.util import find_spec
import os
import re
from time import monotonic_ns

from backend.app.schemas import Configuration

# The browser waits 35 seconds. Leave headroom for local inspection and transport.
PROVIDER_BUDGET_MS = 30_000


class ProviderFailure(Exception):
    """Only static codes cross the adapter boundary."""


@dataclass(frozen=True)
class Gemini:
    enabled: bool
    key: str = field(repr=False)
    model: str = field(repr=False)

    @classmethod
    def from_env(cls) -> "Gemini":
        return cls(os.getenv("AEGIS_GEMINI_ENABLED") == "1",
                   os.getenv("GEMINI_API_KEY", "").strip(), os.getenv("GEMINI_MODEL", "").strip())

    def status(self) -> Configuration:
        if not self.enabled:
            return "DISABLED"
        if not self.key:
            return "MISSING_KEY"
        if not re.fullmatch(r"gemini-[a-z0-9][a-z0-9._-]{0,99}", self.model):
            return "MISSING_MODEL"
        try:
            if find_spec("google.genai") is not None:
                return "CONFIGURED"
        except ImportError:
            pass
        return "SDK_MISSING"

    def generate(self, text: str, *, recheck: Callable[[], None] | None = None) -> str | None:
        deadline = monotonic_ns() + PROVIDER_BUDGET_MS * 1_000_000

        def remaining_ms() -> int:
            # Never send zero (or round a sub-millisecond remainder up).
            remaining = (deadline - monotonic_ns()) // 1_000_000
            if remaining <= 0:
                raise ProviderFailure("TIMEOUT")
            return remaining

        if self.status() != "CONFIGURED":
            raise ProviderFailure("FAILED")
        from google import genai
        from google.genai import errors, types
        import httpx
        import httpx2

        options = types.HttpOptions(
            base_url="https://generativelanguage.googleapis.com/", timeout=remaining_ms(),
            client_args={"trust_env": False, "follow_redirects": False},
            retry_options=types.HttpRetryOptions(attempts=1),
        )
        try:
            with genai.Client(enterprise=False, api_key=self.key, http_options=options) as client:
                if recheck is not None:
                    recheck()
                model = client.models.get(
                    model=self.model,
                    config=types.GetModelConfig(http_options=types.HttpOptions(timeout=remaining_ms())),
                )
                remaining_ms()
                if "generateContent" not in (model.supported_actions or []):
                    raise ProviderFailure("MODEL_UNAVAILABLE")
                if recheck is not None:
                    recheck()
                result = client.models.generate_content(
                    model=self.model, contents=text,
                    config=types.GenerateContentConfig(
                        http_options=types.HttpOptions(timeout=remaining_ms()),
                        max_output_tokens=1024, response_mime_type="text/plain",
                        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
                    ),
                )
        except (TimeoutError, httpx.TimeoutException, httpx2.TimeoutException):
            raise ProviderFailure("TIMEOUT") from None
        except errors.APIError as exc:
            raise ProviderFailure({429: "RATE_LIMIT", 404: "MODEL_UNAVAILABLE",
                                   408: "TIMEOUT", 504: "TIMEOUT"}.get(exc.code, "FAILED")) from None

        # Transport timeouts can apply per I/O phase. Discard a late buffer.
        remaining_ms()
        if not result.candidates or len(result.candidates) != 1:
            return None
        candidate = result.candidates[0]
        if candidate.finish_reason != "STOP" or not candidate.content:
            return None
        chunks = []
        for part in candidate.content.parts or []:
            if not isinstance(part.text, str) or set(part.model_dump(exclude_none=True)) - {
                "text", "thought", "thought_signature"
            }:
                return None
            if not part.thought:
                chunks.append(part.text)
        visible = "".join(chunks)
        remaining_ms()
        return visible
