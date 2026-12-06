"""Person mask + aligned depth -> 3D body point cloud in the robot base frame, and distances to the arm.

  pts = body_points(mask, depth_mm, K, T_cam_base)          # (N, 3) metres, base frame
  pts = exclude_arm(pts, capsules(deg))                      # the arm itself never counts as body
  gap, link, p = min_gap(capsules(deg), pts, exclude_sphere=(hand_centre, 0.10))
  palm = palm_from_cloud(pts, wrist, elbow)                  # measured hand centre, or None

K: [fx, fy, cx, cy] (as in the calibration captures) or an object with .fx .fy .cx .cy.
T_cam_base: 4x4, p_cam = R @ p_base + t.
"""
from __future__ import annotations

from typing import Optional, Sequence, Tuple

import numpy as np

ERODE_PX = 3                # mask edge pixels carry mixed foreground/background depth
MAX_DEPTH_M = 3.0
DEPTH_BAND_M = 0.8          # keep points within this of the blob's median depth (seated person + reach)
ARM_MARGIN_M = 0.03         # cloud points this close to an arm capsule surface are the arm, not the body
PALM_LEN_M = 0.12           # palm search: from the wrist this far along the forearm direction
PALM_RADIUS_M = 0.06
PALM_MIN_PTS = 15


def _k(K):
    if hasattr(K, "fx"):
        return float(K.fx), float(K.fy), float(K.cx), float(K.cy)
    fx, fy, cx, cy = (float(v) for v in K)
    return fx, fy, cx, cy


def erode(mask: np.ndarray, r: int = ERODE_PX) -> np.ndarray:
    """Binary erosion with a (2r+1) square (pure numpy)."""
    m = mask.astype(bool)
    if r <= 0:
        return m
    p = np.pad(m, r, constant_values=False)
    out = np.ones_like(m)
    h, w = m.shape
    for dy in range(2 * r + 1):
        for dx in range(2 * r + 1):
            out &= p[dy:dy + h, dx:dx + w]
    return out


def body_points(mask: np.ndarray, depth_mm: np.ndarray, K, T_cam_base, stride: int = 4,
                max_pts: int = 3000, erode_px: int = ERODE_PX) -> np.ndarray:
    fx, fy, cx, cy = _k(K)
    m = erode(mask, erode_px)
    sub = np.zeros_like(m)
    sub[::stride, ::stride] = True
    v, u = np.nonzero(m & sub)
    z = depth_mm[v, u].astype(float) / 1000.0
    ok = np.isfinite(z) & (z > 0.05) & (z < MAX_DEPTH_M)
    u, v, z = u[ok], v[ok], z[ok]
    if z.size == 0:
        return np.zeros((0, 3))
    keep = np.abs(z - np.median(z)) <= DEPTH_BAND_M
    u, v, z = u[keep], v[keep], z[keep]
    pc = np.stack([(u - cx) * z / fx, (v - cy) * z / fy, z], axis=1)
    T = np.asarray(T_cam_base, dtype=float)
    R, t = T[:3, :3], T[:3, 3]
    pb = (pc - t) @ R                                   # R.T @ (p - t) for each row
    if len(pb) > max_pts:
        idx = np.random.default_rng(0).choice(len(pb), max_pts, replace=False)
        pb = pb[np.sort(idx)]
    return pb


def _seg_dist(P: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Distance of each point in P (N, 3) to segment a-b."""
    d = b - a
    L = float(d @ d)
    s = np.zeros(len(P)) if L < 1e-12 else np.clip((P - a) @ d / L, 0.0, 1.0)
    return np.linalg.norm(P - (a + s[:, None] * d), axis=1)


def exclude_arm(cloud: np.ndarray, caps: Sequence, margin: float = ARM_MARGIN_M) -> np.ndarray:
    if len(cloud) == 0:
        return cloud
    keep = np.ones(len(cloud), dtype=bool)
    for _, a, b, r in caps:
        keep &= _seg_dist(cloud, np.asarray(a, float), np.asarray(b, float)) > r + margin
    return cloud[keep]


def min_gap(caps: Sequence, cloud: np.ndarray,
            exclude_sphere: Optional[Tuple[np.ndarray, float]] = None) -> Tuple[float, Optional[str], Optional[np.ndarray]]:
    """Smallest arm-surface-to-body distance: (gap_m, arm link, body point). exclude_sphere drops body points
    inside (centre, radius) - e.g. the hand the gripper is meant to approach."""
    P = cloud
    if exclude_sphere is not None and len(P):
        c, rad = exclude_sphere
        P = P[np.linalg.norm(P - np.asarray(c, float), axis=1) > rad]
    if len(P) == 0:
        return float("inf"), None, None
    best = (float("inf"), None, None)
    for name, a, b, r in caps:
        d = _seg_dist(P, np.asarray(a, float), np.asarray(b, float)) - r
        i = int(np.argmin(d))
        if d[i] < best[0]:
            best = (float(d[i]), name, P[i])
    return best


def palm_from_cloud(cloud: np.ndarray, wrist, elbow, length: float = PALM_LEN_M, radius: float = PALM_RADIUS_M,
                    min_pts: int = PALM_MIN_PTS) -> Optional[np.ndarray]:
    """Median of body points in a cylinder starting at the wrist, along the forearm direction."""
    if len(cloud) == 0:
        return None
    w, e = np.asarray(wrist, float), np.asarray(elbow, float)
    u = w - e
    n = np.linalg.norm(u)
    if n < 1e-6:
        return None
    u = u / n
    rel = cloud - w
    s = rel @ u
    radial = np.linalg.norm(rel - s[:, None] * u, axis=1)
    sel = cloud[(s >= -0.02) & (s <= length) & (radial <= radius)]
    return np.median(sel, axis=0) if len(sel) >= min_pts else None
