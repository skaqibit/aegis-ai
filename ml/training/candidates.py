"""Candidate definitions and shared class-1 scoring."""
from dataclasses import dataclass

import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from .config import SEED
from .features import feature_config, vectorizer


@dataclass(frozen=True)
class Candidate:
    name: str
    features: str
    algorithm: str = "LogisticRegression"
    balanced: bool = False

    @property
    def default(self) -> float:
        return 0.0 if self.algorithm == "LinearSVC" else 0.5

    @property
    def thresholds(self) -> tuple[float, ...]:
        return (-0.25, 0.0, 0.25) if self.algorithm == "LinearSVC" else (0.4, 0.5, 0.6)

    @property
    def semantics(self) -> str:
        if self.algorithm == "LinearSVC":
            return "Signed class-1 decision margin, unbounded."
        if self.algorithm == "DummyClassifier":
            return "Constant training class-1 frequency."
        return "Uncalibrated class-1 predict_proba score in [0, 1]."

    def build(self) -> Pipeline:
        if self.algorithm == "DummyClassifier":
            return Pipeline([("classifier", DummyClassifier(strategy="prior", random_state=SEED))])
        params = dict(random_state=SEED, class_weight="balanced" if self.balanced else None,
                      max_iter=1000, tol=1e-6)
        if self.algorithm == "LinearSVC":
            estimator = LinearSVC(C=1.0, dual=True, **params)
        elif self.algorithm == "LogisticRegression":
            estimator = LogisticRegression(alpha=1.0, solver="lbfgs", **params)
        else:
            raise ValueError("Unknown algorithm")
        return Pipeline([("features", vectorizer(self.features)), ("classifier", estimator)])

    def describe(self) -> dict:
        return dict(candidate=self.name, algorithm=self.algorithm, features=feature_config(self.features),
                    hyperparameters=self.build()[-1].get_params(), score_semantics=self.semantics,
                    default_threshold=self.default)


DUMMY = Candidate("prior", "none", "DummyClassifier")
SVM = Candidate("combined_svm", "combined", "LinearSVC")
CANDIDATES = (DUMMY, Candidate("word_lr", "word"), Candidate("char_lr", "char"),
              Candidate("combined_lr", "combined"), Candidate("balanced_lr", "combined", balanced=True),
              SVM)


def scores(model: Pipeline, texts: tuple[str, ...]) -> np.ndarray:
    if isinstance(model[-1], LinearSVC):
        values = model.decision_function(texts)
    else:
        values = model.predict_proba(texts)[:, 1]
        if np.any((values < 0) | (values > 1)):
            raise ValueError("Invalid bounded score")
    if values.shape != (len(texts),) or not np.isfinite(values).all():
        raise ValueError("Invalid model output")
    return values
