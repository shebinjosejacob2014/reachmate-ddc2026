"""Camera-to-arm calibration from the arm's own shape: P7 link meshes (FK at the captured joints) fitted to the
aligned depth point cloud with trimmed point-to-point ICP. usage: fit_arm.py <repo> <mesh_dir> <capture.npz>... [--init u,v:name ...]
Output: T_cam_base (4x4, base -> camera) + residuals + overlay image per capture.
"""
import json
import struct
import sys

import cv2
import numpy as np
from scipy.spatial import cKDTree

REPO, MESH = sys.argv[1], sys.argv[2]
sys.path.insert(0, REPO)
from reachmate.motion.p7_kinematics import _frames, fk_points  # noqa: E402

LINKS = ["link1", "link2", "link3", "link4", "link5", "link6", "link7"]
rng = np.random.default_rng(0)


def stl(path, keep=3000):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[80:84])[0]
    v = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    tri = v["v"].astype(float)
    # area-weighted surface samples (vertices alone cluster at detailed spots)
    a = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2
    idx = rng.choice(len(tri), keep, p=a / a.sum())
    r1, r2 = rng.random(keep), rng.random(keep)
    s = np.sqrt(r1)
    t = tri[idx]
    return (1 - s)[:, None] * t[:, 0] + (s * (1 - r2))[:, None] * t[:, 1] + (s * r2)[:, None] * t[:, 2]


MESHES = {"base_link": stl(f"{MESH}/base_link.STL")} | {n: stl(f"{MESH}/{n}.STL") for n in LINKS}


def model_points(deg):
    fr = _frames(deg)
    pts = [MESHES["base_link"]]
    for k, n in enumerate(LINKS):
        p, R = fr[k]
        pts.append(p + MESHES[n] @ R.T)
    return np.vstack(pts)


def scene_points(depth_mm, K, roi, zmax=2.5):
    fx, fy, cx, cy = K
    x0, y0, x1, y1 = roi
    v, u = np.mgrid[y0:y1:2, x0:x1:2]
    z = depth_mm[y0:y1:2, x0:x1:2] / 1000.0
    m = (z > 0.2) & (z < zmax)
    u, v, z = u[m], v[m], z[m]
    return np.stack([(u - cx) * z / fx, (v - cy) * z / fy, z], axis=1)


def kabsch(a, b):
    ma, mb = a.mean(0), b.mean(0)
    U, S, Vt = np.linalg.svd((a - ma).T @ (b - mb))
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ D @ U.T
    return R, mb - R @ ma


TAG_WEIGHT = 1500   # each tag observation counts like this many arm points (tag is the sharpest measurement)


def solve_offset(R, t, tag_obs):
    """Tag offset on link7 that best fits the observed tag points for camera pose (R, t)."""
    A = np.vstack([Rl for _, Rl, _ in tag_obs])
    b = np.concatenate([R.T @ (Pc - t) - p for p, _, Pc in tag_obs])
    return np.linalg.lstsq(A, b, rcond=None)[0]


def icp(models, scenes, R, t, schedule=(0.08, 0.05, 0.03, 0.02, 0.015, 0.012, 0.01), iters=15, tag_obs=None):
    """Scene points -> nearest model point (models moved into the camera frame); trimmed by distance.
    tag_obs: [(link7 origin, link7 R, tag point in camera)] -> heavily weighted extra pairs, offset re-solved."""
    for thr in schedule:
        for _ in range(iters):
            A, B = [], []
            for M, S in zip(models, scenes):
                Mc = M @ R.T + t
                d, i = cKDTree(Mc).query(S, distance_upper_bound=thr)
                ok = np.isfinite(d)
                A.append(M[i[ok]]); B.append(S[ok])
            if tag_obs:
                o = solve_offset(R, t, tag_obs)
                for p, Rl, Pc in tag_obs:
                    A.append(np.repeat((p + Rl @ o)[None], TAG_WEIGHT, 0)); B.append(np.repeat(Pc[None], TAG_WEIGHT, 0))
            A, B = np.vstack(A), np.vstack(B)
            if len(A) < 200:
                raise SystemExit(f"too few matches ({len(A)}) at {thr} m: bad initial guess")
            R, t = kabsch(A, B)
    res = []
    for M, S in zip(models, scenes):
        d, _ = cKDTree(M @ R.T + t).query(S, distance_upper_bound=schedule[-1])
        res.append(d[np.isfinite(d)])
    return R, t, res


def project(P, K):
    fx, fy, cx, cy = K
    return np.stack([fx * P[:, 0] / P[:, 2] + cx, fy * P[:, 1] / P[:, 2] + cy], axis=1)


