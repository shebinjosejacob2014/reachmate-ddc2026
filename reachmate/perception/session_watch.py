"""Session watcher for the rehab rep loop: pose on every camera frame (shared CameraStream), 3D keypoints in the
robot base frame, hand-at-rest state, and the stop rules while the arm moves.

check_move(deg) -> None | ("stop", why) | ("estop", why), called every servo cycle while the arm MOVES:
  stop : camera frames stale > MAX_AGE_S, person not seen > LOST_S, and
         mode "rest"    : a hand left rest (hand_rest.hand_out)
         mode "approach": the held-out training wrist moved > HAND_MOVE_M or is not seen (hand initialiser)
  estop: any arm part closer than LIVE_MARGIN_M to a body keep-out volume (head, torso, forearms; in
         "approach" mode the training forearm is excluded, the gripper is meant to come to that hand)
Keypoints whose 3D point lies on the robot itself (depth from the arm covering them) are dropped.
"""
from __future__ import annotations

import threading
import time
from collections import deque
from typing import Dict, Optional

import numpy as np

from reachmate.perception import hand_rest
from reachmate.perception.camera3d import point_3d
from reachmate.motion.p7_kinematics import _segment_distance, capsules
from reachmate.perception.reach_hand import HEAD_RADIUS, LIMB_RADIUS, TORSO_RADIUS, Body3D, cam_to_base

MAX_AGE_S = 0.3
LOST_S = 0.5
LIVE_MARGIN_M = 0.05
HAND_MOVE_M = 0.06
MOVE_N = 5                 # consecutive valid readings needed to call a hand move
MOVE_WINDOW_S = 0.4
APPROACH_LOST_S = 0.8
FOREARM_M = (0.12, 0.40)
FOREARM_TOL = 0.25         # +-25% of the person's own forearm: kept both real moves, dropped the occlusion
                           # artefact (forearm read 135-170 mm instead of 320) in the 2026-12-06 approach logs
ON_ROBOT_M = 0.02
KPT_CONF = 0.5
MEDIAN_N = 3
HIST_S = 12.0                     # long enough to hold a whole rep (movement-quality analysis)
POSE_MODEL = "/opt/hobot/model/s100/basic/yolo11n_pose_nashe_640x640_nv12.hbm"
KEYS = {"nose": 0, "l_sho": 5, "r_sho": 6, "l_elbow": 7, "r_elbow": 8, "l_wrist": 9, "r_wrist": 10,
        "l_hip": 11, "r_hip": 12, "l_knee": 13, "r_knee": 14}
THIGH_RADIUS = 0.08        # hip -> knee capsule: the lap, where the hands rest between reps


def keepout_segments(body: Body3D):
    """(label, a, b, radius): head, torso, BOTH forearms ('l_forearm'/'r_forearm'), BOTH thighs (lap)."""
    p = body.points
    segs = []
    if "nose" in p:
        segs.append(("head", p["nose"], p["nose"], HEAD_RADIUS))
    for a, b in (("l_sho", "r_sho"), ("l_sho", "l_hip"), ("r_sho", "r_hip"), ("l_hip", "r_hip")):
        if a in p and b in p:
            segs.append(("torso", p[a], p[b], TORSO_RADIUS))
    for side in ("l", "r"):
        if f"{side}_elbow" in p and f"{side}_wrist" in p:
            segs.append((f"{side}_forearm", p[f"{side}_elbow"], p[f"{side}_wrist"], LIMB_RADIUS))
        if f"{side}_hip" in p and f"{side}_knee" in p:
            segs.append((f"{side}_thigh", p[f"{side}_hip"], p[f"{side}_knee"], THIGH_RADIUS))
    return segs


def keepout_gap(caps, body: Body3D, gripper_may_touch: str = ""):
    """(gap_m, arm part, body part). gripper_may_touch: 'l_forearm'/'r_forearm' excluded for the gripper only."""
    best = (float("inf"), "", "")
    for name, a, b, r in caps:
        for label, p, q, rb in keepout_segments(body):
            if name == "gripper" and label == gripper_may_touch:
                continue
            g = _segment_distance(a, b, p, q) - r - rb
            if g < best[0]:
                best = (g, name, label)
    return best


