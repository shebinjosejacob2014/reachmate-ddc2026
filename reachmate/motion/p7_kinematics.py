"""Forward kinematics and capsule collision model of the AIRBOT P7 (V3 geometry), pure numpy.

Chain constants come from the P7 V3 MJCF model in OpenGHz/auto-atomic-operation (MIT licence,
assets/xmls/robots/p7_arm_v3_with_umi_gripper_v3.xml). Checked against poses reported by our
arm on 2026-12-05: mean error 0.6 mm over 453 samples, 1.0 mm at a far-away configuration.

Frame: arm base (p7_mount) = the frame of get_end_pose(); z up, z = 0 at the mounting plate.
All lengths in metres, angles in degrees at the API.
"""
from __future__ import annotations

import math
from typing import Dict, List, Sequence, Tuple

import numpy as np

# (position in parent frame, rotation quaternion w x y z) for link1..link7; every joint rotates about its z
_CHAIN = (
    ((0.0, 0.0, 0.16452), (1.0, 0.0, 0.0, 0.0)),
    ((0.0, 0.0, 0.0), (0.298837659, 0.298831854, 0.640859348, -0.640854799)),
    ((0.0, -0.249, 0.0), (0.707105483, 0.70710808, 0.0, 0.0)),
    ((0.0, 0.0, 0.0), (0.66446201, 0.66446445, 0.241843753, -0.241844642)),
    ((0.0, -0.329, 0.0), (0.499998163, 0.5, 0.5, -0.500001837)),
    ((0.0, 0.0, 0.0), (0.500073158, 0.500074995, -0.499924995, 0.499926831)),
    ((0.0, 0.0, 0.0), (0.0, 0.0, 0.707107, -0.707107)),
)
# Flange face in the link7 frame = what get_end_pose() reported with no tool fitted
# (fitted on our arm: -62.9, 0.1, -0.4 mm; vendor model mount at -62 mm). Link7's -x axis points out of the flange.
FLANGE_OFFSET = np.array([-0.0629, 0.0001, -0.0004])
_OUT = np.array([-1.0, 0.0, 0.0])

# Official G2P gripper. Point reported by get_end_pose() once fitted: 171.1 mm along the axis
# (measured 2026-12-05), i.e. 108.2 mm past the flange. Size from the vendor G2P meshes
# (OpenGHz/auto-atomic-operation airbot_g2p): 136.5 mm long past the flange, 58 mm half-width open.
GRIPPER_TCP_M = 0.1082
GRIPPER_LENGTH_M = 0.1365

# Capsule radii (m): link body half-thickness plus a few cm of safety
CAPSULE_RADIUS = {"column": 0.07, "upper_arm": 0.055, "forearm": 0.05, "wrist": 0.05, "gripper": 0.065}
# Pairs that are not neighbours in the chain and must never touch. Forearm/gripper is left out:
# they meet at the short wrist, and J6 (+-40 deg) cannot fold the gripper back onto the forearm.
SELF_PAIRS = (("column", "forearm"), ("column", "wrist"), ("upper_arm", "wrist"),
              ("column", "gripper"), ("upper_arm", "gripper"))


def _quat_to_mat(w: float, x: float, y: float, z: float) -> np.ndarray:
    n = math.sqrt(w * w + x * x + y * y + z * z)
    w, x, y, z = w / n, x / n, y / n, z / n
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])


_LINKS = tuple((np.array(p), _quat_to_mat(*q)) for p, q in _CHAIN)


def _rot_z(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _frames(deg: Sequence[float]) -> List[Tuple[np.ndarray, np.ndarray]]:
    if len(deg) != 7:
        raise ValueError(f"need 7 joint angles, got {len(deg)}")
    p, R, out = np.zeros(3), np.eye(3), []
    for (pos, Rb), a in zip(_LINKS, deg):
        p = p + R @ pos
        R = R @ Rb @ _rot_z(math.radians(a))
        out.append((p, R))
    return out


def fk_points(deg: Sequence[float]) -> Dict[str, np.ndarray]:
    """Key points of the arm in the base frame."""
    f = _frames(deg)
    p7, R7 = f[6]
    flange = p7 + R7 @ FLANGE_OFFSET
    return {"base": np.zeros(3), "shoulder": f[1][0], "elbow": f[3][0], "wrist": f[5][0],
            "flange": flange, "tool": flange + R7 @ (_OUT * GRIPPER_TCP_M),
            "fingertips": flange + R7 @ (_OUT * GRIPPER_LENGTH_M)}


def flange_point(deg: Sequence[float]) -> np.ndarray:
    """Centre of the flange face (m)."""
    return fk_points(deg)["flange"]


def tool_point(deg: Sequence[float]) -> np.ndarray:
    """Gripper point, the same point get_end_pose() reports with the G2P fitted (m)."""
    return fk_points(deg)["tool"]


def capsules(deg: Sequence[float]) -> List[Tuple[str, np.ndarray, np.ndarray, float]]:
    """(name, end a, end b, radius) for each link segment."""
    k = fk_points(deg)
    segs = (("column", k["base"], k["shoulder"]), ("upper_arm", k["shoulder"], k["elbow"]),
            ("forearm", k["elbow"], k["wrist"]), ("wrist", k["wrist"], k["flange"]),
            ("gripper", k["flange"], k["fingertips"]))
    return [(n, a, b, CAPSULE_RADIUS[n]) for n, a, b in segs]


def min_capsule_height(deg: Sequence[float]) -> float:
    """Lowest surface point of the moving capsules (column excluded: it stands on the plate)."""
    return min(min(a[2], b[2]) - r for n, a, b, r in capsules(deg) if n != "column")


def _segment_distance(p1: np.ndarray, q1: np.ndarray, p2: np.ndarray, q2: np.ndarray) -> float:
    """Shortest distance between segments p1-q1 and p2-q2."""
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = d1 @ d1, d2 @ d2, d2 @ r
    if a < 1e-12 and e < 1e-12:
        return float(np.linalg.norm(r))
    if a < 1e-12:
        s, t = 0.0, min(max(f / e, 0.0), 1.0)
    else:
        c = d1 @ r
        if e < 1e-12:
            s, t = min(max(-c / a, 0.0), 1.0), 0.0
        else:
            b = d1 @ d2
            den = a * e - b * b
            s = min(max((b * f - c * e) / den, 0.0), 1.0) if den > 1e-12 else 0.0
            t = (b * s + f) / e
            if t < 0.0:
                s, t = min(max(-c / a, 0.0), 1.0), 0.0
            elif t > 1.0:
                s, t = min(max((b - c) / a, 0.0), 1.0), 1.0
    return float(np.linalg.norm((p1 + d1 * s) - (p2 + d2 * t)))


def self_clearance(deg: Sequence[float]) -> float:
    """Smallest surface gap (m) between non-neighbouring links; negative = overlap."""
    caps = {n: (a, b, r) for n, a, b, r in capsules(deg)}
    gaps = []
    for n1, n2 in SELF_PAIRS:
        a1, b1, r1 = caps[n1]
        a2, b2, r2 = caps[n2]
        gaps.append(_segment_distance(a1, b1, a2, b2) - r1 - r2)
    return min(gaps)