def tag_init(caps, K):
    """Joint fit of camera pose and the tag's fixed offset on link7 from the tag centres (depth at the tag)."""
    from scipy.optimize import least_squares
    from scipy.spatial.transform import Rotation

    P, F = [], []
    for c in caps:
        tag = c["tag"]
        if not tag.any():
            continue
        u, v = tag.mean(0)
        d = c["depth_mm"]
        patch = d[int(v) - 3:int(v) + 4, int(u) - 3:int(u) + 4]
        z = np.median(patch[patch > 0]) / 1000.0
        P.append([(u - K[2]) * z / K[0], (v - K[3]) * z / K[1], z])
        F.append(_frames(c["deg"])[6])
    P = np.array(P)
    if len(P) < 4:
        raise SystemExit("tag init needs the tag in >= 4 captures")
    R0, t0 = kabsch(np.array([f[0] for f in F]), P)

    def resid(x):
        R = Rotation.from_rotvec(x[:3]).as_matrix()
        return np.concatenate([R @ (f[0] + f[1] @ x[6:9]) + x[3:6] - p for f, p in zip(F, P)])

    x0 = np.concatenate([Rotation.from_matrix(R0).as_rotvec(), t0, np.zeros(3)])
    sol = least_squares(resid, x0)
    err = np.linalg.norm(sol.fun.reshape(-1, 3), axis=1)
    print("tag init: per-capture error mm", np.round(1000 * err), " tag offset on link7 (mm)", np.round(1000 * sol.x[6:9]))
    return Rotation.from_rotvec(sol.x[:3]).as_matrix(), sol.x[3:6], sol.x[6:9]


def main():
    files = [a for a in sys.argv[3:] if a.endswith(".npz")]
    picks = [a for a in sys.argv[3:] if ":" in a]
    caps = [np.load(f) for f in files]
    K = caps[0]["K"]
    # initial guess from picked pixels on the first capture (pixel -> FK key point)
    d0, deg0 = caps[0]["depth_mm"], caps[0]["deg"]
    kp = fk_points(deg0)
    a, b = [], []
    for p in picks:
        uv, name = p.split(":")
        u, v = map(int, uv.split(","))
        patch = d0[v - 4:v + 5, u - 4:u + 5]
        z = np.median(patch[patch > 0]) / 1000.0
        a.append(kp[name]); b.append([(u - K[2]) * z / K[0], (v - K[3]) * z / K[1], z])
    tag_offset = None
    if "--init-tag" in sys.argv:
        R, t, tag_offset = tag_init(caps, K)
    else:
        R, t = kabsch(np.array(a), np.array(b))
        init_err = np.linalg.norm(np.array(a) @ R.T + t - np.array(b), axis=1)
        print("init from picks, per-point error mm:", np.round(1000 * init_err))
    roi = (600, 60, 1280, 650)
    models = [model_points(c["deg"]) for c in caps]
    scenes = [scene_points(c["depth_mm"], K, roi) for c in caps]
    tag_obs = None
    if "--tag" in sys.argv:
        tag_obs = []
        for c in caps:
            if c["tag"].any():
                u, v = c["tag"].mean(0)
                patch = c["depth_mm"][int(v) - 3:int(v) + 4, int(u) - 3:int(u) + 4]
                z = np.median(patch[patch > 0]) / 1000.0
                p, Rl = _frames(c["deg"])[6]
                tag_obs.append((p, Rl, np.array([(u - K[2]) * z / K[0], (v - K[3]) * z / K[1], z])))
    R, t, res = icp(models, scenes, R, t, tag_obs=tag_obs)
    if tag_obs:
        tag_offset = solve_offset(R, t, tag_obs)
        terr = [1000 * np.linalg.norm(R @ (p + Rl @ tag_offset) + t - Pc) for p, Rl, Pc in tag_obs]
        print("tag error per capture (mm):", np.round(terr, 1), " offset on link7 (mm):", np.round(1000 * tag_offset, 1))
    for f, r in zip(files, res):
        print(f"{f.split('/')[-1]}: matched {len(r)} pts, median {1000 * np.median(r):.1f} mm, 90% {1000 * np.percentile(r, 90):.1f} mm")
    T = np.eye(4); T[:3, :3] = R; T[:3, 3] = t
    cam_in_base = -R.T @ t
    print("camera position in robot base frame (mm):", np.round(1000 * cam_in_base))
    print("camera optical axis in base frame:", np.round(R.T @ [0, 0, 1], 3))
    out = {"T_cam_base": T.tolist(), "note": "p_cam = R @ p_base + t (metres)",
           "residual_median_mm": [round(1000 * float(np.median(r)), 1) for r in res]}
    if tag_offset is not None:
        out["tag_offset_link7_m"] = [float(v) for v in tag_offset]
    json.dump(out, open("T_cam_base.json", "w"), indent=1)
    for f, c, M in zip(files, caps, models):
        img = c["bgr"].copy()
        uv = project(M @ R.T + t, K)
        for x, y in uv[::3].astype(int):
            if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]:
                img[y, x] = (0, 255, 0)
        for n, p in fk_points(c["deg"]).items():
            q = project((R @ p + t)[None], K)[0].astype(int)
            cv2.circle(img, tuple(q), 6, (0, 0, 255), 2)
            cv2.putText(img, n, (q[0] + 8, q[1]), 0, 0.5, (0, 0, 255), 2)
        cv2.imwrite(f.replace(".npz", "_fit.jpg"), img)


if __name__ == "__main__":
    main()
