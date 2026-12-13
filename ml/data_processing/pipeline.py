"""Parse the pinned local files, audit all rows and freeze the accepted partitions."""
from collections import Counter
import hashlib
import json
from pathlib import Path

from .partition import Exclusions, partition
from .source import DATA, FILES, SOURCE, REVISION, verify
from .validation import CATEGORIES, Sample, SPLITS, audit, distribution, problems


def parse(blob: bytes, split: str, excluded: Exclusions) -> list[Sample]:
    rows = []
    for line, raw in enumerate(blob.splitlines(), start=1):
        sid = f"{split}-{line:06d}"
        try:
            record = json.loads(raw.decode("utf8"))
        except (ValueError, RecursionError):
            excluded[sid] = ["invalid_json"]
            continue
        if not isinstance(record, dict):
            excluded[sid] = ["invalid_record"]
            continue
        row = Sample(sample_id=sid, source=SOURCE, text=record.get("text"),
                     label=record.get("label"), category=record.get("attack_type"),
                     split=split, original_split=split, group_id=sid)
        errors = problems(row)
        if not isinstance(record.get("obfuscation"), str) or not record["obfuscation"].strip():
            errors.append("missing_obfuscation")
        if errors:
            excluded[sid] = errors
        else:
            rows.append(row)
    return rows


def save_rows(path: Path, rows: list[dict]) -> str:
    content = "".join(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n" for row in rows)
    blob = content.encode("utf8")
    path.write_bytes(blob)
    return hashlib.sha256(blob).hexdigest()


def validate_final(rows: list[Sample]) -> dict:
    if any(problems(row) for row in rows):
        raise ValueError("Invalid canonical schema or holdout provenance.")
    result = audit(rows)
    if any(result.values()):
        raise ValueError("Duplicate, conflicting label or cross-split leakage detected.")
    for split in SPLITS:
        if {r["label"] for r in rows if r["split"] == split} != {0, 1}:
            raise ValueError(f"{split} must contain both classes.")
    return result


def build() -> dict:
    rows = []
    excluded: Exclusions = {}
    downloads = {}
    for split in FILES:
        blob = (DATA / "raw" / f"{split}.jsonl").read_bytes()
        verify(blob, split)
        downloads[split] = len(blob.splitlines())
        rows.extend(parse(blob, split, excluded))
    errors = Counter(reason for reasons in excluded.values() for reason in reasons)
    # Layout inference depends on complete source order, including encoded variants.
    if errors:
        output = DATA / "processed"
        output.mkdir(parents=True, exist_ok=True)
        save_rows(output / "rejected_source.jsonl", [
            {"sample_id": sid, "reasons": reasons} for sid, reasons in excluded.items()
        ])
        raise ValueError(f"Invalid source rows. Stop before inferring templates. {dict(errors)}")
    accepted, grouping, rows = partition(rows, excluded)
    final = validate_final(accepted)
    if grouping["cross_split_near_after"]:
        raise ValueError("Cross-split near duplicates remain.")
    if len(accepted) + len(excluded) != sum(downloads.values()):
        raise ValueError("Source accounting failed.")

    output = DATA / "processed"
    output.mkdir(parents=True, exist_ok=True)
    splits = {}
    for split in SPLITS:
        subset = [r for r in accepted if r["split"] == split]
        digest = save_rows(output / f"{split}.jsonl", subset)
        splits[split] = {**distribution(subset), "sha256": digest}
    save_rows(output / "exclusions.jsonl", [
        {"sample_id": sid, "reasons": excluded[sid]} for sid in sorted(excluded)
    ])
    limitations = [
        "English synthetic templates and a small, positive-heavy test set limit generalization.",
        "No publisher group IDs. Template links and encoded ancestry are inferred from this revision.",
        "Lexical checks can miss paraphrases, transformed text and semantic duplicates.",
        "No separate jailbreak or language coverage is established.",
    ]
    train_counts = [len({r["group_id"] for r in accepted if r["split"] == "train"
                         and r["label"] == label}) for label in (0, 1)]
    if min(train_counts) < 2:
        limitations.append(f"Training groups per class (0, 1) are {tuple(train_counts)}. "
                           "Grouped cross-validation with both classes is infeasible.")
    absent = sorted(CATEGORIES.difference(splits["validation"]["categories"]))
    if absent:
        limitations.append("Absent from validation — " + ", ".join(absent) + ".")
    return {
        "source": SOURCE, "revision": REVISION, "license": "MIT, approved for local use",
        "downloaded": downloads, "accepted": len(accepted), "excluded": len(excluded),
        "excluded_by_source_split": {s: sum(k.startswith(s + "-") for k in excluded) for s in FILES},
        "exclusion_reasons": dict(Counter(v[0] for v in excluded.values())),
        "source_distribution": {s: distribution([r for r in rows if r["split"] == s]) for s in FILES},
        "splits": splits, "before": audit(rows), "after": final, "grouping": grouping,
        "schema_errors": dict(errors), "missing_values": sum(
            count for reason, count in errors.items() if reason.startswith(("missing_", "empty_"))
        ),
        "limitations": limitations,
    }
