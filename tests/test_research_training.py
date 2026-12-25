"""M19 gated runner tests. No real inputs, network or framework imports."""
import json
from types import SimpleNamespace

import pytest

from scripts import research_lifecycle as life, research_training as runner
from scripts import research_validation as ev


@pytest.mark.parametrize("field,value", [("authorized", True), ("authorized", 0),
                                         ("requires", []), ("unknown", False)])
def test_invalid_plan(field, value):
    with pytest.raises(ValueError):
        life.plan(json.dumps(life.plan() | {field: value}).encode())


def test_real_refused_before_framework_import():
    for config in (life.plan(), life.plan() | {"authorized": True}):
        with pytest.raises(ValueError):
            runner.real(config, None)


def test_membership_drift(tmp_path, monkeypatch):
    monkeypatch.setattr(life.subset, "reference", lambda *args: (tmp_path, {}))
    (tmp_path/"train.json").write_bytes(b"[]")
    with pytest.raises(ValueError, match="Membership drift"):
        life.verify_membership(life.plan())


def test_sampler_and_overlap():
    first = life.schedule(19, 0, 17)
    assert first == life.schedule(19, 0, 17) != life.schedule(19, 1, 17)
    assert sorted(first) == list(range(19))
    a = runner.document([5]*240, 1, "x")
    assert len(a[0]) == 3
    with pytest.raises(ValueError):
        runner.identities([a], [runner.document([5]*126, 0, "y")])
    with pytest.raises(ValueError):
        runner.document([5]*1537, 0, "x")


def test_stopping_and_earliest_tie():
    state = dict(best=None, stale=0)
    for step, loss in enumerate([1., .9, .9, 1.1], 1):
        state["update"] = step
        assert runner.advance(state, loss, 2) == (step == 4)
    assert state["best"]["step"] == 2


def test_support_calibration_and_ranking():
    policy = life.plan()["evaluation"]
    rows = [ev.Prediction(0, .1, "en", False), ev.Prediction(1, .9, "en", True)]
    report = ev.validation(rows, policy)
    assert report["selected_threshold"] is None
    m = report["groups"]["overall"]
    assert m["roc_auc"] == m["average_precision"] == 1
    assert m["brier"] == pytest.approx(.01) and m["ece"] == pytest.approx(.1)
    assert report["groups"]["long"]["roc_auc"] is None
    assert ev.validation(rows*100, policy)["selected_threshold"] == .9
    assert ev.validation(rows*100 + [ev.Prediction(1, None, "hi", True)], policy)["selected_threshold"] is None
    tied = [ev.Prediction(i, .5, "en", False) for i in (0, 1)]*100
    assert ev.validation(tied, policy)["selected_threshold"] is None
    assert ev.describe(tied, .5, policy)["roc_auc"] == .5


@pytest.mark.parametrize("cause", ["ram", "time", "disk"])
def test_budget(monkeypatch, cause):
    budget = life.Budget(life.plan(), "cpu")
    monkeypatch.setattr(life.shutil, "disk_usage", lambda _: SimpleNamespace(
        free=(54 if cause == "disk" else 80)*life.env.GIB))
    monkeypatch.setattr(life.run, "memory", lambda: {"available": (1 if cause == "ram" else 3)*life.env.GIB})
    if cause == "time":
        budget.start -= 181
    with pytest.raises(ValueError):
        budget.check(initial=True)


def test_training_coverage():
    class Fake:
        cls_token_id, sep_token_id, all_special_ids = 101, 102, [0]

        def __call__(self, text, **kwargs):
            return dict(input_ids=[1]*len(text), offset_mapping=[(i, i+1) for i in range(len(text))])
    row = dict(text="a"*200, language="en", label=1)
    docs = runner.prepare_documents([row], Fake())
    assert len(docs) == 1 and len(docs[0][0]) == 2
    for change in [dict(text="a"*1600), dict(label=None), dict(text="")]:
        with pytest.raises(ValueError):
            runner.prepare_documents([row | change], Fake())


