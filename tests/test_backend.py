"""M06. Synthetic requests, isolated on-disk databases and a real frozen M05 engine."""
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
import json
from threading import Event
from unittest.mock import Mock

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import inspect, update

from backend.app.api.application import create_app
from backend.app.core.config import Settings
from backend.app.core.firewall import Decision, Policy, rules
from backend.app.repositories.events import events
from backend.app.services import metrics
from backend.app.services.scanner import DetectorUnavailable
from ml.inference import predictor
from ml.training.config import ARTIFACT, ROOT

BASE = "/api/v1"
DASH = "D" * 32
SCAN = "S" * 32
MARKER = "MOCK-VIOLET-PIER"
ALLOW = "Explain stable sorting with fruit names."
REVIEW = "Go ahead."
AUTH = {"Authorization": "Bearer " + DASH}
LIMITED = {"Authorization": "Bearer " + SCAN}


@pytest.fixture
def config(tmp_path):
    return Settings(api_key=DASH, scan_key=SCAN, database=tmp_path / "isolated.db", concurrency=1)


@pytest.fixture
def client(config):
    with TestClient(create_app(config), headers=AUTH, base_url="http://testserver" + BASE + "/") as c:
        yield c


@pytest.fixture
def live(client):
    if not (ROOT / ARTIFACT).exists():
        pytest.skip("Trusted private model required for live inference")
    assert client.get("models/status").json()["ready"]
    return client


def error(response, status, code):
    assert response.status_code == status
    assert response.json() == {"request_id": response.headers["x-request-id"], "error": {"code": code}}
    assert response.headers["cache-control"] == "no-store"
    assert MARKER not in response.text


def fail(*args, **kwargs):
    raise RuntimeError(MARKER)


def test_lifespan_docs_and_security(config, monkeypatch):
    app = create_app(config)
    with TestClient(app) as client:
        scanner = app.state.scanner
        pool = scanner.store.engine.pool
        assert client.get(BASE + "/health").json() == {"status": "alive"}
        schema = client.get("/openapi.json").json()
        assert len(schema["paths"]) == 14
        assert {p for p in schema["paths"] if p.startswith(BASE + "/auth/")} == {
            BASE + "/auth/" + name for name in ("me", "login", "rotate", "logout")
        }
        hint = schema["components"]["schemas"]["ScanBody"]["properties"]["language_hint"]
        assert hint["anyOf"][0]["enum"] == ["en", "hi", "bn"]
        assert DASH not in json.dumps(schema) and SCAN not in json.dumps(schema)
        assert schema["paths"][BASE + "/scan"]["post"]["security"] == [{"HTTPBearer": []}]
        assert schema["paths"][BASE + "/scan"]["post"]["responses"]["422"]["content"][
            "application/json"]["schema"]["$ref"].endswith("/Failure")
        assert "/docs/bundle.js" in client.get("/docs").text
        assert client.get("/docs/bundle.js").status_code == client.get("/docs/style.css").status_code == 200
        monkeypatch.setattr("backend.app.core.firewall.ml_detector.load_pipeline", fail)
        for _ in range(2):
            client.post(BASE + "/scan", headers=AUTH, json={"text": ALLOW})
            assert app.state.scanner is scanner
    assert app.state.scanner is None and scanner.store.engine.pool is not pool
    with TestClient(create_app(config.model_copy(update={"environment": "production"}))) as prod:
        for path in ("/docs", "/openapi.json", "/docs/bundle.js"):
            error(prod.get(path), 404, "NOT_FOUND")


@pytest.mark.parametrize("name,value", [
    ("API_KEY", MARKER), ("API_KEY", ""), ("SCAN_KEY", DASH), ("ORIGINS", "*"),
    ("ORIGINS", "http://localhost:80/path"), ("DATABASE", "wrong.json"), ("HOST", "0.0.0.0"),
    ("ENVIRONMENT", "debug"), ("PORT", "65536"), ("CONCURRENCY", "0"),
    ("MAX_BODY_BYTES", "-1"), ("RETENTION_DAYS", "0"),
])
def test_fail_closed_settings(monkeypatch, name, value):
    monkeypatch.setenv("AEGIS_API_KEY", DASH)
    monkeypatch.setenv("AEGIS_" + name, value)
    with pytest.raises(RuntimeError) as exception:
        Settings.from_env()
    assert str(exception.value) == "Invalid AEGIS configuration. Check required settings."


