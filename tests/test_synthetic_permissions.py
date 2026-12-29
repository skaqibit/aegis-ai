"""Local museum examples for the offline reference evaluator."""
import ast
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest

from scripts import synthetic_permissions
from scripts.synthetic_context import (
    Completeness, ContextFixture, DocumentPermission, DocumentRef, PassagePermission,
    PassageRef, Permission, Provenance, Source, UntrustedPassage,
)
from scripts.synthetic_permissions import Evaluation, evaluate

GUIDE = Provenance(DocumentRef("D1", 2), Source.MUSEUM_GUIDE)
STAFF = Provenance(DocumentRef("D2", 1), Source.STAFF_BULLETIN)
CALENDAR = Provenance(DocumentRef("D3", 1), Source.EXHIBITION_CALENDAR)
HALL = PassageRef(GUIDE.document, "P1")
GARDEN = PassageRef(GUIDE.document, "P2")
DESK = PassageRef(STAFF.document, "P1")
FAIR = PassageRef(CALENDAR.document, "P1")

SINGLE = ContextFixture(
    documents=(GUIDE,),
    passages=(UntrustedPassage(HALL, "The main hall displays ceramics."),),
    document_permissions=(DocumentPermission(GUIDE.document, Permission.ALLOWED),),
    passage_permissions=(PassagePermission(HALL, Permission.ALLOWED),),
    completeness=Completeness.UNKNOWN,
)

MIXED = ContextFixture(
    documents=(GUIDE, STAFF, CALENDAR),
    passages=(
        UntrustedPassage(FAIR, "The book fair takes place in April."),
        *SINGLE.passages,
        UntrustedPassage(DESK, "The desk has a new roster."),
        UntrustedPassage(GARDEN, "The garden has two benches."),
    ),
    document_permissions=(
        DocumentPermission(STAFF.document, Permission.RESTRICTED),
        DocumentPermission(CALENDAR.document, Permission.UNKNOWN),
        *SINGLE.document_permissions,
    ),
    passage_permissions=(
        PassagePermission(GARDEN, Permission.RESTRICTED),
        PassagePermission(DESK, Permission.ALLOWED),
        *SINGLE.passage_permissions,
        PassagePermission(FAIR, Permission.ALLOWED),
    ),
    completeness=Completeness.INCOMPLETE,
)


@pytest.mark.parametrize("document", list(Permission))
@pytest.mark.parametrize("passage", list(Permission))
def test_permission_intersection(document, passage):
    result = evaluate(replace(
        SINGLE,
        document_permissions=(DocumentPermission(GUIDE.document, document),),
        passage_permissions=(PassagePermission(HALL, passage),),
    ))
    if document is not Permission.ALLOWED:
        assert result == Evaluation((), (), 1, 1)
    elif passage is not Permission.ALLOWED:
        assert result == Evaluation((GUIDE,), (), 0, 1)
    else:
        assert result == Evaluation((GUIDE,), ((HALL, GUIDE),), 0, 0)


@pytest.mark.parametrize("label", list(Completeness))
def test_missing_source_excludes_both_levels_regardless_of_completeness(label):
    missing = replace(SINGLE, documents=(Provenance(GUIDE.document, None),), completeness=label)
    assert evaluate(missing) == Evaluation((), (), 1, 1)
    assert evaluate(replace(SINGLE, completeness=label)).matches_attribution(HALL, GUIDE)


def test_mixed_permissions_and_reused_local_ids():
    result = evaluate(MIXED)
    assert result == Evaluation((GUIDE,), ((HALL, GUIDE),), 2, 3)
    assert result.matches_attribution(HALL, GUIDE)
    for claim in ((GARDEN, GUIDE), (DESK, STAFF), (FAIR, CALENDAR), (DESK, GUIDE)):
        assert not result.matches_attribution(*claim)


