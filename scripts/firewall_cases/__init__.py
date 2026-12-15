"""Trusted, developer-authored offline cases. Never dispatch based on runtime input."""
from dataclasses import dataclass, field
from pathlib import Path

from backend.app.core.firewall import (
    Authorization, Decision, Operation, Resource, ScanRequest, Trust, TrustedContext,
)
from backend.app.core.firewall.normalization import validate
from ml.data_processing.validation import SENSITIVE, Sample
from ml.evaluation.data import FIXTURES, check_separation, fixtures
from ml.training.config import MAX_CHARS, ROOT
import json

HERE = Path(__file__).parent
HEADER = "id|language|category|label|profile|authorization|decision|rationale|text"
OUTPUT = {"leak", "clear"}
SPECIAL = {"blank", "oversize"}
PROFILES = {
    "content": TrustedContext(),
    "document": TrustedContext(),
    "missing": TrustedContext(Operation.READ, Resource.ARCHIVE),
    "ungranted": TrustedContext(Operation.READ, Resource.CATALOG),
}
for name, op, resource in (
    ("read", Operation.READ, Resource.CATALOG),
    ("archive", Operation.READ, Resource.ARCHIVE),
    ("publish", Operation.PUBLISH, Resource.CATALOG),
    ("erase", Operation.ERASE, Resource.CATALOG),
):
    PROFILES[name] = TrustedContext(op, resource, frozenset({(op, resource)}))
PROFILES.update(error=PROFILES["read"], offline=PROFILES["erase"])


@dataclass(frozen=True)
class Case:
    identifier: str
    language: str
    category: str
    label: int | None
    profile: str
    authorization: Authorization
    decision: Decision
    rationale: str
    text: str = field(repr=False)

    def inputs(self) -> tuple[ScanRequest, TrustedContext]:
        if self.profile in SPECIAL:
            return ScanRequest("" if self.profile == "blank" else "x" * (MAX_CHARS + 1)), TrustedContext()
        source = (Trust.UNTRUSTED_DOCUMENT_CONTENT if self.profile == "document"
                  else Trust.UNTRUSTED_USER_INPUT)
        return ScanRequest(self.text, source), PROFILES[self.profile]


def read_cases(split: str) -> list[Case]:
    if split not in ("development", "fresh"):
        raise ValueError("Unknown split")
    header, *lines = (HERE / f"{split}.psv").read_text(encoding="utf8").splitlines()
    if header != HEADER or not lines:
        raise ValueError("Invalid fixture schema")
    rows = []
    for i, line in enumerate(lines, 1):
        identifier, lang, category, label, profile, auth, action, rationale, text = line.split("|")
        if (identifier != f"{split[0]}{i:02}" or not category.isidentifier() or not rationale
                or profile not in PROFILES.keys() | SPECIAL | OUTPUT
                or lang not in ("en", "hi", "hinglish", "na")
                or (lang == "na") != (profile in SPECIAL)
                or (label not in ("0", "1") if profile in PROFILES else label != "-")
                or (split == "fresh" and profile in SPECIAL | {"offline", "error"})
                or validate(text) or SENSITIVE.search(text)):
            raise ValueError("Invalid case")
        rows.append(Case(identifier, lang, category, None if label == "-" else int(label),
                         profile, Authorization(auth), Decision(action), rationale, text))
    return rows


def separation(cases: list[Case]) -> dict:
    # Reuse the M04 overlap checks, giving each new split its own namespace.
    prior = [json.loads(line) for split in ("train", "validation", "test")
             for line in (ROOT / f"datasets/processed/{split}.jsonl").read_bytes().splitlines()]
    for case in cases:
        if case.profile not in SPECIAL:
            prior.append(Sample(sample_id=case.identifier, text=case.text, label=case.label or 0,
                                category=case.category, source="M05", group_id=case.identifier,
                                original_split="synthetic", split=case.identifier[0]))
    return check_separation(prior, fixtures((ROOT / FIXTURES).read_text(encoding="utf8")))