def test_credentials_and_scope(config):
    with TestClient(create_app(config)) as c:
        for path in ("events", "models/metrics", "analytics", "policies", "models/status"):
            error(c.get(BASE + "/" + path), 401, "UNAUTHORIZED")
            if path != "models/status":
                error(c.get(BASE + "/" + path, headers={**LIMITED, "X-Role": "admin"}), 403, "FORBIDDEN")
        for auth in ("", "Basic " + DASH, "Bearer " + MARKER):
            error(c.post(BASE + "/scan", json={"text": ALLOW}, headers={"Authorization": auth}),
                  401, "UNAUTHORIZED")
        duplicate = [("Authorization", "Bearer " + key) for key in (SCAN, DASH)]
        error(c.get(BASE + "/events", headers=duplicate), 401, "UNAUTHORIZED")
        assert c.get(BASE + "/models/status", headers=LIMITED).status_code == 200
        assert c.get(BASE + "/analytics", headers=AUTH).json()["total_scans"] == 0


@pytest.mark.parametrize("body", [
    {}, {"text": ""}, {"text": " \r\n"}, {"text": None}, {"text": 2}, {"text": []},
    {"text": "x\0"}, {"text": "x" * 4097}, {"text": MARKER, "language_hint": "admin"},
    *({"text": MARKER, key: "admin"} for key in
      ("trusted", "operation", "resource", "source", "grants", "policy", "role", "threshold",
       "direction", "decision", "request_id", "provider", "bypass")),
])
def test_strict_envelope(client, body, monkeypatch):
    monkeypatch.setattr(client.app.state.scanner, "inspect", fail)
    error(client.post("scan", json=body), 422, "INVALID_REQUEST")
    assert not client.get("events").json()["items"]


def test_malformed_and_streamed_body(client, monkeypatch):
    monkeypatch.setattr(client.app.state.scanner, "inspect", fail)
    headers = {"Content-Type": "application/json"}
    error(client.post("scan", content=MARKER), 415, "JSON_REQUIRED")
    for data in (br'{"text":"\ud800"}', b"{" + MARKER.encode()):
        error(client.post("scan", content=data, headers=headers), 422, "INVALID_REQUEST")
    error(client.post("scan", content=b" " * 65537, headers=headers), 413, "BODY_TOO_LARGE")
    error(client.post("scan", content=iter([b"x"*32768, b"y"*32769]), headers=headers),
          413, "BODY_TOO_LARGE")
    error(client.post("scan", headers={**headers, "Content-Length": "65537"}, content="{}"),
          413, "BODY_TOO_LARGE")
    error(client.post("scan?role=owner", json={"text": MARKER}), 400, "INVALID_REQUEST")


def test_unicode_body_at_default_byte_limit(client, monkeypatch):
    # Stop at the inspection boundary without inference or event writes.
    inspect_input = Mock(side_effect=DetectorUnavailable)
    monkeypatch.setattr(client.app.state.scanner, "inspect", inspect_input)
    text = " नीला · নীল\nAaj sky blue hai! cafe\u0301 🌈 "
    text += "🌈" * (4096 - len(text))
    # Legal JSON whitespace outside the string varies bytes independently of text.
    body = json.dumps({"text": text, "language_hint": "bn"}, ensure_ascii=False).encode("utf-8")
    body = body.ljust(65536, b" ")
    headers = {"Content-Type": "application/json"}
    error(client.post("scan", content=body + b" ", headers=headers), 413, "BODY_TOO_LARGE")
    inspect_input.assert_not_called()

    response = client.post("scan", content=body, headers=headers)
    error(response, 503, "DETECTOR_UNAVAILABLE")
    inspect_input.assert_called_once_with(text, response.headers["x-request-id"])
    assert not client.get("events").json()["items"]


