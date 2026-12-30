"""M29 on Windows. All mutable paths are children of an isolated Pytest fixture."""
import _winapi
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import Mock

import pytest

import diagnose
from launcher import hosting
from launcher.control import installation_id
from scripts import windows_inventory as inventory
from scripts.windows_package import Pin, directory, layout, verify_tree
from scripts.windows_rehearsal import DETECTOR, Rehearsal, RehearsalError, Release

OLD, NEW = Release(9), Release(10)
PRIVATE = Path(hosting.ARTIFACT).name


def put(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def source(parent: Path, release: Release) -> Path:
    folder = parent / str(release.revision)
    for name, data in release.payload().items():
        put(folder / name, data)
    return folder


@pytest.fixture
def home(tmp_path):
    parent = tmp_path / "Private Δ বাংলা"
    put(parent / "runtime/python.exe", b"inert Python 3.12.10 fixture")
    put(parent / "owner" / PRIVATE, DETECTOR)
    put(parent / "profile/events.sqlite3", b"inert history")
    put(parent / "profile/vault", b"inert record")
    yield parent
    assert (parent / "profile/events.sqlite3").read_bytes() == b"inert history"
    assert (parent / "profile/vault").read_bytes() == b"inert record"


def inputs(home: Path, release: Release) -> tuple[Path, Path, Path]:
    return source(home, release), home / "runtime/python.exe", home / "owner"


@pytest.fixture
def installed(home):
    rehearsal = Rehearsal(home)
    rehearsal.install(OLD, *inputs(home, OLD))
    return rehearsal


@pytest.mark.parametrize("name", [
    "..", "./a", "a/../b", "/a", "C:/a", "C:a", r"\\host\share", r"a\b", "a:stream",
    "a//b", "a.", "a ", "NUL.txt", "aux", "com1.log", "a/PRN", "a\x00", "A~1",
])
def test_unsafe_member(name):
    with pytest.raises(ValueError):
        layout({name: Pin.measure(b"x")})


@pytest.mark.parametrize("names", [[], ["A", "a"], ["D/f", "d/g"], ["a", "a/b"]])
def test_ambiguous_ownership(names):
    with pytest.raises(ValueError):
        layout({name: Pin.measure(b"x") for name in names})


@pytest.mark.parametrize("size,digest", [(True, "0"*64), (0, "0"*64), (4_000_001, "0"*64), (1, "x"*64)])
def test_pin_contract(size, digest):
    with pytest.raises(ValueError):
        Pin(size, digest)


@pytest.mark.parametrize("path", ["relative", "C:relative", "D:\\", r"\\host\share\a", r"\\?\C:\x",
                                  r"C:\a\..\b", r"C:\a:stream", r"C:\NUL", "C:\\x."])
def test_unsafe_inbox(path):
    with pytest.raises(ValueError):
        directory(Path(path))


@pytest.mark.parametrize("revision,compatibility", [(True, 1), (0, 1), ("9", 1), (9, 2), (9, True)])
def test_version_contract(revision, compatibility):
    with pytest.raises(ValueError):
        Release(revision, compatibility)


def test_clean_install_existing_detection_and_removal(home, installed):
    root = home / "M29 rehearsal"
    verify_tree(root / "app", OLD.manifest(installed=True))
    with pytest.raises(RehearsalError):
        installed.install(OLD, *inputs(home, OLD))
    with pytest.raises(RehearsalError):
        Rehearsal(home)
    installed.uninstall(OLD)
    assert not list(root.iterdir())
    assert (home / "owner" / PRIVATE).read_bytes() == DETECTOR
    assert (home / "runtime/python.exe").is_file()
    verify_tree(home / "9", OLD.manifest(installed=False))


@pytest.mark.parametrize("component", ["runtime/python.exe", "9/frontend/dist/index.html", "9/aegis.py",
                                       "9/launcher/assets.json", "owner/" + PRIVATE])
@pytest.mark.parametrize("missing", [True, False])
def test_prerequisite_failure_before_staging(home, component, missing):
    rehearsal = Rehearsal(home)
    args = inputs(home, OLD)
    path = home / component
    if missing:
        path.unlink()
    else:
        path.write_bytes(b"!" * path.stat().st_size)
    with pytest.raises(RehearsalError):
        rehearsal.install(OLD, *args)
    assert not list((home / "M29 rehearsal").iterdir())


@pytest.mark.parametrize("extra", ["9/.env", "9/models/" + PRIVATE, "owner/comparison.joblib", "9/empty"])
def test_unexpected_material(home, extra):
    rehearsal = Rehearsal(home)
    args = inputs(home, OLD)
    if extra.endswith("empty"):
        (home / extra).mkdir()
    else:
        put(home / extra, DETECTOR)
    with pytest.raises(RehearsalError):
        rehearsal.install(OLD, *args)


@pytest.mark.parametrize("target", [Release(8), OLD])
def test_no_downgrade_or_replay(home, installed, target):
    with pytest.raises(RehearsalError):
        installed.upgrade(OLD, target, *inputs(home, target))
    verify_tree(home / "M29 rehearsal/app", OLD.manifest(installed=True))


def test_upgrade_keeps_identity_and_requires_explicit_retirement(home, installed):
    root = home / "M29 rehearsal"
    before = installation_id(root / "app")
    installed.upgrade(OLD, NEW, *inputs(home, NEW))
    assert installation_id(root / "app") == before
    verify_tree(root / "previous", OLD.manifest(installed=True))
    verify_tree(root / "app", NEW.manifest(installed=True))
    with pytest.raises(RehearsalError):
        installed.uninstall(NEW)
    with pytest.raises(RehearsalError):
        installed.upgrade(NEW, Release(11), *inputs(home, Release(11)))
    installed.retire(NEW, OLD)
    installed.uninstall(NEW)
    assert not list(root.iterdir())


@pytest.mark.parametrize("failure", ["before", "between", "after"])
def test_interrupted_upgrade_and_explicit_rollback(home, installed, monkeypatch, failure):
    root = home / "M29 rehearsal"
    rename = Path.rename

    def interrupt(path, target):
        if path.name == ("app" if failure == "before" else "staged"):
            raise PermissionError("private fixture path")
        return rename(path, target)

    if failure == "after":
        installed.upgrade(OLD, NEW, *inputs(home, NEW))
    else:
        with monkeypatch.context() as patch:
            patch.setattr(Path, "rename", interrupt)
            with pytest.raises(RehearsalError) as error:
                installed.upgrade(OLD, NEW, *inputs(home, NEW))
            assert "private" not in str(error.value) and error.value.__suppress_context__
    if failure != "before":
        installed.recover(OLD, NEW)
    verify_tree(root / "app", OLD.manifest(installed=True))
    verify_tree(root / "staged", NEW.manifest(installed=True))
    installed.retire(OLD, NEW)
    installed.upgrade(OLD, NEW, *inputs(home, NEW))


@pytest.mark.parametrize("missing", [False, True])
def test_bad_recovery_preserves_active(home, installed, missing):
    installed.upgrade(OLD, NEW, *inputs(home, NEW))
    root = home / "M29 rehearsal"
    file = root / "previous" / hosting.ARTIFACT
    if missing:
        file.unlink()
    else:
        file.write_bytes(b"changed")
    with pytest.raises(RehearsalError):
        installed.recover(OLD, NEW)
    verify_tree(root / "app", NEW.manifest(installed=True))


@pytest.mark.parametrize("problem", ["extra", "changed", "linked", "stream", "wrong-version"])
def test_refuse_ambiguous_removal(home, installed, problem):
    app = home / "M29 rehearsal/app"
    if problem == "extra":
        put(app / "private", b"preserve")
    elif problem == "changed":
        (app / "compatibility.txt").write_bytes(b"2")
    elif problem == "linked":
        (home / "keep").hardlink_to(app / hosting.ARTIFACT)
    elif problem == "stream":
        (app / "aegis.py:extra").write_bytes(b"preserve")
    with pytest.raises(RehearsalError):
        installed.uninstall(NEW if problem == "wrong-version" else OLD)
    assert (app / "aegis.py").is_file() and (app / hosting.ARTIFACT).is_file()


def test_junctions_in_parent_and_nested_tree(home, installed):
    root = home / "M29 rehearsal"
    folder = root / "app/frontend"
    target = home / "elsewhere"
    folder.rename(target)
    _winapi.CreateJunction(str(target), str(folder))
    try:
        with pytest.raises(ValueError):
            directory(folder / "dist")
        with pytest.raises(RehearsalError):
            installed.uninstall(OLD)
        assert (target / "dist/index.html").is_file()
    finally:
        folder.rmdir()


def test_replaced_root_is_never_adopted(home, installed):
    root = home / "M29 rehearsal"
    root.rename(home / "saved")
    root.mkdir()
    with pytest.raises(RehearsalError):
        installed.install(OLD, *inputs(home, OLD))


def test_detector_command_uses_independent_record(home, monkeypatch, capsys):
    report = {"fixture": True}
    monkeypatch.setattr(inventory, "inventory", lambda _: report)
    monkeypatch.setattr(inventory, "REFERENCE", inventory.fingerprint(report))
    monkeypatch.setattr(inventory, "ROOT", home)
    meta = {"artifact": hosting.ARTIFACT, "artifact_bytes": len(DETECTOR),
            "artifact_sha256": sha256(DETECTOR).hexdigest()}
    raw = json.dumps({"selected": meta}).encode()
    put(home / "benchmarks/training_report.json", raw)
    put(home / "models/model_metadata.json", json.dumps(meta).encode())
    monkeypatch.setattr(diagnose, "TRAINING_SHA256", sha256(raw).hexdigest())
    args = ["--check-detector", str(home / "owner")]
    assert inventory.main(args) == 0
    (home / "benchmarks/training_report.json").write_bytes(raw + b" ")
    assert inventory.main(args) == 1
    assert inventory.main(["private-argument"]) == 2
    output = capsys.readouterr().out
    assert "Private" not in output and "private-argument" not in output and DETECTOR.decode() not in output


def test_inventory_mismatch_never_prints_data_or_checks_inbox(monkeypatch, capsys):
    monkeypatch.setattr(inventory, "inventory", lambda _: {"private": "sensitive"})
    forbidden = Mock(side_effect=AssertionError)
    monkeypatch.setattr(inventory, "check_detector", forbidden)
    assert inventory.main(["--json"]) == inventory.main(["--check-detector", "private"]) == 1
    forbidden.assert_not_called()
    assert "sensitive" not in capsys.readouterr().out


def test_reviewed_checkout_inventory(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "inert-environment-canary")
    report = inventory.inventory(inventory.ROOT)
    assert inventory.fingerprint(report) == inventory.REFERENCE
    files = report["application"]
    assert len(files) == 76 and sum(n.startswith("frontend/dist/") for n in files) == 19
    assert all(not n.endswith((".joblib", ".sqlite3", ".env")) for n in files)
    assert not any(n.startswith((".venv/", "datasets/", "configs/")) for n in files)
    assert len(report["python"]) == 52 and len(report["frontend"]) == 280
    assert sum(v["scope"] == "launcher" for v in report["python"].values()) == 35
    assert sum(v["scope"] == "production-candidate" for v in report["frontend"].values()) == 55
    assert report["frontend"]["node_modules/minimatch"]["version"] == "11.0.31"
    assert "inert-environment-canary" not in json.dumps(report)
