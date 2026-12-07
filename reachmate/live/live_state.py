"""Live state for the session screen: a JSON file + an annotated camera frame, written atomically, read by the
web page served by tools/live_server.py (big instruction text, envelope bars, events, browser speech).

The session calls:
  live.instruction(text)           # every ">>>" prompt (spoken by the page)
  live.event(text)                 # personal best / level up / unlock / sit back (spoken + feed)
  live.set(rep=..., reps=..., phase=..., target=..., success_pct=..., directions={...})
A FrameWriter thread draws skeleton, current target and gripper direction onto the latest camera frame.
"""
from __future__ import annotations

import json
import os
import threading
import time
from typing import Optional

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # reachmate/live/ -> repo
LIVE_DIR = os.path.join(REPO, "logs", "live")
FRAME_HZ = 5.0


def _atomic_write(path: str, data: bytes) -> None:
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


class LiveState:
    def __init__(self, live_dir: str = LIVE_DIR):
        self.dir = live_dir
        os.makedirs(self.dir, exist_ok=True)
        self.lock = threading.Lock()
        self.s = {"t": time.time(), "instruction": "Getting ready", "instr_id": 0, "events": [], "event_id": 0,
                  "rep": 0, "reps": 0, "phase": "", "target": "", "success_pct": None, "directions": {},
                  "status": "starting"}
        self._flush()

    def _flush(self) -> None:
        self.s["t"] = time.time()
        _atomic_write(os.path.join(self.dir, "state.json"), json.dumps(self.s).encode())

    def set(self, **kw) -> None:
        with self.lock:
            self.s.update(kw)
            self._flush()

    def instruction(self, text: str) -> None:
        with self.lock:
            self.s["instruction"] = text
            self.s["instr_id"] += 1
            self._flush()

    def event(self, text: str) -> None:
        with self.lock:
            self.s["events"] = ([{"id": self.s["event_id"] + 1, "text": text, "t": time.time()}] + self.s["events"])[:8]
            self.s["event_id"] += 1
            self._flush()


class FrameWriter:
    """Annotated camera frames at FRAME_HZ: skeleton (body points), current target, gripper direction."""

    def __init__(self, cs, watcher, T, live_dir: str = LIVE_DIR):
        self.cs, self.w, self.T, self.dir = cs, watcher, np.asarray(T), live_dir
        self.target_deg: Optional[list] = None
        self.label = ""
        self.stop_evt = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.stop_evt.set()
        self.thread.join(timeout=2.0)

    def _px(self, p):
        k = self.cs.k
        c = self.T[:3, :3] @ np.asarray(p) + self.T[:3, 3]
        return int(k.fx * c[0] / c[2] + k.cx), int(k.fy * c[1] / c[2] + k.cy)

    def _run(self) -> None:
        import cv2

        from reachmate.motion.p7_ik import gripper_axis
        from reachmate.motion.p7_kinematics import fk_points
        bones = [("l_sho", "r_sho"), ("l_sho", "l_elbow"), ("l_elbow", "l_wrist"), ("r_sho", "r_elbow"),
                 ("r_elbow", "r_wrist"), ("l_sho", "l_hip"), ("r_sho", "r_hip"), ("l_hip", "r_hip"),
                 ("l_hip", "l_knee"), ("r_hip", "r_knee")]
        while not self.stop_evt.is_set():
            t0 = time.monotonic()
            try:
                f = self.cs.latest()
                if f is not None:
                    img = f.bgr.copy()
                    b = self.w.body()
                    if b is not None:
                        for a_, b_ in bones:
                            if a_ in b.points and b_ in b.points:
                                cv2.line(img, self._px(b.points[a_]), self._px(b.points[b_]), (80, 220, 80), 3)
                        for p in b.points.values():
                            cv2.circle(img, self._px(p), 5, (80, 220, 80), -1)
                    if self.target_deg is not None:
                        tip = fk_points(self.target_deg)["fingertips"]
                        q = self._px(tip)
                        cv2.circle(img, q, 16, (0, 200, 255), 3)
                        cv2.arrowedLine(img, q, self._px(tip + 0.10 * gripper_axis(self.target_deg)), (0, 200, 255),
                                        3, tipLength=0.3)
                        cv2.putText(img, self.label, (q[0] + 20, q[1] - 12), 0, 0.8, (0, 200, 255), 2)
                    ok, jpg = cv2.imencode(".jpg", cv2.resize(img, (960, 540)), [cv2.IMWRITE_JPEG_QUALITY, 75])
                    if ok:
                        _atomic_write(os.path.join(self.dir, "frame.jpg"), jpg.tobytes())
            except Exception:  # noqa: BLE001 - the screen must never disturb the session
                pass
            time.sleep(max(0.0, 1.0 / FRAME_HZ - (time.monotonic() - t0)))
