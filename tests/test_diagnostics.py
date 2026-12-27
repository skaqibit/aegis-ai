"""Offline launcher preflight. Only temporary files, synthetic bytes and credentials."""
from hashlib import sha256
import json
import os
from pathlib import Path
import pickle
import secrets
import socket
import sqlite3
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import aegis
import diagnose as doctor
from launcher import control, hosting, runtime, vault

ROOT = Path(__file__).resolve().parents[1]
META = "models/model_metadata.json"
REPORT = "benchmarks/training_report.json"
SITE = ".venv/Lib/site-packages"
PROFILE = "local/AEGIS-AI/fixture"


def put(path: Path, content: bytes = b"# fixture") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


@pytest.fixture
def prepared(tmp_path, monkeypatch):
    for folder, names in doctor.SOURCES.items():
        for name in names.split():
            put(tmp_path / folder / (name + ".py"))
    put(tmp_path / hosting.INTERPRETER)
    put(tmp_path / ".venv/pyvenv.cfg", b"home = fixture")
    monkeypatch.setattr(doctor, "sys", SimpleNamespace(platform="win32", version_info=hosting.PYTHON,
                                                      executable=str(tmp_path / hosting.INTERPRETER)))
    (tmp_path / "local").mkdir()
    monkeypatch.setattr(control, "user_home", lambda _: tmp_path / PROFILE)
    monkeypatch.setattr(os, "environ", {})
    for stage in ("m02", "m03", "m06"):
        file = f"requirements-{stage}.txt"
        put(tmp_path / file, (ROOT / file).read_bytes())
    for name, version in hosting.runtime_pins(tmp_path).items():
        folder = name.lower().replace("-", "_") + f"-{version}.dist-info"
        put(tmp_path / SITE / folder / "METADATA", f"Name: {name}\nVersion: {version}\n".encode())
        put(doctor.package_entry(tmp_path / SITE, name), b"raise AssertionError")
    html = b"<head>\n"
    put(tmp_path / "launcher/assets.json", json.dumps({"index.html": sha256(html).hexdigest()}).encode())
    put(tmp_path / "frontend/dist/index.html", b"<head>\r\n")
    blob = b"synthetic, never a pickle"
    meta = dict(artifact_bytes=len(blob), artifact_sha256=sha256(blob).hexdigest(), model_version="fixture")
    report = json.dumps(dict(selected=meta)).encode()
    monkeypatch.setattr(doctor, "TRAINING_SHA256", sha256(report).hexdigest())
    put(tmp_path / META, json.dumps(meta).encode())
    put(tmp_path / REPORT, report)
    put(tmp_path / hosting.ARTIFACT, blob)
    return tmp_path


def inspect(root, environment=False):
    checks = doctor.collect(root, environment)
    by_id = {c.id: c for c in checks}
    assert len(checks) == len(by_id)
    return doctor.outcome(checks), by_id


def test_healthy_offline_read_only_without_path_or_gemini(prepared, monkeypatch):
    import joblib

    def forbidden(*args, **kwargs):
        pytest.fail("unexpected side effect")

    for obj, name in [(socket, "socket"), (socket, "getaddrinfo"), (sqlite3, "connect"),
                      (joblib, "load"), (pickle, "load"), (pickle, "loads"), (control, "Control"),
                      (vault, "WindowsStore"), (subprocess, "Popen")]:
        monkeypatch.setattr(obj, name, forbidden)
    database = prepared / PROFILE / "events.sqlite3"
    put(database, secrets.token_bytes(128))
    original = Path.open

    def guarded(path, mode="r", *args, **kwargs):
        if path == database or mode != "rb":
            pytest.fail("unexpected database access or write")
        return original(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded)
    before = set(prepared.rglob("*"))
    result, checks = inspect(prepared, True)
    assert result == ("HEALTHY", 0)
    assert checks["build_tools"].status == checks["gemini"].status == "NOT_REQUIRED"
    assert checks["detector.artifact"].status == "PASS"
    assert set(prepared.rglob("*")) == before
    # The integrity failure branch must never load the replacement either.
    with original(prepared / hosting.ARTIFACT, "wb") as stream:
        stream.write(b"x" * len(b"synthetic, never a pickle"))
    assert inspect(prepared)[1]["detector.artifact"].status == "FAIL"


