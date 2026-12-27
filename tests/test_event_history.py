"""M22-E. Synthetic retained metadata in a disposable SQLite file."""
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import insert, update

from backend.app.api.application import create_app
from backend.app.core.config import Settings
from backend.app.repositories.events import events
from backend.app.services.gemini import Gemini

NOW = datetime.now(UTC).replace(microsecond=0) - timedelta(hours=1)
DASH = {"Authorization": "Bearer " + "D" * 32}
SCAN = {"Authorization": "Bearer " + "S" * 32}


def row(i, when=NOW):
    return dict(event_id=f"{i:032x}", timestamp=when.isoformat(), direction="input",
                decision="REVIEW" if i < 25 else "ALLOW", risk="HIGH" if i % 2 else "LOW",
                detector_status="AVAILABLE", heuristic_status="AVAILABLE", reason_codes=[],
                signal_categories=[], model_version="fixture-v1", engine_version="engine-v2",
                policy_version=1, input_length=10, latency_ms=2.5)


@pytest.fixture
def client(tmp_path):
    config = Settings(api_key="D" * 32, scan_key="S" * 32, database=tmp_path / "history.db")
    app = create_app(config, provider=Gemini(False, "", ""))
    with TestClient(app, base_url="http://127.0.0.1:8000/api/v1/",
                    headers={"Origin": "http://127.0.0.1:8000"}) as c:
        yield c


def seed(client, rows):
    with client.app.state.scanner.store.engine.begin() as db:
        db.execute(insert(events), rows)


def page(client, **params):
    response = client.get("events", headers=DASH, params={"include_counts": "true", **params})
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    return response.json()


def test_history_before_limit_and_ties(client):
    seed(client, [row(i) for i in range(150)])
    legacy = client.get("events", headers=DASH).json()
    assert set(legacy) == {"items", "next_cursor"} and len(legacy["items"]) == 25
    assert len(page(client, limit=100)["items"]) == 100
    assert page(client, risk="HIGH")["total_matching"] == 75
    filters = dict(decision="REVIEW", limit=10)
    seen, cursor = [], None
    for size in (10, 10, 5):
        result = page(client, **filters, **({"cursor": cursor} if cursor else {}))
        assert (result["total_retained"], result["total_matching"], result["preceding"]) == (150, 25, len(seen))
        assert len(result["items"]) == size
        seen.extend(item["event_id"] for item in result["items"])
        cursor = result["next_cursor"]
        assert cursor == (seen[-1] if size == 10 else None)
    assert seen == [f"{i:032x}" for i in reversed(range(25))]
    assert page(client, **filters, risk="HIGH", q="FIXTURE", start=NOW.isoformat())["total_matching"] == 12
    assert page(client, q=seen[0])["items"] == [row(24)]
    analytics = client.get("analytics", headers=DASH).json()
    assert analytics["total_scans"] == 150 and analytics["recent_activity"] == legacy["items"][:10]


def test_half_open_offsets_and_literal_search(client):
    items = [row(i, NOW + timedelta(microseconds=i)) for i in range(3)]
    items[1]["engine_version"] = "v1%_&+"
    seed(client, items)
    local = NOW + timedelta(hours=5, minutes=30)
    start = local.replace(tzinfo=None).isoformat() + "+05:30"
    end = (NOW + timedelta(microseconds=2)).isoformat().replace("+00:00", "Z")
    assert page(client, start=start, end=end)["items"] == items[1::-1]
    assert page(client, start=end)["items"] == items[2:]
    assert not page(client, end=start)["items"]
    for fragment in ("%", "_", "V1%_&+"):
        assert page(client, q=fragment)["items"] == items[1:2]
    assert not page(client, q="'*?")["items"]
    assert not page(client, q="x" * 64)["items"]


def test_empty_expiry_and_changed_rank(client):
    assert page(client) == dict(items=[], next_cursor=None, total_retained=0, total_matching=0, preceding=0)
    expired = NOW - timedelta(days=8)
    seed(client, [row(0), row(1), row(2, expired)])
    assert page(client, decision="BLOCK") == dict(items=[], next_cursor=None, total_retained=2,
                                                   total_matching=0, preceding=0)
    cursor = page(client, limit=1)["next_cursor"]
    seed(client, [row(3, NOW + timedelta(seconds=1))])
    changed = page(client, cursor=cursor)
    assert changed["preceding"] == 2 and changed["total_matching"] == 3 and changed["items"] == [row(0)]
    for params in ({"risk": "LOW"}, {}):
        if not params:
            with client.app.state.scanner.store.engine.begin() as db:
                db.execute(update(events).where(events.c.event_id == cursor).values(timestamp=expired.isoformat()))
        response = client.get("events", headers=DASH, params={"cursor": cursor, **params})
        assert response.status_code == 422 and response.json()["error"]["code"] == "INVALID_CURSOR"
    assert page(client)["total_retained"] == 2


@pytest.mark.parametrize("params", [
    {"decision": "allow"}, {"risk": "NONE"}, {"start": "2026-01-01"}, {"end": "2026-01-01T00:00:00"},
    {"start": "2026-02-30T00:00:00Z"}, {"end": "2026-01-01T00:00:00.0000001Z"},
    {"start": NOW.isoformat(), "end": NOW.isoformat()}, {"start": "0001-01-01T00:00:00+01:00"},
    {"start": NOW.isoformat(), "end": (NOW - timedelta(hours=1)).isoformat()},
    {"q": ""}, {"q": "private" * 10}, {"q": "x\x00"}, {"q": "two words"},
    {"sort": "timestamp"}, {"include_counts": "yes"}, {"limit": 101},
])
def test_reject_invalid_history(client, params):
    response = client.get("events", headers=DASH, params=params)
    assert response.status_code == 422
    assert response.json() == {"request_id": response.headers["x-request-id"], "error": {"code": "INVALID_REQUEST"}}


def test_authority_and_duplicate_fields(client):
    seed(client, [row(1)])
    url = "events?include_counts=true&q=fixture"
    assert client.get(url + "&q=fixture", headers=DASH).status_code == 400
    for headers, status in (({}, 401), (SCAN, 403), (DASH, 200)):
        response = client.get(url, headers=headers)
        assert response.status_code == status
        if not headers:
            continue
        grant = client.post("auth/login", headers=headers, json={}).json()
        auth = {"Authorization": "Bearer " + grant["token"]}
        response = client.get(url, headers=auth)
        assert response.status_code == status
        assert ("total_matching" in response.json()) == (status == 200)
        assert client.post("auth/logout", headers=auth, json={}).status_code == 200
        assert client.get(url, headers=auth).status_code == 401