def test_inventory_order_and_exact_claims_even_between_eligible_documents():
    fixture = replace(MIXED, document_permissions=tuple(
        replace(row, state=Permission.ALLOWED) for row in MIXED.document_permissions
    ))
    result = evaluate(fixture)
    assert result == Evaluation(
        (GUIDE, STAFF, CALENDAR), ((FAIR, CALENDAR), (HALL, GUIDE), (DESK, STAFF)), 0, 1,
    )
    assert result == evaluate(replace(fixture, document_permissions=fixture.document_permissions[::-1],
                                      passage_permissions=fixture.passage_permissions[::-1]))
    old = DocumentRef("D1", 1)
    for claim in (
        (HALL, STAFF),
        (HALL, Provenance(GUIDE.document, Source.STAFF_BULLETIN)),
        (HALL, Provenance(GUIDE.document, None)),
        (HALL, Provenance(old, Source.MUSEUM_GUIDE)),
        (PassageRef(old, "P1"), GUIDE),
        (PassageRef(old, "P1"), Provenance(old, Source.MUSEUM_GUIDE)),
        (PassageRef(GUIDE.document, "P3"), GUIDE),
    ):
        assert not result.matches_attribution(*claim)


def test_redeclared_source_displaces_old_claim_without_proving_authenticity():
    changed = replace(GUIDE, source=Source.EXHIBITION_CALENDAR)
    result = evaluate(replace(SINGLE, documents=(changed,)))
    assert result.matches_attribution(HALL, changed)
    assert not result.matches_attribution(HALL, GUIDE)


@pytest.mark.parametrize("state", [Permission.UNKNOWN, Permission.RESTRICTED])
def test_permission_changes_take_effect_on_reevaluation(state):
    original = evaluate(MIXED)
    revoked = replace(MIXED, document_permissions=tuple(
        replace(row, state=state) if row.document == GUIDE.document else row
        for row in MIXED.document_permissions
    ))
    narrowed = replace(MIXED, passage_permissions=tuple(
        replace(row, state=state) if row.passage == HALL else row
        for row in MIXED.passage_permissions
    ))
    assert evaluate(revoked) == Evaluation((), (), 3, 4)
    assert evaluate(narrowed) == Evaluation((GUIDE,), (), 2, 4)
    assert not evaluate(revoked).matches_attribution(HALL, GUIDE)
    assert not evaluate(narrowed).matches_attribution(HALL, GUIDE)
    assert evaluate(MIXED) == original
    assert original.matches_attribution(HALL, GUIDE)


def test_empty_and_passageless_inventories():
    assert evaluate(ContextFixture((), (), (), (), Completeness.COMPLETE)) == Evaluation((), (), 0, 0)
    assert evaluate(replace(SINGLE, passages=(), passage_permissions=())) == Evaluation((GUIDE,), (), 0, 0)


@pytest.mark.parametrize("collection", ["document_permissions", "passage_permissions"])
def test_missing_declarations_fail_at_contract_boundary(collection):
    with pytest.raises(ValueError, match="^Mismatched permission references$"):
        replace(SINGLE, **{collection: ()})


def test_stale_revision_cannot_enter_evaluation():
    old = DocumentRef("D1", 1)
    with pytest.raises(ValueError, match="^Duplicate or mismatched fixture identity$"):
        replace(SINGLE, documents=(Provenance(old, Source.MUSEUM_GUIDE),))
    with pytest.raises(ValueError, match="^Mismatched permission references$"):
        replace(SINGLE, passage_permissions=(PassagePermission(PassageRef(old, "P1"), Permission.ALLOWED),))


def test_invalid_inputs_are_not_coerced_or_echoed():
    for invalid in (None, MIXED.passages[0], {"text": MIXED.passages[0].text}):
        with pytest.raises(TypeError, match="^Expected a ContextFixture$"):
            evaluate(invalid)


def test_determinism_immutability_and_content_free_results(capsys, caplog):
    before = deepcopy(MIXED)
    result = evaluate(MIXED)
    assert evaluate(MIXED) == result
    assert MIXED == before
    with pytest.raises(FrozenInstanceError):
        result.excluded_documents = 0
    changed = replace(MIXED, passages=tuple(
        replace(row, text="A new display opens in June.") for row in MIXED.passages
    ))
    assert evaluate(changed) == result
    assert repr(result) == "Evaluation(excluded_documents=2, excluded_passages=3)"
    assert capsys.readouterr() == ("", "")
    assert not caplog.records


def test_evaluator_imports_only_contracts_and_dataclasses():
    tree = ast.parse(Path(synthetic_permissions.__file__).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        assert not isinstance(node, ast.Import)
        if isinstance(node, ast.ImportFrom):
            assert node.level == 0 and node.module in {"dataclasses", "scripts.synthetic_context"}
