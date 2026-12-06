#!/usr/bin/env python3
"""Sweep ONE P7 joint to its lower end, its upper end, then back to the start. Other joints held.

  python tools/p7_sweep_joint.py --joint 1             # dry run: read-only, prints the plan
  python tools/p7_sweep_joint.py --joint 1 --yes       # really move

Ends are --margin deg inside the vendor limits. Moves in --step deg chunks under one control lease.
Before each chunk a look-ahead height check ends that direction early (smoothly, no e-stop) if the
flange would come within --margin-mm of --floor-mm. The 20 ms watchdog (floor, other joints +-1 deg,
moving joint band, timeout) stays active as a backstop and e-stops on violation.
Safety: nothing within the arm's reach (640 mm), one person on the base power button.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7_first_motion import (require_not_moved, EFF, HOLD_CHECK_S, PLAN_TIME_S, RPC_TIMEOUT_MS, Guard,  # noqa: E402
                             load_p7_cfg, log, log_service, preflight, read_state, require_fsm, to_idle,
                             watch)
from p7_guard import JointGuard, height_ok_for_next, sweep_chunks, sweep_ends  # noqa: E402
from p7_move_joint import watch_joint  # noqa: E402

CHUNK_TIMEOUT_S = 60.0
SLOWEST_JOINT_DEG_S = 180.0   # J1-J4 max speed; timeout basis for one smooth move
MAX_SPEED = 0.10


class Stopped(Exception):
    """Watchdog e-stopped the arm; do not switch to idle afterwards."""


def chunk(c, joint: int, held: list, target: float, limits, speed: float, floor_z: float,
          max_delta: float = 30.0, timeout_s: float = CHUNK_TIMEOUT_S):
    """Move `joint` to target with the other joints at `held`. Returns (xyz, deg) after the move."""
    from arm_p7_sdk import JointMoveOptions

    i = joint - 1
    xyz0, _, deg0, _ = read_state(c)
    start = list(held)
    start[i] = deg0[i]
    g = JointGuard.make(xyz0, start, limits, joint, target - deg0[i], floor_z, max_delta)
    opts = JointMoveOptions(
        motion_type="ptp", velocity_scaling_factor=speed, acceleration_scaling_factor=speed,
        eff=EFF, allow_planning_time=PLAN_TIME_S, max_retry_attempts=1, blocking=False)
    if not c.move_joint([math.radians(a) for a in g.target_deg], opts, timeout_ms=RPC_TIMEOUT_MS):
        ok, _, moved, _, _ = watch_joint(c, g, deg0[i], 10.0, until_done=False)
        if not ok:
            raise Stopped("watchdog stop after a rejected chunk")
        raise SystemExit(f"chunk to J{joint}={target:.1f} rejected (moved={moved})")
    ok, deg, _, _, _ = watch_joint(c, g, deg0[i], timeout_s, until_done=True)
    if not ok:
        raise Stopped("watchdog stop")
    return read_state(c)[0], deg


def go(c, joint: int, held: list, target: float, args, limits, label: str) -> float:
    """Chunked move toward target; ends early on the look-ahead height check. Returns angle reached."""
    i = joint - 1
    xyz, _, deg, _ = read_state(c)
    if args.smooth:
        travel = abs(target - deg[i])
        if travel < 0.05:
            return deg[i]
        timeout = 60.0 + 3.0 * travel / (SLOWEST_JOINT_DEG_S * args.speed)
        xyz, deg = chunk(c, joint, held, target, limits, args.speed, args.floor_mm / 1000, 340.0, timeout)
        log.info("%s: J%d=%7.2f  flange mm (%.0f, %.0f, %.0f)", label, joint, deg[i], *(1000 * p for p in xyz))
        return deg[i]
    z_prev = xyz[2]
    for t in sweep_chunks(deg[i], target, args.step):
        if not height_ok_for_next(z_prev, xyz[2], args.floor_mm / 1000, args.margin_mm / 1000):
            log.info("%s: height limit near (flange %.0f mm), stopping this direction at J%d=%.1f",
                     label, 1000 * xyz[2], joint, deg[i])
            return deg[i]
        z_prev = xyz[2]
        xyz, deg = chunk(c, joint, held, t, limits, args.speed, args.floor_mm / 1000)
        log.info("%s: J%d=%7.2f  flange mm (%.0f, %.0f, %.0f)", label, joint, deg[i], *(1000 * p for p in xyz))
    return deg[i]


def sweep(c, args, limits) -> None:
    from arm_p7_sdk import Controller

    preflight(c)
    xyz0, _, deg0, _ = read_state(c)
    i = args.joint - 1
    lo, hi = sweep_ends(limits[i], args.margin)
    if not c.acquire_control(lease_ms=15000, renew_period_s=5.0):
        raise SystemExit("could not acquire control (another client?)")
    stopped = False
    try:
        require_not_moved(c)
        if not c.switch_controller(Controller.planning_control, timeout_ms=5000):
            raise SystemExit("switch to planning_control failed")
        require_fsm(c, "PLANNING_CONTROL")
        ok, _, drop = watch(c, Guard.make(xyz0, deg0, limits, dz_m=0.001), HOLD_CHECK_S)
        log.info("hold check after brake release: ok=%s max drop %.1f mm", ok, 1000 * drop)
        if not ok:
            stopped = True
            return
        if args.targets:
            for t in args.targets:
                reached = go(c, args.joint, deg0, t, args, limits, f"to {t:+.0f}")
                log.info("J%d: asked %.1f, reached %.2f", args.joint, t, reached)
        else:
            reached_lo = go(c, args.joint, deg0, lo, args, limits, "to lower end")
            reached_hi = go(c, args.joint, deg0, hi, args, limits, "to upper end")
            back = go(c, args.joint, deg0, deg0[i], args, limits, "back to start")
            log.info("J%d swept: reached %.1f .. %.1f (asked %.1f .. %.1f), back at %.2f (start %.2f)",
                     args.joint, reached_lo, reached_hi, lo, hi, back, deg0[i])
    except Stopped as e:
        stopped = True
        log.error("sweep ended by %s", e)
    finally:
        if not stopped:
            to_idle(c)
        c.release_control()


def dry_run(c, args, limits) -> None:
    preflight(c)
    xyz, _, deg, _ = read_state(c)
    i = args.joint - 1
    lo, hi = sweep_ends(limits[i], args.margin)
    log.info("DRY RUN - nothing is sent to the arm")
    log_service(c, "now")
    path = args.targets or [lo, hi, deg[i]]
    log.info("J%d now %.2f; path %s in %.0f deg chunks; others held", args.joint, deg[i],
             " -> ".join(f"{t:.1f}" for t in [deg[i]] + list(path)), args.step)
    log.info("flange now mm (%.0f, %.0f, %.0f); direction ends early if flange would come within %.0f mm of "
             "the %.0f mm floor", *(1000 * p for p in xyz), args.margin_mm, args.floor_mm)
    pts = [deg[i]] + list(path)
    log.info("mode: %s", "smooth (one move per target)" if args.smooth else "chunked")
    log.info("speed %.2f; total travel %.0f deg", args.speed, sum(abs(b - a) for a, b in zip(pts, pts[1:])))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--joint", type=int, required=True, choices=range(1, 8))
    ap.add_argument("--margin", type=float, default=5.0, help="deg inside vendor limits")
    ap.add_argument("--step", type=float, default=10.0, help="chunk size in deg")
    ap.add_argument("--speed", type=float, default=0.02)
    ap.add_argument("--floor-mm", type=float, default=50.0)
    ap.add_argument("--margin-mm", type=float, default=30.0, help="look-ahead stop distance above the floor")
    ap.add_argument("--targets", type=lambda v: [float(x) for x in v.split(",")], default=None,
                    help="instead of a full sweep: comma-separated angles to visit in order, e.g. -165,90")
    ap.add_argument("--smooth", action="store_true",
                    help="one continuous move per target (no chunks, no look-ahead height stop; "
                         "the 20 ms watchdog still e-stops below the floor)")
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args()
    if not (0.01 <= a.speed <= MAX_SPEED) or not (1 <= a.step <= 15) or a.margin < 2:
        raise SystemExit("speed must be 0.01..0.10, step 1..15 deg, margin >= 2 deg")
    from arm_p7_sdk import AirbotClient

    p7 = load_p7_cfg()
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-sweep") as c:
        (sweep if a.yes else dry_run)(c, a, p7["joint_limits_deg"])


if __name__ == "__main__":
    main()