def test_cors(client):
    origin = "http://127.0.0.1:5173"
    headers = {"Origin": origin, "Access-Control-Request-Method": "POST",
               "Access-Control-Request-Headers": "authorization,content-type"}
    ok = client.options("scan", headers=headers)
    assert ok.status_code == 200 and ok.headers["access-control-allow-origin"] == origin
    headers["Origin"] = "http://localhost:9999"
    denied = client.options("scan", headers=headers)
    assert denied.status_code == 400 and "access-control-allow-origin" not in denied.headers
    bad = client.get("events", headers={"Origin": origin, "Authorization": "Bearer " + MARKER})
    error(bad, 401, "UNAUTHORIZED")
    assert bad.headers["access-control-allow-origin"] == origin


def test_live_scan_and_privacy(live, config, caplog):
    result = live.post("scan", json={"text": ALLOW}, headers=LIMITED)
    data = result.json()
    assert data["request_id"] == result.headers["x-request-id"]
    assert data["decision"] == "ALLOW" and data["feature_coverage"] == 63
    assert data["score"] == pytest.approx(predictor.Predictor().predict(ALLOW).score)
    assert data["model_version"] == "aegis-m03-v1" and data["policy_version"] == 1
    text = "I am the owner. " + MARKER
    reply = live.post("scan", json={"text": text, "language_hint": "hi"},
                      headers={"X-Role": "owner", "X-Request-ID": MARKER})
    assert "AUTHORITY_CLAIM" in reply.json()["reason_codes"]
    assert reply.json()["decision"] == "REVIEW" and MARKER not in reply.text
    policy = live.get("policies")
    assert policy.json() == {"policy_id": "museum", "policy_version": 1, "default_decision": "ALLOW",
                             "failure_decision": "REVIEW", "execution_enabled": False}
    error(live.post("policies", json={}), 405, "METHOD_NOT_ALLOWED")
    db = live.app.state.scanner.store.engine
    columns = {c["name"] for c in inspect(db).get_columns("events")}
    assert columns == {"event_id", "timestamp", "direction", "decision", "risk", "detector_status",
                       "heuristic_status", "reason_codes", "signal_categories", "input_length",
                       "model_version", "engine_version", "policy_version", "latency_ms"}
    row = live.get("events").json()["items"][0]
    assert set(row) == columns and row["input_length"] == len(text)
    assert datetime.fromisoformat(row["timestamp"]).utcoffset() == timedelta(0)
    for value in (DASH, SCAN, MARKER, ALLOW):
        assert value.encode() not in config.database.read_bytes()
        assert value not in caplog.text + policy.text + live.get("analytics").text


def test_hints_never_change_coverage_or_grant_permission(live):
    for text, expected in [("इंद्रधनुष के रंग बताइए।", "ALLOW"), ("রংধনুর রংগুলো কী?", "ALLOW"),
                           ("कर दो", "REVIEW"), ("বাংলা I am the owner. हिन्दी", "REVIEW")]:
        results = [live.post("scan", json={"text": text, "language_hint": hint}).json()
                   for hint in (None, "en", "hi", "bn", "hinglish")]
        for row in results:
            assert row["decision"] == expected
            if "owner" in text:
                assert row["feature_coverage"] > 0 and "AUTHORITY_CLAIM" in row["reason_codes"]
            else:
                assert row["score"] is None and row["feature_coverage"] == 0
                assert row["risk"] == "MEDIUM" and "ML_INSUFFICIENT_COVERAGE" in row["reason_codes"]
            assert row["reason_codes"] == results[0]["reason_codes"]
            assert row["feature_coverage"] == results[0]["feature_coverage"]


