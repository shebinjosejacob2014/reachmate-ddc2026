#!/usr/bin/env python3
"""Live touch view: the arm holds its current pose, a bar shows the J2 effort change, touches are counted.

  python tools/p7_touch_live.py --seconds 90 --yes      # brakes off, hold, show live (Ctrl+C ends early)

Watchdog as in the reach loop (joint push / drop / model checks -> e-stop). The baseline follows slow
drift (e.g. the controller's rebound after a press) only while nobody is touching.
"""
import argparse
import os
import sys
import time
from dataclasses import replace

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7_first_motion import (require_not_moved, HOLD_CHECK_S, POLL_S, Guard, estop, load_p7_cfg,  # noqa: E402
                             log_service, preflight, read_state, require_fsm, to_idle, watch)
from p7_random_motion import segment_limits  # noqa: E402
from p7_reach_loop import BASELINE_S, efforts, hold_problem, limits  # noqa: E402
from p7_touch import TouchRule, deltas, follow, make_baseline, released, score, step, touched  # noqa: E402

MAX_SECONDS = 180
DRIFT_ALPHA = 0.02        # baseline follow rate while idle (per 20 ms sample)
DRIFT_SCORE = 0.6         # only follow while every joint is below 0.6 x its threshold
BAR_SCALE = 10            # characters per 1x threshold
SHOW_EVERY_S = 0.1


def bar(x: float) -> str:
    """x = |delta| / threshold; '|' marks the threshold."""
    n = min(60, int(x * BAR_SCALE))
    return "".join("#" if i < n else ("|" if i == BAR_SCALE else " ") for i in range(max(n, BAR_SCALE + 1)))


def live(c, seconds: float, rule: TouchRule, rt) -> bool:
    """Returns False after an e-stop."""
    xyz0, _, deg0, _ = read_state(c)
    rows, t0 = [], time.monotonic()
    while time.monotonic() - t0 < BASELINE_S:
        e = efforts(c)
        if e is None:
            estop(c, "no effort reading")
            return False
        rows.append(e)
        time.sleep(POLL_S)
    base, run, count, in_touch, peak = make_baseline(rows, rule), 0, 0, False, 0.0
    thr = " ".join(f"J{j + 1} {t:.2f}" for j, t in zip(rule.joints, base.threshold))
    print(f"\nREADY - touch the gripper. Thresholds: {thr} ('|' on the bar = threshold)\n", flush=True)
    t_end, last_show = time.monotonic() + seconds, 0.0
    while time.monotonic() < t_end:
        xyz, _, deg, _ = read_state(c)
        why = hold_problem(deg, xyz, deg0, xyz0, rt)
        e = efforts(c)
        if why or e is None:
            print(flush=True)
            estop(c, why or "no effort reading")
            return False
        ds = deltas(e, base, rule)
        x = score(ds, base)
        run = step(run, ds, base)
        if not in_touch and touched(run, rule):
            in_touch, count, peak = True, count + 1, x
            print(f"\r\033[K>>> TOUCH {count} detected  " + " ".join(f"{d:+.2f}" for d in ds), flush=True)
        elif in_touch:
            peak = max(peak, x)
            if released(ds, base, rule):
                in_touch = False
                print(f"\r\033[K    released, peak {peak:.1f}x threshold", flush=True)
        elif x < DRIFT_SCORE:
            base = follow(base, ds, DRIFT_ALPHA)
        now = time.monotonic()
        if now - last_show >= SHOW_EVERY_S:
            print(f"\r\033[K J1-J4 " + " ".join(f"{d:+5.2f}" for d in ds) + f"  {x:4.1f}x {bar(x)}",
                  end="", flush=True)
            last_show = now
        time.sleep(POLL_S)
    print(f"\n\nend: {count} touches detected", flush=True)
    return True


def main() -> None:
    from arm_p7_sdk import AirbotClient, Controller

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seconds", type=float, default=90.0)
    ap.add_argument("--min-abs", type=float, default=TouchRule().min_abs)
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args()
    if not (5 <= a.seconds <= MAX_SECONDS) or not (1.0 <= a.min_abs <= 10.0):
        raise SystemExit(f"--seconds 5..{MAX_SECONDS}, --min-abs 1.0..10.0")
    if not a.yes:
        raise SystemExit("this releases the brakes and holds the arm: add --yes")
    p7 = load_p7_cfg()
    rule = replace(TouchRule(), min_abs=a.min_abs)
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-touch-live") as c:
        preflight(c)
        xyz0, _, deg0, _ = read_state(c)
        if not c.acquire_control(lease_ms=15000, renew_period_s=5.0):
            raise SystemExit("could not acquire control")
        stopped = False
        try:
            require_not_moved(c)
            if not c.switch_controller(Controller.planning_control, timeout_ms=5000):
                raise SystemExit("switch to planning_control failed")
            require_fsm(c, "PLANNING_CONTROL")
            ok, _, _ = watch(c, Guard.make(xyz0, deg0, p7["joint_limits_deg"], dz_m=0.001), HOLD_CHECK_S)
            if not ok:
                stopped = True
                return
            try:
                stopped = not live(c, a.seconds, rule, segment_limits(limits(p7), deg0))
            except KeyboardInterrupt:
                print("\nended by Ctrl+C", flush=True)
        finally:
            if not stopped:
                to_idle(c)
            c.release_control()
            log_service(c, "end")


if __name__ == "__main__":
    main()
