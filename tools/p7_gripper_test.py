#!/usr/bin/env python3
"""Slow open/close check of the G2P gripper; the arm itself stays idle.

  python tools/p7_gripper_test.py                 # read-only: print gripper state
  python tools/p7_gripper_test.py --open 45 --yes # open to 45 mm, then close to 0
  python tools/p7_gripper_test.py --close-only --yes  # only close to 0

Watchdog every 20 ms: any arm joint moving more than ARM_STILL_DEG from its start -> e-stop.
Gripper commands use the CSP mode of the vendor examples with a low current threshold.
"""
import argparse
import math
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7_first_motion import POLL_S, estop, load_p7_cfg, log, log_service, preflight  # noqa: E402

OPEN_MAX_MM = 90.0
SPEED_MM_S = 20.0          # vendor keyboard example uses 200
EFF_LIMIT = [4.0]          # vendor keyboard example default current threshold
ARM_STILL_DEG = 0.5
ON_TARGET_MM = 1.5
STILL_MM, STILL_S = 0.3, 1.0
MOVE_TIMEOUT_S = 20.0
LOG_EVERY_S = 0.5


def eef_state(c):
    s = c.get_eef_joint_state()
    return float(s.eef_pos[0]), float(s.eef_vel[0]), float(s.eef_eff[0])


def arm_deg(c):
    return [math.degrees(a) for a in c.get_arm_joint_state().angles]


def go(c, target_mm: float, arm0) -> bool:
    from arm_p7_sdk import EEFMoveOptions

    if not c.move_eef([target_mm], EEFMoveOptions(eff=EFF_LIMIT, blocking=False)):
        log.error("gripper command to %.1f mm rejected", target_mm)
        return False
    t0 = time.monotonic()
    hist, last_log = [], 0.0
    while time.monotonic() - t0 < MOVE_TIMEOUT_S:
        deg = arm_deg(c)
        moved = max(abs(a - b) for a, b in zip(deg, arm0))
        if moved > ARM_STILL_DEG:
            estop(c, f"arm joint moved {moved:.2f} deg during gripper test")
            return False
        pos, vel, eff = eef_state(c)
        now = time.monotonic()
        if now - last_log >= LOG_EVERY_S:
            log.info("t=%4.1fs gripper %6.2f mm  vel %7.3f  eff %7.3f  arm moved %.3f deg", now - t0, pos, vel, eff, moved)
            last_log = now
        hist = [(t, p) for t, p in hist if t >= now - STILL_S] + [(now, pos)]
        still = now - hist[0][0] >= STILL_S * 0.9 and max(p for _, p in hist) - min(p for _, p in hist) <= STILL_MM
        if still and now - t0 > STILL_S:
            log.info("gripper settled at %.2f mm (asked %.1f), eff %.3f", pos, target_mm, eff)
            if abs(pos - target_mm) > ON_TARGET_MM:
                log.warning("gripper stopped %.1f mm from target (blocked or range differs)", pos - target_mm)
            return True
        time.sleep(POLL_S)
    log.error("gripper did not settle within %.0f s", MOVE_TIMEOUT_S)
    return False


def run(c, open_mm: float, close_only: bool = False) -> None:
    from arm_p7_sdk import EEFControlMode

    preflight(c)
    if not c.get_eef_mode().get("has_eef"):
        raise SystemExit("no gripper detected")
    arm0 = arm_deg(c)
    log.info("start: gripper %.2f mm vel %.3f eff %.3f", *eef_state(c))
    if not c.acquire_control(lease_ms=15000, renew_period_s=5.0):
        raise SystemExit("could not acquire control")
    switched = False
    try:
        if not c.switch_eef_control_mode(EEFControlMode.csp):
            raise SystemExit("switch gripper to csp failed")
        switched = True
        log.info("gripper mode: %s", c.get_eef_mode())
        c.set_eef_speed(SPEED_MM_S)
        if close_only or go(c, open_mm, arm0):
            go(c, 0.0, arm0)
    finally:
        if switched:
            ok = c.switch_eef_control_mode(EEFControlMode.idle)
            log.info("gripper back to idle mode: %s", ok)
        c.release_control()
        log_service(c, "end")
        log.info("end: gripper %.2f mm vel %.3f eff %.3f", *eef_state(c))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--open", type=float, default=45.0)
    ap.add_argument("--close-only", action="store_true", help="skip the open move, only close to 0 mm")
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args()
    if not (5.0 <= a.open <= OPEN_MAX_MM):
        raise SystemExit(f"--open must be 5..{OPEN_MAX_MM} mm")
    from arm_p7_sdk import AirbotClient

    p7 = load_p7_cfg()
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-gripper-test") as c:
        if a.yes:
            run(c, a.open, a.close_only)
        else:
            log_service(c, "now")
            log.info("gripper mode %s; state %.2f mm vel %.3f eff %.3f", c.get_eef_mode(), *eef_state(c))


if __name__ == "__main__":
    main()
