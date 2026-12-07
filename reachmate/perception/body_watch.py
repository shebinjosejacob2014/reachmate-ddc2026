"""Live body watcher for arm motion near a person: camera + pose in a thread, a stop check for the motion loop.

check(deg) is called every motion poll (20 ms) and returns a reason to stop, or None:
  - no camera frame for MAX_AGE_S, or no person for LOST_S
  - approach only: no VALID reading of the reaching wrist for LOST_S, or the median of the valid readings
    of the last MOVE_WINDOW_S more than HAND_MOVE_M from where the plan was made
  - the arm at its measured joints closer than LIVE_MARGIN_M to a body keep-out volume
A keypoint reading is valid only if its 3D point does not lie on the robot (depth taken from the arm when it
covers the keypoint in the image) and, for the wrist, it sits a forearm length from the elbow.
Every frame is logged to a CSV for review.
"""
from __future__ import annotations

import csv
import os
import threading
import time
from collections import deque
from typing import Optional

import numpy as np

from reachmate.perception.camera3d import Camera3D, point_3d
from reachmate.motion.p7_kinematics import _segment_distance, capsules
from reachmate.perception.reach_hand import Body3D, body_clearance, cam_to_base

MAX_AGE_S = 0.3
LOST_S = 0.5
HAND_MOVE_M = 0.05
MOVE_WINDOW_S = 0.3
MIN_VALID_IN_WINDOW = 3
LIVE_MARGIN_M = 0.05
MEDIAN_N = 3
KPT_CONF = 0.5
ON_ROBOT_M = 0.02              # a 3D reading this close to an arm capsule surface came from the robot
FOREARM_M = (0.12, 0.40)       # plausible elbow -> wrist distance


def _seg_dist_2d(p, a, b) -> float:     # kept for tests / overlays
    d = b - a
    L = float(d @ d)
    t = 0.0 if L < 1e-9 else min(1.0, max(0.0, float((p - a) @ d) / L))
    return float(np.linalg.norm(p - (a + t * d)))


