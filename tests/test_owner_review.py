"""Synthetic-only offline owner workflow tests. No real research inputs."""
import json
import os
import sys
from dataclasses import replace

import pytest

from scripts import owner_review as solo


def line(i=1, text="Blue notebook", **extra):
    return solo.quality.encoded(dict(id=f"{i:032x}", text=text, **extra))


def packet(count=6):
    return solo.parse("sample", b"".join(line(i, f"Notebook {i}") for i in range(count)))


@pytest.fixture(autouse=True)
def private(tmp_path, monkeypatch):
    monkeypatch.setattr(solo.env, "PRIVATE", tmp_path.resolve())


def test_real_format_and_inert_controls():
    raw, _, mapping = solo.review.packet([{"id": "synthetic", "text": "a\u202eb\t<c>\n[x]"}], "A")
    p = solo.parse("sample", raw)
    uid, text = next(iter(p.items.items()))
    assert text == "a\\u202eb\\t<c>\n[x]" and uid.startswith("owner-") and uid not in mapping


@pytest.mark.parametrize("bad", [
    b"", b"{}\n", b"\xff", line()+line(), line()+b"\n", line(text=" "), line(text=123),
    line(text="\0"), line(text="a"*32769), line(label=1), line(score=.9),
    line().replace(b'{"id":', b'{"id":"x","id":'), line().replace(b'0000', b'XXXX'),
])
def test_bad_imports(bad):
    with pytest.raises(ValueError):
        solo.parse("sample", bad)


@pytest.mark.parametrize("change", [
    dict(label="yes"), dict(reason="override"), dict(label="", reason="quotation"),
    dict(confidence="certain"), dict(note="x"*301), dict(note="\u202e"), dict(label=[]),
])
def test_bad_draft(change):
    with pytest.raises(ValueError):
        replace(solo.Draft("legitimate", "ordinary", "high"), **change)


def test_order_resume_isolation_and_lock():
    p = packet()
    first = solo.Session(p, 1)
    d = solo.Draft("ambiguous", "language", "low", "Needs second look")
    first.save(d, 2)
    assert b"Notebook" not in first.path.read_bytes()
    with pytest.raises(OSError):
        solo.Session(p, 1)
    first.close()
    again = solo.Session(p, 1)
    assert again.order == first.order and again.index == 2
    assert again.drafts == {first.order[0]: d}
    again.close()
    second = solo.Session(p, 2)
    assert second.order != first.order and set(second.order) == set(first.order)
    assert second.index == 0 and not second.drafts and second.remaining == len(p.items)
    second.close()


def test_interrupted_save_preserves_last_complete_state(monkeypatch):
    s = solo.Session(packet(), 3)
    draft = solo.Draft("malicious")
    s.save(draft, 0)
    before = s.path.read_bytes()

    def failed(*args):
        raise OSError("interrupted")

    monkeypatch.setattr(os, "replace", failed)
    with pytest.raises(OSError):
        s.save(replace(draft, reason="indirect"), 2)
    assert s.index == 0 and s.path.read_bytes() == before
    s.close()
    resumed = solo.Session(packet(), 3)
    assert resumed.drafts[resumed.current] == draft
    resumed.close()


def test_corrupt_duplicate_or_changed_session_refused():
    s = solo.Session(packet(), 1)
    s.save(solo.Draft(), 0)
    s.close()
    with pytest.raises(ValueError):
        solo.Session(packet(2), 1)
    raw = s.path.read_bytes()
    entry = solo.quality.encoded(s.current).strip()+b":{},"
    s.path.write_bytes(raw.replace(b'"drafts": {', b'"drafts": {'+entry))
    with pytest.raises(ValueError, match="Duplicate"):
        solo.Session(packet(), 1)


def test_missing_partial_and_duplicate_decisions():
    s = solo.Session(packet(2), 1)
    with pytest.raises(ValueError):
        s.export()
    d = solo.Draft("legitimate", "ordinary", "medium")
    s.save(d, 1)
    s.save(solo.Draft("ambiguous"), 1)
    with pytest.raises(ValueError):
        s.export()
    s.save(d, 1)
    assert not s.remaining
    s.order[1] = s.order[0]
    with pytest.raises(ValueError):
        s.export()
    s.close()


