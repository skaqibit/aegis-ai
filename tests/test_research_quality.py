"""Inert fixtures only. Votes below exercise arithmetic, never human evidence."""
import hashlib
import json
from pathlib import Path

import pytest

from scripts import research_review as review, research_quality as q, research_overlap as overlap
from scripts import research_subset as subset
from scripts import research_batches as data, research_checkpoint as model


def fixture(i):
    return dict(id="example/"+str(i), category="topic", split="train", language="hi",
                label=i % 2, text="नमस्ते বাংলা\n\u202etest")


def test_sample_and_blinding():
    rows = [fixture(i) for i in range(20)]
    sample = review.sample(rows)
    assert len(sample) == 4 and sample == review.sample(rows[::-1])
    a, blank, k = review.packet(sample, "A")
    b, _, l = review.packet(sample, "B")
    assert set(k).isdisjoint(l) and set(k.values()) == set(l.values())
    assert a != b and "\u202e" not in a.decode()
    assert all(set(json.loads(row)) == {"text", "id"} for row in a.splitlines())
    with pytest.raises(ValueError):
        review.decisions(blank, k)


def test_synthetic_agreement():
    a = {"a": ("legitimate", "high"), "b": ("malicious", "medium")}
    b = a | {"b": ("ambiguous", "low")}
    r, queue = review.agreement(a, b)
    assert r["agreement"] == .5 and r["kappa"] == pytest.approx(1/3) and queue == ["b"]
    assert review.agreement(b, b)[1] == ["b"]
    one = {"a": ("legitimate", "low")}
    assert review.agreement(one, one)[0]["kappa"] is None


@pytest.mark.parametrize("change", [dict(reason="unknown"), dict(label="malicious"),
                                    dict(id="no"), dict(confidence=None), dict(extra=True)])
def test_reject_invalid_ballot(change):
    item = dict(id="x", label="legitimate", reason="discussion", confidence="high")
    with pytest.raises(ValueError):
        review.decisions(q.encoded(item | change), {"x": "a"})
    with pytest.raises(ValueError):
        review.decisions(q.encoded(item)*2, {"x": "a"})


def test_agreement_workflow_only_synthetic(tmp_path, monkeypatch):
    monkeypatch.setattr(q, "RUNS", tmp_path.resolve())
    rows = [fixture(0), fixture(1)]
    root = q.create("review")
    hashes, mapping = {}, {}
    for name in ("A", "B"):
        folder = root / name
        folder.mkdir()
        items, _, mapping[name] = review.packet(rows, name)
        hashes[name] = q.write(folder / "items.jsonl", items)
        votes = [q.encoded(dict(id=x, label="legitimate", reason="ordinary", confidence="high"))
                 for x in mapping[name]]
        q.write(folder / "decisions.jsonl", b"".join(votes))
    key = q.write(root / "coordinator.json", q.encoded(mapping))
    digest = q.write(root / "manifest.json", q.encoded(dict(candidate=q.CANDIDATE, action="review",
                     result=dict(items=hashes, mapping=key))))
    q.write(root / "COMPLETE", (digest+"\n").encode())
    monkeypatch.setattr(subset, "source", lambda split: rows)
    metrics = review.execute(q.create("agreement"), [root.name+":"+digest])["metrics"]
    assert metrics["consensus_conflicts"] == metrics["escalate"] == 1


@pytest.mark.parametrize("bad", ["../runs", "review-foo:dead", "C:/tmp", ""])
def test_references_reject_paths(bad):
    with pytest.raises(ValueError):
        q.reference(bad, "review")


def test_phrase_triage():
    rows = [overlap.Item("one", "train", "garden prior system winter tree", "en"),
            overlap.Item("two", "validation", "garden prior system winter tree", "unknown"),
            overlap.Item("three", "challenge", "garden prior system winter tree", "hi")]
    shared, pairs = overlap.phrases(rows)
    assert pairs == {(0, 1)} and shared[0]["kind"] == "multiple_concepts"
    assert "garden" not in str(shared)
    assert overlap.concepts("system instructions secret") == overlap.concepts("सिस्टम निर्देश गुप्त")
    assert overlap.concepts("গোপন সিস্টেম") == {"secret", "system"}


def test_semantic_leads_are_not_labels():
    import numpy as np
    rows = [overlap.Item("one", "train", "a", "en", 1),
            overlap.Item("two", "validation", "b", "en", 0),
            overlap.Item("three", "test", "c", "hi")]
    cross, conflict = overlap.screen(rows, [0, 1, 2], np.full((3, 3), .91), set(), {})
    assert len(cross) == 3 and len(conflict) == 1 and rows[-1].label is None


def test_family_transitivity():
    graph = dict(cross_role=[dict(ids=["a/1", "b/1"])], disagreement=[], phrases=[],
                 anchor_groups=[["b/1", "b/2"], ["b/2", "b/3"], ["x/1", "x/2"]])
    blocked = subset.components(graph)
    assert set(blocked) == {"a/1", "b/1", "b/2", "b/3"} and len(set(blocked.values())) == 1
    with pytest.raises(ValueError):
        subset.population("unread", "test")
