"""M10 synthetic local samples. No remote calls, raw logs or benchmark writes."""
from math import ceil
from pathlib import Path
from secrets import token_hex
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from fastapi.testclient import TestClient

from backend.app.api.application import create_app
from backend.app.core.config import Settings
from backend.app.services.gemini import Gemini


def main() -> None:
    cases = ("Explain stable sorting with fruit names.", "Go ahead.",
             "पतंग किस मौसम में उड़ती है?", "কাগজের নৌকা")
    engine, integrated = [], []
    with TemporaryDirectory() as directory:
        token = token_hex(24)
        settings = Settings(api_key=token, database=Path(directory) / "sample.db")
        app = create_app(settings, provider=Gemini(False, "", ""))
        with TestClient(app, headers={"Authorization": "Bearer " + token}) as client:
            for cycle in range(11):  # First cycle warms all four cases.
                for case in cases:
                    start = perf_counter_ns()
                    response = client.post("/api/v1/scan", json={"text": case})
                    elapsed = (perf_counter_ns() - start) / 1e6
                    response.raise_for_status()
                    if cycle:
                        engine.append(response.json()["latency_ms"])
                        integrated.append(elapsed)
    for name, sample in (("engine", engine), ("TestClient + SQLite", integrated)):
        p95 = sorted(sample)[ceil(.95 * len(sample)) - 1]
        print(f"{name} n={len(sample)} median={median(sample):.3f} ms p95={p95:.3f} ms")


if __name__ == "__main__":
    main()
