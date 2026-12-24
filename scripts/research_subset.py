"""Versioned development-only membership overlay. Never relabel, move or rewrite inputs."""
from collections import Counter
import hashlib
import json

from scripts import research_batches as data
from scripts.research_env import require
from scripts.research_quality import encoded, reference, write


def components(review):
    parent = {}

    def root(i):
        parent.setdefault(i, i)
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    edges = [item["ids"] for item in review["cross_role"] + review["disagreement"]]
    edges.extend(item["ids"] for item in review["phrases"] if item["kind"] == "multiple_concepts")
    seeds = {i for edge in edges for i in edge}
    for ids in edges + review["anchor_groups"]:
        for i in ids:
            a, b = root(ids[0]), root(i)
            parent[max(a, b)] = min(a, b)
    blocked = {root(i) for i in seeds}
    # Anchor-only components crossing publisher boundaries also stay out.
    owners = {}
    for i in parent:
        group = root(i)
        source = i.split("/")[0].split(":")[0]
        if owners.setdefault(group, source) != source:
            blocked.add(group)
    return {i: root(i) for i in parent if root(i) in blocked}


def source(split):
    require(split in data.INPUTS, "Development only")
    prefix, count, expected = data.INPUTS[split]
    path = data.DEVELOPMENT / (split + ".jsonl")
    require(path.resolve() == path and path.stat().st_nlink == 1, "Bad input path")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == expected, "Input mismatch")
    rows = [json.loads(line) for line in raw.split(b"\n") if line]
    require(len(rows) == count == len({r["id"] for r in rows}) and
            all(r["id"].startswith(prefix) and type(r["label"]) is int
                and r["label"] in (0, 1) for r in rows), "Development IDs")
    return rows


def population(ref, split):
    require(split in data.INPUTS, "Development only")
    folder, meta = reference(ref, "subset")
    file = folder / (split + ".json")
    require(file.resolve() == file and file.stat().st_size < 1_000_000, "Bad membership path")
    raw = file.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == meta[split]["sha256"], "Membership drift")
    ids = json.loads(raw)
    keep = set(ids)
    rows = [r for r in source(split) if r["id"] in keep]
    require([r["id"] for r in rows] == ids and {r["label"] for r in rows} == {0, 1},
            "Missing rows or class")
    return rows


def execute(root, refs):
    folder, info = reference(refs[0], "overlap")
    file = folder / "review.json"
    require(file.resolve() == file and file.stat().st_size <= 8_000_000, "Bad audit path")
    raw = file.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == info["review"], "Audit digest")
    held = components(json.loads(raw))
    result = {"policy": "diagnostic-v1", "components": len(set(held.values())),
              "groups": write(root / "groups.json", encoded(held))}
    for split in data.INPUTS:
        rows = source(split)
        keep = [r for r in rows if r["id"] not in held]
        require({r["label"] for r in keep} == {0, 1}, "Insufficient coverage")
        result[split] = dict(n=len(keep), held=len(rows)-len(keep),
                             labels=dict(Counter(r["label"] for r in keep)),
                             language=dict(Counter(r["language"] for r in keep)),
                             sha256=write(root / (split+".json"), encoded([r["id"] for r in keep])))
    print(result)
    return result
