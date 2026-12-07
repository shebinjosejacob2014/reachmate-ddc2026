"""Feedback after each rep (praise only for clean touches, rotating, streaks) and the reach-measurement hold
detector (a reach counts only once the palm is out and held still)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.coach import praise as pr  # noqa: E402
from reachmate.coach.hand_init import held_palm  # noqa: E402

SHO = np.array([0.0, 0.9, 0.3])


def test_praise_rotates_without_repeating_back_to_back():
    p = pr.Praise()
    lines = [p.after_rep(True, True) for _ in range(2)]
    assert lines[0] != lines[1] and all(line in pr.PRAISE for line in lines)


def test_streak_lines_at_three_and_five():
    p = pr.Praise()
    lines = [p.after_rep(True, True) for _ in range(5)]
    assert lines[2] == pr.STREAK[3] and lines[4] == pr.STREAK[5]


def test_miss_and_lean_reset_the_streak_and_get_no_praise():
    p = pr.Praise()
    p.after_rep(True, True)
    p.after_rep(True, True)
    assert p.after_rep(False, False) == pr.MISS and p.streak == 0
    p.after_rep(True, True)
    assert p.after_rep(True, False) == pr.LEAN_TOUCH and p.streak == 0


def test_is_clean_uses_the_trunk_gate():
    assert pr.is_clean(True, 0.02, 0.05)
    assert not pr.is_clean(True, 0.08, 0.05)
    assert not pr.is_clean(False, 0.0, 0.05)
    assert pr.is_clean(True, float("nan"), 0.05)


def _samples(n, dt=0.05, jitter=0.0, t0=10.0):
    rng = np.random.default_rng(0)
    palm = np.array([0.1, 0.4, 0.35])
    return [(t0 + i * dt, palm + rng.normal(0, jitter, 3), SHO) for i in range(n)]


def test_held_palm_counts_a_still_hold():
    got = held_palm(_samples(20, jitter=0.005))
    assert got is not None and np.linalg.norm(got[0] - [0.1, 0.4, 0.35]) < 0.01


def test_held_palm_needs_enough_time():
    assert held_palm(_samples(5)) is None            # 0.2 s of readings is not a hold


def test_held_palm_rejects_a_moving_hand():
    moving = [(10.0 + i * 0.05, np.array([0.1, 0.2 + 0.02 * i, 0.35]), SHO) for i in range(20)]
    assert held_palm(moving) is None


def test_held_palm_rejects_a_gap_in_the_readings():
    s = _samples(20)
    s = s[:8] + [(t + 0.5, p, q) for t, p, q in s[8:]]   # palm lost for 0.5 s inside the window
    assert held_palm(s[:12]) is None


def test_held_palm_empty():
    assert held_palm([]) is None
