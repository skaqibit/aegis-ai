"""M19-M offline checks using invented neutral strings only."""
from types import SimpleNamespace

import pytest

from scripts import research_expansion as exp


def item(uid, text, label=0, role="candidate"):
    return exp.overlap.Item(uid, role, text, "en", label)


def inspect(text):
    return SimpleNamespace(reason="complete", truncated=text == "short", chunks=1, tokens=5)


def test_page_fails_closed():
    with pytest.raises(ValueError, match="Page drift"):
        exp.parse(b"{}", 0)


def test_conflicts_templates_and_coverage():
    old = [item("a", "blue sky", 0, "train"), item("b", "number 32", None, "test")]
    new = [item("c", "BLUE sky", 1), item("d", "number 44"), item("e", "short")]
    holds, _, _ = exp.screen(old, new, inspect)
    assert {"normalized", "label_conflict"} <= set(holds["c"])
    assert holds["d"] == ["template"]
    assert holds["e"] == ["coverage"]


def test_variants_and_conflicts():
    rows = [item("b", "paper"), item("a", "paper")]
    holds, families, _ = exp.screen([], rows, inspect)
    assert families == {"a": "a", "b": "a"}
    assert holds == {"a": [], "b": ["variant"]}
    holds, _, _ = exp.screen([], rows+[item("c", "paper", 1)], inspect)
    assert all("label_conflict" in flags for flags in holds.values())


def test_review_groups_are_transitive_and_ignore_outside_ids():
    rows = [item("c", "one two three four five six"), item("b", "one two three four five"),
            item("a", "other"), item("d", "separate")]
    for order in [rows, rows[::-1]]:
        groups, pairs = exp.review_groups(order, [("a", "b"), ("old", "d")])
        assert pairs == 1
        assert groups == {"a": "a", "b": "a", "c": "a", "d": "d"}
