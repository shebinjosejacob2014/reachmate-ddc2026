"""Touch detection from joint efforts (pure logic)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.motion.p7_touch import (Baseline, TouchRule, deltas, first_touch, follow, make_baseline, reach_order,  # noqa: E402
                      released, score)

RULE = TouchRule()
QUIET = [[-0.23, 4.59, -0.12, -4.47, 0, 0, 0], [-0.25, 4.61, -0.13, -4.46, 0, 0, 0]] * 25


def row(d1=0.0, d2=0.0, d3=0.0, d4=0.0):
    return [-0.24 + d1, 4.60 + d2, -0.125 + d3, -4.465 + d4, 0, 0, 0]


def test_quiet_baseline_uses_floor():
    b = make_baseline(QUIET, RULE)
    assert b.mean[1] == pytest.approx(4.60)
    assert b.threshold == (0.5, 0.5, 0.5, 0.5)


def test_noisy_joint_gets_higher_threshold():
    noisy = [row(d2=v) for v in (-0.3, 0.3) * 25]
    assert make_baseline(noisy, RULE).threshold[1] == pytest.approx(8 * 1.4826 * 0.3)   # MAD sigma


def test_baseline_robust_to_settling_twitch():
    rows = [row()] * 45 + [row(d2=3.0)] * 5          # a short twitch inside the window
    assert make_baseline(rows, RULE).threshold[1] == pytest.approx(0.5)


def test_baseline_needs_samples():
    with pytest.raises(ValueError):
        make_baseline([row()], RULE)


def test_rest_noise_is_not_touch():
    """Servo hold, nobody touching (12 s recorded 2026-12-06): J2 within -0.03..+0.14."""
    b = make_baseline(QUIET, RULE)
    rows = [row(d2=v) for v in (0.15, -0.12, 0.14, -0.03, 0.1, 0.05)] * 20
    assert first_touch(rows, b, RULE) is None


def test_light_tap_on_j2_after_three_samples():
    b = make_baseline(QUIET, RULE)
    rows = [row(d2=v) for v in (0.0, -0.3, -1.1, -2.4, -3.2, -0.5)]
    assert first_touch(rows, b, RULE) == 4          # -1.1, -2.4, -3.2 (light servo-mode tap: -1.9..-3.1)


def test_side_push_on_j1_counts():
    b = make_baseline(QUIET, RULE)
    assert first_touch([row(d1=1.2)] * 3, b, RULE) == 2


def test_single_spike_ignored():
    b = make_baseline(QUIET, RULE)
    assert first_touch([row(d2=-5), row(), row(d4=5), row()], b, RULE) is None


def test_release_and_score():
    b = Baseline(mean=(0, 0, 0, 0), threshold=(1.0, 2.0, 1.0, 1.0))
    assert released((0.5, 1.1, 0, 0), b, RULE) and not released((0.5, 1.3, 0, 0), b, RULE)
    assert score((0.5, -3.0, 0, 0), b) == pytest.approx(1.5)


def test_follow_moves_mean_keeps_threshold():
    b = Baseline(mean=(0, 1.0, 0, 0), threshold=(1, 1, 1, 1))
    f = follow(b, (0, 0.5, 0, 0), 0.1)
    assert f.mean[1] == pytest.approx(1.05) and f.threshold == b.threshold and b.mean[1] == 1.0


def test_deltas_on_watched_joints():
    b = make_baseline(QUIET, RULE)
    assert deltas(row(d2=-3.0), b, RULE)[1] == pytest.approx(-3.0)


def test_reach_order_alternates_centre():
    names = ["center", "left", "right", "high", "low"]
    assert reach_order(names, 10) == ["center", "left", "center", "right", "center", "high",
                                      "center", "low", "center", "left"]


def test_reach_order_never_repeats_back_to_back():
    seq = reach_order(["center", "left", "right"], 9)
    assert all(a != b for a, b in zip(seq, seq[1:]))


def test_reach_order_rejects_zero():
    with pytest.raises(ValueError):
        reach_order(["center"], 0)
