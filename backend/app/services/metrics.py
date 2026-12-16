"""Read only the frozen M03–M05 reports. No evaluation or fitting at runtime."""
import hashlib
import json
from typing import Any

from backend.app.schemas import Classification, Hybrid, Metrics
from ml.training.config import ROOT

REPORTS = ROOT / "benchmarks"
# SHA-256 after CRLF normalization. Review and repin only for an approved new snapshot.
PINS = {
    "training": "feec6d872d208fdbfef1e389c985e5b14abad61036c0a2bc3f1f107422c93c34",
    "evaluation": "3eb8fbbe332f33a8397c85114b03f8b6c031df367b87d93dd25f83e624abff5b",
    "firewall_evaluation": "eb50b6ad9dc783019594abb556a03a9f32e23eb1dcecd910f5ddc58e95ee1761",
}


class ReportsUnavailable(Exception):
    pass


def _report(name: str) -> dict[str, Any]:
    path = REPORTS / f"{name}_report.json"
    try:
        with path.open("rb") as stream:
            data = stream.read(256 * 1024).replace(b"\r\n", b"\n")
            if stream.read(1) or hashlib.sha256(data).hexdigest() != PINS[name]:
                raise ReportsUnavailable
    except OSError:
        raise ReportsUnavailable from None
    return json.loads(data)


def _binary(values: dict[str, Any]) -> Classification:
    matrix = values["confusion_matrix"]
    return Classification(
        rows=sum(map(sum, matrix)), confusion_matrix=matrix, accuracy=values["accuracy"],
        precision=values["precision"], recall=values["recall"], f1=values["f1"], fpr=values["fpr"],
    )


def metrics() -> Metrics:
    training = _report("training")
    evaluation = _report("evaluation")["models"]["selected"]
    firewall = _report("firewall_evaluation")
    hybrid, policy = firewall["hybrid"], firewall["policy"]
    return Metrics(
        model_version=training["selected"]["model_version"], cutoff=training["selected"]["threshold"],
        validation=_binary(training["validation"]),
        publisher_held_out=_binary(evaluation["held_out"]["overall"]),
        synthetic=_binary(evaluation["synthetic"]["overall"]),
        hybrid=Hybrid(
            rows=hybrid["rows"], counts=hybrid["counts"], review_burden=firewall["review_burden"],
            suspicious_allowed=hybrid["suspicious"]["counts"]["ALLOW"],
            suspicious_rows=hybrid["suspicious"]["rows"], denied=policy["denied"],
            denied_blocked=policy["blocked"],
        ),
    )
