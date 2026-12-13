"""Sparse text features. Each call returns fresh, unfitted branches."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion

FEATURES = {
    "word": dict(analyzer="word", ngram_range=[1, 2], lowercase=True, max_features=10_000),
    "char": dict(analyzer="char", ngram_range=[3, 5], lowercase=False, max_features=30_000),
}


def feature_config(kind: str) -> dict:
    if kind == "none":
        return {}
    names = ("word", "char") if kind == "combined" else (kind,)
    return {name: dict(FEATURES[name], min_df=1, norm="l2", smooth_idf=True,
                       sublinear_tf=False, use_idf=True) for name in names}


def vectorizer(kind: str) -> FeatureUnion:
    branches = []
    for name, params in feature_config(kind).items():
        params["ngram_range"] = tuple(params["ngram_range"])
        branches.append((name, TfidfVectorizer(**params)))
    return FeatureUnion(branches, n_jobs=1)
