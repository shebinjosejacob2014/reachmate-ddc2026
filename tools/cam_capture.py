#!/usr/bin/env python3
"""Read-only capture for camera-to-arm calibration: aligned colour + depth (averaged) + the arm's joint angles.

  python tools/cam_capture.py --tag pose0 --frames 10
Saves ~/reach_coach/logs/calib/<tag>.npz (bgr, depth_mm, K, deg, tool_xyz). The arm must be still.
"""
import argparse
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from camera3d import Camera3D  # noqa: E402
from p7_first_motion import load_p7_cfg  # noqa: E402

OUT = os.path.expanduser("~/reach_coach/logs/calib")
WARMUP = 15
STILL_DEG = 0.05


def joints(c):
    js, pose = c.get_arm_joint_state(), c.get_end_pose()
    if js is None or pose is None:
        raise SystemExit("no reading from arm")
    return [math.degrees(a) for a in js.angles], list(pose.position)


def median_depth(frames) -> np.ndarray:
    """Per-pixel median over frames, ignoring zeros (no depth)."""
    stack = np.stack(frames).astype(np.float32)
    stack[stack == 0] = np.nan
    med = np.nanmedian(stack, axis=0)
    return np.nan_to_num(med, nan=0.0)


def main() -> None:
    from arm_p7_sdk import AirbotClient

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--frames", type=int, default=10)
    a = ap.parse_args()
    if not a.tag.replace("_", "").isalnum() or not (1 <= a.frames <= 60):
        raise SystemExit("--tag letters/digits/_ only, --frames 1..60")
    os.makedirs(OUT, exist_ok=True)
    p7 = load_p7_cfg()
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-cam-capture") as c:
        deg0, xyz = joints(c)
        cam = Camera3D()
        try:
            for _ in range(WARMUP):
                cam.read()
            bgr, depths = None, []
            while len(depths) < a.frames:
                fr = cam.read()
                if fr is not None:
                    bgr, d = fr
                    depths.append(d)
        finally:
            cam.stop()
        deg1, _ = joints(c)
    moved = max(abs(x - y) for x, y in zip(deg0, deg1))
    if moved > STILL_DEG:
        raise SystemExit(f"arm moved {moved:.2f} deg during capture; not saved")
    k = cam.k
    path = os.path.join(OUT, f"{a.tag}.npz")
    np.savez_compressed(path, bgr=bgr, depth_mm=median_depth(depths), K=np.array([k.fx, k.fy, k.cx, k.cy]),
                        deg=np.array(deg0), tool_xyz=np.array(xyz))
    print(f"saved {path}: deg {[round(v, 2) for v in deg0]}")


if __name__ == "__main__":
    main()
