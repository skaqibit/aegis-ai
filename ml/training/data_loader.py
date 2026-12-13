"""Read only publisher training, exclusions, train and validation. No holdout paths."""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
import re

from ml.data_processing.source import REVISION, SHA256, SOURCE, verify
from ml.data_processing.validation import Sample, audit, distribution, problems
from .config import ROOT


@dataclass(frozen=True)
class Partition:
    texts: tuple[str, ...]
    labels: tuple[int, ...]


@dataclass(frozen=True)
class Dataset:
    train: Partition
    validation: Partition
    provenance: dict


def parse_partition(blob: bytes, split: str) -> list[Sample]:
    if split not in ("train", "validation"):
        raise ValueError("Unsupported training partition")
    rows = []
    for i, line in enumerate(blob.splitlines(), 1):
        try:
            row = json.loads(line.decode("utf8"))
        except (ValueError, RecursionError):
            raise ValueError(f"Malformed {split} JSON at line {i}") from None
        if (not isinstance(row, dict) or row.keys() != Sample.__required_keys__
                or problems(row) or row["split"] != split
                or not re.fullmatch(r"train-[0-9]{6}", row["sample_id"])
                or not re.fullmatch(r"[0-9a-f]{64}", row["group_id"])):
            raise ValueError(f"Invalid {split} schema or provenance at line {i}")
        rows.append(row)
    if {r["label"] for r in rows} != {0, 1}:
        raise ValueError(f"{split} must contain both classes")
    return rows


def load_dataset() -> Dataset:
    data = ROOT / "datasets"
    report = json.loads((ROOT / "benchmarks/dataset_report.json").read_bytes())
    manifest = json.loads((data / "metadata/manifest.json").read_bytes())
    if (any(d["source"] != SOURCE or d["revision"] != REVISION for d in (report, manifest))
            or manifest["license"] != "MIT"
            or any(manifest["files"][k]["sha256"] != v for k, v in SHA256.items())):
        raise ValueError("Unexpected M02 provenance")

    parts, stats = {}, {}
    rows: list[Sample] = []
    for split in ("train", "validation"):
        blob = (data / "processed" / f"{split}.jsonl").read_bytes()
        digest = sha256(blob).hexdigest()
        expected = report["splits"][split]
        if digest != expected["sha256"]:
            raise ValueError(f"Frozen {split} SHA-256 mismatch")
        subset = parse_partition(blob, split)
        stats[split] = {**distribution(subset), "sha256": digest}
        if stats[split] != expected:
            raise ValueError(f"Frozen {split} distribution mismatch")
        rows.extend(subset)
        parts[split] = Partition(tuple(r["text"] for r in subset), tuple(r["label"] for r in subset))
    if any(audit(rows).values()):
        raise ValueError("Duplicate or train/validation overlap")

    raw = (data / "raw/train.jsonl").read_bytes()
    verify(raw, "train")
    original = len(raw.splitlines())
    ledger = (data / "processed/exclusions.jsonl").read_bytes()
    excluded = [json.loads(line) for line in ledger.splitlines()]
    ids = Counter(r["sample_id"] for r in rows + excluded)
    reserved = report["splits"]["test"]["rows"]
    if (ids != Counter(f"train-{i:06d}" for i in range(1, original + 1))
            or report["downloaded"] != {"train": original, "test": reserved}
            or report["source_distribution"]["test"]["rows"] != reserved
            or report["excluded_by_source_split"] != {"train": len(excluded), "test": 0}
            or report["excluded"] != len(excluded) or report["accepted"] != len(rows) + reserved):
        raise ValueError("M02 ID or count mismatch")
    provenance = dict(source=SOURCE, revision=REVISION, license=manifest["license"],
                      downloaded=original + reserved, excluded=len(excluded),
                      accepted=len(rows) + reserved, test_rows_from_m02=reserved, **stats)
    return Dataset(parts["train"], parts["validation"], provenance)
