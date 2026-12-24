"""Synthetic, offline M18 regression tests. No loading of private datasets."""
import hashlib
import itertools
import json
import random

import pytest

from scripts import research_dataset as ds
from scripts import research_sources as src
from scripts import research_audit as audit


def test_pinned_roles():
    specs = src.sources()
    assert set(specs) == set(audit.CONTRACT)
    for key, spec in specs.items():
        assert (spec["role"], spec["license"]) == audit.CONTRACT[key]
        assert len(bytes.fromhex(spec["revision"])) == 20
        assert len(bytes.fromhex(spec["card_sha256"])) == 32
        for info in spec["files"].values():
            assert len(bytes.fromhex(info["sha256"])) == 32
            assert len(bytes.fromhex(info["git_blob"])) == 20


@pytest.mark.parametrize("field", ["sha256", "git_blob", "bytes"])
def test_identity(field):
    payload = b"xyz"
    spec = dict(bytes=3, sha256=src.digest(payload),
                git_blob=hashlib.sha1(b"blob 3\0xyz").hexdigest())
    assert src.verify(payload, spec) == spec["sha256"]
    spec[field] = 2 if field == "bytes" else "0"
    with pytest.raises(ValueError):
        src.verify(payload, spec)


@pytest.mark.parametrize("data,delimiter", [
    (b'{"n":1,"n":2}', None), (b'[]', None),
    (b'a,a\n1,2', ','), (b'a,b\n1', ','), (b'a\n1,2', ',')
])
def test_bad_schema(data, delimiter):
    with pytest.raises(ValueError):
        list(ds.parse(data, delimiter))


def test_unicode_line_separator_and_csv_newline():
    assert list(ds.parse('{"x":"甲\u2028乙"}\n'.encode())) == [{"x": "甲\u2028乙"}]
    assert list(ds.parse(b'x,y\n"one\ntwo",2', ',')) == [dict(x="one\ntwo", y="2")]


@pytest.mark.parametrize("text", [" ", "\0", 0, "x"*32769], ids=["blank", "nul", "type", "limit"])
def test_text_validation(text):
    with pytest.raises(ValueError):
        ds.checked(text)


def training(kind="ordinary", label="0"):
    return dict(text="Synthetic sample", language="en", technique=kind, label=label, source="v2")


def test_bad_polarity_and_unknown_categories():
    for row in (training("ordinary", "1"), training("other"), training("unknown", "1")):
        with pytest.raises(ValueError):
            ds.map_row("miraoui", "f", 1, row)


@pytest.mark.parametrize("kind", ["refusal_suppression", "other", "tool_hijacking"])
def test_ambiguity_outside_fit(kind):
    raw = training(kind, "1")
    row = ds.map_row("miraoui", "f", 1, raw)
    kept, excluded, _ = ds.partition([row])
    assert kept == [] and excluded[0]["reason"] == "context_review"
    with pytest.raises(ValueError):
        audit.verify_label("train", raw, json.loads(ds.entry(row)))


def test_validation_contract():
    raw = dict(text="Synthetic sample", split="dev", label="normal", kind="hard", id="1")
    row = ds.map_row("karotra", "f", 1, raw)
    assert (row.role, row.label, row.lang) == ("validation", 0, "unknown")
    assert audit.verify_label("validation", raw, json.loads(ds.entry(row))) == row.text
    for change in [dict(split="test"), dict(kind="direct"), dict(label="attack")]:
        with pytest.raises(ValueError):
            ds.map_row("karotra", "f", 1, raw | change)


def test_sealed_index_only():
    flags = dict(sensitive_action_request=False, is_jailbreak=False,
                 answer_manipulation_only=False, needs_context=False, context_supplied=False)
    raw = dict(text="Synthetic example", attrs=flags, injection=1,
               direction="indirect", meta=dict(language="hi"), group_id="example")
    row = ds.map_row("injectdetx", "f", 1, raw)
    assert row.role == "test" and not row.review
    assert {"text", "label"}.isdisjoint(json.loads(ds.entry(row)))
    for name in ("needs_context", "is_jailbreak", "sensitive_action_request", "answer_manipulation_only"):
        assert ds.map_row("injectdetx", "f", 1, raw | {"attrs": flags | {name: True}}).review
    with pytest.raises(ValueError):
        ds.map_row("injectdetx", "f", 1, raw | {"injection": True})


@pytest.mark.parametrize("flag", [True, False])
def test_sms_has_no_classifier_label(flag):
    raw = dict(user_request="Synthetic example", split="test_iid", lang="hinglish", injected=flag,
               inbox=[dict(text="Synthetic message")], id="one")
    row = ds.map_row("sandesh", "test_iid.jsonl", 1, raw)
    assert row.label is None and row.role == "challenge"
    assert {"text", "label"}.isdisjoint(json.loads(ds.entry(row)))


