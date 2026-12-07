"""Keypoint depth: nearest surface, not the background behind an edge."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.perception.camera3d import Intrinsics, deproject, patch_depth_m  # noqa: E402


def test_edge_patch_takes_front_surface():
    d = np.full((50, 50), 2500.0)          # floor behind
    d[:, :25] = 900.0                       # hand in front, left half of the patch
    z = patch_depth_m(d, 25, 25)
    assert abs(z - 0.9) < 0.01


def test_flat_patch_median():
    d = np.full((20, 20), 1200.0)
    d[10, 10] = 0.0
    assert abs(patch_depth_m(d, 10, 10) - 1.2) < 1e-6


def test_no_depth_returns_none():
    assert patch_depth_m(np.zeros((20, 20)), 10, 10) is None


def test_deproject_centre_is_on_axis():
    k = Intrinsics(600, 600, 640, 360, 1280, 720)
    assert np.allclose(deproject(640, 360, 1.5, k), [0, 0, 1.5])
