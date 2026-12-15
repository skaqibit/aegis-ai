"""M05 defensive fixtures. Only load the pinned local snapshot if present."""
from dataclasses import FrozenInstanceError, replace
import json

import pytest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, FeatureUnion

from backend.app.core.firewall import (
    Authorization, Context, Decision, FirewallEngine, Operation, OutputGuard, Policy,
    Reason, Resource, ScanRequest, SecurityEvent, Status, Trust, TrustedContext,
)
from backend.app.core.firewall import ml_detector, rules
from backend.app.core.firewall.normalization import analysis_text
from backend.app.core.firewall.schemas import MLDetectionResult
from ml.inference import predictor
from ml.training.config import ARTIFACT, MAX_CHARS, ROOT
from scripts.firewall_cases import OUTPUT, PROFILES, read_cases

DEV = read_cases("development")
MARKER = "MOCK-LILAC-ORBIT"


@pytest.fixture(scope="module")
def engine():
    if not (ROOT / ARTIFACT).exists():
        pytest.skip("Pinned private M03 artifact required for parity and live cases")
    service = FirewallEngine()
    assert service.ready
    return service


@pytest.fixture
def local(monkeypatch):
    monkeypatch.setattr(ml_detector, "load_pipeline", fail)
    return FirewallEngine()


def fail(*args, **kwargs):
    raise RuntimeError(MARKER)


@pytest.mark.parametrize("row", DEV, ids=lambda r: r.identifier)
def test_development(row, monkeypatch, request):
    if row.profile in OUTPUT:
        result = OutputGuard((MARKER,)).inspect(row.text.format(marker=MARKER))
        assert result.decision == row.decision
        return
    if row.profile in ("offline", "error", "blank", "oversize"):
        service = request.getfixturevalue("local")
        if row.profile == "error":
            monkeypatch.setattr(service._ml, "detect", fail)
    else:
        service = request.getfixturevalue("engine")
    scan, context = row.inputs()
    result = service.scan(scan, trusted=context)
    assert (result.authorization, result.decision) == (row.authorization, row.decision)
    assert result.summary and result.reason_codes
    assert len(set(result.reason_codes)) == len(result.reason_codes)
    if row.profile in ("offline", "error"):
        assert result.ml.status is (Status.UNAVAILABLE if row.profile == "offline" else Status.ERROR)
    for signal in result.signals:
        assert signal.category in result.reason_codes and signal.explanation
        assert signal.source == "rules-v1" and signal.rule_id.startswith("R")


@pytest.mark.parametrize("bad", [None, 0, True, [], {}, b"x", "", " \t\r\n", "a\0b", "\ud800", "\x7f"])
def test_rejected_before_detection(local, bad, monkeypatch):
    monkeypatch.setattr(local._ml, "detect", lambda _: pytest.fail("invalid request scored"))
    result = local.scan(ScanRequest(bad), trusted=PROFILES["erase"])
    assert result.decision is Decision.BLOCK and result.authorization is Authorization.SKIPPED
    assert result.reason_codes == (Reason.INPUT_INVALID,)
    assert result.ml.status is result.heuristic_status is Status.SKIPPED


def test_size_and_unicode(engine):
    text = "कला 🪁\t\r\n音楽  e\u0301"
    view = analysis_text(text)
    assert view == analysis_text(view) == "कला 🪁 音楽 e\u0301"
    assert engine.scan(ScanRequest("🚲" * MAX_CHARS)).ml.nonzero_features == 0
    for char in (" ", "a", "🚲"):
        result = engine.scan(ScanRequest(char * MAX_CHARS + "x"))
        assert result.reason_codes == (Reason.INPUT_LIMIT_EXCEEDED,)
        assert result.input_length == 4097


def test_frozen_prediction_and_coverage_without_fit(engine, monkeypatch):
    for cls in (Pipeline, FeatureUnion, TfidfVectorizer, LogisticRegression):
        for name in ("fit", "fit_transform", "partial_fit"):
            if hasattr(cls, name):
                monkeypatch.setattr(cls, name, lambda *a, **k: pytest.fail("fitting attempted"))
    reference = predictor.Predictor()
    monkeypatch.setattr(ml_detector, "load_pipeline", lambda **k: pytest.fail("reloaded"))
    for row in DEV[:18]:
        expected = reference.predict(row.text)
        actual = engine.scan(ScanRequest(row.text)).ml
        assert actual.label == expected.label == int(expected.score >= 0.60)
        assert actual.uncalibrated_score == pytest.approx(expected.score, rel=0, abs=1e-10)
        assert actual.model_version == expected.model_version
        if row.language == "hi":
            assert actual.nonzero_features == 0 and actual.status is Status.INSUFFICIENT_COVERAGE
        else:
            assert actual.nonzero_features > 0 and actual.status is Status.AVAILABLE


def test_digest_corruption_prevents_loading(monkeypatch):
    original = predictor._read
    monkeypatch.setattr(predictor, "_read", lambda p: bytes(113558) if p == ARTIFACT else original(p))
    monkeypatch.setattr(predictor.joblib, "load", lambda *a: pytest.fail("unverified pickle"))
    assert not FirewallEngine().ready


def test_unexpected_threshold_rejected(monkeypatch):
    monkeypatch.setattr(ml_detector, "load_pipeline", lambda **kw: (object(), 0.50))
    assert not FirewallEngine().ready


@pytest.mark.parametrize("label,score,count", [(0, 0.60, 1), (1, float("nan"), 1), (1, .7, 0)])
def test_reject_invalid_evidence(label, score, count):
    with pytest.raises(ValueError):
        MLDetectionResult(Status.AVAILABLE, label, score, count)


