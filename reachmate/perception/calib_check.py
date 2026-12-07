"""Start-of-session calibration check: the tag on the gripper must appear where the calibration predicts.

A bumped camera or arm table silently shifts every camera -> arm position. The tag's predicted pixel (FK + the
calibrated tag offset on link7) is compared with the detected tag; the error is converted to mm at the tag depth.
"""
from __future__ import annotations

import json
from typing import Optional, Sequence, Tuple

import numpy as np

from reachmate.motion.p7_kinematics import _frames

MAX_ERR_MM = 10.0
MIN_SEEN = 10
TAG_ID = 0


def load(path: str):
    J = json.load(open(path))
    off = J.get("tag_offset_link7_m")
    return np.array(J["T_cam_base"]), (None if off is None else np.array(off))


def predicted_tag(deg: Sequence[float], T, offset) -> np.ndarray:
    p, R = _frames(deg)[6]
    return T[:3, :3] @ (p + R @ offset) + T[:3, 3]


def pixel(k, pc) -> np.ndarray:
    return np.array([k.fx * pc[0] / pc[2] + k.cx, k.fy * pc[1] / pc[2] + k.cy])


def detect_tag(bgr) -> Optional[np.ndarray]:
    import cv2

    det = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50),
                                  cv2.aruco.DetectorParameters())
    corners, ids, _ = det.detectMarkers(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY))
    if ids is None or TAG_ID not in ids.flatten():
        return None
    return corners[list(ids.flatten()).index(TAG_ID)][0].mean(0)


def error_mm(uv_seen, uv_pred, depth_m: float, fx: float) -> float:
    return 1000.0 * float(np.linalg.norm(np.asarray(uv_seen) - np.asarray(uv_pred))) * depth_m / fx


def check(cs, deg: Sequence[float], calib_path: str, frames: int = 30) -> Tuple[bool, str]:
    """(ok, message). cs: CameraStream. Arm must be still at `deg`."""
    T, off = load(calib_path)
    if off is None:
        return False, "calibration has no tag offset: re-run the calibration fit with --tag"
    pc = predicted_tag(deg, T, off)
    uv_pred = pixel(cs.k, pc)
    errs = []
    for f in cs.collect(frames, timeout_s=5.0):
        uv = detect_tag(f.bgr)
        if uv is not None:
            errs.append(error_mm(uv, uv_pred, pc[2], cs.k.fx))
    if len(errs) < MIN_SEEN:
        return False, f"tag seen in only {len(errs)}/{frames} frames: is the tag visible and the gripper unobstructed?"
    e = float(np.median(errs))
    if e > MAX_ERR_MM:
        return False, f"tag {e:.0f} mm from where the calibration expects it: camera or arm moved -> recalibrate"
    return True, f"calibration OK: tag within {e:.1f} mm of prediction ({len(errs)} frames)"
