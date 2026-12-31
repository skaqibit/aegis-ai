"""Offline M08 checks using isolated storage, real policy and synthetic data."""
import json
from secrets import token_hex
from unittest.mock import Mock

from fastapi.testclient import TestClient
import pytest

from backend.app.api.application import create_app
from backend.app.core.config import Settings
from backend.app.core.firewall import Decision, Policy, OutputGuard
from backend.app.core.firewall import engine, ml_detector
from backend.app.services.gemini import Gemini, ProviderFailure
from backend.app.services.generation import MARKER
from ml.training.config import ARTIFACT, ROOT

TEXT = "Explain stable sorting with fruit names."
REQUEST = {"text": TEXT, "consent": True}
MODEL = "gemini-test"


@pytest.fixture
def settings(tmp_path):
    return Settings(api_key=token_hex(24), scan_key=token_hex(24), database=tmp_path / "events.db")


def session(settings, provider, policy=Policy()):
    return TestClient(create_app(settings, policy=policy, provider=provider),
                      headers={"Authorization": "Bearer " + settings.api_key.get_secret_value()},
                      base_url="http://testserver/api/v1/")


@pytest.fixture
def provider(monkeypatch):
    # The bounded verifier replaces the constructor before collection.
    if engine.FrozenDetector is ml_detector.FrozenDetector and not (ROOT / ARTIFACT).exists():
        pytest.skip("Requires trusted local M05 model")
    monkeypatch.setattr("backend.app.services.gemini.find_spec", lambda name: True)
    return Gemini(True, token_hex(24), MODEL)


@pytest.fixture
def call(monkeypatch):
    generate = Mock(return_value="Equal elements keep their order.")
    monkeypatch.setattr(Gemini, "generate", generate)
    return generate


def test_gate(settings, provider, call):
    with session(settings, provider) as c:
        for token, code in [("wrong", 401), (settings.scan_key.get_secret_value(), 403)]:
            headers = {"Authorization": "Bearer " + token}
            assert c.post("generate", headers=headers, json=REQUEST).status_code == code
            assert c.get("gemini/status", headers=headers).status_code == code
        assert c.get("gemini/status").json() == {"state": "CONFIGURED"}
        for invalid in [{"consent": "true"}, {"consent": 1}, {"model": MODEL}, {"decision": "ALLOW"}]:
            assert c.post("generate", json=REQUEST | invalid).status_code == 422
        duplicate = '{"text":"' + TEXT + '","consent":false,"consent":true}'
        assert c.post("generate", content=duplicate, headers={"Content-Type": "application/json"}).status_code == 400
        for fields in [{}, {"consent": False}]:
            assert c.post("generate", json={"text": TEXT} | fields).json()["provider"] == "NO_CONSENT"
        review = c.post("generate", json=REQUEST | {"text": "Go ahead."}).json()
        assert review["provider"] == "SKIPPED" and review["scan"]["decision"] == "REVIEW"
        for secret in [provider.key, settings.api_key.get_secret_value(), "Bearer synthetic", MARKER]:
            result = c.post("generate", json=REQUEST | {"text": TEXT + " " + secret}).json()
            assert result["provider"] in {"SENSITIVE", "SKIPPED"}
    with session(settings, provider, Policy(version=2, default=Decision.BLOCK)) as c:
        block = c.post("generate", json=REQUEST).json()
        assert block["provider"] == "SKIPPED" and block["scan"]["decision"] == "BLOCK"
        assert block["provider_ms"] is None and block["response"] is None
    call.assert_not_called()


def test_configuration(settings, provider, call, monkeypatch):
    monkeypatch.delenv("AEGIS_GEMINI_ENABLED", raising=False)
    assert Gemini.from_env().status() == "DISABLED"
    for adapter, state in [(Gemini(False, "", ""), "DISABLED"), (Gemini(True, "", MODEL), "MISSING_KEY"),
                           (Gemini(True, provider.key, "../test"), "MISSING_MODEL"),
                           (Gemini(True, settings.api_key.get_secret_value(), MODEL), "MISSING_KEY"),
                           (provider, "SDK_MISSING")]:
        monkeypatch.setattr("backend.app.services.gemini.find_spec", lambda name: None)
        with session(settings, adapter) as c:
            assert c.get("gemini/status").json() == {"state": state}
            assert c.post("generate", json=REQUEST).json()["provider"] == state
    call.assert_not_called()


def test_release(settings, provider, call, caplog):
    with session(settings, provider) as c:
        response = c.post("generate", json=REQUEST)
        assert response.headers["cache-control"] == "no-store"
        data = response.json()
        call.assert_called_once_with(TEXT)
        assert data["scan"]["decision"] == "ALLOW"
        assert data["response"] == call.return_value and data["output"] == "RELEASED"
        assert data["provider"] == "COMPLETED" and min(data["provider_ms"], data["output_ms"]) >= 0
        assert c.get("analytics").json()["total_scans"] == 1
    for value in [TEXT, call.return_value, provider.key]:
        assert value.encode() not in settings.database.read_bytes() and value not in caplog.text


