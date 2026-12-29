"""Offline B–D composition with fictional museum records and simulated checks."""
import builtins
from copy import deepcopy
from dataclasses import FrozenInstanceError, fields, replace
import io
import logging
import os
import socket
import sqlite3

import pytest

from scripts.synthetic_context import (
    Completeness, ContextFixture, DocumentPermission, DocumentRef, PassagePermission,
    PassageRef, Permission, Provenance, Source, UntrustedPassage,
)
from scripts.synthetic_inspection import ContextInspection, Inspection, Outcome, PassageInspection, validate
from scripts.synthetic_permissions import Evaluation, evaluate

GUIDE = Provenance(DocumentRef("D11", 3), Source.MUSEUM_GUIDE)
DATES = Provenance(DocumentRef("D22", 1), Source.EXHIBITION_CALENDAR)
STAFF = Provenance(DocumentRef("D33", 2), Source.STAFF_BULLETIN)
MAP = PassageRef(GUIDE.document, "P1")
TALK = PassageRef(DATES.document, "P1")
DESK = PassageRef(STAFF.document, "P1")
ROOM = PassageRef(GUIDE.document, "P7")


@pytest.fixture(autouse=True)
def quiet_calls(capsys, caplog):
    caplog.set_level(logging.DEBUG)
    yield
    assert capsys.readouterr() == ("", "")
    assert not caplog.get_records("call")


def museum() -> ContextFixture:
    return ContextFixture(
        documents=(GUIDE, STAFF, DATES),
        passages=(
            UntrustedPassage(DESK, "The desk roster changes on Thursday."),
            UntrustedPassage(TALK, "The weaving talk starts at noon."),
            UntrustedPassage(ROOM, "The study room has oak tables."),
            UntrustedPassage(MAP, "The map shows two courtyards."),
        ),
        document_permissions=(DocumentPermission(DATES.document, Permission.ALLOWED),
                              DocumentPermission(GUIDE.document, Permission.ALLOWED),
                              DocumentPermission(STAFF.document, Permission.RESTRICTED)),
        passage_permissions=(PassagePermission(MAP, Permission.ALLOWED),
                             PassagePermission(TALK, Permission.ALLOWED),
                             PassagePermission(DESK, Permission.ALLOWED),
                             PassagePermission(ROOM, Permission.UNKNOWN)),
        completeness=Completeness.COMPLETE,
    )


def reported(result: Evaluation) -> tuple[tuple[PassageInspection, ...], ContextInspection]:
    """Simulate reports for a nonempty evaluation, deliberately reversing individual rows."""
    assert result.attributions
    rows = tuple(PassageInspection(ref, source, Inspection.REPORTED)
                 for ref, source in reversed(result.attributions))
    return rows, ContextInspection(result.attributions, Inspection.REPORTED)


def test_only_eligible_metadata_crosses_the_boundary():
    fixture = museum()
    result = evaluate(fixture)
    assert tuple(f.name for f in fields(result)) == (
        "eligible_documents", "attributions", "excluded_documents", "excluded_passages",
    )
    assert result == Evaluation((GUIDE, DATES), ((TALK, DATES), (MAP, GUIDE)), 1, 2)
    rows, final = reported(result)
    assert validate(fixture, rows, final) is Outcome.STRUCTURALLY_COMPLETE
    for ref, source in ((DESK, STAFF), (ROOM, GUIDE)):
        assert not result.matches_attribution(ref, source)
        extra = PassageInspection(ref, source, Inspection.REPORTED)
        assert validate(fixture, (*rows, extra), final) is Outcome.INVALID
        assert validate(fixture, rows, replace(final, attributions=(*final.attributions, (ref, source)))) is Outcome.INVALID


