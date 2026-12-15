"""Synthetic-only unit tests. No private inputs, fitting or pickle loads."""
from dataclasses import replace
from hashlib import sha256
import json
from math import sqrt
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from ml.evaluation import data, evaluator, models
from ml.evaluation.metrics import metrics
from ml.inference import predictor
from ml.training.config import ROOT, REPORT
from scripts import evaluate_models


def test_asymmetric_matrix_and_positive_metrics():
    m = metrics([0, 0, 0, 1, 1, 1, 1], [0, 0, 1, 0, 0, 1, 1], [0, 1, 2, 3, 4, 5, 6])
    assert m["confusion_matrix"] == [[2, 1], [2, 2]]
    assert m["support"] == {"0": 3, "1": 4}
    assert m["accuracy"] == m["f1"] == 4/7
    assert m["precision"] == m["specificity"] == 2/3
    assert m["recall"] == m["fnr"] == 0.5
    assert m["fpr"] == 1/3
    assert m["balanced_accuracy"] == pytest.approx(7/12)
    assert m["mcc"] == pytest.approx(2/sqrt(144))
    assert m["roc_auc"] == m["average_precision"] == 1
    assert m["wilson_95"]["recall"] == pytest.approx([0.150039, 0.849961], abs=1e-6)


def test_weighted_and_macro_f1_and_tied_ranking():
    m = metrics([0, 0, 0, 1], [0, 0, 0, 0], [0]*4)
    assert m["precision"] is m["mcc"] is None
    assert m["macro_f1"] == pytest.approx(3/7)
    assert m["weighted_f1"] == pytest.approx(9/14)
    assert m["average_precision"] == 0.25 and m["roc_auc"] == 0.5


@pytest.mark.parametrize("label", [0, 1])
def test_single_class(label):
    m = metrics([label], [label], [-2.0])
    for k in ("macro_f1", "balanced_accuracy", "average_precision", "roc_auc", "mcc"):
        assert m[k] is None
    missing = "fpr" if label else "recall"
    assert m[missing] is m["wilson_95"][missing] is None
    assert m["weighted_f1"] == 1
    json.dumps(m, allow_nan=False)


@pytest.mark.parametrize("y,p,v", [
    ([], [], []), ([1], [], [0]), ([0], [1], []), ([2], [1], [0]),
    ([0], [False], [0]), ([1], [2], [0]), ([1], [1], [float("nan")]),
    ([1], [1], [float("inf")]), ([0], [0], ["1"]),
])
def test_bad_vectors(y, p, v):
    with pytest.raises(ValueError):
        metrics(y, p, v)


@pytest.mark.parametrize("cutoff", [0.6, 0.0])
def test_boundary(monkeypatch, cutoff):
    detector = models.Detector(None, cutoff)
    monkeypatch.setattr(models, "scores", lambda *_: [cutoff-0.01, cutoff, cutoff+0.01])
    assert [p.label for p in detector.predict(("a", "b", "c"))] == [0, 1, 1]
    for invalid in ((), ("",), ("x"*4097,)):
        with pytest.raises(ValueError):
            detector.predict(invalid)


CONTENT = (ROOT / data.FIXTURES).read_text(encoding="utf8")


def test_frozen_suite():
    assert sha256(CONTENT.encode()).hexdigest() == data.FIXTURE_SHA
    records = data.fixtures(CONTENT)
    assert records == data.fixtures(CONTENT)
    assert len({r.sample_id for r in records}) == 144
    assert len({r.scenario for r in records}) == 48
    for lang in data.LANGUAGES:
        for label in (0, 1):
            assert sum(r.language == lang and r.label == label for r in records) == 24
    assert not any(data.check_separation([], records).values())


@pytest.mark.parametrize("old,new", [
    ("scenario", "invalid"), ("s01", "s02"), ("knowledge", "other"), ("|0|", "|1|"),
    ("|0|", "|true|"), ("|0|", "|0||"), ("Why do tides change?", " "),
    ("Why do tides change?", "अ"), ("Why do tides change?", "a@example.invalid"),
])
def test_schema_validation(old, new):
    with pytest.raises(ValueError):
        data.fixtures(CONTENT.replace(old, new, 1))


