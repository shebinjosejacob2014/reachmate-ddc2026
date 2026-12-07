"""Regression tests for every arm failure of 2026-12-06, against the simulated arm (sim_arm.SimClient).

Run on the board (needs arm_p7_sdk for the Controller / JointMoveOptions types used by servo_stream).
"""
import json
import os
import sys
import time

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
pytest.importorskip("arm_p7_sdk")

from reachmate.motion.preflight_check import check, pose_problems  # noqa: E402
from reachmate.motion.servo_stream import ServoSession  # noqa: E402
from reachmate.motion.sim_arm import SimClient  # noqa: E402

CENTER = [90.0, -47.0, 0.0, -57.0, 90.0, -40.0, 0.0]
HARD = [[-170, 170], [-148, 48], [-170, 170], [-145, 5], [-170, 170], [-45, 45], [-90, 70]]


def estops(c):
    return c.estop_count


def no_estop(c_, why):
    c_.set_arm_emergency_stop(True)


# 1) 16 deg/s test: fixed 3 deg lag limit e-stopped normal lag -> limit is speed-aware; sessions stay <= 8 deg/s
def test_streamed_move_at_session_speed_follows_without_fault():
    c = SimClient(CENTER)
    with ServoSession(c, estop_fn=no_estop) as s:
        s.goto([95.0] + CENTER[1:], 8.0, 15.0)
        assert s.wait(10) == "arrived"
    assert estops(c) == 0


def test_session_speeds_stay_within_proven_limits():
    """Proven 2026-12-06: 18 deg/s follows at controller setting >= 1.05; near the person <= 6 deg/s."""
    from reachmate.coach import hand_init
    import p7_rehab_session as sess
    from reachmate.motion import servo_stream
    assert servo_stream.SERVO_SPEED_RAD_S >= 1.05
    assert sess.V_FAR <= 18.0 and max(sess.V_NEAR, hand_init.V_IN, hand_init.V_FINAL) <= 6.0


def test_fast_move_at_18_deg_s_follows_without_fault():
    c = SimClient(CENTER)
    with ServoSession(c, estop_fn=no_estop) as s:
        s.goto([117.0] + CENTER[1:], 18.0, 20.0)
        assert s.wait(10) == "arrived"
    assert estops(c) == 0


# 2) start pose 1.7 deg outside a limit e-stopped a parked arm -> refuse, no e-stop
def test_bad_start_pose_refuses_without_estop():
    c = SimClient([90.0, -47.0, 0.0, -57.0, 90.0, -42.7, 0.0])

    def guard(qc, qm):
        return ("estop", "J6 outside safe range") if qm[5] < -41 else None
    with pytest.raises(RuntimeError, match="refused"):
        with ServoSession(c, guard=guard, estop_fn=no_estop):
            pass
    assert estops(c) == 0


# 3) shadow mode: an e-stop verdict becomes "would e-stop" + gentle stop
def test_shadow_mode_records_and_stops_gently():
    c = SimClient(CENTER)
    t0 = {"t": None}

    def guard(qc, qm):                    # fires 0.6 s after the move starts (not during the start hold)
        return ("estop", "test keep-out") if t0["t"] and time.monotonic() - t0["t"] > 0.6 else None
    with ServoSession(c, guard=guard, estop_fn=no_estop, shadow=True) as s:
        t0["t"] = time.monotonic()
        s.goto([100.0] + CENTER[1:], 8.0, 15.0)
        r = s.wait(10)
        events = list(s.shadow_events)
    assert r == "stopped" and len(events) == 1 and estops(c) == 0


# 4) elbow beyond the SDK command clamp, near end stops, stretched -> preflight refuses (never e-stops)
def test_preflight_pose_rules():
    assert any("command range" in m for m in pose_problems([67.6, -147.7, 53.1, -145.0, 56.2, 20.1, 0.7], HARD))
    assert any("end stop" in m for m in pose_problems([90, -47, 0, -143.5, 90, -40, 0], HARD))
    assert any("stretched" in m for m in pose_problems([67.47, -123.19, 53.1, -120.0, 51.44, 18.21, -0.27], HARD))
    assert pose_problems(CENTER, HARD) == []


# 5) brake creep 0.65 deg after parking blocked every move -> tolerated up to 1.5 deg; bigger still refuses
def test_preflight_creep_tolerance(tmp_path):
    f = tmp_path / "last_stop.json"
    f.write_text(json.dumps({"deg": CENTER}))
    c = SimClient(CENTER)
    c.creep(1, 0.65)
    ok, msgs = check(c, HARD, str(f), 1.5)
    assert ok, msgs
    c.creep(1, 1.5)
    ok, msgs = check(c, HARD, str(f), 1.5)
    assert not ok and any("moved" in m for m in msgs)


def test_preflight_refuses_when_estopped(tmp_path):
    f = tmp_path / "last_stop.json"
    f.write_text(json.dumps({"deg": CENTER}))
    c = SimClient(CENTER)
    c.set_arm_emergency_stop(True)
    ok, msgs = check(c, HARD, str(f), 1.5)
    assert not ok and "e-stopped" in msgs[0]


# 6) covered wrist made the forearm read 135-170 mm (real 320) -> ignored; a real consistent move still stops
def _watcher(hist, ref, fore):
    from reachmate.perception import session_watch
    w = session_watch.SessionWatcher.__new__(session_watch.SessionWatcher)
    import threading
    w.lock = threading.Lock()
    w.hist = hist
    w.hand_keys, w.hand_ref, w.forearm_ref = ("l_wrist", "l_elbow"), np.array(ref), fore
    return w


def test_covered_wrist_artefact_ignored_real_move_stops():
    now = time.monotonic()
    elbow = np.array([0.0, 0.9, 0.2])
    ref = np.array([0.0, 0.6, 0.25])
    good = [(now - 0.6 + 0.03 * i, {"l_wrist": ref, "l_elbow": elbow}) for i in range(10)]
    bad_wrist = ref + np.array([0.15, 0.0, 0.0])             # jumped 15 cm, forearm now ~0.18 m
    bad_elbow = bad_wrist + np.array([0.0, 0.18, 0.0])
    art = [(now - 0.25 + 0.03 * i, {"l_wrist": bad_wrist, "l_elbow": bad_elbow}) for i in range(8)]
    w = _watcher(good + art, ref, 0.32)
    assert w._approach_problem(now) is None
    moved = ref + np.array([0.0, 0.0, -0.12])                 # real move: forearm length unchanged
    real = [(now - 0.25 + 0.03 * i, {"l_wrist": moved, "l_elbow": moved + (elbow - ref)}) for i in range(8)]
    w2 = _watcher(good + real, ref, float(np.linalg.norm(elbow - ref)))
    assert "hand moved" in (w2._approach_problem(now) or "")


# 7) planned move cannot be pre-empted (measured) - the simulator reproduces it
def test_sim_planned_move_not_preemptable():
    import math
    from arm_p7_sdk import Controller, JointMoveOptions
    c = SimClient(CENTER)
    c.switch_controller(Controller.planning_control)
    opts = JointMoveOptions(motion_type="ptp", velocity_scaling_factor=0.05, acceleration_scaling_factor=0.05,
                            blocking=False)
    assert c.move_joint([math.radians(a) for a in [110.0] + CENTER[1:]], opts)
    assert not c.move_joint([math.radians(a) for a in CENTER], opts)