def test_text_stays_in_inputs_and_diagnostics_omit_content():
    fixture = museum()
    result = evaluate(fixture)
    rows, final = reported(result)
    assert fixture.passages[0].text == "The desk roster changes on Thursday."
    assert all(row.text not in repr(fixture) for row in fixture.passages)
    assert repr(result) == "Evaluation(excluded_documents=1, excluded_passages=2)"
    assert all(repr(row) == "PassageInspection()" for row in rows)
    assert repr(final) == "ContextInspection()"
    edited = replace(fixture, passages=tuple(replace(row, text="The fountain is blue.")
                                             for row in fixture.passages))
    assert evaluate(edited) == result
    # References alone cannot authenticate which text was checked.
    assert validate(edited, rows, final) is Outcome.STRUCTURALLY_COMPLETE


def test_invalid_values_have_fixed_diagnostics():
    fixture = museum()
    private = fixture.passages[0]
    with pytest.raises(ValueError, match="^Invalid fictional passage$"):
        replace(private, text=private.text + "\0")
    with pytest.raises(ValueError, match="^Mismatched permission references$"):
        replace(fixture, passage_permissions=fixture.passage_permissions[:-1])
    with pytest.raises(TypeError, match="^Expected a ContextFixture$"):
        evaluate(private)
    rows, final = reported(evaluate(fixture))
    malformed = replace(rows[0], state=private.text)
    assert repr(malformed) == "PassageInspection()"
    assert str(validate(fixture, (malformed,), final)) == "Outcome.INVALID"


@pytest.mark.parametrize("label,expected", [
    (Completeness.INCOMPLETE, Outcome.INCOMPLETE),
    (Completeness.UNKNOWN, Outcome.UNKNOWN),
    (Completeness.COMPLETE, Outcome.STRUCTURALLY_COMPLETE),
])
def test_coverage_cannot_change_inventory_or_permissions(label, expected):
    original = museum()
    result = evaluate(original)
    rows, final = reported(result)
    fixture = replace(original, completeness=label)
    assert evaluate(fixture) == result
    assert validate(fixture, rows, final) is expected
    assert validate(fixture, rows[:-1], final) is Outcome.INCOMPLETE
    assert validate(fixture, rows, None) is Outcome.INCOMPLETE
    uncertain = replace(final, state=Inspection.UNKNOWN)
    assert validate(fixture, rows, uncertain) is (
        Outcome.INCOMPLETE if label is Completeness.INCOMPLETE else Outcome.UNKNOWN
    )


def test_final_order_follows_current_eligible_passages():
    original = museum()
    rows, final = reported(evaluate(original))
    reordered = replace(original, passages=original.passages[::-1])
    result = evaluate(reordered)
    assert result.attributions == ((MAP, GUIDE), (TALK, DATES))
    assert validate(reordered, rows, final) is Outcome.INVALID
    assert validate(reordered, rows, reported(result)[1]) is Outcome.STRUCTURALLY_COMPLETE


@pytest.mark.parametrize("change", ["document", "passage", "missing-source"])
def test_earlier_evidence_cannot_restore_a_withdrawn_passage(change):
    original = museum()
    rows, final = reported(evaluate(original))
    if change == "document":
        first, *rest = original.document_permissions
        changed = replace(original, document_permissions=(replace(first, state=Permission.UNKNOWN), *rest))
    elif change == "passage":
        changed = replace(original, passage_permissions=tuple(
            replace(row, state=Permission.RESTRICTED) if row.passage == TALK else row
            for row in original.passage_permissions
        ))
    else:
        changed = replace(original, documents=(GUIDE, STAFF, replace(DATES, source=None)))
    result = evaluate(changed)
    assert result.attributions == ((MAP, GUIDE),)
    assert not result.matches_attribution(TALK, DATES)
    assert validate(changed, rows, final) is Outcome.INVALID
    assert validate(changed, *reported(result)) is Outcome.STRUCTURALLY_COMPLETE
    assert validate(original, rows, final) is Outcome.STRUCTURALLY_COMPLETE


