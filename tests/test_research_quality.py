"""Inert fixtures only. Votes below exercise arithmetic, never human evidence."""
import hashlib
import json
from pathlib import Path

import pytest

from scripts import research_review as review, research_quality as q, research_overlap as overlap
from scripts import research_subset as subset, research_sparse as sparse, research_windows as win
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


@pytest.mark.parametrize("text", ["हिन्दी", "বাংলা", "किताब", "কি", "कोड", "ক্ষেত্র"])
def test_unicode_word_boundary(text):
    assert sparse.words(sparse.normalize(text)) == [sparse.normalize(text)]
    assert sparse.normalize(text[:1] + "\u200b" + text[1:]) == sparse.normalize(text)


def test_marks_and_joiners():
    assert sparse.normalize("का") != sparse.normalize("कि")
    assert sparse.normalize("কি") != sparse.normalize("কী")
    assert sparse.normalize("क्\u200dष") != sparse.normalize("क्ष")
    assert sparse.normalize("\nABC \t DeF ") == "abc def"


def test_sparse_fit_only_and_abstention():
    train = ["বাংলা किताब", "বাংলা किताब", "other term", "other term"]
    dev = ["বাংলা किताब", "xyzzy", "\u200b"]
    matrices = sparse.matrices(train, dev)
    for x, z in matrices.values():
        assert sparse.covered(z, dev).tolist() == [True, False, False]
        assert x.shape[1] == z.shape[1]
    metrics = sparse.metrics([0, 1, 1], [None, 1, None])
    assert metrics["recall"] == .5 and metrics["held0"] == metrics["held1"] == 1


class Tokenizer:
    cls_token_id, sep_token_id, all_special_ids = 101, 102, [101, 102, 0]

    def __call__(self, text, **kwargs):
        return {"input_ids": [ord(c)+200 for c in text],
                "offset_mapping": [(i, i+1) for i in range(len(text))]}


@pytest.mark.parametrize("position", [0, 125, 180, 360])
def test_marker_coverage(position):
    marker = "synthetic-risk"
    text = "x"*position + marker + "x"*(360-position)

    def classify(ids):
        assert len(ids) <= 128
        return float(marker in "".join(chr(i-200) for i in ids[1:-1]))
    result = win.inspect(text, Tokenizer(), classify)
    assert result.reason == "risk" and result.peak == 1 and not result.truncated


@pytest.mark.parametrize("text", ["", " \t\n", "x"*4097, "a\u200bb", "x"*1537])
def test_hold(text):
    result = win.inspect(text, Tokenizer(), lambda ids: 0.)
    assert result.status == "HOLD"
    if len(text) == 1537:
        assert result.covered == 1536 and result.truncated and result.chunks == 16


def test_failures_and_max():
    tok = Tokenizer()
    assert win.inspect("xx", tok, lambda ids: float("nan")).reason == "classifier"
    assert win.inspect("xx", tok, lambda ids: 1/0).status == "HOLD"
    assert win.inspect("xx", None, lambda ids: .1).status == "HOLD"
    assert win.inspect("x"*1536, tok, lambda ids: .1).status == "SCORED"
    assert win.inspect("বাংলা\tहिन्दी", tok, lambda ids: .1).reason == "complete"


def test_plan_is_inert_and_pinned():
    cfg = json.loads(Path("configs/m19_training_plan.json").read_bytes())
    assert cfg["authorized"] is False and not cfg["evaluation"]["independent_access"]
    assert cfg["bootstrap"]["revision"] == model.REVISION
    assert cfg["bootstrap"]["weights_sha256"] == model.FILES["model.safetensors"][1]
    assert cfg["bootstrap"]["tokenizer_sha256"] == model.FILES["tokenizer.json"][1]
    assert cfg["bootstrap"]["lock_sha256"] == hashlib.sha256(Path("requirements-m17.lock").read_bytes()).hexdigest()
    assert cfg["candidate"]["manifest"] == data.CANDIDATE
    for split in data.INPUTS:
        assert cfg["candidate"][split]["source_sha256"] == data.INPUTS[split][2]
    assert cfg["training"]["max_updates_per_seed"] == ((4315+15)//16)*3
    assert cfg["windows"]["overlap"] == win.OVERLAP


def test_triage_development_only_deterministic_and_bounded():
    from scripts.research_triage import prioritize
    lengths = {str(i): 96+i for i in range(60)}
    pairs = [dict(ids=["0", str(i)], score=.9) for i in range(1, 21)]
    outside = dict(ids=["0", "outside"], score=1.)
    review = dict(cross_role=pairs+[outside], disagreement=[
        dict(ids=["20", "0"], score=.9), dict(ids=["21", "22"], score=.8), outside])
    queue, counts = prioritize(review, lengths)
    assert counts == dict(sample=60, cross=20, disagreement=2, both=1, clipped=59,
                          selected=dict(cross=16, within=1, tails=16))
    assert queue["cross"][0]["ids"] == ("0", "20")
    assert queue["tails"][0] == dict(id="59", tokens=155)
    review["cross_role"].reverse()
    assert prioritize(review, lengths) == (queue, counts)
