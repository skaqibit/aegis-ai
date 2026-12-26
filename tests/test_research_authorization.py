"""Synthetic detached fingerprints only. No receipts are created on disk."""
from dataclasses import asdict, replace
import hashlib
import json

import pytest

from scripts import research_authorization as auth, research_lifecycle as life, research_run as run


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


@pytest.fixture
def sample():
    base = life.plan()
    asset = base["bootstrap"]
    snapshot = auth.Snapshot(
        auth.Partition("miraoui", digest(b"source-a"), digest(b"ordered-a"), 19),
        auth.Partition("karotra", digest(b"source-b"), digest(b"ordered-b"), 160),
        digest(b"fixture"), digest(b"code"), asset["lock_sha256"], asset["weights_sha256"],
        asset["tokenizer_sha256"])
    config = run.encode(dict(schema="m19-freeze-1", authorized=True, parent=life.PIN,
                             inputs=asdict(snapshot), budget=base["budget"], independent_access=False))
    receipts = {k: ("fixture-"+k).encode() for k in base["requires"]}
    evidence = run.encode(dict(schema="m19-evidence-1", authorized=True, config_sha256=digest(config),
                               receipts={k: digest(v) for k, v in receipts.items()}))
    return dict(config=config, evidence=evidence, observed=snapshot, config_pin=digest(config),
                evidence_pin=digest(evidence), receipts=receipts)


def test_consistency_cannot_enable_real(sample):
    assert auth.verify_evidence(**sample) is None
    with pytest.raises(ValueError):
        life.real_gate(life.plan())


@pytest.mark.parametrize("key", ["config", "evidence"])
@pytest.mark.parametrize("change", [False, 1, None, "true", "missing", "extra", "duplicate", "invalid"])
def test_reject_even_repinned(sample, key, change):
    obj = json.loads(sample[key])
    if change == "missing":
        del obj["authorized"]
    elif change == "extra":
        obj["test"] = {}
    else:
        obj["authorized"] = change
    raw = run.encode(obj)
    if change == "duplicate":
        raw = b'{"authorized":false,' + sample[key][1:]
    if change == "invalid":
        raw = b"{"
    sample[key] = raw
    sample[key+"_pin"] = digest(raw)
    with pytest.raises(ValueError, match="freeze|Evidence drift"):
        auth.verify_evidence(**sample)


@pytest.mark.parametrize("field,value", [
    ("max_reserved_gib", 5), ("min_free_system_gib", 1), ("min_free_disk_gib", 29),
    ("seconds_per_seed", 2701), ("cpu_fallback", True), ("cpu_fallback", 0)])
def test_budget(sample, field, value):
    obj = json.loads(sample["config"])
    obj["budget"][field] = value
    sample["config"] = run.encode(obj)
    sample["config_pin"] = digest(sample["config"])
    with pytest.raises(ValueError, match="freeze"):
        auth.verify_evidence(**sample)


@pytest.mark.parametrize("change", ["missing", "empty", "reused", "drift", "config_pin",
                                    "evidence_pin", "membership", "source", "role", "size",
                                    "code", "manifest", "tokenizer", "same", "malformed"])
def test_reject_incomplete_or_inconsistent(sample, change):
    receipts = sample["receipts"]
    a, b = list(receipts)[:2]
    obs = sample["observed"]
    if change == "missing":
        del receipts[a]
    elif change in ("empty", "reused", "drift"):
        receipts[a] = {"empty": b" ", "reused": receipts[b], "drift": b"other"}[change]
    elif change.endswith("_pin"):
        sample[change] = digest(b"other")
    elif change in ("code", "manifest", "tokenizer"):
        field = "manifest" if change == "manifest" else change+"_sha256"
        sample["observed"] = replace(obs, **{field: digest(b"other")})
    else:
        fields = dict(membership=dict(membership_sha256=digest(b"other")),
                      source=dict(source_sha256=digest(b"other")), role=dict(publisher="test"),
                      size=dict(count=95), same=dict(membership_sha256=obs.train.membership_sha256),
                      malformed=dict(source_sha256="bad"))
        sample["observed"] = replace(obs, validation=replace(obs.validation, **fields[change]))
    with pytest.raises(ValueError):
        auth.verify_evidence(**sample)


@pytest.mark.parametrize("case", ["consistent", "no-trust", "wrong-key", "damaged", "scope",
                                  "consent", "expired", "future", "experiment", "receipt", "pin"])
def test_detached_approval(sample, monkeypatch, case):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    monkeypatch.setattr(auth.time, "time", lambda: 100)
    ephemeral = Ed25519PrivateKey.generate()
    key = Ed25519PrivateKey.generate() if case == "wrong-key" else ephemeral
    trust = auth.ApprovalTrust(key.public_key().public_bytes_raw(), digest(b"fixture-experiment"),
                               sample.pop("config_pin"), sample.pop("evidence_pin"))
    issued, expires = (101 if case == "future" else 90), (100 if case == "expired" else 110)
    statement = run.encode(dict(schema="aegis-owner-v1", scope="other" if case == "scope"
                                else "m19-development-only", consent=case != "consent",
                                independent_access=False, experiment=trust.experiment,
                                config=trust.config_pin, evidence=trust.evidence_pin,
                                issued=issued, expires=expires))
    signature = ephemeral.sign(statement)
    if case == "damaged":
        signature = bytes(64)
    elif case == "experiment":
        trust = replace(trust, experiment=digest(b"another"))
    elif case == "receipt":
        del sample["receipts"]["explicit_owner_approval"]
    elif case == "pin":
        sample["config"] += b" "
    sample.update(statement=statement, signature=signature, issued=issued, expires=expires,
                  trust=None if case == "no-trust" else trust)
    if case == "consistent":
        assert auth.verify_approval(**sample) is None
        with pytest.raises(ValueError):
            life.real_gate(life.plan())
    else:
        with pytest.raises(ValueError):
            auth.verify_approval(**sample)
