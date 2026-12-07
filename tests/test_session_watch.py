"""Session keep-out geometry: head, torso and BOTH forearms; gripper may approach the training forearm only."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.perception.reach_hand import Body3D  # noqa: E402
from reachmate.perception.session_watch import keepout_gap, keepout_segments  # noqa: E402

BODY = Body3D(points={"nose": np.array([0.0, 1.0, 0.6]), "l_sho": np.array([-0.18, 0.95, 0.4]),
                      "r_sho": np.array([0.18, 0.95, 0.4]), "l_hip": np.array([-0.15, 0.95, -0.1]),
                      "r_hip": np.array([0.15, 0.95, -0.1]), "l_elbow": np.array([-0.2, 0.8, 0.2]),
                      "l_wrist": np.array([-0.15, 0.6, 0.25]), "r_elbow": np.array([0.2, 0.8, 0.2]),
                      "r_wrist": np.array([0.2, 0.75, 0.05])})


def test_both_forearms_are_keepout():
    labels = {s[0] for s in keepout_segments(BODY)}
    assert {"head", "torso", "l_forearm", "r_forearm"} <= labels


def test_gripper_near_forearm_blocked_unless_allowed():
    grip = [("gripper", np.array([-0.15, 0.52, 0.25]), np.array([-0.15, 0.56, 0.25]), 0.03)]
    g_rest, _, part = keepout_gap(grip, BODY)
    assert g_rest < 0.05 and part == "l_forearm"
    g_appr, _, _ = keepout_gap(grip, BODY, gripper_may_touch="l_forearm")
    assert g_appr > g_rest


def test_other_arm_parts_still_blocked_in_approach():
    wrist = [("wrist", np.array([-0.15, 0.55, 0.25]), np.array([-0.15, 0.57, 0.25]), 0.04)]
    g, arm, part = keepout_gap(wrist, BODY, gripper_may_touch="l_forearm")
    assert part == "l_forearm" and g < 0.05


def test_thighs_are_keepout():
    pts = dict(BODY.points)
    pts.update({"l_knee": np.array([-0.15, 0.55, -0.05]), "r_knee": np.array([0.15, 0.55, -0.05])})
    b = Body3D(points=pts)
    labels = {s[0] for s in keepout_segments(b)}
    assert {"l_thigh", "r_thigh"} <= labels
    over_lap = [("gripper", np.array([-0.15, 0.65, 0.05]), np.array([-0.15, 0.62, 0.05]), 0.03)]
    g, _, part = keepout_gap(over_lap, b)
    assert part.endswith("thigh") and g < 0.05
