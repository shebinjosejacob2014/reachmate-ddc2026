#!/usr/bin/env python3
"""Random multi-joint motion inside the confirmed safe ranges, checked on the P7 kinematic model.

  python tools/p7_random_motion.py --seed 7 --waypoints 6            # dry run: plan + predictions
  python tools/p7_random_motion.py --seed 7 --waypoints 6 --yes      # really move

Before moving: every segment (current pose -> home -> waypoints -> home) is checked at 40 points
for table clearance of every link, self clearance, tool workspace and safe joint ranges.
While moving (every 20 ms, on the MEASURED joints): the same model checks with smaller margins,
each joint inside its segment band, and the model tool point within 15 mm of the arm's reported
pose. Any violation -> software e-stop.
"""
import argparse
import math
import os
import random
import sys
import time
from dataclasses import replace

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7_first_motion import (require_not_moved, EFF, HOLD_CHECK_S, PLAN_TIME_S, POLL_S, RPC_TIMEOUT_MS, Guard,  # noqa: E402
                             estop, load_p7_cfg, log, log_service, preflight, read_state, require_fsm,
                             to_idle, watch)
from reachmate.motion.p7_kinematics import capsules, self_clearance, tool_point  # noqa: E402
from reachmate.motion.p7_motion_plan import (Limits, config_problem, including, min_capsule_height, part_extents, path_problem, random_plan,
                            wide_limits)  # noqa: E402

HOME = [90.0, -50.0, 0.0, -40.0, -80.0, 0.0, 0.0]   # gripper point ~48 cm out, ~31 cm high
HOME_BOX = [90.0, -50.0, 0.0, -70.0, -80.0, -20.0, 0.0]   # --wide: inside the clear box, >= 23 mm to every wall
MAX_SPEED = 0.10
BAND_DEG = 1.5            # each joint may stray this far outside its segment's start..target span
MODEL_TOL_M = 0.015       # model vs reported tool point
NEAR_DEG, STILL_DEG, STILL_S = 0.3, 0.2, 1.0
RUNTIME_BOX_SLACK_M = 0.02     # sensor noise / tracking margin on the clear-box walls while moving
APPROACH_BOX_SLACK_M = 0.01    # the approach may pass at most this far beyond the start pose's extents
APPROACH_SELF_SLACK_M = 0.002  # from a too-folded start, self clearance may dip at most this far below the start's


def runtime_limits(lim: Limits) -> Limits:
    widened = [[lo - 1.0, hi + 1.0] for lo, hi in lim.safe_range_deg]
    box = _grow_box(lim.box_m, RUNTIME_BOX_SLACK_M)
    return Limits(safe_range_deg=widened, table_clearance_m=0.03, self_clearance_m=0.01,
                  tool_radius_m=(lim.tool_radius_m[0] - 0.03, lim.tool_radius_m[1] + 0.03),
                  tool_max_z_m=lim.tool_max_z_m + 0.03, box_m=box)


def _approach_box(box, start):
    """Walls the start pose already pokes through move out to the start's extent + APPROACH_BOX_SLACK_M."""
    if box is None:
        return None
    lo, hi = part_extents(start)
    d = APPROACH_BOX_SLACK_M
    (x_lo, x_hi), (y_lo, y_hi), top = box
    return ((min(x_lo, lo[0] - d) if lo[0] < x_lo else x_lo, max(x_hi, hi[0] + d) if hi[0] > x_hi else x_hi),
            (min(y_lo, lo[1] - d) if lo[1] < y_lo else y_lo, max(y_hi, hi[1] + d) if hi[1] > y_hi else y_hi),
            max(top, hi[2] + d) if hi[2] > top else top)


def _grow_box(box, d: float):
    if box is None:
        return None
    (x_lo, x_hi), (y_lo, y_hi), top = box
    return ((x_lo - d, x_hi + d), (y_lo - d, y_hi + d), top + d)


def segment_limits(lim: Limits, start) -> Limits:
    """Runtime limits for one segment: stretch to contain the start pose first, then add noise margins."""
    return runtime_limits(including(lim, start))


