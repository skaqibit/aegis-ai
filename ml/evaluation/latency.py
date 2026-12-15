"""Single-process wall clock. Prepared in-memory inputs, no service or network."""
import os
import platform
from statistics import median
from time import perf_counter_ns

import numpy as np

from ml.training.config import versions
from .models import Detector


def environment() -> dict:
    return dict(os=platform.platform(), processor=platform.processor() or "unknown",
                logical_cpus=os.cpu_count(), versions=versions(), numerical_threads=1,
                timer="perf_counter_ns", percentile="linear",
                scope="Input validation, TF-IDF, class-1 scoring, cutoff and result construction. "
                      "One verified load per model after imports, filesystem cache uncontrolled.")


def benchmark(detector: Detector, texts: tuple[str, ...], batch: int) -> dict:
    warmup, calls = (25, 1152) if batch == 1 else (10, 144)
    batches = [tuple(texts[(i*batch+j) % len(texts)] for j in range(batch))
               for i in range(calls)]
    for inputs in batches[:warmup]:
        detector.predict(inputs)
    times = []
    for inputs in batches:
        start = perf_counter_ns()
        detector.predict(inputs)
        times.append((perf_counter_ns() - start) / 1e6)
    lengths = list(map(len, texts))
    return dict(batch_size=batch, warmup=warmup, calls=calls, rows=calls*batch,
                characters=dict(min=min(lengths), median=median(lengths), max=max(lengths)),
                p50_ms=median(times), p95_ms=float(np.percentile(times, 95)),
                p99_ms=float(np.percentile(times, 99)) if calls >= 1000 else None,
                rows_per_second=calls*batch*1000/sum(times))
