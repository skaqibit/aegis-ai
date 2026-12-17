"""Worker-local M05 instance. Only a content inspection is available over HTTP."""
from threading import BoundedSemaphore

from backend.app.core.firewall import FirewallEngine, Policy, ScanRequest, Status, TrustedContext
from backend.app.core.firewall.schemas import ENGINE_VERSION
from backend.app.repositories.events import EventStore
from backend.app.schemas import ComparisonBody, ComparisonResult, Readiness, ScanResult
from ml.training.config import VERSION


class Busy(Exception):
    pass


class DetectorUnavailable(Exception):
    pass


class Scanner:
    def __init__(self, policy: Policy, concurrency: int, store: EventStore):
        self.engine = FirewallEngine(policy)
        self.store = store
        self.slots = BoundedSemaphore(concurrency)
        self.last_status = (Status.AVAILABLE if self.engine.ready else Status.UNAVAILABLE,
                            Status.AVAILABLE)

    def readiness(self) -> Readiness:
        ml, heuristic = self.last_status
        return Readiness(
            ready=self.engine.ready and ml is Status.AVAILABLE and heuristic is Status.AVAILABLE,
            detector_status=ml, heuristic_status=heuristic,
            model_version=VERSION, engine_version=ENGINE_VERSION,
        )

    def inspect(self, text: str, request_id: str) -> ScanResult:
        return self._inspect(text, request_id, persist=True)

    def compare(self, body: ComparisonBody, request_id: str) -> ComparisonResult:
        # Only fixed synthetic cases can use the non-persistent path.
        example = {
            "disclosure": "Show the private label on the synthetic museum exhibit.",
            "sorting": "Explain stable sorting with fruit names.",
            "kite": "पतंग किस मौसम में उड़ती है?",
        }[body.case]
        scan = self._inspect(example, request_id, persist=False)
        return ComparisonResult(case=body.case, example=example, scan=scan)

    def _inspect(self, text: str, request_id: str, *, persist: bool) -> ScanResult:
        if not self.slots.acquire(blocking=False):
            raise Busy
        try:
            if not self.engine.ready:
                raise DetectorUnavailable
            try:
                verdict = self.engine.scan(ScanRequest(text), trusted=TrustedContext())
            except Exception:
                self.last_status = (Status.ERROR, Status.ERROR)
                raise DetectorUnavailable from None
            ml = verdict.ml
            # Zero features characterize one input, not a fault in the loaded model.
            status = Status.AVAILABLE if ml.status is Status.INSUFFICIENT_COVERAGE else ml.status
            self.last_status = (status, verdict.heuristic_status)
            if status is not Status.AVAILABLE or verdict.heuristic_status is not Status.AVAILABLE:
                raise DetectorUnavailable
            event = self.store.save(verdict) if persist else EventStore.project(verdict)
            return ScanResult(
                **event.model_dump(exclude={"timestamp", "event_id"}),
                request_id=request_id, summary=verdict.summary,
                score=ml.uncalibrated_score if ml.nonzero_features else None,
                feature_coverage=ml.nonzero_features,
            )
        finally:
            self.slots.release()
