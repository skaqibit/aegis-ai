"""Invented records only. No authorization, inspection, storage or provider."""
import ast
from dataclasses import FrozenInstanceError, fields, replace
from pathlib import Path

import pytest

from scripts import synthetic_context
from scripts.synthetic_context import (
    Completeness, ContextFixture, DocumentPermission, DocumentRef, PassagePermission,
    PassageRef, Permission, Provenance, Source, UntrustedPassage,
)

GUIDE = DocumentRef("D1", 2)
STAFF = DocumentRef("D2", 1)
CALENDAR = DocumentRef("D3", 1)
HOURS = PassageRef(GUIDE, "P1")
ACCESS = PassageRef(GUIDE, "P2")
MEETING = PassageRef(STAFF, "P1")
EXHIBIT = PassageRef(CALENDAR, "P1")

MUSEUM = ContextFixture(
    documents=(Provenance(GUIDE, Source.MUSEUM_GUIDE), Provenance(STAFF, Source.STAFF_BULLETIN),
               Provenance(CALENDAR, Source.EXHIBITION_CALENDAR)),
    passages=(
        UntrustedPassage(HOURS, "The gallery opens at ten."),
        UntrustedPassage(ACCESS, "The north entrance has a ramp."),
        UntrustedPassage(MEETING, "The gallery team meets on Tuesday."),
        UntrustedPassage(EXHIBIT, "The paper lantern exhibition opens in May."),
    ),
    document_permissions=(DocumentPermission(GUIDE, Permission.ALLOWED),
                          DocumentPermission(STAFF, Permission.RESTRICTED),
                          DocumentPermission(CALENDAR, Permission.UNKNOWN)),
    passage_permissions=(PassagePermission(HOURS, Permission.ALLOWED),
                         PassagePermission(ACCESS, Permission.UNKNOWN),
                         PassagePermission(MEETING, Permission.RESTRICTED),
                         PassagePermission(EXHIBIT, Permission.ALLOWED)),
    completeness=Completeness.INCOMPLETE,
)


def test_separate_metadata_and_content():
    assert HOURS != MEETING and HOURS.passage_id == MEETING.passage_id
    assert MUSEUM.documents[0] == Provenance(HOURS.document, Source.MUSEUM_GUIDE)
    assert MUSEUM.document_permissions[2].state is Permission.UNKNOWN
    assert MUSEUM.passage_permissions[1].state is Permission.UNKNOWN
    original = MUSEUM.passages[0]
    text = "  Cafe\u0301 🏛️\tसंग्रहालय\r\nপ্রদর্শনী  "
    edited = replace(MUSEUM, passages=(replace(original, text=text), *MUSEUM.passages[1:]))
    assert edited.passages[0].text == text
    assert text not in repr(edited) and original.text not in repr(MUSEUM)
    assert edited.documents == MUSEUM.documents
    assert edited.document_permissions == MUSEUM.document_permissions
    assert edited.passage_permissions == MUSEUM.passage_permissions


@pytest.mark.parametrize("label", list(Completeness))
def test_completeness_is_declared_independently_of_missing_source(label):
    fixture = replace(MUSEUM, documents=(*MUSEUM.documents[:2], Provenance(CALENDAR, None)),
                      completeness=label)
    assert fixture.documents[2].source is None
    assert fixture.completeness is label
    assert fixture.document_permissions[2].state is Permission.UNKNOWN


@pytest.mark.parametrize("record", [
    GUIDE, HOURS, MUSEUM.documents[0], MUSEUM.passages[0],
    MUSEUM.document_permissions[0], MUSEUM.passage_permissions[0], MUSEUM,
], ids=lambda record: type(record).__name__)
def test_every_field_required_strict_and_frozen(record):
    values = {f.name: getattr(record, f.name) for f in fields(record)}
    for name in values:
        with pytest.raises(TypeError):
            type(record)(**{k: v for k, v in values.items() if k != name})
        with pytest.raises(ValueError):
            replace(record, **{name: object()})
        with pytest.raises(FrozenInstanceError):
            setattr(record, name, values[name])


@pytest.mark.parametrize("document_id,revision", [
    ("D0", 1), ("D01", 1), ("D1000", 1), ("D1 ", 1), ("D१", 1),
    ("D1", True), ("D1", 1.0), ("D1", "1"), ("D1", 0), ("D1", 1000),
])
def test_document_limits(document_id, revision):
    with pytest.raises(ValueError):
        DocumentRef(document_id, revision)


