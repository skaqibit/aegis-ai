"""Offline comparisons of fictional snapshots. No action or approval processing."""
from copy import deepcopy
from dataclasses import replace

import pytest

from scripts.synthetic_actions import (
    Action, ActionFixture, ActionProposal, ApprovalRequirement, ApprovalState, MockLabel,
    NoteSection, Permission, Purpose, ResourceRef,
)
from scripts.synthetic_approval import ApprovalOutcome as Outcome, assess

READ = ActionProposal("A17", Action.READ_SAMPLE_NOTE, ResourceRef("N7", 3),
                      (NoteSection.SUMMARY,), Purpose.PRACTICE)
EDIT = ActionProposal("A17", Action.PROPOSE_MOCK_RECORD_EDIT, ResourceRef("R7", 3),
                      MockLabel.GREEN, Purpose.PRACTICE)
NOTE = ActionFixture(READ, Permission.ALLOWED, ApprovalRequirement.NOT_REQUIRED, ApprovalState.UNKNOWN, 8, 1)
MOCK = ActionFixture(EDIT, Permission.ALLOWED, ApprovalRequirement.REQUIRED, ApprovalState.APPROVED, 8, 1)


# Multiple gaps compete in each row of the documented first-match policy.
@pytest.mark.parametrize("fixture,revision,expected", [
    (None, 0, Outcome.INVALID),
    (None, None, Outcome.MISSING_DECLARATIONS),
    (replace(NOTE, permission=Permission.RESTRICTED), None, Outcome.PROPOSAL_MISMATCH),
    (replace(MOCK, permission=Permission.RESTRICTED), 9, Outcome.RESTRICTED),
    (replace(MOCK, permission=Permission.UNKNOWN), None, Outcome.REVISION_UNRESOLVED),
    (replace(MOCK, permission=Permission.UNKNOWN), 9, Outcome.REVISION_MISMATCH),
    (replace(MOCK, permission=Permission.UNKNOWN, budget=0), 8, Outcome.PERMISSION_UNKNOWN),
    (replace(MOCK, budget=0, approval_requirement=ApprovalRequirement.UNKNOWN), 8, Outcome.ZERO_BUDGET),
    (replace(MOCK, approval_requirement=ApprovalRequirement.UNKNOWN,
             approval_state=ApprovalState.CANCELLED), 8, Outcome.REQUIREMENT_UNKNOWN),
    (replace(MOCK, approval_requirement=ApprovalRequirement.NOT_REQUIRED,
             approval_state=ApprovalState.EXPIRED), 8, Outcome.REQUIREMENT_CONFLICT),
    (replace(MOCK, approval_requirement=ApprovalRequirement.NOT_REQUIRED,
             approval_state=ApprovalState.PENDING), 8, Outcome.REQUIREMENT_CONFLICT),
])
def test_competing_gaps(fixture: ActionFixture | None, revision: int | None, expected: Outcome) -> None:
    assert assess(EDIT, fixture, expected_policy_revision=revision) is expected


@pytest.mark.parametrize("original,initial", [
    (NOTE, Outcome.READ_APPROVAL_NOT_REQUIRED),
    (MOCK, Outcome.APPROVAL_DECLARED),
])
def test_recheck_uses_only_the_supplied_snapshot(original: ActionFixture, initial: Outcome) -> None:
    proposal = original.proposal
    updated = replace(original, policy_revision=9)
    revised = replace(proposal, resource=replace(proposal.resource, revision=4))
    snapshots = (
        (proposal, original, 8, initial),
        (proposal, None, 8, Outcome.MISSING_DECLARATIONS),
        (proposal, replace(original, permission=Permission.RESTRICTED), 8, Outcome.RESTRICTED),
        (proposal, replace(original, approval_state=ApprovalState.CANCELLED), 8, Outcome.APPROVAL_WITHHELD),
        (proposal, replace(original, budget=0), 8, Outcome.ZERO_BUDGET),
        (proposal, original, 9, Outcome.REVISION_MISMATCH),
        (proposal, updated, 9, initial),
        (revised, updated, 9, Outcome.PROPOSAL_MISMATCH),
        (proposal, replace(updated, approval_requirement=ApprovalRequirement.REQUIRED,
                           approval_state=ApprovalState.UNKNOWN), 9, Outcome.APPROVAL_UNKNOWN),
    )
    before = deepcopy(snapshots)
    # Replaying an older snapshot is possible. No clock or ledger supplies freshness.
    for current, fixture, revision, expected in (*snapshots, *reversed(snapshots)):
        assert assess(current, fixture, expected_policy_revision=revision) is expected
    assert snapshots == before
