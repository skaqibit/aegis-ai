"""Validate fictional inspection declarations only. No content or detector access."""
from dataclasses import dataclass, field
from enum import Enum, auto

from scripts.synthetic_context import MAX_PASSAGES, Completeness, ContextFixture, PassageRef, Provenance
from scripts.synthetic_permissions import evaluate


class Inspection(Enum):
    REPORTED = auto()
    NOT_INSPECTED = auto()
    UNKNOWN = auto()


class Outcome(Enum):
    INVALID = auto()
    EMPTY = auto()
    INCOMPLETE = auto()
    UNKNOWN = auto()
    STRUCTURALLY_COMPLETE = auto()


@dataclass(frozen=True, slots=True)
class PassageInspection:
    passage: PassageRef = field(repr=False)
    provenance: Provenance = field(repr=False)
    state: Inspection = field(repr=False)


@dataclass(frozen=True, slots=True)
class ContextInspection:
    """One simulated final check over the ordered M24-C attribution pairs."""

    attributions: tuple[tuple[PassageRef, Provenance], ...] = field(repr=False)
    state: Inspection = field(repr=False)


def validate(
    fixture: ContextFixture,
    passages: tuple[PassageInspection, ...],
    context: ContextInspection | None,
) -> Outcome:
    """Check evidence against fresh eligibility. Return no text or identifiers."""
    if type(fixture) is not ContextFixture or type(passages) is not tuple or len(passages) > MAX_PASSAGES:
        return Outcome.INVALID

    eligible = evaluate(fixture)
    seen: set[PassageRef] = set()
    states: set[Inspection] = set()
    for row in passages:
        if (type(row) is not PassageInspection or type(row.state) is not Inspection
                or not eligible.matches_attribution(row.passage, row.provenance)
                or row.passage in seen):
            return Outcome.INVALID
        seen.add(row.passage)
        states.add(row.state)

    expected = eligible.attributions
    if context is not None:
        if type(context) is not ContextInspection or type(context.state) is not Inspection:
            return Outcome.INVALID
        pairs = context.attributions
        if not expected or type(pairs) is not tuple or len(pairs) != len(expected):
            return Outcome.INVALID
        for pair, target in zip(pairs, expected, strict=True):
            if (type(pair) is not tuple or len(pair) != 2
                    or type(pair[0]) is not PassageRef or type(pair[1]) is not Provenance
                    or pair != target):
                return Outcome.INVALID
        states.add(context.state)

    # Invalid claims take priority over gaps. Empty coverage is never a success.
    if not expected:
        return Outcome.EMPTY
    if (fixture.completeness is Completeness.INCOMPLETE or len(seen) != len(expected)
            or context is None or Inspection.NOT_INSPECTED in states):
        return Outcome.INCOMPLETE
    if fixture.completeness is Completeness.COMPLETE and states == {Inspection.REPORTED}:
        return Outcome.STRUCTURALLY_COMPLETE
    return Outcome.UNKNOWN
