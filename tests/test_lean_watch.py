"""Live posture warnings during a reach: trunk lean beyond the gate and shoulder hiking beyond 10 cm raise the red
banner (lean_warning) with the right text; small movements do not."""
import os
import sys
import threading
import time

import numpy as np

sys.path[:0] = [os.path.join(os.path.dirname(__file__), ".."), os.path.join(os.path.dirname(__file__), "..", "tools")]
import p7_rehab_session as ps  # noqa: E402

L0, R0 = np.array([0.0, 0.9, 0.30]), np.array([0.34, 0.9, 0.30])


class Live:
    def __init__(self):
        self.s = {}

    def set(self, **kw):
        self.s.update(kw)


class W:
    def __init__(self):
        self.lean, self.hike, self.hist, self.lock = 0.0, 0.0, [], threading.Lock()
        self.stop = threading.Event()
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while not self.stop.is_set():
            now = time.monotonic()
            shift = np.array([0.0, -self.lean, 0.0])
            p = {"l_sho": L0 + shift + np.array([0, 0, self.hike]), "r_sho": R0 + shift}
            with self.lock:
                self.hist = [h for h in self.hist if h[0] > now - 12] + [(now, p)]
            time.sleep(1 / 30)

    def history(self):
        with self.lock:
            return list(self.hist)


def _run(lean, hike):
    w, live = W(), Live()
    time.sleep(1.6)                                   # rest history before the cue
    lw = ps.LeanWatch(w, (L0 + R0) / 2, live, 0.05, "l").start()
    time.sleep(0.4)
    w.lean, w.hike = lean, hike
    time.sleep(1.2)
    state = dict(live.s)
    lw.stop()
    w.stop.set()
    return state


def test_lean_beyond_gate_warns():
    s = _run(lean=0.08, hike=0.0)
    assert s.get("lean_warning") is True and "lean" in s.get("warn_text", "").lower()


def test_big_shoulder_hike_warns():
    s = _run(lean=0.0, hike=0.12)
    assert s.get("lean_warning") is True and "shoulder" in s.get("warn_text", "").lower()


def test_small_movements_do_not_warn():
    s = _run(lean=0.02, hike=0.04)
    assert not s.get("lean_warning")
