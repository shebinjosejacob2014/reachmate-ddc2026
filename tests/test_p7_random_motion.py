"""Runtime limits of the random-motion tool (no hardware)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
from reachmate.motion.p7_motion_plan import Limits, config_problem  # noqa: E402
from p7_random_motion import segment_limits  # noqa: E402

SAFE = [[-165, 165], [-65, 0], [-45, 45], [-140, -30], [-165, 165], [-40, 40], [-85, 65]]
FOLDED_UP = [89.83, -50.38, 0.2, -115.19, -88.04, 11.8, -4.93]   # gripper ~847 mm, above the 700 mm cap


def test_start_outside_workspace_tolerates_sensor_noise():
    rt = segment_limits(Limits(safe_range_deg=SAFE), FOLDED_UP)
    noisy = list(FOLDED_UP)
    noisy[3] -= 0.3                                    # J4 a little further up than the start reading
    assert config_problem(noisy, rt) is None


def test_runtime_margins_still_apply_inside_workspace():
    home = [90.0, -50.0, 0.0, -40.0, -80.0, 0.0, 0.0]
    rt = segment_limits(Limits(safe_range_deg=SAFE), home)
    assert rt.tool_max_z_m > 0.70 and rt.table_clearance_m < 0.05


BOX = ((-0.55, 0.55), (-0.07, 0.55), 0.75)


def test_runtime_limits_keep_the_clear_box_with_small_noise_margin():
    from dataclasses import replace
    from p7_random_motion import runtime_limits
    rt = runtime_limits(replace(Limits(safe_range_deg=SAFE), box_m=BOX))
    assert rt.box_m is not None
    (x_lo, x_hi), (y_lo, y_hi), top = rt.box_m
    eps = 1e-9
    assert 0.55 < x_hi <= 0.57 + eps and 0.55 < y_hi <= 0.57 + eps and -0.09 - eps <= y_lo < -0.07 and 0.75 < top <= 0.77 + eps


def test_approach_may_exceed_start_extents_by_at_most_10_mm():
    from dataclasses import replace
    from p7_random_motion import approach_limits, HOME, HOME_BOX
    from reachmate.motion.p7_motion_plan import part_extents
    lim = replace(Limits(safe_range_deg=SAFE), box_m=BOX)
    ap = approach_limits(HOME, lim, HOME_BOX)
    hi_front = part_extents(HOME)[1][1]
    assert abs(ap.box_m[1][1] - (hi_front + 0.01)) < 1e-9
