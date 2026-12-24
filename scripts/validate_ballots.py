"""Owner-only offline receipt validation. Never write to the original review packet."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import research_quality as q, research_review as review
from scripts.research_env import require, check_workspace, sha

REF = "review-20261224T170805Z-d90abae946c2:9c11ec2250a2f67c45add504ef49b6ba5893f9b50f86bcbbdec6fee106c42c7e"


def originals():
    folder, info = q.reference(REF, "review")
    file = folder / "coordinator.json"
    require(file.resolve() == file and sha(file) == info["mapping"], "Coordinator mismatch")
    mappings = json.loads(file.read_bytes())
    for name in ("A", "B"):
        tasks = folder / name / "items.jsonl"
        blank = folder / name / "blank.jsonl"
        require(tasks.resolve() == tasks and blank.resolve() == blank and sha(tasks) == info["items"][name],
                "Review packet mismatch")
        ids = [json.loads(line)["id"] for line in tasks.read_bytes().splitlines()]
        expected = b"".join(q.encoded(dict(id=i, label=None, reason=None, confidence=None)) for i in ids)
        require(blank.read_bytes() == expected and set(ids) == set(mappings[name])
                and len(ids) == len(set(ids)) == info["total"], "Blank mismatch")
    require(set(mappings["A"]).isdisjoint(mappings["B"])
            and set(mappings["A"].values()) == set(mappings["B"].values()), "Assignment mismatch")
    return mappings


def receipt(path, mapping):
    require(path.resolve() == path and path.stat().st_nlink == 1
            and path.stat().st_size < 1_000_000, "Submission path")
    raw = path.read_bytes()
    return review.decisions(raw, mapping), hashlib.sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["verify", "A", "B", "compare"])
    action = parser.parse_args().action
    mapping = originals()
    if action == "verify":
        print("Verified separate A and B packets", len(mapping["A"]))
        return
    votes, hashes = {}, {}
    for name in ("A", "B") if action == "compare" else (action,):
        path = q.RUNS.parent / "receipts" / REF.split(":")[0] / (name+".jsonl")
        votes[name], hashes[name] = receipt(path, mapping[name])
        print("Valid submission", name, len(votes[name]), hashes[name])
    if action != "compare":
        return
    check_workspace()
    metrics, queue = review.agreement(votes["A"], votes["B"])
    from scripts.research_subset import source
    labels = {r["id"]: r["label"] for k in ("train", "validation") for r in source(k)}
    clashes = {i for i, (v, _) in votes["A"].items() if v == votes["B"][i][0]
               and v != "ambiguous" and int(v == "malicious") != labels[i]}
    queue = sorted(set(queue) | clashes)
    metrics.update(escalate=len(queue), consensus_conflicts=len(clashes))
    root = q.create("agreement")
    digest = q.write(root/"adjudicate.json", q.encoded(queue))
    report = dict(candidate=q.CANDIDATE, action="agreement", source=REF,
                  result=dict(metrics=metrics, votes=hashes, queue=digest))
    identity = q.write(root/"manifest.json", q.encoded(report))
    q.write(root/"COMPLETE", (identity+"\n").encode())
    print("Coordinator report", root.name, identity)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit("Receipt validation stopped: " + type(exc).__name__) from None
