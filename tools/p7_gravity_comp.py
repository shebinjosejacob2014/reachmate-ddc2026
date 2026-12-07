#!/usr/bin/env python3
"""Hand-guiding session: P7 gravity compensation with automatic brake-on exit and recording.

  python tools/p7_gravity_comp.py                    # dry run: read-only, prints the plan
  python tools/p7_gravity_comp.py --seconds 60 --yes # really enter gravity compensation

The arm floats; a person moves it by hand. It leaves the mode (switch to idle = brakes on) when:
  - the time limit is reached, or the file ~/reach_coach/STOP_GC appears (touch it to end early),
  - the flange goes below --floor-mm, a joint comes within 0.5 deg of a limit, or any joint
    moves faster than 2 rad/s (runaway), or the arm stops answering.
If the switch to idle fails, the software e-stop is triggered.
Joint angles, velocities, efforts and flange pose are recorded at 10 Hz to logs/gc_<time>.csv.

Safety: someone HOLDS the arm before entry and while exiting (brakes clamp where it is).
Second person on the base power button. Nobody else within reach.
"""
import argparse
import csv
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7_first_motion import record_stop, estop, load_p7_cfg, log, log_service, preflight, read_state, require_fsm  # noqa: E402
from reachmate.motion.p7_guard import escape_limits, gc_violation  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STOP_FILE = os.path.join(ROOT, "STOP_GC")
LOG_DIR = os.path.join(ROOT, "logs")
POLL_S = 0.02
RECORD_EVERY_S = 0.1
STATUS_EVERY_S = 2.0
MAX_SECONDS = 300
UNTIL_STOP_SECONDS = 4 * 3600   # --until-stop: one continuous float, ended by STOP_GC (no 5-minute rollover)
WARN_BAND_DEG = 10.0            # warn when a joint is this close to a limit (it brakes at 0.5 deg)
STRETCHED_M = 0.45              # flange this far out horizontally = heavily loaded pose
DEFAULT_FLOOR_MM = 10.0


def brake(c, reason: str) -> bool:
    """Leave gravity compensation: idle = brakes on. E-stop if that fails. Returns True if idle."""
    from arm_p7_sdk import Controller

    log.info("leaving gravity compensation: %s", reason)
    if c.switch_controller(Controller.idle, timeout_ms=3000):
        time.sleep(1.0)
        log_service(c, "after switch to idle")
        record_stop(c)
        return True
    estop(c, f"switch to idle failed ({reason})")
    return False


def near_limits(deg, limits, band: float) -> str:
    """'J4 -138.2 (limit -145)' for every joint within `band` deg of a limit, '' if none."""
    out = []
    for i, (a, (lo, hi)) in enumerate(zip(deg or [], limits), start=1):
        if a - lo < band:
            out.append(f"J{i} {a:.1f} (limit {lo})")
        elif hi - a < band:
            out.append(f"J{i} {a:.1f} (limit {hi})")
    return ", ".join(out)


def session(c, seconds: float, limits, floor_z: float, writer) -> str:
    """Poll until a stop condition; record rows. Returns the stop reason."""
    t0 = last_rec = last_status = time.monotonic()
    last_warn = 0.0
    while True:
        now = time.monotonic()
        if now - t0 >= seconds:
            return f"time limit {seconds:.0f} s reached"
        if os.path.exists(STOP_FILE):
            return "STOP_GC file found"
        xyz, quat, deg, vel = read_state(c)
        reason = gc_violation(xyz, deg, vel, limits, floor_z)
        if reason:
            return reason
        if now - last_rec >= RECORD_EVERY_S:
            js = c.get_arm_joint_state()
            eff = list(js.efforts) if js else [float("nan")] * 7
            writer.writerow([round(now - t0, 3), *[round(a, 3) for a in deg], *[round(v, 4) for v in vel],
                             *[round(e, 3) for e in eff], *[round(1000 * p, 1) for p in xyz], *quat])
            last_rec = now
        near = near_limits(deg, limits, WARN_BAND_DEG)
        if near and now - last_warn >= 1.0:
            print("\a", end="", flush=True)
            log.warning("NEAR LIMIT: %s - move away or it will brake", near)
            last_warn = now
        if now - last_status >= STATUS_EVERY_S:
            log.info("t=%3.0fs flange mm (%.0f, %.0f, %.0f) deg %s", now - t0, *(1000 * p for p in xyz),
                     [round(a, 1) for a in deg])
            last_status = now
        time.sleep(POLL_S)