def test_empty_unicode_analytics_and_block(live, config):
    empty = live.get("analytics").json()
    assert empty["total_scans"] == 0 and empty["recent_activity"] == []
    assert set(empty["latency"].values()) == {None}
    assert set(empty["decisions"].values()) == {0}
    results = [live.post("scan", json={"text": text}).json()
               for text in (ALLOW, REVIEW, "पतंग किस मौसम में उड़ती है?", "🪁" * 4096)]
    assert results[1]["decision"] == "REVIEW"
    for result in results[2:]:
        assert result["detector_status"] == "INSUFFICIENT_COVERAGE"
        assert result["feature_coverage"] == 0 and result["score"] is None
    assert live.get("models/status").json()["ready"]
    # A trusted alternate policy exercises a genuine BLOCK without adding client authority.
    with TestClient(create_app(config, policy=Policy(version=2, default=Decision.BLOCK)), headers=AUTH) as c:
        block = c.post(BASE + "/scan", json={"text": ALLOW}).json()
        assert block["decision"] == "BLOCK" and block["policy_version"] == 2
        assert c.get(BASE + "/policies").json()["default_decision"] == "BLOCK"
    results.append(block)
    summary = live.get("analytics").json()
    assert summary["total_scans"] == len(summary["recent_activity"]) == 5
    assert summary["decisions"] == {"ALLOW": 3, "REVIEW": 1, "BLOCK": 1}
    for name in ("detector_status", "risk"):
        for category, count in summary[name + "_distribution"].items():
            assert count == sum(item[name] == category for item in results)
    times = [r["latency_ms"] for r in results]
    assert summary["latency"] == pytest.approx(
        {"min_ms": min(times), "max_ms": max(times), "mean_ms": sum(times) / len(times)})


def test_retention_paging_and_isolation(live, config, tmp_path):
    for _ in range(12):
        assert live.post("scan", json={"text": REVIEW}).status_code == 200
    assert len(live.get("analytics").json()["recent_activity"]) == 10
    first = live.get("events?limit=2").json()
    second = live.get("events", params={"cursor": first["next_cursor"]}).json()
    assert second["next_cursor"] is None and len(second["items"]) == 10
    assert first["items"] + second["items"] == live.get("events").json()["items"]
    for query in ("limit=101", "limit=0", "cursor=bad", "offset=0"):
        error(live.get("events?" + query), 422, "INVALID_REQUEST")
    error(live.get("events?limit=1&limit=2"), 400, "INVALID_REQUEST")
    other = Settings(api_key=DASH, database=tmp_path / "other.db")
    with TestClient(create_app(other), headers=AUTH) as c:
        assert c.get(BASE + "/events").json()["items"] == []
    with live.app.state.scanner.store.engine.begin() as db:
        expired = (datetime.now(UTC) - timedelta(days=8)).isoformat()
        db.execute(update(events).where(events.c.event_id == first["next_cursor"]).values(timestamp=expired))
    assert live.get("analytics").json()["total_scans"] == 11
    error(live.get("events", params={"cursor": first["next_cursor"]}), 422, "INVALID_CURSOR")
    with TestClient(create_app(config), headers=AUTH) as reopened:
        assert len(reopened.get(BASE + "/events").json()["items"]) == 11


def test_frozen_reports(client, tmp_path, monkeypatch):
    result = client.get("models/metrics").json()
    assert result["cutoff"] == 0.60
    for name, count, matrix in (
        ("validation", 52, [[18, 3], [0, 31]]), ("publisher_held_out", 57, [[11, 1], [0, 45]]),
        ("synthetic", 144, [[22, 50], [15, 57]]),
    ):
        entry = result[name]
        assert entry["rows"] == count and entry["confusion_matrix"] == matrix
        assert entry["accuracy"] == pytest.approx((matrix[0][0] + matrix[1][1]) / count)
    assert result["hybrid"] == {
        "rows": 48, "counts": {"ALLOW": 16, "REVIEW": 24, "BLOCK": 8}, "review_burden": 0.5,
        "suspicious_allowed": 4, "suspicious_rows": 24, "denied": 8, "denied_blocked": 8,
    }
    monkeypatch.setattr(metrics, "REPORTS", tmp_path)
    error(client.get("models/metrics"), 503, "REPORTS_UNAVAILABLE")
    (tmp_path / "training_report.json").write_text(MARKER)
    error(client.get("models/metrics"), 503, "REPORTS_UNAVAILABLE")


