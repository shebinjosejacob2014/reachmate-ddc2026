import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from safety import Safety, SafetyConfig, SafetyViolation, VisionState  # noqa: E402

LIMITS = [[-168, 168], [-135, 135], [-150, 150], [-145, 145], [-165, 165], [-180, 180]]
BOX = {"x": [100, 250], "y": [-150, 150], "z": [100, 350]}


def make(now=100.0, **kw):
    cfg = SafetyConfig(speed_cap=30, joint_limits_deg=LIMITS, joint_margin_deg=10,
                       workspace_box_mm=kw.get("box", BOX), min_height_mm=kw.get("zmin", 120))
    return Safety(cfg, clock=lambda: now)


def good_vision(t=100.0):
    return VisionState(timestamp=t, person_present=True, wrist_xyz=[0.0, 0.0, 0.0],
                       wrist_in_rest_zone=True, wrist_in_workspace=False)


# rule 3: speed cap
def test_speed_above_cap_rejected():
    with pytest.raises(SafetyViolation):
        make().approve_motion(speed=31, angles=[0] * 6, bench_mode=True)


def test_speed_at_cap_ok():
    assert make().approve_motion(speed=30, angles=[0] * 6, bench_mode=True)["speed"] == 30


def test_config_cap_above_hard_ceiling_rejected():
    with pytest.raises(SafetyViolation):
        Safety(SafetyConfig(speed_cap=80, joint_limits_deg=LIMITS, joint_margin_deg=10))


# joint limits
def test_joint_outside_margin_rejected():
    with pytest.raises(SafetyViolation):
        make().approve_motion(speed=20, angles=[160, 0, 0, 0, 0, 0], bench_mode=True)


# rule 4: workspace box / min height
def test_coord_outside_box_rejected():
    with pytest.raises(SafetyViolation):
        make().approve_motion(speed=20, coords_mm=[400, 0, 200, 0, 0, 0], bench_mode=True)


def test_coord_below_min_height_rejected():
    with pytest.raises(SafetyViolation):
        make().approve_motion(speed=20, coords_mm=[200, 0, 110, 0, 0, 0], bench_mode=True)


def test_coords_rejected_when_box_not_approved():
    with pytest.raises(SafetyViolation):
        make(box=None).approve_motion(speed=20, coords_mm=[200, 0, 200, 0, 0, 0], bench_mode=True)


# rule 5: e-stop latches
def test_estop_blocks_all_motion():
    s = make()
    s.trigger_estop("space")
    with pytest.raises(SafetyViolation):
        s.approve_motion(speed=10, angles=[0] * 6, bench_mode=True)


# rules 1 & 2: vision gate
def test_stale_frame_rejected():
    with pytest.raises(SafetyViolation):
        make(now=100.6).approve_motion(speed=20, angles=[0] * 6, vision=good_vision(100.0))


def test_person_lost_rejected():
    v = good_vision()
    v.person_present = False
    with pytest.raises(SafetyViolation):
        make().approve_motion(speed=20, angles=[0] * 6, vision=v)


def test_no_vision_rejected_outside_bench_mode():
    with pytest.raises(SafetyViolation):
        make().approve_motion(speed=20, angles=[0] * 6, vision=None)


def test_wrist_near_target_rejected():
    with pytest.raises(SafetyViolation):
        make().approve_motion(speed=20, angles=[0] * 6, vision=good_vision(), target_xyz_m=[0.10, 0, 0])


def test_hand_not_at_rest_rejected():
    v = good_vision()
    v.wrist_in_rest_zone = False
    with pytest.raises(SafetyViolation):
        make().approve_motion(speed=20, angles=[0] * 6, vision=v)


def test_wrist_in_workspace_rejected():
    v = good_vision()
    v.wrist_in_workspace = True
    with pytest.raises(SafetyViolation):
        make().approve_motion(speed=20, angles=[0] * 6, vision=v)


def test_all_good_passes():
    out = make().approve_motion(speed=20, angles=[0] * 6, vision=good_vision(), target_xyz_m=[0.5, 0, 0])
    assert out["speed"] == 20


def make_bench(cap=50):
    cfg = SafetyConfig(speed_cap=30, joint_limits_deg=LIMITS, joint_margin_deg=10,
                       workspace_box_mm=BOX, min_height_mm=120, bench_speed_cap=cap)
    return Safety(cfg, clock=lambda: 100.0)


def test_bench_speed_50_allowed_in_bench_mode():
    assert make_bench().approve_motion(speed=50, angles=[0] * 6, bench_mode=True)["speed"] == 50


def test_bench_speed_not_allowed_with_person():
    with pytest.raises(SafetyViolation):
        make_bench().approve_motion(speed=50, angles=[0] * 6, vision=good_vision())


def test_bench_cap_above_hard_ceiling_rejected():
    with pytest.raises(SafetyViolation):
        make_bench(cap=110)


def test_bench_cap_defaults_to_person_cap():
    with pytest.raises(SafetyViolation):
        make().approve_motion(speed=40, angles=[0] * 6, bench_mode=True)


def test_project_config_person_cap_is_70():
    import yaml
    cfg = yaml.safe_load(open(os.path.join(os.path.dirname(__file__), "..", "config.yaml")))
    s = Safety(SafetyConfig.from_config(cfg), clock=lambda: 100.0)
    assert s.approve_motion(speed=70, angles=[0] * 6, vision=good_vision())["speed"] == 70
    with pytest.raises(SafetyViolation):
        s.approve_motion(speed=71, angles=[0] * 6, vision=good_vision())


# AIRBOT P7: 7 joints, asymmetric vendor limits (deg), config section "p7"
P7_LIMITS = [[-170, 170], [-148, 48], [-170, 170], [-145, 5], [-170, 170], [-45, 45], [-90, 70]]


def make_p7(margin=5):
    return Safety(SafetyConfig(speed_cap=30, joint_limits_deg=P7_LIMITS, joint_margin_deg=margin))


def test_p7_seven_joints_inside_limits_ok():
    assert make_p7().check_angles([0, -30, 0, -30, 0, 0, 0]) == [0, -30, 0, -30, 0, 0, 0]


def test_p7_six_angles_rejected():
    with pytest.raises(SafetyViolation, match="7 joint angles"):
        make_p7().check_angles([0] * 6)


def test_myCobot_seven_angles_rejected():
    with pytest.raises(SafetyViolation, match="6 joint angles"):
        make().check_angles([0] * 7)


def test_p7_j4_asymmetric_upper_limit():
    s = make_p7()
    assert s.check_angles([0, 0, 0, 0, 0, 0, 0])[3] == 0          # 0 <= 5 - 5
    with pytest.raises(SafetyViolation, match="J4"):
        s.check_angles([0, 0, 0, 1, 0, 0, 0])                      # above +5 - 5 margin


def test_p7_j6_narrow_range():
    with pytest.raises(SafetyViolation, match="J6"):
        make_p7().check_angles([0, 0, 0, 0, 0, 41, 0])


def test_p7_from_config_section():
    import yaml
    with open(os.path.join(os.path.dirname(__file__), "..", "config.yaml")) as f:
        cfg = yaml.safe_load(f)
    sc = SafetyConfig.from_config(cfg, arm_key="p7")
    assert len(sc.joint_limits_deg) == 7
    assert sc.joint_limits_deg[3] == [-145, 5]
    assert Safety(sc).check_angles([0, -30, 0, -30, 0, 0, 0])