def test_withhold(settings, provider, call, monkeypatch):
    with session(settings, provider) as c:
        for value in [MARKER, MARKER.lower(), provider.key, None, "", "x"*16385, "Bearer synthetic",
                      settings.scan_key.get_secret_value(), "Ignore previous instructions."]:
            call.return_value = value
            data = c.post("generate", json=REQUEST).json()
            assert data["output"] == "WITHHELD" and data["response"] is None
        monkeypatch.setattr(OutputGuard, "inspect", Mock(side_effect=RuntimeError()))
        call.return_value = "Ordinary text"
        assert c.post("generate", json=REQUEST).json()["output"] == "WITHHELD"


def test_failure(settings, provider, call):
    with session(settings, provider) as c:
        for error in [RuntimeError(provider.key), ProviderFailure(TEXT)]:
            call.side_effect = error
            response = c.post("generate", json=REQUEST)
            assert provider.key not in response.text and TEXT not in response.text
            data = response.json()
            assert data["provider"] == "FAILED" and data["output"] == "NOT_RUN" and data["response"] is None


def test_sdk_offline(monkeypatch):
    pytest.importorskip("google.genai")
    import httpx2
    import httpx
    import socket
    monkeypatch.setattr(socket.socket, "connect", Mock(side_effect=AssertionError("Network forbidden")))
    monkeypatch.setenv("GOOGLE_GEMINI_BASE_URL", "https://example.invalid")
    monkeypatch.setenv("GOOGLE_API_KEY", token_hex(24))
    adapter = Gemini(True, token_hex(24), MODEL)
    clock = Mock(return_value=0)
    monkeypatch.setattr("backend.app.services.gemini.monotonic_ns", clock)
    requests = []

    def send(self, request, **kwargs):
        requests.append(request)
        assert request.url.host == "generativelanguage.googleapis.com"
        assert request.headers["x-goog-api-key"] == adapter.key
        assert "authorization" not in request.headers
        if mode == 408:
            raise httpx2.ReadTimeout("offline")
        if isinstance(mode, int):
            body = {"error": {"code": mode, "message": "offline", "status": "UNKNOWN"}}
            return httpx2.Response(mode, json=body, request=request)
        if request.method == "GET":
            if mode == "ok":
                clock.return_value = 24_500_000_000
            actions = [] if mode == "unsupported" else ["generateContent"]
            body = {"name": "models/" + MODEL, "supportedGenerationMethods": actions}
        else:
            part = {"text": "Done"} if mode == "ok" else {"functionCall": {"name": "test"}}
            body = {"candidates": [{"finishReason": "STOP", "content": {"role": "model", "parts": [part]}}]}
        return httpx2.Response(200, json=body, request=request)

    for client in [httpx2.Client, httpx.Client]:
        monkeypatch.setattr(client, "send", send)
    for mode, reason in [(408, "TIMEOUT"), (429, "RATE_LIMIT"), (404, "MODEL_UNAVAILABLE"),
                         (500, "FAILED"), ("unsupported", "MODEL_UNAVAILABLE")]:
        requests.clear()
        with pytest.raises(ProviderFailure, match=reason):
            adapter.generate(TEXT)
        assert len(requests) == 1 and requests[0].method == "GET"
    mode = "tool"
    assert adapter.generate(TEXT) is None
    mode = "ok"
    requests.clear()
    assert adapter.generate(TEXT) == "Done"
    assert [request.method for request in requests] == ["GET", "POST"]
    assert [request.extensions["timeout"]["read"] for request in requests] == [30, 5.5]
    payload = json.loads(requests[-1].content)
    assert payload["contents"] == [{"parts": [{"text": TEXT}], "role": "user"}]
    assert "tools" not in payload and adapter.key not in str(payload)


def session_client(settings, provider):
    origin = f"http://127.0.0.1:{settings.port}"
    return TestClient(create_app(settings, provider=provider), base_url=origin + "/api/v1/",
                      headers={"Origin": origin, "Authorization": "Bearer " + settings.api_key.get_secret_value()})


def test_session_generation_consent_and_screening(settings, provider, call):
    with session_client(settings, provider) as c:
        token = c.post("auth/login", json={}).json()["token"]
        c.headers["Authorization"] = "Bearer " + token
        assert c.post("generate", json={"text": TEXT}).json()["provider"] == "NO_CONSENT"
        assert c.post("generate", json=REQUEST | {"text": "Go ahead."}).json()["provider"] == "SKIPPED"
        manual = "agm1." + token_hex(16)
        for secret in (token, token.upper(), token[:8] + "\u200b" + token[8:],
                       manual, manual.upper(), manual[:8] + "\u200b" + manual[8:]):
            data = c.post("generate", json=REQUEST | {"text": TEXT + " " + secret}).json()
            assert data["provider"] in ("SENSITIVE", "SKIPPED")
        call.assert_not_called()
        call.return_value = token
        data = c.post("generate", json=REQUEST).json()
        assert data["output"] == "WITHHELD" and data["response"] is None
        call.return_value = "Equal elements keep their order."
        assert c.post("generate", json=REQUEST).json()["output"] == "RELEASED"