@pytest.mark.parametrize("identifier", ["", "D1", "P01", "P0", "P1000", "P1\n"])
def test_passage_ids(identifier):
    with pytest.raises(ValueError):
        PassageRef(GUIDE, identifier)
    assert PassageRef(DocumentRef("D999", 999), "P999").document.revision == 999


@pytest.mark.parametrize("text", ["", " \t\r\n", "a\0", "\x7f", "\x9f", "\udfff", b"text", "a" * 1025],
                         ids=["empty", "blank", "c0", "del", "c1", "surrogate", "bytes", "long"])
def test_invalid_text(text):
    with pytest.raises(ValueError, match="^Invalid fictional passage$"):
        UntrustedPassage(HOURS, text)


def test_no_implicit_labels_or_mutable_collections():
    for record, change in (
        (MUSEUM.documents[0], {"source": "museum_guide"}),
        (MUSEUM.document_permissions[0], {"state": "allowed"}),
        (MUSEUM.passage_permissions[0], {"state": None}),
        (MUSEUM.passage_permissions[0], {"state": Completeness.UNKNOWN}),
        (MUSEUM, {"completeness": "incomplete"}),
        (MUSEUM, {"documents": list(MUSEUM.documents)}),
        (MUSEUM, {"passages": (HOURS,)}),
        (MUSEUM, {"document_permissions": MUSEUM.passage_permissions[:3]}),
    ):
        with pytest.raises(ValueError):
            replace(record, **change)


def test_duplicate_missing_and_stale_references():
    old = DocumentRef("D1", 1)
    with pytest.raises(ValueError, match="identity"):
        replace(MUSEUM, documents=(MUSEUM.documents[0], Provenance(old, None)),
                passages=(), passage_permissions=(),
                document_permissions=(MUSEUM.document_permissions[0], DocumentPermission(old, Permission.UNKNOWN)))
    for change in (
        {"documents": (Provenance(old, None), *MUSEUM.documents[1:])},
        {"passages": (*MUSEUM.passages, MUSEUM.passages[0])},
        {"document_permissions": MUSEUM.document_permissions[1:]},
        {"document_permissions": (DocumentPermission(old, Permission.UNKNOWN),
                                  *MUSEUM.document_permissions[1:])},
        {"passage_permissions": MUSEUM.passage_permissions[:-1]},
        {"passage_permissions": (MUSEUM.passage_permissions[1], *MUSEUM.passage_permissions[1:])},
        {"passage_permissions": (PassagePermission(PassageRef(old, "P1"), Permission.UNKNOWN),
                                 *MUSEUM.passage_permissions[1:])},
    ):
        with pytest.raises(ValueError, match="identity|references"):
            replace(MUSEUM, **change)


def test_inclusive_fixture_limits():
    refs = tuple(PassageRef(GUIDE, f"P{i}") for i in range(1, 8))
    passages = tuple(UntrustedPassage(ref, "🏛" * size)
                     for ref, size in zip(refs, (1024, 1024, 1024, 1022, 1, 1, 1), strict=True))
    labels = tuple(PassagePermission(ref, Permission.UNKNOWN) for ref in refs)
    full = replace(MUSEUM, passages=passages[:6], passage_permissions=labels[:6])
    assert sum(len(row.text) for row in full.passages) == 4096
    with pytest.raises(ValueError, match="text limit"):
        replace(full, passages=(*passages[:5], UntrustedPassage(refs[5], "ab")))
    with pytest.raises(ValueError, match="collection"):
        replace(full, passages=tuple(UntrustedPassage(ref, "a") for ref in refs), passage_permissions=labels)
    extra = DocumentRef("D4", 1)
    with pytest.raises(ValueError, match="collection"):
        replace(full, documents=(*full.documents, Provenance(extra, None)),
                document_permissions=(*full.document_permissions, DocumentPermission(extra, Permission.UNKNOWN)))


def test_empty_inventory_can_describe_missing_material():
    assert ContextFixture((), (), (), (), Completeness.INCOMPLETE).passages == ()


def test_contract_imports_only_offline_standard_library():
    tree = ast.parse(Path(synthetic_context.__file__).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(alias.name == "re" for alias in node.names)
        if isinstance(node, ast.ImportFrom):
            assert node.level == 0 and node.module in {"dataclasses", "enum"}