class SessionWatcher:
    def __init__(self, cs, T, log=None, pose_model: str = POSE_MODEL):
        from reachmate.perception.pose import PoseEstimator

        self.cs, self.T, self.log = cs, np.asarray(T, float), log
        self.pe = PoseEstimator({"pose": {"model_path": pose_model}})
        self.lock = threading.Lock()
        self.hist: deque = deque()
        self.t_person = time.monotonic()
        self.deg = None
        self.rest: Dict[str, np.ndarray] = {}
        self.error: Optional[str] = None
        self.fps = 0.0
        self.last = None          # (bgr, person) of the latest processed frame
        self.moving = False       # set by the session while the arm moves (camera stop rules active)
        self.mode = "rest"
        self.hand_keys = ("", "")
        self.hand_ref = None
        self.alog = None          # file: per-frame training-wrist readings while approaching (diagnosis)
        self.stop_evt = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.stop_evt.set()
        self.thread.join(timeout=2.0)

    # ---------- thread ----------
    def _on_robot(self, Xb) -> bool:
        if self.deg is None:
            return False
        return any(_segment_distance(a, b, Xb, Xb) - r < ON_ROBOT_M for _, a, b, r in capsules(self.deg))

    def _run(self) -> None:
        seq, n, t_fps = 0, 0, time.monotonic()
        try:
            while not self.stop_evt.is_set():
                f = self.cs.next_frame(seq, timeout_s=0.5)
                if f is None:
                    continue
                seq = f.seq
                p = self.pe.main_person(self.pe.detect(f.bgr))
                pts = {}
                if p is not None:
                    for name, i in KEYS.items():
                        if p.conf[i] < KPT_CONF:
                            continue
                        X = point_3d(f.depth_mm, *p.kpts[i], self.cs.k)
                        if X is None:
                            continue
                        Xb = cam_to_base(X, self.T)
                        if not self._on_robot(Xb):
                            pts[name] = Xb
                if self.mode in ("approach", "retreat") and self.alog is not None:
                    wk, ek = self.hand_keys
                    w_, e_ = pts.get(wk), pts.get(ek)
                    L = "" if w_ is None or e_ is None else f"{1000 * np.linalg.norm(w_ - e_):.0f}"
                    dref = "" if w_ is None or self.hand_ref is None else f"{1000 * np.linalg.norm(w_ - self.hand_ref):.0f}"
                    self.alog.write(f"{f.t:.3f},{self.mode},{'' if w_ is None else ' '.join(f'{1000 * v:.0f}' for v in w_)},"
                                    f"{L},{dref},{'' if p is None else f'{p.conf[KEYS[wk]]:.2f}'}\n")
                with self.lock:
                    if pts:
                        self.t_person = f.t
                        self.hist.append((f.t, pts))
                    while self.hist and self.hist[0][0] < f.t - HIST_S:
                        self.hist.popleft()
                    self.last = (f.bgr, p)
                n += 1
                if f.t - t_fps >= 2.0:
                    self.fps, n, t_fps = n / (f.t - t_fps), 0, f.t
        except Exception as e:  # noqa: BLE001 - surfaced via check_move -> the arm stops
            self.error = f"watcher thread failed: {e}"

    # ---------- queries ----------
    def history(self):
        with self.lock:
            return list(self.hist)

    def body(self) -> Optional[Body3D]:
        frames = [p for _, p in self.history()[-MEDIAN_N:]]
        if not frames:
            return None
        names = {k for f in frames for k in f}
        return Body3D(points={k: np.median([f[k] for f in frames if k in f], axis=0) for k in names})

    def hands_at_rest(self):
        return hand_rest.hands_at_rest(self.history(), time.monotonic())

    def lock_rest(self) -> None:
        """Remember where the hands rest now; leaving it by > OUT_MOVE_M counts as 'hand out'."""
        self.rest = hand_rest.rest_positions(self.history(), time.monotonic())

    def set_approach(self, hand_keys, hand_ref, forearm_ref: Optional[float] = None) -> None:
        """forearm_ref: the person's own elbow-wrist length (m) measured while holding still; readings whose
        forearm differs by more than FOREARM_TOL are rejected (covered wrist -> keypoint lands elsewhere)."""
        self.mode, self.hand_keys, self.hand_ref = "approach", tuple(hand_keys), np.asarray(hand_ref)
        self.forearm_ref = forearm_ref

    def set_retreat(self) -> None:
        self.mode = "retreat"

    def set_rest(self) -> None:
        self.mode, self.hand_keys, self.hand_ref = "rest", ("", ""), None

    def _valid_wrists(self, since: float):
        """(t, wrist) readings of the training hand with a plausible forearm (elbow-wrist 12-40 cm)."""
        wk, ek = self.hand_keys
        ref = getattr(self, "forearm_ref", None)
        lo, hi = ((1 - FOREARM_TOL) * ref, (1 + FOREARM_TOL) * ref) if ref else FOREARM_M
        out = []
        for t, p in self.history():
            if t >= since and wk in p and ek in p:
                L = float(np.linalg.norm(p[wk] - p[ek]))
                if lo <= L <= hi:
                    out.append((t, p[wk]))
        return out

    def _approach_problem(self, now: float):
        """Stop only on a CONSISTENT move: the last MOVE_N valid readings (within MOVE_WINDOW_S) all farther
        than HAND_MOVE_M from the planned hand; or no valid reading for APPROACH_LOST_S."""
        valid = self._valid_wrists(now - APPROACH_LOST_S)
        if not valid:
            return f"training hand not reliably seen for {APPROACH_LOST_S:.1f} s"
        recent = [w for t, w in valid if t >= now - MOVE_WINDOW_S]
        if len(recent) >= MOVE_N:
            d = [float(np.linalg.norm(w - self.hand_ref)) for w in recent[-MOVE_N:]]
            if min(d) > HAND_MOVE_M:
                return f"hand moved {100 * min(d):.0f}-{100 * max(d):.0f} cm (consistent over {MOVE_N} readings)"
        return None

    def check_move(self, deg):
        self.deg = list(deg)
        if self.error:
            return ("estop", self.error)
        now = time.monotonic()
        age = self.cs.age()
        if age > MAX_AGE_S:
            return ("stop", f"camera stale ({age:.2f} s)")
        with self.lock:
            t_person = self.t_person
        if now - t_person > LOST_S:
            return ("stop", "person not seen")
        if self.mode == "approach":
            why = self._approach_problem(now)
        elif self.mode == "retreat":      # moving AWAY from the training hand: no hand rules, keep-out stays
            why = None
        else:
            why = hand_rest.hand_out(self.history(), now, self.rest)
        if why:
            return ("stop", why)
        b = self.body()
        if b is not None:
            may = f"{self.hand_keys[0][0]}_forearm" if self.mode in ("approach", "retreat") else ""
            gap, arm, part = keepout_gap(capsules(deg), b, may)
            if gap < LIVE_MARGIN_M:
                return ("estop", f"arm ({arm}) {1000 * gap:.0f} mm from {part} keep-out")
        return None
