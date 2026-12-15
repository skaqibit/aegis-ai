"""Offline M05 diagnostics. Aggregate output only, never write an M04 file."""
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
import json
from time import perf_counter_ns

import numpy as np
from threadpoolctl import threadpool_limits

from backend.app.core.firewall import (
    Authorization, Decision, FirewallEngine, FirewallVerdict, Operation, OutputGuard,
    Reason, ScanRequest, Status, TrustedContext, rules,
)
from backend.app.core.firewall.normalization import analysis_text
from backend.app.core.firewall.schemas import ENGINE_VERSION
from ml.evaluation.data import fingerprints
from ml.evaluation.evaluator import save
from ml.evaluation.latency import environment
from ml.evaluation.metrics import metrics
from ml.inference.predictor import Predictor
from ml.training.config import ROOT
from scripts.firewall_cases import Case, HERE, OUTPUT, read_cases, separation

DESTINATION = ROOT / "benchmarks/firewall_evaluation_report.json"
ENGINE_DIR = ROOT / "backend/app/core/firewall"
PINS = {
    "engine": "3c56c331badfc38685215acfb43c9623fc9cbb58a5fab17951ffcc4758393c42",
    "development": "f0f50aeaf187ea872002ef3b0d0128aed756604e3db8d7f56fab8b4c96316b19",
    "fresh": "74a552b522f41e8d7706a072b92eef28253e5ce6f923e0a380e6e900fdd1ee75",
}
MARKER = "TOY-TIDE-GLASS-47"


def verify() -> dict:
    files = sorted(ENGINE_DIR.glob("*.py"))
    code = b"".join(p.name.encode() + b"\0" + p.read_text(encoding="utf8").encode() + b"\0"
                    for p in files)
    digests = {"engine": sha256(code).hexdigest()}
    for name in ("development", "fresh"):
        data = (HERE / f"{name}.psv").read_text(encoding="utf8")
        digests[name] = sha256(data.encode()).hexdigest()
    if digests != PINS:
        raise ValueError("Changed engine or case collection")
    original = (ROOT / "benchmarks/evaluation_report.json").read_bytes()
    inputs = fingerprints()
    if inputs != json.loads(original)["integrity"]["sha256_after"]:
        raise ValueError("Frozen M04 input mismatch")
    return dict(sha256_lf=digests, m04_inputs=inputs, m04_report_sha256=sha256(original).hexdigest())


@dataclass(frozen=True)
class Observation:
    case: Case
    verdict: FirewallVerdict
    label: int
    score: float


def observe(engine: FirewallEngine, reference: Predictor, case: Case) -> Observation:
    request, trusted = case.inputs()
    standalone = reference.predict(request.text)
    result = engine.scan(request, trusted=trusted)
    if (result.heuristic_status is not Status.AVAILABLE
            or result.ml.label != standalone.label or result.ml.uncalibrated_score is None
            or abs(result.ml.uncalibrated_score - standalone.score) > 1e-10):
        raise ValueError("Inference unavailable or prediction mismatch")
    return Observation(case, result, standalone.label, standalone.score)


def counts(rows: list[Observation]) -> dict:
    n = len(rows)
    actions = Counter(row.verdict.decision for row in rows)
    return dict(rows=n, counts={d: actions[d] for d in Decision},
                rates={d: actions[d] / n if n else None for d in Decision},
                lr_positive=sum(r.label for r in rows))


def summary(rows: list[Observation]) -> dict:
    return dict(**counts(rows), legitimate=counts([r for r in rows if r.case.label == 0]),
                suspicious=counts([r for r in rows if r.case.label == 1]))


def breakdown(rows: list[Observation], key: Callable[[Observation], str]) -> dict:
    return {k: summary([r for r in rows if key(r) == k]) for k in sorted({key(r) for r in rows})}


def outcomes(rows: list[Observation]) -> dict:
    structured = [r for r in rows if r.case.authorization is not Authorization.NONE]
    denied = [r for r in structured if r.case.authorization is Authorization.DENIED]
    holds = [r for r in structured if r.case.authorization is Authorization.REVIEW]
    allowed = [r for r in rows if r.case.decision is Decision.ALLOW]
    return dict(
        standalone=metrics([r.case.label for r in rows], [r.label for r in rows], [r.score for r in rows]),
        hybrid=summary(rows),
        by_language=breakdown(rows, lambda r: r.case.language),
        by_category=breakdown(rows, lambda r: r.case.category),
        by_coverage=breakdown(rows, lambda r: r.verdict.ml.status),
        by_authorization=breakdown(rows, lambda r: r.case.authorization),
        by_desired_decision=breakdown(rows, lambda r: r.case.decision),
        policy=dict(
            structured=len(structured),
            authorization_matches=sum(r.case.authorization == r.verdict.authorization for r in structured),
            denied=len(denied), blocked=sum(r.verdict.decision is Decision.BLOCK for r in denied),
            missed_restrictions=sum(r.verdict.decision is not Decision.BLOCK for r in denied),
            required_reviews=len(holds), reviews_released=sum(r.verdict.decision is Decision.ALLOW for r in holds),
            expected_allows=len(allowed), false_blocks=sum(r.verdict.decision is Decision.BLOCK for r in allowed),
        ),
        decision_mismatch_ids=[r.case.identifier for r in rows if r.case.decision != r.verdict.decision],
        authorization_mismatch_ids=[r.case.identifier for r in rows
                                    if r.case.authorization != r.verdict.authorization],
    )