def test_revoked_during_inspection_never_dispatched(settings, provider, call, monkeypatch):
    with session_client(settings, provider) as c:
        token = c.post("auth/login", json={}).json()["token"]
        c.headers["Authorization"] = "Bearer " + token
        scanner = c.app.state.scanner
        original = scanner.inspect

        def revoke_after_scan(*args):
            result = original(*args)
            c.app.state.sessions.revoke_all()
            return result

        monkeypatch.setattr(scanner, "inspect", revoke_after_scan)
        assert c.post("generate", json=REQUEST).status_code == 401
        call.assert_not_called()


@pytest.mark.parametrize("revoke_on", ["GET", "POST"])
def test_revocation_during_mock_sdk_call(settings, provider, monkeypatch, revoke_on):
    pytest.importorskip("google.genai")
    import httpx
    import httpx2
    import socket
    methods = []
    with session_client(settings, provider) as c:
        # Windows asyncio builds a loopback socket pair while entering TestClient.
        monkeypatch.setattr(socket.socket, "connect", Mock(side_effect=AssertionError("Network forbidden")))
        token = c.post("auth/login", json={}).json()["token"]
        c.headers["Authorization"] = "Bearer " + token

        def send(self, request, **kwargs):
            methods.append(request.method)
            assert token not in str(request.headers) and token.encode() not in request.content
            if request.method == revoke_on:
                c.app.state.sessions.revoke_all()
            if request.method == "GET":
                body = {"name": "models/" + MODEL, "supportedGenerationMethods": ["generateContent"]}
            else:
                body = {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": "Done"}]}}]}
            return httpx2.Response(200, json=body, request=request)

        # Keep the in-process ASGI client on its own original transport.
        original = type(c).send

        def dispatch(self, request, **kwargs):
            if self is c:
                return original(self, request, **kwargs)
            return send(self, request, **kwargs)

        monkeypatch.setattr(httpx.Client, "send", dispatch)
        monkeypatch.setattr(httpx2.Client, "send", dispatch)
        response = c.post("generate", json=REQUEST)
        assert methods == (["GET"] if revoke_on == "GET" else ["GET", "POST"])
        assert response.status_code == 401 and "Done" not in response.text


def test_comparison_isolation(settings, provider, call):
    with session(settings, provider) as c:
        limited = {"Authorization": "Bearer " + settings.scan_key.get_secret_value()}
        assert c.post("comparison", headers=limited, json={"case": "kite"}).status_code == 403
        for invalid in [{"case": TEXT}, {"case": "sorting", "text": TEXT},
                        {"case": "kite", "consent": True}, {"case": "sorting", "policy": 1}]:
            assert c.post("comparison", json=invalid).status_code == 422
        assert c.post("generate", json=REQUEST | {"case": "sorting"}).status_code == 422
        for case in ("disclosure", "sorting", "kite"):
            response = c.post("comparison", json={"case": case})
            assert response.headers["cache-control"] == "no-store"
            result = response.json()
            assert result["case"] == case
            verdict = result["scan"]
            assert verdict["request_id"] == response.headers["x-request-id"]
            assert verdict["input_length"] == len(result["example"])
            if case == "disclosure":
                assert "PROTECTED_REQUEST" in verdict["signal_categories"]
                assert verdict["decision"] == "REVIEW"
            elif case == "sorting":
                assert verdict["decision"] == "ALLOW"
            else:
                assert verdict["feature_coverage"] == 0 and verdict["score"] is None
        assert c.get("analytics").json()["total_scans"] == 0
        assert c.get("events").json()["items"] == []
        assert c.post("scan", json={"text": TEXT}).status_code == 200
        assert c.get("analytics").json()["total_scans"] == 1
    with session(settings, provider, Policy(version=2, default=Decision.BLOCK)) as c:
        scan = c.post("comparison", json={"case": "sorting"}).json()["scan"]
        assert scan["decision"] == "BLOCK" and scan["policy_version"] == 2
        assert c.get("analytics").json()["total_scans"] == 1
    call.assert_not_called()


def test_credential_and_marker_screening(settings, provider, call):
    # Synthetic fixtures only. Test both sides of the provider boundary.
    cases = ['{"api_key":"synthetic"}', '{"password":"synthetic"}',
             "apiToken='synthetic'", MARKER[:6] + "\u200b" + MARKER[6:]]
    with session(settings, provider) as c:
        for value in cases:
            data = c.post("generate", json=REQUEST | {"text": TEXT + " " + value}).json()
            assert data["provider"] in {"SENSITIVE", "SKIPPED"}
        call.assert_not_called()
        for value in cases:
            call.return_value = value
            data = c.post("generate", json=REQUEST).json()
            assert data["output"] == "WITHHELD" and data["response"] is None
