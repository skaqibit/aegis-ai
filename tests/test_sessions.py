"""Deterministic session boundaries. No network, real secrets or event storage."""
from concurrent.futures import ThreadPoolExecutor
from secrets import token_hex
from threading import Barrier

import pytest
from pydantic import ValidationError

from backend.app.core.auth_models import Principal, SESSION_PREFIX
from backend.app.core.config import Settings
from backend.app.services.sessions import Forbidden, SessionLimit, SessionManager, Unauthorized


class Clock:
    now = 0.0

    def __call__(self):
        return self.now


@pytest.fixture
def state():
    clock = Clock()
    config = Settings(api_key=token_hex(24), scan_key=token_hex(24),
                      session_idle_seconds=10, session_absolute_seconds=25, session_limit_per_scope=2)
    manager = SessionManager(config, clock)
    dashboard = manager.authenticate(config.api_key.get_secret_value())
    scanner = manager.authenticate(config.scan_key.get_secret_value())
    return manager, clock, dashboard, scanner


def test_requires_verified_root_and_retains_no_raw_session(state):
    manager, _, root, _ = state
    with pytest.raises(Forbidden):
        manager.issue(Principal("dashboard"))
    grant = manager.issue(root)
    current = manager.authenticate(grant.token)
    assert grant.token.startswith(SESSION_PREFIX) and len(grant.token) == len(SESSION_PREFIX) + 64
    assert grant.token not in repr(grant) + repr(current) + repr(vars(manager))
    record = manager._records[current.family]
    assert len(record.digest) == 32 and record.digest != grant.token.encode()
    with pytest.raises(Forbidden):
        manager.issue(current)
    for action in (manager.revoke, manager.rotate):
        with pytest.raises(Forbidden):
            action(root)
    with pytest.raises(Unauthorized):
        manager.authenticate(grant.token + "0")


def test_idle_deadline_not_extended_by_status_authentication_or_rotation(state):
    manager, clock, root, _ = state
    first = manager.issue(root)
    clock.now = 9
    old = manager.authenticate(first.token)
    assert manager.status(old).idle_remaining_seconds == 1
    second = manager.rotate(old)
    assert second.idle_remaining_seconds == 1
    new = manager.authenticate(second.token)
    with pytest.raises(Unauthorized):
        manager.authenticate(first.token)
    with pytest.raises(Unauthorized):
        manager.check(old, activity=True)
    clock.now = 10
    for action in (manager.check, manager.status, manager.rotate, manager.revoke):
        with pytest.raises(Unauthorized):
            action(new)
    with pytest.raises(Unauthorized):
        manager.authenticate(second.token)


def test_absolute_deadline_caps_activity_and_rotation(state):
    manager, clock, root, _ = state
    grant = manager.issue(root)
    for clock.now in (8, 16, 24):
        principal = manager.authenticate(grant.token)
        manager.check(principal, activity=True)
        grant = manager.rotate(principal)
        assert grant.absolute_remaining_seconds == 25 - clock.now
    assert grant.idle_remaining_seconds == 1
    clock.now = 25
    with pytest.raises(Unauthorized):
        manager.authenticate(grant.token)


def test_capacity_is_per_scope_and_prunes_expired_sessions(state):
    manager, clock, root, scanner = state
    first = manager.issue(root)
    clock.now = 5
    second = manager.issue(root)
    with pytest.raises(SessionLimit):
        manager.issue(root)
    scan = manager.issue(scanner)
    assert manager.authenticate(first.token).scope == "dashboard"
    clock.now = 10
    manager.issue(root)
    assert manager.authenticate(second.token).scope == "dashboard"
    assert manager.authenticate(scan.token).scope == "scan"
    manager.revoke_all()
    for grant in (second, scan):
        with pytest.raises(Unauthorized):
            manager.authenticate(grant.token)
    last = manager.issue(scanner)
    manager.close()
    with pytest.raises(Unauthorized):
        manager.authenticate(last.token)
    with pytest.raises(Forbidden):
        manager.issue(root)


def test_revoke_all_and_rotation_cannot_resurrect_sessions(state):
    manager, _, root, _ = state
    old = manager.issue(root)
    verified = manager.authenticate(old.token)
    manager.revoke_all()
    with pytest.raises(Unauthorized):
        manager.rotate(verified)
    with pytest.raises(Unauthorized):
        manager.check(verified, activity=True)
    fresh = manager.issue(root)
    with pytest.raises(Unauthorized):
        manager.revoke(verified)
    assert manager.authenticate(fresh.token).scope == "dashboard"


def test_concurrent_rotations_have_exactly_one_winner(state):
    manager, _, _, scanner = state
    original = manager.issue(scanner)
    gate = Barrier(8)

    def attempt():
        verified = manager.authenticate(original.token)
        gate.wait(5)
        try:
            return manager.rotate(verified)
        except Unauthorized:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        tasks = [pool.submit(attempt) for _ in range(8)]
        winners = [grant for task in tasks if (grant := task.result()) is not None]
    assert len(winners) == 1
    assert manager.authenticate(winners[0].token).scope == "scan"
    with pytest.raises(Unauthorized):
        manager.authenticate(original.token)


def test_concurrent_rotation_and_authorized_logout_end_the_family(state):
    manager, _, root, _ = state
    for _ in range(20):
        original = manager.issue(root)
        gate = Barrier(2)

        def attempt(action):
            verified = manager.authenticate(original.token)
            gate.wait(5)
            return action(verified)

        with ThreadPoolExecutor(max_workers=2) as pool:
            rotating = pool.submit(attempt, manager.rotate)
            exiting = pool.submit(attempt, manager.revoke)
            exiting.result()
            try:
                successor = rotating.result()
            except Unauthorized:
                pass  # Revocation acquired the lock first.
            else:
                with pytest.raises(Unauthorized):
                    manager.authenticate(successor.token)
        with pytest.raises(Unauthorized):
            manager.authenticate(original.token)
        assert not manager._records


def test_concurrent_login_cannot_overfill_registry(state):
    manager, _, root, _ = state
    gate = Barrier(6)

    def attempt():
        gate.wait(5)
        try:
            manager.issue(root)
            return True
        except SessionLimit:
            return False

    with ThreadPoolExecutor(max_workers=6) as pool:
        tasks = [pool.submit(attempt) for _ in range(6)]
        assert sum(task.result() for task in tasks) == 2


@pytest.mark.parametrize("limits", [
    {"session_idle_seconds": 0}, {"session_absolute_seconds": 86401},
    {"session_idle_seconds": 30, "session_absolute_seconds": 10},
    {"session_limit_per_scope": 0}, {"session_limit_per_scope": 33},
])
def test_invalid_limits_rejected(limits):
    with pytest.raises(ValidationError):
        Settings(api_key=token_hex(24), **limits)