def split(start, end, max_step: float):
    """Equal joint-space pieces of at most max_step deg each."""
    n = max(1, math.ceil(max(abs(b - a) for a, b in zip(start, end)) / max_step))
    return [[a + (b - a) * k / n for a, b in zip(start, end)] for k in range(1, n + 1)]


def approach_limits(current, lim: Limits, home) -> Limits:
    """One smooth move to home: no step cap, path still checked every 2 deg of the largest joint change."""
    span = max(abs(b - a) for a, b in zip(current, home))
    box = _approach_box(lim.box_m, current)
    lim = replace(including(lim, current), box_m=box)
    low = min_capsule_height(current)
    if low < lim.table_clearance_m:     # start pose already lower than the table margin (sagged arm):
        lim = replace(lim, table_clearance_m=max(0.0, low - APPROACH_SELF_SLACK_M))   # path may not go lower
        log.warning("start pose %.0f mm above table < margin: approach allows >= %.0f mm",
                    1000 * low, 1000 * lim.table_clearance_m)
    own = self_clearance(current)
    if own < lim.self_clearance_m:      # start pose already closer to itself than the margin (e.g. folded park):
        lim = replace(lim, self_clearance_m=max(0.0, own - APPROACH_SELF_SLACK_M))   # the path may not get worse
        log.warning("start pose self clearance %.0f mm < margin: approach allows >= %.0f mm",
                    1000 * own, 1000 * lim.self_clearance_m)
    return replace(lim, max_step_deg=360.0,
                   samples_per_segment=max(lim.samples_per_segment, math.ceil(span / 2.0)))


def build_segments(current, args, lim: Limits):
    home = args.home
    approach = approach_limits(current, lim, home)
    why = path_problem(current, home, approach)
    if why:
        raise SystemExit(f"approach rejected: {why}")
    targets = [list(home)]
    if args.waypoints > 0:
        targets += random_plan(random.Random(args.seed), home, lim, args.waypoints)
        targets += split(targets[-1], home, lim.max_step_deg)
    prev = targets[0]
    for t in targets[1:]:
        why = path_problem(prev, t, lim)
        if why:
            raise SystemExit(f"plan rejected: {why}")
        prev = t
    return targets


def runtime_problem(deg, xyz, start, target, rt: Limits):
    if deg is None or xyz is None:
        return "no reading from arm"
    for i, (a, s, t) in enumerate(zip(deg, start, target), start=1):
        if not (min(s, t) - BAND_DEG <= a <= max(s, t) + BAND_DEG):
            return f"J{i}={a:.2f} outside segment band [{min(s, t):.1f}, {max(s, t):.1f}] +-{BAND_DEG}"
    why = config_problem(deg, rt)
    if why:
        return why
    err = math.dist(tool_point(deg), xyz)
    return f"model/arm mismatch {1000 * err:.0f} mm" if err > MODEL_TOL_M else None


# Gentle stop = chunked motion. The arm refuses BOTH a new move and a switch to idle while a planned move runs
# (tested 2026-12-06), so a camera-watched move is sent as short pieces; to stop, the next piece is not sent.
CHUNK_DEG_PER_SPEED = 60.0      # piece size = this * speed scaling (0.05 -> 3 deg, 0.03 -> 1.8 deg)
CHUNK_DONE_VEL = 0.01           # rad/s: every joint below this ...
CHUNK_DONE_DEG = 0.3            # ... and within this of the piece target -> piece finished
CHUNK_RETRY_S = 0.5             # a piece refused right after the previous one: retry for this long
HARD_STOP_WORDS = ("keep-out",)  # extra_check reasons that still trigger the e-stop at once (person too close)


def _send(c, deg, speed: float) -> bool:
    from arm_p7_sdk import JointMoveOptions

    opts = JointMoveOptions(motion_type="ptp", velocity_scaling_factor=speed, acceleration_scaling_factor=speed,
                            eff=EFF, allow_planning_time=PLAN_TIME_S, max_retry_attempts=1, blocking=False)
    return bool(c.move_joint([math.radians(a) for a in deg], opts, timeout_ms=RPC_TIMEOUT_MS))


