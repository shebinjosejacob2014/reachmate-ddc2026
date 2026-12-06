#!/usr/bin/env python3
"""P1 reach loop on the P7: present a target, wait for the patient's touch (joint efforts), next.

  python tools/p7_reach_loop.py --reps 10                # dry run: order + path checks, no motion
  python tools/p7_reach_loop.py --reps 10 --yes          # really run

Per rep: smooth move to the target (same checks as p7_random_motion, measured every 20 ms), 1 s
effort baseline, then up to --timeout s for a touch (p7_touch rule on J2). While waiting: any joint
pushed past its hold tolerance, the gripper point dropping more than HOLD_DROP_MM, or a model check
failing -> software e-stop. CSV per run: ~/reach_coach/logs/reach_<time>.csv.
"""
import argparse
import csv
import math
import os
import sys
import time
from dataclasses import replace

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7_first_motion import (require_not_moved, HOLD_CHECK_S, POLL_S, Guard, estop, load_p7_cfg, log,  # noqa: E402
                             log_service, preflight, read_state, require_fsm, to_idle, watch)
from p7_motion_plan import config_problem, path_problem, wide_limits  # noqa: E402
from p7_random_motion import approach_limits, describe, run_segment, segment_limits  # noqa: E402
from p7_touch import TouchRule, deltas, make_baseline, reach_order, released, score, step, touched  # noqa: E402

MAX_SPEED = 0.10
MAX_REPS = 30
BASELINE_S = 1.0
HOLD_TOL_DEG = [0.5, 0.5, 0.5, 0.5, 0.5, 1.5, 1.5]   # wrist J6/J7 gave up to 0.7 deg under firm taps
HOLD_DROP_MM = 5.0                                   # firm taps moved the gripper point up to 1.9 mm
RELEASE_WAIT_S = 3.0
PAUSE_AFTER_S = 1.0


def efforts(c):
    js = c.get_arm_joint_state()
    return None if js is None else list(js.efforts)


def hold_problem(deg, xyz, deg0, xyz0, lim) -> str | None:
    if deg is None or xyz is None:
        return "no reading from arm"
    for i, (a, b, tol) in enumerate(zip(deg, deg0, HOLD_TOL_DEG), start=1):
        if abs(a - b) > tol:
            return f"J{i} pushed {a - b:+.2f} deg while waiting for touch (limit {tol})"
    drop = 1000 * (xyz0[2] - xyz[2])
    if drop > HOLD_DROP_MM:
        return f"gripper point dropped {drop:.1f} mm while waiting for touch"
    return config_problem(deg, lim)


def wait_for_touch(c, rule: TouchRule, timeout_s: float, rt) -> dict | None:
    """Baseline, then wait for a touch. Returns a result dict, or None after an e-stop."""
    xyz0, _, deg0, _ = read_state(c)
    rows, t0 = [], time.monotonic()
    while time.monotonic() - t0 < BASELINE_S:
        xyz, _, deg, _ = read_state(c)
        why = hold_problem(deg, xyz, deg0, xyz0, rt)
        e = efforts(c)
        if why or e is None:
            estop(c, why or "no effort reading")
            return None
        rows.append(e)
        time.sleep(POLL_S)
    base = make_baseline(rows, rule)
    run, peak, t_go = 0, 0.0, time.monotonic()
    while time.monotonic() - t_go < timeout_s:
        xyz, _, deg, _ = read_state(c)
        why = hold_problem(deg, xyz, deg0, xyz0, rt)
        e = efforts(c)
        if why or e is None:
            estop(c, why or "no effort reading")
            return None
        ds = deltas(e, base, rule)
        peak = max(peak, score(ds, base))
        run = step(run, ds, base)
        if touched(run, rule):
            reaction = time.monotonic() - t_go
            return _after_touch(c, rule, base, deg0, xyz0, rt, {"hit": True, "reaction_s": reaction,
                                                                 "base": base, "peak": peak})
        time.sleep(POLL_S)
    return {"hit": False, "reaction_s": None, "base": base, "peak": peak}


def _after_touch(c, rule, base, deg0, xyz0, rt, res: dict) -> dict | None:
    """Wait for release (or RELEASE_WAIT_S) while still guarding; track the peak of the press."""
    peak, t0 = res["peak"], time.monotonic()
    while time.monotonic() - t0 < RELEASE_WAIT_S:
        xyz, _, deg, _ = read_state(c)
        why = hold_problem(deg, xyz, deg0, xyz0, rt)
        e = efforts(c)
        if why or e is None:
            estop(c, why or "no effort reading")
            return None
        ds = deltas(e, base, rule)
        peak = max(peak, score(ds, base))
        if released(ds, base, rule):
            break
        time.sleep(POLL_S)
    return {**res, "peak": peak}


def plan(current, order, targets, lim) -> list:
    """Check the approach and every target-to-target path before anything moves."""
    poses = [targets[n] for n in order]
    why = path_problem(current, poses[0], approach_limits(current, lim, poses[0]))
    if why:
        raise SystemExit(f"approach to {order[0]} rejected: {why}")
    for (na, a), (nb, b) in zip(zip(order, poses), zip(order[1:], poses[1:])):
        why = path_problem(a, b, approach_limits(a, lim, b))   # one smooth move, checked every 2 deg
        if why:
            raise SystemExit(f"move {na} -> {nb} rejected: {why}")
    return poses


