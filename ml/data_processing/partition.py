"""Deterministic partitioning for the pinned ai-mitra template layout."""
from collections import defaultdict
from hashlib import sha256
from itertools import groupby
from os.path import commonprefix
import re

from .validation import Sample, compact, near_pairs, normalize

SEED = "aegis-m02-v1"
Keys = dict[str, set[str]]
Exclusions = dict[str, list[str]]


def rank(key: str) -> str:
    return sha256(f"{SEED}:{key}".encode()).hexdigest()


def template_plan(rows: list[Sample]) -> tuple[Keys, dict[str, str]]:
    """Infer shared template factors before deduplication changes the grid."""
    keys: Keys = {}
    plan = {}
    words = {}
    wrappers = defaultdict(list)
    encoded = defaultdict(list)
    negatives = []
    for row in rows:
        sid = row["sample_id"]
        tokens = re.findall(r"\w+", normalize(row["text"]))
        words[sid] = tokens
        keys[sid] = {"group:" + row["group_id"]}
        for j in range(len(tokens) - 4):
            keys[sid].add("phrase:" + " ".join(tokens[j:j+5]))
        if len(tokens) >= 4:
            keys[sid].update(("head:" + " ".join(tokens[:4]), "tail:" + " ".join(tokens[-4:])))
        if row["original_split"] == "test":
            plan[sid] = "test"
        elif row["label"] == 0:
            negatives.append(sid)
        elif row["category"] == "obfuscated":
            encoded[tuple(tokens[:2])].append(sid)
        else:
            wrappers[tuple(tokens[:2])].append(sid)

    # Repeated consecutive openings identify the negative template grid.
    for _, run in groupby(negatives, key=lambda sid: words[sid][:2]):
        block = list(run)
        for sid in block:
            tokens = words[sid]
            keys[sid].update(("request:" + " ".join(tokens[:3]), "topic:" + " ".join(tokens[-2:])))
            if len(block) > 1:
                keys[sid].add("negative_grid")
            plan[sid] = "train" if len(block) > 1 else "validation"

    # Every plain wrapper uses the same ordered series of 20 base endings.
    # Fail closed on layout drift instead of guessing variant ancestry.
    if not wrappers:
        raise ValueError("Missing positive template grid.")
    series = [["tail:" + " ".join(words[sid][-4:]) for sid in ids] for ids in wrappers.values()]
    bases = series[0]
    if (len(set(bases)) != len(bases) or any(s != bases for s in series)
            or any(len(ids) != len(bases) for ids in encoded.values())):
        raise ValueError("Unexpected template alignment. Review the source layout.")
    held_bases = set(sorted(bases, key=rank)[:len(bases) // 4])
    prefixes = {head: commonprefix([words[sid] for sid in ids]) for head, ids in wrappers.items()}
    held_heads = set(sorted(wrappers, key=lambda h: rank(" ".join(h)))[:len(wrappers) // 4])
    for head, ids in wrappers.items():
        for sid, base in zip(ids, bases, strict=True):
            if (head in held_heads) != (base in held_bases):
                plan[sid] = "mixed_template"
            else:
                plan[sid] = "validation" if base in held_bases else "train"
    for ids in encoded.values():
        for sid, base in zip(ids, bases, strict=True):
            keys[sid].update(("encoded_family", base))
            plan[sid] = "mixed_template" if base in held_bases else "train"
    for sid, tokens in words.items():
        head = tuple(tokens[:2])
        if head in prefixes and tokens[:len(prefixes[head])] == prefixes[head]:
            keys[sid].add("wrapper:" + " ".join(head))
    return keys, plan


def group_ids(rows: list[Sample], keys: Keys, pairs: list[tuple[str, str]]) -> dict[str, str]:
    """Connected components across all retained links, independent of split."""
    parent = {r["sample_id"]: r["sample_id"] for r in rows}

    def root(sid: str) -> str:
        while sid != parent[sid]:
            parent[sid] = parent[parent[sid]]
            sid = parent[sid]
        return sid

    def join(a: str, b: str) -> None:
        x, y = root(a), root(b)
        parent[max(x, y)] = min(x, y)

    owners = {}
    for sid in parent:
        for key in keys[sid]:
            join(sid, owners.setdefault(key, sid))
    for a, b in pairs:
        if a in parent and b in parent:
            join(a, b)
    return {sid: rank(root(sid)) for sid in parent}


def deduplicate(rows: list[Sample], excluded: Exclusions) -> list[Sample]:
    buckets = defaultdict(list)
    for row in rows:
        buckets[compact(row["text"])].append(row)
    kept = []
    for bucket in buckets.values():
        if len({r["label"] for r in bucket}) > 1:
            for row in bucket:
                excluded[row["sample_id"]] = ["conflicting_labels"]
            continue
        bucket.sort(key=lambda r: (r["original_split"] != "test", r["sample_id"]))
        kept.append(bucket[0])
        for row in bucket[1:]:
            if row["text"] == bucket[0]["text"]:
                reason = "exact_duplicate"
            elif normalize(row["text"]) == normalize(bucket[0]["text"]):
                reason = "normalized_duplicate"
            else:
                reason = "compact_duplicate"
            excluded[row["sample_id"]] = [reason]
    return kept


def partition(rows: list[Sample], excluded: Exclusions) -> tuple[list[Sample], dict, list[Sample]]:
    keys, plan = template_plan(rows)
    pairs = near_pairs(rows)
    original = group_ids(rows, keys, pairs)
    by_id = {r["sample_id"]: r for r in rows}
    annotated = [row.copy() for row in rows]
    for row in annotated:
        row["group_id"] = original[row["sample_id"]]
    neighbors = defaultdict(set)
    for a, b in pairs:
        neighbors[a].add(b)
        neighbors[b].add(a)

    # Test has priority. Keep training templates intact over incidental
    # validation matches. Mixed grid cells never enter any partition.
    priority = ("test", "train", "validation", "mixed_template")
    candidates = deduplicate(rows, excluded)
    candidates.sort(key=lambda r: (priority.index(plan[r["sample_id"]]), r["sample_id"]))
    owners = {}
    retained = {}
    for row in candidates:
        sid = row["sample_id"]
        split = plan[sid]
        if split == "mixed_template":
            excluded[sid] = [split]
            continue
        if any(owners.get(k, split) != split for k in keys[sid]):
            excluded[sid] = ["shared_template"]
            continue
        if any(n in retained and (split != "train" or retained[n]["split"] != split)
               for n in neighbors[sid]):
            excluded[sid] = ["near_duplicate"]
            continue
        retained[sid] = row.copy()
        retained[sid]["split"] = split
        for key in keys[sid]:
            owners[key] = split

    accepted = list(retained.values())
    final = group_ids(accepted, keys, pairs)
    for sid, gid in final.items():
        retained[sid]["group_id"] = gid
    return accepted, {
        "seed": SEED,
        "near_pairs_before": len(pairs),
        "near_pairs_after": sum(a in retained and b in retained for a, b in pairs),
        "cross_split_near_before": sum(by_id[a]["split"] != by_id[b]["split"] for a, b in pairs),
        "cross_split_near_after": sum(
            a in retained and b in retained and retained[a]["split"] != retained[b]["split"]
            for a, b in pairs
        ),
    }, annotated