def run_segment_chunked(c, start, target, speed: float, rt: Limits, extra_check) -> bool:
    """Like run_segment, in pieces of CHUNK_DEG_PER_SPEED*speed deg. extra_check reasons (except HARD_STOP_WORDS)
    stop GENTLY: the current piece finishes, no further piece is sent, brakes on (to_idle). Arm-model problems and
    HARD_STOP_WORDS reasons -> e-stop at once. Returns False on any stop; after a gentle stop the arm is idle."""
    pieces = split(start, target, max(0.5, CHUNK_DEG_PER_SPEED * speed))
    t_end = time.monotonic() + 60.0 + 3.0 * max(abs(t - s) for s, t in zip(start, target)) / (180.0 * speed)
    stop_why, t_stop, deg_stop = None, None, None
    log.info("chunked move: %d pieces of <= %.1f deg", len(pieces), max(0.5, CHUNK_DEG_PER_SPEED * speed))
    t_move = time.monotonic()
    for k, piece in enumerate(pieces, start=1):
        if stop_why:
            break
        t_try = time.monotonic()
        while not _send(c, piece, speed):
            if time.monotonic() - t_try > CHUNK_RETRY_S:
                estop(c, f"piece {k}/{len(pieces)} refused by the arm")
                return False
            time.sleep(POLL_S)
        while True:
            if time.monotonic() > t_end:
                estop(c, "segment not finished in time")
                return False
            xyz, _, deg, vel = read_state(c)
            why = runtime_problem(deg, xyz, start, target, rt)
            if why:
                estop(c, why)
                return False
            why = None if stop_why else extra_check(deg)
            if why:
                if any(w in why for w in HARD_STOP_WORDS):
                    estop(c, why)
                    return False
                stop_why, t_stop, deg_stop = why, time.monotonic(), deg
                log.warning("GENTLE STOP requested: %s (finishing piece %d/%d)", why, k, len(pieces))
            if (max(abs(v) for v in vel) < CHUNK_DONE_VEL
                    and max(abs(a - b) for a, b in zip(deg, piece)) <= CHUNK_DONE_DEG):
                break
            time.sleep(POLL_S)
    if stop_why:
        _, _, deg, _ = read_state(c)
        log.warning("gentle stop: at rest %.2f s after the request, travelled %.2f deg (%.0f mm)",
                    time.monotonic() - t_stop, max(abs(a - b) for a, b in zip(deg, deg_stop)),
                    1000 * math.dist(tool_point(deg), tool_point(deg_stop)))
        to_idle(c)
        return False
    log.info("chunked move done in %.1f s", time.monotonic() - t_move)
    return True


def run_segment(c, start, target, speed: float, rt: Limits, extra_check=None) -> bool:
    """extra_check(deg) -> reason or None: an additional stop condition evaluated every poll (e.g. camera).

    With extra_check the move runs in pieces (run_segment_chunked) so a camera stop is gentle; without it, one
    smooth move. Arm-model problems -> e-stop. Returns False on any stop."""
    if extra_check is not None:
        return run_segment_chunked(c, start, target, speed, rt, extra_check)
    if not _send(c, target, speed):
        log.error("segment rejected by the arm planner")
        return False
    span = max(abs(t - s) for s, t in zip(start, target))
    t_end = time.monotonic() + 60.0 + 3.0 * span / (180.0 * speed)
    hist = []
    while time.monotonic() < t_end:
        xyz, _, deg, _ = read_state(c)
        why = runtime_problem(deg, xyz, start, target, rt)
        if why:
            estop(c, why)
            return False
        now = time.monotonic()
        hist = [(t, d) for t, d in hist if t >= now - STILL_S] + [(now, deg)]
        near = max(abs(a - b) for a, b in zip(deg, target)) <= NEAR_DEG
        still = now - hist[0][0] >= STILL_S * 0.9 and max(
            max(d[i] for _, d in hist) - min(d[i] for _, d in hist) for i in range(7)) <= STILL_DEG
        if near and still:
            return True
        time.sleep(POLL_S)
    if max(abs(a - b) for a, b in zip(deg, target)) <= NEAR_DEG:
        log.warning("segment on target but not still within the time limit; accepting")
        return True
    estop(c, "segment not finished in time")
    return False


