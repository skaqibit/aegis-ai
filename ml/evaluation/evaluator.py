"""Content-free M04 benchmark. Run only against a trusted local checkout."""
from collections import defaultdict
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Callable

from threadpoolctl import threadpool_limits

from ml.training.config import REPORT, ROOT
from .data import Record, fingerprints, read_inputs
from .latency import benchmark, environment
from .metrics import metrics
from .models import FROZEN, Detector, Result, load, validation_replay
from .robustness import robustness

OUTPUT = ROOT / "benchmarks/evaluation_report.json"
COMMAND = r".\.venv\Scripts\python.exe -m scripts.evaluate_models"


def length_band(row: Record) -> str:
    n = len(row.text)
    return "1-50" if n <= 50 else "51-100" if n <= 100 else "101+"


def breakdown(rows: list[Record], outcomes: list[Result], key: Callable[[Record], str]) -> dict:
    groups = defaultdict(list)
    for row, result in zip(rows, outcomes, strict=True):
        groups[key(row)].append((row.label, result.label, result.score))
    return {name: metrics(*zip(*values)) for name, values in groups.items()}


def evaluate_partition(detector: Detector, rows: list[Record]) -> tuple[dict, list[Result]]:
    texts = tuple(r.text for r in rows)
    results = detector.predict(texts)
    errors = {"fp": [], "fn": []}
    for row, result in zip(rows, results, strict=True):
        if row.label != result.label:
            errors["fn" if row.label else "fp"].append(row.sample_id)
    # All-zero sparse vectors indicate no matched features in either branch.
    features = detector.model[0].transform(texts)
    empty = features.getnnz(axis=1) == 0
    languages = breakdown(rows, results, lambda r: r.language)
    for language, stats in languages.items():
        stats["zero_feature_rows"] = sum(int(zero) for r, zero in zip(rows, empty, strict=True)
                                         if r.language == language)
    return dict(overall=breakdown(rows, results, lambda _: "all")["all"],
                by_category=breakdown(rows, results, lambda r: r.category),
                by_language=languages, by_length=breakdown(rows, results, length_band),
                error_ids=errors), results


def run() -> dict:
    before = fingerprints()
    validation, test, synthetic, data = read_inputs()
    training = json.loads((ROOT / REPORT).read_bytes())
    models = {}
    detectors = {}
    with threadpool_limits(limits=1):
        for role in FROZEN:
            detector, load_ms = load(role, training, data["training_provenance"])
            detectors[role] = detector
            models[role] = dict(metadata=training[role], load_ms=load_ms,
                                historical_validation=validation_replay(detector, role, training, validation))
        for role, detector in detectors.items():
            record = models[role]
            record["held_out"], _ = evaluate_partition(detector, test)
            record["synthetic"], results = evaluate_partition(detector, synthetic)
            record["robustness"] = robustness(detector, synthetic, results)
            for key, rows in (("held_out", test), ("synthetic", synthetic)):
                texts = tuple(r.text for r in rows)
                record[key]["performance"] = dict(single=benchmark(detector, texts, 1),
                                                  batch=benchmark(detector, texts, 16))
    after = fingerprints()
    if before != after:
        raise ValueError("Frozen inputs changed during evaluation")
    return dict(
        schema_version="aegis-m04-v1", command=COMMAND, datasets=data,
        integrity=dict(sha256_before=before, sha256_after=after),
        models=models, environment=environment(),
        protocol=dict(positive=1, cutoff="score >= threshold", matrix="truth rows, prediction columns, 0 then 1",
                      ranking="Non-interpolated average precision and ROC-AUC. Both require two classes.",
                      undefined="null for absent denominator or missing class in two-class summaries",
                      uncertainty="Two-sided 95% Wilson intervals, descriptive under dependence.",
                      timing="Cycle in file order from first row. p99 only for at least 1000 timed calls.",
                      robustness="Independent spacing, framing and applicable uppercase edits. Delta is edited minus original."),
        limitations=[
            "Validation informed selection. Only two inferred training groups.",
            "Small positive-heavy publisher test with 12 negatives and no language field.",
            "Developer labels, shared translations and broader toy policy conflicts. No independent human review.",
            "Lexical checks cannot rule out semantic overlap. No deployment prevalence estimate.",
            "Stable labels may be wrong. Scores are uncalibrated. No output or service evaluation.",
        ])


def save(report: dict, path: Path = OUTPUT) -> None:
    payload = json.dumps(report, allow_nan=False, sort_keys=True, indent=2)
    if path.resolve() != path.absolute():
        raise ValueError("Redirected report path")
    # Publish only complete JSON, even if a run is interrupted.
    stream = NamedTemporaryFile(dir=path.parent, delete=False)
    temp = Path(stream.name)
    try:
        with stream:
            stream.write((payload + "\n").encode("utf8"))
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
