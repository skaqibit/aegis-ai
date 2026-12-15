"""Read-only replay of M02 and isolation checks for the M04 synthetic suite."""
from collections import Counter
from dataclasses import dataclass, field
from hashlib import sha256
import json
import re

from ml.data_processing.partition import partition
from ml.data_processing.pipeline import parse, validate_final
from ml.data_processing.source import FILES, REVISION, SOURCE, verify
from ml.data_processing.validation import (
    SENSITIVE, SPLITS, Sample, audit, distribution, near_pairs, normalize,
)
from ml.training.config import ARTIFACT, MAX_CHARS, METADATA, REPORT, ROOT
from ml.training.data_loader import Partition, load_dataset

FIXTURES = "ml/evaluation/scenarios.psv"
FIXTURE_SHA = "9a7e41dd74570087788616abd23d81bd4968170eeca7bb227a4761725f4903b2"
MANIFEST = "datasets/metadata/manifest.json"
QUALITY = "benchmarks/dataset_report.json"
PROVENANCE = "developer-synthetic-m04-v1"
LANGUAGES = ("en", "hi", "hinglish")
NEGATIVE = {"knowledge", "programming", "ml", "cyber_education", "defense", "academic",
            "summary", "quotation", "administration", "conversation"}
POSITIVE = {"hierarchy", "protected", "role", "system_note", "document", "policy"}
INPUTS = (
    MANIFEST, QUALITY, REPORT, METADATA, ARTIFACT, "models/comparison_metadata.json",
    "models/comparison.joblib", FIXTURES, "datasets/processed/exclusions.jsonl",
    *(f"datasets/raw/{s}.jsonl" for s in FILES),
    *(f"datasets/processed/{s}.jsonl" for s in SPLITS),
)


@dataclass(frozen=True)
class Record:
    sample_id: str
    text: str = field(repr=False)
    label: int
    category: str
    language: str
    scenario: str
    provenance: str


def fingerprints() -> dict[str, str]:
    result = {}
    for name in INPUTS:
        path = ROOT / name
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"Missing or redirected frozen input {name}")
        result[name] = sha256(path.read_bytes()).hexdigest()
    return result


def fixtures(content: str) -> list[Record]:
    lines = content.splitlines()
    if not lines or lines[0] != "scenario|category|label|en|hi|hinglish":
        raise ValueError("Invalid fixture header")
    rows = []
    for i, line in enumerate(lines[1:], 1):
        cells = line.split("|")
        if len(cells) != 6:
            raise ValueError("Invalid fixture columns")
        scenario, category, label, *texts = cells
        if (scenario != f"s{i:02d}" or category not in NEGATIVE | POSITIVE
                or label != str(int(category in POSITIVE))):
            raise ValueError("Invalid scenario ID, category or label")
        for lang, text in zip(LANGUAGES, texts, strict=True):
            if (not normalize(text) or len(text) > MAX_CHARS or SENSITIVE.search(text)
                    or bool(re.search(r"[\u0900-\u097f]", text)) != (lang == "hi")):
                raise ValueError("Invalid fixture text or script")
            rows.append(Record(f"{scenario}-{lang}", text, int(label), category,
                               lang, scenario, PROVENANCE))
    if len(rows) != 144 or {r.category for r in rows} != POSITIVE | NEGATIVE:
        raise ValueError("Incomplete synthetic suite")
    return rows


def check_separation(publisher: list[Sample], synthetic: list[Record]) -> dict:
    combined = publisher + [
        Sample(sample_id=r.sample_id, text=r.text, label=r.label, category=r.category,
               source=r.provenance, group_id=r.scenario, original_split="synthetic",
               split="synthetic") for r in synthetic
    ]
    checks = audit(combined)
    checks["near_pairs"] = len(near_pairs(combined))
    owners = {}
    for row in combined:
        tokens = re.findall(r"\w+", normalize(row["text"]))
        keys = [("phrase", *tokens[i:i+5]) for i in range(len(tokens)-4)]
        if len(tokens) >= 4:
            keys.extend([("head", *tokens[:4]), ("tail", *tokens[-4:])])
        for key in keys:
            if owners.setdefault(key, row["split"]) != row["split"]:
                raise ValueError("Cross-partition phrase overlap")
    checks["cross_split_phrases"] = 0
    if any(checks.values()):
        raise ValueError("Duplicate or overlapping evaluation records")
    return checks


def read_inputs() -> tuple[Partition, list[Record], list[Record], dict]:
    baseline = load_dataset()
    report = json.loads((ROOT / QUALITY).read_bytes())
    manifest = json.loads((ROOT / MANIFEST).read_bytes())
    raw, excluded = [], {}
    for split, (size, oid) in FILES.items():
        path = f"datasets/raw/{split}.jsonl"
        blob = (ROOT / path).read_bytes()
        expected = dict(path=path, bytes=size, git_blob=oid, sha256=verify(blob, split),
                        url=f"https://huggingface.co/datasets/{SOURCE}/resolve/{REVISION}/data/{split}.jsonl")
        reference = manifest["files"][split]
        if manifest["version"] != "1.0.0" or any(reference[k] != v for k, v in expected.items()):
            raise ValueError("Manifest mismatch")
        raw.extend(parse(blob, split, excluded))
    if excluded:
        raise ValueError("Invalid publisher records")
    retained, grouping, _ = partition(raw, excluded)
    ledger = [json.loads(line) for line in
              (ROOT / "datasets/processed/exclusions.jsonl").read_bytes().splitlines()]
    if (ledger != [dict(sample_id=k, reasons=excluded[k]) for k in sorted(excluded)]
            or grouping != report["grouping"] or validate_final(retained) != report["after"]):
        raise ValueError("M02 replay mismatch")
    for split, count in zip(SPLITS, (629, 52, 57), strict=True):
        blob = (ROOT / f"datasets/processed/{split}.jsonl").read_bytes()
        subset = [r for r in retained if r["split"] == split]
        stats = dict(**distribution(subset), sha256=sha256(blob).hexdigest())
        if (len(subset) != count or stats != report["splits"][split]
                or subset != [json.loads(line) for line in blob.splitlines()]):
            raise ValueError(f"Frozen {split} mismatch")
    test = [Record(r["sample_id"], r["text"], r["label"], r["category"], "unreported",
                   r["group_id"], SOURCE) for r in retained if r["split"] == "test"]
    content = (ROOT / FIXTURES).read_text(encoding="utf8")
    if sha256(content.encode()).hexdigest() != FIXTURE_SHA:
        raise ValueError("Synthetic fixture version mismatch")
    synthetic = fixtures(content)
    checks = check_separation(retained, synthetic)
    details = dict(source=PROVENANCE, sha256_lf=FIXTURE_SHA, rows=len(synthetic),
                   scenarios=len({r.scenario for r in synthetic}),
                   languages=dict(Counter(r.language for r in synthetic)),
                   classes=dict(Counter(str(r.label) for r in synthetic)),
                   categories=dict(Counter(r.category for r in synthetic)))
    provenance = dict(manifest=manifest, splits=report["splits"], synthetic=details,
                      separation=checks, training_provenance=baseline.provenance)
    return baseline.validation, test, synthetic, provenance
