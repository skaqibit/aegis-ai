"""Offline eligibility under fictional declarations only. No authorization or inspection."""
from dataclasses import dataclass, field

from scripts.synthetic_context import ContextFixture, PassageRef, Permission, Provenance


@dataclass(frozen=True, slots=True)
class Evaluation:
    """Eligible metadata in inventory order. Diagnostics show only exclusion counts."""

    eligible_documents: tuple[Provenance, ...] = field(repr=False)
    attributions: tuple[tuple[PassageRef, Provenance], ...] = field(repr=False)
    excluded_documents: int
    excluded_passages: int

    def matches_attribution(self, passage: PassageRef, declared: Provenance) -> bool:
        """Check a claim against this snapshot, without authenticating its origin."""
        return (
            type(passage) is PassageRef
            and type(declared) is Provenance
            and (passage, declared) in self.attributions
        )


def evaluate(fixture: ContextFixture) -> Evaluation:
    """Apply both permission levels to one structurally validated M24-B fixture."""
    if type(fixture) is not ContextFixture:
        raise TypeError("Expected a ContextFixture")

    # M24-B requires one label per full reference. Never join by position or local ID.
    allowed_documents = {
        row.document for row in fixture.document_permissions if row.state is Permission.ALLOWED
    }
    allowed_passages = {
        row.passage for row in fixture.passage_permissions if row.state is Permission.ALLOWED
    }
    eligible = {
        row.document: row for row in fixture.documents
        if row.document in allowed_documents and row.source is not None
    }
    attributions = tuple(
        (row.ref, eligible[row.ref.document])
        for row in fixture.passages
        if row.ref.document in eligible and row.ref in allowed_passages
    )
    return Evaluation(
        eligible_documents=tuple(eligible.values()),
        attributions=attributions,
        excluded_documents=len(fixture.documents) - len(eligible),
        excluded_passages=len(fixture.passages) - len(attributions),
    )
