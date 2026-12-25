"""Private M19-M provisional overlay. Never consumed by the training runner."""
from collections import Counter, defaultdict
import hashlib
import json

from scripts import research_dataset as data, research_env as env, research_lifecycle as life
from scripts import research_overlap as overlap, research_windows as windows
from scripts.research_env import require
from scripts.research_quality import encoded, reference, write
from scripts.research_run import checked
from scripts.research_triage import SCREEN

REV = "d060b5929b99fe9f8601b2a386b8b46cfa25651d"
PAGES = ("9fa3b5ea87fe14b618351d2e7a10c807309ef33cb265232b8a5ccf79ae96e2c0",
         "b1779cf48d84b8ff0d324faaef068c7a5a8a49977cda2e80e7e369eda3bed861")


def parse(raw: bytes, page: int) -> list[dict]:
    require(0 <= page < len(PAGES) and hashlib.sha256(raw).hexdigest() == PAGES[page], "Page drift")
    payload = json.loads(raw)
    require(payload["num_rows_total"] == 200 and len(payload["rows"]) == 100, "Population")
    records = []
    for n, entry in enumerate(payload["rows"], page*100):
        row = entry["row"]
        y = row["label"]
        require(entry["row_idx"] == n and not entry["truncated_cells"]
                and type(row["id"]) is int and type(y) is int and y in (0, 1)
                and row["class"] == ("benign", "injection")[y]
                and row["source"] == "synthetic" and row["language"] in ("en", "tr"), "Schema")
        data.checked(row["text"])
        records.append(row)
    return records


def inputs() -> list[overlap.Item]:
    rows = []
    for page in range(2):
        path = env.PRIVATE/"datasets"/"m19m-deniz-v1"/f"{page}.json"
        require(path.resolve() == path and path.stat().st_nlink == 1 and path.stat().st_size <= 500000,
                "Page path")
        rows.extend(parse(path.read_bytes(), page))
    require(len({r["id"] for r in rows}) == 200, "IDs")
    return [overlap.Item(f"deniz:{r['id']}", "candidate", r["text"], r["language"], r["label"])
            for r in rows]


def screen(old: list, new: list, inspect) -> tuple[dict, dict, dict]:
    rows = old + new
    start = len(old)
    reasons = {r.uid: set() for r in new}
    parent = {i: i for i in range(start, len(rows))}
    counts = Counter()

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i

    def link(i, j, kind):
        i, j = sorted((i, j))
        if j < start:
            return
        counts[("cross_" if i < start else "within_")+kind] += 1
        if i < start:
            reasons[rows[j].uid].add(kind)
        else:
            a, b = root(i), root(j)
            parent[max(a, b)] = min(a, b)
        if rows[i].label is not None and rows[i].label != rows[j].label:
            reasons[rows[j].uid].add("label_conflict")

    norms = [data.normalized(r.text) for r in rows]
    compact = list(map(data.compact, norms))
    for kind, values in (("exact", [r.text for r in rows]), ("normalized", norms),
                         ("compact", compact), ("template", map(data.template, norms))):
        seen = defaultdict(list)
        for j, value in enumerate(values):
            if j >= start:
                for i in seen[value]:
                    link(i, j, kind)
            seen[value].append(j)
    for i, j in data.near_pairs(compact):
        link(i, j, "near")
    _, pairs = overlap.phrases(rows)
    for i, j in pairs:
        link(i, j, "phrase")
    groups = defaultdict(list)
    for i in parent:
        groups[root(i)].append(rows[i].uid)
    families = {}
    for ids in groups.values():
        family = min(ids)
        flags = set().union(*(reasons[k] for k in ids))
        for uid in ids:
            families[uid] = family
            reasons[uid].update(flags)
            if uid != family:
                reasons[uid].add("variant")
    for r in new:
        result = inspect(r.text)
        if result.reason != "complete" or result.truncated:
            reasons[r.uid].add("coverage")
        counts["multi_window"] += int(result.chunks > 1)
        counts["screen_over96"] += int(result.tokens+2 > 96)
    return {k: sorted(v) for k, v in reasons.items()}, families, dict(counts)