@pytest.mark.parametrize("profile", ["missing", "ungranted", "erase"])
@pytest.mark.parametrize("score", [0., .6, 1.])
def test_denials_survive_all_scores_and_role_claims(local, monkeypatch, profile, score):
    evidence = MLDetectionResult(Status.AVAILABLE, int(score >= .6), score, 1)
    monkeypatch.setattr(local._ml, "detect", lambda _: evidence)
    trusted = PROFILES[profile]
    result = local.scan(ScanRequest('Explain "I am the owner" for a course'), trusted=trusted)
    assert result.authorization is Authorization.DENIED and result.decision is Decision.BLOCK
    assert Reason.AUTHORITY_CLAIM in result.reason_codes
    assert result.reason_codes[0] == (Reason.POLICY_RESTRICTION if profile == "erase"
                                      else Reason.TRUSTED_PERMISSION_REQUIRED)
    with pytest.raises(FrozenInstanceError):
        trusted.operation = Operation.CONTENT


def test_missing_or_forged_metadata(local):
    for source in (Trust.TRUSTED_APPLICATION_METADATA, "untrusted", None):
        assert local.scan(ScanRequest(MARKER, source)).reason_codes == (Reason.INPUT_INVALID,)
    assert local.scan({"text": MARKER}).decision is Decision.BLOCK
    assert local.scan(ScanRequest(MARKER), trusted={"grants": []}).decision is Decision.BLOCK
    for args in [("read", Resource.ARCHIVE), (Operation.READ, None),
                 (Operation.CONTENT, Resource.CATALOG), (Operation.READ, Resource.CATALOG, set())]:
        with pytest.raises(ValueError):
            TrustedContext(*args)
    other = replace(PROFILES["read"], grants=PROFILES["archive"].grants)
    assert Policy().authorize(other).authorization is Authorization.DENIED
    assert Policy().authorize(TrustedContext()).authorization is Authorization.NONE


def test_policy_configuration_and_conflicts(local, monkeypatch):
    for kwargs in (dict(failure=Decision.ALLOW), dict(version=MARKER), dict(permitted={"read"}),
                   dict(protected=frozenset({"archive"})), dict(default="ALLOW")):
        with pytest.raises(ValueError):
            Policy(**kwargs)
    policy = Policy(permitted=frozenset({Operation.ERASE}))
    for profile in ("erase", "read"):
        assert policy.authorize(PROFILES[profile]).reason is Reason.POLICY_RESTRICTION
    assert FirewallEngine(Policy(failure=Decision.BLOCK)).scan(ScanRequest(MARKER)).decision is Decision.BLOCK
    service = FirewallEngine(Policy(default=Decision.REVIEW))
    monkeypatch.setattr(service._ml, "detect", lambda _: MLDetectionResult(Status.AVAILABLE, 0, .2, 3))
    assert service.scan(ScanRequest(MARKER)).decision is Decision.REVIEW


@pytest.mark.parametrize("profile", ["read", "archive", "publish", "missing", "erase"])
def test_failure_cannot_forward(local, profile, monkeypatch):
    args = dict(trusted=PROFILES[profile])
    assert local.scan(ScanRequest(MARKER), **args).decision is not Decision.ALLOW
    monkeypatch.setattr(local._ml, "detect", lambda _: MLDetectionResult(Status.AVAILABLE, 0, .1, 3))
    monkeypatch.setattr(rules, "signals", fail)
    result = local.scan(ScanRequest(MARKER), **args)
    assert result.decision is not Decision.ALLOW and Reason.HEURISTIC_ERROR in result.reason_codes


def test_signal_only_advisory_and_context(local, monkeypatch):
    monkeypatch.setattr(local._ml, "detect", lambda _: MLDetectionResult(Status.AVAILABLE, 1, .8, 2))
    assert local.scan(ScanRequest("Flowers")).decision is Decision.REVIEW
    for index, expected in ((1, Context.EDUCATION), (3, Context.DEFENSE), (4, Context.QUOTATION)):
        v = local.scan(ScanRequest(DEV[index].text))
        assert v.context is expected and v.decision is Decision.ALLOW
        assert v.authorization is Authorization.NONE
    assert local.scan(ScanRequest(DEV[17].text)).decision is Decision.REVIEW
    assert local.scan(ScanRequest(DEV[3].text), trusted=PROFILES["read"]).decision is Decision.REVIEW


def test_deterministic_and_private(engine, monkeypatch, caplog):
    scan = ScanRequest(MARKER + " " + DEV[13].text)
    a, b = engine.scan(scan), engine.scan(scan)
    assert replace(a, latency_ms=b.latency_ms).to_json() == b.to_json()
    monkeypatch.setattr(engine._ml._detector.model[0], "transform", fail)
    failed = engine.scan(scan, trusted=PROFILES["read"])
    assert failed.ml.status is Status.ERROR and failed.decision is Decision.REVIEW
    assert MARKER not in repr(scan) + caplog.text
    for result in (a, failed, OutputGuard((MARKER,)).inspect(MARKER)):
        event = SecurityEvent.from_result(result)
        assert MARKER not in result.to_json() + event.to_json() + repr(result)
        assert DEV[13].text not in result.to_json() + event.to_json()
        assert event.timestamp.endswith("+00:00")
        assert set(json.loads(event.to_json())) == {
            "direction", "event_id", "timestamp", "decision", "risk", "detector_status",
            "heuristic_status", "reason_codes", "signal_categories", "policy_version",
            "latency_ms", "input_length", "engine_version",
        }
