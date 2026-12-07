"""Axial touch detector on synthetic signals (shapes from the 2026-12-06 servo-hold recordings)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.motion import touch_detect  # noqa: E402
from reachmate.motion.touch_detect import AxialTouchDetector  # noqa: E402

CENTER = [90, -47, 0, -57, 90, -40, 0]


def det_for(signal, rest_n=75, noise=0.03, seed=0):
    """Build rows whose axial signal equals `signal` (weights inverted on one joint)."""
    d = AxialTouchDetector([[0.0] * 7] * 10, CENTER)
    w = d.w
    j = int(np.argmax(np.abs(w)))
    rng = np.random.default_rng(seed)
    rest = [[0.0] * 7 for _ in range(rest_n)]
    for r in rest:
        r[j] = rng.normal(0, noise) / w[j]
    det = AxialTouchDetector(rest, CENTER)

    def row(x):
        r = [0.0] * 7
        r[j] = (x + rng.normal(0, noise)) / w[j]
        return r
    return det, [row(x) for x in signal]


def count(det, rows):
    return sum(det.update(r) == "touch" for r in rows)


def tap(peak, n_up=8, n_hold=10, n_down=8, after=0.0, rebound=0.0):
    up = list(np.linspace(0, peak, n_up))
    down = list(np.linspace(peak, after - rebound, n_down))
    settle = list(np.linspace(after - rebound, after, 15))
    return up + [peak] * n_hold + down + settle


def test_rest_noise_never_touches():
    det, rows = det_for([0.0] * 3000)
    assert count(det, rows) == 0


def test_light_tap_detected():
    det, rows = det_for([0.0] * 50 + tap(2.7) + [0.0] * 50)
    assert count(det, rows) == 1


def test_residual_offset_and_rebound_give_one_touch_per_tap():
    sig = [0.0] * 50
    for _ in range(5):
        sig += tap(4.0, after=0.9, rebound=0.6) + [0.9] * 60       # arm keeps +0.9 after each tap
    det, rows = det_for(sig)
    assert count(det, rows) == 5


def test_slow_drift_is_not_a_touch():
    det, rows = det_for([0.0] * 50 + list(np.linspace(0, 1.5, 750)) + [1.5] * 300)   # +1.5 over 15 s
    assert count(det, rows) == 0


def test_pull_direction_ignored():
    det, rows = det_for([0.0] * 50 + tap(-4.0) + [0.0] * 50)
    assert count(det, rows) == 0


def test_weights_only_on_big_joints():
    w = touch_detect.axial_weights(CENTER)
    assert all(abs(x) < 1e-12 for x in w[4:])


def test_disturbed_baseline_is_flagged_and_capped():
    det, _ = det_for([0.0], noise=0.5)          # someone brushing the gripper while it was measured
    assert det.disturbed and det.thr == touch_detect.SIGNAL_CAP
    quiet, _ = det_for([0.0])
    assert not quiet.disturbed and quiet.thr == touch_detect.SIGNAL_MIN
