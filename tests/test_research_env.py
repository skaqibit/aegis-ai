"""Offline setup checks. The temporary wheel payloads here are inert test bytes."""
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import io
import json
import zipfile

import pytest

from scripts import research_env as env
from scripts import research_wheels as wheels

URL = "https://files.pythonhosted.org/packages/aa/sample-1-py3-none-any.whl"
CONTENT = b"synthetic"
DIGEST = sha256(CONTENT).hexdigest()


@pytest.fixture
def application(tmp_path, monkeypatch):
    # Build distribution doubles from reviewed manifests, never from installed packages.
    pins = {"pip": "25.0.1"}
    for stage in ("02", "03", "06", "08"):
        lines = (env.ROOT / f"requirements-m{stage}.txt").read_text().splitlines()
        pins.update(line.split("==") for line in lines if not line.startswith("-r "))
    assert len(pins) == 53 and pins["starlette"] == "1.11.2"

    def distributions(*, path):
        assert path == [str(tmp_path / ".venv/Lib/site-packages")]
        return [SimpleNamespace(metadata={"Name": k}, version=v) for k, v in pins.items()]

    monkeypatch.setattr(env, "metadata", SimpleNamespace(distributions=distributions))
    monkeypatch.setattr(env, "ROOT", tmp_path)
    (tmp_path / "models").mkdir()
    entries = []
    for i in range(6):
        name = f"models/fixture{i}.joblib"
        (tmp_path / name).write_bytes(CONTENT)
        entries.append(f"| `{name}` | {len(CONTENT)} | `{DIGEST}` |")
    monkeypatch.setattr(env, "subprocess", SimpleNamespace(check_output=Mock(return_value="\n".join(entries))))
    return pins


def test_approved_inventory_still_checks_frozen_bytes(application):
    env.check_application()
    (env.ROOT / "models/fixture5.joblib").write_bytes(b"x" * len(CONTENT))
    with pytest.raises(ValueError, match="Frozen file mismatch"):
        env.check_application()


@pytest.mark.parametrize("package,version", [
    ("starlette", "1.10.0"), ("starlette", "1.11.3"), ("fastapi", None),
    ("unexpected", "1"), ("numpy", "2.5.4"), ("pip", "25.0.2"),
])
def test_reject_application_drift(application, package, version):
    if version is None:
        del application[package]
    else:
        application[package] = version
    with pytest.raises(ValueError, match="Application environment changed"):
        env.check_application()
    env.subprocess.check_output.assert_not_called()


def test_reject_modified_base_interpreter(monkeypatch, tmp_path):
    base = tmp_path / "python.exe"
    base.write_bytes(CONTENT)
    monkeypatch.setattr(env, "sys", SimpleNamespace(version_info=(3, 12, 10), platform="win32",
                        executable=env.ROOT / ".venv/Scripts/python.exe", _base_executable=base))
    with pytest.raises(ValueError, match="Unexpected bootstrap interpreter"):
        env.check_workspace()


def test_plan_binds_lock_and_keeps_both_gates_closed(monkeypatch, tmp_path):
    from scripts import research_lifecycle as life
    cfg = life.plan()
    assert cfg["authorized"] is False and cfg["evaluation"]["independent_access"] is False
    with pytest.raises(ValueError, match="Real training forbidden"):
        life.real_gate(cfg)
    changed = tmp_path / "changed.lock"
    changed.write_bytes(env.LOCK.read_bytes() + b"\n")
    monkeypatch.setattr(env, "LOCK", changed)
    with pytest.raises(ValueError, match="Configuration drift"):
        life.plan()


@pytest.mark.parametrize("entry", ["pilot", "quality", "qualification", "training", "status"])
def test_supervisors_stop_at_inventory_drift(application, monkeypatch, entry):
    from scripts import research_orchestration as orch, research_pilot as pilot, research_quality as quality
    application["starlette"] = "1.10.0"
    preflight = Mock(side_effect=env.check_application)
    monkeypatch.setattr(env, "check_workspace", preflight)
    worker = Mock(side_effect=AssertionError("Unexpected worker"))
    monkeypatch.setattr(orch.subprocess, "run", worker)
    monkeypatch.setattr(pilot.source, "verify", worker)
    monkeypatch.setattr(orch.journal, "exclusive", worker)
    action, args = {
        "pilot": (pilot.main, ["qualify"]),
        "quality": (quality.main, ["windows"]),
        "qualification": (orch.qualification.compare, []),
        "training": (orch.training.main, ["synthetic"]),
        "status": (lambda: orch.supervise("status"), []),
    }[entry]
    monkeypatch.setattr(orch.sys, "argv", ["fixture", *args])
    with pytest.raises(ValueError, match="Application environment changed"):
        action()
    preflight.assert_called_once_with()
    worker.assert_not_called()


