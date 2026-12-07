"""Calibration check maths (pixel error -> mm)."""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.perception.calib_check import error_mm, pixel, predicted_tag  # noqa: E402


class K:
    fx, fy, cx, cy = 600.0, 600.0, 640.0, 360.0


def test_error_mm_scales_with_depth():
    assert error_mm((10, 0), (0, 0), 0.6, 600.0) == pytest.approx(10.0)
    assert error_mm((10, 0), (0, 0), 1.2, 600.0) == pytest.approx(20.0)


def test_pixel_of_axis_point_is_principal_point():
    assert np.allclose(pixel(K, np.array([0, 0, 1.0])), [640, 360])


def test_predicted_tag_identity_camera_moves_with_offset():
    T = np.eye(4)
    q = [90, -47, 0, -57, 90, -40, 0]
    a = predicted_tag(q, T, np.zeros(3))
    b = predicted_tag(q, T, np.array([0.0, 0.0, 0.05]))
    assert np.linalg.norm(a - b) == pytest.approx(0.05)
