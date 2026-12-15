"""Reuse verified M03 loading and the M04 single-record inference path."""
from ml.evaluation.models import Detector, FROZEN
from ml.inference.predictor import load_pipeline
from .normalization import validate
from .schemas import CUTOFF, MLDetectionResult, Status


class FrozenDetector:
    def __init__(self) -> None:
        self._detector: Detector | None = None
        try:
            name, threshold, digest = FROZEN["selected"]
            pipeline, cutoff = load_pipeline(expected_sha256=digest)
            if name == "balanced_lr" and threshold == cutoff == CUTOFF:
                self._detector = Detector(pipeline, cutoff)
        except Exception:
            # Do not retain or log deserialization errors, paths or local details.
            self._detector = None

    @property
    def ready(self) -> bool:
        return self._detector is not None

    def detect(self, text: str) -> MLDetectionResult:
        if validate(text):
            return MLDetectionResult(Status.SKIPPED)
        if self._detector is None:
            return MLDetectionResult(Status.UNAVAILABLE)
        try:
            # A second read-only transform avoids changing the frozen scoring interface.
            count = int(self._detector.model.named_steps["features"].transform((text,)).count_nonzero())
            result, = self._detector.predict((text,))
            status = Status.AVAILABLE if count else Status.INSUFFICIENT_COVERAGE
            return MLDetectionResult(status, result.label, result.score, count)
        except Exception:
            return MLDetectionResult(Status.ERROR)
