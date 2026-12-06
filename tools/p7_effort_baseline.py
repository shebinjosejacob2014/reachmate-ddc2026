#!/usr/bin/env python3
"""Contact test step 0: log joint efforts while the arm holds still (no motion commanded).

  python tools/p7_effort_baseline.py                    # read-only: one idle effort sample
  python tools/p7_effort_baseline.py --seconds 30 --yes # brakes off, hold in planning_control, log 50 Hz

Watchdog: any joint moving more than HOLD_DEG from its start, or the gripper point dropping more than
DROP_MM -> e-stop. CSV: ~/reach_coach/logs/effort_<time>.csv. Summary per joint at the end.
"""
import argparse
import csv
import math
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7_effort import effort_stats  # noqa: E402
from p7_first_motion import require_not_moved, estop, load_p7_cfg, log, log_service, preflight, require_fsm, to_idle  # noqa: E402

HOLD_DEG = 0.5             # default; --hold-deg up to MAX_HOLD_DEG for deliberate press tests
DROP_MM = 2.0
PERIOD_S = 0.02
MAX_SECONDS = 120
MAX_HOLD_DEG = 2.0


def sample(c):
    js, pose = c.get_arm_joint_state(), c.get_end_pose()
    if js is None or pose is None:
        return None
    return ([math.degrees(a) for a in js.angles], list(js.velocities), list(js.efforts),
            [1000 * v for v in pose.position])


def hold_and_log(c, seconds: float, path: str, hold_deg: float = HOLD_DEG):
    first = sample(c)
    if first is None:
        raise SystemExit("no reading from arm")
    deg0, _, _, xyz0 = first
    rows, t0 = [], time.monotonic()
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t"] + [f"j{i}_deg" for i in range(1, 8)] + [f"j{i}_vel" for i in range(1, 8)]
                   + [f"j{i}_eff" for i in range(1, 8)] + ["x_mm", "y_mm", "z_mm"])
        while time.monotonic() - t0 < seconds:
            s = sample(c)
            if s is None:
                estop(c, "no reading from arm")
                return None
            deg, vel, eff, xyz = s
            moved = max(abs(a - b) for a, b in zip(deg, deg0))
            if moved > hold_deg or xyz0[2] - xyz[2] > DROP_MM:
                estop(c, f"arm moved while holding: {moved:.2f} deg, drop {xyz0[2] - xyz[2]:.1f} mm")
                return None
            w.writerow([f"{time.monotonic() - t0:.3f}"] + [f"{v:.4f}" for v in deg + vel + eff]
                       + [f"{v:.1f}" for v in xyz])
            rows.append(eff)
            time.sleep(PERIOD_S)
    return rows


def run(c, seconds: float, hold_deg: float = HOLD_DEG) -> None:
    from arm_p7_sdk import Controller

    preflight(c)
    path = os.path.expanduser(f"~/reach_coach/logs/effort_{time.strftime('%Y%m%d_%H%M%S')}.csv")
    if not c.acquire_control(lease_ms=15000, renew_period_s=5.0):
        raise SystemExit("could not acquire control")
    stopped = False
    try:
        require_not_moved(c)
        if not c.switch_controller(Controller.planning_control, timeout_ms=5000):
            raise SystemExit("switch to planning_control failed")
        require_fsm(c, "PLANNING_CONTROL")
        log.info("holding %.0f s, logging efforts to %s", seconds, path)
        rows = hold_and_log(c, seconds, path, hold_deg)
        if rows is None:
            stopped = True
            return
        log.info("%d samples; per joint efforts (driver units):", len(rows))
        for i, s in enumerate(effort_stats(rows), start=1):
            log.info("  J%d mean %7.3f  std %6.3f  min %7.3f  max %7.3f  band %6.3f", i, s["mean"], s["std"],
                     s["min"], s["max"], s["band"])
    finally:
        if not stopped:
            to_idle(c)
        c.release_control()
        log_service(c, "end")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seconds", type=float, default=30.0)
    ap.add_argument("--hold-deg", type=float, default=HOLD_DEG, help="e-stop if any joint moves more (press tests)")
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args()
    if not (5 <= a.seconds <= MAX_SECONDS):
        raise SystemExit(f"--seconds 5..{MAX_SECONDS}")
    if not (0.1 <= a.hold_deg <= MAX_HOLD_DEG):
        raise SystemExit(f"--hold-deg 0.1..{MAX_HOLD_DEG}")
    from arm_p7_sdk import AirbotClient

    p7 = load_p7_cfg()
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-effort-baseline") as c:
        if a.yes:
            run(c, a.seconds, a.hold_deg)
        else:
            log_service(c, "now")
            s = sample(c)
            log.info("idle sample: deg %s eff %s", [round(v, 2) for v in s[0]], [round(v, 3) for v in s[2]])


if __name__ == "__main__":
    main()
