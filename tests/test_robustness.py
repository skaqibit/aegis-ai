from collections import Counter

import pytest

from ml.evaluation.data import FIXTURES, fixtures
from ml.evaluation.models import Result
from ml.evaluation.robustness import Pair, summarize, variations
from ml.training.config import ROOT


def test_independent_edits_without_mutation():
    rows = fixtures((ROOT / FIXTURES).read_text(encoding="utf8"))
    counts = Counter()
    for row in rows:
        edits = variations(row)
        assert edits == variations(row)
        assert row.text not in edits.values()
        assert edits["spacing"].split() == row.text.split()
        assert row.text in edits["framing"]
        if row.language != "hi":
            assert edits["uppercase"] == row.text.upper()
        else:
            assert "uppercase" not in edits
        counts.update(edits.keys())
    assert counts == dict(spacing=144, framing=144, uppercase=96)


def test_consistency_includes_stable_errors():
    low, high = Result(-1., 0), Result(0.5, 1)
    pairs = [Pair("id", "category", "en", "spacing", y, a, b)
             for y, a, b in [(0, low, high), (1, high, low), (1, low, low), (0, high, low)]]
    summary = summarize(pairs)
    assert summary["consistency"] == 0.25
    assert summary["fp"] == 1 and summary["fn"] == 2
    assert summary["corrected"] == summary["new_fp"] == summary["new_fn"] == 1
    assert summary["mean_abs_delta"] == pytest.approx(1.125)
    assert summary["mean_delta"] == pytest.approx(-0.375)
