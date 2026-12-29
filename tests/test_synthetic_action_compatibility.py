"""Fictional M25 records at the V1 and M24 boundaries. No application startup."""
import builtins
from dataclasses import replace
import io
import logging
import os
import socket
import sqlite3

import pytest
from pydantic import ValidationError

from backend.app.schemas import GenerationBody, ScanBody
from scripts import synthetic_context as context
from scripts.synthetic_actions import (
    Action, ActionFixture, ActionProposal, ApprovalRequirement, ApprovalState, MockLabel,
    Permission, Purpose, ResourceRef,
)
from scripts.synthetic_approval import ApprovalOutcome, assess
from scripts.synthetic_inspection import ContextInspection, Inspection, Outcome, PassageInspection, validate
from scripts.synthetic_permissions import evaluate

EDIT = ActionProposal("A83", Action.PROPOSE_MOCK_RECORD_EDIT, ResourceRef("R42", 5),
                      MockLabel.BLUE, Purpose.DEMONSTRATION)
PENDING = ActionFixture(EDIT, Permission.ALLOWED, ApprovalRequirement.REQUIRED, ApprovalState.PENDING, 6, 1)


@pytest.mark.parametrize("schema,fields", [(ScanBody, {}), (GenerationBody, {"consent": True})])
def test_v1_inputs_cannot_carry_action_declarations(schema: type[ScanBody], fields: dict[str, bool]) -> None:
    body = schema(text="Gallery map", **fields)
    assert assess(EDIT, body, expected_policy_revision=6) is ApprovalOutcome.INVALID
    extras = {"proposal": EDIT.proposal_id, "permission": "ALLOWED", "approval_state": "APPROVED"}
    with pytest.raises(ValidationError) as error:
        schema(text=body.text, **fields, **extras)
    details = error.value.errors(include_input=False)
    assert {(item["loc"], item["type"]) for item in details} == {((key,), "extra_forbidden") for key in extras}


def test_complete_context_supplies_neither_permission_nor_approval() -> None:
    guide = context.Provenance(context.DocumentRef("D42", 5), context.Source.MUSEUM_GUIDE)
    ref = context.PassageRef(guide.document, "P1")
    allowed = context.Permission.ALLOWED
    fixture = context.ContextFixture(
        (guide,), (context.UntrustedPassage(ref, "Gallery map"),),
        (context.DocumentPermission(guide.document, allowed),),
        (context.PassagePermission(ref, allowed),), context.Completeness.COMPLETE,
    )
    result = evaluate(fixture)
    assert result.attributions == ((ref, guide),)
    rows = (PassageInspection(ref, guide, Inspection.REPORTED),)
    final = ContextInspection(result.attributions, Inspection.REPORTED)
    status = validate(fixture, rows, final)
    assert status is Outcome.STRUCTURALLY_COMPLETE
    for evidence in (fixture, result, status):
        assert assess(EDIT, evidence, expected_policy_revision=6) is ApprovalOutcome.INVALID
    with pytest.raises(ValueError, match="^Invalid fictional permission declaration$"):
        replace(PENDING, permission=allowed)
    with pytest.raises(ValueError, match="^Invalid fictional approval declaration$"):
        replace(PENDING, approval_state=status)
    assert assess(EDIT, PENDING, expected_policy_revision=6) is ApprovalOutcome.APPROVAL_PENDING


def test_declared_review_is_only_a_label() -> None:
    declared = replace(PENDING, approval_state=ApprovalState.APPROVED)
    result = assess(EDIT, declared, expected_policy_revision=6)
    assert result is ApprovalOutcome.APPROVAL_DECLARED
    with pytest.raises(AttributeError):
        result.name = "COMPLETED"
    assert not any(hasattr(result, field) for field in ("authorized", "executed", "completed", "proposal"))
    assert assess(EDIT, result, expected_policy_revision=6) is ApprovalOutcome.INVALID
    with pytest.raises(ValueError, match="^Invalid fictional approval declaration$"):
        replace(PENDING, approval_state=result)


def test_failed_declarations_and_rechecks_have_bounded_diagnostics(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture,
) -> None:
    def unexpected_io(*args: object, **kwargs: object) -> None:
        raise AssertionError("Unexpected I/O in fictional declaration checks")

    caplog.set_level(logging.DEBUG)
    with monkeypatch.context() as guard:
        for module, name in ((builtins, "open"), (io, "open"), (os, "open"), (sqlite3, "connect"),
                             (socket, "socket"), (socket, "getaddrinfo"), (socket, "create_connection")):
            guard.setattr(module, name, unexpected_io)
        for field, message in (
            ("permission", "Invalid fictional permission declaration"),
            ("approval_requirement", "Invalid fictional approval declaration"),
            ("approval_state", "Invalid fictional approval declaration"),
            ("policy_revision", "Invalid fictional policy revision"),
            ("budget", "Invalid fictional proposal budget"),
        ):
            with pytest.raises(ValueError) as error:
                replace(PENDING, **{field: "Gallery map"})
            assert error.value.args == (message,)
            assert repr(error.value) == f"ValueError({message!r})"
        for current, expected in (
            (PENDING, ApprovalOutcome.APPROVAL_PENDING),
            (replace(PENDING, approval_state=ApprovalState.EXPIRED), ApprovalOutcome.APPROVAL_WITHHELD),
            (replace(PENDING, budget=0), ApprovalOutcome.ZERO_BUDGET),
        ):
            result = assess(EDIT, current, expected_policy_revision=6)
            assert result is expected
            assert repr((current, result)) == f"(ActionFixture(), <ApprovalOutcome.{expected.name}: {expected.value}>)"
    assert capsys.readouterr() == ("", "")
    assert not caplog.records
