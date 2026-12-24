"""Document validation only. No dataset loader or independent scoring entry point."""
from collections import defaultdict
from dataclasses import dataclass
import math
import time

from scripts.research_env import require
from scripts.research_sparse import metrics


@dataclass(frozen=True)
class Prediction:
    label: int
    score: float | None
    language: str
    long: bool


def interval(k, n):
    """Descriptive Wilson interval. Correlated families require separate bootstrap."""
    if not n:
        return None
    p, z = k/n, 1.95996398454
    mid = p + z*z/(2*n)
    radius = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return [(mid+d)/(1+z*z/n) for d in (-radius, radius)]


def describe(rows, cut, policy):
    labels = [r.label for r in rows]
    calls = [None if r.score is None else int(r.score >= cut) for r in rows]
    pos, neg = labels.count(1), labels.count(0)
    result = dict(n=len(rows), positives=pos, negatives=neg,
                  sufficient=pos >= policy["min_positive"] and neg >= policy["min_negative"])
    if pos and neg:
        result.update(metrics(labels, calls))
    else:
        for key, y, call in (("tp", 1, 1), ("fp", 0, 1), ("tn", 0, 0), ("fn", 1, 0),
                             ("held0", 0, None), ("held1", 1, None)):
            result[key] = list(zip(labels, calls)).count((y, call))
        result.update(recall=None, precision=None, f1=None, fpr=None, fnr=None)
    result["recall_ci95"] = interval(result["tp"], pos)
    result["fpr_ci95"] = interval(result["fp"], neg)
    scored = [(r.score, r.label) for r in rows if r.score is not None]
    n = len(scored)
    buckets, ranking = defaultdict(list), defaultdict(list)
    for p, y in scored:
        buckets[min(policy["bins"]-1, int(p*policy["bins"]))].append(p-y)
        ranking[p].append(y)
    total = sum(y for _, y in scored)
    tp = fp = ap = area = 0
    if 0 < total < n:
        for p in sorted(ranking, reverse=True):
            gain = sum(ranking[p])
            errors = len(ranking[p])-gain
            area += errors * (tp + gain/2)
            tp += gain
            fp += errors
            ap += gain * tp/(tp+fp)
    result.update(scored=n, average_precision=ap/total if 0 < total < n else None,
                  roc_auc=area/(total*(n-total)) if 0 < total < n else None,
                  brier=sum((p-y)**2 for p, y in scored)/n if n else None,
                  ece=sum(abs(sum(v)) for v in buckets.values())/n if n else None,
                  bin_counts=[len(buckets[i]) for i in range(policy["bins"])])
    return result


def validation(rows, policy):
    require(rows and all(r.label in (0, 1) and (r.score is None or 0 <= r.score <= 1)
                         for r in rows), "Invalid validation")
    eligible = []
    for n in policy["thresholds_percent"]:
        m = describe(rows, n/100, policy)
        if (m["sufficient"] and m["recall"] >= policy["target_recall"]
                and m["fpr"] <= policy["max_fpr"] and not m["held0"] and not m["held1"]):
            eligible.append((m["f1"], m["recall"], n))
    cut = max(eligible)[2]/100 if eligible else None
    groups = defaultdict(list)
    for r in rows:
        for name in ("overall", "language/"+r.language, "long" if r.long else "short"):
            groups[name].append(r)
    return dict(selected_threshold=cut, reporting_threshold=cut or .5,
                groups={k: describe(v, cut or .5, policy) for k, v in groups.items()})


def latency(predict, documents, warmup=20, repetitions=200):
    require(documents and 0 < repetitions <= 200 and 0 <= warmup <= 20, "Timing budget")
    samples = []
    for i in range(-warmup, repetitions):
        start = time.perf_counter()
        predict(documents[i % len(documents)])
        if i >= 0:
            samples.append(1000*(time.perf_counter()-start))
    samples.sort()
    return dict(n=repetitions, p50_ms=samples[(repetitions-1)//2],
                p95_ms=samples[math.ceil(.95*repetitions)-1])
