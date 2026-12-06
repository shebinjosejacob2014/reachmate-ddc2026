"""Effort baseline statistics (pure logic)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from p7_effort import effort_stats  # noqa: E402


def test_stats_per_joint():
    rows = [[1.0, -2.0], [3.0, -2.0], [2.0, -2.0]]
    s = effort_stats(rows)
    assert [round(x["mean"], 6) for x in s] == [2.0, -2.0]
    assert s[0]["min"] == 1.0 and s[0]["max"] == 3.0
    assert s[0]["band"] == pytest.approx(2.0)
    assert s[1]["std"] == pytest.approx(0.0)


def test_stats_needs_samples():
    with pytest.raises(ValueError):
        effort_stats([])
