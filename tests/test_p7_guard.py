"""Watchdog logic for the first P7 motion (pure functions, no hardware)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.motion.p7_guard import Guard, joint_bands, lift_target, violation  # noqa: E402

P7_LIMITS = [[-170, 170], [-148, 48], [-170, 170], [-145, 5], [-170, 170], [-45, 45], [-90, 70]]
START_XYZ = (0.0017, 0.1777, 0.0158)
START_Q = (-0.6979, 0.0429, 0.7105, 0.0798)
START_DEG = [89.4, -71.1, -0.2, 4.0, -80.6, 11.8, -1.1]


def guard():
    return Guard.make(START_XYZ, START_DEG, P7_LIMITS, dz_m=0.02)


def test_lift_target_only_changes_z():
    xyz, q = lift_target(START_XYZ, START_Q, 0.02)
    assert xyz == pytest.approx((0.0017, 0.1777, 0.0358))
    assert q == START_Q


def test_lift_target_rejects_downward_or_large():
    with pytest.raises(ValueError):
        lift_target(START_XYZ, START_Q, -0.01)
    with pytest.raises(ValueError):
        lift_target(START_XYZ, START_Q, 0.06)


def test_band_keeps_1deg_from_limit():
    lo, hi = joint_bands(START_DEG, P7_LIMITS)[0]
    assert (lo, hi) == (-169, 169)


def test_band_for_joint_starting_near_limit_allows_half_degree():
    lo, hi = joint_bands(START_DEG, P7_LIMITS)[3]       # J4 starts at 4.0, hard limit 5
    assert hi == pytest.approx(4.5)


def test_start_state_is_ok():
    assert violation(guard(), START_XYZ, START_DEG) is None


def test_on_target_is_ok():
    assert violation(guard(), (0.0017, 0.1777, 0.0358), START_DEG) is None


def test_drop_below_start_triggers():
    assert "dropped" in violation(guard(), (0.0017, 0.1777, 0.0158 - 0.0025), START_DEG)


def test_overshoot_above_target_triggers():
    assert "above target" in violation(guard(), (0.0017, 0.1777, 0.0358 + 0.006), START_DEG)


def test_sideways_drift_triggers():
    assert "sideways" in violation(guard(), (0.0017 + 0.006, 0.1777, 0.025), START_DEG)


def test_j4_past_band_triggers():
    deg = list(START_DEG)
    deg[3] = 4.6
    assert "J4" in violation(guard(), START_XYZ, deg)


def test_missing_reading_triggers():
    assert "no reading" in violation(guard(), None, START_DEG)
    assert "no reading" in violation(guard(), START_XYZ, None)


# base rotation (J1 only): height, radius and the other joints must stay put
from reachmate.motion.p7_guard import RotationGuard, rotation_violation  # noqa: E402

ROT_XYZ = (-0.0019, 0.1792, 0.0216)
ROT_DEG = [89.91, -69.06, 0.34, 4.30, -80.57, 13.19, -1.31]


def rguard(dj1=-20.0):
    return RotationGuard.make(ROT_XYZ, ROT_DEG, P7_LIMITS, dj1)


def test_rotation_target_only_changes_j1():
    g = rguard()
    assert g.target_deg[0] == pytest.approx(69.91)
    assert g.target_deg[1:] == tuple(ROT_DEG[1:])


def test_rotation_too_large_or_outside_limits_rejected():
    with pytest.raises(ValueError):
        RotationGuard.make(ROT_XYZ, ROT_DEG, P7_LIMITS, 31.0)
    with pytest.raises(ValueError):
        RotationGuard.make(ROT_XYZ, [165.0] + ROT_DEG[1:], P7_LIMITS, 10.0)


def test_rotation_start_and_target_ok():
    g = rguard()
    assert rotation_violation(g, ROT_XYZ, ROT_DEG) is None
    deg = [69.91] + ROT_DEG[1:]
    assert rotation_violation(g, (0.0613, 0.1684, 0.0216), deg) is None   # same radius, rotated


def test_rotation_drop_triggers():
    assert "dropped" in rotation_violation(rguard(), (-0.0019, 0.1792, 0.0216 - 0.0025), ROT_DEG)


def test_rotation_other_joint_moving_triggers():
    deg = list(ROT_DEG)
    deg[3] += 1.2
    assert "J4" in rotation_violation(rguard(), ROT_XYZ, deg)


def test_rotation_j1_overshoot_or_wrong_way_triggers():
    assert "J1" in rotation_violation(rguard(), ROT_XYZ, [68.5] + ROT_DEG[1:])    # past target
    assert "J1" in rotation_violation(rguard(), ROT_XYZ, [91.2] + ROT_DEG[1:])    # wrong way


def test_rotation_radius_change_triggers():
    assert "radius" in rotation_violation(rguard(), (-0.0019, 0.1860, 0.0216), ROT_DEG)


# single joint move (any joint): never lower, other joints still, moving joint bounded
from reachmate.motion.p7_guard import JointGuard, joint_violation  # noqa: E402

JG_XYZ = (-0.0016, 0.1758, 0.0196)
JG_DEG = [89.85, -69.51, 0.31, 4.64, -80.61, 13.21, -1.31]


def jguard(joint=4, delta=-2.0):
    return JointGuard.make(JG_XYZ, JG_DEG, P7_LIMITS, joint, delta)


def test_joint_target_only_changes_that_joint():
    g = jguard()
    assert g.target_deg[3] == pytest.approx(2.64)
    assert g.target_deg[:3] == tuple(JG_DEG[:3]) and g.target_deg[4:] == tuple(JG_DEG[4:])


def test_joint_target_past_limit_rejected():
    with pytest.raises(ValueError, match="J4"):
        JointGuard.make(JG_XYZ, JG_DEG, P7_LIMITS, 4, +1.0)        # +5.64 > 5 - 1 clearance
    with pytest.raises(ValueError):
        JointGuard.make(JG_XYZ, JG_DEG, P7_LIMITS, 8, -1.0)        # no J8
    with pytest.raises(ValueError):
        JointGuard.make(JG_XYZ, JG_DEG, P7_LIMITS, 4, -31.0)       # too big


def test_joint_rise_is_allowed_drop_is_not():
    g = jguard()
    deg = list(JG_DEG)
    deg[3] = 3.0
    assert joint_violation(g, (0.0, 0.17, 0.0296), deg) is None                 # 10 mm higher: fine
    assert "floor" in joint_violation(g, (0.0, 0.17, 0.0196 - 0.0025), deg)


def test_joint_other_joint_moving_triggers():
    deg = list(JG_DEG)
    deg[1] -= 1.2
    assert "J2" in joint_violation(jguard(), JG_XYZ, deg)


def test_joint_wrong_way_or_overshoot_triggers():
    deg = list(JG_DEG)
    deg[3] = 4.9
    assert "J4" in joint_violation(jguard(), JG_XYZ, deg)    # wrong way (start 4.64 + 0.2 slack)
    deg[3] = 1.4
    assert "J4" in joint_violation(jguard(), JG_XYZ, deg)    # past target 2.64 by > 1 deg


def test_joint_missing_reading_triggers():
    assert "no reading" in joint_violation(jguard(), None, JG_DEG)


# explicit descent: flange may go down, but never below a floor the operator sets
def test_joint_floor_allows_descent_to_floor_only():
    g = JointGuard.make((0.0, 0.30, 0.0741), JG_DEG, P7_LIMITS, 4, -1.0, floor_z=0.017)
    assert g.min_z == pytest.approx(0.017)
    deg = list(JG_DEG)
    deg[3] = 4.0
    assert joint_violation(g, (0.0, 0.19, 0.020), deg) is None              # 54 mm lower, above floor
    assert "floor" in joint_violation(g, (0.0, 0.19, 0.0165), deg)


def test_joint_default_floor_is_start_minus_tolerance():
    assert jguard().min_z == pytest.approx(0.0196 - 0.002)


def test_joint_floor_above_start_rejected():
    with pytest.raises(ValueError, match="floor"):
        JointGuard.make(JG_XYZ, JG_DEG, P7_LIMITS, 4, -1.0, floor_z=0.030)


# gravity compensation (hand guiding): auto-brake on floor, joint-limit approach, runaway speed
from reachmate.motion.p7_guard import gc_violation  # noqa: E402

GC_DEG = [89.83, -69.54, 0.30, 3.92, -80.64, 13.19, -1.32]
GC_XYZ = (-0.0015, 0.1805, 0.0207)
ZERO_VEL = [0.0] * 7


def test_gc_still_ok():
    assert gc_violation(GC_XYZ, GC_DEG, ZERO_VEL, P7_LIMITS, floor_z=0.010) is None


def test_gc_below_floor_brakes():
    assert "floor" in gc_violation((0, 0.18, 0.009), GC_DEG, ZERO_VEL, P7_LIMITS, floor_z=0.010)


def test_gc_joint_near_limit_brakes():
    deg = list(GC_DEG)
    deg[3] = 4.6                                       # J4 0.4 deg from +5
    assert "J4" in gc_violation(GC_XYZ, deg, ZERO_VEL, P7_LIMITS, floor_z=0.010)


def test_gc_runaway_speed_brakes():
    vel = list(ZERO_VEL)
    vel[1] = 1.25                                      # fast hand guiding (seen 2026-12-05): allowed
    assert gc_violation(GC_XYZ, GC_DEG, vel, P7_LIMITS, floor_z=0.010) is None
    vel[1] = 2.2                                       # rad/s: runaway
    assert "speed" in gc_violation(GC_XYZ, GC_DEG, vel, P7_LIMITS, floor_z=0.010)


def test_gc_missing_reading_brakes():
    assert "no reading" in gc_violation(None, GC_DEG, ZERO_VEL, P7_LIMITS, floor_z=0.010)


# joint sweep planning: chunked targets and a look-ahead height check
from reachmate.motion.p7_guard import height_ok_for_next, sweep_chunks, sweep_ends  # noqa: E402


def test_sweep_chunks_reach_target_in_steps():
    assert sweep_chunks(0.0, 25.0, 10.0) == [10.0, 20.0, 25.0]
    assert sweep_chunks(0.0, -25.0, 10.0) == [-10.0, -20.0, -25.0]
    assert sweep_chunks(5.0, 5.0, 10.0) == []


def test_sweep_ends_keep_margin_from_limits():
    assert sweep_ends([-45, 45], 5.0) == (-40.0, 40.0)
    assert sweep_ends([-145, 5], 5.0) == (-140.0, 0.0)


def test_height_ok_for_next_uses_trend():
    assert height_ok_for_next(0.200, 0.190, floor_z=0.05, margin_m=0.03)        # falling slowly
    assert not height_ok_for_next(0.120, 0.090, floor_z=0.05, margin_m=0.03)    # next ~60 mm < 80
    assert not height_ok_for_next(0.100, 0.075, floor_z=0.05, margin_m=0.03)    # already under 80
    assert height_ok_for_next(0.090, 0.120, floor_z=0.05, margin_m=0.03)        # rising


def test_joint_starting_on_limit_may_move_away():
    deg = [89.84, -69.67, 0.3, -33.96, -80.6, 45.0, -1.78]
    xyz = (-0.0061, 0.3612, 0.1449)
    g = JointGuard.make(xyz, deg, P7_LIMITS, 6, -15.0, floor_z=0.05)
    assert joint_violation(g, xyz, deg) is None                       # start state accepted
    assert "J6" in joint_violation(g, xyz, deg[:5] + [45.3, deg[6]])  # further into the limit: no
    lo, hi = joint_bands(deg, P7_LIMITS)[5]                            # hold-check band
    assert lo <= 45.0 <= hi and hi <= 45.2


# move completion from ANGLES, not the reported velocity field (which reads ~0.0024 rad/s on every
# joint while holding in planning mode - right at the old 0.003 threshold)
from reachmate.motion.p7_guard import is_settled  # noqa: E402


def _samples(values, dt=0.02, t0=0.0):
    return [(t0 + k * dt, v) for k, v in enumerate(values)]


def test_settled_when_angle_flat_for_window_and_near_target():
    s = _samples([70.28] * 60)                       # 1.2 s flat, 0.07 deg from target
    assert is_settled(s, target=70.21, window_s=1.0, still_deg=0.02, near_deg=0.3)


def test_not_settled_while_moving():
    s = _samples([70.0 + 0.05 * k for k in range(60)])
    assert not is_settled(s, target=72.0, window_s=1.0, still_deg=0.02, near_deg=0.3)


def test_not_settled_if_flat_but_far_from_target():
    s = _samples([75.0] * 60)
    assert not is_settled(s, target=70.21, window_s=1.0, still_deg=0.02, near_deg=0.3)


def test_not_settled_before_window_filled():
    s = _samples([70.21] * 20)                       # only 0.4 s of data
    assert not is_settled(s, target=70.21, window_s=1.0, still_deg=0.02, near_deg=0.3)


def test_settled_ignores_tiny_jitter():
    s = _samples([70.21 + (0.005 if k % 2 else -0.005) for k in range(60)])
    assert is_settled(s, target=70.21, window_s=1.0, still_deg=0.02, near_deg=0.3)


def test_joint_guard_large_move_needs_explicit_max_delta():
    deg = [90.0, -69.33, 0.39, -33.16, -80.65, 29.98, -1.76]
    xyz = (-0.006, 0.373, 0.148)
    with pytest.raises(ValueError):
        JointGuard.make(xyz, deg, P7_LIMITS, 1, 75.0, floor_z=0.05)            # default cap 30
    g = JointGuard.make(xyz, deg, P7_LIMITS, 1, 75.0, floor_z=0.05, max_delta_deg=340.0)
    assert g.target_deg[0] == pytest.approx(165.0)
    assert g.bands[0] == pytest.approx((89.8, 166.0))


def test_hold_drift_flags_any_joint_beyond_tolerance():
    from reachmate.motion.p7_guard import hold_drift
    start = [90.0, -50.0, 0.0, -40.0, -80.0, 0.0, 0.0]
    assert hold_drift(start, [90.1, -50.2, 0.0, -40.3, -80.0, 0.4, 0.0], 0.5) is None
    msg = hold_drift(start, [90.0, -50.0, 0.0, -40.0, -79.3, 0.0, 0.0], 0.5)
    assert "J5" in msg and "0.70" in msg


def test_moved_since_stop_compares_recorded_pose():
    from reachmate.motion.p7_guard import moved_since_stop
    rec = [90.0, -50.0, 0.0, -40.0, -80.0, 0.0, 0.0]
    assert moved_since_stop(rec, [90.2, -50.0, 0.0, -40.0, -80.0, 0.0, 0.0], 0.5) is None
    assert "J6" in moved_since_stop(rec, [90.0, -50.0, 0.0, -40.0, -80.0, 9.1, 0.0], 0.5)
    assert moved_since_stop(None, rec, 0.5) is not None          # no record: unknown, treat as moved


def test_escape_limits_only_relaxes_the_end_the_joint_sits_at():
    from reachmate.motion.p7_guard import escape_limits, gc_violation
    lim = [[-170, 170]] + [[-90, 90]] * 6
    deg = [169.8] + [0.0] * 6
    esc = escape_limits(deg, lim)
    assert esc[0][0] == -170 and esc[0][1] > 170 and esc[1:] == [[-90, 90]] * 6
    ok = [0, 0, 0.5]
    assert gc_violation(ok, deg, [0.0] * 7, esc, 0.0) is None                      # at start: allowed
    assert gc_violation(ok, [160.0] + deg[1:], [0.0] * 7, esc, 0.0) is None        # moved away: allowed
    assert gc_violation(ok, [170.0] + deg[1:], [0.0] * 7, esc, 0.0) is not None    # further in: brakes


def test_escape_limits_no_change_away_from_limits():
    from reachmate.motion.p7_guard import escape_limits
    lim = [[-170, 170]] * 7
    assert escape_limits([0.0] * 7, lim) == lim


def test_near_limits_warning_band():
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
    from p7_gravity_comp import near_limits
    lim = [[-170, 170], [-148, 48], [-170, 170], [-145, 5], [-170, 170], [-45, 45], [-90, 70]]
    assert near_limits([0, 0, 0, -138.0, 0, 0, 0], lim, 10.0) == "J4 -138.0 (limit -145)"
    assert near_limits([0, 0, 0, -100.0, 0, 0, 0], lim, 10.0) == ""


def test_escape_limits_near_start_allows_small_sag():
    from reachmate.motion.p7_guard import escape_limits, gc_violation
    lim = [[-170, 170]] * 3 + [[-145, 5]] + [[-170, 170]] * 3
    deg = [0, 0, 0, -143.7, 0, 0, 0]
    esc = escape_limits(deg, lim)
    ok = [0, 0, 0.5]
    assert gc_violation(ok, [0, 0, 0, -144.65, 0, 0, 0], [0.0] * 7, esc, 0.0) is None   # sagged 0.95 deg: ok
    assert gc_violation(ok, [0, 0, 0, -144.95, 0, 0, 0], [0.0] * 7, esc, 0.0) is not None  # 0.05 from stop
