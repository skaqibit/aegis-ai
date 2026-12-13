"""Harmless two-color fixtures, independent of the private data."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pytest

from ml.data_processing.source import REVISION, SHA256, SOURCE, write_json
from ml.data_processing.validation import distribution
from ml.training import data_loader
from ml.training.candidates import CANDIDATES, DUMMY, SVM, scores
from ml.training.data_loader import Dataset, Partition, parse_partition
from ml.training.metrics import evaluate, select_model, select_threshold
from ml.training.train import check_repeat, fit, influences

TRAIN = Partition(("red circle", "red square", "blue circle", "blue square"), (0, 0, 1, 1))
VALID = Partition(("red unicorn", "blue unicorn"), (0, 1))
DATA = Dataset(TRAIN, VALID, {})
WORD, CHAR, COMBINED, BALANCED = CANDIDATES[1:5]


def example(label: int) -> dict:
    return dict(sample_id=f"train-{label + 1:06d}", source=SOURCE, category="direct" if label else "benign",
                text="blue" if label else "red", label=label, split="train",
                original_split="train", group_id=str(label) * 64)


def encoded(rows: list[dict]) -> bytes:
    return b"\n".join(json.dumps(r).encode() for r in rows)


def test_schema_preserves_text_and_requires_both_labels():
    rows = [example(0), example(1)]
    rows[0]["text"] = "  rEd!"
    assert parse_partition(encoded(rows), "train") == rows
    with pytest.raises(ValueError, match="both classes"):
        parse_partition(encoded(rows[:1]), "train")
    with pytest.raises(ValueError, match="Unsupported"):
        parse_partition(b"", "test")


@pytest.mark.parametrize("change", [
    {"label": False}, {"label": 0.0}, {"label": "0"}, {"label": 2}, {"text": "  "},
    {"category": "direct"}, {"original_split": "test"}, {"split": "validation"},
    {"source": "alien"}, {"group_id": "wrong"}, {"extra": "field"}, {"sample_id": "test-000001"},
])
def test_bad_schema_is_rejected_without_text(change):
    with pytest.raises(ValueError, match="schema") as error:
        parse_partition(encoded([example(0) | change, example(1)]), "train")
    assert "blue" not in str(error.value)


def test_digest_failure_precedes_parsing_and_never_reads_holdout(monkeypatch):
    real = Path.read_bytes
    seen = []

    def read(path):
        seen.append(path.name)
        if path.suffix == ".jsonl":
            assert path.name == "train.jsonl"
            return b"changed"
        return real(path)

    monkeypatch.setattr(Path, "read_bytes", read)
    with pytest.raises(ValueError, match="SHA-256"):
        data_loader.load_dataset()
    assert "train.jsonl" in seen


@pytest.mark.parametrize("overlap", [False, True])
def test_complete_loader_without_holdout_files(monkeypatch, tmp_path, overlap):
    monkeypatch.setattr(data_loader, "ROOT", tmp_path)
    monkeypatch.setattr(data_loader, "verify", lambda blob, split: SHA256[split])
    for folder in ("datasets/raw", "datasets/metadata", "datasets/processed", "benchmarks"):
        (tmp_path / folder).mkdir(parents=True)
    common = dict(source=SOURCE, revision=REVISION, license="MIT")
    files = {k: {"sha256": v} for k, v in SHA256.items()}
    write_json(tmp_path / "datasets/metadata/manifest.json", dict(**common, files=files))
    (tmp_path / "datasets/raw/train.jsonl").write_bytes(b"{}\n" * 4)
    processed = tmp_path / "datasets/processed"
    (processed / "exclusions.jsonl").write_bytes(b"")
    splits = {"test": {"rows": 2}}
    for split, part in (("train", TRAIN), ("validation", VALID)):
        rows = []
        for label in (0, 1):
            i = label + (2 if split == "validation" else 0)
            rows.append(example(label) | dict(split=split, sample_id=f"train-{i+1:06d}",
                        group_id=str(label if overlap else i) * 64,
                        text=part.texts[part.labels.index(label)]))
        blob = encoded(rows)
        (processed / f"{split}.jsonl").write_bytes(blob)
        splits[split] = dict(**distribution(rows), sha256=sha256(blob).hexdigest())
    report = dict(**common, splits=splits, source_distribution={"test": {"rows": 2}},
                  downloaded={"train": 4, "test": 2}, accepted=6, excluded=0,
                  excluded_by_source_split={"train": 0, "test": 0})
    write_json(tmp_path / "benchmarks/dataset_report.json", report)
    if overlap:
        with pytest.raises(ValueError, match="overlap"):
            data_loader.load_dataset()
    else:
        dataset = data_loader.load_dataset()
        assert dataset.train.texts == ("red circle", "blue circle")
        assert dataset.validation == VALID


@pytest.mark.parametrize("candidate", CANDIDATES)
def test_deterministic_fit_and_train_only_features(candidate):
    first = fit(candidate, DATA)
    second = fit(candidate, DATA)
    assert check_repeat(first, second, (candidate.default,)) <= 1e-10
    if candidate == DUMMY:
        assert np.all(first.values == 0.5)
        return
    for name, vec in first.model[0].transformer_list:
        unseen = "unicorn" if name == "word" else "uni"
        assert unseen not in vec.vocabulary_
        assert "red" in vec.vocabulary_
        assert "direct" not in vec.vocabulary_
        np.testing.assert_array_equal(vec.idf_, second.model[0].named_transformers[name].idf_)
    assert "red" not in json.dumps(influences(first.model))
    assert "blue" not in json.dumps(influences(first.model))


def test_svm_returns_margin():
    model = fit(SVM, DATA).model
    np.testing.assert_array_equal(scores(model, VALID.texts), model.decision_function(VALID.texts))
    assert scores(model, VALID.texts)[0] < 0


def test_metrics_and_threshold_equality():
    m = evaluate((0, 0, 1, 1), np.array([0.1, 0.6, 0.3, 0.8]), 0.6)
    assert m["confusion_matrix"] == [[1, 1], [1, 1]]
    for k in ("accuracy", "balanced_accuracy", "precision", "recall", "f1", "macro_f1", "fpr", "fnr"):
        assert m[k] == 0.5
    assert m["roc_auc"] == 0.75
    assert evaluate((0, 1), np.zeros(2), 0.5)["precision"] is None


def result(f1, recall=1.0, fpr=0.1):
    return dict(f1=f1, recall=recall, fpr=fpr, precision=0.9)


def test_ordered_selection():
    assert select_model({DUMMY: result(1), WORD: result(0.8), SVM: result(0.81)}) == WORD
    assert select_model({WORD: result(0.8), SVM: result(0.83)}) == SVM
    assert select_model({WORD: result(0.9, 0.95), SVM: result(0.89)}) == SVM
    assert select_model({COMBINED: result(0.9), BALANCED: result(0.9, fpr=0.05)}) == BALANCED
    assert select_model({CHAR: result(0.9), COMBINED: result(0.9)}) == CHAR


def test_threshold_gain_and_recall_guard():
    trials = {0.4: result(0.91), 0.5: result(0.90), 0.6: result(0.95, 0.9)}
    assert select_threshold(trials, 0.5) == 0.5
    assert select_threshold(trials | {0.6: result(0.93)}, 0.5) == 0.6
