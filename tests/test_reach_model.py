"""Psi reach model: converges to the true threshold, d80 below theta, credible interval narrows."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.coach.reach_model import ReachModel, p_clean  # noqa: E402


def simulate(true_theta, true_s, n, seed=0, start=0.85):
    rng = np.random.default_rng(seed)
    m = ReachModel()
    d = start
    for i in range(n):
        ok = rng.random() < p_clean(d, true_theta, true_s)
        m.update(d, ok)
        d = m.d_at(0.5) if i % 5 == 4 else m.d_at(0.8)      # train at 80%, probe at 50% every 5th
    return m


def test_converges_to_true_threshold():
    errs = [abs(simulate(0.92, 0.05, 60, seed=k).threshold()[0] - 0.92) for k in range(10)]
    assert np.median(errs) < 0.05


def test_d80_is_easier_than_threshold():
    m = simulate(1.05, 0.06, 40)
    theta, _ = m.threshold()
    assert m.d_at(0.8) < theta


def test_credible_interval_narrows_with_data():
    m0 = ReachModel()
    w0 = np.diff(m0.threshold()[1])[0]
    m = simulate(0.95, 0.05, 40)
    assert np.diff(m.threshold()[1])[0] < 0.6 * w0


def test_improvement_shows_as_higher_threshold():
    """Same patient 'improves' from 0.85 to 1.0 mid-session: theta follows."""
    rng = np.random.default_rng(3)
    m = ReachModel()
    d = 0.85
    for i in range(80):
        true = 0.85 if i < 40 else 1.0
        m.update(d, rng.random() < p_clean(d, true, 0.05))
        d = m.d_at(0.5) if i % 5 == 4 else m.d_at(0.8)
        if i == 39:
            mid = m.threshold()[0]
    assert m.threshold()[0] > mid + 0.04
