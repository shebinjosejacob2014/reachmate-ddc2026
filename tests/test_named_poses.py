"""Every stored pose must pass the preflight pose check with margin (a park pose near an end stop fails the next
session's preflight after normal brake creep - 2026-12-06: J4 0 deg vs end stop 5 deg)."""
import os
import sys

import yaml

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.motion.preflight_check import pose_problems  # noqa: E402

REST_MARGIN_DEG = 8.0               # poses the arm sits in for a long time (brake creep of ~3 deg seen)
MARGIN_DEG = 4.0                    # everything else: more than the preflight's 3 deg
REST_POSES = {"night_park_tag", "night_park_down", "night_park_flip", "night_park_flip_j7"}
HAND_ONLY = {"night_home"}          # reachable by hand only, never commanded


def _p7():
    cfg = yaml.safe_load(open(os.path.join(os.path.dirname(__file__), "..", "config.yaml")))
    return cfg["p7"] if "p7" in cfg else cfg


def test_commanded_poses_keep_margin_from_end_stops():
    p7 = _p7()
    hard = p7["joint_limits_deg"]
    poses = {**p7.get("named_poses", {}), **p7.get("reach_targets", {})}
    bad = {}
    for name, q in poses.items():
        if name in HAND_ONLY:
            continue
        m = REST_MARGIN_DEG if name in REST_POSES else MARGIN_DEG
        near = [i + 1 for i, (a, (lo, hi)) in enumerate(zip(q, hard)) if a - lo < m or hi - a < m]
        if near or pose_problems(q, hard):
            bad[name] = near
    assert not bad, bad
