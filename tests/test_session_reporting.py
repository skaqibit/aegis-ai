"""Session display counters and precise deadlines at fractional clock readings."""
from math import nextafter

import pytest

from backend.app.core.config import Settings
from backend.app.services.sessions import SessionManager, Unauthorized


@pytest.mark.parametrize("idle,absolute", [(900, 14400), (600, 900)])
def test_fractional_start_bounds_grant_status_and_rotation(idle: int, absolute: int) -> None:
    # (1500.015 + 900) - 1500.015 is slightly greater than 900 in binary64.
    now = 1500.015
    settings = Settings(api_key="D" * 32, session_idle_seconds=idle, session_absolute_seconds=absolute)
    manager = SessionManager(settings, clock=lambda: now)
    grant = manager.issue(manager.authenticate("D" * 32))
    principal = manager.authenticate(grant.token)
    status = manager.status(principal)
    rotated = manager.rotate(principal)
    for report in (grant, status, rotated):
        assert (report.idle_remaining_seconds, report.absolute_remaining_seconds) == (idle, absolute)

    current = manager.authenticate(rotated.token)
    deadline = now + idle
    now += 1.25
    status = manager.status(current)
    assert (status.idle_remaining_seconds, status.absolute_remaining_seconds) == (idle - 1, absolute - 1)
    now = nextafter(deadline, 0.0)
    assert manager.status(current).idle_remaining_seconds == 1
    now = deadline
    with pytest.raises(Unauthorized):
        manager.check(current)


def test_fractional_activity_preserves_the_absolute_deadline() -> None:
    now = 1400.015
    settings = Settings(api_key="D" * 32, session_idle_seconds=900, session_absolute_seconds=1000)
    manager = SessionManager(settings, clock=lambda: now)
    grant = manager.issue(manager.authenticate("D" * 32))
    current = manager.authenticate(grant.token)
    deadline = now + 1000
    now = 1500.015
    manager.check(current, activity=True)
    assert manager.status(current).idle_remaining_seconds == 900
    now = nextafter(deadline, 0.0)
    manager.check(current, activity=True)
    status = manager.status(current)
    assert status.idle_remaining_seconds == status.absolute_remaining_seconds == 1
    now = deadline
    with pytest.raises(Unauthorized):
        manager.check(current, activity=True)
