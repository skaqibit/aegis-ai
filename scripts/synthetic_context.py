"""Offline fictional records. Structural validity proves neither access nor inspection."""
from dataclasses import dataclass, field
from enum import StrEnum, auto
import re

MAX_DOCUMENTS = 3
MAX_PASSAGES = 6
MAX_PASSAGE_CHARS = 1024
MAX_TOTAL_CHARS = 4096


class Source(StrEnum):
    MUSEUM_GUIDE = auto()
    STAFF_BULLETIN = auto()
    EXHIBITION_CALENDAR = auto()


class Permission(StrEnum):
    ALLOWED = auto()
    RESTRICTED = auto()
    UNKNOWN = auto()


class Completeness(StrEnum):
    COMPLETE = auto()
    INCOMPLETE = auto()
    UNKNOWN = auto()


@dataclass(frozen=True, slots=True)
class DocumentRef:
    document_id: str
    revision: int

    def __post_init__(self) -> None:
        if type(self.document_id) is not str or not re.fullmatch(r"D[1-9][0-9]{0,2}", self.document_id):
            raise ValueError("Invalid fictional document ID")
        if type(self.revision) is not int or not 1 <= self.revision <= 999:
            raise ValueError("Invalid fictional revision")


@dataclass(frozen=True, slots=True)
class PassageRef:
    document: DocumentRef
    passage_id: str

    def __post_init__(self) -> None:
        if (type(self.document) is not DocumentRef or type(self.passage_id) is not str
                or not re.fullmatch(r"P[1-9][0-9]{0,2}", self.passage_id)):
            raise ValueError("Invalid fictional passage reference")


@dataclass(frozen=True, slots=True)
class Provenance:
    """Application-supplied source label at this revision. None records a missing source."""
    document: DocumentRef
    source: Source | None

    def __post_init__(self) -> None:
        if type(self.document) is not DocumentRef or (self.source is not None and type(self.source) is not Source):
            raise ValueError("Invalid fictional provenance")


@dataclass(frozen=True, slots=True)
class UntrustedPassage:
    ref: PassageRef
    text: str = field(repr=False)

    def __post_init__(self) -> None:
        if (type(self.ref) is not PassageRef or type(self.text) is not str
                or not 1 <= len(self.text) <= MAX_PASSAGE_CHARS or not self.text.strip()
                or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ud800-\udfff]", self.text)):
            raise ValueError("Invalid fictional passage")


@dataclass(frozen=True, slots=True)
class DocumentPermission:
    document: DocumentRef
    state: Permission

    def __post_init__(self) -> None:
        if type(self.document) is not DocumentRef or type(self.state) is not Permission:
            raise ValueError("Invalid document permission record")


@dataclass(frozen=True, slots=True)
class PassagePermission:
    passage: PassageRef
    state: Permission

    def __post_init__(self) -> None:
        if type(self.passage) is not PassageRef or type(self.state) is not Permission:
            raise ValueError("Invalid passage permission record")


@dataclass(frozen=True, slots=True)
class ContextFixture:
    documents: tuple[Provenance, ...]
    passages: tuple[UntrustedPassage, ...]
    document_permissions: tuple[DocumentPermission, ...]
    passage_permissions: tuple[PassagePermission, ...]
    completeness: Completeness

    def __post_init__(self) -> None:
        if type(self.completeness) is not Completeness:
            raise ValueError("Invalid completeness label")
        for rows, kind, limit in (
            (self.documents, Provenance, MAX_DOCUMENTS),
            (self.passages, UntrustedPassage, MAX_PASSAGES),
            (self.document_permissions, DocumentPermission, MAX_DOCUMENTS),
            (self.passage_permissions, PassagePermission, MAX_PASSAGES),
        ):
            if type(rows) is not tuple or len(rows) > limit or any(type(row) is not kind for row in rows):
                raise ValueError("Invalid fixture collection")

        documents = {row.document for row in self.documents}
        passages = {row.ref for row in self.passages}
        if (len({ref.document_id for ref in documents}) != len(self.documents)
                or len(passages) != len(self.passages)
                or any(ref.document not in documents for ref in passages)):
            raise ValueError("Duplicate or mismatched fixture identity")
        # Check one explicit label per reference without interpreting any permission.
        if (len(self.document_permissions) != len(documents)
                or {row.document for row in self.document_permissions} != documents
                or len(self.passage_permissions) != len(passages)
                or {row.passage for row in self.passage_permissions} != passages):
            raise ValueError("Mismatched permission references")
        if sum(len(row.text) for row in self.passages) > MAX_TOTAL_CHARS:
            raise ValueError("Fixture text limit exceeded")
