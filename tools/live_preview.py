#!/usr/bin/env python3
"""Camera + skeleton on the live screen WITHOUT the arm (setup / positioning). Never touches the arm.

  python tools/live_preview.py            # runs until ~/reach_coach/STOP_PREVIEW exists or Ctrl-C
The session needs the camera: start a session only after stopping this (touch STOP_PREVIEW).
Shows on the page: live camera, skeleton, and the shoulder distance to the arm base (seat guidance).
"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reachmate.perception import calib_check  # noqa: E402
from reachmate.perception.camera_stream import CameraStream  # noqa: E402
from reachmate.live.live_state import FrameWriter, LiveState  # noqa: E402
from reachmate.perception.session_watch import SessionWatcher  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
STOP = os.path.join(ROOT, "STOP_PREVIEW")
SEAT_GOOD_M = (0.85, 1.10)       # training-shoulder distance from the arm base (same range as the session)
TURN_OK_DEG = 25.0               # chest within this of facing the arm base
STEADY_S = 2.0


def main():
    if os.path.exists(STOP):
        os.remove(STOP)
    T, _ = calib_check.load(os.path.join(ROOT, "calib", "T_cam_base.json"))
    live = LiveState()
    live.set(status="preview", phase="preview", rep=0, reps=0, directions={})
    live.instruction("Preview - sit in the chair facing the arm")
    with CameraStream() as cs, SessionWatcher(cs, T) as w, FrameWriter(cs, w, T):
        last = ""
        while not os.path.exists(STOP):
            now = time.monotonic()
            hist = [p for t, p in w.history() if t >= now - STEADY_S and "l_sho" in p and "r_sho" in p]
            msg = "Preview - sit in the chair facing the arm"
            if len(hist) >= 10:
                ls = np.median([p["l_sho"] for p in hist], axis=0)      # 2 s median: steady seat guidance
                rs = np.median([p["r_sho"] for p in hist], axis=0)
                d = float(np.linalg.norm(ls[:2]))                        # training (left) shoulder -> arm base
                mid = (ls + rs) / 2
                across = (rs - ls)[:2]
                facing = np.array([across[1], -across[0]])              # chest normal (horizontal)
                to_arm = -mid[:2]
                if facing @ to_arm < 0:
                    facing = -facing
                turn = float(np.degrees(np.arccos(np.clip(facing @ to_arm / (np.linalg.norm(facing) * np.linalg.norm(to_arm) + 1e-9), -1, 1))))
                if turn > TURN_OK_DEG:
                    msg = f"Turn the chair about {turn:.0f} deg to face the arm (gripper straight in front of your chest)"
                elif d > SEAT_GOOD_M[1]:
                    msg = f"Left shoulder {100 * d:.0f} cm from the arm's base plate - move about {100 * (d - 1.10):.0f} cm closer"
                elif d < SEAT_GOOD_M[0]:
                    msg = f"Left shoulder {100 * d:.0f} cm from the arm's base plate - move about {100 * (0.85 - d):.0f} cm back"
                else:
                    msg = f"Good position - facing the arm, left shoulder {100 * d:.0f} cm from its base plate"
            if msg != last:
                live.instruction(msg)
                last = msg
            time.sleep(0.5)
    live.instruction("Preview stopped")


if __name__ == "__main__":
    main()
