"""Stateful touch detector for the servo-mode hold (data: logs/touch/servo_*.csv, 2026-12-06).

Observed while the arm holds still in servo streaming mode:
  - rest noise: J1-J4 sigma ~0.015, max ~0.14
  - a touch on the gripper: J2 dips NEGATIVE (light tap -0.8..-3, firm -3..-7) for 0.2-0.6 s
  - after release: J2 rebounds POSITIVE +0.5..+0.75 and stays offset for ~1-2 s (false touches before)
  - slow steady offsets (e.g. J1 -0.5 for 15 s) that are not touches
Rule:
  - resting level follows slowly (time constant FOLLOW_TAU_S) while not touching -> steady offsets absorbed
  - J2 counts only in the push direction (delta <= -thr2); J1/J3/J4 count both ways but need >= OTHER_MIN
  - CONSECUTIVE samples over threshold = touch; release when all below RELEASE_FRAC of thresholds;
    REFRACTORY_S after a release: no new touch while the level re-settles (fast follow absorbs the rebound)
"""
from __future__ import annotations

from typing import Optional, Sequence

from reachmate.motion.p7_touch import Baseline

J2 = 1                     # index in the watched joints (J1..J4)
PUSH_SIGN = -1.0
OTHER_MIN = 1.0
CONSECUTIVE = 3
RELEASE_FRAC = 0.6
FOLLOW_TAU_S = 1.0
REFRACTORY_S = 0.6
FAST_TAU_S = 0.15
RATE_HZ = 50.0


class TouchDetector:
    def __init__(self, base: Baseline, joints: Sequence[int] = (0, 1, 2, 3)):
        self.joints = tuple(joints)
        self.level = list(base.mean)
        self.thr = [t if i == J2 else max(OTHER_MIN, t) for i, t in enumerate(base.threshold)]
        self.run = 0
        self.in_touch = False
        self.refractory = 0
        self.count = 0
        self.peak = 0.0
        self.a_slow = 1.0 / (FOLLOW_TAU_S * RATE_HZ)
        self.a_fast = 1.0 / (FAST_TAU_S * RATE_HZ)

    def deltas(self, row: Sequence[float]):
        return [row[j] - m for j, m in zip(self.joints, self.level)]

    def score(self, ds) -> float:
        s = []
        for i, (d, t) in enumerate(zip(ds, self.thr)):
            s.append(max(0.0, PUSH_SIGN * d) / t if i == J2 else abs(d) / t)
        return max(s)

    def update(self, row: Sequence[float]) -> Optional[str]:
        """Feed one effort row (all 7 joints). Returns 'touch' on the sample a touch is confirmed, else None."""
        ds = self.deltas(row)
        sc = self.score(ds)
        self.peak = max(self.peak, sc)
        if self.in_touch:
            if all(abs(d) < RELEASE_FRAC * t for d, t in zip(ds, self.thr)) or sc < RELEASE_FRAC:
                self.in_touch = False
                self.refractory = int(REFRACTORY_S * RATE_HZ)
            return None
        if self.refractory > 0:
            self.refractory -= 1
            self.level = [m + self.a_fast * d for m, d in zip(self.level, ds)]
            self.run = 0
            return None
        self.run = self.run + 1 if sc >= 1.0 else 0
        if self.run >= CONSECUTIVE:
            self.in_touch, self.run = True, 0
            self.count += 1
            return "touch"
        if sc < 0.5:                              # follow only while clearly quiet
            self.level = [m + self.a_slow * d for m, d in zip(self.level, ds)]
        return None


# ---------------------------------------------------------------------------------------------------------------
# Pose-independent version: joint effort deltas -> force at the fingertips (Jacobian), projected on the gripper
# axis. A patient's touch pushes the gripper back along its axis at ANY pose (per-joint rules fail: at 'right'
# the push loads J1, at 'center' J2). Data 2026-12-06: rest sigma 0.04-0.09, touches 1.4..17 (effort units).
SIGNAL_MIN = 0.6           # threshold floor on the axial signal
SIGNAL_K = 8.0             # threshold = max(SIGNAL_MIN, k * rest sigma) ...
SIGNAL_CAP = 1.0           # ... capped: a disturbed baseline (touching while measured) gave 2-11, taps are 1.4-17
EDGE_WINDOW_S = 0.5      # a tap rises within this
MAX_TOUCH_S = 1.2         # a press longer than this is released anyway (re-armed for the next one)
RELEASE_DROP = 0.3        # released once the signal fell this fraction of the tap below its peak
REST_WINDOW_S = 2.0       # resting level = median of recent quiet samples
REBOUND_TOL = 0.2         # undershoot below the resting level ignored beyond this
AXIAL_JOINTS = (0, 1, 2, 3)   # J1-J4 only: wrist efforts (J5/J6) stay offset after a touch -> stuck "in touch"


