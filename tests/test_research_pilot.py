"""Synthetic M19 gates with no network, model imports or GPU activity."""
from dataclasses import asdict
import hashlib

import pytest

from scripts import research_batches as b
from scripts import research_checkpoint as checkpoint
from scripts import research_pilot as pilot
from scripts import research_run as run


@pytest.mark.parametrize("kwargs", [dict(steps=21), dict(steps=0), dict(microbatch=3),
                                    dict(lr=float("nan")), dict(optimizer="unknown"),
                                    dict(precision="fp16"), dict(length=129)])
def test_caps(kwargs):
    with pytest.raises(ValueError):
        b.Settings(**kwargs)


def test_qualification_required():
    with pytest.raises(ValueError):
        pilot.parse(["pilot"])
    with pytest.raises(ValueError):
        pilot.parse(["qualify", "--resume", "bad"])
    args, config = pilot.parse(["qualify"])
    assert config.batch // config.microbatch == 8


@pytest.mark.parametrize("role", ["test", "challenge", "../sealed/test", "history"])
def test_no_test_reader(role):
    with pytest.raises(ValueError):
        b.development(role)


def test_corruption_before_parse(tmp_path, monkeypatch):
    dev = tmp_path.resolve() / "development"
    dev.mkdir()
    monkeypatch.setattr(b, "DEVELOPMENT", dev)
    (dev.parent / "COMPLETE").write_bytes((b.CANDIDATE + "\n").encode())
    (dev / "train.jsonl").write_bytes(b"invalid")
    with pytest.raises(ValueError, match="drift"):
        b.development("train")


def test_no_repeated_rows():
    cfg = b.Settings()
    a = b.order(500, cfg)
    assert a == b.order(500, cfg) and len(set(a)) == cfg.batch*cfg.steps
    assert a != b.order(500, b.Settings(seed=2))


def test_dynamic_mask_and_overflow():
    class Tokenizer:
        sep_token_id = 102

        def encode(self, text, **kwargs):
            return [101] + [12]*len(text) + [102]
    data, count = b.tokenize(Tokenizer(), [("a", 0), ("b"*20, 1)], 6)
    ids, mask, labels = b.pad(data)
    assert count == 1 and ids[1][-1] == 102
    assert mask == [[1, 1, 1, 0, 0, 0], [1]*6] and labels == [0, 1]


def test_selection_and_stop():
    result = b.threshold([(0.2, 0), (0.6, 1)])
    assert result == {"threshold": .6, "f1": 1.0}
    history = []
    for i, loss in enumerate([1.0, 1.1, 1.0], start=1):
        best = b.select(history, i, loss, result)
        history.append({"selection": best})
    assert best["step"] == 1 and best["stale"] == b.Settings().patience
    with pytest.raises(ValueError):
        b.threshold([(float("nan"), 1), (0.3, 0)])


def test_run_identity(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "RUNS", tmp_path.resolve())
    root = run.new_run()
    digest = run.complete(root, {"status": "fixture"})
    ref = root.name + ":" + digest
    assert run.reference(ref)[1]["status"] == "fixture"
    for bad in ("../" + ref, ref + "x", root.name + ":" + "0"*64):
        with pytest.raises(ValueError):
            run.reference(bad)
    (root / "manifest.json").write_bytes(b"{}")
    with pytest.raises(ValueError):
        run.reference(ref)


def test_recovery_drift(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "RUNS", tmp_path.resolve())
    root = run.new_run()
    folder = root / "step-1"
    folder.mkdir()
    digest = run.complete(folder, {"sha256": "0"*64, "steps": [{"step": 1}]})
    ref = root.name + ":1:" + digest
    assert run.reference(ref, checkpoint=True)[0] == folder
    assert run.provenance(asdict(b.Settings())) != run.provenance(asdict(b.Settings(lr=3e-5)))


def test_local_files_strict(tmp_path, monkeypatch):
    monkeypatch.setattr(checkpoint, "MODEL", tmp_path.resolve())
    monkeypatch.setattr(checkpoint, "FILES", {"weights": (2, hashlib.sha256(b"ok").hexdigest())})
    path = tmp_path / "weights"
    path.write_bytes(b"ok")
    checkpoint.verify()
    path.write_bytes(b"no")
    with pytest.raises(ValueError):
        checkpoint.verify()
    (tmp_path / "unexpected").touch()
    with pytest.raises(ValueError):
        checkpoint.verify()


@pytest.mark.parametrize("url", ["https://huggingface.co.example.invalid/model",
                                 "http://huggingface.co/model", "https://user@huggingface.co/model"])
def test_deny_redirect(url):
    with pytest.raises(ValueError):
        checkpoint.PublicRedirect().redirect_request(None, None, 302, "", {}, url)
