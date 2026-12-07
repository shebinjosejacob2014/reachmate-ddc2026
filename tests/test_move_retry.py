"""move_to after a gentle stop with a hidden wrist must wait for fresh, complete frames instead of burning all
retries instantly (2026-12-06 demo: 5 retries in 0.3 s -> 'could not reach the retracted start pose')."""
import os
import sys
import threading
import time
import types

import numpy as np

sys.path[:0] = [os.path.join(os.path.dirname(__file__), ".."), os.path.join(os.path.dirname(__file__), "..", "tools")]
import p7_rehab_session as ps  # noqa: E402
from p7_first_motion import load_p7_cfg  # noqa: E402
from p7_servo_test import limits  # noqa: E402
from reachmate.perception.reach_hand import Body3D  # noqa: E402

FAR = {"l_sho": np.array([-0.04, 1.0, 0.27]), "r_sho": np.array([0.30, 1.0, 0.27]),
       "l_wrist": np.array([0.0, 0.75, -0.05]), "r_wrist": np.array([0.26, 0.75, -0.05]),
       "l_elbow": np.array([0.0, 0.9, -0.02]), "r_elbow": np.array([0.27, 0.9, -0.02]),
       "l_hip": np.array([0.0, 1.0, -0.2]), "r_hip": np.array([0.26, 1.0, -0.2]), "nose": np.array([0.13, 1.03, 0.5])}


class FakeWatcher:
    def __init__(self, hide_until):
        self.hide_until, self.moving = hide_until, False
        self.hist, self.lock = [], threading.Lock()
        self.stop = threading.Event()
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while not self.stop.is_set():
            now = time.monotonic()
            p = dict(FAR)
            if now < self.hide_until:
                p.pop("l_wrist")
            with self.lock:
                self.hist = [h for h in self.hist if h[0] > now - 12] + [(now, p)]
            time.sleep(1 / 30)

    def history(self):
        with self.lock:
            return list(self.hist)

    def body(self):
        return Body3D(points=dict(FAR))

    def hands_at_rest(self):
        return True, ""

    def lock_rest(self):
        pass


class FakeServo:
    def __init__(self, q, stops):
        self.q, self.stops, self.calls = q, stops, []

    def status(self):
        return types.SimpleNamespace(q_meas=self.q, stop_reason="l_wrist not seen for 0.5 s", fault=None)

    def goto(self, target, v, a):
        self.calls.append(time.monotonic())

    def wait(self, timeout):
        if self.stops > 0:
            self.stops -= 1
            return "stopped"
        return "arrived"


def test_retry_waits_for_visible_wrists():
    p7 = load_p7_cfg()
    lim = limits(p7)
    center = [float(v) for v in p7["reach_targets"]["center"]]
    w = FakeWatcher(hide_until=time.monotonic() + 2.5)
    s = FakeServo(center, stops=1)
    try:
        assert ps.move_to(s, w, center, lim, "test") is True
    finally:
        w.stop.set()
    assert len(s.calls) == 2
    assert s.calls[1] - s.calls[0] >= ps.RETRY_SETTLE_S + ps.SEEN_HOLD_S - 0.1


def test_seat_guidance():
    assert ps.seat_guidance(0.86) is None and ps.seat_guidance(1.05) is None
    assert "back" in ps.seat_guidance(0.40)
    assert "closer" in ps.seat_guidance(1.20)
    assert "back" in ps.seat_guidance(0.80)
    assert "sit down" in ps.seat_guidance(0.48, standing=True)   # standing in front of the chair (2026-12-06)
    assert ps.seat_guidance(0.95) == ps.seat_guidance(0.95)       # stable text: no per-frame repeats


def test_is_standing():
    sit = {"l_sho": np.array([0, 1, 0.30]), "r_sho": np.array([0.3, 1, 0.30]),
           "l_knee": np.array([0, 0.6, -0.20]), "r_knee": np.array([0.3, 0.6, -0.20])}
    stand = {**sit, "l_sho": np.array([0, 1, 0.75]), "r_sho": np.array([0.3, 1, 0.75])}
    assert not ps.is_standing(sit) and ps.is_standing(stand)


def test_steady_body_survives_missing_keypoint_frames():
    w = FakeWatcher(hide_until=0)
    try:
        time.sleep(0.8)
        with w.lock:                                   # latest frame lacks r_sho (the 2026-12-06 crash)
            t, p = w.hist[-1]
            w.hist[-1] = (t, {k: v for k, v in p.items() if k != "r_sho"})
        b = ps.steady_body(w, ("l_sho", "r_sho"), window_s=1.0, timeout_s=2.0)
    finally:
        w.stop.set()
    assert b is not None and "r_sho" in b.points
