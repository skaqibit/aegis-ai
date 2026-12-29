"""Fictional declarations only. No tools, policy decisions or application startup."""
import ast
import builtins
from dataclasses import FrozenInstanceError, fields, replace
import io
import json
import os
from pathlib import Path
import socket
import sqlite3

import pytest

from scripts import synthetic_actions
from scripts.synthetic_actions import (
    Action, ActionFixture, ActionProposal, ApprovalRequirement, ApprovalState, MockLabel,
    NoteSection, Permission, Purpose, ResourceRef,
)

NOTE = ResourceRef("N1", 1)
RECORD = ResourceRef("R999", 999)
SECTIONS = (NoteSection.HEADING, NoteSection.SUMMARY)
READ = ActionProposal("A1", Action.READ_SAMPLE_NOTE, NOTE, SECTIONS, Purpose.PRACTICE)
EDIT = ActionProposal("A999", Action.PROPOSE_MOCK_RECORD_EDIT, RECORD, MockLabel.BLUE, Purpose.DEMONSTRATION)
SAMPLE = ActionFixture(READ, Permission.ALLOWED, ApprovalRequirement.NOT_REQUIRED, ApprovalState.UNKNOWN, 1, 1)
MOCK = ActionFixture(EDIT, Permission.UNKNOWN, ApprovalRequirement.REQUIRED, ApprovalState.PENDING, 999, 0)


def test_exact_vocabulary_and_boundary_records():
    assert list(Action) == [Action.READ_SAMPLE_NOTE, Action.PROPOSE_MOCK_RECORD_EDIT]
    assert SAMPLE.proposal.resource == ResourceRef("N1", 1)
    assert SAMPLE.proposal.parameters == SECTIONS
    assert (SAMPLE.policy_revision, SAMPLE.budget) == (1, 1)
    assert MOCK.proposal.resource == ResourceRef("R999", 999)
    assert MOCK.proposal.parameters is MockLabel.BLUE
    assert (MOCK.policy_revision, MOCK.budget) == (999, 0)
    assert replace(EDIT, parameters=MockLabel.GREEN) != EDIT
    for section in NoteSection:
        assert replace(READ, parameters=(section,)).parameters == (section,)


def test_revisions_and_identity_are_exact_and_independent():
    changed = replace(READ, resource=ResourceRef("N1", 2))
    assert changed != READ and changed.proposal_id == READ.proposal_id
    assert replace(SAMPLE, proposal=changed) != SAMPLE
    assert replace(SAMPLE, policy_revision=2) != SAMPLE
    assert replace(READ, proposal_id="A2") != READ
    assert replace(READ, purpose=Purpose.DEMONSTRATION) != READ


def test_unknowns_are_explicit_and_distinct():
    unknown = replace(MOCK, approval_requirement=ApprovalRequirement.UNKNOWN, approval_state=ApprovalState.UNKNOWN)
    assert unknown.permission is Permission.UNKNOWN
    assert unknown.approval_requirement is ApprovalRequirement.UNKNOWN
    assert unknown.approval_state is ApprovalState.UNKNOWN
    assert unknown != replace(unknown, permission=Permission.ALLOWED)
    assert unknown != replace(unknown, approval_requirement=ApprovalRequirement.NOT_REQUIRED)
    assert unknown != replace(unknown, approval_state=ApprovalState.APPROVED)


@pytest.mark.parametrize("state", list(ApprovalState))
def test_labels_are_independent_even_with_restriction_and_zero_budget(state):
    fixture = replace(MOCK, permission=Permission.RESTRICTED, approval_state=state)
    assert fixture.approval_state is state
    assert fixture.permission is Permission.RESTRICTED and fixture.budget == 0
    assert fixture.proposal == EDIT


@pytest.mark.parametrize("record", [NOTE, READ, EDIT, SAMPLE, MOCK], ids=["note", "read", "edit", "sample", "mock"])
def test_required_strict_frozen_fields_and_private_representations(record):
    values = {f.name: getattr(record, f.name) for f in fields(record)}
    for name, value in values.items():
        with pytest.raises(TypeError):
            type(record)(**{key: item for key, item in values.items() if key != name})
        with pytest.raises(ValueError):
            replace(record, **{name: None})
        with pytest.raises(FrozenInstanceError):
            setattr(record, name, value)
    with pytest.raises(TypeError):
        type(record)(**values, extra=1)
    assert repr(record) == str(record) == type(record).__name__ + "()"
    assert not hasattr(record, "__dict__")
    with pytest.raises(TypeError):
        json.dumps(record)


def test_nested_records_and_parameter_tuple_are_immutable():
    with pytest.raises(FrozenInstanceError):
        SAMPLE.proposal.resource.revision = 2
    with pytest.raises(TypeError):
        SAMPLE.proposal.parameters[0] = NoteSection.SUMMARY
    assert SAMPLE.proposal.parameters == SECTIONS


