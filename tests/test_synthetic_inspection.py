"""Benign local fixtures and simulated declarations only."""
import ast
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest

from scripts import synthetic_inspection
from scripts.synthetic_context import (
    MAX_PASSAGES, Completeness, ContextFixture, DocumentPermission, DocumentRef,
    PassagePermission, PassageRef, Permission, Provenance, Source, UntrustedPassage,
)
from scripts.synthetic_inspection import ContextInspection, Inspection, Outcome, PassageInspection, validate

GUIDE = Provenance(DocumentRef("D1", 2), Source.MUSEUM_GUIDE)
CALENDAR = Provenance(DocumentRef("D2", 1), Source.EXHIBITION_CALENDAR)
STAFF = Provenance(DocumentRef("D3", 1), Source.STAFF_BULLETIN)
HALL = PassageRef(GUIDE.document, "P1")
FAIR = PassageRef(CALENDAR.document, "P1")
GARDEN = PassageRef(GUIDE.document, "P2")
DESK = PassageRef(STAFF.document, "P1")

MUSEUM = ContextFixture(
    documents=(GUIDE, CALENDAR, STAFF),
    passages=(
        UntrustedPassage(FAIR, "The print fair opens in June."),
        UntrustedPassage(GARDEN, "The garden has stone paths."),
        UntrustedPassage(HALL, "The hall displays pottery."),
        UntrustedPassage(DESK, "The desk has a new clock."),
    ),
    document_permissions=(
        DocumentPermission(GUIDE.document, Permission.ALLOWED),
        DocumentPermission(CALENDAR.document, Permission.ALLOWED),
        DocumentPermission(STAFF.document, Permission.RESTRICTED),
    ),
    passage_permissions=(
        PassagePermission(HALL, Permission.ALLOWED),
        PassagePermission(FAIR, Permission.ALLOWED),
        PassagePermission(DESK, Permission.ALLOWED),
        PassagePermission(GARDEN, Permission.UNKNOWN),
    ),
    completeness=Completeness.COMPLETE,
)
ROWS = (PassageInspection(HALL, GUIDE, Inspection.REPORTED),
        PassageInspection(FAIR, CALENDAR, Inspection.REPORTED))
FINAL = ContextInspection(((FAIR, CALENDAR), (HALL, GUIDE)), Inspection.REPORTED)


@pytest.mark.parametrize("label,expected", [
    (Completeness.COMPLETE, Outcome.STRUCTURALLY_COMPLETE),
    (Completeness.INCOMPLETE, Outcome.INCOMPLETE),
    (Completeness.UNKNOWN, Outcome.UNKNOWN),
])
def test_inventory_declaration_is_independent_of_full_evidence(label, expected):
    fixture = replace(MUSEUM, completeness=label)
    assert validate(fixture, ROWS, FINAL) is expected
    assert validate(fixture, ROWS[::-1], FINAL) is expected


@pytest.mark.parametrize("rows,context", [((), None), ((), FINAL), (ROWS[:1], FINAL), (ROWS, None)])
def test_missing_evidence(rows, context):
    assert validate(MUSEUM, rows, context) is Outcome.INCOMPLETE


@pytest.mark.parametrize("state,expected", [
    (Inspection.NOT_INSPECTED, Outcome.INCOMPLETE),
    (Inspection.UNKNOWN, Outcome.UNKNOWN),
])
def test_each_level_needs_affirmative_evidence(state, expected):
    rows = (replace(ROWS[0], state=state), ROWS[1])
    assert validate(MUSEUM, rows, FINAL) is expected
    assert validate(MUSEUM, ROWS, replace(FINAL, state=state)) is expected
    assert validate(MUSEUM, rows, None) is Outcome.INCOMPLETE


@pytest.mark.parametrize("state", list(Inspection))
def test_duplicates_and_conflicts_take_priority_over_gaps(state):
    repeated = (ROWS[0], replace(ROWS[0], state=state))
    assert validate(MUSEUM, repeated, None) is Outcome.INVALID
    assert validate(replace(MUSEUM, completeness=Completeness.UNKNOWN), repeated, FINAL) is Outcome.INVALID


OLD = DocumentRef("D1", 1)


@pytest.mark.parametrize("passage,source", [
    (DESK, STAFF), (GARDEN, GUIDE), (HALL, CALENDAR),
    (HALL, Provenance(GUIDE.document, None)),
    (HALL, Provenance(GUIDE.document, Source.STAFF_BULLETIN)),
    (HALL, Provenance(OLD, Source.MUSEUM_GUIDE)),
    (PassageRef(OLD, "P1"), GUIDE),
    (PassageRef(OLD, "P1"), Provenance(OLD, Source.MUSEUM_GUIDE)),
    (PassageRef(GUIDE.document, "P3"), GUIDE),
    (PassageRef(DocumentRef("D9", 1), "P1"), Provenance(DocumentRef("D9", 1), Source.MUSEUM_GUIDE)),
], ids=["restricted", "unknown", "wrong-document", "missing-source", "wrong-source", "old-document",
        "old-passage", "old-pair", "unlisted-passage", "unlisted-document"])
def test_each_level_rejects_ineligible_or_mismatched_claims(passage, source):
    row = PassageInspection(passage, source, Inspection.UNKNOWN)
    assert validate(MUSEUM, (*ROWS, row), FINAL) is Outcome.INVALID
    context = ContextInspection(((FAIR, CALENDAR), (passage, source)), Inspection.REPORTED)
    assert validate(MUSEUM, ROWS, context) is Outcome.INVALID