@pytest.mark.parametrize("name,check", [
    (hosting.INTERPRETER, "interpreter"), (".venv/pyvenv.cfg", "interpreter"),
    ("backend/app/services/scanner.py", "application"), ("requirements-m03.txt", "dependencies"),
    (SITE + "/fastapi-0.168.1.dist-info/METADATA", "dependencies"),
    (SITE + "/colorama/__init__.py", "dependencies"),
    ("frontend/dist/index.html", "frontend"), ("launcher/assets.json", "frontend"),
    (hosting.ARTIFACT, "detector.artifact"), (REPORT, "detector.metadata"), (META, "detector.metadata"),
])
def test_missing_required(prepared, name, check):
    (prepared / name).unlink()
    result, checks = inspect(prepared)
    assert result == ("UNUSABLE", 2)
    assert checks[check].status == "FAIL" and checks[check].recovery
    if check == "detector.metadata":
        assert checks["detector.artifact"].status == "UNKNOWN"


@pytest.mark.parametrize("name,check", [
    ("frontend/dist/index.html", "frontend"), ("launcher/assets.json", "frontend"),
    (SITE + "/joblib-1.6.0.dist-info/METADATA", "dependencies"),
    ("requirements-m06.txt", "dependencies"), (META, "detector.metadata"),
    (REPORT, "detector.metadata"), (hosting.ARTIFACT, "detector.artifact"),
])
def test_damaged_or_untrusted_content(prepared, name, check):
    marker = secrets.token_hex(20)
    (prepared / name).write_text(marker)
    result, checks = inspect(prepared)
    assert result == ("UNUSABLE", 2) and checks[check].status == "FAIL"
    assert marker not in repr(checks)
    if check == "frontend":
        assert "integrity" in checks[check].explanation
    if name == hosting.ARTIFACT:
        assert "mismatch" in checks[check].explanation


def test_matching_but_unsupported_metadata_cannot_establish_trust(prepared):
    metadata = json.loads((prepared / META).read_bytes())
    metadata["model_version"] = "unsupported"
    put(prepared / META, json.dumps(metadata).encode())
    assert inspect(prepared)[1]["detector.metadata"].status == "FAIL"
    put(prepared / REPORT, json.dumps({"selected": metadata}).encode())
    result, checks = inspect(prepared)
    assert result == ("UNUSABLE", 2)
    assert checks["detector.metadata"].status == "FAIL"
    assert checks["detector.artifact"].status == "UNKNOWN"


def test_runtime_identity_and_pin_drift(prepared):
    doctor.sys.version_info = (3, 12, 9)
    doctor.sys.executable = str(prepared / "other.exe")
    put(prepared / SITE / "joblib-1.6.0.dist-info/METADATA", b"Name: joblib\nVersion: 2\n")
    result, checks = inspect(prepared)
    assert result == ("UNUSABLE", 2)
    assert all(checks[key].status == "FAIL" for key in ("python", "interpreter", "dependencies"))
    assert "joblib" in checks["dependencies"].explanation


def test_profile_access_and_unknown(prepared, monkeypatch):
    marker = secrets.token_hex(20)
    for error, status in [(PermissionError(marker), "FAIL"), (OSError(marker), "UNKNOWN")]:
        monkeypatch.setattr(control, "user_home", Mock(side_effect=error))
        result, checks = inspect(prepared)
        assert result == ("UNUSABLE", 2) and checks["storage"].status == status
        assert marker not in repr(checks)
    assert not (prepared / PROFILE).exists()


def test_database_path_is_directory(prepared):
    (prepared / PROFILE / "events.sqlite3").mkdir(parents=True)
    assert inspect(prepared)[1]["storage"].status == "FAIL"


def test_redirected_parent_stops_before_artifact_read(prepared, monkeypatch):
    original = Path.lstat

    def redirected(path):
        if path == prepared / "models":
            return SimpleNamespace(st_mode=0, st_file_attributes=hosting.stat.FILE_ATTRIBUTE_REPARSE_POINT)
        if path == prepared / hosting.ARTIFACT:
            pytest.fail("descended into redirected directory")
        return original(path)

    monkeypatch.setattr(Path, "lstat", redirected)
    assert inspect(prepared)[1]["detector.artifact"].status == "FAIL"


