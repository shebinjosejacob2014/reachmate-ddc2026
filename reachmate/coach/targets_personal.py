"""Personalised reach targets from the hand initialiser (pure geometry, testable).

The initialiser measures the patient's comfortable maximum reach point H (hand centre where they touched the
gripper) and their training-side shoulder S (robot base frame, metres, z up). Targets are placed around the
reach vector r = H - S:
  forward : along r
  left/right: r rotated about the vertical through S by +/- SIDE_DEG
  low     : r rotated down (toward the floor) by LOW_DEG
at distance fraction f of |r| (0.6 .. 1.0). The gripper FINGERTIPS go to the target point; the gripper axis
points from the arm toward the target (same convention as reach-to-hand).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np

SIDE_DEG = 25.0
LOW_DEG = 15.0
DIRECTIONS = ("forward", "left", "right", "low")
F_MIN, F_STEP = 0.60, 0.05
ARM_ORIGIN = np.array([0.0, 0.0, 0.35])      # same as reach_hand.ARM_ORIGIN
NOSE_MIN_M = 0.25                            # fingertips never closer than this to the nose
CHEST_BELOW_SHO_M = 0.12                     # chest point = shoulder midpoint lowered by this


@dataclass(frozen=True)
class Target:
    name: str
    fraction: float
    point: np.ndarray        # fingertip point, base frame
    axis: np.ndarray         # unit gripper axis
    deg: Optional[List[float]] = None
    ready_deg: Optional[List[float]] = None   # same posture, READY_BACK_M back toward the arm (route via it)


def rot_z(v: np.ndarray, deg: float) -> np.ndarray:
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1], v[2]])


def rot_down(v: np.ndarray, deg: float) -> np.ndarray:
    """Rotate v toward -z by deg, keeping its horizontal direction."""
    h = np.linalg.norm(v[:2])
    el = np.arctan2(v[2], h) - np.radians(deg)
    n = np.linalg.norm(v)
    hd = v[:2] / h if h > 1e-9 else np.array([1.0, 0.0])
    return np.array([hd[0] * n * np.cos(el), hd[1] * n * np.cos(el), n * np.sin(el)])


def direction_vector(r: np.ndarray, name: str, left_sign: float) -> np.ndarray:
    """left_sign: +1 if 'left' (patient's left) is a positive rotation about z in the base frame."""
    if name == "forward":
        return r
    if name == "left":
        return rot_z(r, left_sign * SIDE_DEG)
    if name == "right":
        return rot_z(r, -left_sign * SIDE_DEG)
    if name == "low":
        return rot_down(r, LOW_DEG)
    raise ValueError(name)


def target_point(S: np.ndarray, H: np.ndarray, name: str, f: float, left_sign: float) -> np.ndarray:
    return np.asarray(S) + f * direction_vector(np.asarray(H) - np.asarray(S), name, left_sign)


def gripper_axis_to(point: np.ndarray) -> np.ndarray:
    v = np.asarray(point) - ARM_ORIGIN
    return v / np.linalg.norm(v)


def facing_axis(point: np.ndarray, chest: np.ndarray, level: bool = True) -> np.ndarray:
    """Gripper axis pointing from the target HORIZONTALLY at the patient's chest (fingertips face the patient,
    level): the patient pushes straight into the fingertips, along the axis the touch detector measures."""
    v = np.asarray(chest, float) - np.asarray(point, float)
    if level:
        v[2] = 0.0
    n = np.linalg.norm(v)
    if n < 1e-6:
        raise ValueError("target directly above/below the chest point")
    return v / n


def chest_point(l_sho: np.ndarray, r_sho: np.ndarray) -> np.ndarray:
    return (np.asarray(l_sho) + np.asarray(r_sho)) / 2.0 - np.array([0.0, 0.0, CHEST_BELOW_SHO_M])


def left_sign_from_shoulders(l_sho: np.ndarray, r_sho: np.ndarray, H: np.ndarray, S: np.ndarray) -> float:
    """+1 if rotating the reach vector positively about z moves it toward the patient's LEFT shoulder side."""
    r = np.asarray(H) - np.asarray(S)
    to_left = np.asarray(l_sho) - np.asarray(r_sho)
    return 1.0 if np.cross(r[:2], to_left[:2]) > 0 else -1.0


def fractions(f_start: float):
    f = f_start
    while f >= F_MIN - 1e-9:
        yield round(f, 3)
        f -= F_STEP


def reach_summary(S: np.ndarray, H: np.ndarray) -> Dict[str, float]:
    r = np.asarray(H) - np.asarray(S)
    return {"reach_m": float(np.linalg.norm(r)),
            "elevation_deg": float(np.degrees(np.arctan2(r[2], np.linalg.norm(r[:2]))))}


CHEST_WEIGHT = 0.5   # axis = half "outward from the arm's shoulder", half "at the patient's chest":
                     # measured 2026-12-06: faces the chest within ~11-18 deg with natural arm postures
                     # (pure chest-facing forced twisted/folded postures; pure outward was 22-36 deg off)


def blended_axis(point: np.ndarray, chest: np.ndarray, w_chest: float = CHEST_WEIGHT) -> np.ndarray:
    to_c = np.asarray(chest, float) - np.asarray(point, float)
    to_c = to_c / np.linalg.norm(to_c)
    v = (1.0 - w_chest) * gripper_axis_to(point) + w_chest * to_c
    return v / np.linalg.norm(v)
