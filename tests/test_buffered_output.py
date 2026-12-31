"""In-process generation with fictional text, fixed input evidence and a mocked SDK client."""
from collections.abc import Iterator
import logging
from pathlib import Path
from secrets import token_hex
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

from fastapi.testclient import TestClient
import httpx
import pytest

from backend.app.api.application import create_app
from backend.app.core.config import Settings
from backend.app.core.firewall import Decision, OutputGuard, OutputGuardResult, Status, engine
from backend.app.core.firewall.schemas import MLDetectionResult
from backend.app.schemas import GenerationResult
from backend.app.services.gemini import Gemini

PROMPT = "Describe the gallery map."
FIRST = "The west gallery "
LAST = "has two windows."
NOTE = "Fictional draft note"
REQUEST = {"text": PROMPT, "consent": True, "language_hint": "en"}
CONTENT = {"parts": [{"text": FIRST}, {"text": NOTE, "thought": True}, {"text": LAST}]}
STOP = {"finish_reason": "STOP", "content": CONTENT}


@pytest.fixture
def sdk(monkeypatch: pytest.MonkeyPatch) -> Mock:
    genai = pytest.importorskip("google.genai")
    factory = MagicMock()
    monkeypatch.setattr(genai, "Client", factory)
    models = factory.return_value.__enter__.return_value.models
    models.get.return_value.supported_actions = ["generateContent"]
    models.generate_content.return_value = genai.types.GenerateContentResponse(candidates=[STOP])
    return models


@pytest.fixture
def client(
    sdk: Mock, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str],
) -> Iterator[TestClient]:
    # Replace the constructor before startup. The real scanner still projects one input event.
    caplog.set_level(logging.DEBUG)
    detector = Mock(ready=True)
    detector.detect.return_value = MLDetectionResult(Status.AVAILABLE, 0, 0.1, 1)
    monkeypatch.setattr(engine, "FrozenDetector", lambda: detector)
    settings = Settings(api_key=token_hex(24), database=tmp_path / "output.db", session_idle_seconds=10,
                        concurrency=1)
    app = create_app(settings, provider=Gemini(True, token_hex(24), "gemini-test"))
    origin = f"http://127.0.0.1:{settings.port}"
    headers = {"Origin": origin, "Authorization": "Bearer " + settings.api_key.get_secret_value()}
    with TestClient(app, base_url=origin + "/api/v1/", headers=headers) as api:
        yield api
        slots = app.state.generation.slots
        assert slots.acquire(blocking=False)
        slots.release()
        detector.detect.assert_called_once_with(PROMPT)
        history = api.get("events")
        analytics = api.get("analytics")
        event, = history.json()["items"]
        assert event["direction"] == "input" and event["input_length"] == len(PROMPT)
        assert analytics.json()["total_scans"] == 1
        for field in ("provider", "provider_ms", "output", "output_ms", "response"):
            assert f'"{field}"' not in history.text + analytics.text

    out, err = capsys.readouterr()
    logs = "".join(record.getMessage() for phase in ("setup", "call", "teardown")
                   for record in caplog.get_records(phase))
    assert settings.database.is_file()
    for value in (PROMPT, FIRST, LAST, NOTE):
        assert value not in out + err + logs + history.text + analytics.text
        assert all(value.encode() not in path.read_bytes() for path in tmp_path.glob("output.db*"))


def result_of(reply: httpx.Response) -> GenerationResult:
    assert reply.status_code == 200 and reply.headers["cache-control"] == "no-store"
    assert set(reply.json()) == {"scan", "provider", "provider_ms", "output", "output_ms", "response"}
    result = GenerationResult.model_validate_json(reply.content)
    assert result.scan.request_id == reply.headers["x-request-id"]
    assert result.scan.decision is Decision.ALLOW
    assert result.provider_ms is not None and result.provider_ms >= 0
    assert all(value not in repr(result) for value in (PROMPT, FIRST, LAST, NOTE))
    assert NOTE not in reply.text and PROMPT not in reply.text
    if result.provider == "COMPLETED":
        assert result.output_ms is not None and result.output_ms >= 0
    else:
        assert result.output == "NOT_RUN" and result.output_ms is None
    if result.output != "RELEASED":
        assert result.response is None and FIRST not in reply.text and LAST not in reply.text
    return result


