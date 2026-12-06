#!/usr/bin/env python3
"""Gripper touch test: gripper motor on (CSP) holding the fingers part-open, record its state while the
user touches / squeezes / pushes the fingers. The arm stays idle (brakes on).

  python tools/p7_gripper_touch.py --open 20 --seconds 60 --yes

Watchdog every 20 ms: any arm joint moving more than ARM_STILL_DEG -> e-stop. At the end the fingers
close to 0 and the gripper returns to idle mode. CSV: ~/reach_coach/logs/eef_touch_<time>.csv.
"""
import argparse
import csv
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7_first_motion import POLL_S, estop, load_p7_cfg, log, log_service, preflight  # noqa: E402
from p7_gripper_test import ARM_STILL_DEG, SPEED_MM_S, arm_deg, eef_state, go  # noqa: E402

MAX_OPEN_MM = 40.0
MAX_SECONDS = 120


def record(c, seconds: float, arm0, path: str) -> bool:
    """Returns False after an e-stop."""
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t", "pos_mm", "vel", "eff"])
        t0 = time.monotonic()
        while time.monotonic() - t0 < seconds:
            moved = max(abs(a - b) for a, b in zip(arm_deg(c), arm0))
            if moved > ARM_STILL_DEG:
                estop(c, f"arm joint moved {moved:.2f} deg during gripper touch test")
                return False
            pos, vel, eff = eef_state(c)
            w.writerow([f"{time.monotonic() - t0:.3f}", f"{pos:.3f}", f"{vel:.4f}", f"{eff:.4f}"])
            time.sleep(POLL_S)
    return True


def run(c, open_mm: float, seconds: float) -> None:
    from arm_p7_sdk import EEFControlMode

    preflight(c)
    if not c.get_eef_mode().get("has_eef"):
        raise SystemExit("no gripper detected")
    arm0 = arm_deg(c)
    path = os.path.expanduser(f"~/reach_coach/logs/eef_touch_{time.strftime('%Y%m%d_%H%M%S')}.csv")
    if not c.acquire_control(lease_ms=15000, renew_period_s=5.0):
        raise SystemExit("could not acquire control")
    switched = False
    try:
        if not c.switch_eef_control_mode(EEFControlMode.csp):
            raise SystemExit("switch gripper to csp failed")
        switched = True
        c.set_eef_speed(SPEED_MM_S)
        if not go(c, open_mm, arm0):
            return
        log.info("PRESS NOW: recording %.0f s to %s", seconds, path)
        if record(c, seconds, arm0, path):
            log.info("recording done; closing")
            go(c, 0.0, arm0)
    finally:
        if switched:
            log.info("gripper back to idle mode: %s", c.switch_eef_control_mode(EEFControlMode.idle))
        c.release_control()
        log_service(c, "end")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--open", type=float, default=20.0)
    ap.add_argument("--seconds", type=float, default=60.0)
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args()
    if not (5.0 <= a.open <= MAX_OPEN_MM) or not (5 <= a.seconds <= MAX_SECONDS):
        raise SystemExit(f"--open 5..{MAX_OPEN_MM} mm, --seconds 5..{MAX_SECONDS}")
    if not a.yes:
        raise SystemExit("this switches the gripper motor on: add --yes")
    from arm_p7_sdk import AirbotClient

    p7 = load_p7_cfg()
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-gripper-touch") as c:
        run(c, a.open, a.seconds)


if __name__ == "__main__":
    main()
