"""M19-N3 read-only review designs and aggregate reports. No decisions or model calls."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import random
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import research_quality as q
from scripts.research_env import require
from scripts.research_gpu import deny_remote

SEED = 1729
BUDGETS = (30, 50, 100)
DESIGNS = ("probability", "diagnostic")
PRESETS = {f"{design}{n}": (design, n) for design in DESIGNS for n in BUDGETS}


def length_band(text: str) -> str:
    return "short" if len(text) < 128 else "medium" if len(text) < 256 else "long"


@dataclass(frozen=True)
class Record:
    uid: str
    source: str
    language: str
    label: int
    family: str
    text: str = field(repr=False)
    included: bool = True
    flags: tuple[str, ...] = ()

    @property
    def band(self) -> str:
        return length_band(self.text)

    @property
    def stratum(self) -> tuple:
        return self.label, self.source, self.language


def validate(rows: list[Record]) -> None:
    require(rows and len({r.uid for r in rows}) == len(rows), "Missing or duplicate IDs")
    for r in rows:
        require(type(r.label) is int and r.label in (0, 1) and type(r.included) is bool
                and all(isinstance(v, str) and v.strip() for v in
                        (r.uid, r.source, r.language, r.family, r.text)), "Incomplete record")


def families(rows: list[Record]) -> dict:
    validate(rows)
    groups = defaultdict(list)
    for r in rows:
        groups[r.family].append(r)
    support = Counter()
    for group in groups.values():
        labels = {r.label for r in group}
        support[str(group[0].label) if len(labels) == 1 else "mixed"] += 1
    concentration = Counter()
    for g in groups.values():
        if len({r.label for r in g}) == 1:
            concentration[f"{g[0].label}/{len(g)}"] += 1
    return dict(rows=len(rows), groups=len(groups), labels=dict(support), label_size=dict(concentration),
                sizes=dict(Counter(map(len, groups.values()))),
                largest=max(map(len, groups.values())),
                cross_source=sum(len({r.source for r in g}) > 1 for g in groups.values()))


def rank(*values) -> str:
    return hashlib.sha256(q.encoded(values)).hexdigest()


def probability(rows: list[Record], budget: int, seed: int) -> list[Record]:
    # Start with one per stratum, then balance class, source within class and language.
    strata = defaultdict(list)
    for r in rows:
        if r.included:
            strata[r.stratum].append(r)
    require(len(strata) <= budget <= sum(map(len, strata.values())), "Infeasible coverage budget")
    quota = Counter({key: 1 for key in strata})
    labels = Counter(key[0] for key in strata)
    sources = Counter(key[:2] for key in strata)
    for _ in range(budget-len(strata)):
        key = min((k for k in strata if quota[k] < len(strata[k])),
                  key=lambda k: (labels[k[0]], sources[k[:2]], quota[k], k))
        quota[key] += 1
        labels[key[0]] += 1
        sources[key[:2]] += 1
    sample = []
    for key in sorted(strata):
        group = sorted(strata[key], key=lambda r: (r.band, r.family, r.uid))
        n, size = quota[key], len(group)
        # Each of the size possible starts selects n distinct positions, each with probability n/size.
        offset = random.Random(rank("systematic-v1", seed, key)).randrange(size)
        sample.extend(group[(offset+j*size)//n] for j in range(n))
    return sample


def diagnostic(rows: list[Record], budget: int, seed: int) -> list[Record]:
    # Each item has one primary queue. Alternate queues and spread work across families.
    priority = ("cross_conflict", "conflict", "clipped", "cross", "phrase", "variant",
                "repeated_group", "semantic", "held", "long")
    pools = defaultdict(list)
    for r in rows:
        key = next((k for k in priority if k in r.flags), None)
        if key:
            pools[key].append(r)
    require(sum(map(len, pools.values())) >= budget, "Insufficient flagged records")
    selected, used = [], Counter()
    order = {r.uid: rank("diagnostic-v1", seed, r.uid) for pool in pools.values() for r in pool}
    sizes = Counter(r.family for r in rows)
    while len(selected) < budget:
        for key in priority:
            if pools[key]:
                row = min(pools[key], key=lambda r: (used[r.family], -len(r.flags),
                                                       -sizes[r.family], order[r.uid]))
                pools[key].remove(row)
                selected.append(row)
                used[row.family] += 1
                if len(selected) == budget:
                    break
    return selected


def select(rows: list[Record], design: str, budget: int, seed: int = SEED) -> list[Record]:
    validate(rows)
    require(design in DESIGNS and type(budget) is int and 1 <= budget <= 100
            and type(seed) is int and 0 <= seed < 2**32, "Invalid design")
    method = probability if design == "probability" else diagnostic
    return method(rows, budget, seed)


def describe(rows: list[Record]) -> dict:
    return dict(n=len(rows), labels=dict(Counter(r.label for r in rows)),
                sources=dict(Counter(r.source for r in rows)), languages=dict(Counter(r.language for r in rows)),
                lengths=dict(Counter(r.band for r in rows)), families=len({r.family for r in rows}),
                held=sum(not r.included for r in rows), flags=dict(Counter(k for r in rows for k in r.flags)))


def report(rows: list[Record], budgets: list[int], seed: int) -> dict:
    validate(rows)
    require(0 < len(budgets) <= 100 and len(set(budgets)) == len(budgets), "Invalid budgets")
    kept = [r for r in rows if r.included]
    valid = [r for r in kept if r.source != "miraoui"]
    by_source = {src: [r for r in kept if r.source == src] for src in sorted({r.source for r in rows})}
    sizes = Counter(r.stratum for r in kept)
    samples, overlaps = {}, {}
    for n in budgets:
        draws = []
        for design in DESIGNS:
            sample = select(rows, design, n, seed)
            counts = Counter(r.stratum for r in sample)
            summary = describe(sample)
            draws.append({r.uid for r in sample})
            summary["selection_sha256"] = rank(sorted(draws[-1]))
            if design == "probability":
                summary["draw_frame"] = {f"{s}/{y}/{lang}": [counts[y, s, lang], total]
                                         for (y,s,lang), total in sizes.items()}
            samples[f"{design}{n}"] = summary
        overlaps[n] = len(draws[0] & draws[1])
    return dict(seed=seed, design_overlap=overlaps, screened=describe(rows), provisional=describe(kept),
                source_support={s: describe(g) for s, g in by_source.items()},
                validation=describe(valid), validation_groups=families(valid),
                additions=families(by_source["deniz"]), samples=samples)


if __name__ == "__main__":
    sys.addaudithook(deny_remote)
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--budgets", type=int, nargs="+", default=BUDGETS)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    try:
        from scripts.research_evidence import population
        rows, evidence = population()
        print(json.dumps(dict(evidence=evidence, **report(rows, args.budgets, args.seed)), sort_keys=True))
    except Exception:
        raise SystemExit("No report. Verify development evidence, budget and seed.") from None
