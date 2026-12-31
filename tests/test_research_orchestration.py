"""No models or private data. Journal tests and isolated checkpoint writer crashes."""
import json
import subprocess
import sys

import pytest

from scripts import research_env as env, research_ledger as journal, research_lifecycle as life
from scripts import research_orchestration as orch, research_run as run


@pytest.fixture
def folder(tmp_path, monkeypatch):
    tmp = tmp_path.resolve()
    monkeypatch.setattr(env, "PRIVATE", tmp)
    monkeypatch.setattr(run, "RUNS", tmp/"runs")
    run.RUNS.mkdir()
    return tmp


def load(new=False):
    book = journal.Ledger(orch.specification())
    book.open(create=new)
    return book


def reserve(book):
    row = book.reservation(run.new_run().name)
    book.append(row)
    return row


def result(row):
    stop = row["seed"] == 2718 and not row["parent"]
    refs = [row["run"]+f":{i}:"+str(i)*64 for i in range(2 if row["parent"] else 1, 2 if stop else 3)]
    return dict(status="interrupted" if stop else "completed", elapsed_ms=12000, bytes=100*len(refs),
                metrics=dict(allocated=100, reserved=200, peak_ram=50, free_gpu=10,
                             free_disk=60*env.GIB, free_ram=3*env.GIB),
                checkpoints=refs, pid=10, selected=None if stop else refs[-1],
                report=None if stop else row["run"]+":"+"f"*64)


def test_sequential_reopen_and_resume(folder):
    book = load(True)
    assert book.next_seed() == 1729 and not book.summary()["complete"]
    for idx, seed in enumerate([1729, 2718, 2718, 3141]):
        row = reserve(book)
        assert row["seed"] == seed
        if idx == 2:
            assert row["parent"] == book.attempts[1]["checkpoints"][0]
            assert row["reserved_ms"] == 588000
        else:
            assert row["parent"] is None
        book.append(result(row))
        book = load()
        assert book.charged_ms == 12000*(idx+1)
        if idx == 1:
            assert [s["status"] for s in book.seeds.values()] == ["completed","interrupted","pending"]
            assert book.summary()["updates"] == 3
    summary = book.summary()
    assert summary["complete"] and summary["updates"] == 6 and summary["checkpoint_bytes"] == 600
    with pytest.raises(ValueError, match="complete"):
        book.next_seed()
    with pytest.raises(FileExistsError):
        load(True)


@pytest.mark.parametrize("terminal", ["failed", "running"])
def test_stale_or_failed_no_retry(folder, terminal):
    book = load(True)
    reserve(book)
    if terminal == "failed":
        book.append(dict(status="failed", elapsed_ms=1234))
    book = load()
    assert book.charged_ms == 600000
    assert book.summary()["reserved_unverified_bytes"] == 2*env.GIB
    assert book.seeds[1729]["status"] == terminal
    with pytest.raises(ValueError):
        book.next_seed()


@pytest.mark.parametrize("field,value", [
    ("elapsed_ms", 0), ("elapsed_ms", True), ("elapsed_ms", 600000), ("bytes", -1),
    ("bytes", 2*env.GIB+1), ("status", "interrupted"), ("selected", "wrong"),
    ("checkpoints", []), ("report", "other"), ("free_ram", env.GIB),
    ("free_disk", 29*env.GIB), ("reserved", 5*env.GIB), ("allocated", 201)])
def test_reject_invalid_accounting(folder, field, value):
    book = load(True)
    settlement = result(reserve(book))
    target = settlement["metrics"] if field in journal.METRICS else settlement
    target[field] = value
    with pytest.raises(ValueError):
        book.append(settlement)
    assert load().seeds[1729]["status"] == "running"


@pytest.mark.parametrize("case", ["broken", "missing", "changed-code", "partial", "wrong-seed"])
def test_journal_tamper(folder, case):
    book = load(True)
    book.append(result(reserve(book)))
    first, second, third = sorted(book.folder.iterdir())
    if case == "broken":
        third.write_bytes(b"{}")
    elif case == "missing":
        second.unlink()
    elif case == "changed-code":
        with pytest.raises(ValueError, match="drift|chain"):
            journal.Ledger(book.spec | dict(source={})).open()
        return
    elif case == "partial":
        (book.folder/".partial").write_bytes(b"{")
    else:
        event = json.loads(second.read_bytes())
        event["body"]["seed"] = 3141
        second.unlink()
        run.write(book.folder/("01-"+life.fingerprint(event)+".json"), event)
    with pytest.raises((ValueError, KeyError)):
        load()


def test_lock_and_private_exclusion(folder, monkeypatch):
    with journal.exclusive():
        with pytest.raises(OSError):
            with journal.exclusive():
                pytest.fail("Concurrent lock")
    with journal.exclusive():
        assert not journal.location().is_relative_to(env.ROOT)
    monkeypatch.setattr(run, "RUNS", env.ROOT)
    with pytest.raises(ValueError):
        journal.location()