def run(c, seconds: float, limits, floor_z: float) -> None:
    preflight(c)
    xyz0, _, deg0, _ = read_state(c)
    if deg0 is not None:
        esc = escape_limits(deg0, limits)
        if esc != [list(l) for l in limits]:
            log.warning("starting at a joint limit: only motion away from it is allowed (limits %s)", esc)
        limits = esc
    if gc_violation(xyz0, deg0, [0.0] * 7, limits, floor_z):
        raise SystemExit(f"start state not allowed: {gc_violation(xyz0, deg0, [0.0] * 7, limits, floor_z)}")
    if os.path.exists(STOP_FILE):
        os.remove(STOP_FILE)
    os.makedirs(LOG_DIR, exist_ok=True)
    path = os.path.join(LOG_DIR, time.strftime("gc_%Y%m%d_%H%M%S.csv"))
    if not c.acquire_control(lease_ms=15000, renew_period_s=5.0):
        raise SystemExit("could not acquire control (another client?)")
    braked = False
    try:
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["t", *[f"j{i}_deg" for i in range(1, 8)], *[f"j{i}_vel" for i in range(1, 8)],
                        *[f"j{i}_eff" for i in range(1, 8)], "x_mm", "y_mm", "z_mm", "qx", "qy", "qz", "qw"])
            if not c.enter_gravity_compensation_mode(timeout_ms=3000):
                raise SystemExit("enter gravity compensation failed")
            require_fsm(c, "GRAVITY_COMPENSATION")
            log_service(c, "after entering gravity compensation")
            log.info("ARM IS FLOATING - guide it by hand. Ends in %.0f s or on STOP_GC.", seconds)
            reason = session(c, seconds, limits, floor_z, w)
        braked = brake(c, reason)
        xyz, _, deg, _ = read_state(c)
        if xyz is not None and "limit" in reason and (xyz[0] ** 2 + xyz[1] ** 2) ** 0.5 > STRETCHED_M:
            log.warning(">>> KEEP HOLDING THE ARM: braked at a joint limit in a STRETCHED pose (flange %.0f cm "
                        "out). Start gravity compensation again and fold it back before letting go.",
                        100 * (xyz[0] ** 2 + xyz[1] ** 2) ** 0.5)
        if xyz:
            log.info("final: flange mm (%.1f, %.1f, %.1f), deg %s", *(1000 * p for p in xyz),
                     [round(a, 2) for a in deg])
        log.info("recording: %s", path)
    finally:
        if not braked:
            brake(c, "cleanup")
        c.release_control()


def dry_run(c, seconds: float, limits, floor_z: float) -> None:
    preflight(c)
    xyz, _, deg, _ = read_state(c)
    log.info("DRY RUN - nothing is sent to the arm")
    log_service(c, "now")
    log.info("now: flange mm (%.1f, %.1f, %.1f), deg %s", *(1000 * p for p in xyz), [round(a, 2) for a in deg])
    log.info("start check: %s", gc_violation(xyz, deg, [0.0] * 7, limits, floor_z) or "ok")
    log.info("session: up to %.0f s; end early: touch %s", seconds, STOP_FILE)
    log.info("auto brake: flange < %.0f mm, joint within 0.5 deg of limit, speed > 2 rad/s, no reading",
             1000 * floor_z)
    log.info("records 10 Hz to %s/gc_<time>.csv", LOG_DIR)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seconds", type=float, default=60.0, help=f"session length, max {MAX_SECONDS}")
    ap.add_argument("--floor-mm", type=float, default=DEFAULT_FLOOR_MM, help="brake if flange goes below")
    ap.add_argument("--until-stop", action="store_true",
                    help=f"one continuous float until ~/reach_coach/STOP_GC exists (max {UNTIL_STOP_SECONDS} s)")
    ap.add_argument("--yes", action="store_true", help="really enter the mode (without it: dry run)")
    a = ap.parse_args()
    if a.until_stop:
        a.seconds = UNTIL_STOP_SECONDS
    elif not (0 < a.seconds <= MAX_SECONDS):
        raise SystemExit(f"--seconds must be in (0, {MAX_SECONDS}]")
    from arm_p7_sdk import AirbotClient

    p7 = load_p7_cfg()
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-gravity-comp") as c:
        (run if a.yes else dry_run)(c, a.seconds, p7["joint_limits_deg"], a.floor_mm / 1000)


if __name__ == "__main__":
    main()
