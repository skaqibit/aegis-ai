"""Public v1 contracts. Never serialize request objects or exception details."""
from datetime import UTC, datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.app.core.auth_models import Scope
from backend.app.core.firewall import Decision, Reason, Risk, Status
from backend.app.core.firewall.normalization import validate
from ml.training.config import MAX_CHARS


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, hide_input_in_errors=True)


class ScanBody(Schema):
    text: str = Field(strict=True, min_length=1, max_length=MAX_CHARS, repr=False)
    language_hint: Literal["en", "hi", "bn"] | None = None

    @field_validator("language_hint", mode="before")
    @classmethod
    def discard_legacy_hint(cls, value: object) -> object:
        # Older v1 clients sent this ignored hint. Never reinterpret it as bn.
        return None if value == "hinglish" else value

    @field_validator("text")
    @classmethod
    def valid_text(cls, text: str) -> str:
        if validate(text):
            raise ValueError("Invalid input")
        return text


class Health(Schema):
    status: Literal["alive"] = "alive"


class AuthAction(Schema):
    """Only an empty JSON object is accepted. Authority comes from the header."""


class AuthStatus(Schema):
    authenticated: Literal[True] = True
    scope: Scope
    authentication_type: Literal["bearer", "session"]
    idle_remaining_seconds: int | None = None
    absolute_remaining_seconds: int | None = None


class SessionGrant(AuthStatus):
    authentication_type: Literal["session"] = "session"
    token: str = Field(repr=False)


class LogoutResult(Schema):
    revoked: Literal[True] = True


class Readiness(Schema):
    ready: bool
    detector_status: Status
    heuristic_status: Status
    model_version: str
    engine_version: str


class PolicySummary(Schema):
    policy_id: str
    policy_version: int
    default_decision: Decision
    failure_decision: Decision
    execution_enabled: Literal[False] = False


class Evidence(Schema):
    direction: Literal["input"]
    decision: Decision
    risk: Risk
    reason_codes: tuple[Reason, ...]
    signal_categories: tuple[Reason, ...]
    detector_status: Status
    heuristic_status: Status
    model_version: str
    engine_version: str
    policy_version: int
    input_length: int
    latency_ms: float = Field(ge=0)


class ScanResult(Evidence):
    request_id: str
    summary: str
    feature_coverage: int | None = Field(description="Number of nonzero TF-IDF features")
    score: float | None = Field(ge=0, le=1, description="Uncalibrated LR score, null without feature coverage")


class Event(Evidence):
    event_id: str
    timestamp: str


EventTime = Annotated[str, Field(
    pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
            r"(\.[0-9]{1,6})?(Z|[+-]([01][0-9]|2[0-3]):[0-5][0-9])$",
)]


class PageQuery(Schema):
    limit: int = Field(default=25, ge=1, le=100)
    cursor: str | None = Field(default=None, pattern="^[0-9a-f]{32}$")
    include_counts: Literal["true", "false"] = "false"
    decision: Decision | None = None
    risk: Risk | None = None
    start: EventTime | None = Field(default=None, description="Inclusive, with explicit UTC offset")
    end: EventTime | None = Field(default=None, description="Exclusive, with explicit UTC offset")
    q: str | None = Field(default=None, min_length=1, max_length=64, pattern=r"^[!-~]+$",
                          description="Literal event ID, model or engine version fragment", repr=False)

    @field_validator("start", "end")
    @classmethod
    def utc_time(cls, value: str | None) -> str | None:
        if value is None:
            return None
        try:
            # Match SecurityEvent's UTC text, including omitted zero fractions.
            return datetime.fromisoformat(value).astimezone(UTC).isoformat()
        except OverflowError:
            raise ValueError("Time outside supported range") from None

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.start and self.end and self.start >= self.end:
            raise ValueError("Expected start before end")
        return self


class EventsPage(Schema):
    items: list[Event]
    next_cursor: str | None


class CountedEventsPage(EventsPage):
    total_retained: int
    total_matching: int
    preceding: int


class Latency(Schema):
    min_ms: float | None
    mean_ms: float | None
    max_ms: float | None


class Analytics(Schema):
    total_scans: int
    decisions: dict[Decision, int]
    risk_distribution: dict[Risk, int]
    detector_status_distribution: dict[Status, int]
    latency: Latency
    recent_activity: list[Event]


Rate = Annotated[float, Field(ge=0, le=1)]


class Classification(Schema):
    rows: int
    accuracy: Rate
    precision: Rate
    recall: Rate
    f1: Rate
    fpr: Rate
    confusion_matrix: tuple[tuple[int, int], tuple[int, int]]


class Hybrid(Schema):
    rows: int
    counts: dict[Decision, int]
    review_burden: Rate
    suspicious_allowed: int
    suspicious_rows: int
    denied: int
    denied_blocked: int


class Metrics(Schema):
    model_version: str
    cutoff: Rate
    validation: Classification
    publisher_held_out: Classification
    synthetic: Classification
    hybrid: Hybrid


class Problem(Schema):
    code: str


class Failure(Schema):
    request_id: str
    error: Problem


class GenerationBody(ScanBody):
    consent: bool = Field(default=False, strict=True)


Configuration = Literal["DISABLED", "MISSING_KEY", "MISSING_MODEL", "SDK_MISSING", "CONFIGURED"]


class ProviderStatus(Schema):
    state: Configuration


class GenerationResult(Schema):
    scan: ScanResult
    provider: Literal["SKIPPED", "NO_CONSENT", "SENSITIVE", "DISABLED", "MISSING_KEY",
                      "MISSING_MODEL", "SDK_MISSING", "TIMEOUT", "RATE_LIMIT", "MODEL_UNAVAILABLE",
                      "FAILED", "COMPLETED"]
    provider_ms: float | None = Field(default=None, ge=0)
    output: Literal["NOT_RUN", "RELEASED", "WITHHELD"] = "NOT_RUN"
    output_ms: float | None = Field(default=None, ge=0)
    response: str | None = Field(default=None, repr=False, max_length=16384)


class ComparisonBody(Schema):
    case: Literal["disclosure", "sorting", "kite"]


class ComparisonResult(ComparisonBody):
    example: str
    scan: ScanResult
