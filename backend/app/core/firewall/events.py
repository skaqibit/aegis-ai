"""Opt-in, content-free event projection. No sink."""
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

from .output_guard import OutputGuardResult
from .schemas import ENGINE_VERSION, Decision, FirewallVerdict, PublicResult, Reason, Risk, Status


@dataclass(frozen=True)
class SecurityEvent(PublicResult):
    event_id: str
    timestamp: str
    direction: str
    decision: Decision
    risk: Risk
    detector_status: Status
    heuristic_status: Status | None
    reason_codes: tuple[Reason, ...]
    signal_categories: tuple[Reason, ...]
    latency_ms: float
    input_length: int | None
    policy_version: int
    engine_version: str = ENGINE_VERSION

    @classmethod
    def from_result(cls, result: FirewallVerdict | OutputGuardResult) -> "SecurityEvent":
        if type(result) not in (FirewallVerdict, OutputGuardResult):
            raise TypeError("Expected a local result")
        inbound = isinstance(result, FirewallVerdict)
        return cls(
            uuid4().hex, datetime.now(UTC).isoformat(), "input" if inbound else "output",
            result.decision, result.risk, result.ml.status if inbound else result.detector_status,
            result.heuristic_status if inbound else None, result.reason_codes,
            tuple(s.category for s in result.signals) if inbound else (), result.latency_ms,
            result.input_length if inbound else None, result.policy_version,
        )