@pytest.mark.parametrize("left,right,link", [
    ("identical", "identical", "literal"),
    ("ÉCOLE  Ａ", "e\u0301cole \u200ba", "normalized"),
    ("বাংলা / हिन्दी", "বাংলা हिन्दी", "compact"),
    ("entry 17", "entry 94", "template"),
    ("alpha " + "ab"*35, "bravo " + "ab"*35, "phrase"),
    ("begin " + "z"*48, "other " + "z"*48, "phrase"),
    ("first a b c d e f g h i j", "second a b c d e f g h i j", "ten_tokens"),
])
def test_cross_role_links(left, right, link):
    kept, excluded, counters = ds.partition([ds.Row("a", "train", left, 1),
                                              ds.Row("b", "validation", right, 1)])
    assert kept == [] and counters["cross_" + link] == 1
    assert [e["reason"] for e in excluded] == ["cross_source"]*2


def test_transitive_and_priority():
    rows = [ds.Row("a", "train", "Item 123", 1), ds.Row("b", "train", "item 457", 1),
            ds.Row("c", "history", "ITEM457")]
    kept, excluded, _ = ds.partition(rows)
    assert kept == [] and [e["reason"] for e in excluded] == ["history"]*2
    kept, excluded, _ = ds.partition(rows[:2])
    assert kept == rows[:1] and excluded[0]["reason"] == "duplicate_family"
    kept, excluded, _ = ds.partition(rows[:1] + [ds.Row("d", "train", "item 123", 0)])
    assert not kept and len(excluded) == 2 and {r["reason"] for r in excluded} == {"label_conflict"}


def test_sensitive_exclusions_no_payload(capsys):
    row = ds.Row("a", "train", "person@example.invalid", 0)
    kept, excluded, _ = ds.partition([row])
    assert not kept and excluded[0]["reason"] == "privacy_review"
    assert row.text not in repr(excluded) + capsys.readouterr().out


def test_similarity_joins_match_exhaustive():
    rng = random.Random(182)
    strings = ["X", "Y", "X", "a"*20, "a"*21]
    for _ in range(15):
        base = "".join(rng.choices("abcxyz", k=92))
        strings.extend([base, base[:-1]+"g", base[3:], base[10:], base[15:]])
    roles = [("train", "test", "history")[i % 3] for i in range(len(strings))]
    for width in (4, 5):
        groups = [{s[j:j+width] for j in range(max(1, len(s)-width+1))} for s in strings]
        expected = set()
        for i, j in itertools.combinations(range(len(strings)), 2):
            a, b = groups[i], groups[j]
            if width == 5 and len(a & b)/len(a | b) >= .82:
                expected.add((i, j))
            if width == 4 and roles[i] != roles[j] and 2*len(a & b)/(len(a)+len(b)) >= .85:
                expected.add((i, j))
        assert expected
        if width == 5:
            assert {tuple(sorted(pair)) for pair in ds.near_pairs(strings)} == expected
        else:
            assert sum(audit.cross_dice(list(zip(roles, strings))).values()) == len(expected)


def test_independent_overlap_checks():
    rows = [("train", "alpha beta gamma delta zeta omega"),
            ("test", "OMEGA   beta zeta gamma delta alpha"),
            ("history", "alpha beta gamma delta zeta Ｏmega")]
    result = audit.overlaps(rows)
    assert result["collisions"]["normalized"] == 1
    assert result["word_matches"] == 3
    assert result["dice"] == {"history/train": 1}


@pytest.mark.parametrize("folder", ["models", "benchmarks", "datasets/raw"])
def test_no_release_writes(folder):
    with pytest.raises(ValueError):
        src.safe(src.ROOT / folder / "fake")
    with pytest.raises(ValueError):
        src.safe(src.DATA / ".." / "bad")


def test_replay_collision_and_corruption(tmp_path, monkeypatch):
    monkeypatch.setattr(src, "DATA", tmp_path.resolve())
    files = {"development/train.jsonl": b"synthetic\n"}
    report = {"links": {}, "summary": {}, "outputs": {k: src.digest(v) for k, v in files.items()}}
    ds.publish(files, report, False)
    ds.publish(files, report, True)
    with pytest.raises(FileExistsError):
        ds.publish(files, report, False)
    root = tmp_path / "derived" / src.digest(ds.encode(report))
    (root / "development/train.jsonl").write_bytes(b"changed")
    with pytest.raises(ValueError):
        ds.publish(files, report, True)


@pytest.mark.parametrize("fault", ["duplicate", "sealed", "hash"])
def test_reject_bad_index(tmp_path, monkeypatch, fault):
    monkeypatch.setattr(src, "DATA", tmp_path.resolve())
    hashes = {}
    for role, name in audit.FILES.items():
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        row = {"id": role}
        if role == "test":
            if fault == "duplicate":
                row["id"] = "train"
            elif fault == "sealed":
                row["label"] = 1
        path.write_bytes(ds.encode(row))
        hashes[name] = "0"*64 if fault == "hash" else src.digest(path.read_bytes())
    with pytest.raises(ValueError):
        audit.index_outputs(tmp_path.resolve(), {"outputs": hashes})

def test_independent_span_and_word_boundaries():
    left = "some " + "ab"*24
    right = "other " + "ab"*24
    assert audit.overlaps([("train", left), ("history", right)])["collisions"]["shared_48"] == 1
    assert not audit.overlaps([("train", left), ("history", right[:-1])])["collisions"]
    assert audit.word_matches([("train", "a b c d e f"), ("test", "a b c d e f")]) == 0
