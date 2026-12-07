#!/usr/bin/env python3
"""Rescue a sagged arm (shoulder/elbow pinned at their end stops) to night_park with PLANNED moves.

Why planned, not streamed: the elbow sits beyond the SDK's servo command clamp (J4 -139.77 deg for this arm),
so the first streamed setpoint would be clamped and jump ~5 deg. The arm's own planner starts from the measured
state; if it refuses the start, nothing moves.
Route (both legs path-checked on the model: floor, self, clear box, joint ranges):
  1. lift: J2 +WAYPOINT_J2_DEG and J4 to WAYPOINT_J4_DEG (inside the clamp), other joints unchanged
  2. night_park
  python tools/p7_rescue_park.py          # dry run: path checks only
  python tools/p7_rescue_park.py --yes    # 5% speed planned legs, runtime model checks, e-stop on violation
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7_first_motion import (Guard, HOLD_CHECK_S, load_p7_cfg, log, preflight, read_state,  # noqa: E402
                             require_fsm, require_not_moved, to_idle, watch)
from reachmate.motion.p7_motion_plan import path_problem  # noqa: E402
from p7_random_motion import approach_limits, run_segment, segment_limits  # noqa: E402
from p7_servo_test import limits  # noqa: E402

WAYPOINT_J2_DEG = 40.0
WAYPOINT_J4_DEG = -138.0
SPEED = 0.05


def route(deg0, p7, lim):
    lift = list(deg0)
    lift[1] += WAYPOINT_J2_DEG
    lift[3] = WAYPOINT_J4_DEG
    park = [float(v) for v in p7["named_poses"]["night_park"]]
    legs = [("lift", deg0, lift), ("night_park", lift, park)]
    for name, a, b in legs:
        why = path_problem(a, b, approach_limits(a, lim, b))
        if why:
            raise SystemExit(f"{name} rejected: {why}")
    return legs


def main():
    from arm_p7_sdk import AirbotClient, Controller

    p7 = load_p7_cfg()
    lim = limits(p7)
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-rescue") as c:
        preflight(c)
        xyz0, _, deg0, _ = read_state(c)
        legs = route(deg0, p7, lim)
        for name, a, b in legs:
            log.info("%-10s -> %s", name, " ".join(f"{v:7.1f}" for v in b))
        log.info("both legs path-checked")
        if "--yes" not in sys.argv:
            return
        if not c.acquire_control(lease_ms=15000, renew_period_s=5.0):
            raise SystemExit("could not acquire control")
        stopped = False
        try:
            require_not_moved(c)
            if not c.switch_controller(Controller.planning_control, timeout_ms=5000):
                raise SystemExit("switch to planning_control failed")
            require_fsm(c, "PLANNING_CONTROL")
            hold = Guard.make(xyz0, deg0, load_p7_cfg()["joint_limits_deg"], dz_m=0.001)
            ok, _, drop = watch(c, hold, HOLD_CHECK_S)
            log.info("hold check after brake release: ok=%s max drop %.1f mm", ok, 1000 * drop)
            if not ok:
                stopped = True
                return
            for name, a, b in legs:
                if not run_segment(c, a, b, SPEED, segment_limits(lim, a)):
                    stopped = True
                    log.error("stopped during %s", name)
                    return
                log.info("%s done", name)
            log.info("parked at night_park")
        finally:
            if not stopped:
                to_idle(c)
            c.release_control()


if __name__ == "__main__":
    main()
