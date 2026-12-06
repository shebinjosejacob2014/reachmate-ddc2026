"""Orbbec colour + depth aligned to colour (hardware D2C), and pixel -> 3D in the colour camera frame.

Camera frame (metres): x right, y down, z forward (optical axis), origin at the colour camera.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np

PATCH_PX = 4           # half size of the depth patch around a keypoint
MIN_VALID_PX = 5       # need at least this many valid depth pixels in the patch


@dataclass(frozen=True)
class Intrinsics:
    fx: float
    fy: float
    cx: float
    cy: float
    width: int
    height: int


def deproject(u: float, v: float, z_m: float, k: Intrinsics) -> np.ndarray:
    return np.array([(u - k.cx) * z_m / k.fx, (v - k.cy) * z_m / k.fy, z_m])


FRONT_BAND_MM = 40.0   # keep patch pixels within this of the nearest surface (body parts are in front)
FRONT_PCT = 10         # "nearest surface" = this percentile (robust to a few noisy near pixels)


def patch_depth_m(depth_mm: np.ndarray, u: float, v: float, half: int = PATCH_PX,
                  min_valid: int = MIN_VALID_PX) -> Optional[float]:
    """Depth (m) of the nearest surface around (u, v), or None.

    Keypoints such as the wrist sit on an object edge: part of the patch sees the background behind it.
    A plain median then slides the point along the camera ray (farther and, from above, lower). Only the
    pixels within FRONT_BAND_MM of the patch's near percentile are used."""
    h, w = depth_mm.shape
    x, y = int(round(u)), int(round(v))
    if not (0 <= x < w and 0 <= y < h):
        return None
    patch = depth_mm[max(0, y - half):y + half + 1, max(0, x - half):x + half + 1]
    valid = patch[patch > 0]
    if valid.size < min_valid:
        return None
    near = np.percentile(valid, FRONT_PCT)
    front = valid[valid <= near + FRONT_BAND_MM]
    return float(np.median(front)) / 1000.0 if front.size >= min_valid else None


def point_3d(depth_mm: np.ndarray, u: float, v: float, k: Intrinsics) -> Optional[np.ndarray]:
    z = patch_depth_m(depth_mm, u, v)
    return None if z is None else deproject(u, v, z, k)


def to_bgr(frame) -> np.ndarray:
    from pyorbbecsdk import OBFormat

    w, h, fmt = frame.get_width(), frame.get_height(), frame.get_format()
    data = np.asanyarray(frame.get_data())
    if fmt == OBFormat.MJPG:
        return cv2.imdecode(data, cv2.IMREAD_COLOR)
    if fmt == OBFormat.RGB:
        return cv2.cvtColor(data.reshape(h, w, 3), cv2.COLOR_RGB2BGR)
    if fmt == OBFormat.BGR:
        return data.reshape(h, w, 3)
    if fmt == OBFormat.YUYV:
        return cv2.cvtColor(data.reshape(h, w, 2), cv2.COLOR_YUV2BGR_YUYV)
    raise RuntimeError(f"colour format {fmt} not handled")


class Camera3D:
    """Colour 1280x720 + depth aligned to it in hardware. read() -> (bgr, depth_mm) at colour resolution."""

    def __init__(self, depth_wh=(640, 400), fps: int = 30):
        from pyorbbecsdk import Config, OBAlignMode, OBSensorType, Pipeline

        self.pipe, cfg = Pipeline(), Config()
        cprof = self.pipe.get_stream_profile_list(OBSensorType.COLOR_SENSOR).get_default_video_stream_profile()
        dlist = self.pipe.get_d2c_depth_profile_list(cprof, OBAlignMode.HW_MODE)
        dprof = None
        for i in range(dlist.get_count()):
            p = dlist.get_stream_profile_by_index(i).as_video_stream_profile()
            if (p.get_width(), p.get_height(), p.get_fps()) == (*depth_wh, fps):
                dprof = p
                break
        if dprof is None:
            raise RuntimeError(f"no hardware-aligned depth profile {depth_wh}@{fps}")
        cfg.enable_stream(cprof)
        cfg.enable_stream(dprof)
        cfg.set_align_mode(OBAlignMode.HW_MODE)
        self.pipe.start(cfg)
        p = self.pipe.get_camera_param()
        ci = p.rgb_intrinsic
        self.k = Intrinsics(ci.fx, ci.fy, ci.cx, ci.cy, ci.width, ci.height)

    def read(self, timeout_ms: int = 1000):
        fs = self.pipe.wait_for_frames(timeout_ms)
        if fs is None:
            return None
        c, d = fs.get_color_frame(), fs.get_depth_frame()
        if c is None or d is None:
            return None
        dmm = np.frombuffer(d.get_data(), dtype=np.uint16).reshape(d.get_height(), d.get_width())
        dmm = dmm.astype(np.float32) * d.get_depth_scale()
        return to_bgr(c), dmm

    def stop(self) -> None:
        self.pipe.stop()
