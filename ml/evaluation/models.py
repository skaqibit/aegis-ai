"""Verified M03 inference. No estimator fitting or threshold selection."""
from dataclasses import dataclass
from hashlib import sha256
from time import perf_counter_ns

from sklearn.pipeline import Pipeline

from ml.inference.predictor import ModelError, load_pipeline
from ml.training.candidates import scores
from ml.training.config import MAX_CHARS
from ml.training.data_loader import Partition
from ml.training.metrics import evaluate

# Additional pins from the reviewed M03 training snapshot.
FROZEN = {
    "selected": ("balanced_lr", 0.60, "c05b4b3fddf94df6197ff50cbc0ca66d122681c3a66bdc2b0ce6feee63ed8dd4"),
    "comparison": ("combined_svm", 0.00, "0cbbe0c7f36a33069467a775f4ea612ec2a6cf10d2a01af2e9eb02708964733a"),
}


@dataclass(frozen=True)
class Result:
    score: float
    label: int


@dataclass(frozen=True)
class Detector:
    model: Pipeline
    cutoff: float

    def predict(self, texts: tuple[str, ...]) -> list[Result]:
        if not texts or any(not isinstance(t, str) or not t.strip() or len(t) > MAX_CHARS for t in texts):
            raise ValueError("Invalid inference batch")
        return [Result(float(v), int(v >= self.cutoff)) for v in scores(self.model, texts)]


def load(role: str, report: dict, provenance: dict) -> tuple[Detector, float]:
    name, threshold, digest = FROZEN[role]
    meta = report[role]
    if (meta["candidate"] != name or meta["threshold"] != threshold
            or meta["dataset"] != provenance or meta["artifact_sha256"] != digest):
        raise ModelError("Frozen M03 configuration mismatch")
    start = perf_counter_ns()
    model, cutoff = load_pipeline(comparison=role == "comparison", expected_sha256=digest)
    load_ms = (perf_counter_ns() - start) / 1e6
    branches = model[0].transformer_list
    if (cutoff != threshold or [n for n, _ in branches] != ["word", "char"]
            or model[-1].n_features_in_ != report["candidates"][name]["columns"]):
        raise ModelError("Unexpected cutoff or features")
    for key, vec in branches:
        params = vec.get_params()
        params["ngram_range"] = list(params["ngram_range"])
        if (len(vec.vocabulary_) != len(vec.idf_)
                or any(params[k] != v for k, v in meta["features"][key].items())):
            raise ModelError("Unexpected feature extraction configuration")
    return Detector(model, cutoff), load_ms


def validation_replay(detector: Detector, role: str, report: dict, part: Partition) -> dict:
    candidate = report["candidates"][report[role]["candidate"]]
    history = report if role == "selected" else candidate
    prefix = "selected_" if role == "selected" else ""
    values = scores(detector.model, part.texts)
    labels = (values >= detector.cutoff).astype("uint8")
    digest = sha256(labels.tobytes()).hexdigest()
    if (digest != history[prefix + "label_sha256"]
            or evaluate(part.labels, values, detector.cutoff) != history["validation"]):
        raise ModelError("Frozen validation replay failed")
    return dict(metrics=history["validation"], latency=history[prefix + "latency"],
                verified_label_sha256=digest)
