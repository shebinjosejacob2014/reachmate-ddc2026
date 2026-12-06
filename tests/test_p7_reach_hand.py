"""Reach-to-hand: IK, hand target from keypoints, body keep-out (pure logic)."""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from p7_ik import gripper_axis, solve  # noqa: E402
from p7_kinematics import tool_point  # noqa: E402
from p7_motion_plan import wide_limits  # noqa: E402
from reach_hand import Body3D, body_clearance, cam_to_base, hand_target  # noqa: E402

VENDOR = [[-170, 170], [-148, 48], [-170, 170], [-145, 5], [-170, 170], [-45, 45], [-90, 70]]
LIM = wide_limits(VENDOR, 5, {3: (-140, None)})
CENTER = [90, -47, 0, -57, -90, 40, 0]


def test_ik_recovers_a_known_pose():
    q_true = [100, -40, 0, -60, -90, 30, 0]
    p, ax = tool_point(q_true), gripper_axis(q_true)
    res = solve(p, ax, LIM.safe_range_deg, seeds=[CENTER])
    assert res is not None
    q, pos_err, ang_err = res
    assert pos_err < 0.003 and ang_err < 3.0
    assert np.linalg.norm(tool_point(q) - p) < 0.003


def test_ik_unreachable_returns_none():
    assert solve(np.array([0, 2.0, 0.3]), np.array([0, 1.0, 0]), LIM.safe_range_deg, seeds=[CENTER]) is None


def test_ik_stays_inside_joint_ranges():
    q_ref = [80, -52, 0, -50, -90, 20, 0]
    res = solve(tool_point(q_ref), gripper_axis(q_ref), LIM.safe_range_deg, seeds=[CENTER])
    assert res is not None
    q = res[0]
    assert all(lo <= a <= hi for a, (lo, hi) in zip(q, LIM.safe_range_deg))


def test_cam_to_base_inverts_transform():
    R = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]])
    t = np.array([0.1, 0.2, 0.3])
    p_base = np.array([0.5, -0.2, 0.4])
    T = np.eye(4); T[:3, :3] = R; T[:3, 3] = t
    assert np.allclose(cam_to_base(R @ p_base + t, T), p_base)


def body(wrist=(0.0, 0.62, 0.25), elbow=(0.05, 0.80, 0.15)):
    return Body3D(points={"nose": np.array([0.0, 0.95, 0.55]), "l_sho": np.array([-0.18, 0.92, 0.35]),
                          "r_sho": np.array([0.18, 0.92, 0.35]), "l_hip": np.array([-0.15, 0.95, -0.1]),
                          "r_hip": np.array([0.15, 0.95, -0.1]), "wrist": np.array(wrist),
                          "elbow": np.array(elbow)})


def test_hand_target_stands_off_toward_the_arm():
    b = body()
    hand, tool, axis = hand_target(b, "wrist", "elbow", hand_ext_m=0.09, standoff_m=0.06)
    fore = b.points["wrist"] - b.points["elbow"]
    assert np.allclose(hand, b.points["wrist"] + 0.09 * fore / np.linalg.norm(fore))
    assert np.linalg.norm(hand - tool) == pytest.approx(0.06)
    assert np.allclose(axis, (hand - tool) / 0.06)
    assert np.linalg.norm(tool[:2]) < np.linalg.norm(hand[:2])      # tool sits on the arm's side of the hand


def test_body_clearance_far_and_near():
    b = body()
    far = body_clearance([("x", np.array([0, 0, 0.2]), np.array([0, 0.3, 0.3]), 0.05)], b, hand_keys=("wrist", "elbow"))
    near = body_clearance([("x", np.array([0, 0.85, 0.35]), np.array([0, 0.88, 0.35]), 0.05)], b,
                          hand_keys=("wrist", "elbow"))
    assert far > 0.15 and near < 0.0


def test_reaching_arm_excluded_from_keep_out():
    b = body()
    caps = [("gripper", np.array([0, 0.52, 0.27]), np.array([0, 0.58, 0.26]), 0.065)]
    assert body_clearance(caps, b, hand_keys=("wrist", "elbow")) > 0.1


def test_seg_dist_2d():
    from body_watch import _seg_dist_2d
    a, b = np.array([0.0, 0.0]), np.array([10.0, 0.0])
    assert _seg_dist_2d(np.array([5.0, 3.0]), a, b) == pytest.approx(3.0)
    assert _seg_dist_2d(np.array([-4.0, 3.0]), a, b) == pytest.approx(5.0)
    assert _seg_dist_2d(np.array([2.0, 2.0]), a, a) == pytest.approx(np.hypot(2, 2))


def test_flipped_wrist_ranges_keep_j5_positive():
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
    from p7_reach_hand import flipped_wrist_ranges
    r = flipped_wrist_ranges(LIM.safe_range_deg)
    assert r[4][0] >= 20.0 and r[4][1] <= 165.0
    assert r[:4] == [list(x) for x in LIM.safe_range_deg[:4]]


def test_ik_flipped_center_stays_flipped():
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
    from p7_reach_hand import flipped_wrist_ranges
    flipped = [90, -47, 0, -57, 90, -40, 0]
    res = solve(tool_point(CENTER), gripper_axis(CENTER), flipped_wrist_ranges(LIM.safe_range_deg), seeds=[flipped, CENTER])
    assert res is not None and res[0][4] > 0
