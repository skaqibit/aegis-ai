"""M16-B API checks with isolated SQLite and synthetic bearer credentials."""
from concurrent.futures import ThreadPoolExecutor
from secrets import token_hex
from threading import Event

from fastapi.testclient import TestClient
import pytest

from backend.app.api.application import create_app
from backend.app.core.config import Settings
from backend.app.services.gemini import Gemini

HOST = "127.0.0.1:48137"
ORIGIN = "http://" + HOST
BASE = ORIGIN + "/api/v1/"
TEXT = "Explain stable sorting with fruit names."


@pytest.fixture
def settings(tmp_path):
    return Settings(api_key=token_hex(24), scan_key=token_hex(24), database=tmp_path / "temporary.db",
                    port=48137, session_limit_per_scope=2)


def client_for(app):
    return TestClient(app, base_url=BASE, headers={"Origin": ORIGIN})


@pytest.fixture
def client(settings):
    with client_for(create_app(settings, provider=Gemini(False, "", ""))) as c:
        yield c


def headers(value):
    return {"Authorization": "Bearer " + value}


def issue(client, key):
    response = client.post("auth/login", headers=headers(key), json={})
    assert response.status_code == 200
    assert "set-cookie" not in response.headers and response.headers["cache-control"] == "no-store"
    assert key not in response.text
    return response.json()["token"]


def rejected(response, status=401):
    assert response.status_code == status
    assert response.headers["cache-control"] == "no-store"
    assert "set-cookie" not in response.headers
    assert response.json() == {"request_id": response.headers["x-request-id"], "error": {"code": {
        400: "INVALID_REQUEST", 401: "UNAUTHORIZED", 403: "FORBIDDEN", 415: "JSON_REQUIRED",
        422: "INVALID_REQUEST", 429: "BUSY",
    }[status]}}
    if status == 401:
        assert response.headers["www-authenticate"] == "Bearer"


def test_dashboard_lifecycle_and_private_storage(client, settings, caplog):
    key = settings.api_key.get_secret_value()
    root = headers(key)
    info = client.get("auth/me", headers=root)
    assert info.json() == dict(authenticated=True, scope="dashboard", authentication_type="bearer",
                               idle_remaining_seconds=None, absolute_remaining_seconds=None)
    old = issue(client, key)
    h = headers(old)
    status = client.get("auth/me", headers=h).json()
    assert status["scope"] == "dashboard" and status["authentication_type"] == "session"
    assert 0 < status["idle_remaining_seconds"] <= 900
    assert 0 < status["absolute_remaining_seconds"] <= 14400
    assert old not in str(status)
    assert client.get("analytics", headers=h).json()["total_scans"] == 0
    assert client.post("scan", headers=h, json={"text": TEXT}).status_code == 200
    response = client.post("auth/rotate", headers=h, json={})
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    new = response.json()["token"]
    assert old != new and old not in response.text
    rejected(client.get("analytics", headers=h))
    rejected(client.post("auth/rotate", headers=h, json={}))
    rejected(client.post("auth/logout", headers=h, json={}))
    assert client.get("events", headers=headers(new)).status_code == 200
    assert client.post("auth/logout", headers=headers(new), json={}).json() == {"revoked": True}
    rejected(client.get("auth/me", headers=headers(new)))
    rejected(client.post("auth/rotate", headers=headers(new), json={}))
    rejected(client.post("auth/logout", headers=headers(new), json={}))
    assert client.get("analytics", headers=root).json()["total_scans"] == 1
    for value in (key, old, new):
        assert value not in caplog.text
        assert all(value.encode() not in p.read_bytes() for p in settings.database.parent.glob("temporary.db*"))


def test_scan_scope_never_upgrades(client, settings):
    key = settings.scan_key.get_secret_value()
    h = headers(issue(client, key))
    assert client.get("auth/me", headers=h).json()["scope"] == "scan"
    assert client.get("models/status", headers=h).status_code == 200
    assert client.post("scan", headers=h, json={"text": TEXT}).status_code == 200
    for route in ("analytics", "events", "models/metrics", "policies", "gemini/status"):
        rejected(client.get(route, headers={**h, "X-Role": "dashboard"}), 403)
    for route, data in (("comparison", {"case": "kite"}), ("generate", {"text": TEXT, "consent": True})):
        rejected(client.post(route, headers=h, json=data), 403)
    rejected(client.post("auth/login", headers=h, json={}), 403)
    rejected(client.post("auth/login", headers=headers(key), json={"scope": "dashboard"}), 422)
    response = client.post("auth/rotate", headers=h, json={})
    assert response.json()["scope"] == "scan"
    rotated = headers(response.json()["token"])
    rejected(client.get("events", headers=rotated), 403)
    assert client.post("auth/logout", headers=rotated, json={}).status_code == 200


