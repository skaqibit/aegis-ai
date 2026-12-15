"""Local scoring only. The reviewed training report belongs to the trusted codebase."""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
from time import perf_counter_ns

import joblib
from sklearn.pipeline import Pipeline
from sklearn.utils.validation import check_is_fitted

from ml.data_processing.source import REVISION, SOURCE
from ml.training.candidates import CANDIDATES, DUMMY, scores
from ml.training.config import ARTIFACT, MAX_CHARS, METADATA, REPORT, ROOT, SEED, VERSION, versions


class ModelError(RuntimeError):
    """The model is unavailable or could not produce a valid score."""


@dataclass(frozen=True)
class Prediction:
    label: int
    score: float
    model_version: str
    duration_ms: float


def _read(relative: str) -> bytes:
    path = ROOT / relative
    if path.resolve() != path:
        raise ModelError("Redirected model or reference path")
    if not path.is_file():
        raise ModelError(f"Missing {relative}. Restore trusted local M03 inputs.")
    return path.read_bytes()


def load_pipeline(*, comparison: bool = False, expected_sha256: str | None = None) -> tuple[Pipeline, float]:
    # The independent, version-controlled report pins both the metadata and the
    # bytes. Never use a digest supplied solely alongside a joblib file.
    artifact = "models/comparison.joblib" if comparison else ARTIFACT
    version = VERSION + ("-comparison" if comparison else "")
    trusted = json.loads(_read(REPORT))["comparison" if comparison else "selected"]
    meta = json.loads(_read("models/comparison_metadata.json" if comparison else METADATA))
    if json.dumps(meta, sort_keys=True) != json.dumps(trusted, sort_keys=True):
        raise ModelError("Metadata differs from the trusted training record")
    candidate = next(c for c in CANDIDATES if c != DUMMY and c.name == meta["candidate"])
    if (meta["model_version"] != version or meta["artifact"] != artifact
            or meta["dependencies"] != versions() or meta["max_chars"] != MAX_CHARS
            or meta["seed"] != SEED or meta["threshold"] not in candidate.thresholds
            or meta["dataset"]["revision"] != REVISION or meta["dataset"]["source"] != SOURCE
            or meta["label_map"] != {"0": "negative", "1": "positive"}
            or any(meta[k] != v for k, v in candidate.describe().items())):
        raise ModelError("Incompatible model metadata")
    blob = _read(artifact)
    if (len(blob) != trusted["artifact_bytes"] or sha256(blob).hexdigest() != trusted["artifact_sha256"]
            or (expected_sha256 is not None and expected_sha256 != trusted["artifact_sha256"])):
        raise ModelError("Local model integrity check failed")
    model = joblib.load(BytesIO(blob))
    if (type(model) is not Pipeline or list(model.named_steps) != ["features", "classifier"]
            or type(model[-1]).__name__ != candidate.algorithm or model.classes_.tolist() != [0, 1]
            or model[-1].get_params() != meta["hyperparameters"]):
        raise ModelError("Unexpected pipeline")
    check_is_fitted(model)
    return model, meta["threshold"]


class Predictor:
    """Use only after trusted local training. Never accept caller-supplied paths."""

    def __init__(self) -> None:
        try:
            self._model, self._threshold = load_pipeline()
        except ModelError:
            raise
        except Exception:
            raise ModelError("Unable to verify or load local M03 model") from None

    def predict(self, text: str) -> Prediction:
        """Accept 1–4096 Unicode code points. Return a score and binary label."""
        if not isinstance(text, str):
            raise TypeError("Expected a string")
        if len(text) > MAX_CHARS:
            raise ValueError(f"Input exceeds {MAX_CHARS} characters")
        if not text.strip():
            raise ValueError("Blank input")
        start = perf_counter_ns()
        try:
            score = float(scores(self._model, (text,))[0])
            label = int(score >= self._threshold)
        except Exception:
            raise ModelError("Local scoring failed") from None
        return Prediction(label, score, VERSION, (perf_counter_ns() - start) / 1e6)
