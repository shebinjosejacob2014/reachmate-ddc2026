"""Personalised target geometry."""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.coach.targets_personal import (F_MIN, chest_point, facing_axis, fractions, gripper_axis_to,  # noqa: E402
                              left_sign_from_shoulders,
                              reach_summary, rot_down, rot_z, target_point)

# patient faces the arm (-y), training shoulder right side of patient in this frame
S = np.array([0.15, 0.95, 0.40])
H = np.array([0.10, 0.45, 0.35])
L_SHO, R_SHO = np.array([-0.15, 0.95, 0.40]), np.array([0.15, 0.95, 0.40])


def test_forward_at_full_fraction_is_reach_point():
    assert np.allclose(target_point(S, H, "forward", 1.0, 1.0), H)


def test_fraction_scales_distance_from_shoulder():
    p = target_point(S, H, "forward", 0.8, 1.0)
    assert np.linalg.norm(p - S) == pytest.approx(0.8 * np.linalg.norm(H - S))


def test_side_targets_keep_distance_and_height():
    sign = left_sign_from_shoulders(L_SHO, R_SHO, H, S)
    lp = target_point(S, H, "left", 1.0, sign)
    rp = target_point(S, H, "right", 1.0, sign)
    for p in (lp, rp):
        assert np.linalg.norm(p - S) == pytest.approx(np.linalg.norm(H - S))
        assert p[2] == pytest.approx(H[2])
    # 'left' ends nearer the patient's left shoulder than 'right' does
    assert np.linalg.norm(lp - L_SHO) < np.linalg.norm(rp - L_SHO)


def test_low_target_is_lower_same_distance():
    p = target_point(S, H, "low", 1.0, 1.0)
    assert p[2] < H[2]
    assert np.linalg.norm(p - S) == pytest.approx(np.linalg.norm(H - S))


def test_rot_helpers():
    assert np.allclose(rot_z(np.array([1.0, 0, 0]), 90), [0, 1, 0])
    v = rot_down(np.array([1.0, 0, 0]), 30)
    assert v[2] == pytest.approx(-0.5) and np.linalg.norm(v) == pytest.approx(1.0)


def test_fractions_descend_to_minimum():
    fs = list(fractions(0.9))
    assert fs[0] == 0.9 and fs[-1] >= F_MIN and all(a > b for a, b in zip(fs, fs[1:]))


def test_axis_points_away_from_arm():
    ax = gripper_axis_to(H)
    assert np.linalg.norm(ax) == pytest.approx(1.0) and ax[1] > 0


def test_reach_summary():
    s = reach_summary(S, H)
    assert s["reach_m"] == pytest.approx(np.linalg.norm(H - S)) and s["elevation_deg"] < 0


def test_facing_axis_points_at_chest_and_is_level():
    chest = chest_point(L_SHO, R_SHO)
    p = np.array([0.05, 0.55, 0.30])
    ax = facing_axis(p, chest)
    assert ax[2] == 0.0 and np.linalg.norm(ax) == pytest.approx(1.0)
    to_chest = (chest - p)[:2] / np.linalg.norm((chest - p)[:2])
    assert np.allclose(ax[:2], to_chest)


def test_blended_axis_between_outward_and_chest():
    from reachmate.coach.targets_personal import blended_axis
    chest = chest_point(L_SHO, R_SHO)
    p = np.array([0.05, 0.55, 0.30])
    ax = blended_axis(p, chest)
    out = gripper_axis_to(p)
    to_c = (chest - p) / np.linalg.norm(chest - p)
    a_out, a_c = np.degrees(np.arccos(ax @ out)), np.degrees(np.arccos(ax @ to_c))
    assert np.linalg.norm(ax) == pytest.approx(1.0) and a_out == pytest.approx(a_c, abs=1e-6)