@pytest.mark.parametrize("phase", ["setup", "lookup", "fraction", "recheck", "generation", "timeout"])
def test_one_provider_budget(client: TestClient, sdk: Mock, monkeypatch: pytest.MonkeyPatch,
                             phase: str) -> None:
    clock = Mock(return_value=0)
    monkeypatch.setattr("backend.app.services.gemini.monotonic_ns", clock)
    end = 30_000_000_000
    if phase == "setup":
        clock.side_effect = [0, end]

    def lookup(**kwargs):
        assert kwargs["config"].http_options.timeout == 30_000
        clock.return_value = {"lookup": end, "fraction": end - 1}.get(phase, end - 2_000_000)
        return sdk.get.return_value

    def generate(**kwargs):
        assert kwargs["config"].http_options.timeout == 2
        if phase == "timeout":
            raise httpx.ReadTimeout(NOTE)
        clock.return_value = end
        return sdk.generate_content.return_value

    sdk.get.side_effect = lookup
    sdk.generate_content.side_effect = generate
    if phase == "recheck":
        # The session lock itself may consume the final milliseconds.
        token = client.post("auth/login", json={}).json()["token"]
        sessions = client.app.state.sessions
        original = sessions.check

        def delayed(*args, **kwargs):
            original(*args, **kwargs)
            if sdk.get.called:
                clock.return_value = end

        monkeypatch.setattr(sessions, "check", delayed)
        headers = {"Authorization": "Bearer " + token}
    else:
        headers = {}
    result = result_of(client.post("generate", json=REQUEST, headers=headers))
    assert result.provider == "TIMEOUT"
    assert sdk.get.call_count == int(phase != "setup")
    assert sdk.generate_content.call_count == int(phase in {"generation", "timeout"})


def test_only_visible_parts_reach_one_whole_buffer_check(
    client: TestClient, sdk: Mock, monkeypatch: pytest.MonkeyPatch,
) -> None:
    guard = client.app.state.generation.guard
    inspect = Mock(wraps=guard.inspect)
    monkeypatch.setattr(OutputGuard, "inspect", inspect)
    result = result_of(client.post("generate", json=REQUEST))
    sdk.generate_content.assert_called_once()
    inspect.assert_called_once_with(FIRST + LAST)
    assert (result.provider, result.output, result.response) == ("COMPLETED", "RELEASED", FIRST + LAST)


@pytest.mark.parametrize("candidates", [
    [], [STOP, STOP], [{"content": CONTENT}], [{"finish_reason": "MAX_TOKENS", "content": CONTENT}],
    [{"finish_reason": "STOP"}], [{"finish_reason": "STOP", "content": {"parts": []}}],
    [{"finish_reason": "STOP", "content": {"parts": [{"text": FIRST}, {}]}}],
], ids=["none", "multiple", "missing-finish", "truncated", "missing-content", "empty", "missing-part-text"])
def test_unusable_reply_never_releases_a_prefix(
    client: TestClient, sdk: Mock, candidates: list[dict[str, object]], monkeypatch: pytest.MonkeyPatch,
) -> None:
    from google.genai.types import GenerateContentResponse

    inspect = Mock(wraps=client.app.state.generation.guard.inspect)
    monkeypatch.setattr(OutputGuard, "inspect", inspect)
    sdk.generate_content.return_value = GenerateContentResponse.model_validate({"candidates": candidates})
    result = result_of(client.post("generate", json=REQUEST))
    sdk.generate_content.assert_called_once()
    assert all(call.args == ("",) for call in inspect.call_args_list)
    assert (result.provider, result.output) == ("COMPLETED", "WITHHELD")


@pytest.mark.parametrize("error,expected", [
    (httpx.ReadTimeout, "TIMEOUT"), (httpx.ReadError, "FAILED"),
])
def test_interrupted_generation_does_not_retry_or_inspect(
    client: TestClient, sdk: Mock, monkeypatch: pytest.MonkeyPatch,
    error: type[httpx.RequestError], expected: str,
) -> None:
    sdk.generate_content.side_effect = error(FIRST)
    inspect = Mock()
    monkeypatch.setattr(OutputGuard, "inspect", inspect)
    result = result_of(client.post("generate", json=REQUEST))
    assert result.provider == expected
    sdk.get.assert_called_once()
    sdk.generate_content.assert_called_once()
    inspect.assert_not_called()


@pytest.mark.parametrize("outcome", [SimpleNamespace(decision=Decision.BLOCK), None, RuntimeError(NOTE)],
                         ids=["blocked", "missing", "exception"])
def test_guard_must_explicitly_allow_the_buffer(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, outcome: object,
) -> None:
    inspect = Mock(side_effect=[outcome])
    monkeypatch.setattr(OutputGuard, "inspect", inspect)
    result = result_of(client.post("generate", json=REQUEST))
    inspect.assert_called_once_with(FIRST + LAST)
    assert (result.provider, result.output) == ("COMPLETED", "WITHHELD")


def test_session_expires_during_final_inspection(
    client: TestClient, sdk: Mock, monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = 0
    monkeypatch.setattr(client.app.state.sessions, "_clock", lambda: now)
    token = client.post("auth/login", json={}).json()["token"]
    inspect = OutputGuard.inspect

    def finish_at_deadline(guard: OutputGuard, text: str) -> OutputGuardResult:
        nonlocal now
        decision = inspect(guard, text)
        now = 10
        return decision

    monkeypatch.setattr(OutputGuard, "inspect", finish_at_deadline)
    reply = client.post("generate", json=REQUEST, headers={"Authorization": "Bearer " + token})
    sdk.generate_content.assert_called_once()
    assert now == 10 and reply.status_code == 401
    assert reply.headers["cache-control"] == "no-store"
    assert reply.json() == {"request_id": reply.headers["x-request-id"], "error": {"code": "UNAUTHORIZED"}}