def axial_weights(deg) -> "list[float]":
    """w (len 6): touch signal = sum_j w_j * effort_delta_j; positive = pushed back toward the arm.
    Only AXIAL_JOINTS get a weight (force estimated from the big joints)."""
    import numpy as np

    from reachmate.motion.p7_ik import gripper_axis
    from reachmate.motion.p7_kinematics import fk_points

    h = 0.05
    p0 = fk_points(deg)["fingertips"]
    J = np.zeros((3, len(AXIAL_JOINTS)))
    for c, j in enumerate(AXIAL_JOINTS):
        dq = list(deg)
        dq[j] += h
        J[:, c] = (fk_points(dq)["fingertips"] - p0) / np.radians(h)
    wj = np.linalg.pinv(J.T).T @ gripper_axis(deg)
    w = [0.0] * 6
    for c, j in enumerate(AXIAL_JOINTS):
        w[j] = float(wj[c])
    return w


class AxialTouchDetector:
    """Rising-edge detector on the axial push signal.

    A tap = the signal rises >= thr above its minimum of the previous EDGE_WINDOW_S, for CONSECUTIVE samples.
    Steady offsets (the arm keeps a residual push after a touch, ~+0.8..1.0) and slow drift do not form edges.
    Release once the peak has clearly passed (dropped RELEASE_DROP of the tap, >= half a threshold) or after
    MAX_TOUCH_S (light taps leave a residual push above half-way, which used to swallow the next tap);
    then a short refractory.
    """

    def __init__(self, rest_rows, deg):
        import statistics
        from collections import deque

        self.w = axial_weights(deg)
        sig = [self._raw(r) for r in rest_rows]
        self.level = statistics.median(sig)
        mad = 1.4826 * statistics.median([abs(x - self.level) for x in sig])
        self.disturbed = SIGNAL_K * mad > SIGNAL_CAP     # someone touching / arm settling during the baseline
        self.thr = min(SIGNAL_CAP, max(SIGNAL_MIN, SIGNAL_K * mad))
        self.buf = deque(maxlen=int(EDGE_WINDOW_S * RATE_HZ))
        self.rest = deque(maxlen=int(REST_WINDOW_S * RATE_HZ))      # recent quiet samples -> resting level
        self.run, self.in_touch, self.refractory, self.count, self.peak = 0, False, 0, 0, 0.0
        self.t_in, self.pre, self.top = 0, 0.0, 0.0

    def _raw(self, row) -> float:
        return float(sum(w * row[j] for j, w in enumerate(self.w)))

    def signal(self, row) -> float:
        return self._raw(row) - self.level

    def ref(self) -> float:
        """Reference for a rise: the recent minimum, but never below the resting level (rebound undershoot)."""
        import statistics

        lo = min(self.buf) if self.buf else 0.0
        base = statistics.median(self.rest) if len(self.rest) >= 10 else 0.0
        return max(lo, base - REBOUND_TOL)

    def edge(self, x: float) -> float:
        return x - self.ref()

    def update(self, row) -> Optional[str]:
        x = self.signal(row)
        if self.in_touch:
            self.t_in += 1
            self.top = max(self.top, x)
            fell = self.top - x >= max(RELEASE_DROP * (self.top - self.pre), 0.5 * self.thr)   # peak has passed
            if fell or self.t_in > MAX_TOUCH_S * RATE_HZ:
                self.in_touch = False
                self.refractory = int(REFRACTORY_S * RATE_HZ)
                self.buf.clear()
            return None
        if self.refractory > 0:
            self.refractory -= 1
            if self.refractory == 0:          # re-reference at the settled post-touch level (offset/rebound)
                self.buf.clear()
                self.rest.clear()
                self.rest.extend([x] * 10)
            self.buf.append(x)
            return None
        e = self.edge(x)
        if e < 0.3 * self.thr:
            self.rest.append(x)
        self.peak = max(self.peak, e / self.thr)
        self.run = self.run + 1 if e >= self.thr else 0
        if self.run >= CONSECUTIVE:
            self.in_touch, self.run, self.t_in = True, 0, 0
            self.pre, self.top = self.ref(), x
            self.count += 1
            self.buf.append(x)
            return "touch"
        self.buf.append(x)
        return None