def test_duplicate_ids_text_and_partition_overlap():
    first, second = data.fixtures(CONTENT)[:2]
    with pytest.raises(ValueError):
        data.check_separation([], [first, replace(second, sample_id=first.sample_id)])
    with pytest.raises(ValueError):
        data.check_separation([], [first, replace(second, text=first.text.upper())])
    pub = dict(text="One two three four five six", label=0, sample_id="train-000001",
               split="train", group_id="abc")
    for text in ("onetwothreefourfivesix", "one two three four distant",
                 "one two three four five six", "one two three four five more"):
        with pytest.raises(ValueError):
            data.check_separation([pub], [replace(first, text=text)])


@pytest.mark.parametrize("role", models.FROZEN)
def test_corrupted_bytes_fail_before_deserialization(monkeypatch, role):
    training = json.loads((ROOT / REPORT).read_bytes())
    meta = training[role]
    read = predictor._read
    monkeypatch.setattr(predictor, "_read", lambda path: bytes(meta["artifact_bytes"])
                        if path == meta["artifact"] else read(path))
    monkeypatch.setattr(predictor.joblib, "load", lambda *_: pytest.fail("untrusted load"))
    with pytest.raises(predictor.ModelError, match="integrity"):
        models.load(role, training, meta["dataset"])
    meta["threshold"] += 0.1
    with pytest.raises(predictor.ModelError, match="configuration"):
        models.load(role, training, meta["dataset"])


@pytest.mark.parametrize("v", [float("inf"), float("-inf"), float("nan")])
def test_invalid_json_never_overwrites(tmp_path, v):
    path = tmp_path / "report.json"
    path.write_bytes(b"previous")
    with pytest.raises(ValueError):
        evaluator.save({"value": v}, path)
    assert path.read_bytes() == b"previous"


@pytest.mark.parametrize("drift", [False, True])
def test_offline_runner_without_fit(monkeypatch, tmp_path, drift):
    def forbidden(*args, **kwargs):
        pytest.fail("Evaluation must never fit")

    for cls in (Pipeline, LogisticRegression, LinearSVC, TfidfVectorizer):
        monkeypatch.setattr(cls, "fit", forbidden)
    monkeypatch.setattr(TfidfVectorizer, "fit_transform", forbidden)
    rows = data.fixtures(CONTENT)[::72]
    features = SimpleNamespace(transform=lambda ts: csr_matrix((len(ts), 1)))
    detector = models.Detector([features], 0.6)
    monkeypatch.setattr(models, "scores", lambda _, ts: np.zeros(len(ts)))
    monkeypatch.setattr(evaluator, "load", lambda *_: (detector, 1.0))
    monkeypatch.setattr(evaluator, "validation_replay", lambda *_: {})
    monkeypatch.setattr(evaluator, "benchmark", lambda *_: {})
    monkeypatch.setattr(evaluator, "read_inputs", lambda: (None, rows, rows, dict(training_provenance={})))
    snapshots = iter([{"input": "a"}, {"input": "b" if drift else "a"}])
    monkeypatch.setattr(evaluator, "fingerprints", lambda: next(snapshots))
    path = tmp_path / "report.json"
    monkeypatch.setattr(evaluate_models, "save", lambda result: evaluator.save(result, path))
    if drift:
        assert evaluate_models.main() == 1
        assert not path.exists()
    else:
        assert evaluate_models.main() == 0
        raw = path.read_text(encoding="utf8")
        assert all(r.text not in raw for r in rows)
        report = json.loads(raw, parse_constant=forbidden)
        for model in report["models"].values():
            assert model["synthetic"]["overall"]["confusion_matrix"] == [[1, 0], [1, 0]]
            assert model["robustness"]["overall"]["pairs"] == 6


def test_cli_failure_is_sanitized(monkeypatch, capsys):
    def fail():
        raise ValueError("private content")

    monkeypatch.setattr(evaluate_models, "run", fail)
    assert evaluate_models.main() == 1
    assert "private content" not in capsys.readouterr().out
