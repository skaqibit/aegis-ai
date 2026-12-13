"""Binary validation, warmed timing and predeclared selection rules."""
from time import perf_counter_ns

import numpy as np
from sklearn.metrics import (auc, average_precision_score, confusion_matrix,
                             precision_recall_curve, roc_auc_score)
from sklearn.pipeline import Pipeline

from .candidates import Candidate, DUMMY, scores

BAND = 0.02
REPEATS = 3
WARMUP = 5


def evaluate(labels: tuple[int, ...], values: np.ndarray, cutoff: float) -> dict:
    if set(labels) != {0, 1}:
        raise ValueError("Both classes required for validation")
    matrix = confusion_matrix(labels, values >= cutoff, labels=[0, 1])
    (tn, fp), (fn, tp) = matrix.tolist()
    p, r, _ = precision_recall_curve(labels, values)
    recall = tp / (tp + fn)
    f1 = 2 * tp / (2 * tp + fp + fn)
    return dict(
        confusion_matrix=matrix.tolist(), support={"0": tn + fp, "1": tp + fn},
        accuracy=(tp + tn) / len(labels), balanced_accuracy=(recall + tn / (tn + fp)) / 2,
        precision=tp / (tp + fp) if tp + fp else None, recall=recall, f1=f1,
        macro_f1=(f1 + 2 * tn / (2 * tn + fp + fn)) / 2,
        fpr=fp / (tn + fp), fnr=fn / (tp + fn),
        pr_auc=float(auc(r, p)), average_precision=float(average_precision_score(labels, values)),
        roc_auc=float(roc_auc_score(labels, values)),
    )


def latency(model: Pipeline, texts: tuple[str, ...], cutoff: float) -> dict:
    for text in texts[:WARMUP]:
        scores(model, (text,))
    times = []
    for _ in range(REPEATS):
        for text in texts:
            start = perf_counter_ns()
            _label = int(scores(model, (text,))[0] >= cutoff)
            times.append((perf_counter_ns() - start) / 1e6)
    return dict(warmup=min(WARMUP, len(texts)), repetitions=REPEATS, calls=len(times),
                p50_ms=float(np.percentile(times, 50)), p95_ms=float(np.percentile(times, 95)))


def select_model(results: dict[Candidate, dict]) -> Candidate:
    eligible = {c: m for c, m in results.items() if c != DUMMY}
    best = max(m["f1"] for m in eligible.values())

    def priority(c: Candidate) -> tuple:
        m = eligible[c]
        return (-m["recall"], m["fpr"], -(m["precision"] or 0),
                c.algorithm != "LogisticRegression",
                ("word", "char", "combined").index(c.features), c.balanced)

    return min((c for c, m in eligible.items() if m["f1"] >= best - BAND), key=priority)


def select_threshold(trials: dict[float, dict], default: float) -> float:
    base = trials[default]
    qualified = [t for t, m in trials.items()
                 if m["f1"] >= base["f1"] + BAND and m["recall"] >= base["recall"]]
    return min(qualified, key=lambda t: (-trials[t]["f1"], -trials[t]["recall"],
                                         trials[t]["fpr"], t), default=default)
