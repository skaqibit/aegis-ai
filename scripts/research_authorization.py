"""Offline consistency checks for a prospective freeze. Never grants execution."""
from dataclasses import asdict, dataclass
import hashlib
import re
import time

from scripts import research_lifecycle as life, research_run as run
from scripts.research_env import require


@dataclass(frozen=True)
class Partition:
    publisher: str
    source_sha256: str
    membership_sha256: str
    count: int


@dataclass(frozen=True)
class Snapshot:
    """Independently observed fingerprints, never populated from an approval."""

    train: Partition
    validation: Partition
    manifest: str
    code_sha256: str
    lock_sha256: str
    weights_sha256: str
    tokenizer_sha256: str


def _digest(value: str) -> None:
    require(type(value) is str and re.fullmatch(run.HASH, value), "Invalid fingerprint")


def verify_evidence(config: bytes, evidence: bytes, observed: Snapshot, *,
                    config_pin: str, evidence_pin: str, receipts: dict[str, bytes]) -> None:
    """Check canonical bytes against separately trusted pins and observed inputs.

    No file discovery, receipt interpretation, identity proof or real gate transition.
    The caller must independently establish the pins and inspect receipt contents.
    """
    base = life.plan()
    for raw, pin in ((config, config_pin), (evidence, evidence_pin)):
        _digest(pin)
        require(type(raw) is bytes and hashlib.sha256(raw).hexdigest() == pin, "Unapproved bytes")
    for key in ("manifest", "code_sha256", "lock_sha256", "weights_sha256", "tokenizer_sha256"):
        value = getattr(observed, key)
        _digest(value)
        if key in base["bootstrap"]:
            require(value == base["bootstrap"][key], "Bootstrap drift")
    for part, publisher in ((observed.train, "miraoui"), (observed.validation, "karotra")):
        require(part.publisher == publisher and type(part.count) is int and part.count > 0,
                "Invalid development role")
        _digest(part.source_sha256)
        _digest(part.membership_sha256)
    require(observed.train.source_sha256 != observed.validation.source_sha256
            and observed.train.membership_sha256 != observed.validation.membership_sha256,
            "Repeated partition")
    policy = base["evaluation"]
    require(observed.validation.count >= policy["min_positive"] + policy["min_negative"],
            "Insufficient validation size")
    # Exact reconstruction rejects extra fields, duplicate keys and bool/number aliases.
    # Inherit every training, resource, window and evaluation constraint via the pinned plan.
    expected = dict(schema="m19-freeze-1", authorized=True, parent=life.PIN,
                    inputs=asdict(observed), budget=base["budget"], independent_access=False)
    require(config == run.encode(expected), "Incompatible freeze")
    require(type(receipts) is dict and set(receipts) == set(base["requires"]), "Evidence incomplete")
    hashes = {}
    for name, raw in receipts.items():
        require(type(raw) is bytes and raw.strip(), "Empty receipt")
        hashes[name] = hashlib.sha256(raw).hexdigest()
    require(len(set(hashes.values())) == len(hashes), "Reused receipt")
    require(evidence == run.encode(dict(schema="m19-evidence-1", authorized=True,
                                        config_sha256=config_pin, receipts=hashes)),
            "Evidence drift")


@dataclass(frozen=True)
class ApprovalTrust:
    """Provision out of band. Never derive the public key or pins from a submission."""

    public_key: bytes
    experiment: str
    config_pin: str
    evidence_pin: str


def verify_approval(config: bytes, evidence: bytes, observed: Snapshot, *,
                    receipts: dict[str, bytes], trust: ApprovalTrust | None,
                    statement: bytes, signature: bytes, issued: int, expires: int) -> None:
    """Application-side verification only. No grant, key discovery or runner dispatch."""
    require(isinstance(trust, ApprovalTrust) and type(trust.public_key) is bytes
            and len(trust.public_key) == 32, "Missing approval trust")
    _digest(trust.experiment)
    require(type(issued) is int and type(expires) is int and 0 < issued <= time.time() < expires,
            "Approval outside validity period")
    expected = run.encode(dict(schema="aegis-owner-v1", scope="m19-development-only",
                               consent=True, independent_access=False, experiment=trust.experiment,
                               config=trust.config_pin, evidence=trust.evidence_pin,
                               issued=issued, expires=expires))
    require(type(statement) is bytes and statement == expected and type(signature) is bytes
            and len(signature) == 64, "Invalid approval statement")
    # Only the existing application environment supplies this library.
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    try:
        Ed25519PublicKey.from_public_bytes(trust.public_key).verify(signature, statement)
    except InvalidSignature:
        raise ValueError("Unverified approval") from None
    verify_evidence(config, evidence, observed, config_pin=trust.config_pin,
                    evidence_pin=trust.evidence_pin, receipts=receipts)
