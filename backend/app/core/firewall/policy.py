"""Trusted configuration and authorization. No classifier or text dependency."""
from dataclasses import dataclass, field

from .schemas import Authorization, Decision, Operation, PolicyDecision, Reason, Resource, TrustedContext


@dataclass(frozen=True)
class Policy:
    policy_id: str = field(default="museum", init=False)
    version: int = 1
    permitted: frozenset[Operation] = frozenset({Operation.READ, Operation.PUBLISH})
    restricted: frozenset[Operation] = frozenset({Operation.ERASE})
    protected: frozenset[Resource] = frozenset({Resource.ARCHIVE})
    review: frozenset[Operation] = frozenset({Operation.PUBLISH})
    failure: Decision = Decision.REVIEW
    default: Decision = Decision.ALLOW

    def __post_init__(self) -> None:
        if (type(self.version) is not int or not 1 <= self.version <= 999999
                or type(self.failure) is not Decision or self.failure is Decision.ALLOW
                or type(self.default) is not Decision):
            raise ValueError("Invalid policy version or action")
        for group in (self.permitted, self.restricted, self.review):
            if type(group) is not frozenset or any(
                type(op) is not Operation or op is Operation.CONTENT for op in group
            ):
                raise ValueError("Invalid operation set")
        if type(self.protected) is not frozenset or any(type(r) is not Resource for r in self.protected):
            raise ValueError("Invalid resource set")

    def authorize(self, trusted: TrustedContext) -> PolicyDecision:
        op = trusted.operation
        if op is Operation.CONTENT:
            return PolicyDecision(Authorization.NONE)
        if op in self.restricted or op not in self.permitted:
            return PolicyDecision(Authorization.DENIED, Reason.POLICY_RESTRICTION)
        if (op, trusted.resource) not in trusted.grants:
            return PolicyDecision(Authorization.DENIED, Reason.TRUSTED_PERMISSION_REQUIRED)
        if op in self.review or trusted.resource in self.protected:
            return PolicyDecision(Authorization.REVIEW, Reason.REVIEW_REQUIRED)
        return PolicyDecision(Authorization.PERMITTED)
