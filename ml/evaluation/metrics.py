"""Binary metrics with explicit denominators and fixed class order."""
from collections.abc import Sequence
from math import isfinite, sqrt
from numbers import Integral, Real
from statistics import NormalDist

from sklearn.metrics import average_precision_score, roc_auc_score


def ratio(a: int, b: int) -> float | None:
    return a / b if b else None


def wilson(k: int, n: int) -> list[float] | None:
    if not n:
        return None
    z = NormalDist().inv_cdf(0.975)
    center = k + z*z/2
    width = z * sqrt(k*(n-k)/n + z*z/4)
    return [max(0., (center-width)/(n+z*z)), min(1., (center+width)/(n+z*z))]


def metrics(truth: Sequence[int], predicted: Sequence[int], values: Sequence[float]) -> dict:
    if not len(truth) or len(truth) != len(predicted) or len(values) != len(truth):
        raise ValueError("Expected equal, nonempty vectors")
    matrix = [[0, 0], [0, 0]]
    for y, p, value in zip(truth, predicted, values, strict=True):
        if any(isinstance(i, bool) or not isinstance(i, Integral) or i not in (0, 1)
               for i in (y, p)):
            raise ValueError("Expected binary labels")
        if isinstance(value, bool) or not isinstance(value, Real) or not isfinite(value):
            raise ValueError("Expected finite scores")
        matrix[y][p] += 1

    (tn, fp), (fn, tp) = matrix
    neg, pos = tn+fp, tp+fn
    n = neg+pos
    denom = pos*neg*(tp+fp)*(tn+fn)
    f1 = ratio(2*tp, 2*tp+fp+fn)
    negative_f1 = ratio(2*tn, 2*tn+fp+fn)
    weighted = sum(s*v for s, v in ((pos, f1), (neg, negative_f1)) if s) / n
    return dict(
        rows=n, support={"0": neg, "1": pos}, confusion_matrix=matrix,
        tn=tn, fp=fp, fn=fn, tp=tp, accuracy=(tp+tn)/n,
        precision=ratio(tp, tp+fp), recall=ratio(tp, pos), specificity=ratio(tn, neg),
        fpr=ratio(fp, neg), fnr=ratio(fn, pos), f1=f1, weighted_f1=weighted,
        balanced_accuracy=(tp/pos + tn/neg)/2 if pos and neg else None,
        macro_f1=(f1+negative_f1)/2 if pos and neg else None,
        mcc=(tp*tn - fp*fn)/sqrt(denom) if denom else None,
        average_precision=float(average_precision_score(truth, values)) if pos and neg else None,
        roc_auc=float(roc_auc_score(truth, values)) if pos and neg else None,
        wilson_95=dict(accuracy=wilson(tp+tn, n), recall=wilson(tp, pos), fpr=wilson(fp, neg)),
    )
