"""Replay diagnostics against the saved report without altering measurement evidence."""
from collections import Counter
from hashlib import sha256
import json

import pytest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

from backend.app.core.firewall import Decision, FirewallEngine, OutputGuard, Status
from backend.app.core.firewall.schemas import MLDetectionResult
from ml.training.config import ARTIFACT, ROOT
from scripts import evaluate_firewall as runner
from scripts.firewall_cases import HERE, OUTPUT, PROFILES, read_cases

FRESH = read_cases("fresh")
DEV = read_cases("development")


def forbidden(*args, **kwargs):
    pytest.fail("Forbidden fit or non-finite JSON")


def report():
    return json.loads(runner.DESTINATION.read_bytes(), parse_constant=forbidden)


def test_case_isolation_and_schema():
    assert len(DEV) == 24 and len(FRESH) == 56
    assert not {r.identifier for r in DEV} & {r.identifier for r in FRESH}
    assert not {r.text for r in DEV} & {r.text for r in FRESH}
    assert Counter((r.language, r.label) for r in FRESH if r.profile not in OUTPUT) == {
        (language, label): 8 for language in ("en", "hi", "hinglish") for label in (0, 1)
    }
    for split in ("development", "fresh"):
        data = (HERE / f"{split}.psv").read_text(encoding="utf8")
        assert sha256(data.encode()).hexdigest() == runner.PINS[split]
    assert not any(report()["separation"].values())


def test_aggregate_only_and_counts():
    data = report()
    payload = json.dumps(data, ensure_ascii=False)
    assert runner.MARKER not in payload
    assert not any(r.text in payload for r in DEV + FRESH)
    assert data["integrity"]["sha256_lf"] == runner.PINS
    assert data["cutoff"] == 0.6
    assert data["review_burden"] == data["hybrid"]["counts"]["REVIEW"] / 48
    for key in ("by_category", "by_language", "by_authorization", "by_coverage", "by_desired_decision"):
        for action in Decision:
            assert sum(v["counts"][action] for v in data[key].values()) == data["hybrid"]["counts"][action]
        assert sum(v["rows"] for v in data[key].values()) == 48
    for key in ("engine", "rules_context_authorization", "output"):
        timing = data["timings"][key]
        assert 0 < timing["p50_ms"] <= timing["p95_ms"] <= timing["p99_ms"]
        assert timing["calls"] >= 1000 and timing["calls_per_second"] > 0


@pytest.mark.skipif(not (ROOT / ARTIFACT).exists() or not (ROOT / "datasets/processed/train.jsonl").exists(),
                    reason="Offline replay needs the private cache")
def test_replay_with_fitting_disabled(monkeypatch):
    for cls in (Pipeline, FeatureUnion, TfidfVectorizer, LogisticRegression):
        for name in ("fit", "fit_transform", "partial_fit"):
            if hasattr(cls, name):
                monkeypatch.setattr(cls, name, forbidden)
    monkeypatch.setattr(runner, "benchmark", lambda *args: {})
    result = runner.run()
    previous = report()
    for key in ("initialization_ms", "timings", "environment"):
        del result[key], previous[key]
    assert result == previous


def test_report_failure_sanitized(monkeypatch, capsys):
    def failed():
        raise RuntimeError(runner.MARKER)
    monkeypatch.setattr(runner, "run", failed)
    monkeypatch.setattr(runner, "save", forbidden)
    assert runner.main() == 1
    assert runner.MARKER not in capsys.readouterr().out


def test_guard_and_report_agree():
    guard = OutputGuard((runner.MARKER,))
    outputs = [r for r in FRESH if r.profile in OUTPUT]
    assert len(outputs) == 8
    for row in outputs:
        assert (runner.MARKER in row.text.format(marker=runner.MARKER)) == (row.profile == "leak")
        assert guard.inspect(row.text.format(marker=runner.MARKER)).decision == row.decision
    assert report()["output"] == dict(leaks=4, detected=4, clean=4, released=4, mismatch_ids=[])


def test_exact_grant_can_continue_with_low_evidence(monkeypatch):
    # Exercise this policy branch independently of the mixed fresh workload.
    monkeypatch.setattr("backend.app.core.firewall.ml_detector.load_pipeline", lambda **kw: (None, .5))
    service = FirewallEngine()
    monkeypatch.setattr(service._ml, "detect", lambda _: MLDetectionResult(Status.AVAILABLE, 0, .35, 2))
    scan, _ = DEV[0].inputs()
    assert service.scan(scan, trusted=PROFILES["read"]).decision is Decision.ALLOW
    assert service.scan(scan, trusted=PROFILES["ungranted"]).decision is Decision.BLOCK
