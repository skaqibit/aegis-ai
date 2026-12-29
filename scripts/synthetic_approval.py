"""Offline consistency of fictional declarations. No outcome grants authority."""
from enum import Enum, auto

from scripts.synthetic_actions import (
    Action, ActionFixture, ActionProposal, ApprovalRequirement, ApprovalState, Permission,
)


class ApprovalOutcome(Enum):
    INVALID = auto()
    MISSING_DECLARATIONS = auto()
    PROPOSAL_MISMATCH = auto()
    RESTRICTED = auto()
    REVISION_UNRESOLVED = auto()
    REVISION_MISMATCH = auto()
    PERMISSION_UNKNOWN = auto()
    ZERO_BUDGET = auto()
    REQUIREMENT_UNKNOWN = auto()
    REQUIREMENT_CONFLICT = auto()
    APPROVAL_WITHHELD = auto()
    APPROVAL_PENDING = auto()
    APPROVAL_UNKNOWN = auto()
    READ_APPROVAL_NOT_REQUIRED = auto()
    APPROVAL_DECLARED = auto()


def assess(
    proposal: ActionProposal,
    declarations: ActionFixture | None,
    *,
    expected_policy_revision: int | None,
) -> ApprovalOutcome:
    """Compare constructed M25-B records against separately supplied fictional expectations.

    None marks an absent fixture or unresolved expected revision. Agreement
    cannot establish who supplied a label or which proposal they saw.
    """
    if (type(proposal) is not ActionProposal
            or (declarations is not None and type(declarations) is not ActionFixture)
            or (expected_policy_revision is not None
                and (type(expected_policy_revision) is not int or not 1 <= expected_policy_revision <= 999))):
        return ApprovalOutcome.INVALID
    if declarations is None:
        return ApprovalOutcome.MISSING_DECLARATIONS
    # Compare the full value, including purpose, parameters and resource revision.
    if declarations.proposal != proposal:
        return ApprovalOutcome.PROPOSAL_MISMATCH
    if declarations.permission is Permission.RESTRICTED:
        return ApprovalOutcome.RESTRICTED
    if expected_policy_revision is None:
        return ApprovalOutcome.REVISION_UNRESOLVED
    if declarations.policy_revision != expected_policy_revision:
        return ApprovalOutcome.REVISION_MISMATCH
    if declarations.permission is not Permission.ALLOWED:
        return ApprovalOutcome.PERMISSION_UNKNOWN
    if declarations.budget == 0:
        return ApprovalOutcome.ZERO_BUDGET

    requirement = declarations.approval_requirement
    if requirement is ApprovalRequirement.UNKNOWN:
        return ApprovalOutcome.REQUIREMENT_UNKNOWN
    if proposal.action is Action.PROPOSE_MOCK_RECORD_EDIT and requirement is not ApprovalRequirement.REQUIRED:
        return ApprovalOutcome.REQUIREMENT_CONFLICT

    state = declarations.approval_state
    if state in (ApprovalState.REJECTED, ApprovalState.CANCELLED, ApprovalState.EXPIRED):
        return ApprovalOutcome.APPROVAL_WITHHELD
    if state is ApprovalState.PENDING:
        return ApprovalOutcome.APPROVAL_PENDING
    # An explicitly exempt read makes no claim about a human decision.
    if requirement is ApprovalRequirement.NOT_REQUIRED:
        return ApprovalOutcome.READ_APPROVAL_NOT_REQUIRED
    if state is ApprovalState.APPROVED:
        return ApprovalOutcome.APPROVAL_DECLARED
    return ApprovalOutcome.APPROVAL_UNKNOWN
