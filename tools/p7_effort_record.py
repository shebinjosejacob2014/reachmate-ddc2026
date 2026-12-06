#!/usr/bin/env python3
"""Read-only recorder: joint angles, velocities and efforts at ~50 Hz while another tool moves the arm.

  python tools/p7_effort_record.py --tag home_move --seconds 120
Stops after --seconds or when ~/reach_coach/STOP_REC exists. Takes no control lease, sends no commands.
"""
import argparse
import csv
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7_first_motion import load_p7_cfg, log  # noqa: E402

PERIOD_S = 0.02
STOP_FILE = os.path.expanduser("~/reach_coach/STOP_REC")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--seconds", type=float, default=120.0)
    a = ap.parse_args()
    if not (1 <= a.seconds <= 900) or not a.tag.replace("_", "").isalnum():
        raise SystemExit("--seconds 1..900, --tag letters/digits/_ only")
    from arm_p7_sdk import AirbotClient

    if os.path.exists(STOP_FILE):
        os.remove(STOP_FILE)
    path = os.path.expanduser(f"~/reach_coach/logs/eff_{a.tag}_{time.strftime('%Y%m%d_%H%M%S')}.csv")
    p7 = load_p7_cfg()
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-effort-rec") as c, \
            open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t", "fsm"] + [f"j{i}_deg" for i in range(1, 8)] + [f"j{i}_vel" for i in range(1, 8)]
                   + [f"j{i}_eff" for i in range(1, 8)])
        t0, n, last_fsm_t, fsm = time.monotonic(), 0, 0.0, ""
        log.info("recording to %s", path)
        while time.monotonic() - t0 < a.seconds and not os.path.exists(STOP_FILE):
            now = time.monotonic()
            if now - last_fsm_t >= 0.5:
                s = c.get_service_state()
                fsm, last_fsm_t = (s.fsm_state if s else "?"), now
            js = c.get_arm_joint_state()
            if js is not None:
                w.writerow([f"{now - t0:.3f}", fsm] + [f"{math.degrees(v):.4f}" for v in js.angles]
                           + [f"{v:.4f}" for v in list(js.velocities) + list(js.efforts)])
                n += 1
            time.sleep(PERIOD_S)
        log.info("stopped after %.0f s, %d samples", time.monotonic() - t0, n)


if __name__ == "__main__":
    main()
