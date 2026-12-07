"""P7 forward kinematics (V3 geometry) checked against poses the real arm reported on 2026-12-05."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.motion.p7_kinematics import (GRIPPER_LENGTH_M, capsules, fk_points, flange_point, min_capsule_height,  # noqa: E402
                           self_clearance, tool_point)

# (joint angles deg, point reported by get_end_pose() in mm) before the gripper was fitted = flange
MEASURED = [
    ([89.8778, -66.1030, 0.3928, -29.9629, 164.9979, 40.0046, 64.9769], (29.39, 321.73, 156.37)),
    ([89.839, -69.685, 0.294, 3.886, -80.627, 13.192, -1.316], (-1.5, 180.4, 20.3)),
]


@pytest.mark.parametrize("deg,xyz_mm", MEASURED)
def test_flange_point_matches_real_arm_without_gripper_within_3mm(deg, xyz_mm):
    p = flange_point(deg)
    err = sum((1000 * a - b) ** 2 for a, b in zip(p, xyz_mm)) ** 0.5
    assert err < 3.0


def test_fk_points_are_ordered_base_to_tool():
    pts = fk_points([0, 0, 0, 0, 0, 0, 0])
    assert set(pts) >= {"base", "shoulder", "elbow", "wrist", "tool"}
    assert pts["base"][2] == pytest.approx(0.0)
    assert pts["shoulder"][2] == pytest.approx(0.16452, abs=1e-6)


def test_folded_rest_pose_tool_is_low_but_links_known():
    deg = MEASURED[1][0]
    assert min_capsule_height(deg) < 0.02          # folded arm reaches close to the table plane


def test_raised_pose_is_well_above_table():
    deg = [89.99, -65.0, 0.0, -100.0, -80.7, 29.9, -1.8]   # J4 unfolded: arm pointing up
    assert min_capsule_height(deg) > 0.05


def test_self_clearance_positive_in_normal_pose_and_capsules_named():
    deg = MEASURED[0][0]
    names = [c[0] for c in capsules(deg)]
    assert names == ["column", "upper_arm", "forearm", "wrist", "gripper"]
    assert self_clearance(deg) > 0.0


# With the G2P fitted (2026-12-05 22:20): get_end_pose() reports the gripper point
WITH_GRIPPER = ([89.363, -50.227, -0.175, -39.356, -88.020, 8.203, -4.937], (20.7, 484.5, 294.3))


def test_tool_point_matches_real_arm_with_gripper_within_3mm():
    deg, xyz_mm = WITH_GRIPPER
    err = sum((1000 * a - b) ** 2 for a, b in zip(tool_point(deg), xyz_mm)) ** 0.5
    assert err < 3.0


def test_gripper_capsule_runs_from_flange_to_fingertips():
    deg = WITH_GRIPPER[0]
    g = next(c for c in capsules(deg) if c[0] == "gripper")
    assert sum((a - b) ** 2 for a, b in zip(g[1], flange_point(deg))) ** 0.5 < 1e-9
    length = sum((a - b) ** 2 for a, b in zip(g[1], g[2])) ** 0.5
    assert length == pytest.approx(GRIPPER_LENGTH_M, abs=1e-9)
    assert g[3] >= 0.06                      # G2P is 58 mm wide each side when open


def test_gripper_pointing_down_lowers_the_lowest_point():
    up = [90.0, -50.0, 0.0, -40.0, -80.0, 0.0, 0.0]
    assert min_capsule_height(up) > 0.0
    tip = next(c for c in capsules(up) if c[0] == "gripper")[2]
    assert min_capsule_height(up) <= min(tip[2], flange_point(up)[2])