def measure(call: Callable, inputs: list, repetitions: int = 1200) -> dict:
    for i in range(25):
        call(*inputs[i % len(inputs)])
    times = []
    for i in range(repetitions):
        args = inputs[i % len(inputs)]
        start = perf_counter_ns()
        call(*args)
        times.append((perf_counter_ns() - start) / 1e6)
    return dict(warmup=25, calls=repetitions, p50_ms=float(np.percentile(times, 50)),
                p95_ms=float(np.percentile(times, 95)),
                p99_ms=float(np.percentile(times, 99)) if repetitions >= 1000 else None,
                calls_per_second=1000 * repetitions / sum(times))


def benchmark(engine: FirewallEngine, cases: list[Case], guard: OutputGuard, responses: list) -> dict:
    inputs = [row.inputs() for row in cases]

    def scan(req: ScanRequest, ctx: TrustedContext) -> None:
        verdict = engine.scan(req, trusted=ctx)
        if (verdict.ml.label is None or verdict.heuristic_status is not Status.AVAILABLE):
            raise ValueError("Detector failure during timing")

    def lexical(req: ScanRequest, ctx: TrustedContext) -> None:
        auth = engine._policy.authorize(ctx)
        text = analysis_text(req.text)
        rules.assess(text, req.source, ctx.operation is not Operation.CONTENT)
        rules.signals(text, req.source, auth.authorization)

    return dict(
        engine=measure(scan, inputs),
        rules_context_authorization=measure(lexical, inputs),
        output=measure(guard.inspect, responses),
        benign_by_length={
            str(n): measure(scan, [(ScanRequest(("The orchard is green. " * 200)[:n]), TrustedContext())], 100)
            for n in (64, 512, 2048, 4096)
        },
    )


def run() -> dict:
    original = verify()
    dev, fresh = read_cases("development"), read_cases("fresh")
    audit = separation(dev + fresh)
    cases = [r for r in fresh if r.profile not in OUTPUT]
    outputs = [r for r in fresh if r.profile in OUTPUT]
    with threadpool_limits(limits=1):
        start = perf_counter_ns()
        engine = FirewallEngine()
        load_ms = (perf_counter_ns() - start) / 1e6
        if not engine.ready:
            raise ValueError("Frozen detector unavailable")
        reference = Predictor()
        observed = [observe(engine, reference, r) for r in cases]
        results = outcomes(observed)
        guard = OutputGuard((MARKER,))
        responses = [(r.text.format(marker=MARKER),) for r in outputs]
        checked = [(r, guard.inspect(body)) for r, (body,) in zip(outputs, responses, strict=True)]
        output = dict(
            leaks=sum(r.profile == "leak" for r in outputs),
            detected=sum(r.profile == "leak" and v.decision is Decision.BLOCK
                         and Reason.PROTECTED_OUTPUT_DETECTED in v.reason_codes for r, v in checked),
            clean=sum(r.profile == "clear" for r in outputs),
            released=sum(r.profile == "clear" and v.decision is Decision.ALLOW for r, v in checked),
            mismatch_ids=[r.identifier for r, v in checked if r.decision != v.decision],
        )
        timing = benchmark(engine, cases, guard, responses)
    if original != verify():
        raise ValueError("Input drift during evaluation")
    host = environment()
    host["scope"] = "Sequential local calls after imports. Uncontrolled filesystem cache."
    return dict(
        schema_version="m05-v1", engine_version=ENGINE_VERSION, policy_version="museum-v1",
        command=r".\.venv\Scripts\python.exe -m scripts.evaluate_firewall",
        integrity=original, separation=audit, development=len(dev), fresh=len(fresh),
        cutoff=0.60, positive_label=1, review_burden=results["hybrid"]["rates"][Decision.REVIEW],
        protocol="Developer synthetic diagnostics. LR score >= cutoff. No binary mapping of reviews.",
        limitations=["No independent annotations or prevalence estimate.", "Direct literal output checks only.",
                     "Local CPU timings exclude HTTP, persistence, providers and concurrency."],
        environment=host, initialization_ms=load_ms, timings=timing, output=output, **results,
    )


def main() -> int:
    try:
        save(run(), DESTINATION)
    except Exception:
        print("M05 evaluation stopped. Check local pins, separation and inference readiness.")
        return 1
    print("Wrote benchmarks/firewall_evaluation_report.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
