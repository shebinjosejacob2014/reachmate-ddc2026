"""Random-motion planning checks on the P7 kinematic model (no hardware)."""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.motion.p7_motion_plan import Limits, config_problem, path_problem, random_plan  # noqa: E402

SAFE = [[-165, 165], [-65, 0], [-45, 45], [-140, -30], [-165, 165], [-40, 40], [-85, 65]]
LIM = Limits(safe_range_deg=SAFE)
RAISED = [90.0, -50.0, 0.0, -40.0, -80.0, 0.0, 0.0]   # central working pose: tool ~39 cm out, ~35 cm high


def test_raised_pose_is_ok():
    assert config_problem(RAISED, LIM) is None


def test_folded_rest_pose_is_rejected_as_too_low():
    rest = [89.84, -69.69, 0.29, 3.89, -80.63, 13.19, -1.32]
    assert config_problem(rest, LIM) is not None          # J4 outside safe range and wrist near table


def test_joint_outside_safe_range_rejected():
    bad = list(RAISED)
    bad[1] = 10.0
    assert "J2" in config_problem(bad, LIM)


def test_path_checked_between_waypoints():
    assert path_problem(RAISED, [70.0, -45.0, 10.0, -50.0, -60.0, 10.0, 20.0], LIM) is None


def test_path_leaving_safe_range_rejected():
    folded = [90.0, -60.0, 0.0, -20.0, -80.0, 0.0, 0.0]     # J4 -20: folds toward the table, outside range
    assert "J4" in path_problem(RAISED, folded, LIM)


def test_too_long_segment_rejected():
    far = [150.0, -50.0, 0.0, -40.0, -80.0, 0.0, 0.0]
    assert "too long" in path_problem(RAISED, far, LIM)


def test_low_config_rejected_when_clearance_demanded_is_high():
    strict = Limits(safe_range_deg=SAFE, table_clearance_m=0.30)
    assert "above table" in config_problem([90.0, -65.0, 0.0, -30.0, -80.0, 40.0, 0.0], strict)


def test_random_plan_is_valid_and_reproducible():
    p1 = random_plan(random.Random(7), RAISED, LIM, n_waypoints=5)
    p2 = random_plan(random.Random(7), RAISED, LIM, n_waypoints=5)
    assert p1 == p2 and len(p1) == 5
    prev = RAISED
    for wp in p1:
        assert path_problem(prev, wp, LIM) is None
        prev = wp


def test_including_stretches_ranges_to_cover_a_start_pose_outside():
    from reachmate.motion.p7_motion_plan import including
    start = [90.0, -66.1, 0.4, -30.0, 165.0, 40.0, 65.0]
    wide = including(LIM, start)
    assert wide.safe_range_deg[1] == [-66.1, 0]
    assert wide.safe_range_deg[0] == [-165, 165]
    assert config_problem(start, LIM) is not None and "J2" not in (config_problem(start, wide) or "")


def test_including_also_stretches_tool_workspace_to_cover_start():
    from reachmate.motion.p7_motion_plan import including
    from reachmate.motion.p7_kinematics import tool_point
    import math
    folded_up = [89.83, -50.38, 0.2, -115.19, -88.04, 11.8, -4.93]       # gripper ~850 mm high
    assert "high" in config_problem(folded_up, LIM)
    wide = including(LIM, folded_up)
    assert config_problem(folded_up, wide) is None
    assert wide.tool_max_z_m >= tool_point(folded_up)[2]
    t = tool_point(folded_up)
    assert wide.tool_radius_m[0] <= math.hypot(t[0], t[1]) <= wide.tool_radius_m[1]
    assert including(LIM, RAISED).tool_max_z_m == LIM.tool_max_z_m          # inside: unchanged


def test_wide_limits_use_vendor_ranges_minus_margin_and_keep_clearances():
    from reachmate.motion.p7_motion_plan import wide_limits
    vendor = [[-170, 170], [-148, 48], [-170, 170], [-145, 5], [-170, 170], [-45, 45], [-90, 70]]
    w = wide_limits(vendor, margin_deg=5, sdk_clamp={3: (-140, None)})
    assert w.safe_range_deg[1] == [-143, 43] and w.safe_range_deg[3] == [-140, 0]
    assert w.table_clearance_m == LIM.table_clearance_m and w.self_clearance_m == LIM.self_clearance_m
    assert w.tool_max_z_m > 5 and w.tool_radius_m[0] == 0.0          # no workspace box
    up = [0.0, 30.0, 0.0, -100.0, 0.0, 0.0, 0.0]                      # J2 +30: outside the old safe range
    assert config_problem(up, LIM) is not None and "J2" not in (config_problem(up, w) or "")


BOX = ((-0.55, 0.55), (-0.07, 0.55), 0.75)     # x, y, top: surfaces of every moving part must stay inside
BOX_HOME = [90.0, -50.0, 0.0, -70.0, -80.0, -20.0, 0.0]   # fits the box with >= 23 mm to every wall


def test_box_allows_home_and_rejects_leaning_back_behind_the_base():
    from reachmate.motion.p7_motion_plan import wide_limits
    from dataclasses import replace
    vendor = [[-170, 170], [-148, 48], [-170, 170], [-145, 5], [-170, 170], [-45, 45], [-90, 70]]
    w = replace(wide_limits(vendor, 5, {3: (-140, None)}), box_m=BOX)
    assert config_problem(BOX_HOME, w) is None
    behind = [90.0, 37.0, -81.4, -76.4, -139.7, -15.0, -42.5]          # seed-12 style: arm over the back
    assert "box" in config_problem(behind, w)


def test_box_rejects_reaching_too_high_and_too_far_sideways():
    from dataclasses import replace
    boxed = replace(LIM, box_m=BOX, tool_max_z_m=10.0, tool_radius_m=(0.0, 10.0))
    tall = [90.0, -10.0, 0.0, -100.0, -80.0, 0.0, 0.0]                 # arm nearly vertical
    assert "box" in config_problem(tall, boxed)
    side = [0.0, -50.0, 0.0, -40.0, -80.0, 0.0, 0.0]                    # J1 0: home pose swung to +x
    assert "box" in config_problem(side, boxed)


def test_including_stretches_box_to_cover_a_start_pose_outside():
    from dataclasses import replace
    from reachmate.motion.p7_motion_plan import including
    boxed = replace(LIM, box_m=BOX)
    folded_up = [89.83, -50.38, 0.2, -115.19, -88.04, 11.8, -4.93]       # ~850 mm high
    assert config_problem(folded_up, including(boxed, folded_up)) is None
