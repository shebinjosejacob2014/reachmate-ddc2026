#!/usr/bin/env python3
"""Bench test of streamed (servo) joint motion with a gentle stop. NOBODY near the arm.

  python tools/p7_servo_test.py                 # dry run: checks the paths, nothing sent
  python tools/p7_servo_test.py --yes           # center -> left, gentle stop after --stop-after s,
                                                #   resume to left, back to center, idle
Every leg is checked on the model first (same checks as the planner, straight joint-space line).
While streaming, every cycle on the MEASURED joints: model config check (floor, clear box, self) and
tracking error -> e-stop. The gentle stop brakes along the same line at amax; travel after the request is logged.
"""
import argparse
import math
import os
import sys
import time
from dataclasses import replace

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7_first_motion import estop, load_p7_cfg, log, preflight, read_state, record_stop, require_not_moved, to_idle  # noqa: E402
from reachmate.motion.p7_kinematics import tool_point  # noqa: E402
from reachmate.motion.p7_motion_plan import config_problem, path_problem, wide_limits  # noqa: E402
from p7_random_motion import approach_limits, runtime_limits  # noqa: E402
from reachmate.motion.servo_stream import ServoSession  # noqa: E402
from reachmate.motion.servo_traj import stopping_distance, time_to_reach  # noqa: E402

MAX_VMAX = 10.0      # deg/s for this test
AMAX = 20.0          # deg/s^2


def limits(p7):
    b = p7["clear_box_m"]
    lim = replace(wide_limits(p7["joint_limits_deg"], p7["joint_margin_deg"], sdk_clamp={3: (-140, None)}),
                  box_m=(tuple(b["x"]), tuple(b["y"]), b["top"]))
    return replace(lim, safe_range_deg=[list(p7["safe_range_deg"][0])] + [list(r) for r in lim.safe_range_deg[1:]])


def legs(deg0, p7, lim):
    center = [float(v) for v in p7["reach_targets"]["center"]]
    left = [float(v) for v in p7["reach_targets"]["left"]]
    out = [("to center", deg0, center), ("center -> left", center, left), ("left -> center", left, center)]
    for name, a, b in out:
        why = path_problem(a, b, approach_limits(a, lim, b))
        if why:
            raise SystemExit(f"{name} rejected: {why}")
    return out


def make_guard(rt):
    def guard(q_cmd, q_meas):
        why = config_problem(q_meas, rt) or config_problem(q_cmd, rt)
        return ("estop", f"model check: {why}") if why else None
    return guard


def run(c, a, lim):
    preflight(c)
    _, _, deg0, _ = read_state(c)
    plan = legs(deg0, load_p7_cfg(), lim)
    rt = runtime_limits(lim)
    if not c.acquire_control(lease_ms=15000, renew_period_s=5.0):
        raise SystemExit("could not acquire control")
    try:
        require_not_moved(c)
        with ServoSession(c, guard=make_guard(rt), estop_fn=estop, log=log, record_fn=record_stop) as s:
            for k, (name, start, goal) in enumerate(plan):
                span = max(abs(x - y) for x, y in zip(start, goal))
                if span < 0.05:
                    continue
                log.info("%s: %.1f deg, expected %.1f s", name, span, time_to_reach(span, a.vmax, AMAX))
                s.goto(goal, a.vmax, AMAX)
                if name == "center -> left" and a.stop_after > 0:
                    time.sleep(a.stop_after)
                    st = s.status()
                    q_req = st.q_meas
                    t_req = time.monotonic()
                    s.stop("test gentle stop")
                    r = s.wait(10.0)
                    st = s.status()
                    log.info("gentle stop -> %s in %.2f s; travelled %.2f deg (%.0f mm) after the request "
                             "(predicted <= %.2f deg)", r, time.monotonic() - t_req,
                             max(abs(x - y) for x, y in zip(st.q_meas, q_req)),
                             1000 * math.dist(tool_point(st.q_meas), tool_point(q_req)),
                             stopping_distance(a.vmax, AMAX))
                    if r != "stopped":
                        log.error("gentle stop failed: %s (%s)", r, st.fault)
                        return
                    time.sleep(1.0)
                    log.info("resuming to left")
                    s.goto(goal, a.vmax, AMAX)
                r = s.wait(60.0)
                st = s.status()
                err = max(abs(x - y) for x, y in zip(st.q_meas, goal))
                log.info("%s -> %s; final |meas - goal| %.2f deg; cycles %d, late %d", name, r, err,
                         st.cycles, st.late_cycles)
                if r != "arrived":
                    log.error("leg did not finish: %s (%s)", r, st.fault)
                    return
                time.sleep(0.5)
            log.info("servo test complete")
    finally:
        to_idle(c)
        c.release_control()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vmax", type=float, default=8.0, help=f"deg/s, max {MAX_VMAX}")
    ap.add_argument("--stop-after", type=float, default=1.5)
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args()
    if not (1.0 <= a.vmax <= MAX_VMAX):
        raise SystemExit(f"--vmax 1..{MAX_VMAX}")
    from arm_p7_sdk import AirbotClient

    p7 = load_p7_cfg()
    lim = limits(p7)
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-servo-test") as c:
        if not a.yes:
            preflight(c)
            _, _, deg0, _ = read_state(c)
            for name, s0, g in legs(deg0, p7, lim):
                span = max(abs(x - y) for x, y in zip(s0, g))
                log.info("DRY RUN %-15s %5.1f deg, %.1f s at %.0f deg/s", name, span,
                         time_to_reach(span, a.vmax, AMAX), a.vmax)
            log.info("gentle stop %.1f s into center -> left: predicted braking <= %.2f deg",
                     a.stop_after, stopping_distance(a.vmax, AMAX))
            return
        run(c, a, lim)


if __name__ == "__main__":
    main()