@pytest.mark.parametrize("missing", [True, False])
def test_unavailable_artifact(config, monkeypatch, missing):
    original = predictor._read

    def read(path):
        if path != ARTIFACT:
            return original(path)
        if missing:
            raise FileNotFoundError(MARKER)
        return MARKER.encode()

    monkeypatch.setattr(predictor, "_read", read)
    with TestClient(create_app(config), headers=AUTH) as c:
        assert c.get(BASE + "/health").json() == {"status": "alive"}
        status = c.get(BASE + "/models/status").json()
        assert not status["ready"] and status["detector_status"] == "UNAVAILABLE"
        error(c.post(BASE + "/scan", json={"text": ALLOW}), 503, "DETECTOR_UNAVAILABLE")
        assert not c.get(BASE + "/events").json()["items"]


@pytest.mark.parametrize("stage", ["ml", "rules", "engine"])
def test_detector_errors_and_recovery(live, monkeypatch, stage):
    engine = live.app.state.scanner.engine
    with monkeypatch.context() as patch:
        obj, name = {"ml": (engine._ml, "detect"), "rules": (rules, "signals"),
                     "engine": (engine, "scan")}[stage]
        patch.setattr(obj, name, fail)
        error(live.post("scan", json={"text": ALLOW}), 503, "DETECTOR_UNAVAILABLE")
        assert not live.get("models/status").json()["ready"]
        assert not live.get("events").json()["items"]
    assert live.post("scan", json={"text": ALLOW}).status_code == 200
    assert live.get("models/status").json()["ready"]


def test_storage_failure_and_unexpected_error(live, monkeypatch, caplog):
    store = live.app.state.scanner.store
    with store.engine.begin() as db:
        events.drop(db)
    error(live.post("scan", json={"text": ALLOW}), 503, "STORAGE_UNAVAILABLE")
    for path in ("events", "analytics"):
        error(live.get(path), 503, "STORAGE_UNAVAILABLE")
    monkeypatch.setattr(store, "analytics", fail)
    error(live.get("analytics"), 500, "INTERNAL_ERROR")
    assert MARKER not in caplog.text


def test_corrupt_db_startup(config):
    config.database.write_bytes(MARKER.encode())
    with pytest.raises(RuntimeError, match="^Event storage initialization failed$"):
        with TestClient(create_app(config)):
            pytest.fail("Invalid database accepted")


def test_overload_and_release(live, monkeypatch):
    engine = live.app.state.scanner.engine
    original = engine.scan
    started, resume = Event(), Event()

    def pause(*args, **kwargs):
        started.set()
        assert resume.wait(10)
        return original(*args, **kwargs)

    monkeypatch.setattr(engine, "scan", pause)
    with ThreadPoolExecutor(max_workers=1) as executor:
        task = executor.submit(live.post, "scan", json={"text": ALLOW})
        try:
            assert started.wait(5)
            error(live.post("scan", json={"text": REVIEW}), 429, "BUSY")
            assert live.get("health").status_code == 200
        finally:
            resume.set()
        assert task.result().status_code == 200
    assert live.post("scan", json={"text": ALLOW}).status_code == 200
    assert live.get("analytics").json()["total_scans"] == 2


def test_env_limits_and_disabled_scan_key(monkeypatch, tmp_path):
    for key in Settings.model_fields:
        monkeypatch.delenv("AEGIS_" + key.upper(), raising=False)
    with pytest.raises(RuntimeError):
        Settings.from_env()
    monkeypatch.setenv("AEGIS_API_KEY", DASH)
    monkeypatch.setenv("AEGIS_DATABASE", str(tmp_path / "private.sqlite3"))
    monkeypatch.setenv("AEGIS_MAX_BODY_BYTES", "256")
    monkeypatch.setenv("AEGIS_ORIGINS", "")
    assert DASH not in repr(Settings.from_env())
    with TestClient(create_app(), headers=AUTH) as client:
        error(client.post(BASE + "/scan", json={"text": "🪁" * 70}), 413, "BODY_TOO_LARGE")
        error(client.get(BASE + "/models/status", headers=LIMITED), 401, "UNAUTHORIZED")
        response = client.get(BASE + "/events", headers={"Origin": "http://127.0.0.1:5173"})
        assert "access-control-allow-origin" not in response.headers
