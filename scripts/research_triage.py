"""Coordinator-only development leads from the pinned M18 screen."""
import json

from scripts import research_checkpoint as model, research_subset as subset
from scripts.research_env import require
from scripts.research_quality import encoded, reference, write
from scripts.research_run import checked

SCREEN = ("overlap-20261224T171126Z-09d32c8e0820:"
          "cbb0a79ea629589c3ac238ea6ab88e44bca2acacba8b88e30a527314ca516eb9")


def prioritize(review: dict, lengths: dict[str, int]) -> tuple[dict, dict]:
    clipped = {uid for uid, n in lengths.items() if n > 96}

    def pairs(key):
        return {tuple(sorted(p["ids"])): p["score"] for p in review[key]
                if all(i in lengths for i in p["ids"])}

    cross, conflict = pairs("cross_role"), pairs("disagreement")
    scores = cross | conflict

    def rank(ids):
        return (ids not in conflict, -len(clipped.intersection(ids)), -scores[ids], ids)

    def take(pool):
        return [dict(ids=ids, score=scores[ids], disagreement=ids in conflict,
                     clipped=sorted(clipped.intersection(ids)))
                for ids in sorted(pool, key=rank)[:16]]

    queue = dict(cross=take(cross), within=take(conflict.keys() - cross.keys()))
    covered = {uid for group in queue.values() for pair in group for uid in pair["ids"]}
    queue["tails"] = [dict(id=i, tokens=lengths[i]) for i in
                      sorted(clipped-covered, key=lambda i: (-lengths[i], i))[:16]]
    return queue, dict(sample=len(lengths), cross=len(cross), disagreement=len(conflict),
                       both=len(cross.keys() & conflict.keys()), clipped=len(clipped),
                       selected={k: len(v) for k, v in queue.items()})


def execute(root, refs):
    from transformers import AutoTokenizer
    require(not refs, "Fixed screen only")
    folder, info = reference(SCREEN, "overlap")
    file = folder / "review.json"
    checked(file, info["review"])
    review = json.loads(file.read_bytes())
    model.verify()
    tok = AutoTokenizer.from_pretrained(str(model.MODEL), local_files_only=True, trust_remote_code=False)
    sample = set(review["sample"])
    lengths = {row["id"]: len(tok.encode(row["text"], truncation=False))
               for split in ("train", "validation") for row in subset.source(split)
               if row["id"] in sample}
    queue, totals = prioritize(review, lengths)
    print(totals)
    return dict(screen=SCREEN, totals=totals, queue=write(root / "queue.json", encoded(queue)))