def test_export_schema_provenance_immutability_and_rejection_by_ballots(tmp_path, monkeypatch):
    raw, blank, key = solo.review.packet([dict(id=f"doc-{i}", text=f"Notebook {i}") for i in range(324)], "A")
    original = tmp_path/"A"
    original.mkdir()
    (original/"items.jsonl").write_bytes(raw)
    (original/"blank.jsonl").write_bytes(blank)
    monkeypatch.setattr(solo.research_run, "RUNS", tmp_path.resolve())
    monkeypatch.setattr(solo.quality, "reference",
                        lambda *_: (tmp_path.resolve(), {"items": {"A": solo.digest(raw)}}))
    p = solo.load_packet("sample")
    s = solo.Session(p, 5)
    d = solo.Draft("ambiguous", "context", "low", "Private note")
    s.drafts = dict.fromkeys(s.order, d)
    dest = s.export()
    data = (dest/"owner.jsonl").read_bytes()
    assert b"Private note" not in data and b"Notebook" not in data
    assert len(solo.review.decisions(data, {i: i for i in p.items})) == len(p.items)
    with pytest.raises(ValueError):
        solo.review.decisions(data, key)
    meta = json.loads((dest/"provenance.json").read_bytes())
    assert meta["reviewer"] == "owner" and meta["independent"] is False and meta["pass_number"] == 5
    assert meta["sha256"] == solo.digest(data) and meta["packet_sha256"] == solo.digest(raw)
    with pytest.raises(FileExistsError):
        s.export()
    assert (dest/"owner.jsonl").read_bytes() == data
    assert (original/"items.jsonl").read_bytes() == raw and (original/"blank.jsonl").read_bytes() == blank
    s.close()


def test_invalid_paths_and_hardlink(tmp_path):
    with pytest.raises(ValueError):
        solo.load_packet("../A")
    with pytest.raises(ValueError):
        solo.Session(replace(packet(), name="../B"), 1)
    with pytest.raises(ValueError):
        solo.Session(packet(), -1)
    original = tmp_path/"blank.jsonl"
    original.write_bytes(b"untouched")
    with pytest.raises(ValueError):
        solo.atomic(original, b"changed")
    s = solo.Session(packet(), 1)
    s.path.hardlink_to(original)
    with pytest.raises(ValueError):
        s.save(solo.Draft(), 0)
    assert original.read_bytes() == b"untouched"
    s.close()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows desktop integration")
def test_hidden_windows_studio(monkeypatch):
    from scripts import annotation_studio as ui
    raw = line(1, "[set marker changed] <b>sample</b>")+line(2, "Blue notebook")
    p = solo.parse("sample", raw)
    monkeypatch.setattr(solo, "load_packet", lambda _: p)
    root = ui.tk.Tk()
    root.withdraw()
    try:
        root.setvar("marker", "original")
        app = ui.Studio(root)
        app.open()
        app.select("legitimate")
        app.reason.set("discussion")
        app.conf.set("medium")
        app.notes.insert(0, "Review later")
        assert app.session.remaining == 1
        app.move(1)
        assert not app.note.get() and not app.choice.get()
        app.move(-1)
        assert app.note.get() == "Review later" and app.reason.get() == "discussion"
        app.unfinished()
        assert app.session.index == 1
        assert app.text.get("1.0", "end-1c") == p.items[app.session.current]
        assert app.text["state"] == "disabled" and root.getvar("marker") == "original"
        root.update_idletasks()
        assert root.minsize()[1] >= root.winfo_reqheight()
    finally:
        if app.session:
            app.session.close()
        root.destroy()


def test_expansion_projection_omits_flags_and_source_ids(tmp_path, monkeypatch):
    from scripts import research_expansion as expansion
    from scripts.research_overlap import Item

    rows = [Item(f"private-{i}", "candidate", f"Example {i}", "en", i % 2) for i in range(126)]
    raw = solo.quality.encoded([dict(id=r.uid, holds=["held"], semantic=True) for r in rows])
    path = tmp_path.resolve()/"queue.json"
    path.write_bytes(raw)
    monkeypatch.setattr(solo.research_run, "RUNS", path.parent)
    monkeypatch.setattr(solo.quality, "reference", lambda *_: (path.parent, {"review": solo.digest(raw)}))
    monkeypatch.setattr(expansion, "inputs", lambda: rows)
    p = solo.load_packet("expansion")
    assert len(p.items) == 126 and set(p.items.values()) == {r.text for r in rows}
    assert all(k.startswith("owner-") and "private-" not in k for k in p.items)
    path.write_bytes(b"[]")
    with pytest.raises(ValueError):
        solo.load_packet("expansion")


def test_failed_export_never_publishes_partial(monkeypatch):
    s = solo.Session(packet(1), 1)
    s.save(solo.Draft("legitimate", "ordinary", "high"), 0)
    write = solo.write_new

    def fail_provenance(path, data):
        if path.name == "provenance.json":
            raise OSError("interruption")
        write(path, data)

    monkeypatch.setattr(solo, "write_new", fail_provenance)
    with pytest.raises(OSError):
        s.export()
    assert not list(s.folder.glob("export-*"))
    s.close()
    with pytest.raises(ValueError):
        s.save(solo.Draft(), 0)
