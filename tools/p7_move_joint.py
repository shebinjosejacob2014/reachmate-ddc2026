#!/usr/bin/env python3
"""Move ONE P7 joint by a small angle; the flange may rise but never drop (software watchdog).

  python tools/p7_move_joint.py --joint 4 --delta -2            # dry run: read-only, prints the plan
  python tools/p7_move_joint.py --joint 4 --delta -2 --yes      # really move

All other joints are commanded to their current angles. Speed defaults to the SDK minimum (0.01).
J4 (elbow): +5 deg = fully folded; negative unfolds (vendor workspace diagram).
--floor-mm Z allows a deliberate descent, never below Z mm flange height.
Safety as in p7_first_motion.py: nobody in reach, one person on the base power button.
"""
import argparse
import math
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7_first_motion import (require_not_moved, EFF, HOLD_CHECK_S, PLAN_TIME_S, POLL_S, REJECT_WATCH_S,  # noqa: E402
                             RPC_TIMEOUT_MS, SETTLED_FOR_S, VEL_SCALE, Guard, estop,
                             load_p7_cfg, log, log_service, preflight, read_state, require_fsm, to_idle, watch)
from p7_guard import JointGuard, is_settled, joint_violation  # noqa: E402

MOVE_TIMEOUT_S = 120.0
STILL_DEG = 0.2            # measured: hold noise 0.0055 deg; end creep ~0.04 deg/s; J5 hunts +-0.077 at some angles
PROGRESS_LOG_S = 5.0
ON_TARGET_DEG = 0.3        # done = still for 1 s within this; to_idle waits out the slow tail (2% overshoot ~0.1 deg)
MAX_SPEED = 0.10


def watch_joint(c, g: JointGuard, a0: float, seconds: float, until_done: bool):
    """Poll every POLL_S, e-stop on any violation. Returns (ok, last_deg, moved, max_rise_m, min_z_m)."""
    i = g.joint - 1
    t_end, deg, moved, rise = time.monotonic() + seconds, None, False, 0.0
    low = g.start_xyz[2]
    hist, last_log = [], time.monotonic()
    while time.monotonic() < t_end:
        xyz, _, deg, vel = read_state(c)
        reason = joint_violation(g, xyz, deg)
        if reason:
            estop(c, reason)
            return False, deg, True, rise, low
        moved = moved or abs(deg[i] - a0) > 0.2
        rise = max(rise, xyz[2] - g.start_xyz[2])
        low = min(low, xyz[2])
        if until_done:
            now = time.monotonic()
            hist = [(t, a) for t, a in hist if t >= now - 2 * SETTLED_FOR_S] + [(now, deg[i])]
            if is_settled(hist, g.target_deg[i], SETTLED_FOR_S, STILL_DEG, ON_TARGET_DEG):
                return True, deg, moved, rise, low
            if now - last_log >= PROGRESS_LOG_S:
                log.info("  ... J%d=%.3f target %.3f, max |vel| field %.4f", g.joint, deg[i],
                         g.target_deg[i], max(abs(v) for v in vel))
                last_log = now
        time.sleep(POLL_S)
    if until_done:
        # The arm is inside every watchdog band here. If it is on target it simply never looked 'still'
        # enough (joint jitter): accept it. Only a joint that never reached its target is a real fault.
        if deg is not None and abs(deg[i] - g.target_deg[i]) <= ON_TARGET_DEG:
            span = max(a for _, a in hist) - min(a for _, a in hist) if hist else float("nan")
            log.warning("J%d on target (%.3f vs %.3f) but jitter %.3f deg > %.3f; accepting as finished",
                        g.joint, deg[i], g.target_deg[i], span, STILL_DEG)
            return True, deg, moved, rise, low
        estop(c, f"move not finished within {seconds:.0f} s (J{g.joint}={deg[i] if deg else float('nan'):.2f}, "
                 f"target {g.target_deg[i]:.2f})")
        return False, deg, moved, rise, low
    return True, deg, moved, rise, low


