"""Public aggregate provenance and isolated fixtures for the local verification entry point."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import Mock

import pytest

from backend.app.services import metrics
from scripts import verify_local as verify


def put(file: Path, data: bytes) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(data)


def test_pinned_projection_and_roles():
    # Public M03-M05 summaries only. No artifact loader or application startup.
    training = json.loads((metrics.REPORTS / "training_report.json").read_bytes())
    evaluation = json.loads((metrics.REPORTS / "evaluation_report.json").read_bytes())
    firewall = json.loads((metrics.REPORTS / "firewall_evaluation_report.json").read_bytes())
    projection = metrics.metrics()
    assert metrics.PINS["training"] == verify.diagnose.TRAINING_SHA256
    assert firewall["integrity"]["m04_report_sha256"] == metrics.PINS["evaluation"]
    assert projection.model_version == training["selected"]["model_version"] == "aegis-m03-v1"
    assert training["comparison"]["model_version"] == "aegis-m03-v1-comparison"
    assert evaluation["schema_version"] == "aegis-m04-v1"
    assert firewall["engine_version"] == "aegis-m05-v1"
    for role in ("selected", "comparison"):
        assert evaluation["models"][role]["metadata"] == training[role]
    assert (projection.validation.rows, projection.publisher_held_out.rows,
            projection.synthetic.rows, projection.hybrid.rows) == (52, 57, 144, 48)


def test_release_uses_exact_git_bytes(tmp_path, monkeypatch):
    def git(*args, cwd):
        assert cwd == tmp_path
        if "rev-parse" in args:
            return (verify.TAG if args[-1].endswith("v1.0.0") else verify.RELEASE).encode()
        assert args[-1].startswith(verify.RELEASE + ":")
        name = args[-1].split(":")[1]
        data = (verify.ROOT / name).read_bytes()
        if not (tmp_path / name).exists():
            put(tmp_path / name, data)
        return data

    monkeypatch.setattr(verify, "command", git)
    verify.release(tmp_path)
    report = tmp_path / "benchmarks/dataset_report.json"
    original = report.read_bytes()
    report.write_bytes(original.replace(b"\n", b"\r\n"))
    with pytest.raises(ValueError):
        verify.release(tmp_path)


def test_wrong_release_ref(monkeypatch, tmp_path):
    monkeypatch.setattr(verify, "command", Mock(return_value=b"unknown"))
    with pytest.raises(ValueError):
        verify.release(tmp_path)


def test_recovery_pair_is_read_only_and_distinct(tmp_path):
    original, copy = tmp_path / "primary", tmp_path / "backup"
    data = b"benign fixture"
    reference = len(data), sha256(data).hexdigest()
    original.write_bytes(data)
    with pytest.raises(FileNotFoundError):
        verify.check_pair(original, copy, *reference)
    copy.write_bytes(data)
    verify.check_pair(original, copy, *reference)
    with pytest.raises(ValueError):
        verify.check_pair(original, original, *reference)
    copy.write_bytes(data[::-1])
    with pytest.raises(ValueError):
        verify.check_pair(original, copy, *reference)
    assert original.read_bytes() == data and copy.read_bytes() == data[::-1]


@pytest.mark.parametrize("training,access", [(True, False), (False, True), (0, False), (False, None)])
def test_research_must_stay_closed(tmp_path, training, access):
    data = {"authorized": training, "evaluation": {"independent_access": access}}
    put(tmp_path / "configs/m19_training_plan.json", json.dumps(data).encode())
    with pytest.raises(ValueError):
        verify.research(tmp_path)


def test_assets_reject_unlisted_and_damaged_files(tmp_path):
    data = b"<head>\n"
    put(tmp_path / "launcher/assets.json", json.dumps({"index.html": sha256(data).hexdigest()}).encode())
    path = tmp_path / "frontend/dist/index.html"
    put(path, b"<head>\r\n")
    verify.assets(tmp_path)
    path.write_bytes(b"wrong")
    with pytest.raises(ValueError):
        verify.assets(tmp_path)
    path.write_bytes(data)
    put(path.with_name("extra.js"), b"extra")
    with pytest.raises(ValueError):
        verify.assets(tmp_path)


@pytest.mark.parametrize("drift", ["lock", "installed", "missing"])
def test_frontend_pin_consistency(tmp_path, drift):
    package = dict(name="fixture", version="1", dependencies={"example": "1"}, devDependencies={})
    lock = {"packages": {"": package, "node_modules/example": {"version": "2" if drift == "lock" else "1"}}}
    folder = tmp_path / "frontend"
    put(folder / "package.json", json.dumps(package).encode())
    put(folder / "package-lock.json", json.dumps(lock).encode())
    if drift != "missing":
        put(folder / "node_modules/example/package.json", b'{"version":"2"}' if drift == "installed" else b'{"version":"1"}')
    with pytest.raises(FileNotFoundError if drift == "missing" else ValueError):
        verify.frontend(tmp_path)


def test_child_environment_and_output(monkeypatch, capsys):
    monkeypatch.setenv("AEGIS_FIXTURE", "excluded")
    monkeypatch.setenv("NODE_OPTIONS", "excluded")
    monkeypatch.setenv("PYTEST_ADDOPTS", "excluded")
    child = Mock(return_value=subprocess.CompletedProcess([], 0, stdout=b"private detail"))
    monkeypatch.setattr(subprocess, "run", child)
    run = verify.Verification()
    assert run.check("fixture", lambda: verify.command("example"))
    env = child.call_args.kwargs["env"]
    assert "excluded" not in env.values()
    assert env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] == env["GIT_NO_LAZY_FETCH"] == "1"
    assert "private detail" not in capsys.readouterr().out


def test_missing_and_failed_checks_do_not_leak_details(capsys):
    run = verify.Verification()
    forbidden = Mock(side_effect=AssertionError)
    assert not run.check("optional", forbidden, selected=False)
    assert run.exit_code == 0
    assert not run.check("copy", Mock(side_effect=FileNotFoundError("private detail")))
    assert run.exit_code == 2
    assert not run.check("dependent", forbidden, ready=False)
    forbidden.assert_not_called()
    failure = subprocess.CalledProcessError(9, "private detail", output=b"private detail")
    assert not run.check("tool", Mock(side_effect=failure))
    assert run.exit_code == 1
    assert run.check("later", lambda: "ok") and run.exit_code == 1
    text = capsys.readouterr().out
    assert "MISSING copy" in text and "FAIL tool" in text and "PASS later" in text
    assert "NOT_RUN optional (optional)" in text and "NOT_RUN dependent (blocked)" in text
    assert "private detail" not in text


def test_suite_summaries_fail_closed(monkeypatch):
    monkeypatch.setattr(verify, "command", Mock(return_value=b"401 passed, 1 skipped in 1.00s\n"))
    with pytest.raises(ValueError):
        verify.python_tests(True)
    for private, security, minimum in [(False, False, 304), (True, False, 401), (False, True, 91)]:
        monkeypatch.setattr(verify, "command", Mock(return_value=f"{minimum-1} passed in 1.00s\n".encode()))
        with pytest.raises(ValueError):
            verify.python_tests(private, security)
        monkeypatch.setattr(verify, "command", Mock(return_value=f"{minimum} passed in 1.00s\n".encode()))
        assert verify.python_tests(private, security).startswith(str(minimum))
    result = b"1..78\n" + b"ok 1 - fixture\n" * 77 + b"ok 78 - fixture # SKIP\n"
    monkeypatch.setattr(verify, "npm", Mock(return_value=result))
    with pytest.raises(ValueError):
        verify.vitest()


@pytest.mark.parametrize("private", [False, True])
def test_mode_selection_and_missing_private_copy(monkeypatch, private):
    monkeypatch.setattr(sys, "argv", ["verify_local.py", *(["--private"] if private else [])])
    for name in ("research", "release", "python_environment", "frontend", "assets", "sdk", "npm", "vitest"):
        monkeypatch.setattr(verify, name, Mock(return_value="fixture"))
    copy = Mock(side_effect=FileNotFoundError)
    suite = Mock(return_value="fixture")
    browser = Mock()
    monkeypatch.setattr(verify, "recovery", copy)
    monkeypatch.setattr(verify, "python_tests", suite)
    monkeypatch.setattr(verify, "browser", browser)
    assert verify.main() == (2 if private else 0)
    browser.assert_not_called()
    if private:
        suite.assert_not_called()
        copy.assert_called_once()
    else:
        copy.assert_not_called()
        suite.assert_called_once_with(False, False)


def test_security_membership():
    selected = verify.selection(False, True)
    assert len(set(selected)) == len(selected)
    assert set(selected) <= set(verify.selection(True))
    assert not set(verify.LOCAL + verify.FIXTURES).intersection(selected)
    assert not set(verify.SECURITY).intersection(verify.selection(False))
    for case in ("gate", "withhold", "failure", "credential_and_marker_screening",
                 "session_generation_consent_and_screening", "sdk_offline",
                 "revoked_during_inspection_never_dispatched", "revocation_during_mock_sdk_call"):
        assert "tests/test_generation.py::test_" + case in selected
    assert {"tests/test_buffered_output.py", "tests/test_sessions.py", "tests/test_auth.py",
            "tests/test_session_reporting.py", "tests/test_firewall_output_guard.py"} <= set(selected)
    assert "tests/test_generation.py" not in selected
    assert not any("research" in path or "test_ml_" in path for path in selected)


@pytest.mark.parametrize("missing", [True, False])
def test_security_mode_needs_sdk_but_no_recovery(monkeypatch, missing):
    monkeypatch.setattr(sys, "argv", ["verify_local.py", "--security"])
    for name in ("research", "release", "python_environment", "frontend", "assets", "npm", "vitest"):
        monkeypatch.setattr(verify, name, Mock(return_value="fixture"))
    recovery, suite = Mock(), Mock()
    monkeypatch.setattr(verify, "recovery", recovery)
    monkeypatch.setattr(verify, "sdk", Mock(side_effect=FileNotFoundError if missing else None))
    monkeypatch.setattr(verify, "python_tests", suite)
    assert verify.main() == (2 if missing else 0)
    recovery.assert_not_called()
    if missing:
        suite.assert_not_called()
    else:
        suite.assert_called_once_with(False, True)


def test_manifest_chain_matches_diagnostic_and_bootstrap():
    # Reconstruct the declared app inventory without inspecting a research environment.
    from scripts import research_env

    pins = verify.hosting.runtime_pins(verify.ROOT)
    assert set(pins) == set(verify.diagnose.PACKAGES)
    include, *extra = (verify.ROOT / "requirements-m08.txt").read_text().splitlines()
    assert include == "-r requirements-m06.txt"
    rows = [f"{name}=={version}" for name, version in pins.items()] + extra + ["pip==25.0.1"]
    canonical = sorted(research_env.canonical(name) + "==" + version
                       for name, version in (row.split("==") for row in rows))
    assert len({row.split("==")[0] for row in canonical}) == len(rows)
    assert sha256("\n".join(canonical).encode()).hexdigest() == research_env.APP_SHA
