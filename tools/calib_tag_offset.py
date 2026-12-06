#!/usr/bin/env python3
"""Solve the tag's fixed offset on link7 for a GIVEN camera calibration, and report per-capture tag error.

  python tools/calib_tag_offset.py calib/T_cam_base.json calib/captures_20261206/*.npz [--write]
The tag centre is measured in 2D (pixel) and depth; the offset minimises the 3D error over all captures.
"""
import json
import sys

import numpy as np

sys.path.insert(0, ".")
from p7_kinematics import _frames  # noqa: E402


def tag_point_cam(c):
    K, tag, d = c["K"], c["tag"], c["depth_mm"]
    u, v = tag.mean(0)
    patch = d[int(v) - 3:int(v) + 4, int(u) - 3:int(u) + 4]
    z = np.median(patch[patch > 0]) / 1000.0
    return np.array([(u - K[2]) * z / K[0], (v - K[3]) * z / K[1], z]), np.array([u, v])


def main():
    jpath, files = sys.argv[1], [a for a in sys.argv[2:] if a.endswith(".npz")]
    J = json.load(open(jpath))
    T = np.array(J["T_cam_base"])
    Rc, tc = T[:3, :3], T[:3, 3]
    A, b, rows = [], [], []
    for f in files:
        c = np.load(f)
        if not c["tag"].any():
            continue
        Pc, uv = tag_point_cam(c)
        Pb = Rc.T @ (Pc - tc)                    # tag in base frame from this calibration
        p, R = _frames(c["deg"])[6]
        A.append(R); b.append(Pb - p); rows.append((f, c, Pc, uv))
    o = np.linalg.lstsq(np.vstack(A), np.concatenate(b), rcond=None)[0]
    print("tag offset on link7 (mm):", np.round(1000 * o, 1))
    for f, c, Pc, uv in rows:
        p, R = _frames(c["deg"])[6]
        q = Rc @ (p + R @ o) + tc
        K = c["K"]
        uv_pred = np.array([K[0] * q[0] / q[2] + K[2], K[1] * q[1] / q[2] + K[3]])
        print(f"{f.split('/')[-1]:12s} 3D error {1000 * np.linalg.norm(q - Pc):5.1f} mm, pixel error "
              f"{np.linalg.norm(uv_pred - uv):5.1f} px")
    if "--write" in sys.argv:
        J["tag_offset_link7_m"] = [float(v) for v in o]
        json.dump(J, open(jpath, "w"), indent=1)
        print("written to", jpath)


if __name__ == "__main__":
    main()
