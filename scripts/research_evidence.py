"""Join pinned, development-only quality evidence. No sealed datasets or owner votes."""
from collections import Counter, defaultdict
import json

from scripts import research_dataset as data, research_expansion as expansion, research_lifecycle as life
from scripts import research_quality as q, research_run as run, research_triage as triage
from scripts.research_env import require
from scripts.research_sampling import Record, length_band, validate

TRIAGE = ("triage-20261225T120909Z-40625ec86320:"
          "05c70df1af40115454269b081f33774c5b6bbec5fcfa597cd7ee0d42e04ee880")


def artifact(folder, name: str, sha: str):
    file = folder/(name+".json")
    run.checked(file, sha)
    return json.loads(file.read_bytes())


def original_flags(labels: dict[str, int]) -> tuple[dict, dict]:
    folder, info = q.reference(triage.SCREEN, "overlap")
    screen = artifact(folder, "review", info["review"])
    folder, meta = q.reference(TRIAGE, "triage")
    require(meta["screen"] == triage.SCREEN, "Wrong screen")
    queue = artifact(folder, "queue", meta["queue"])
    sample = set(screen["sample"]).intersection(labels)
    cross = {tuple(sorted(p["ids"])) for p in screen["cross_role"] if set(p["ids"]) <= sample}
    conflicts = {tuple(sorted(p["ids"])) for p in screen["disagreement"] if set(p["ids"]) <= sample}
    totals = meta["totals"]
    require([len(sample), len(cross), len(conflicts), len(cross & conflicts)]
            == [totals[k] for k in ("sample", "cross", "disagreement", "both")]
            and all(labels[a] != labels[b] for a, b in conflicts), "Incomplete screen")
    flags = defaultdict(set)
    for pairs, flag in ((cross, "cross"), (conflicts, "conflict"), (cross & conflicts, "cross_conflict")):
        for pair in pairs:
            for uid in pair:
                flags[uid].add(flag)
    clipped = {i for pair in queue["cross"] + queue["within"] for i in pair["clipped"]}
    clipped.update(r["id"] for r in queue["tails"])
    require(clipped <= sample and len(clipped) <= totals["clipped"], "Inconsistent clipping evidence")
    for uid in clipped:
        flags[uid].add("clipped")
    return flags, dict(**totals, identifiable_clipped=len(clipped))


def population() -> tuple[list[Record], dict]:
    from scripts.owner_review import EXPANSION
    cfg = life.plan()
    train, valid = life.verify_membership(cfg)
    ref = cfg["candidate"]["overlay"]
    folder, meta = q.reference(ref, "subset")
    groups = artifact(folder, "groups", meta["groups"])
    included = {r["id"] for r in train+valid}
    old = [(source, r) for source, split in (("miraoui", "train"), ("karotra", "validation"))
           for r in life.subset.source(split)]
    labels = {r["id"]: r["label"] for _, r in old}
    require(set(labels)-included == set(groups).intersection(labels), "Incomplete holds")
    flags, prior = original_flags(labels)
    rows = []
    for source, row in old:
        uid = row["id"]
        if uid not in included:
            flags[uid].add("held")
        if length_band(row["text"]) == "long":
            flags[uid].add("long")
        rows.append(Record(uid, source, row["language"], row["label"], groups.get(uid, row["family"]),
                           row["text"], uid in included, tuple(sorted(flags[uid]))))

    folder, meta = q.reference(EXPANSION, "expansion")
    membership = artifact(folder, "membership", meta["membership"])
    queue = artifact(folder, "queue", meta["review"])
    leads = artifact(folder, "leads", meta["leads"])
    exclusions = artifact(folder, "exclusions", meta["exclusions"])
    new = {r.uid: r for r in expansion.inputs() if r.language == "en"}
    require(set(new) == {r["id"] for r in queue} and len(queue) == len(new) == 126
            and membership["original"] == ref and membership["pages"] == list(expansion.PAGES)
            and membership["revision"] == expansion.REV, "Expansion mismatch")
    added = [r["id"] for r in queue if not r["holds"]]
    require(membership["ids"] == [r["id"] for r in valid]+sorted(added)
            and len(leads) == meta["totals"]["semantic"], "Membership or evidence drift")
    sizes = Counter(r["review_group"] for r in queue if r["review_group"])
    require(len(sizes) == meta["totals"]["review_groups"], "Incomplete groups")
    for entry in queue:
        r = new[entry["id"]]
        group = entry["review_group"]
        tags = set(entry["holds"])
        require(bool(group) == (r.uid in added) and entry["holds"] == exclusions.get(r.uid, []),
                "Unresolved membership")
        if not group:
            tags.add("held")
        if length_band(r.text) == "long":
            tags.add("long")
        if entry["semantic"]:
            tags.add("semantic")
        if sizes[group] > 1:
            tags.add("repeated_group")
        rows.append(Record(r.uid, "deniz", r.language, r.label, group or entry["family"],
                           r.text, bool(group), tuple(sorted(tags))))
    validate(rows)
    require(len(rows) == 4947 and len(included)+len(added) == 4526, "Incomplete population")
    # A damaged or incomplete source never receives a partial quality report.
    missing = (set(labels) | set(new)) - {r.uid for r in rows}
    invalid = sum(not r.text.strip() or chr(0) in r.text or len(r.text) > 32768 for r in rows)
    require(not missing and not invalid, "Missing or invalid inputs")
    normalized = {data.normalized(r.text) for r in rows}
    return rows, dict(m18=prior, expansion=meta["totals"], missing=len(missing), invalid=invalid,
                      duplicate_text_excess=len(rows)-len({r.text for r in rows}),
                      normalized_excess=len(rows)-len(normalized),
                      compact_excess=len(rows)-len({data.compact(s) for s in normalized}))