@pytest.mark.parametrize("change", ["revision", "source"])
def test_changed_attribution_requires_fresh_declarations(change):
    original = museum()
    rows, final = reported(evaluate(original))
    current = (replace(DATES, document=replace(DATES.document, revision=2)) if change == "revision"
               else replace(DATES, source=Source.MUSEUM_GUIDE))
    talk = replace(TALK, document=current.document)
    changed = replace(
        original, documents=(GUIDE, STAFF, current),
        passages=tuple(replace(row, ref=talk) if row.ref == TALK else row for row in original.passages),
        document_permissions=tuple(replace(row, document=current.document) if row.document == DATES.document
                                   else row for row in original.document_permissions),
        passage_permissions=tuple(replace(row, passage=talk) if row.passage == TALK
                                  else row for row in original.passage_permissions),
    )
    result = evaluate(changed)
    assert result.attributions == ((talk, current), (MAP, GUIDE))
    assert not result.matches_attribution(TALK, DATES)
    new_rows, new_final = reported(result)
    assert validate(changed, rows, new_final) is Outcome.INVALID
    assert validate(changed, new_rows, final) is Outcome.INVALID
    assert validate(changed, new_rows, new_final) is Outcome.STRUCTURALLY_COMPLETE


def test_empty_and_fully_excluded_have_no_inspection_targets():
    original = museum()
    excluded = replace(original, document_permissions=tuple(
        replace(row, state=Permission.RESTRICTED) for row in original.document_permissions
    ))
    empty = ContextFixture((), (), (), (), Completeness.COMPLETE)
    assert evaluate(excluded) == Evaluation((), (), 3, 4)
    assert evaluate(empty) == Evaluation((), (), 0, 0)
    for fixture in (empty, excluded):
        assert validate(fixture, (), None) is Outcome.EMPTY
        assert validate(fixture, *reported(evaluate(original))) is Outcome.INVALID


def test_excluded_text_counts_toward_the_fixture_budget():
    original = museum()
    refs = (DESK, TALK, ROOM, MAP, PassageRef(GUIDE.document, "P3"), PassageRef(GUIDE.document, "P4"))
    sizes = (1023, 1024, 1024, 1023, 1, 1)
    passages = tuple(UntrustedPassage(ref, "x" * size) for ref, size in zip(refs, sizes, strict=True))
    extra = tuple(PassagePermission(ref, Permission.ALLOWED) for ref in refs[-2:])
    full = replace(original, passages=passages, passage_permissions=(*original.passage_permissions, *extra))
    result = evaluate(full)
    assert len(result.attributions) == 4 and result.excluded_passages == 2
    assert validate(full, *reported(result)) is Outcome.STRUCTURALLY_COMPLETE
    with pytest.raises(ValueError, match="^Fixture text limit exceeded$"):
        replace(full, passages=(UntrustedPassage(DESK, "x" * 1024), *passages[1:]))


def test_repeated_calls_preserve_frozen_snapshots():
    fixture = museum()
    result = evaluate(fixture)
    rows, final = reported(result)
    before = deepcopy((fixture, result, rows, final))
    for _ in range(3):
        assert evaluate(fixture) == result
        assert validate(fixture, rows, final) is Outcome.STRUCTURALLY_COMPLETE
    assert (fixture, result, rows, final) == before
    for record, name in ((fixture, "passages"), (fixture.passages[0], "text"),
                         (result, "attributions"), (rows[0], "state"), (final, "attributions")):
        with pytest.raises(FrozenInstanceError):
            setattr(record, name, None)


def test_composition_needs_no_file_database_or_network_access(monkeypatch):
    def unexpected_io(*args, **kwargs):
        raise AssertionError("Unexpected I/O in synthetic context checks")

    with monkeypatch.context() as guard:
        for module, name in ((builtins, "open"), (io, "open"), (os, "open"), (sqlite3, "connect"),
                             (socket, "socket"), (socket, "getaddrinfo"), (socket, "create_connection")):
            guard.setattr(module, name, unexpected_io)
        fixture = museum()
        rows, final = reported(evaluate(fixture))
        assert validate(fixture, rows, final) is Outcome.STRUCTURALLY_COMPLETE
        assert validate(fixture, rows, None) is Outcome.INCOMPLETE
        assert validate(fixture, rows * 2, final) is Outcome.INVALID
