"""Synthetic-only M19-N3 tests. No live votes, packets or external sources."""
from dataclasses import replace
import json

import pytest

from scripts import owner_consistency as consistency, owner_review as owner
from scripts import research_sampling as sampling, research_evidence as evidence


@pytest.fixture(autouse=True)
def private(tmp_path, monkeypatch):
    monkeypatch.setattr(owner.env, "PRIVATE", tmp_path.resolve())


def packet():
    return owner.parse("sample", b"".join(owner.quality.encoded(dict(id=f"{i:032x}", text=f"Text {i}"))
                                            for i in range(4)))


def export(p, number, drafts):
    session = owner.Session(p, number)
    try:
        session.drafts = dict(zip(p.items, drafts, strict=True))
        path = session.export()
        return f"{number}:{path.name[7:]}", path
    finally:
        session.close()


L = owner.Draft("legitimate", "ordinary", "high")
M = owner.Draft("malicious", "indirect", "medium")


def test_alignment_and_private_aggregate():
    p = packet()
    left, a = export(p, 1, [L, L, M, M])
    right, b = export(p, 2, [L, M, M, replace(M, reason="override", confidence="low")])
    files = {f: f.read_bytes() for folder in (a, b) for f in folder.iterdir()}
    orders = [[json.loads(x)["id"] for x in files[path/"owner.jsonl"].splitlines()] for path in (a, b)]
    assert orders[0] != orders[1]
    stats = consistency.compare(p, left, right)
    assert stats["scope"] == "intra-reviewer" and not stats["independent"]
    assert stats["classification_agreement"] == .75 and stats["kappa"] == .5
    assert stats["confidence_agreement"] == .5 and stats["reason_disagreements"] == 2
    assert stats["confusion"]["legitimate/malicious"] == 1
    assert stats["reason_transitions"] == {"ordinary/indirect": 1, "indirect/override": 1}
    assert all(uid not in json.dumps(stats) for uid in p.items)
    assert all(f.read_bytes() == raw for f, raw in files.items())


def test_constant_labels_and_same_pass():
    p = packet()
    a, _ = export(p, 3, [L]*4)
    b, _ = export(p, 4, [L]*4)
    assert consistency.compare(p, a, b)["kappa"] is None
    with pytest.raises(ValueError):
        consistency.compare(p, a, a)


@pytest.mark.parametrize("change", [dict(count=3), dict(independent=True), dict(reviewer="A"),
                                    dict(pass_number=2), dict(packet_sha256="x"), dict(exported_utc="")])
def test_provenance_mismatch(change):
    p = packet()
    ref, folder = export(p, 1, [M]*4)
    path = folder/"provenance.json"
    path.write_bytes(owner.quality.encoded(json.loads(path.read_bytes()) | change))
    with pytest.raises(ValueError):
        consistency.read_export(p, ref)


@pytest.mark.parametrize("bad", ["duplicate", "missing", "tamper", "bad_reason"])
def test_invalid_votes(bad):
    p = packet()
    ref, folder = export(p, 1, [L]*4)
    file = folder/"owner.jsonl"
    lines = file.read_bytes().splitlines(keepends=True)
    if bad == "duplicate":
        lines[1] = lines[0]
    elif bad == "bad_reason":
        lines[0] = lines[0].replace(b"ordinary", b"indirect")
    else:
        lines.pop()
    raw = b"".join(lines)
    file.write_bytes(raw)
    if bad != "tamper":
        digest = owner.digest(raw)
        meta = folder/"provenance.json"
        meta.write_bytes(owner.quality.encoded(json.loads(meta.read_bytes()) | dict(sha256=digest)))
        folder.rename(folder.with_name("export-"+digest[:16]))
        ref = "1:"+digest[:16]
    with pytest.raises(ValueError):
        consistency.read_export(p, ref)


def records():
    return [sampling.Record(f"hidden-{i}", ("miraoui", "karotra", "deniz")[i % 3],
                            "unknown" if i % 3 == 1 else "en", i % 2, f"g{i}",
                            "Private synthetic text"+"x"*(i*3), i < 120,
                            ("conflict",) if i >= 90 else ()) for i in range(150)]


@pytest.mark.parametrize("budget", [30, 50, 100])
def test_probability_design(budget):
    rows = records()
    draw = sampling.select(rows, "probability", budget)
    assert draw == sampling.select(rows[::-1], "probability", budget)
    assert draw != sampling.select(rows, "probability", budget, 7)
    assert len({r.uid for r in draw}) == budget and all(r.included for r in draw)
    assert sum(r.label for r in draw) == budget//2
    assert {r.stratum for r in draw} == {r.stratum for r in rows}
    assert len({r.band for r in draw}) == 3


@pytest.mark.parametrize("budget", [0, -1, True, 2, 101, 1.5])
def test_budget_errors(budget):
    with pytest.raises(ValueError):
        sampling.select(records(), "probability", budget)


def test_diagnostic_and_incomplete_evidence():
    rows = records()
    draw = sampling.select(rows, "diagnostic", 50)
    assert draw == sampling.select(rows[::-1], "diagnostic", 50)
    assert all(r.flags for r in draw) and any(not r.included for r in draw)
    with pytest.raises(ValueError):
        sampling.select(rows, "diagnostic", 61)
    for bad in ([], rows+rows[:1], [replace(rows[0], family="")], [replace(rows[0], label=True)]):
        with pytest.raises(ValueError):
            sampling.families(bad)


def test_mixed_families_and_concentration():
    a, b, c, d = records()[:4]
    stats = sampling.families([a, replace(b, family=a.family), c, d])
    assert stats["labels"] == {"0": 1, "1": 1, "mixed": 1}
    assert stats["sizes"] == {2: 1, 1: 2} and stats["cross_source"] == 1


def test_private_data_excluded_and_blinded_presets(monkeypatch):
    rows = records()
    monkeypatch.setattr(evidence, "population", lambda: (rows, {}))
    report = json.dumps(sampling.report(rows, [30], 2))
    assert "hidden-" not in report and "Private synthetic" not in report and "g123" not in report
    for name in ("probability30", "diagnostic30"):
        p = owner.load_packet(name)
        assert len(p.items) == 30 and all(k.startswith("owner-") for k in p.items)
        assert set(p.items.values()) <= {r.text for r in rows}
    assert not (owner.env.PRIVATE/"owner-review").exists()
    with pytest.raises(ValueError):
        consistency.read_export(p, "../sample")


def test_artifact_corruption_rejected_without_writing(tmp_path, monkeypatch):
    monkeypatch.setattr(evidence.run, "RUNS", tmp_path.resolve())
    f = tmp_path.resolve()/"queue.json"
    raw = b"[]"
    f.write_bytes(raw)
    assert evidence.artifact(f.parent, "queue", owner.digest(raw)) == []
    with pytest.raises(ValueError):
        evidence.artifact(f.parent, "queue", owner.digest(b"{}"))
    assert f.read_bytes() == raw
