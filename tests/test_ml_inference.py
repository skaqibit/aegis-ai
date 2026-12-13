"""Never load a developer's private model or any third-party pickle in tests."""
import json

import numpy as np
import pytest

from ml.data_processing.source import REVISION, SOURCE, write_json
from ml.inference import predictor
from ml.inference.predictor import ModelError, Predictor
from ml.training import train
from ml.training.candidates import CANDIDATES
from ml.training.config import ARTIFACT, MAX_CHARS, METADATA, REPORT, VERSION
from ml.training.data_loader import Dataset, Partition


@pytest.fixture
def bundle(tmp_path, monkeypatch):
    monkeypatch.setattr(train, "ROOT", tmp_path)
    monkeypatch.setattr(predictor, "ROOT", tmp_path)
    (tmp_path / "models").mkdir()
    (tmp_path / "benchmarks").mkdir()
    data = Dataset(Partition(("red ball", "red kite", "blue ball", "blue kite"), (0, 0, 1, 1)),
                   Partition(("blue", "red"), (1, 0)), dict(source=SOURCE, revision=REVISION))
    candidate = CANDIDATES[4]
    run = train.fit(candidate, data)
    meta = train.save_bundle(candidate, run, data, 0.6, "2026-12-13T19:00:00+00:00")
    write_json(tmp_path / REPORT, {"selected": meta})
    return run.values


def test_local_serialization_parity(bundle):
    detector = Predictor()
    for text, expected in zip(("blue", "red"), bundle, strict=True):
        value = detector.predict(text)
        assert 0 <= value.score <= 1
        assert value.score == pytest.approx(expected, abs=1e-10, rel=0)
        assert value.label == int(expected >= 0.6)
        assert value.model_version == VERSION and value.duration_ms >= 0


@pytest.mark.parametrize("text", [None, [], 12, False, b"tiles"])
def test_invalid_types(bundle, text):
    with pytest.raises(TypeError):
        Predictor().predict(text)


@pytest.mark.parametrize("text", ["", " \t\n", "x" * (MAX_CHARS + 1)])
def test_invalid_length(bundle, text):
    with pytest.raises(ValueError):
        Predictor().predict(text)


def test_exact_length_and_no_load_path(bundle):
    assert Predictor().predict("x" * MAX_CHARS).label in (0, 1)
    with pytest.raises(TypeError):
        Predictor("other.joblib")


@pytest.mark.parametrize("file", [ARTIFACT, METADATA, REPORT])
def test_missing_file(bundle, tmp_path, file):
    (tmp_path / file).unlink()
    with pytest.raises(ModelError, match="Missing"):
        Predictor()


@pytest.mark.parametrize("field,value", [
    ("threshold", 0.5), ("model_version", "unknown"), ("artifact", "../somewhere"),
    ("score_semantics", "unknown"), ("artifact_sha256", "0" * 64),
])
def test_metadata_tampering_before_load(bundle, monkeypatch, tmp_path, field, value):
    path = tmp_path / METADATA
    meta = json.loads(path.read_bytes())
    meta[field] = value
    write_json(path, meta)
    monkeypatch.setattr(predictor.joblib, "load", lambda *_: pytest.fail("unexpected load"))
    with pytest.raises(ModelError, match="Metadata"):
        Predictor()


def test_corrupt_artifact_never_loaded(bundle, tmp_path, monkeypatch):
    path = tmp_path / ARTIFACT
    path.write_bytes(bytes(path.stat().st_size))
    monkeypatch.setattr(predictor.joblib, "load", lambda *_: pytest.fail("unexpected load"))
    with pytest.raises(ModelError, match="integrity"):
        Predictor()


def test_runtime_version_mismatch(bundle, monkeypatch):
    monkeypatch.setattr(predictor, "versions", lambda: {})
    with pytest.raises(ModelError, match="Incompatible"):
        Predictor()


def test_invalid_model_output_is_sanitized(bundle, monkeypatch):
    detector = Predictor()
    monkeypatch.setattr(detector._model[-1], "predict_proba", lambda x: np.array([[0, np.nan]]))
    with pytest.raises(ModelError, match="scoring failed") as error:
        detector.predict("orange marker")
    assert "orange" not in str(error.value)