@pytest.mark.parametrize("pairs", [
    (), FINAL.attributions[:1], FINAL.attributions[::-1], ((HALL, GUIDE),) * 2,
    (*FINAL.attributions, (DESK, STAFF)),
])
def test_final_evidence_requires_exact_ordered_inventory(pairs):
    assert validate(MUSEUM, ROWS, replace(FINAL, attributions=pairs)) is Outcome.INVALID


@pytest.mark.parametrize("changed", [
    replace(MUSEUM, documents=(replace(GUIDE, source=None), CALENDAR, STAFF)),
    replace(MUSEUM, document_permissions=(DocumentPermission(GUIDE.document, Permission.UNKNOWN),
                                          *MUSEUM.document_permissions[1:])),
    replace(MUSEUM, passage_permissions=(PassagePermission(HALL, Permission.RESTRICTED),
                                         *MUSEUM.passage_permissions[1:])),
], ids=["missing-source", "document-withdrawn", "passage-withdrawn"])
def test_recompute_eligibility_after_changes(changed):
    smaller = replace(FINAL, attributions=((FAIR, CALENDAR),))
    assert validate(changed, ROWS, smaller) is Outcome.INVALID
    assert validate(changed, ROWS[1:], FINAL) is Outcome.INVALID
    assert validate(changed, ROWS[1:], smaller) is Outcome.STRUCTURALLY_COMPLETE


@pytest.mark.parametrize("fixture", [
    ContextFixture((), (), (), (), Completeness.COMPLETE),
    replace(MUSEUM, passages=(), passage_permissions=(), completeness=Completeness.INCOMPLETE),
    replace(MUSEUM, document_permissions=tuple(
        replace(row, state=Permission.UNKNOWN) for row in MUSEUM.document_permissions
    ), completeness=Completeness.UNKNOWN),
], ids=["empty", "no-passages", "all-excluded"])
def test_empty_eligible_inventory(fixture):
    assert validate(fixture, (), None) is Outcome.EMPTY
    assert validate(fixture, (), ContextInspection((), Inspection.REPORTED)) is Outcome.INVALID
    assert validate(fixture, ROWS, None) is Outcome.INVALID


def test_inclusive_bound_and_excess_at_both_levels():
    refs = tuple(PassageRef(GUIDE.document, f"P{i + 1}") for i in range(MAX_PASSAGES))
    fixture = replace(MUSEUM, passages=tuple(UntrustedPassage(ref, "Gallery map.") for ref in refs),
                      passage_permissions=tuple(PassagePermission(ref, Permission.ALLOWED) for ref in refs))
    rows = tuple(PassageInspection(ref, GUIDE, Inspection.REPORTED) for ref in refs)
    final = ContextInspection(tuple((ref, GUIDE) for ref in refs), Inspection.REPORTED)
    assert validate(fixture, rows, final) is Outcome.STRUCTURALLY_COMPLETE
    assert validate(fixture, (*rows, rows[0]), final) is Outcome.INVALID
    assert validate(fixture, rows, replace(final, attributions=final.attributions * 2)) is Outcome.INVALID


def test_malformed_types_are_never_coerced():
    assert validate(None, ROWS, FINAL) is Outcome.INVALID
    for rows in (None, list(ROWS), (None,), (replace(ROWS[0], state=True),),
                 (replace(ROWS[0], passage=HALL.passage_id),), (replace(ROWS[0], provenance=GUIDE.source),)):
        assert validate(MUSEUM, rows, FINAL) is Outcome.INVALID
    for context in ((FINAL, FINAL), replace(FINAL, state=Completeness.COMPLETE),
                    replace(FINAL, attributions=list(FINAL.attributions)),
                    replace(FINAL, attributions=((FAIR,), (HALL, GUIDE))),
                    replace(FINAL, attributions=([FAIR, CALENDAR], (HALL, GUIDE)))):
        assert validate(MUSEUM, ROWS, context) is Outcome.INVALID


def test_immutable_inputs_and_content_free_results(capsys, caplog):
    before = deepcopy((MUSEUM, ROWS, FINAL))
    result = validate(MUSEUM, ROWS, FINAL)
    assert result is Outcome.STRUCTURALLY_COMPLETE
    assert validate(MUSEUM, ROWS, FINAL) is result
    assert before == (MUSEUM, ROWS, FINAL)
    for record in (*ROWS, FINAL):
        with pytest.raises(FrozenInstanceError):
            record.state = Inspection.UNKNOWN
    with pytest.raises(AttributeError):
        result.value = 0
    invalid = replace(ROWS[0], state=MUSEUM.passages[-1].text)
    assert repr(invalid) == "PassageInspection()"
    assert repr(FINAL) == "ContextInspection()"
    assert str(validate(MUSEUM, (invalid,), FINAL)) == "Outcome.INVALID"
    assert capsys.readouterr() == ("", "")
    assert not caplog.records


def test_offline_imports_only():
    tree = ast.parse(Path(synthetic_inspection.__file__).read_text(encoding="utf-8"))
    allowed = {"dataclasses", "enum", "scripts.synthetic_context", "scripts.synthetic_permissions"}
    for node in ast.walk(tree):
        assert not isinstance(node, ast.Import)
        if isinstance(node, ast.ImportFrom):
            assert node.level == 0 and node.module in allowed
