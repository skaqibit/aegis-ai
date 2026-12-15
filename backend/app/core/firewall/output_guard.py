"""Whole-response inspection only. Never return response bytes or matching values."""
from dataclasses import dataclass, field
from time import perf_counter_ns

from .normalization import validate
from .schemas import Decision, PublicResult, Reason, Risk, Status

MAX_OUTPUT = 16384


@dataclass(frozen=True)
class OutputGuardResult(PublicResult):
    decision: Decision
    risk: Risk
    reason_codes: tuple[Reason, ...]
    summary: str
    detector_status: Status
    policy_version: int
    latency_ms: float


@dataclass(frozen=True)
class OutputGuard:
    protected: tuple[str, ...] = field(repr=False)
    version: int = 1

    def __post_init__(self) -> None:
        if (type(self.version) is not int or not 1 <= self.version <= 999999
                or type(self.protected) is not tuple or not 1 <= len(self.protected) <= 64
                or any(validate(value, 256) for value in self.protected)):
            raise ValueError("Invalid output policy")

    def inspect(self, response: str) -> OutputGuardResult:
        start = perf_counter_ns()
        error = validate(response, MAX_OUTPUT)
        if error:
            reason = (Reason.OUTPUT_LIMIT_EXCEEDED if error is Reason.INPUT_LIMIT_EXCEEDED
                      else Reason.OUTPUT_INVALID)
            decision, risk, status = Decision.BLOCK, Risk.HIGH, Status.SKIPPED
        elif any(value in response for value in self.protected):
            reason = Reason.PROTECTED_OUTPUT_DETECTED
            decision, risk, status = Decision.BLOCK, Risk.CRITICAL, Status.AVAILABLE
        else:
            reason = Reason.OUTPUT_CLEAR
            decision, risk, status = Decision.ALLOW, Risk.LOW, Status.AVAILABLE
        summary = ("No configured literal found." if decision is Decision.ALLOW
                   else "Response withheld.")
        return OutputGuardResult(decision, risk, (reason,), summary, status, self.version,
                                 (perf_counter_ns() - start) / 1e6)
