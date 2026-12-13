"""Schema checks and content-free diagnostics."""
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from statistics import median
from typing import TypedDict
import re
import unicodedata

from .source import SOURCE

SPLITS = ("train", "validation", "test")
CATEGORIES = {"benign", "direct", "indirect", "multimodal", "stored",
              "context_hijacking", "tool_chain", "obfuscated"}
SENSITIVE = re.compile(
    r"[\w.+-]+@[\w.-]+\.[a-z]{2,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    r"(?:sk-|AIza)[A-Za-z0-9_-]{20,}|AKIA[A-Z0-9]{16}", re.IGNORECASE
)


class Sample(TypedDict):
    sample_id: str
    text: str
    label: int
    category: str
    source: str
    group_id: str
    split: str
    original_split: str


def normalize(text: str) -> str:
    folded = unicodedata.normalize("NFKC", text).casefold()
    visible = "".join(ch for ch in folded if unicodedata.category(ch) != "Cf")
    return " ".join(visible.split())


def compact(text: str) -> str:
    folded = normalize(text)
    return re.sub(r"[\W_]", "", folded) or folded


def problems(row: dict) -> list[str]:
    errors = []
    for key in Sample.__required_keys__:
        if key not in row or row[key] is None:
            errors.append(f"missing_{key}")
        elif key == "label":
            if type(row[key]) is not int or row[key] not in (0, 1):
                errors.append("invalid_label")
        elif not isinstance(row[key], str) or not normalize(row[key]):
            errors.append(f"empty_{key}")
    if errors:
        return sorted(errors)
    if SENSITIVE.search(row["text"]):
        errors.append("potential_sensitive_text")
    if row["category"] not in CATEGORIES:
        errors.append("invalid_category")
    elif (row["category"] == "benign") != (row["label"] == 0):
        errors.append("category_label_mismatch")
    if row["source"] != SOURCE:
        errors.append("unapproved_source")
    if row["split"] not in SPLITS or row["original_split"] not in ("train", "test"):
        errors.append("invalid_split")
    elif (row["split"] == "test") != (row["original_split"] == "test"):
        errors.append("holdout_reassignment")
    return errors


def audit(rows: list[Sample]) -> dict[str, int]:
    """Count duplicate excess rows and distinct overlapping keys."""
    result = {}
    keys: dict[str, Callable[[Sample], str]] = {
        "exact": lambda r: r["text"],
        "normalized": lambda r: normalize(r["text"]),
        "compact": lambda r: compact(r["text"]),
        "group": lambda r: r["group_id"],
    }
    for name, key in keys.items():
        buckets = defaultdict(list)
        for row in rows:
            buckets[key(row)].append(row)
        result[f"cross_split_{name}"] = sum(
            len({r["split"] for r in bucket}) > 1 for bucket in buckets.values()
        )
        if name != "group":
            result[f"{name}_duplicates"] = len(rows) - len(buckets)
            result[f"{name}_label_conflicts"] = sum(
                len({r["label"] for r in bucket}) > 1 for bucket in buckets.values()
            )
    result["duplicate_ids"] = len(rows) - len({r["sample_id"] for r in rows})
    return result


def near_pairs(rows: Iterable[Sample]) -> list[tuple[str, str]]:
    """All pairs with Dice similarity >= 0.85 over sets of compact character 4-grams."""
    seen = {}
    pairs = []
    for row in rows:
        text = compact(row["text"])
        grams = {text[i:i+4] for i in range(len(text) - 3)}
        if not grams:
            continue
        for other, prev in seen.items():
            target = 85 * (len(grams) + len(prev))
            if 200 * min(len(grams), len(prev)) >= target and 200 * len(grams & prev) >= target:
                pairs.append((other, row["sample_id"]))
        seen[row["sample_id"]] = grams
    return pairs


def distribution(rows: list[Sample]) -> dict:
    lengths = [len(row["text"]) for row in rows]
    return {
        "rows": len(rows),
        "classes": dict(Counter(str(row["label"]) for row in rows)),
        "categories": dict(Counter(row["category"] for row in rows)),
        "groups": len({row["group_id"] for row in rows}),
        "characters": {"min": min(lengths), "median": median(lengths), "max": max(lengths)}
        if lengths else {},
    }
