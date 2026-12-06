#!/usr/bin/env python3
"""Read-only live view of the gripper's own sensor: finger position, velocity, motor effort.

  python tools/p7_eef_live.py --seconds 60

Nothing is commanded: the arm stays as it is (idle, brakes on), the gripper stays in its current mode.
Logs 50 Hz to ~/reach_coach/logs/eef_live_<time>.csv for analysis.
"""
import argparse
import csv
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7_first_motion import POLL_S, load_p7_cfg  # noqa: E402

MAX_SECONDS = 300
SHOW_EVERY_S = 0.1
BASE_S = 1.0


def eef(c):
    s = c.get_eef_joint_state()
    return None if s is None else (float(s.eef_pos[0]), float(s.eef_vel[0]), float(s.eef_eff[0]))


def bar(v: float, scale: float) -> str:
    return "#" * min(50, int(abs(v) * scale))


def main() -> None:
    from arm_p7_sdk import AirbotClient

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seconds", type=float, default=60.0)
    a = ap.parse_args()
    if not (5 <= a.seconds <= MAX_SECONDS):
        raise SystemExit(f"--seconds 5..{MAX_SECONDS}")
    p7 = load_p7_cfg()
    path = os.path.expanduser(f"~/reach_coach/logs/eef_live_{time.strftime('%Y%m%d_%H%M%S')}.csv")
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-eef-live") as c, \
            open(path, "w", newline="") as f:
        print("gripper mode:", c.get_eef_mode(), flush=True)
        w = csv.writer(f)
        w.writerow(["t", "pos_mm", "vel", "eff"])
        t0, rows = time.monotonic(), []
        while time.monotonic() - t0 < BASE_S:
            s = eef(c)
            if s:
                rows.append(s)
            time.sleep(POLL_S)
        if not rows:
            raise SystemExit("no gripper reading")
        p0 = sum(r[0] for r in rows) / len(rows)
        e0 = sum(r[2] for r in rows) / len(rows)
        print(f"baseline: pos {p0:.2f} mm  eff {e0:.3f}\nPRESS / SQUEEZE / PUSH the gripper fingers now\n", flush=True)
        last = 0.0
        while time.monotonic() - t0 < a.seconds:
            s = eef(c)
            if s is None:
                time.sleep(POLL_S)
                continue
            pos, vel, eff = s
            t = time.monotonic() - t0
            w.writerow([f"{t:.3f}", f"{pos:.3f}", f"{vel:.4f}", f"{eff:.4f}"])
            if t - last >= SHOW_EVERY_S:
                print(f"\r\033[K dpos {pos - p0:+6.2f} mm {bar(pos - p0, 10):<20} deff {eff - e0:+6.3f} "
                      f"{bar(eff - e0, 20)}", end="", flush=True)
                last = t
            time.sleep(POLL_S)
        print(f"\n\nsaved {path}", flush=True)


if __name__ == "__main__":
    main()