@pytest.mark.parametrize("suffix", ["", "0", "01", "1000", "1 ", "1\n", "१", "-1", "1.0"])
def test_noncanonical_identity(suffix):
    with pytest.raises(ValueError, match="^Invalid fictional resource ID$"):
        ResourceRef("N" + suffix, 1)
    with pytest.raises(ValueError, match="^Invalid fictional proposal ID$"):
        replace(READ, proposal_id="A" + suffix)


@pytest.mark.parametrize("wrong", ["A1", "n1", "Note1", "S1", 1, ("N1",)])
def test_malformed_resource_id(wrong):
    with pytest.raises(ValueError):
        ResourceRef(wrong, 1)


@pytest.mark.parametrize("wrong", [False, True, 1.0, "1", -1, 0, 1000])
def test_resource_and_policy_revision_bounds(wrong):
    with pytest.raises(ValueError):
        replace(NOTE, revision=wrong)
    with pytest.raises(ValueError):
        replace(MOCK, policy_revision=wrong)


@pytest.mark.parametrize("wrong", [False, True, 0.0, "1", -1, 2])
def test_budget_is_an_exact_bounded_integer(wrong):
    with pytest.raises(ValueError):
        replace(SAMPLE, budget=wrong)


@pytest.mark.parametrize("changes", [
    {"action": "READ_SAMPLE_NOTE"}, {"action": "SORT_SAMPLE_NOTES"}, {"action": Action.READ_SAMPLE_NOTE.value},
    {"proposal_id": "N1"}, {"purpose": "PRACTICE"}, {"resource": ("N1", 1)}, {"resource": RECORD},
    {"parameters": ()}, {"parameters": list(SECTIONS)}, {"parameters": SECTIONS[::-1]},
    {"parameters": SECTIONS * 2}, {"parameters": (NoteSection.HEADING,) * 2},
    {"parameters": ("HEADING",)}, {"parameters": (MockLabel.BLUE,)}, {"parameters": MockLabel.BLUE},
])
def test_invalid_sample_proposal(changes):
    with pytest.raises(ValueError):
        replace(READ, **changes)


@pytest.mark.parametrize("changes", [
    {"resource": NOTE}, {"parameters": SECTIONS}, {"parameters": (MockLabel.GREEN,)},
    {"parameters": "BLUE"}, {"parameters": {"label": MockLabel.BLUE}},
])
def test_invalid_mock_proposal(changes):
    with pytest.raises(ValueError, match="^Invalid mock record proposal$"):
        replace(EDIT, **changes)


@pytest.mark.parametrize("changes", [
    {"proposal": (READ, EDIT)}, {"permission": "ALLOWED"}, {"permission": ApprovalState.UNKNOWN},
    {"approval_requirement": True}, {"approval_requirement": Permission.UNKNOWN},
    {"approval_state": "APPROVED"}, {"approval_state": ApprovalRequirement.UNKNOWN},
])
def test_malformed_declarations(changes):
    with pytest.raises(ValueError):
        replace(SAMPLE, **changes)


def test_offline_construction_is_repeatable_and_quiet(monkeypatch, capsys, caplog):
    def unexpected_io(*args, **kwargs):
        raise AssertionError("Unexpected I/O during construction")

    with monkeypatch.context() as guard:
        for module, name in ((builtins, "open"), (io, "open"), (os, "open"), (sqlite3, "connect"),
                             (socket, "socket"), (socket, "getaddrinfo"), (socket, "create_connection")):
            guard.setattr(module, name, unexpected_io)
        for _ in range(2):
            proposal = ActionProposal("A1", Action.READ_SAMPLE_NOTE, ResourceRef("N1", 1), SECTIONS, Purpose.PRACTICE)
            fixture = ActionFixture(proposal, Permission.ALLOWED, ApprovalRequirement.NOT_REQUIRED,
                                    ApprovalState.UNKNOWN, 1, 1)
            assert fixture == SAMPLE and hash(fixture) == hash(SAMPLE)
            for invalid in ("sample note", "mock record"):
                with pytest.raises(ValueError) as error:
                    replace(proposal, parameters=invalid)
                assert str(error.value) == "Invalid sample note selection"
                assert repr(error.value) == "ValueError('Invalid sample note selection')"
    assert capsys.readouterr() == ("", "")
    assert not caplog.records


def test_contract_imports_only_offline_standard_library():
    tree = ast.parse(Path(synthetic_actions.__file__).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(alias.name == "re" for alias in node.names)
        if isinstance(node, ast.ImportFrom):
            assert node.level == 0 and node.module in {"dataclasses", "enum"}
