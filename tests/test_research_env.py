"""Offline setup checks. The temporary wheel payloads here are inert test bytes."""
from hashlib import sha256
from pathlib import Path
import io
import json
import zipfile

import pytest

from scripts import research_env as env
from scripts import research_wheels as wheels

URL = "https://files.pythonhosted.org/packages/aa/sample-1-py3-none-any.whl"
CONTENT = b"synthetic"
DIGEST = sha256(CONTENT).hexdigest()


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