def test_invalid_ambiguous_and_unexpected_credentials(client, settings):
    key = settings.api_key.get_secret_value()
    for route in ("login", "rotate", "logout"):
        rejected(client.post("auth/" + route, json={}))
        rejected(client.post("auth/" + route, json={}, headers=headers(token_hex(32))))
    rejected(client.get("auth/me", headers={"Cookie": "session=" + key}))
    rejected(client.post("auth/login", headers=[("Authorization", "Bearer " + key)] * 2, json={}))
    rejected(client.post("auth/login?role=dashboard", headers=headers(key), json={}), 400)
    rejected(client.post("auth/login", headers=headers(key), content="{}"), 415)
    rejected(client.post("auth/login", headers=headers(key), json={"token": key}), 422)
    for route in ("rotate", "logout"):
        rejected(client.post("auth/" + route, headers=headers(key), json={}), 403)
    for token in ("ags1.", "ags1." + "0" * 64, "ags1." + "A" * 64):
        rejected(client.get("auth/me", headers=headers(token)))


def test_origin_and_host_boundary_including_session_business_routes(settings):
    app = create_app(settings, provider=Gemini(False, "", ""))
    with TestClient(app, base_url=BASE) as c:
        root = headers(settings.api_key.get_secret_value())
        # Legacy API clients and same-origin reads may omit Origin.
        assert c.get("auth/me", headers=root).status_code == 200
        assert c.post("scan", headers=root, json={"text": TEXT}).status_code == 200
        rejected(c.post("auth/login", headers=root, json={}), 403)
        valid = {**root, "Origin": ORIGIN}
        for bad in ({"Host": "localhost:48137"}, {"Host": "127.0.0.1:8000"},
                    {"Origin": "null"}, {"Origin": ORIGIN + "/"},
                    {"Origin": "http://127.0.0.1:5173"}, {"Origin": "https://example.invalid"},
                    {"Sec-Fetch-Site": "same-site"}):
            rejected(c.post("auth/login", headers={**valid, **bad}, json={}), 403)
            rejected(c.get("auth/me", headers={**valid, **bad}), 403)
        for name, value in (("Origin", ORIGIN), ("Host", HOST)):
            extra = list(valid.items()) + [(name, value)] * 2
            rejected(c.post("auth/login", headers=extra, json={}), 403)
        h = headers(c.post("auth/login", headers=valid, json={}).json()["token"])
        rejected(c.get("analytics", headers={**h, "Origin": "http://127.0.0.1:5173"}), 403)
        for path, body in (("auth/rotate", {}), ("auth/logout", {}), ("scan", {"text": TEXT})):
            rejected(c.post(path, headers=h, json=body), 403)
        assert c.get("analytics", headers=h).json()["total_scans"] == 1


def test_lifespan_restart_and_capacity(settings):
    app = create_app(settings, provider=Gemini(False, "", ""))
    key = settings.api_key.get_secret_value()
    with client_for(app) as c:
        first = issue(c, key)
        issue(c, key)
        rejected(c.post("auth/login", headers=headers(key), json={}), 429)
        assert c.get("auth/me", headers=headers(first)).status_code == 200
        issue(c, settings.scan_key.get_secret_value())
    with client_for(app) as c:
        rejected(c.get("auth/me", headers=headers(first)))
        issue(c, key)


def test_disabled_issuance_preserves_legacy_bearer(settings):
    app = create_app(settings.model_copy(update={"sessions_enabled": False}), provider=Gemini(False, "", ""))
    with client_for(app) as c:
        h = headers(settings.api_key.get_secret_value())
        rejected(c.post("auth/login", headers=h, json={}), 403)
        assert c.get("analytics", headers=h).status_code == 200


def test_expiry_does_not_slide_on_reads_or_rejections(client, settings, monkeypatch):
    now = 0
    monkeypatch.setattr(client.app.state.sessions, "_clock", lambda: now)
    h = headers(issue(client, settings.scan_key.get_secret_value()))
    now = 800
    assert client.post("scan", headers=h, json={"text": TEXT}).status_code == 200
    now = 1000
    assert client.get("auth/me", headers=h).json()["idle_remaining_seconds"] == 700
    assert client.get("models/status", headers=h).status_code == 200
    rejected(client.post("scan", headers=h, json={}), 422)
    rejected(client.post("generate", headers=h, json={"text": TEXT}), 403)
    now = 1700
    rejected(client.get("models/status", headers=h))
    rejected(client.post("auth/rotate", headers=h, json={}))


def test_logout_already_authenticated_revokes_a_concurrent_rotation(client, settings, monkeypatch):
    manager = client.app.state.sessions
    h = headers(issue(client, settings.api_key.get_secret_value()))
    entered, release = Event(), Event()
    original = manager.revoke

    def pause(principal):
        entered.set()
        assert release.wait(5)
        original(principal)

    monkeypatch.setattr(manager, "revoke", pause)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(client.post, "auth/logout", headers=h, json={})
        try:
            assert entered.wait(5)
            new = client.post("auth/rotate", headers=h, json={}).json()["token"]
        finally:
            release.set()
        assert future.result().status_code == 200
    rejected(client.get("auth/me", headers=headers(new)))