def move(c, joint: int, delta: float, limits, speed: float, floor_z) -> None:
    from arm_p7_sdk import Controller, JointMoveOptions

    preflight(c)
    xyz0, _, deg0, _ = read_state(c)
    g = JointGuard.make(xyz0, deg0, limits, joint, delta, floor_z)
    i = joint - 1
    if not c.acquire_control(lease_ms=15000, renew_period_s=5.0):
        raise SystemExit("could not acquire control (another client?)")
    stopped = False
    try:
        require_not_moved(c)
        if not c.switch_controller(Controller.planning_control, timeout_ms=5000):
            raise SystemExit("switch to planning_control failed")
        log_service(c, "after switch to planning_control")
        require_fsm(c, "PLANNING_CONTROL")
        ok, _, drop = watch(c, Guard.make(xyz0, deg0, limits, dz_m=0.001), HOLD_CHECK_S)
        log.info("hold check after brake release: ok=%s max drop %.1f mm", ok, 1000 * drop)
        if not ok:
            stopped = True
            return
        opts = JointMoveOptions(
            motion_type="ptp", velocity_scaling_factor=speed, acceleration_scaling_factor=speed,
            eff=EFF, allow_planning_time=PLAN_TIME_S, max_retry_attempts=1, blocking=False)
        accepted = c.move_joint([math.radians(a) for a in g.target_deg], opts, timeout_ms=RPC_TIMEOUT_MS)
        log.info("J%d %+.1f deg sent (%.2f -> %.2f), accepted=%s", joint, delta, deg0[i], g.target_deg[i], accepted)
        if not accepted:
            ok, deg, moved, _, _ = watch_joint(c, g, deg0[i], REJECT_WATCH_S, until_done=False)
            stopped = not ok
            if ok and not moved:
                log.info("move rejected and J%d did not move; nothing to stop", joint)
                return
            if stopped:
                return
        ok, deg, _, rise, low = watch_joint(c, g, deg0[i], MOVE_TIMEOUT_S, until_done=True)
        stopped = not ok
        xyz = read_state(c)[0]
        log.info("move %s: J%d %.2f -> %.2f (target %.2f)", "done" if ok else "STOPPED", joint, deg0[i],
                 deg[i] if deg else float("nan"), g.target_deg[i])
        if xyz:
            log.info("flange mm: x %.1f -> %.1f, y %.1f -> %.1f, z %.1f -> %.1f (max rise %.1f, min %.1f)",
                     1000 * xyz0[0], 1000 * xyz[0], 1000 * xyz0[1], 1000 * xyz[1],
                     1000 * xyz0[2], 1000 * xyz[2], 1000 * rise, 1000 * low)
    finally:
        if not stopped:
            to_idle(c)
        c.release_control()


def dry_run(c, joint: int, delta: float, limits, speed: float, floor_z) -> None:
    preflight(c)
    xyz, _, deg, _ = read_state(c)
    g = JointGuard.make(xyz, deg, limits, joint, delta, floor_z)
    i = joint - 1
    log.info("DRY RUN - nothing is sent to the arm")
    log_service(c, "now")
    log.info("J%d %.2f -> %.2f deg; all other joints held at current angles", joint, deg[i], g.target_deg[i])
    log.info("flange now mm: x %.1f, y %.1f, z %.1f", 1000 * xyz[0], 1000 * xyz[1], 1000 * xyz[2])
    log.info("speed: velocity %.2f, acceleration %.2f of max; eff %s", speed, speed, EFF[0])
    log.info("watchdog every %d ms: z >= %.1f mm floor, J%d in [%.2f, %.2f], others +-1 deg, timeout %d s",
             int(1000 * POLL_S), 1000 * g.min_z, joint, g.bands[i][0], g.bands[i][1], MOVE_TIMEOUT_S)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--joint", type=int, required=True, help="1..7")
    ap.add_argument("--delta", type=float, required=True, help="change in deg (|delta| <= 30)")
    ap.add_argument("--speed", type=float, default=VEL_SCALE, help=f"scaling {VEL_SCALE}..{MAX_SPEED}")
    ap.add_argument("--floor-mm", type=float, default=None,
                    help="allow a deliberate descent down to this flange height (mm); default start - 2 mm")
    ap.add_argument("--yes", action="store_true", help="really move (without it: dry run)")
    a = ap.parse_args()
    if not (VEL_SCALE <= a.speed <= MAX_SPEED):
        raise SystemExit(f"--speed must be in [{VEL_SCALE}, {MAX_SPEED}]")
    from arm_p7_sdk import AirbotClient

    p7 = load_p7_cfg()
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-move-joint") as c:
        (move if a.yes else dry_run)(c, a.joint, a.delta, p7["joint_limits_deg"], a.speed,
                                     None if a.floor_mm is None else a.floor_mm / 1000)


if __name__ == "__main__":
    main()
