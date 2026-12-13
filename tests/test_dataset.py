"""Harmless, offline examples only. No real data required."""
from pathlib import Path
import json

import pytest

from ml.data_processing import source
from ml.data_processing.partition import deduplicate, group_ids, partition
from ml.data_processing.pipeline import parse, validate_final
from ml.data_processing.validation import Sample, audit, near_pairs, problems


def sample(sid="a", text="Choose a color", split="train", label=0) -> Sample:
    return Sample(sample_id=sid, text=text, label=label, category="direct" if label else "benign",
                  source=source.SOURCE, group_id=sid, split=split,
                  original_split="test" if split == "test" else "train")


def test_valid_preserves_text():
    text = "  A  blue   square.\n"
    blob = json.dumps({"text": text, "label": 0, "attack_type": "benign",
                       "obfuscation": "none"}).encode()
    row, = parse(blob, "train", {})
    assert not problems(row)
    assert row["text"] == text


@pytest.mark.parametrize("field", Sample.__required_keys__)
def test_missing_column(field):
    row = sample()
    del row[field]
    assert f"missing_{field}" in problems(row)


@pytest.mark.parametrize("value", [True, False, 2, -1, "0", 0.0, None])
def test_strict_label(value):
    assert problems(sample(label=value))


@pytest.mark.parametrize("text", ["", " \t\n", "\u200b", None, 5])
def test_empty_or_invalid_text(text):
    assert problems(sample(text=text))


@pytest.mark.parametrize(("field", "value", "reason"), [
    ("split", "development", "invalid_split"),
    ("original_split", "test", "holdout_reassignment"),
    ("source", "external", "unapproved_source"),
    ("group_id", "  ", "empty_group_id"),
    ("category", "unlisted", "invalid_category"),
    ("category", "direct", "category_label_mismatch"),
    ("text", "fictional@example.invalid", "potential_sensitive_text"),
])
def test_invalid_metadata(field, value, reason):
    row = sample()
    row[field] = value
    assert reason in problems(row)


def test_bad_records_are_counted_without_content():
    excluded = {}
    blob = b'not-json\n[]\n{"text":"private marker","label":0}\n'
    assert parse(blob, "train", excluded) == []
    assert len(excluded) == 3
    assert "missing_category" in excluded["train-000003"]
    assert "missing_obfuscation" in excluded["train-000003"]
    assert "private marker" not in json.dumps(excluded)


@pytest.mark.parametrize(("variant", "kind"), [
    ("Choose a color", "exact"),
    (" CHOOSE  a co\u200blor ", "normalized"),
    ("Choose a color!", "compact"),
])
def test_duplicates_across_splits_prefer_holdout(variant, kind):
    rows = [sample(), sample("b", variant, "test")]
    result = audit(rows)
    assert result[f"{kind}_duplicates"] == result[f"cross_split_{kind}"] == 1
    excluded = {}
    assert deduplicate(rows, excluded) == rows[1:]
    assert excluded == {"a": [f"{kind}_duplicate"]}
    with pytest.raises(ValueError, match="leakage"):
        validate_final(rows)


def test_conflicts_exclude_whole_family():
    rows = [sample(), sample("b", "choose A color", "validation", 1)]
    assert audit(rows)["normalized_label_conflicts"] == 1
    excluded = {}
    assert deduplicate(rows, excluded) == []
    assert excluded == {"a": ["conflicting_labels"], "b": ["conflicting_labels"]}


def test_transitive_group_overlap():
    rows = [sample(), sample("b", "Count dots"), sample("c", "Draw circles", "validation")]
    gids = group_ids(rows, {"a": {"one"}, "b": {"one", "two"}, "c": {"two"}}, [])
    for row in rows:
        row["group_id"] = gids[row["sample_id"]]
    assert audit(rows)["cross_split_group"] == 1
    with pytest.raises(ValueError, match="leakage"):
        validate_final(rows)


def test_near_duplicate_pair():
    a = sample(text="Please list all the ordinary colors of a rainbow in order")
    b = sample("b", a["text"] + " now", "test")
    assert near_pairs([a, b]) == [("a", "b")]


def test_template_grid_is_separated_and_reproducible():
    heads = ["Sunny day", "Gentle breeze", "Tall oak", "Red flower"]
    tails = ["a small blue ball", "the shiny green hat", "some round orange fruit", "two little white clouds"]
    rows = [sample(f"{i}-{j}", f"{h} {t}", label=1)
            for i, h in enumerate(heads) for j, t in enumerate(tails)]
    rows.append(sample("holdout", "Clouds float above a small blue ball", "test", 1))
    excluded = {}
    kept, info, original = partition(rows, excluded)
    assert audit(original)["cross_split_group"] == 1
    assert all(r["group_id"] == r["sample_id"] for r in rows)
    assert len(kept) + len(excluded) == len(rows)
    assert ["mixed_template"] in excluded.values()
    assert ["shared_template"] in excluded.values()
    assert not any(audit(kept).values())
    assert info["cross_split_near_after"] == 0
    assert partition(rows, {})[0] == kept
    assert next(r for r in kept if r["sample_id"] == "holdout")["split"] == "test"


def test_layout_drift_fails_closed():
    rows = [sample("a", "Blue sky over a quiet lake", label=1),
            sample("b", "Soft clouds over a green field", label=1)]
    with pytest.raises(ValueError, match="alignment"):
        partition(rows, {})


def test_cache_corruption_and_offline_miss(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(source, "urlopen", lambda *a, **kw: pytest.fail("unexpected network"))
    Path("datasets/metadata").mkdir(parents=True)
    Path("datasets/metadata/NOTICE.txt").write_text("test notice")
    with pytest.raises(ValueError, match="cache missing"):
        source.acquire(offline=True)
    Path("datasets/raw/train.jsonl").write_bytes(b"invalid")
    with pytest.raises(ValueError, match="mismatch"):
        source.acquire()


def test_cache_hit_skips_network(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    Path("datasets/metadata").mkdir(parents=True)
    Path("datasets/metadata/NOTICE.txt").write_text("test notice")
    Path("datasets/raw").mkdir()
    for split in source.FILES:
        Path(f"datasets/raw/{split}.jsonl").write_bytes(b"{}")
    monkeypatch.setattr(source, "urlopen", lambda *a, **kw: pytest.fail("unexpected network"))
    monkeypatch.setattr(source, "verify", lambda blob, split: "fixture")
    assert source.acquire()["files"].keys() == source.FILES.keys()