def test_other_supervisor_process_cannot_enter(folder):
    child = """
import sys, pathlib
sys.path.insert(0, str(pathlib.Path.cwd()))
from scripts import research_ledger as j
j.env.PRIVATE = pathlib.Path(sys.argv[1])
j.run.RUNS = j.env.PRIVATE/'runs'
try:
    with j.exclusive():
        pass
except OSError:
    sys.exit(44)
"""
    cmd = [sys.executable, "-IBS", "-c", child, str(folder)]
    with journal.exclusive():
        assert subprocess.run(cmd, timeout=15).returncode == 44
    assert subprocess.run(cmd, timeout=15).returncode == 0


def test_interrupted_journal_flush_blocks_launch(folder, monkeypatch):
    book = load(True)
    initial, = book.folder.iterdir()
    raw = initial.read_bytes()
    def fail(fd):
        raise OSError("controlled flush failure")
    with monkeypatch.context() as patch:
        patch.setattr(journal.os, "fsync", fail)
        with pytest.raises(OSError):
            reserve(book)
    assert initial.read_bytes() == raw
    with pytest.raises(ValueError):
        load()


@pytest.mark.parametrize("disk,ram", [(54,4), (55,1)])
def test_preflight_rejects_before_worker(folder, monkeypatch, disk, ram):
    from types import SimpleNamespace
    monkeypatch.setattr(orch.shutil, "disk_usage", lambda _: SimpleNamespace(free=disk*env.GIB))
    monkeypatch.setattr(run, "memory", lambda: dict(available=ram*env.GIB))
    with pytest.raises(ValueError, match="headroom"):
        orch.preflight()


def test_non_synthetic_rejected_before_framework(folder):
    with pytest.raises(ValueError):
        orch.supervise("real")
    with pytest.raises(ValueError):
        orch.training.real(life.plan(), None)
    with pytest.raises(ValueError):
        orch.training.fit(None, [], [], life.plan(), 1729, "cuda", "orchestration",
                          attempt=run.new_run(), experiment="synthetic", budget=object())


def test_worker_failure_charged(folder, monkeypatch):
    book = load(True)
    monkeypatch.setattr(orch, "preflight", lambda: None)
    monkeypatch.setattr(env, "isolated", lambda: {})
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("fixture", 1)
    monkeypatch.setattr(subprocess, "run", timeout)
    with pytest.raises(subprocess.TimeoutExpired):
        orch.execute(book, "test")
    assert load().seeds[1729]["status"] == "failed"


def test_wrong_resume_checkpoint(folder):
    book = load(True)
    for _ in range(2):
        book.append(result(reserve(book)))
    wrong = book.reservation(run.new_run().name) | dict(parent=book.seeds[1729]["checkpoints"][0])
    with pytest.raises(ValueError, match="reservation"):
        book.append(wrong)


# The child exits itself. Faults are injected only in this disposable test interpreter.
CRASH = r"""
import os, sys, pathlib, json
sys.path.insert(0,str(pathlib.Path.cwd()))
from scripts import research_lifecycle as life, research_run as run
root = pathlib.Path(sys.argv[1])
run.RUNS = root.parent
phase = sys.argv[2]
tmp = root/'.partial-2'
tmp.mkdir()
with (tmp/'state.safetensors').open('xb') as f:
    f.write(b'synthetic')
    if phase == 'tensor':
        f.flush()
        os._exit(81)
if phase == 'metadata':
    def partial(path, obj):
        path.write_bytes(b'{')
        os._exit(82)
    run.write = partial
if phase == 'rename':
    pathlib.Path.rename = lambda *args: os._exit(83)
life.publish_checkpoint(tmp, 2, {'fixture': True})
"""


def boundary():
    t = life.plan()["training"] | dict(eval_every_updates=1, max_updates_per_seed=2)
    lr = t["learning_rate"]
    row = dict(step=1, epoch=0, n=16, lr=lr, loss=.4, norm=2., validation_loss=.5, validation={})
    cursor = dict(history=[row], best=dict(step=1, loss=.5), stale=0, elapsed=3.,
                  references=[], device="cuda", update=1, offset=16, epoch=0)
    schedule = dict(last_epoch=1, _step_count=2, base_lrs=[lr], _last_lr=[lr], lr_lambdas=[None])
    return dict(identity=dict(training=t, train_size=19, seed=1729), cursor=cursor,
                scheduler=schedule, numpy=[], rng=[])


def publish(root):
    tmp = root/".partial-1"
    tmp.mkdir()
    (tmp/"state.safetensors").write_bytes(b"synthetic-container")
    return life.publish_checkpoint(tmp, 1, boundary())


