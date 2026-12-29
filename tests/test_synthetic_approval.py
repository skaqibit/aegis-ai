"""Single assessments of fictional M25-B declarations, without an application or tools."""
import ast
import builtins
from dataclasses import FrozenInstanceError, replace
import io
import os
from pathlib import Path
import socket
import sqlite3

import pytest

from scripts import synthetic_approval
from scripts.synthetic_actions import (
    Action, ActionFixture, ActionProposal, ApprovalRequirement, ApprovalState, MockLabel,
    NoteSection, Permission, Purpose, ResourceRef,
)
from scripts.synthetic_approval import ApprovalOutcome as Outcome, assess

READ = ActionProposal("A1", Action.READ_SAMPLE_NOTE, ResourceRef("N1", 2),
                      (NoteSection.HEADING,), Purpose.PRACTICE)
EDIT = ActionProposal("A2", Action.PROPOSE_MOCK_RECORD_EDIT, ResourceRef("R1", 3),
                      MockLabel.BLUE, Purpose.DEMONSTRATION)
NOTE = ActionFixture(READ, Permission.ALLOWED, ApprovalRequirement.NOT_REQUIRED, ApprovalState.UNKNOWN, 1, 1)
MOCK = ActionFixture(EDIT, Permission.ALLOWED, ApprovalRequirement.REQUIRED, ApprovalState.APPROVED, 999, 1)


def test_distinct_read_and_declared_approval_outcomes():
    assert assess(READ, NOTE, expected_policy_revision=1) is Outcome.READ_APPROVAL_NOT_REQUIRED
    extra = replace(NOTE, approval_state=ApprovalState.APPROVED)
    assert assess(READ, extra, expected_policy_revision=1) is Outcome.READ_APPROVAL_NOT_REQUIRED
    assert assess(EDIT, MOCK, expected_policy_revision=999) is Outcome.APPROVAL_DECLARED
    required = replace(extra, approval_requirement=ApprovalRequirement.REQUIRED)
    assert assess(READ, required, expected_policy_revision=1) is Outcome.APPROVAL_DECLARED


def test_proposal_alone_supplies_no_declarations():
    assert assess(EDIT, None, expected_policy_revision=999) is Outcome.MISSING_DECLARATIONS


@pytest.mark.parametrize("field", ["permission", "approval_requirement", "approval_state", "policy_revision"])
def test_individual_missing_fields_are_rejected_by_m25b(field):
    values = dict(proposal=EDIT, permission=Permission.ALLOWED, approval_requirement=ApprovalRequirement.REQUIRED,
                  approval_state=ApprovalState.APPROVED, policy_revision=999, budget=1)
    del values[field]
    with pytest.raises(TypeError):
        ActionFixture(**values)
    with pytest.raises(ValueError):
        ActionFixture(**values, **{field: None})


@pytest.mark.parametrize("changed", [
    replace(EDIT, proposal_id="A3"),
    replace(EDIT, resource=ResourceRef("R2", 3)),
    replace(EDIT, resource=ResourceRef("R1", 4)),
    replace(EDIT, parameters=MockLabel.GREEN),
    replace(EDIT, purpose=Purpose.PRACTICE),
    replace(READ, proposal_id="A2", purpose=Purpose.DEMONSTRATION),
], ids=["proposal", "resource", "revision", "label", "purpose", "action"])
def test_full_proposal_must_match(changed):
    assert assess(changed, MOCK, expected_policy_revision=999) is Outcome.PROPOSAL_MISMATCH


def test_note_sections_are_part_of_the_reference():
    changed = replace(READ, parameters=(NoteSection.HEADING, NoteSection.SUMMARY))
    assert assess(READ, replace(NOTE, proposal=changed), expected_policy_revision=1) is Outcome.PROPOSAL_MISMATCH


def test_agreement_cannot_identify_reused_labels():
    changed = replace(EDIT, parameters=MockLabel.GREEN)
    relabeled = replace(MOCK, proposal=changed)
    # No independent history of what a person saw exists in these records.
    assert assess(changed, relabeled, expected_policy_revision=999) is Outcome.APPROVAL_DECLARED


@pytest.mark.parametrize("expected,outcome", [
    (None, Outcome.REVISION_UNRESOLVED), (1, Outcome.REVISION_MISMATCH),
    (998, Outcome.REVISION_MISMATCH), (999, Outcome.APPROVAL_DECLARED),
])
def test_expected_policy_revision_is_independent(expected, outcome):
    assert assess(EDIT, MOCK, expected_policy_revision=expected) is outcome


@pytest.mark.parametrize("invalid", [True, False, 0, -1, 1000, 1.0, "1"])
def test_expected_revision_is_strict(invalid):
    assert assess(READ, NOTE, expected_policy_revision=invalid) is Outcome.INVALID


@pytest.mark.parametrize("proposal,fixture", [(None, NOTE), (NOTE, READ), (EDIT, "sample note"), (READ, (NOTE,))])
def test_only_explicit_records_are_accepted(proposal, fixture):
    assert assess(proposal, fixture, expected_policy_revision=1) is Outcome.INVALID


