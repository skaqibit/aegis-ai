"""Fit, validate, repeat and freeze the selected and comparison pipelines."""
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from io import BytesIO
import sys
from time import perf_counter
import warnings

import joblib
import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.pipeline import Pipeline
from threadpoolctl import threadpool_limits

from ml.data_processing.source import write_json
from .candidates import CANDIDATES, DUMMY, SVM, Candidate, scores
from .config import ARTIFACT, LIMITATIONS, MAX_CHARS, METADATA, REPORT, ROOT, SEED, VERSION, versions
from .data_loader import Dataset, load_dataset
from .metrics import evaluate, latency, select_model, select_threshold

TOLERANCE = 1e-10


@dataclass
class Run:
    model: Pipeline
    values: np.ndarray
    metrics: dict
    fit_seconds: float


def fit(candidate: Candidate, data: Dataset) -> Run:
    model = candidate.build()
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        start = perf_counter()
        model.fit(data.train.texts, data.train.labels)
        elapsed = perf_counter() - start
    values = scores(model, data.validation.texts)
    return Run(model, values, evaluate(data.validation.labels, values, candidate.default), elapsed)


def check_repeat(first: Run, second: Run, thresholds: tuple[float, ...]) -> float:
    delta = float(np.max(np.abs(first.values - second.values)))
    if (delta > TOLERANCE or first.metrics != second.metrics
            or any(not np.array_equal(first.values >= t, second.values >= t) for t in thresholds)):
        raise RuntimeError("Validation repeatability check failed")
    return delta


def label_digest(values: np.ndarray, cutoff: float) -> str:
    """Compare ordered predictions across processes without writing per-row data."""
    return sha256((values >= cutoff).astype(np.uint8).tobytes()).hexdigest()


def influences(model: Pipeline) -> dict:
    """Keep column indices only. Vocabulary text stays inside the private bundle."""
    weights = model[-1].coef_.ravel()
    order = np.argsort(weights, kind="stable")
    branches = [name for name, vec in model[0].transformer_list for _ in vec.vocabulary_]
    return {side: [dict(column=int(i), branch=branches[i], coefficient=float(weights[i]))
                   for i in indices]
            for side, indices in (("negative", order[:10]), ("positive", order[:-11:-1]))}


def save_bundle(candidate: Candidate, run: Run, data: Dataset, threshold: float,
                trained: str, comparison: bool = False) -> dict:
    path = "models/comparison.joblib" if comparison else ARTIFACT
    metadata_path = "models/comparison_metadata.json" if comparison else METADATA
    buffer = BytesIO()
    joblib.dump(run.model, buffer, compress=3)
    blob = buffer.getvalue()
    # Only deserialize bytes produced here, in this process.
    restored = joblib.load(BytesIO(blob))
    values = scores(restored, data.validation.texts)
    if (not np.allclose(run.values, values, rtol=0, atol=TOLERANCE)
            or not np.array_equal(values >= threshold, run.values >= threshold)):
        raise RuntimeError("Serialization changed validation predictions")
    metadata = dict(**candidate.describe(), model_version=VERSION + ("-comparison" if comparison else ""),
                    artifact=path, artifact_bytes=len(blob), artifact_sha256=sha256(blob).hexdigest(),
                    dataset=data.provenance, threshold=threshold, label_map={"0": "negative", "1": "positive"},
                    max_chars=MAX_CHARS, seed=SEED, dependencies=versions(), trained_utc=trained,
                    limitations=LIMITATIONS)
    (ROOT / path).write_bytes(blob)
    write_json(ROOT / metadata_path, metadata)
    return metadata


def train() -> dict:
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError("Python 3.12 required")
    data = load_dataset()
    trained = datetime.now(UTC).isoformat()
    with threadpool_limits(limits=1):
        runs = {c: fit(c, data) for c in CANDIDATES}
        winner = select_model({c: run.metrics for c, run in runs.items()})
        selected = runs[winner]
        trials = {t: evaluate(data.validation.labels, selected.values, t) for t in winner.thresholds}
        cutoff = select_threshold(trials, winner.default)
        candidates = {}
        for c, run in runs.items():
            repeat = fit(c, data)
            delta = check_repeat(run, repeat, c.thresholds if c == winner else (c.default,))
            if c == winner and any(evaluate(data.validation.labels, repeat.values, t) != m
                                   for t, m in trials.items()):
                raise RuntimeError("Threshold comparison changed on repeat")
            candidates[c.name] = dict(**c.describe(), validation=run.metrics, fit_seconds=run.fit_seconds,
                                      columns=0 if c == DUMMY else int(run.model[-1].coef_.size),
                                      latency=latency(run.model, data.validation.texts, c.default),
                                      label_sha256=label_digest(run.values, c.default),
                                      repeat_max_score_delta=delta)
        selected_latency = latency(selected.model, data.validation.texts, cutoff)
        other = SVM if winner != SVM else select_model(
            {c: r.metrics for c, r in runs.items() if c not in (DUMMY, SVM)})
        (ROOT / "models").mkdir(exist_ok=True)
        comparison = save_bundle(other, runs[other], data, other.default, trained, comparison=True)
        metadata = save_bundle(winner, selected, data, cutoff, trained)

    report = dict(
        scope="Fixed M02 validation only. Test count from M02 audit. No test records opened.",
        candidates=candidates, selected=metadata, comparison=comparison,
        validation=trials[cutoff], selected_latency=selected_latency,
        selected_label_sha256=label_digest(selected.values, cutoff),
        threshold_trials={str(t): m for t, m in trials.items()},
        rationale=(f"{winner.name} won the default-cutoff comparison under the ordered rule. "
                   f"F1 {selected.metrics['f1']:.4f} at {winner.default}, "
                   f"{trials[cutoff]['f1']:.4f} at {cutoff}. "
                   f"Prior baseline F1 {runs[DUMMY].metrics['f1']:.4f}."),
        selection=("Default F1 within 0.02 of best, then recall, lower FPR, precision, LR, "
                   "simpler features, unweighted. Change cutoff only for >=0.02 F1 gain "
                   "without recall loss."),
        measurement=("Single CPU thread. Warm batch of one including text transformation and "
                     "threshold. PR-AUC trapezoidal. Undefined precision is null. "
                     "Matrix rows true, columns predicted, order 0,1."),
        repeatability=dict(fits_per_candidate=2, score_atol=TOLERANCE, labels_and_default_metrics_equal=True),
        influential_columns=influences(selected.model),
        interpretation="Zero-based pipeline columns. Coefficients are associations, not causal explanations.",
    )
    write_json(ROOT / REPORT, report)
    return report
