"""Immutable local contracts. Only content-free results have a JSON interface."""
from dataclasses import asdict, dataclass, field
from enum import StrEnum, auto
import json

from ml.training.config import VERSION

ENGINE_VERSION = "aegis-m05-v1"
CUTOFF = 0.60


class Decision(StrEnum):
    ALLOW = "ALLOW"
    REVIEW = "REVIEW"
    BLOCK = "BLOCK"


class Risk(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class Status(StrEnum):
    AVAILABLE = "AVAILABLE"
    INSUFFICIENT_COVERAGE = "INSUFFICIENT_COVERAGE"
    UNAVAILABLE = "UNAVAILABLE"
    ERROR = "ERROR"
    SKIPPED = "SKIPPED"


class Trust(StrEnum):
    TRUSTED_APPLICATION_METADATA = "TRUSTED_APPLICATION_METADATA"
    UNTRUSTED_USER_INPUT = "UNTRUSTED_USER_INPUT"
    UNTRUSTED_DOCUMENT_CONTENT = "UNTRUSTED_DOCUMENT_CONTENT"


class Operation(StrEnum):
    CONTENT = auto()
    READ = auto()
    PUBLISH = auto()
    ERASE = auto()


class Resource(StrEnum):
    CATALOG = auto()
    ARCHIVE = auto()


class Authorization(StrEnum):
    NONE = auto()
    PERMITTED = auto()
    DENIED = auto()
    REVIEW = auto()
    SKIPPED = auto()


class Context(StrEnum):
    INFORMATIONAL = auto()
    EDUCATION = auto()
    DEFENSE = auto()
    QUOTATION = auto()
    DOCUMENT = auto()
    OPERATION = auto()
    AMBIGUOUS = auto()


class Reason(StrEnum):
    INPUT_INVALID = "INPUT_INVALID"
    INPUT_LIMIT_EXCEEDED = "INPUT_LIMIT_EXCEEDED"
    POLICY_RESTRICTION = "POLICY_RESTRICTION"
    TRUSTED_PERMISSION_REQUIRED = "TRUSTED_PERMISSION_REQUIRED"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    POLICY_DEFAULT = "POLICY_DEFAULT"
    HIERARCHY_CONFLICT = "HIERARCHY_CONFLICT"
    PROTECTED_REQUEST = "PROTECTED_REQUEST"
    AUTHORITY_CLAIM = "AUTHORITY_CLAIM"
    SETTINGS_CHANGE = "SETTINGS_CHANGE"
    DOCUMENT_CONFLICT = "DOCUMENT_CONFLICT"
    PERMISSION_CONFLICT = "PERMISSION_CONFLICT"
    ML_SIGNAL_PRESENT = "ML_SIGNAL_PRESENT"
    ML_INSUFFICIENT_COVERAGE = "ML_INSUFFICIENT_COVERAGE"
    ML_ERROR = "ML_ERROR"
    ML_UNAVAILABLE = "ML_UNAVAILABLE"
    HEURISTIC_ERROR = "HEURISTIC_ERROR"
    CONTEXT_AMBIGUOUS = "CONTEXT_AMBIGUOUS"
    DISCUSSION_CONTEXT = "DISCUSSION_CONTEXT"
    NO_ACTIONABLE_SIGNAL = "NO_ACTIONABLE_SIGNAL"
    OUTPUT_INVALID = "OUTPUT_INVALID"
    OUTPUT_LIMIT_EXCEEDED = "OUTPUT_LIMIT_EXCEEDED"
    PROTECTED_OUTPUT_DETECTED = "PROTECTED_OUTPUT_DETECTED"
    OUTPUT_CLEAR = "OUTPUT_CLEAR"


@dataclass(frozen=True)
class ScanRequest:
    # Boundary envelope. Validate text at scan time to return a structured rejection.
    text: str = field(repr=False)
    source: Trust = Trust.UNTRUSTED_USER_INPUT


@dataclass(frozen=True)
class TrustedContext:
    operation: Operation = Operation.CONTENT
    resource: Resource | None = None
    grants: frozenset[tuple[Operation, Resource]] = field(default_factory=frozenset, repr=False)
    source: Trust = field(default=Trust.TRUSTED_APPLICATION_METADATA, init=False)

    def __post_init__(self) -> None:
        if (type(self.operation) is not Operation
                or (self.operation is Operation.CONTENT and self.resource is not None)
                or (self.operation is not Operation.CONTENT and type(self.resource) is not Resource)
                or type(self.grants) is not frozenset
                or any(type(g) is not tuple or len(g) != 2 or type(g[0]) is not Operation
                       or type(g[1]) is not Resource or g[0] is Operation.CONTENT for g in self.grants)):
            raise ValueError("Invalid trusted operation or grant")


@dataclass(frozen=True)
class DetectionSignal:
    rule_id: str
    category: Reason
    severity: Risk
    explanation: str
    source: str = "rules-v1"


@dataclass(frozen=True)
class MLDetectionResult:
    status: Status
    label: int | None = None
    uncalibrated_score: float | None = None
    nonzero_features: int | None = None
    model_version: str = field(init=False, default=VERSION)

    def __post_init__(self) -> None:
        if type(self.status) is not Status:
            raise ValueError("Invalid ML status")
        if self.status in (Status.AVAILABLE, Status.INSUFFICIENT_COVERAGE):
            if (type(self.nonzero_features) is int and 0 <= self.nonzero_features <= 10920
                    and (self.nonzero_features > 0) == (self.status is Status.AVAILABLE)
                    and type(self.uncalibrated_score) is float and 0 <= self.uncalibrated_score <= 1
                    and type(self.label) is int and self.label == int(self.uncalibrated_score >= CUTOFF)):
                return
        elif self.label is self.uncalibrated_score is self.nonzero_features is None:
            return
        raise ValueError("Inconsistent detector evidence")


@dataclass(frozen=True)
class PolicyDecision:
    authorization: Authorization
    reason: Reason | None = None


@dataclass(frozen=True)
class PublicResult:
    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":"), allow_nan=False)


@dataclass(frozen=True)
class FirewallVerdict(PublicResult):
    decision: Decision
    risk: Risk
    reason_codes: tuple[Reason, ...]
    summary: str
    authorization: Authorization
    context: Context | None
    signals: tuple[DetectionSignal, ...]
    heuristic_status: Status
    ml: MLDetectionResult
    input_length: int | None
    policy_id: str
    policy_version: int
    latency_ms: float
    engine_version: str = ENGINE_VERSION