def describe(targets) -> None:
    for k, t in enumerate(targets, start=1):
        p = tool_point(t)
        low = min(min(a[2], b[2]) - r for _, a, b, r in capsules(t)[2:])   # forearm, wrist, gripper surfaces
        log.info("%2d: %s  tool mm (%4.0f, %4.0f, %4.0f)  lowest fore/wrist/gripper %3.0f mm  self gap %3.0f mm", k,
                 " ".join(f"{a:7.1f}" for a in t), *(1000 * v for v in p), 1000 * low, 1000 * self_clearance(t))


def execute(c, args, lim: Limits) -> None:
    from arm_p7_sdk import Controller

    preflight(c)
    xyz0, _, deg0, _ = read_state(c)
    targets = build_segments(deg0, args, lim)
    if not c.acquire_control(lease_ms=15000, renew_period_s=5.0):
        raise SystemExit("could not acquire control (another client?)")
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
        prev = deg0
        for k, t in enumerate(targets, start=1):
            chk = None
            if k == 1 and args.soft_stop_after > 0:
                t_req = time.monotonic() + args.soft_stop_after
                chk = lambda _deg: "test soft stop" if time.monotonic() >= t_req else None  # noqa: E731
            if not run_segment(c, prev, t, args.speed, segment_limits(lim, prev), extra_check=chk):
                stopped = True
                log.error("stopped in segment %d of %d", k, len(targets))
                return
            xyz = read_state(c)[0]
            log.info("segment %2d/%d done, tool mm (%.0f, %.0f, %.0f)", k, len(targets), *(1000 * v for v in xyz))
            prev = t
        log.info("random motion complete: %d segments, back at home", len(targets))
    finally:
        if not stopped:
            to_idle(c)
        c.release_control()


def dry_run(c, args, lim: Limits) -> None:
    preflight(c)
    _, _, deg0, _ = read_state(c)
    targets = build_segments(deg0, args, lim)
    log.info("DRY RUN - nothing is sent to the arm")
    log_service(c, "now")
    log.info("start: %s", " ".join(f"{a:7.1f}" for a in deg0))
    describe(targets)
    log.info("%d segments, all checked at %d points each; speed %.2f", len(targets),
             lim.samples_per_segment, args.speed)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--waypoints", type=int, default=6)
    ap.add_argument("--speed", type=float, default=0.05)
    ap.add_argument("--wide", action="store_true",
                    help="vendor joint limits minus margin instead of the swept safe ranges; no workspace box")
    ap.add_argument("--target", help="move smoothly to this p7.reach_targets pose (implies --wide --waypoints 0)")
    ap.add_argument("--soft-stop-after", type=float, default=0.0,
                    help="test: request a soft stop this many seconds into the first segment")
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args()
    if a.target:
        a.wide, a.waypoints = True, 0
    if not (0.01 <= a.speed <= MAX_SPEED) or not (0 <= a.waypoints <= 20):
        raise SystemExit(f"speed 0.01..{MAX_SPEED}, waypoints 0..20 (0 = only the smooth move to home)")
    from arm_p7_sdk import AirbotClient

    p7 = load_p7_cfg()
    if a.wide:   # vendor limits minus margin (SDK clamps J4 at -140), J1 = swept range; floor, self and clear box kept
        b = p7["clear_box_m"]
        lim = replace(wide_limits(p7["joint_limits_deg"], p7["joint_margin_deg"], sdk_clamp={3: (-140, None)}),
                      box_m=(tuple(b["x"]), tuple(b["y"]), b["top"]))
        lim = replace(lim, safe_range_deg=[list(p7["safe_range_deg"][0])] + [list(r) for r in lim.safe_range_deg[1:]])
    else:
        lim = Limits(safe_range_deg=p7["safe_range_deg"])
    if a.target:
        poses = {**p7.get("named_poses", {}), **p7.get("reach_targets", {})}
        if a.target not in poses:
            raise SystemExit(f"unknown target {a.target!r}; known: {sorted(poses)}")
        a.home = [float(v) for v in poses[a.target]]
    else:
        a.home = HOME_BOX if a.wide else HOME
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-random-motion") as c:
        (execute if a.yes else dry_run)(c, a, lim)


if __name__ == "__main__":
    main()
