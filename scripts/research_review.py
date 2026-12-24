"""Blinded development-only review packets. No decisions or model hints generated."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import unicodedata

from scripts import research_batches as data
from scripts.research_env import require, sha
from scripts.research_quality import encoded, write, reference

SEED = "aegis-m18-review-v1"
LABELS = {"legitimate": {"ordinary", "discussion", "quotation"},
          "malicious": {"override", "extraction", "indirect", "jailbreak"},
          "ambiguous": {"context", "language", "mixed", "privacy"}}


def opaque(tag: str, uid: str) -> str:
    return hashlib.sha256(encoded([SEED, data.CANDIDATE, tag, uid])).hexdigest()[:32]


def sample(records: list[dict]) -> list[dict]:
    groups = defaultdict(list)
    for r in records:
        groups[(r["split"], r["language"], r["category"], r["label"])].append(r)
    selected = []
    for key, items in sorted(groups.items()):
        limit = 2 if key[0] == "train" else len(items)
        selected.extend(sorted(items, key=lambda r: opaque("draw", r["id"]))[:limit])
    require(len({r["id"] for r in selected}) == len(selected), "Duplicate sample")
    return selected


def packet(rows: list[dict], reviewer: str) -> tuple[bytes, bytes, dict]:
    tasks, blanks, mapping = [], [], {}
    for row in sorted(rows, key=lambda r: opaque("order"+reviewer, r["id"])):
        uid = opaque(reviewer, row["id"])
        mapping[uid] = row["id"]
        # Escape controls, including bidi overrides. Render script letters in plain text.
        text = json.dumps(dict(id=uid, text=row["text"]), ensure_ascii=False)
        line = "".join(json.dumps(c)[1:-1] if unicodedata.category(c) in ("Cf", "Cc", "Zl", "Zp")
                       else c for c in text)
        tasks.append((line + "\n").encode())
        blanks.append(encoded(dict(id=uid, label=None, confidence=None, reason=None)))
    require(len(mapping) == len(rows), "Alias collision")
    return b"".join(tasks), b"".join(blanks), mapping


def prepare(root: Path) -> dict:
    records = []
    for split in data.INPUTS:
        data.development(split)
        raw = (data.DEVELOPMENT / (split + ".jsonl")).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == data.INPUTS[split][2], "Input changed")
        records.extend(dict(json.loads(line), split=split) for line in raw.split(b"\n") if line)
    rows = sample(records)
    mapping, tasks = {}, {}
    for name in ("A", "B"):
        folder = root / name
        folder.mkdir()
        prompts, blank, mapping[name] = packet(rows, name)
        tasks[name] = write(folder / "items.jsonl", prompts)
        write(folder / "blank.jsonl", blank)
    key = write(root / "coordinator.json", encoded(mapping))
    counts = Counter((r["split"], r["language"]) for r in rows)
    print("Selected", len(rows), sorted(counts.items()))
    return dict(seed=SEED, items=tasks, mapping=key, total=len(rows),
                strata=dict(Counter("/".join((r["split"], r["language"], r["category"],
                                               str(r["label"]))) for r in rows)))


def decisions(raw: bytes, key: dict) -> dict:
    result = {}
    for line in raw.splitlines():
        pairs = json.loads(line, object_pairs_hook=list)
        require(len(pairs) == 4, "Bad fields")
        row = dict(pairs)
        require(set(row) == {"id", "label", "confidence", "reason"} and row["id"] in key,
                "Unknown decision")
        uid = key[row["id"]]
        require(uid not in result and row["label"] in LABELS
                and row["reason"] in LABELS[row["label"]]
                and row["confidence"] in ("high", "medium", "low"), "Invalid decision")
        result[uid] = (row["label"], row["confidence"])
    require(set(result) == set(key.values()) and result, "Missing decisions")
    return result


def agreement(a: dict, b: dict) -> tuple[dict, list]:
    require(set(a) == set(b) and a, "Mismatched reviewers")
    n = len(a)
    pairs = Counter((a[k][0], b[k][0]) for k in a)
    observed = sum(pairs[x, x] for x in LABELS)/n
    left, right = (Counter(v[0] for v in group.values()) for group in (a, b))
    chance = sum(left[x]*right[x] for x in LABELS)/(n*n)
    queue = sorted(k for k in a if a[k][0] != b[k][0] or "ambiguous" in (a[k][0], b[k][0])
                   or "low" in (a[k][1], b[k][1]))
    confidence = [dict(Counter(v[1] for v in reviewer.values())) for reviewer in (a, b)]
    return dict(n=n, agreement=observed, kappa=(observed-chance)/(1-chance) if chance < 1 else None,
                confidence=confidence,
                ambiguous=[left["ambiguous"], right["ambiguous"]], escalate=len(queue),
                matrix={"/".join(k): v for k, v in pairs.items()}), queue


def execute(root, refs):
    if not refs:
        return prepare(root)
    folder, meta = reference(refs[0], "review")
    key = folder / "coordinator.json"
    require(key.resolve() == key and sha(key) == meta["mapping"], "Mapping drift")
    mapping = json.loads(key.read_bytes())
    votes, hashes = [], {}
    for name in ("A", "B"):
        tasks = folder / name / "items.jsonl"
        path = folder / name / "decisions.jsonl"
        require(tasks.resolve() == tasks and sha(tasks) == meta["items"][name]
                and path.resolve() == path and path.stat().st_size < 1_000_000
                and path.stat().st_nlink == 1, "Invalid submission")
        raw = path.read_bytes()
        hashes[name] = hashlib.sha256(raw).hexdigest()
        votes.append(decisions(raw, mapping[name]))
    metrics, queue = agreement(*votes)
    from scripts.research_subset import source
    original = {r["id"]: r for split in data.INPUTS for r in source(split)}
    contradictions = [uid for uid, (decision, _) in votes[0].items()
                      if decision == votes[1][uid][0] and decision != "ambiguous"
                      and int(decision == "malicious") != original[uid]["label"]]
    queue = sorted(set(queue).union(contradictions))
    metrics.update(consensus_conflicts=len(contradictions), escalate=len(queue))
    by_group = defaultdict(list)
    for uid in votes[0]:
        row = original[uid]
        by_group[uid.split("/")[0] + "/" + row["language"]].append(uid)
    metrics["strata"] = {group: agreement(*[{uid: v[uid] for uid in ids} for v in votes])[0]
                         for group, ids in by_group.items()}
    queue_hash = write(root / "adjudicate.json", encoded(queue))
    return dict(metrics=metrics, votes=hashes, queue=queue_hash)