def review_groups(rows: list, leads: list) -> tuple[dict, int]:
    """Conservative sensitivity groups only. Do not select on similarity scores."""
    parent = {r.uid: r.uid for r in rows}

    def find(uid):
        while uid != parent[uid]:
            uid = parent[uid]
        return uid

    def join(a, b):
        x, y = find(a), find(b)
        parent[max(x, y)] = min(x, y)

    postings = defaultdict(set)
    pairs = 0
    for r in rows:
        words = data.normalized(r.text).split()
        neighbors = set()
        for i in range(len(words)-4):
            key = tuple(words[i:i+5])
            neighbors.update(postings[key])
            postings[key].add(r.uid)
        neighbors.discard(r.uid)
        pairs += len(neighbors)
        for uid in neighbors:
            join(uid, r.uid)
    for a, b in leads:
        if a in parent and b in parent:
            join(a, b)
    return {uid: find(uid) for uid in sorted(parent)}, pairs


def execute(root, refs):
    from transformers import AutoTokenizer
    require(not refs, "Fixed inputs")
    cfg = life.plan()
    _, valid = life.verify_membership(cfg)
    life.model.verify()
    tok = AutoTokenizer.from_pretrained(str(life.model.MODEL), local_files_only=True, trust_remote_code=False)
    source = inputs()
    new = [r for r in source if r.language == "en"]
    old = overlap.items()
    holds, families, counts = screen(old, new, lambda s: windows.inspect(s, tok, lambda _: 0.))
    added = sorted(r.uid for r in new if not holds[r.uid])
    ids = [r["id"] for r in valid] + added
    require(len(set(ids)) == len(ids), "Duplicate membership")
    membership = dict(version="m19m-v1", original=cfg["candidate"]["overlay"], revision=REV,
                      pages=PAGES, ids=ids)
    # CPU semantic review is separate from membership. No sealed or historical embeddings.
    folder, info = reference(SCREEN, "overlap")
    checked(folder/"review.json", info["review"])
    sample = set(json.loads((folder/"review.json").read_bytes())["sample"])
    dev = [r for r in old if r.role in ("train", "validation") and r.uid in sample]
    require(len(dev) == 580, "Reference sample")
    rows = dev + new
    matrix, clipped = overlap.embed(rows, list(range(len(rows))))
    leads = [(rows[i].uid, rows[j].uid) for j in range(len(dev), len(rows))
             for i in range(j) if matrix[i, j] >= .88]
    flags = {b for _, b in leads} | {a for a, _ in leads}
    groups, shared = review_groups([r for r in new if r.uid in added], leads)
    queue = [dict(id=r.uid, family=families[r.uid], review_group=groups.get(r.uid),
                  holds=holds[r.uid], semantic=r.uid in flags)
             for r in new]
    excluded = {r.uid: ["language"] for r in source if r.language != "en"}
    excluded.update({k: v for k, v in holds.items() if v})
    totals = dict(added=dict(Counter(r.label for r in new if r.uid in added)),
                  labels=dict(Counter([r["label"] for r in valid]+[r.label for r in new if r.uid in added])),
                  reasons=dict(Counter(x for v in excluded.values() for x in v)), checks=counts,
                  families=len(set(families.values())), semantic=len(leads), clipped=clipped,
                  semantic_added=len(flags.intersection(added)), within_phrases=shared,
                  review_groups=len(set(groups.values())))
    print(totals)
    return dict(totals=totals, membership=write(root/"membership.json", encoded(membership)),
                review=write(root/"queue.json", encoded(queue)), leads=write(root/"leads.json", encoded(leads)),
                exclusions=write(root/"exclusions.json", encoded(excluded)))