class BodyWatcher:
    def __init__(self, T, keys: dict, pose_model: str, log_path: Optional[str] = None):
        from reachmate.perception.pose import PoseEstimator

        self.T = np.asarray(T, float)
        self.keys = keys
        self.pe = PoseEstimator({"pose": {"model_path": pose_model}})
        self.cam = Camera3D()
        self.hist = deque(maxlen=MEDIAN_N)
        self.wrist_hist = deque(maxlen=60)     # (t, xyz) valid readings of the reaching wrist
        self.t_frame = 0.0
        self.t_person = time.monotonic()
        self.t_wrist = time.monotonic()
        self.lock = threading.Lock()
        self.stop_evt = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.hand_keys = None
        self.hand_ref = None
        self.watch_hand = True
        self.error = None
        self.last_bgr = None
        self.deg = None                      # latest measured joints, from check()
        self.log_path = log_path
        self.last_reason = None

    def __enter__(self):
        self._csv = open(self.log_path, "w", newline="") if self.log_path else None
        self._w = csv.writer(self._csv) if self._csv else None
        if self._w:
            self._w.writerow(["t", "person", "wrist_px", "wrist_xyz_mm", "wrist_valid", "why_invalid"])
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.stop_evt.set()
        self.thread.join(timeout=2.0)
        self.cam.stop()
        if self._csv:
            self._csv.close()

    def _on_robot(self, X_base) -> bool:
        """True if the 3D point lies on (within ON_ROBOT_M of) the arm at its latest measured joints."""
        if self.deg is None:
            return False
        return any(_segment_distance(a, b, X_base, X_base) - r < ON_ROBOT_M for _, a, b, r in capsules(self.deg))

    def _run(self) -> None:
        try:
            while not self.stop_evt.is_set():
                fr = self.cam.read(500)
                if fr is None:
                    continue
                bgr, dmm = fr
                p = self.pe.main_person(self.pe.detect(bgr))
                pts, why_w, wuv = {}, "", None
                if p is not None:
                    for name, i in self.keys.items():
                        if p.conf[i] < KPT_CONF:
                            continue
                        X = point_3d(dmm, *p.kpts[i], self.cam.k)
                        if X is None:
                            continue
                        Xb = cam_to_base(X, self.T)
                        if self._on_robot(Xb):
                            if self.hand_keys and name == self.hand_keys[0]:
                                why_w = "depth on robot"
                            continue
                        pts[name] = Xb
                now = time.monotonic()
                wvalid = False
                if self.hand_keys:
                    wk, ek = self.hand_keys
                    if p is not None:
                        wuv = p.kpts[self.keys[wk]]
                    if wk in pts and ek in pts:
                        L = float(np.linalg.norm(pts[wk] - pts[ek]))
                        wvalid = FOREARM_M[0] <= L <= FOREARM_M[1]
                        why_w = "" if wvalid else f"forearm {1000 * L:.0f} mm"
                        if not wvalid:
                            pts.pop(wk)
                    elif not why_w:
                        why_w = "wrist or elbow missing"
                with self.lock:
                    self.last_bgr = bgr
                    self.t_frame = now
                    if pts:
                        self.t_person = now
                        self.hist.append(pts)
                    if wvalid:
                        self.t_wrist = now
                        self.wrist_hist.append((now, pts[self.hand_keys[0]]))
                if self._w:
                    wx = pts.get(self.hand_keys[0]) if self.hand_keys else None
                    self._w.writerow([f"{now:.3f}", int(p is not None),
                                      "" if wuv is None else f"{wuv[0]:.0f} {wuv[1]:.0f}",
                                      "" if wx is None else " ".join(f"{1000 * v:.0f}" for v in wx),
                                      int(wvalid), why_w])
        except Exception as e:     # surfaced through check(): the arm stops
            self.error = f"camera thread failed: {e}"

    def body(self) -> Optional[Body3D]:
        with self.lock:
            frames = list(self.hist)
        if not frames:
            return None
        names = {k for f in frames for k in f}
        med = {k: np.median([f[k] for f in frames if k in f], axis=0) for k in names}
        return Body3D(points=med)

    def wait_ready(self, timeout_s: float = 5.0) -> bool:
        t0 = time.monotonic()
        while time.monotonic() - t0 < timeout_s:
            with self.lock:
                if len(self.hist) >= MEDIAN_N:
                    return True
            time.sleep(0.05)
        return False

    def arm_for_reach(self, hand_keys, hand_ref) -> None:
        with self.lock:
            self.hand_keys, self.hand_ref, self.watch_hand = hand_keys, np.asarray(hand_ref), True
            self.wrist_hist.clear()
            self.t_wrist = time.monotonic()

    def _hand_problem(self, now: float) -> Optional[str]:
        with self.lock:
            t_wrist = self.t_wrist
            recent = [x for t, x in self.wrist_hist if t >= now - MOVE_WINDOW_S]
        if now - t_wrist > LOST_S:
            return f"hand not reliably visible for {now - t_wrist:.1f} s"
        if len(recent) >= MIN_VALID_IN_WINDOW:
            moved = float(np.linalg.norm(np.median(recent, axis=0) - self.hand_ref))
            if moved > HAND_MOVE_M:
                return f"hand moved {1000 * moved:.0f} mm since planning"
        return None

    def check(self, deg) -> Optional[str]:
        self.deg = list(deg)
        why = self._check(deg)
        self.last_reason = why
        return why

    def _check(self, deg) -> Optional[str]:
        if self.error:
            return self.error
        now = time.monotonic()
        with self.lock:
            t_frame, t_person = self.t_frame, self.t_person
        if now - t_frame > MAX_AGE_S:
            return f"camera stale ({now - t_frame:.2f} s)"
        if now - t_person > LOST_S:
            return "person not seen"
        if self.watch_hand and self.hand_keys and self.hand_ref is not None:
            why = self._hand_problem(now)
            if why:
                return why
        b = self.body()
        if b is None:
            return "no body data"
        gap = body_clearance(capsules(deg), b, self.hand_keys or ("", ""))
        if gap < LIVE_MARGIN_M:
            return f"arm {1000 * gap:.0f} mm from body keep-out"
        return None