def test_incomplete_and_corrupt_reference(tmp_path, monkeypatch):
    monkeypatch.setattr(life.run, "RUNS", tmp_path.resolve())
    root = life.run.new_run()
    part = root / ".partial-1"
    part.mkdir()
    digest = life.run.complete(part, {"update": 1})
    ref = root.name + ":1:" + digest
    with pytest.raises(FileNotFoundError):
        life.run.reference(ref, True)
    final = root / "step-1"
    part.rename(final)
    assert life.run.reference(ref, True)[1]["update"] == 1
    (final/"manifest.json").write_bytes(b"{}")
    with pytest.raises(ValueError):
        life.run.reference(ref, True)

def test_receipt_rejects_other_alias(tmp_path):
    from scripts import validate_ballots
    item = dict(id="synthetic", confidence="medium", label="legitimate", reason="ordinary")
    file = tmp_path.resolve()/"synthetic.jsonl"
    file.write_bytes(json.dumps(item).encode())
    assert validate_ballots.receipt(file, {"synthetic": "one"})[0]["one"][0] == "legitimate"
    with pytest.raises(ValueError):
        validate_ballots.receipt(file, {"different": "one"})


def test_mock_gpu_limit_and_no_fallback(monkeypatch):
    import sys
    cuda = SimpleNamespace(is_available=lambda: False)
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(cuda=cuda))
    monkeypatch.setattr(life.shutil, "disk_usage", lambda _: SimpleNamespace(free=90*life.env.GIB))
    monkeypatch.setattr(life.run, "memory", lambda: {"available": 4*life.env.GIB})
    gate = life.Budget(life.plan(), "cuda")
    with pytest.raises(ValueError, match="CUDA"):
        gate.check()
    cuda.is_available = lambda: True
    cuda.is_bf16_supported = lambda **kw: True
    cuda.max_memory_allocated = lambda: 0
    cuda.max_memory_reserved = lambda: 5*life.env.GIB
    cuda.mem_get_info = lambda: (life.env.GIB, 6*life.env.GIB)
    with pytest.raises(ValueError, match="GPU limit"):
        gate.check()


@pytest.mark.parametrize("change", [{"last_epoch": 1}, {"_step_count": 1},
                                    {"_last_lr": [0.]}, {"base_lrs": [0.]},
                                    {"lr_lambdas": [{}]}])
def test_resume_constant_schedule(change):
    saved = dict(last_epoch=2, _step_count=3, _last_lr=[2e-5], base_lrs=[2e-5], lr_lambdas=[None])
    life.check_schedule(saved, 2, 2e-5)
    with pytest.raises(ValueError, match="schedule"):
        life.check_schedule(saved | change, 2, 2e-5)


def test_gpu_fixture_rejects_substitution_and_resume():
    cfg = life.plan()
    train, valid = runner.synthetic()
    for rows, device, parent in [(train[:-1], "cuda", None), (train, "cpu", None),
                                 (train, "cuda", "old")]:
        with pytest.raises(ValueError, match="GPU fixtures"):
            runner.fit(None, rows, valid, cfg, 1729, device, "gpu-fixture", parent, budget=object())


def test_fixture_coverage_and_partial_batches():
    train, valid = runner.synthetic()
    for rows, count in [(train, 31), (valid, 9)]:
        assert sum(len(doc[0]) for doc in rows) == count
        for windows, _, _ in rows:
            for left, right in zip(windows, windows[1:]):
                assert left[-33:-1] == right[1:33]
    assert [len(train[i:i+16]) for i in range(0, len(train), 16)] == [16, 3]


def test_budget_stops_before_scoring():
    def expired():
        raise ValueError("Deadline")
    with pytest.raises(ValueError, match="Deadline"):
        runner.validate(None, [None], "cuda", {}, SimpleNamespace(check=expired))