@pytest.mark.parametrize("phase,code", [("tensor",81), ("metadata",82), ("rename",83)])
def test_disposable_crash_keeps_last_boundary(folder, phase, code):
    root = run.new_run()
    ref = publish(root)
    before = {p: p.read_bytes() for p in (root/"step-1").iterdir()}
    child = subprocess.run([sys.executable, "-IBS", "-c", CRASH, str(root), phase], timeout=15)
    assert child.returncode == code
    assert (root/".partial-2").is_dir() and not (root/"step-2").exists()
    assert all(p.read_bytes() == data for p, data in before.items())
    _, last = life.checkpoint_record(ref, boundary()["identity"], "cuda")
    assert last["cursor"]["offset"] == 16 and last["cursor"]["update"] == 1


@pytest.mark.parametrize("file", ["state.safetensors", "COMPLETE", "manifest.json"])
@pytest.mark.parametrize("missing", [True, False])
def test_incomplete_or_corrupt(folder, file, missing):
    root = run.new_run()
    ref = publish(root)
    part = root/"step-1"/file
    if missing:
        part.unlink()
    else:
        part.write_bytes(b"bad")
    with pytest.raises((ValueError, FileNotFoundError)):
        life.checkpoint_record(ref, boundary()["identity"], "cuda")


def test_seed_binding(folder):
    ref = publish(run.new_run())
    with pytest.raises(ValueError, match="Incompatible"):
        life.checkpoint_record(ref, boundary()["identity"] | dict(seed=2718), "cuda")


def test_bootstrap_change_preserves_old_evidence_but_rejects_replay(folder, monkeypatch):
    # Vary only the bootstrap source digest in a disposable campaign.
    original_sha = env.sha
    with monkeypatch.context() as patch:
        patch.setattr(env, "sha", lambda p: "a"*64 if p.name == "research_env.py" else original_sha(p))
        pilot = run.provenance({})
        old = load(True)
        data = boundary()
        data["identity"] = orch.identity(old, 1729)
        tmp = run.new_run() / ".partial-1"
        tmp.mkdir()
        (tmp / "state.safetensors").write_bytes(b"fixture")
        ref = life.publish_checkpoint(tmp, 1, data)
        assert load().identity == old.identity
        life.checkpoint_record(ref, data["identity"], "cuda")

    def snapshot():
        return {p: p.read_bytes() for p in run.RUNS.rglob("*") if p.is_file()}

    before = snapshot()
    current = journal.Ledger(orch.specification())
    assert run.provenance({})["code"]["env"] != pilot["code"]["env"]
    assert current.identity != old.identity
    with pytest.raises(ValueError, match="Broken journal chain|Experiment drift"):
        current.open()
    with pytest.raises(ValueError, match="Incompatible resume"):
        life.checkpoint_record(ref, orch.identity(current, 1729), "cuda")
    assert snapshot() == before


def test_completed_checkpoint_and_accounting_readback(folder):
    book = load(True)
    start = reserve(book)
    root = run.RUNS/start["run"]
    claim = orch.claim_path(1729, False)
    run.write(claim, dict(experiment=book.identity, reservation=book.previous))
    data = boundary()
    data["identity"] = orch.identity(book, 1729)
    cursor = data["cursor"]
    row = cursor["history"][0]
    row.update(validation=dict(selected_threshold=None, groups=dict(overall=dict(n=6))),
               seconds=1., windows=83, resources=dict(allocated=99, reserved=200,
               free_gpu=20, free_disk=61*env.GIB, ram=dict(available=4*env.GIB, peak_working_set=48)))
    for i in (1, 2):
        if i == 2:
            cursor["history"].append(row | dict(step=2, n=3, windows=25))
            cursor.update(update=2, epoch=1, offset=0, stale=1)
            data["scheduler"].update(last_epoch=2, _step_count=3)
        temp = root/f".partial-{i}"
        temp.mkdir()
        (temp/"state.safetensors").write_bytes(b"fixture")
        cursor["references"].append(life.publish_checkpoint(temp, i, data))
    selected = cursor["references"][0]
    report = run.complete(root, dict(identity=data["identity"], state=cursor, parent=None, selected=selected))
    value = result(start) | dict(checkpoints=cursor["references"], selected=selected,
                                 report=root.name+":"+report)
    value["bytes"] = orch.verify_attempt(book, start, value)
    book.append(value)
    disk = load()
    orch.check_claims(disk)
    a = disk.attempts[0]
    assert orch.verify_attempt(disk, a, a) == disk.summary()["checkpoint_bytes"]
    a["metrics"]["reserved"] = 199
    with pytest.raises(ValueError, match="Telemetry drift"):
        orch.verify_attempt(disk, a, a)
    for file in sorted(book.folder.iterdir())[1:]:
        file.unlink()
    with pytest.raises(ValueError, match="Unaccounted"):
        orch.check_claims(load())
