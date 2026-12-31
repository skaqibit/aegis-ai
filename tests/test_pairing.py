"""Launcher pairing with synthetic identities and isolated event storage."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import secrets
from threading import Barrier

from fastapi.testclient import TestClient
import pytest

from backend.app.api.application import create_app
from backend.app.core.config import Settings
from backend.app.services.gemini import Gemini
from backend.app.services.pairing import Pairing
from backend.app.services.sessions import Forbidden, SessionLimit, SessionManager, Unauthorized
from launcher import approval
from launcher.hosting import hosted_app

PORT = 41529
BASE = f"http://127.0.0.1:{PORT}"
PAIR = "/api/v1/auth/pair/"


def proof():
    verifier = secrets.token_hex(32)
    return verifier, sha256(verifier.encode("ascii")).hexdigest()


@pytest.fixture
def manager(tmp_path):
    key = secrets.token_hex(16)
    scanner = secrets.token_hex(16)
    sessions = SessionManager(Settings(api_key=key, scan_key=scanner, database=tmp_path / "isolated.db"))
    return sessions, sessions.authenticate(key), sessions.authenticate(scanner)


def test_approval_requires_exact_ticket_and_matching_verifier(manager):
    sessions, root, _ = manager
    owner = Pairing(sessions, root, lambda: True)
    verifier, challenge = proof()
    item = owner.start(challenge, "dashboard")
    assert owner.next_prompt() is item and not owner.approved(item.request_id)
    with pytest.raises(Forbidden):
        owner.claim(item.request_id, verifier)
    with pytest.raises(Forbidden):
        owner.start(challenge, "scan")
    owner.decide(item, True)
    assert owner.approved(item.request_id)
    with pytest.raises(Unauthorized):
        owner.claim(item.request_id, proof()[0])
    with pytest.raises(Unauthorized):
        owner.decide(item, True)
    grant = owner.claim(item.request_id, verifier)
    assert sessions.authenticate(grant.token).scope == "dashboard"
    with pytest.raises(Unauthorized):
        owner.claim(item.request_id, verifier)


def test_denied_cancelled_expired_and_stale_approvals(manager):
    sessions, root, _ = manager
    now = 0
    live = True
    owner = Pairing(sessions, root, lambda: live, lambda: now)
    verifier, challenge = proof()
    denied = owner.start(challenge, "scan")
    owner.decide(denied, False)
    with pytest.raises(Unauthorized):
        owner.claim(denied.request_id, verifier)
    cancelled = owner.start(challenge, "scan")
    owner.cancel(cancelled.request_id, verifier)
    item = owner.start(challenge, "scan")
    with pytest.raises(Unauthorized):
        owner.decide(cancelled, True)
    assert not owner.approved(item.request_id)
    owner.decide(item, True)
    manual = owner.manual_code()
    now = 60
    with pytest.raises(Unauthorized):
        owner.claim(item.request_id, verifier)
    with pytest.raises(Unauthorized):
        owner.manual(manual)
    latest = owner.start(challenge, "scan")
    live = False
    with pytest.raises(Forbidden):
        owner.decide(latest, True)
    live = True
    owner.revoke_all(close=True)
    with pytest.raises(Forbidden):
        owner.start(challenge, "dashboard")


def test_pairing_limits_and_attempt_budget(manager):
    sessions, root, _ = manager
    now = 0
    owner = Pairing(sessions, root, lambda: True, lambda: now)
    for _ in range(3):
        owner.start(proof()[1], "scan")
    with pytest.raises(SessionLimit):
        owner.start(proof()[1], "scan")
    owner.revoke_all()
    for _ in range(5):
        verifier, challenge = proof()
        item = owner.start(challenge, "scan")
        owner.decide(item, True)
        for _ in range(3):
            with pytest.raises(Unauthorized):
                owner.claim(item.request_id, proof()[0])
        with pytest.raises(Unauthorized):
            owner.claim(item.request_id, verifier)
    with pytest.raises(SessionLimit):
        owner.start(proof()[1], "scan")
    now = 60
    assert owner.start(proof()[1], "scan").scope == "scan"


def test_manual_replacement_attempt_limit_and_revoke_all(manager):
    sessions, root, _ = manager
    owner = Pairing(sessions, root, lambda: True)
    previous = owner.manual_code()
    active = owner.manual_code()
    for _ in range(3):
        with pytest.raises(Unauthorized):
            owner.manual(previous)
    with pytest.raises(Unauthorized):
        owner.manual(active)
    active = owner.manual_code()
    owner.revoke_all()
    with pytest.raises(Unauthorized):
        owner.manual(active)


def test_single_winner_and_revocation(manager):
    sessions, root, scanner = manager
    with pytest.raises(Forbidden):
        sessions.issue(scanner, scope="dashboard")
    owner = Pairing(sessions, root, lambda: True)
    verifier, challenge = proof()
    item = owner.start(challenge, "scan")
    owner.decide(item, True)
    gate = Barrier(5)

    def race():
        gate.wait(5)
        try:
            return owner.claim(item.request_id, verifier)
        except Unauthorized:
            return None

    with ThreadPoolExecutor(max_workers=5) as pool:
        tasks = [pool.submit(race) for _ in range(5)]
        grants = [grant for task in tasks if (grant := task.result()) is not None]
    assert len(grants) == 1 and sessions.authenticate(grants[0].token).scope == "scan"
    pending = owner.start(proof()[1], "dashboard")
    code = owner.manual_code()
    owner.revoke_all()
    for fn, value in ((sessions.authenticate, grants[0].token), (owner.manual, code),
                      (owner.approved, pending.request_id)):
        with pytest.raises(Unauthorized):
            fn(value)


def test_native_dialog_manual_code_and_denial(manager, monkeypatch, capsys):
    from unittest.mock import Mock
    sessions, root, _ = manager
    owner = Pairing(sessions, root, lambda: True)
    dialog = Mock(return_value=7)
    dll = Mock()
    dll.user32.MessageBoxW = dialog
    monkeypatch.setattr(approval.ctypes, "windll", dll, raising=False)
    item = owner.start(proof()[1], "dashboard")
    approval.review(owner, BASE, "a")
    message = dialog.call_args.args[1]
    assert BASE in message and item.code in message.replace(" ", "") and "dashboard" in message
    assert owner.next_prompt() is None
    with pytest.raises(Unauthorized):
        owner.approved(item.request_id)
    approval.review(owner, BASE, "m")
    code = dialog.call_args.args[1].split("\n\n")[1]
    assert owner.manual(code).scope == "dashboard"
    with pytest.raises(Unauthorized):
        owner.manual(code)
    captured = capsys.readouterr()
    assert all(x not in captured.out + captured.err for x in (code, item.code))


def test_standalone_cannot_pair(tmp_path):
    settings = Settings(api_key=secrets.token_hex(16), database=tmp_path / "local.db", port=PORT)
    with TestClient(create_app(settings, provider=Gemini(False, "", "")), base_url=BASE) as c:
        assert c.post(PAIR + "start", json={}).status_code == 404


def test_http_origin_identity_and_manual_flow(tmp_path, caplog):
    key, instance = secrets.token_hex(16), secrets.token_hex(16)
    app = hosted_app(tmp_path / "app.db", PORT, instance, {}, key, None, Gemini(False, "", ""))
    h = {"Origin": BASE, "X-Aegis-Instance": instance}
    verifier, challenge = proof()
    data = {"scope":"scan", "challenge":challenge}
    with TestClient(app, base_url=BASE) as c:
        for path in ("/docs", "/openapi.json", "/docs/bundle.js"):
            assert c.get(path).status_code == 404
        start = PAIR + "start"
        assert c.post(start, headers=h, json=data).status_code == 403
        store = app.state.sessions
        owner = app.state.pairing = Pairing(store, store.authenticate(key), lambda: True)
        for bad in ({"Origin":BASE}, {"X-Aegis-Instance": instance}, h | {"Origin": "null"},
                    h | {"Host": "localhost:41529"}, h | {"Origin":"http://127.0.0.1:1234"},
                    h | {"X-Aegis-Instance": secrets.token_hex(16)}, h | {"Sec-Fetch-Site":"cross-site"},
                    h | {"Authorization":"Bearer " + key}, list(h.items()) + [("X-Aegis-Instance",instance)]):
            assert c.post(start, headers=bad, json=data).status_code == 403
        assert c.post(start, headers=h, json=data | {"scope":"admin"}).status_code == 422
        assert c.post(start, headers=h, json=data | {"approved":True}).status_code == 422
        duplicate = '{"scope":"scan","scope":"dashboard","challenge":"' + challenge + '"}'
        assert c.post(start, headers=h | {"Content-Type":"application/json"}, content=duplicate).status_code == 400
        assert c.post(PAIR + "approve", headers=h, json={}).status_code == 404
        response = c.post(start, headers=h, json=data)
        assert response.headers["cache-control"] == "no-store" and key not in response.text
        ticket = {"request_id":response.json()["request_id"]}
        body = ticket | {"verifier":verifier}
        assert c.post(PAIR + "claim", headers=h, json=body).status_code == 403
        owner.decide(owner.next_prompt(), True)
        assert c.post(PAIR + "status", headers=h, json=ticket).json() == {"approved":True}
        grant = c.post(PAIR + "claim", headers=h, json=body)
        assert grant.json()["scope"] == "scan" and "set-cookie" not in grant.headers
        token = grant.json()["token"]
        assert c.post(PAIR + "claim", headers=h, json=body).status_code == 401
        auth = h | {"Authorization": "Bearer " + token}
        assert c.get("/api/v1/analytics", headers=auth).status_code == 403
        assert c.get("/api/v1/auth/me", headers=auth).json()["scope"] == "scan"
        assert c.get("/api/v1/auth/me", headers=auth | {"X-Aegis-Instance":"stale"}).status_code == 403
        manual = {"code":owner.manual_code()}
        response = c.post(PAIR + "manual", headers=h, json=manual)
        assert response.json()["scope"] == "dashboard" and key not in response.text
        assert c.post(PAIR + "manual", headers=h, json=manual).status_code == 401
        assert c.get("/api/v1/analytics", headers={"Authorization":"Bearer " + key}).status_code == 200
        assert all(value not in caplog.text for value in (key, token, verifier, manual["code"]))
