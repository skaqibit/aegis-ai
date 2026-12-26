"""Bounded CPU-only checks for the full-size synthetic protocol."""
import copy

import pytest

from scripts import research_lifecycle as life, research_qualification as q
from scripts import research_training as training, research_run as run


def test_representative():
    train, valid = training.representative()
    assert (train, valid) == training.representative()
    assert training.identities(train, valid) == "0e2a251ef2e6af3a31c7d8a1169ab433dd4fa9eea96a4edfecba279ba4a9e9eb"
    assert [len(d[0]) for d in train[-4:]] == [15, 16, 16, 16]
    for rows, expected in ((train, 108), (valid, 40)):
        assert sum(len(doc[0]) for doc in rows) == expected
        for windows, label, _ in rows:
            assert label in (0, 1)
            for left, right in zip(windows, windows[1:]):
                assert left[-33:-1] == right[1:33]
    with pytest.raises(ValueError, match="Incomplete coverage"):
        training.document([1037]*1537, 0, "synthetic")


@pytest.mark.parametrize("change", ["cpu", "seed", "rows", "parent"])
def test_fixed_contract(change):
    train, valid = training.representative()
    with pytest.raises(ValueError, match="Qualification only"):
        training.fit(None, train[:-1] if change == "rows" else train, valid, life.plan(),
                     2718 if change == "seed" else 1729, "cpu" if change == "cpu" else "cuda",
                     "qualification", "invalid" if change == "parent" else None, budget=object())


def record():
    t = life.plan()["training"] | dict(max_updates_per_seed=3, eval_every_updates=1)
    lr = t["learning_rate"]
    row = dict(step=1, epoch=0, n=16, lr=lr, loss=.4, norm=2., validation_loss=.5,
               validation={"probe": 1}, seconds=1., resources={})
    cursor = dict(history=[row], best=dict(step=1, loss=.5), stale=0, elapsed=3.,
                  references=[], device="cuda", update=1, offset=16, epoch=0)
    schedule = dict(last_epoch=1, _step_count=2, base_lrs=[lr], _last_lr=[lr], lr_lambdas=[None])
    return dict(identity=dict(training=t, train_size=19), cursor=cursor, scheduler=schedule,
                numpy=[], rng=[], weights="0"*64)


@pytest.mark.parametrize("change", ["offset", "epoch", "elapsed", "best", "stale", "history",
                                    "update", "references", "loss", "norm", "validation_loss", "n"])
def test_invalid_metadata(change):
    data = record()
    state = data["cursor"]
    life.check_cursor(state, data["identity"], 1, "cuda")
    if change in ("loss", "norm", "validation_loss", "n"):
        state["history"][0][change] = float("nan")
    else:
        state[change] = dict(offset=15, epoch=1, elapsed=-1, best=None, stale=1, history=[],
                             update=True, references=["bad"])[change]
    with pytest.raises(ValueError):
        life.check_cursor(state, data["identity"], 1, "cuda")


@pytest.mark.parametrize("missing", ["manifest.json", "COMPLETE", "state.safetensors", "numpy",
                                     "scheduler", "rng", "identity", "weights", "config"])
def test_missing_components_or_mismatch(tmp_path, monkeypatch, missing):
    monkeypatch.setattr(run, "RUNS", tmp_path.resolve())
    root = run.new_run()
    step = root/"step-1"
    step.mkdir()
    obj = record()
    expected = copy.deepcopy(obj["identity"])
    if missing == "config":
        expected["training"]["learning_rate"] *= 2
    elif missing in obj:
        del obj[missing]
    digest = run.complete(step, obj)
    if missing in ("manifest.json", "COMPLETE"):
        (step/missing).unlink()
    with pytest.raises(FileNotFoundError if "." in missing or missing == "COMPLETE" else ValueError):
        life.restore(root.name+":1:"+digest, expected, None, None, None, "cuda")


def test_exact_comparison():
    data = record()
    other = copy.deepcopy(data)
    other["cursor"].update(elapsed=7., references=["other"])
    other["cursor"]["history"][0].update(seconds=4., resources={"ram": 5})
    assert q.comparable(data) == q.comparable(other)
    for key in data:
        if key != "cursor":
            assert q.comparable(data) != q.comparable(other | {key: None})
    other["cursor"]["history"][0]["loss"] += 1e-14
    assert q.comparable(data) != q.comparable(other)


def test_budget_carries_across_restart(monkeypatch):
    monkeypatch.setattr(q.time, "monotonic", lambda: 2000.)
    assert q.remaining(500, 1500) == 100
    assert q.remaining(201, 1900) == 1
    for start, arm in [(200, 1900), (500, 1400)]:
        with pytest.raises(ValueError):
            q.remaining(start, arm)


def test_extrema(monkeypatch):
    samples = iter([dict(allocated=1, reserved=2, free_gpu=8, free_disk=9,
                         ram=dict(available=7, peak_working_set=3)),
                    dict(allocated=2, reserved=3, free_gpu=7, free_disk=10,
                         ram=dict(available=8, peak_working_set=4))])
    monkeypatch.setattr(life.Budget, "check", lambda *_: next(samples))
    monitor = q.Monitor(life.plan())
    monitor.check(True)
    monitor.check()
    assert monitor.extrema == dict(allocated=2, reserved=3, free_gpu=7, free_disk=9,
                                   free_ram=7, peak_ram=4)