@pytest.mark.parametrize("state", list(ApprovalState))
def test_restriction_precedes_approval_and_other_gaps(state):
    restricted = replace(MOCK, permission=Permission.RESTRICTED, approval_state=state)
    assert assess(EDIT, restricted, expected_policy_revision=999) is Outcome.RESTRICTED
    assert assess(EDIT, replace(restricted, budget=0), expected_policy_revision=None) is Outcome.RESTRICTED


@pytest.mark.parametrize("changes,outcome", [
    ({"permission": Permission.UNKNOWN}, Outcome.PERMISSION_UNKNOWN),
    ({"budget": 0}, Outcome.ZERO_BUDGET),
    ({"approval_requirement": ApprovalRequirement.UNKNOWN}, Outcome.REQUIREMENT_UNKNOWN),
    ({"approval_requirement": ApprovalRequirement.NOT_REQUIRED}, Outcome.REQUIREMENT_CONFLICT),
])
def test_declared_approval_cannot_fill_other_gaps(changes, outcome):
    assert assess(EDIT, replace(MOCK, **changes), expected_policy_revision=999) is outcome


@pytest.mark.parametrize("state,outcome", [
    (ApprovalState.UNKNOWN, Outcome.APPROVAL_UNKNOWN),
    (ApprovalState.PENDING, Outcome.APPROVAL_PENDING),
    (ApprovalState.REJECTED, Outcome.APPROVAL_WITHHELD),
    (ApprovalState.CANCELLED, Outcome.APPROVAL_WITHHELD),
    (ApprovalState.EXPIRED, Outcome.APPROVAL_WITHHELD),
])
def test_required_approval_must_be_explicit(state, outcome):
    for source in (NOTE, MOCK):
        fixture = replace(source, approval_requirement=ApprovalRequirement.REQUIRED, approval_state=state)
        assert assess(source.proposal, fixture, expected_policy_revision=source.policy_revision) is outcome


@pytest.mark.parametrize("state", [
    ApprovalState.REJECTED, ApprovalState.CANCELLED, ApprovalState.EXPIRED, ApprovalState.PENDING,
])
def test_read_exemption_never_erases_an_objection_or_pending_review(state):
    outcome = assess(READ, replace(NOTE, approval_state=state), expected_policy_revision=1)
    assert outcome is (Outcome.APPROVAL_PENDING if state is ApprovalState.PENDING else Outcome.APPROVAL_WITHHELD)


def test_unknown_requirement_is_not_an_exemption():
    unresolved = replace(NOTE, approval_requirement=ApprovalRequirement.UNKNOWN)
    assert assess(READ, unresolved, expected_policy_revision=1) is Outcome.REQUIREMENT_UNKNOWN


def test_repeated_assessment_returns_only_a_fixed_enum_and_preserves_input():
    original = replace(MOCK, proposal=replace(EDIT, resource=replace(EDIT.resource)))
    result = assess(EDIT, MOCK, expected_policy_revision=999)
    assert type(result) is Outcome and result is Outcome.APPROVAL_DECLARED
    assert assess(replace(EDIT), original, expected_policy_revision=999) is result
    assert assess(EDIT, MOCK, expected_policy_revision=999) is result
    assert MOCK == original and MOCK.budget == 1
    with pytest.raises(FrozenInstanceError):
        MOCK.budget = 0
    with pytest.raises(AttributeError):
        result.value = 0
    for outcome in Outcome:
        assert type(outcome.value) is int
        assert str(outcome) == f"ApprovalOutcome.{outcome.name}"
        assert repr(outcome) == f"<ApprovalOutcome.{outcome.name}: {outcome.value}>"


def test_selected_io_guards_and_quiet_diagnostics(monkeypatch, capsys, caplog):
    def unexpected_io(*args, **kwargs):
        raise AssertionError("Unexpected I/O during assessment")

    with monkeypatch.context() as guard:
        for module, name in ((builtins, "open"), (io, "open"), (os, "open"), (sqlite3, "connect"),
                             (socket, "socket"), (socket, "getaddrinfo"), (socket, "create_connection")):
            guard.setattr(module, name, unexpected_io)
        assert assess(EDIT, MOCK, expected_policy_revision=999) is Outcome.APPROVAL_DECLARED
        assert assess(READ, MOCK, expected_policy_revision=999) is Outcome.PROPOSAL_MISMATCH
        assert assess(EDIT, None, expected_policy_revision=999) is Outcome.MISSING_DECLARATIONS
        assert str(assess("mock record", MOCK, expected_policy_revision=999)) == "ApprovalOutcome.INVALID"
    assert capsys.readouterr() == ("", "")
    assert not caplog.records


def test_only_enum_and_accepted_records_are_imported():
    tree = ast.parse(Path(synthetic_approval.__file__).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        assert not isinstance(node, ast.Import)
        if isinstance(node, ast.ImportFrom):
            assert node.level == 0 and node.module in {"enum", "scripts.synthetic_actions"}