def test_supervisor_rechecks_inventory_after_worker(application, monkeypatch):
    from scripts import research_training as training
    monkeypatch.setattr(env, "check_workspace", env.check_application)
    monkeypatch.setattr(env, "isolated", lambda: {})
    monkeypatch.setattr(training.sys, "argv", ["fixture", "synthetic"])
    child = Mock(check_output=Mock(return_value="fixture"))
    monkeypatch.setattr(training, "subprocess", child)
    training.main()
    child.run.assert_called_once()
    child.run.side_effect = lambda *args, **kwargs: application.pop("pip")
    with pytest.raises(ValueError, match="Application environment changed"):
        training.main()
    assert child.run.call_count == 2


def test_pins_and_closure():
    rows = env.inventory(env.LOCK)
    assert len(rows) == 55
    assert {key:rows[key][0] for key in env.PINS} == env.PINS
    assert rows["torch"][2] == env.TORCH_HASH
    assert not {"nvidia-cuda-nvcc", "torchvision", "torchaudio", "datasets"} & rows.keys()


@pytest.mark.parametrize("old,new", [
    ("files.pythonhosted.org", "example.invalid"),
    ("# Windows", "--index-url https://example.invalid # Windows"),
    (env.TORCH_HASH, "0" * 64),
    ("numpy==", "numpy>="),
    ("torch==2.16.0+cu132", "torch==2.16.0+cpu"),
])
def test_reject_changed_lock(tmp_path, old, new):
    lock = tmp_path / "test.lock"
    lock.write_text(env.LOCK.read_text().replace(old, new), encoding="ascii")
    with pytest.raises(ValueError):
        env.inventory(lock)


def test_isolation(monkeypatch):
    monkeypatch.setenv("PROGRAMFILES", "test-system-folder")
    for key in ("GEMINI_API_KEY", "HF_TOKEN", "PYTHONPATH", "PIP_INDEX_URL", "AEGIS_API_KEY"):
        monkeypatch.setenv(key, "test-only")
    child = env.isolated()
    assert "test-only" not in child.values()
    assert child["PROGRAMFILES"] == "test-system-folder"
    assert child["HF_HUB_OFFLINE"] == child["HF_HUB_DISABLE_IMPLICIT_TOKEN"] == "1"
    assert Path(child["TEMP"]).is_relative_to(env.PRIVATE)
    assert Path(child["HF_HOME"]).is_relative_to(env.PRIVATE)


def test_corrupt_local_wheel_is_never_overwritten(tmp_path):
    file = tmp_path / URL.split('/')[-1]
    file.write_bytes(b"bad")
    with pytest.raises(ValueError):
        env.fetch(tmp_path, URL, DIGEST)
    assert file.read_bytes() == b"bad"


def test_resume_checks_range_and_final_digest(tmp_path, monkeypatch):
    final = tmp_path / URL.split('/')[-1]
    partial = final.with_suffix(".part")
    partial.write_bytes(CONTENT[:3])

    class Download:
        def open(self, request, timeout):
            assert request.get_header("Range") == "bytes=3-"
            data = io.BytesIO(CONTENT[3:])
            data.status = 206
            data.headers = {"Content-Length":"6", "Content-Range":"bytes 3-8/9"}
            return data

    monkeypatch.setattr(wheels, "build_opener", lambda *_: Download())
    monkeypatch.setattr(wheels, "GIB", 256)
    assert env.fetch(tmp_path, URL, DIGEST) == final
    assert final.read_bytes() == CONTENT and not partial.exists()


def test_bad_origin(tmp_path):
    with pytest.raises(ValueError):
        env.fetch(tmp_path, URL.replace(".org/", ".org.example.invalid/"), DIGEST)


def test_missing_dependency_report(tmp_path, monkeypatch):
    monkeypatch.setattr(env, "PRIVATE", tmp_path)
    (tmp_path / "resolved.json").write_text(json.dumps({"install":[]}))
    with pytest.raises(ValueError, match="closure"):
        env.verify_closure(env.inventory(env.LOCK))


def test_no_reuse(tmp_path, monkeypatch):
    monkeypatch.setattr(env, "PRIVATE", tmp_path)
    with pytest.raises(ValueError, match="overwrite"):
        env.create()


def test_vendored_metadata_is_not_an_extra_distribution(tmp_path, monkeypatch):
    file = tmp_path / URL.split('/')[-1]
    with zipfile.ZipFile(file, 'w') as z:
        z.writestr("sample-1.dist-info/METADATA", "Name: sample\nVersion: 1\n")
        z.writestr("sample/_vendor/lib.dist-info/METADATA", "Name: lib\nVersion: 2\n")
    rows = {"sample": ("1", URL, env.sha(file))}
    monkeypatch.setattr(env, 'inventory', lambda _: rows)
    monkeypatch.setattr(env, 'verify_closure', lambda _: None)
    monkeypatch.setattr(env, 'WHEELS', tmp_path)
    assert env.verify_wheels() == rows
