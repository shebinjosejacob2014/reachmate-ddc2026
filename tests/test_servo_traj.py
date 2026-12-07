"""Streamed setpoint generator: limits, arrival, stop, re-aim."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.motion.servo_traj import TrajState, step, stopping_distance, time_to_reach  # noqa: E402

DT, VMAX, AMAX = 0.02, 10.0, 20.0
A = (90.0, -47.0, 0.0, -57.0, -90.0, 40.0, 0.0)
B = (117.0, -48.0, 0.0, -58.0, -90.0, 40.0, 0.0)


def run(s, goal, n):
    out = [s]
    for _ in range(n):
        s = step(s, goal, DT, VMAX, AMAX)
        out.append(s)
    return out


def test_reaches_goal_exactly_and_at_rest():
    tr = run(TrajState(q=A), B, 400)
    assert tr[-1].q == B and tr[-1].speed == 0.0


def test_speed_and_accel_limits_respected():
    tr = run(TrajState(q=A), B, 400)
    prev_v = 0.0
    for a, b in zip(tr, tr[1:]):
        dq = max(abs(x - y) for x, y in zip(a.q, b.q)) / DT
        assert dq <= VMAX + 1e-6
        v = dq
        assert abs(v - prev_v) / DT <= AMAX * 1.05 + 1e-6
        prev_v = v


def test_moves_on_straight_joint_line():
    tr = run(TrajState(q=A), B, 50)
    for s in tr[1:]:
        f = (s.q[0] - A[0]) / (B[0] - A[0])
        for j in range(7):
            assert s.q[j] == pytest.approx(A[j] + f * (B[j] - A[j]), abs=1e-6)


def test_duration_matches_trapezoid():
    tr = run(TrajState(q=A), B, 1000)
    n = next(i for i, s in enumerate(tr) if s.q == B)
    assert n * DT == pytest.approx(time_to_reach(27.0, VMAX, AMAX), abs=0.1)


def test_stop_brakes_within_stopping_distance_on_same_line():
    s = run(TrajState(q=A), B, 60)[-1]            # cruising at vmax
    assert s.speed == pytest.approx(VMAX)
    q0, v0 = s.q, s.speed
    tr = run(s, None, 100)
    end = tr[-1]
    assert end.speed == 0.0
    travel = max(abs(x - y) for x, y in zip(end.q, q0))
    assert travel <= stopping_distance(v0, AMAX) + 1e-6
    f = (end.q[0] - A[0]) / (B[0] - A[0])
    assert 0 < f < 1
    assert end.q[1] == pytest.approx(A[1] + f * (B[1] - A[1]), abs=1e-6)
    assert run(end, None, 5)[-1].q == end.q        # stays put


def test_stop_from_rest_is_noop():
    s = TrajState(q=A)
    assert step(s, None, DT, VMAX, AMAX).q == A


def test_reaim_keeps_motion_continuous():
    s = run(TrajState(q=A), B, 40)[-1]
    goal2 = tuple(x + 5.0 if i == 3 else x for i, x in enumerate(B))
    s2 = step(s, goal2, DT, VMAX, AMAX)
    dq = max(abs(x - y) for x, y in zip(s.q, s2.q)) / DT
    assert dq <= VMAX + 1e-6 and dq > 0
    assert run(s2, goal2, 600)[-1].q == goal2


def test_short_move_never_overshoots():
    g = tuple(x + (0.3 if i == 0 else 0.0) for i, x in enumerate(A))
    tr = run(TrajState(q=A), g, 100)
    assert all(s.q[0] <= g[0] + 1e-9 for s in tr)
    assert tr[-1].q == g


# ---------------- S-curve (jerk-limited) ----------------
from reachmate.motion.servo_traj import step_smooth  # noqa: E402

JMAX = 40.0


def run_s(s, goal, n):
    out = [s]
    for _ in range(n):
        s = step_smooth(s, goal, DT, VMAX, AMAX, JMAX)
        out.append(s)
    return out


def test_smooth_reaches_goal_at_rest_without_overshoot():
    tr = run_s(TrajState(q=A), B, 800)
    assert tr[-1].q == B and tr[-1].speed == 0.0
    assert all(x.q[0] <= B[0] + 1e-9 for x in tr)


def test_smooth_limits_speed_accel_jerk():
    tr = run_s(TrajState(q=A), B, 800)
    for x, y in zip(tr, tr[1:]):
        assert y.speed <= VMAX + 1e-9 and abs(y.acc) <= AMAX + 1e-9
        if y.direction:                         # not the final snap
            assert abs(y.acc - x.acc) <= JMAX * DT + 1e-9


def test_smooth_stop_comes_to_rest_on_the_line():
    s = run_s(TrajState(q=A), B, 120)[-1]
    tr = run_s(s, None, 300)
    assert tr[-1].speed == 0.0 and run_s(tr[-1], None, 5)[-1].q == tr[-1].q
    f = (tr[-1].q[0] - A[0]) / (B[0] - A[0])
    assert 0 < f < 1 and tr[-1].q[1] == pytest.approx(A[1] + f * (B[1] - A[1]), abs=1e-6)
    for x, y in zip(tr, tr[1:]):
        if y.direction:
            assert abs(y.acc - x.acc) <= JMAX * DT + 1e-9


def test_smooth_short_move():
    g = tuple(x + (0.3 if i == 0 else 0.0) for i, x in enumerate(A))
    tr = run_s(TrajState(q=A), g, 300)
    assert tr[-1].q == g and all(x.q[0] <= g[0] + 1e-9 for x in tr)
