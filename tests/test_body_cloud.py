"""Body point cloud from mask + depth: projection, edge erosion, arm self-exclusion, gaps, palm (pure numpy)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.perception import body_cloud as bc  # noqa: E402

K = [600.0, 600.0, 640.0, 360.0]
H, W = 720, 1280


def plane(z_m=1.0):
    return np.full((H, W), 1000.0 * z_m, dtype=np.float32)


def rect_mask(x1=600, y1=300, x2=700, y2=420):
    m = np.zeros((H, W), dtype=bool)
    m[y1:y2, x1:x2] = True
    return m


def test_projection_identity_transform():
    pts = bc.body_points(rect_mask(), plane(1.0), K, np.eye(4), stride=1, erode_px=0, max_pts=10 ** 6)
    assert np.allclose(pts[:, 2], 1.0)
    # pixel x 600..699 at z=1 -> x = (u - 640) / 600
    assert np.isclose(pts[:, 0].min(), (600 - 640) / 600, atol=1e-6)
    assert np.isclose(pts[:, 0].max(), (699 - 640) / 600, atol=1e-6)


def test_projection_with_camera_transform():
    T = np.eye(4)
    T[:3, 3] = [0.1, -0.2, 0.5]                       # p_cam = p_base + t  ->  p_base = p_cam - t
    pts = bc.body_points(rect_mask(), plane(1.0), K, T, stride=1, erode_px=0, max_pts=10 ** 6)
    assert np.allclose(pts[:, 2], 0.5)


def test_edge_erosion_removes_bleeding_ring():
    d = plane(1.0)
    m = rect_mask()
    ring = m & ~bc.erode(m, 1)
    d[ring] = 1500.0                                   # mixed fg/bg depth at the mask border
    raw = bc.body_points(m, d, K, np.eye(4), stride=1, erode_px=0, max_pts=10 ** 6)
    clean = bc.body_points(m, d, K, np.eye(4), stride=1, erode_px=2, max_pts=10 ** 6)
    assert (raw[:, 2] > 1.2).any()
    assert not (clean[:, 2] > 1.2).any()


def test_invalid_depth_and_far_outliers_dropped():
    d = plane(1.0)
    d[350:360, 600:700] = 0.0                          # holes
    d[400:410, 600:700] = 2900.0                       # far behind the person (chair / wall)
    pts = bc.body_points(rect_mask(), d, K, np.eye(4), stride=1, erode_px=0, max_pts=10 ** 6)
    assert pts[:, 2].min() > 0.9 and pts[:, 2].max() < 1.1


def test_max_points_cap():
    pts = bc.body_points(rect_mask(0, 0, W, H), plane(1.0), K, np.eye(4), stride=1, erode_px=0, max_pts=500)
    assert len(pts) == 500


def caps_line():
    return [("forearm", np.array([0.0, 0.0, 0.0]), np.array([0.5, 0.0, 0.0]), 0.04)]


def test_exclude_arm_drops_points_on_the_arm():
    on_arm = np.array([[0.25, 0.0, 0.05], [0.4, 0.06, 0.0]])
    body = np.array([[0.25, 0.30, 0.0]])
    out = bc.exclude_arm(np.vstack([on_arm, body]), caps_line())
    assert len(out) == 1 and np.allclose(out[0], body[0])


def test_min_gap_and_exclude_sphere():
    body = np.array([[0.25, 0.10, 0.0], [0.25, 0.30, 0.0]])
    gap, link, p = bc.min_gap(caps_line(), body)
    assert np.isclose(gap, 0.06) and link == "forearm" and np.allclose(p, body[0])
    gap2, _, p2 = bc.min_gap(caps_line(), body, exclude_sphere=(body[0], 0.05))
    assert np.isclose(gap2, 0.26) and np.allclose(p2, body[1])
    assert bc.min_gap(caps_line(), np.zeros((0, 3)))[0] == float("inf")


def test_palm_from_cloud():
    rng = np.random.default_rng(1)
    wrist, elbow = np.array([0.0, 0.5, 0.3]), np.array([0.0, 0.75, 0.3])     # forearm points toward -y
    palm_true = wrist + np.array([0.0, -0.06, 0.0])
    hand = palm_true + rng.normal(0, 0.015, (60, 3))
    forearm = elbow + np.outer(np.linspace(0.02, 0.2, 40), (wrist - elbow) / 0.25)
    torso = np.array([0.2, 0.9, 0.3]) + rng.normal(0, 0.05, (200, 3))
    palm = bc.palm_from_cloud(np.vstack([hand, forearm, torso]), wrist, elbow)
    assert palm is not None and np.linalg.norm(palm - palm_true) < 0.02
    assert bc.palm_from_cloud(torso, wrist, elbow) is None
