#!/usr/bin/env python3
"""Rotate only the P7 base joint (J1), slowest settings, software watchdog.

  python tools/p7_rotate_base.py --dj1 -20            # dry run: read-only, prints the plan
  python tools/p7_rotate_base.py --dj1 -20 --yes      # really move

Sign: J1 positive = counter-clockwise seen from above (verified: J1 = +90 deg puts the flange on +y).
So clockwise from above = negative --dj1. Joints 2-7 are commanded to their current angles.
Safety as in p7_first_motion.py: nobody in reach, one person on the base power button.
"""
import argparse
import math
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7_first_motion import (require_not_moved, EFF, HOLD_CHECK_S, PLAN_TIME_S, POLL_S,  # noqa: E402
                             REJECT_WATCH_S, RPC_TIMEOUT_MS, SETTLED_FOR_S, SETTLED_VEL, VEL_SCALE,
                             Guard, estop, load_p7_cfg, log, log_service, preflight, read_state,
                             require_fsm, to_idle, watch)
from p7_guard import RotationGuard, rotation_violation  # noqa: E402

ROTATE_TIMEOUT_S = 120.0
MAX_SPEED = 0.10            # velocity/acceleration scaling cap for this tool
ON_TARGET_DEG = 0.3        # done = still for 1 s within this; to_idle waits out the slow tail (2% overshoot ~0.1 deg)


def watch_rotation(c, g: RotationGuard, j1_start: float, seconds: float, until_done: bool):
    """Poll every POLL_S, e-stop on any violation. Returns (ok, last_deg, moved)."""
    t_end, still_since, deg, moved = time.monotonic() + seconds, None, None, False
    while time.monotonic() < t_end:
        xyz, _, deg, vel = read_state(c)
        reason = rotation_violation(g, xyz, deg)
        if reason:
            estop(c, reason)
            return False, deg, True
        moved = moved or abs(deg[0] - j1_start) > 0.2
        if until_done:
            still = max(abs(v) for v in vel) < SETTLED_VEL
            still_since = (still_since or time.monotonic()) if still else None
            near = abs(deg[0] - g.target_deg[0]) < ON_TARGET_DEG
            if near and still_since and time.monotonic() - still_since >= SETTLED_FOR_S:
                return True, deg, moved
        time.sleep(POLL_S)
    if until_done:
        estop(c, f"rotation not finished within {seconds:.0f} s")
        return False, deg, moved
    return True, deg, moved


def rotate(c, dj1: float, limits, speed: float) -> None:
    from arm_p7_sdk import Controller, JointMoveOptions

    preflight(c)
    xyz0, _, deg0, _ = read_state(c)
    g = RotationGuard.make(xyz0, deg0, limits, dj1)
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
        target_rad = [math.radians(a) for a in g.target_deg]
        accepted = c.move_joint(target_rad, opts, timeout_ms=RPC_TIMEOUT_MS)
        log.info("J1 %+.1f deg sent (%.2f -> %.2f), accepted=%s", dj1, deg0[0], g.target_deg[0], accepted)
        if not accepted:
            ok, deg, moved = watch_rotation(c, g, deg0[0], REJECT_WATCH_S, until_done=False)
            stopped = not ok
            if ok and not moved:
                log.info("move rejected and J1 did not move; nothing to stop")
                return
            if stopped:
                return
        ok, deg, _ = watch_rotation(c, g, deg0[0], ROTATE_TIMEOUT_S, until_done=True)
        stopped = not ok
        xyz = read_state(c)[0]
        log.info("rotation %s: J1 %.2f -> %.2f (target %.2f); z %.1f -> %.1f mm",
                 "done" if ok else "STOPPED", deg0[0], deg[0] if deg else float("nan"), g.target_deg[0],
                 1000 * xyz0[2], 1000 * xyz[2] if xyz else float("nan"))
    finally:
        if not stopped:
            to_idle(c)
        c.release_control()


def dry_run(c, dj1: float, limits, speed: float) -> None:
    preflight(c)
    xyz, _, deg, _ = read_state(c)
    g = RotationGuard.make(xyz, deg, limits, dj1)
    r = math.hypot(xyz[0], xyz[1])
    az0 = math.degrees(math.atan2(xyz[1], xyz[0]))
    log.info("DRY RUN - nothing is sent to the arm")
    log_service(c, "now")
    log.info("J1 %.2f -> %.2f deg (%s seen from above); joints 2-7 held at current angles",
             deg[0], g.target_deg[0], "clockwise" if dj1 < 0 else "counter-clockwise")
    log.info("flange: radius %.0f mm, height %.1f mm, azimuth %.1f -> %.1f deg, arc %.0f mm",
             1000 * r, 1000 * xyz[2], az0, az0 + dj1, 1000 * r * math.radians(abs(dj1)))
    log.info("speed: velocity %.2f, acceleration %.2f of max; eff %s", speed, speed, EFF[0])
    log.info("watchdog every %d ms: z in [%.1f, %.1f] mm, radius +-5 mm, J1 in [%.1f, %.1f], J2-J7 +-1 deg, "
             "timeout %d s", int(1000 * POLL_S), 1000 * xyz[2] - 2, 1000 * xyz[2] + 5,
             g.bands[0][0], g.bands[0][1], ROTATE_TIMEOUT_S)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dj1", type=float, required=True, help="J1 change in deg; negative = clockwise from above")
    ap.add_argument("--speed", type=float, default=VEL_SCALE, help=f"scaling {VEL_SCALE}..{MAX_SPEED} (default slowest)")
    ap.add_argument("--yes", action="store_true", help="really move (without it: dry run)")
    a = ap.parse_args()
    if not (VEL_SCALE <= a.speed <= MAX_SPEED):
        raise SystemExit(f"--speed must be in [{VEL_SCALE}, {MAX_SPEED}]")
    from arm_p7_sdk import AirbotClient

    p7 = load_p7_cfg()
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-rotate-base") as c:
        (rotate if a.yes else dry_run)(c, a.dj1, p7["joint_limits_deg"], a.speed)


if __name__ == "__main__":
    main()