def test_environment_only_when_selected(prepared):
    marker = secrets.token_hex(24)
    os.environ.update(GEMINI_API_KEY=marker, GEMINI_MODEL="invalid", AEGIS_GEMINI_ENABLED="1",
                      AEGIS_SCAN_KEY="invalid")
    assert inspect(prepared)[0] == ("HEALTHY", 0)
    result, checks = inspect(prepared, True)
    assert result == ("UNUSABLE", 2) and checks["configuration"].status == "FAIL"
    assert checks["gemini"].status == "WARNING" and marker not in repr(checks)
    os.environ.update(AEGIS_SCAN_KEY=marker, GEMINI_MODEL="gemini-test")
    assert inspect(prepared, True)[1]["configuration"].status == "FAIL"
    os.environ["AEGIS_SCAN_KEY"] = secrets.token_hex(24)
    assert inspect(prepared, True)[0] == ("DEGRADED", 1)
    put(prepared / SITE / "google/genai/__init__.py", b"raise AssertionError")
    assert inspect(prepared, True)[0] == ("HEALTHY", 0)


def test_launcher_failure_points_to_checks_without_running_them(tmp_path, monkeypatch, capsys):
    marker = secrets.token_hex(24)
    monkeypatch.setattr(sys, "argv", ["aegis.py", "start", "--environment"])
    monkeypatch.setattr(aegis, "user_home", lambda _: tmp_path)
    monkeypatch.setattr(aegis, "isolate_environment", lambda _: (None, None))
    monkeypatch.setattr(aegis, "start", Mock(side_effect=RuntimeError(marker)))
    monkeypatch.setattr(aegis.logging, "disable", lambda _: None)
    collect = Mock()
    monkeypatch.setattr(doctor, "collect", collect)
    assert aegis.main() == 1
    output = capsys.readouterr().out
    assert marker not in output and r"-IBS .\diagnose.py --environment" in output
    collect.assert_not_called()


@pytest.mark.parametrize("missing", [hosting.ARTIFACT, "frontend/dist/index.html"])
def test_start_stops_before_bind_or_provider(prepared, monkeypatch, missing):
    (prepared / missing).unlink()
    bind = Mock()
    load = Mock()
    monkeypatch.setattr(runtime, "bind", bind)
    service = runtime.Service(prepared, SimpleNamespace(generation="0"*32), 0, load, None)
    service._run()
    assert service.error and not service.ready.is_set()
    bind.assert_not_called()
    load.assert_not_called()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows CMD entry point")
def test_start_without_python(tmp_path):
    put(tmp_path / "Start-AEGIS.cmd", (ROOT / "Start-AEGIS.cmd").read_bytes())
    result = subprocess.run(["cmd.exe", "/d", "/c", "Start-AEGIS.cmd"], cwd=tmp_path, input=b"\r\n",
                            capture_output=True, timeout=10)
    assert result.returncode == 1 and b"Python 3.12.10" in result.stdout


def test_cli_json_redaction_and_exit_codes(prepared, monkeypatch, capsys):
    marker = secrets.token_hex(24)
    monkeypatch.setattr(doctor, "ROOT", prepared)
    monkeypatch.setattr(sys, "argv", ["diagnose.py", "--json", "--environment"])
    assert doctor.main() == 0
    first = capsys.readouterr().out
    assert doctor.main() == 0 and capsys.readouterr().out == first
    os.environ.update(GEMINI_API_KEY=marker, GEMINI_MODEL=marker, AEGIS_GEMINI_ENABLED="1")
    assert doctor.main() == 1
    report = capsys.readouterr().out
    assert json.loads(report)["state"] == "DEGRADED" and marker not in report and str(prepared) not in report
    os.environ["AEGIS_SCAN_KEY"] = marker + "!"
    assert doctor.main() == 2
    assert marker not in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", ["diagnose.py", marker])
    with pytest.raises(SystemExit) as caught:
        doctor.main()
    assert caught.value.code == 3 and marker not in capsys.readouterr().err


def test_isolated_cli_in_incomplete_checkout(tmp_path):
    # No installed packages, credential store, server or production build needed.
    for file in ("diagnose.py", "launcher/__init__.py", "launcher/hosting.py",
                 "launcher/control.py", "launcher/vault.py"):
        put(tmp_path / file, (ROOT / file).read_bytes())
    before = set(tmp_path.rglob("*"))
    result = subprocess.run([sys.executable, "-IBS", str(tmp_path / "diagnose.py"), "--json"],
                            capture_output=True, timeout=15, cwd=tmp_path)
    assert result.returncode == 2 and not result.stderr
    checks = {c["id"]: c["status"] for c in json.loads(result.stdout)["checks"]}
    assert checks["interpreter"] == checks["frontend"] == checks["detector.artifact"] == "FAIL"
    assert set(tmp_path.rglob("*")) == before
