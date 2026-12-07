"""Reach-to-hand geometry (pure logic): camera -> robot frame, hand target from keypoints, body keep-out.

Robot base frame (metres): x left/right, y front (J1 90 direction), z up.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Sequence

import numpy as np

from reachmate.motion.p7_kinematics import _segment_distance

ARM_ORIGIN = np.array([0.0, 0.0, 0.35])   # approach direction is taken from here toward the hand
HEAD_RADIUS = 0.12                          # around the nose keypoint
TORSO_RADIUS = 0.10                         # around the shoulder / hip lines
LIMB_RADIUS = 0.05                          # around the reaching forearm (elbow -> wrist)


@dataclass(frozen=True)
class Body3D:
    points: Dict[str, np.ndarray] = field(default_factory=dict)   # base frame, metres


def cam_to_base(p_cam, T_cam_base) -> np.ndarray:
    """p_cam = R p_base + t  ->  p_base = R^T (p_cam - t)."""
    T = np.asarray(T_cam_base, float)
    return T[:3, :3].T @ (np.asarray(p_cam, float) - T[:3, 3])


def hand_target(body: Body3D, wrist: str, elbow: str, hand_ext_m: float, standoff_m: float):
    """Hand centre = wrist pushed hand_ext_m further along the forearm. Gripper TCP sits standoff_m short of it,
    on the line from ARM_ORIGIN, pointing at the hand. Returns (hand, tool, axis)."""
    w, e = body.points[wrist], body.points[elbow]
    fore = w - e
    n = np.linalg.norm(fore)
    if n < 0.05:
        raise ValueError("forearm too short in the image: elbow and wrist overlap")
    hand = w + hand_ext_m * fore / n
    d = hand - ARM_ORIGIN
    axis = d / np.linalg.norm(d)
    return hand, hand - standoff_m * axis, axis


def _body_segments(body: Body3D, hand_keys: Sequence[str]):
    """(label, a, b, radius) keep-out capsules; label 'forearm' is the reaching arm (elbow -> wrist)."""
    p = body.points
    segs = []
    if "nose" in p:
        segs.append(("head", p["nose"], p["nose"], HEAD_RADIUS))
    for a, b in (("l_sho", "r_sho"), ("l_sho", "l_hip"), ("r_sho", "r_hip"), ("l_hip", "r_hip")):
        if a in p and b in p:
            segs.append(("torso", p[a], p[b], TORSO_RADIUS))
    w, e = hand_keys
    if w in p and e in p:
        segs.append(("forearm", p[e], p[w], LIMB_RADIUS))
    return segs


def body_clearance(caps, body: Body3D, hand_keys: Sequence[str]) -> float:
    """Smallest gap (m) between any arm capsule surface and the body keep-out volumes (negative = overlap).
    The gripper is not checked against the reaching forearm: it has to approach that hand."""
    gaps = [_segment_distance(a, b, p, q) - r - rb
            for name, a, b, r in caps
            for label, p, q, rb in _body_segments(body, hand_keys)
            if not (label == "forearm" and name == "gripper")]
    return min(gaps) if gaps else float("inf")


def closest_pair(caps, body: Body3D, hand_keys: Sequence[str]):
    """(gap_m, arm part, body part) of the closest arm/body pair, for reporting."""
    return min(((_segment_distance(a, b, p, q) - r - rb, name, label)
                for name, a, b, r in caps
                for label, p, q, rb in _body_segments(body, hand_keys)
                if not (label == "forearm" and name == "gripper")), default=(float("inf"), "", ""))

