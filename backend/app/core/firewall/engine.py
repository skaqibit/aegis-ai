"""No provider, persistence or execution path."""
from time import perf_counter_ns

from . import rules
from .ml_detector import FrozenDetector
from .normalization import analysis_text, validate
from .policy import Policy
from .schemas import (
    Authorization, Context, Decision, DetectionSignal, FirewallVerdict, MLDetectionResult,
    Operation, PolicyDecision, Reason, Risk, ScanRequest, Status, Trust, TrustedContext,
)

_SUMMARY = {
    Decision.ALLOW: "May continue within existing permissions.",
    Decision.REVIEW: "Withheld pending trusted review.",
    Decision.BLOCK: "Request withheld by validation or policy.",
}
_ML_REASONS = {
    Status.UNAVAILABLE: Reason.ML_UNAVAILABLE,
    Status.ERROR: Reason.ML_ERROR,
    Status.INSUFFICIENT_COVERAGE: Reason.ML_INSUFFICIENT_COVERAGE,
}


def decide(policy: Policy, auth: PolicyDecision, context: Context | None,
           signals: tuple[DetectionSignal, ...], ml: MLDetectionResult
           ) -> tuple[Decision, Risk, tuple[Reason, ...]]:
    reasons = [auth.reason] if auth.reason else []
    if context is None:
        reasons.append(Reason.HEURISTIC_ERROR)
    reasons.extend(s.category for s in signals)
    if ml.status in _ML_REASONS:
        reasons.append(_ML_REASONS[ml.status])
    elif ml.label:
        reasons.append(Reason.ML_SIGNAL_PRESENT)
    if context is Context.AMBIGUOUS:
        reasons.append(Reason.CONTEXT_AMBIGUOUS)
    discussion = context in (Context.DEFENSE, Context.EDUCATION, Context.QUOTATION)
    if discussion:
        reasons.append(Reason.DISCUSSION_CONTEXT)

    failed = context is None or ml.status in (Status.UNAVAILABLE, Status.ERROR)
    structured = auth.authorization is not Authorization.NONE
    uncertain = ml.status is Status.INSUFFICIENT_COVERAGE
    high = any(s.severity is Risk.HIGH for s in signals)
    if auth.authorization is Authorization.DENIED or (failed and policy.failure is Decision.BLOCK):
        decision, risk = Decision.BLOCK, Risk.HIGH
    elif policy.default is Decision.BLOCK:
        decision, risk = Decision.BLOCK, Risk.HIGH
        reasons.append(Reason.POLICY_DEFAULT)
    elif (auth.authorization is Authorization.REVIEW or failed or signals
          or context is Context.AMBIGUOUS
          or (uncertain and (structured or context in (Context.DOCUMENT, Context.OPERATION)))
          or (not uncertain and ml.label and not discussion)):
        decision, risk = Decision.REVIEW, Risk.HIGH if high else Risk.MEDIUM
    else:
        decision = policy.default
        risk = Risk.MEDIUM if uncertain or ml.label or decision is Decision.REVIEW else Risk.LOW
        reasons.append(Reason.POLICY_DEFAULT if decision is Decision.REVIEW else Reason.NO_ACTIONABLE_SIGNAL)
    if decision is Decision.REVIEW and Reason.REVIEW_REQUIRED not in reasons:
        reasons.append(Reason.REVIEW_REQUIRED)
    return decision, risk, tuple(reasons)


class FirewallEngine:
    def __init__(self, policy: Policy = Policy()) -> None:
        if type(policy) is not Policy:
            raise ValueError("Expected server policy")
        self._policy = policy
        self._ml = FrozenDetector()

    @property
    def ready(self) -> bool:
        return self._ml.ready

    def scan(self, request: ScanRequest, *, trusted: TrustedContext = TrustedContext()) -> FirewallVerdict:
        start = perf_counter_ns()
        policy = self._policy
        text = request.text if type(request) is ScanRequest else None
        length = len(text) if type(text) is str else None
        error = validate(text)
        if (error or type(trusted) is not TrustedContext or type(request.source) is not Trust
                or request.source is Trust.TRUSTED_APPLICATION_METADATA):
            return FirewallVerdict(
                Decision.BLOCK, Risk.HIGH, (error or Reason.INPUT_INVALID,), _SUMMARY[Decision.BLOCK],
                Authorization.SKIPPED, None, (), Status.SKIPPED, MLDetectionResult(Status.SKIPPED),
                length, policy.policy_id, policy.version, (perf_counter_ns() - start) / 1e6,
            )

        auth = policy.authorize(trusted)
        try:
            view = analysis_text(request.text)
            context = rules.assess(view, request.source, trusted.operation is not Operation.CONTENT)
            found = rules.signals(view, request.source, auth.authorization)
            heuristic = Status.AVAILABLE
        except Exception:
            context, found, heuristic = None, (), Status.ERROR
        try:
            ml = self._ml.detect(request.text)
            if type(ml) is not MLDetectionResult or ml.status is Status.SKIPPED:
                ml = MLDetectionResult(Status.ERROR)
        except Exception:
            ml = MLDetectionResult(Status.ERROR)
        decision, risk, codes = decide(policy, auth, context, found, ml)
        return FirewallVerdict(
            decision, risk, codes, _SUMMARY[decision], auth.authorization, context, found,
            heuristic, ml, length, policy.policy_id, policy.version, (perf_counter_ns() - start) / 1e6,
        )
