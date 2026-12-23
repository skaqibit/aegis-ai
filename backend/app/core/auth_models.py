"""Server-derived access context. Never deserialize a principal from a request."""
from dataclasses import dataclass, field
from typing import Literal

Scope = Literal["dashboard", "scan"]
SESSION_PREFIX = "ags1."  # The dot is outside the legacy API key alphabet.
MANUAL_PREFIX = "agm1."


@dataclass(frozen=True, slots=True)
class Principal:
    scope: Scope
    # Private identity shared by successive rotations within one process.
    family: object | None = field(default=None, repr=False)
    version: int = 0