def execute(c, args, lim, targets, rule: TouchRule) -> None:
    from arm_p7_sdk import Controller

    preflight(c)
    xyz0, _, deg0, _ = read_state(c)
    order = reach_order(list(targets), args.reps)
    poses = plan(deg0, order, targets, lim)
    path = os.path.expanduser(f"~/reach_coach/logs/reach_{time.strftime('%Y%m%d_%H%M%S')}.csv")
    if not c.acquire_control(lease_ms=15000, renew_period_s=5.0):
        raise SystemExit("could not acquire control (another client?)")
    stopped, hits = False, 0
    try:
        require_not_moved(c)
        if not c.switch_controller(Controller.planning_control, timeout_ms=5000):
            raise SystemExit("switch to planning_control failed")
        require_fsm(c, "PLANNING_CONTROL")
        ok, _, drop = watch(c, Guard.make(xyz0, deg0, load_p7_cfg()["joint_limits_deg"], dz_m=0.001), HOLD_CHECK_S)
        log.info("hold check after brake release: ok=%s max drop %.1f mm", ok, 1000 * drop)
        if not ok:
            stopped = True
            return
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["rep", "target", "hit", "reaction_s", "thresholds", "peak_x_thr", "x_mm", "y_mm", "z_mm"])
            prev = deg0
            for k, (name, pose) in enumerate(zip(order, poses), start=1):
                if not run_segment(c, prev, pose, args.speed, segment_limits(lim, prev)):
                    stopped = True
                    log.error("stopped moving to rep %d (%s)", k, name)
                    return
                prev = pose
                xyz = read_state(c)[0]
                log.info("rep %2d/%d: %-6s presented at (%.0f, %.0f, %.0f) mm - touch the gripper", k,
                         len(order), name, *(1000 * v for v in xyz))
                res = wait_for_touch(c, rule, args.timeout, segment_limits(lim, pose))
                if res is None:
                    stopped = True
                    log.error("stopped while waiting at rep %d (%s)", k, name)
                    return
                hits += res["hit"]
                log.info("rep %2d: %s  reaction %s  peak %.1fx threshold (thresholds %s)", k,
                         "HIT " if res["hit"] else "MISS", f"{res['reaction_s']:.2f} s" if res["hit"] else "-",
                         res["peak"], " ".join(f"{t:.2f}" for t in res["base"].threshold))
                w.writerow([k, name, int(res["hit"]),
                            f"{res['reaction_s']:.3f}" if res["hit"] else "",
                            " ".join(f"{t:.2f}" for t in res["base"].threshold), f"{res['peak']:.2f}"] + [f"{1000 * v:.1f}" for v in xyz])
                f.flush()
                time.sleep(PAUSE_AFTER_S)
        log.info("reach loop complete: %d/%d hits; log %s", hits, len(order), path)
    finally:
        if not stopped:
            to_idle(c)
        c.release_control()
        log_service(c, "end")


def dry_run(c, args, lim, targets, rule: TouchRule) -> None:
    preflight(c)
    _, _, deg0, _ = read_state(c)
    order = reach_order(list(targets), args.reps)
    poses = plan(deg0, order, targets, lim)
    log.info("DRY RUN - nothing is sent to the arm")
    log_service(c, "now")
    log.info("start: %s", " ".join(f"{a:7.1f}" for a in deg0))
    log.info("order: %s", ", ".join(order))
    describe(poses)
    log.info("%d reps, all paths checked; speed %.2f, touch: any of J1-J4 over max(%.1f, %.0fx noise) for %d "
             "samples, timeout %.0f s", len(order), args.speed, rule.min_abs, rule.k, rule.consecutive, args.timeout)


def limits(p7):
    """Same limits as p7_random_motion --wide: vendor limits minus margin, swept J1, floor/self/clear box."""
    b = p7["clear_box_m"]
    lim = replace(wide_limits(p7["joint_limits_deg"], p7["joint_margin_deg"], sdk_clamp={3: (-140, None)}),
                  box_m=(tuple(b["x"]), tuple(b["y"]), b["top"]))
    return replace(lim, safe_range_deg=[list(p7["safe_range_deg"][0])] + [list(r) for r in lim.safe_range_deg[1:]])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reps", type=int, default=10)
    ap.add_argument("--speed", type=float, default=0.05)
    ap.add_argument("--timeout", type=float, default=8.0, help="seconds to wait for a touch per rep")
    ap.add_argument("--min-abs", type=float, default=TouchRule().min_abs, help="lowest touch threshold")
    ap.add_argument("--targets", help="comma list of p7.reach_targets names (default: all)")
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args()
    if not (1 <= a.reps <= MAX_REPS) or not (0.01 <= a.speed <= MAX_SPEED) or not (2 <= a.timeout <= 30):
        raise SystemExit(f"reps 1..{MAX_REPS}, speed 0.01..{MAX_SPEED}, timeout 2..30 s")
    if not (1.0 <= a.min_abs <= 10.0):
        raise SystemExit("--min-abs 1.0..10.0 (rebound after release reaches 0.8)")
    from arm_p7_sdk import AirbotClient

    p7 = load_p7_cfg()
    known = p7.get("reach_targets", {})
    names = a.targets.split(",") if a.targets else list(known)
    unknown = [n for n in names if n not in known]
    if unknown or not names:
        raise SystemExit(f"unknown targets {unknown}; known: {sorted(known)}")
    targets = {n: [float(v) for v in known[n]] for n in names}
    rule = replace(TouchRule(), min_abs=a.min_abs)
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-reach-loop") as c:
        (execute if a.yes else dry_run)(c, a, limits(p7), targets, rule)


if __name__ == "__main__":
    main()
