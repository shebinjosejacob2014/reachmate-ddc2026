"""Preflight before any arm motion: every problem REFUSES with a plain message (arm stays braked), never e-stops.

Each rule comes from a failure seen on 2026-12-06:
  - SDK servo command limits: J4 sat at -145 deg, beyond the -139.77 clamp -> first setpoint would jump ~5 deg
  - near a joint end stop (within NEAR_STOP_DEG): floating/streaming there tripped limit checks repeatedly
  - stretched pose (flange > STRETCHED_M out): brakes slipped, the arm sank toward the table
  - moved since the last controlled stop by more than the creep tolerance (p7_first_motion.MOVED_TOL_DEG)
  - not IDLE / motor errors / e-stop latched
"""
from __future__ import annotations

import json
import math
from typing import List, Sequence, Tuple

SDK_CMD_LIMITS_DEG = [(-169.77, 169.77), (-147.77, 47.77), (-169.77, 169.77), (-139.77, 9.77), (-169.77, 169.77),
                      (-44.77, 44.77), (-89.77, 69.77)]     # arm_p7_sdk 1.2.8 command limits on the event arm
CMD_MARGIN_DEG = 0.5
NEAR_STOP_DEG = 3.0
STRETCHED_M = 0.55


def pose_problems(deg: Sequence[float], hard_limits: Sequence[Sequence[float]]) -> List[str]:
    """Problems of the current pose itself (pure)."""
    from reachmate.motion.p7_kinematics import fk_points

    out = []
    for i, (a, (lo, hi)) in enumerate(zip(deg, SDK_CMD_LIMITS_DEG), start=1):
        if a < lo + CMD_MARGIN_DEG or a > hi - CMD_MARGIN_DEG:
            out.append(f"J{i}={a:.1f} is outside the arm's command range [{lo}, {hi}]: rescue with "
                       "tools/p7_rescue_park.py (planned move), not a session")
    for i, (a, (lo, hi)) in enumerate(zip(deg, hard_limits), start=1):
        if a - lo < NEAR_STOP_DEG or hi - a < NEAR_STOP_DEG:
            out.append(f"J{i}={a:.1f} is within {NEAR_STOP_DEG:.0f} deg of its end stop [{lo}, {hi}]")
    f = fk_points(deg)["flange"]
    reach = math.hypot(f[0], f[1])
    if reach > STRETCHED_M:
        out.append(f"arm stretched out ({100 * reach:.0f} cm): fold it toward the center first")
    return out


def check(c, hard_limits, last_stop_file: str, moved_tol_deg: float) -> Tuple[bool, List[str]]:
    """(ok, messages). Reads the arm only."""
    msgs = []
    s, m = c.get_service_state(), c.get_arm_motor_state()
    if s is None or not s.valid:
        return False, ["arm not answering"]
    if s.fsm_state == "EMERGENCY_STOPPED":
        return False, ["arm is e-stopped: recovery needed (hold the wrist, clear, 5 s gravity compensation)"]
    if s.fsm_state != "IDLE":
        msgs.append(f"arm not idle ({s.fsm_state})")
    if m is None or any(m.error_ids):
        msgs.append(f"motor errors {None if m is None else m.error_ids}")
    deg = [math.degrees(a) for a in c.get_arm_joint_state().angles]
    msgs += pose_problems(deg, hard_limits)
    try:
        rec = json.load(open(last_stop_file))["deg"]
        d = max(abs(a - b) for a, b in zip(rec, deg))
        if d > moved_tol_deg:
            msgs.append(f"arm moved {d:.1f} deg since it was last parked (more than {moved_tol_deg} deg creep): "
                        "hold the wrist and run a 5 s gravity-compensation reset")
    except (OSError, ValueError, KeyError):
        msgs.append("no record of the last controlled stop: hold the wrist and run a 5 s reset")
    return (not msgs), msgs
