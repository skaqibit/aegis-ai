"""Development-only Unicode TF-IDF comparator. No production imports or artifact writes."""
from collections import Counter
import unicodedata as ud
import warnings

from scripts.research_env import require
from scripts.research_quality import encoded, write
from scripts.research_subset import population

SEED = 1729
JOINERS = {"\u200c", "\u200d"}


def normalize(text: str) -> str:
    # Keep joiners that can change Indic spelling. Remove other format controls.
    cleaned = "".join(c if c in JOINERS or ud.category(c) != "Cf" else "" for c in text)
    return ud.normalize("NFC", " ".join(cleaned.casefold().split()))


def words(text: str) -> list[str]:
    result, token = [], []
    for c in text:
        category = ud.category(c)[0]
        if category in "LN" or (token and (category == "M" or c in JOINERS)):
            token.append(c)
        elif token:
            result.append("".join(token))
            token = []
    if token:
        result.append("".join(token))
    return result


def matrices(train: list[str], dev: list[str]):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from scipy.sparse import hstack
    from sklearn.preprocessing import normalize as unit
    options = dict(lowercase=False, preprocessor=normalize, sublinear_tf=True, min_df=2,
                   max_features=80000, norm="l2")
    word = TfidfVectorizer(**options, tokenizer=words, token_pattern=None, ngram_range=(1, 2))
    char = TfidfVectorizer(**options, analyzer="char", ngram_range=(2, 5))
    # Both vocabulary and IDF are learned on the training split alone.
    w, c = word.fit_transform(train), char.fit_transform(train)
    a, b = word.transform(dev), char.transform(dev)
    return {"word": (w, a), "char": (c, b),
            "both": (unit(hstack((w, c), format="csr")), unit(hstack((a, b), format="csr")))}


def covered(x, texts):
    import numpy as np
    return (x.getnnz(axis=1) > 0) & np.array([bool(words(normalize(t))) for t in texts])


def metrics(truth, predictions) -> dict:
    require(len(truth) == len(predictions) and set(truth) == {0, 1}
            and set(predictions) <= {0, 1, None}, "Class support")
    counts = Counter(zip(truth, predictions))
    tn, fp, fn, tp = (counts[i, j] for i in (0, 1) for j in (0, 1))
    h0, h1 = counts[0, None], counts[1, None]
    pos, neg = tp+fn+h1, tn+fp+h0
    # A held positive gets no detection credit. A held negative is reported separately.
    return dict(tn=tn, fp=fp, fn=fn, tp=tp, held0=h0, held1=h1, recall=tp/pos,
                precision=tp/(tp+fp) if tp+fp else None, f1=2*tp/(2*tp+fp+fn+h1),
                fpr=fp/neg, fnr=fn/pos, missed_or_held=(fn+h1)/pos)


def rank(result):
    return (-result["f1"], -result["recall"], result["fp"], result["held0"], result["id"])


def benchmark(train, dev):
    import numpy as np
    from sklearn.exceptions import ConvergenceWarning
    from sklearn.linear_model import LogisticRegression
    from sklearn.svm import LinearSVC
    from threadpoolctl import threadpool_limits
    warnings.simplefilter("error", ConvergenceWarning)
    x, target = [r["text"] for r in train], np.array([r["label"] for r in train])
    z, truth = [r["text"] for r in dev], [r["label"] for r in dev]
    require(set(target) == {0, 1}, "Training classes")
    scores = []
    with threadpool_limits(limits=1):
        for view, (fit, check) in matrices(x, z).items():
            usable, valid = covered(fit, x), covered(check, z)
            require(usable.any() and valid.any(), "Insufficient representation")
            for family in ("LR", "SVM"):
                for weight in (None, "balanced"):
                    params = dict(C=1.0, class_weight=weight, random_state=SEED, max_iter=2000)
                    classifier = (LogisticRegression(solver="liblinear", **params) if family == "LR"
                                  else LinearSVC(dual=True, **params))
                    classifier.fit(fit[usable], target[usable])
                    margins = classifier.decision_function(check[valid])
                    require(np.isfinite(margins).all(), "Invalid scores")
                    predictions = [None] * len(z)
                    for i, margin in zip(np.flatnonzero(valid), margins, strict=True):
                        predictions[i] = int(margin >= 0)
                    scores.append(dict(id=f"{view}/{family}/{weight or 'equal'}",
                                       features=fit.shape[1], train_empty=int((~usable).sum()),
                                       **metrics(truth, predictions)))
    return sorted(scores, key=rank)


def execute(root, refs):
    from importlib.metadata import version
    pins = {k: version(k) for k in ("numpy", "scipy", "scikit-learn", "joblib", "threadpoolctl")}
    require(pins == {"numpy": "2.5.5", "scipy": "1.18.1", "scikit-learn": "1.10.0",
                     "joblib": "1.6.0", "threadpoolctl": "3.8.0"}, "CPU pins")
    train, dev = [population(refs[0], k) for k in ("train", "validation")]
    scores = benchmark(train, dev)
    require(len(scores) == 12 and scores == benchmark(train, dev), "Reproduction mismatch")
    digest = write(root / "validation.json", encoded(scores))
    print("Repeated 12 configurations", len(train), len(dev), digest)
    for row in scores:
        print(row["id"], row["features"], row["train_empty"], row["held0"]+row["held1"],
              row["tn"], row["fp"], row["fn"], row["tp"], round(row["f1"], 5))
    return dict(n_train=len(train), n_validation=len(dev), seed=SEED, versions=pins,
                unicode=ud.unidata_version, sha256=digest, best=scores[0])
