#!/usr/bin/env python3
"""Smoke test + timing for person segmentation on the BPU and the 3D body cloud. Never touches the arm.

  python tools/seg_smoke.py --npz <calibration capture .npz>   # saved frame (bgr + depth + K + deg)
  python tools/seg_smoke.py --live                                         # camera, only if no session uses it
Saves logs/images/seg_overlay.jpg: person mask + cloud points coloured by distance to the arm
(red < 10 cm, orange < 20 cm, green further) and prints timings as JSON (also logs/bench_seg.json).
"""
import argparse
import json
import os
import subprocess
import sys
import time

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]
from reachmate.perception import body_cloud as bc  # noqa: E402
from reachmate.perception import calib_check  # noqa: E402
from reachmate.motion.p7_kinematics import capsules  # noqa: E402
from reachmate.perception.person_seg import PersonSegmenter  # noqa: E402


def camera_busy() -> bool:
    r = subprocess.run(["pgrep", "-f", "[p]7_rehab_session|[l]ive_preview|[c]alib_capture"], capture_output=True)
    return r.returncode == 0


def pct(a, q):
    return round(float(np.percentile(a, q)), 2) if len(a) else None


def grab(a):
    """(bgr, depth_mm, K, deg) from an npz or one live frame."""
    if a.npz:
        d = np.load(a.npz)
        return d["bgr"], d["depth_mm"], d["K"], list(d["deg"])
    if camera_busy():
        raise SystemExit("camera in use by a session/preview - use --npz")
    import math
    from arm_p7_sdk import AirbotClient
    from reachmate.perception.camera_stream import CameraStream
    from p7_first_motion import load_p7_cfg
    p7 = load_p7_cfg()
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-status") as c:
        deg = [math.degrees(x) for x in c.get_arm_joint_state().angles]
    with CameraStream() as cs:
        time.sleep(1.0)
        f = cs.latest()
        return f.bgr.copy(), f.depth_mm.copy(), [cs.k.fx, cs.k.fy, cs.k.cx, cs.k.cy], deg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--n", type=int, default=100)
    a = ap.parse_args()
    if not a.npz and not a.live:
        ap.error("give --npz FILE or --live")
    bgr, depth, K, deg = grab(a)
    T, _ = calib_check.load(os.path.join(ROOT, "calib", "T_cam_base.json"))
    seg = PersonSegmenter()
    seg.segment(bgr)                                           # warm-up
    st = {"pre": [], "bpu": [], "post": [], "total": [], "cloud": []}
    dets = []
    for _ in range(a.n):
        t0 = time.perf_counter()
        dets = seg.segment(bgr)
        st["total"].append(1000 * (time.perf_counter() - t0))
        for k, v in seg.last_ms.items():
            st[k].append(v)
        main_p = PersonSegmenter.main_person(dets)
        if main_p is not None:
            t1 = time.perf_counter()
            caps = capsules(deg)
            cloud = bc.exclude_arm(bc.body_points(main_p[2], depth, K, T), caps)
            bc.min_gap(caps, cloud)
            st["cloud"].append(1000 * (time.perf_counter() - t1))
    res = {f"seg_{k}_ms_p50": pct(v, 50) for k, v in st.items()}
    res.update({f"seg_{k}_ms_p95": pct(v, 95) for k, v in st.items()})
    res["persons"] = len(dets)
    res["seg_alone_fps"] = round(1000 / np.mean(st["total"]), 1)
    # seg + pose alternating on the same frame (both models on the BPU, one thread)
    try:
        import yaml
        from reachmate.perception.pose import PoseEstimator
        pe = PoseEstimator(yaml.safe_load(open(os.path.join(ROOT, "config.yaml"))))
        pe.detect(bgr)
        t0 = time.perf_counter()
        for _ in range(a.n // 2):
            pe.detect(bgr)
            seg.segment(bgr)
        res["seg_plus_pose_pairs_per_s"] = round((a.n // 2) / (time.perf_counter() - t0), 1)
    except Exception as e:  # noqa: BLE001 - timing extra only
        res["seg_plus_pose_error"] = str(e)
    main_p = PersonSegmenter.main_person(dets)
    if main_p is not None:
        caps = capsules(deg)
        cloud = bc.exclude_arm(bc.body_points(main_p[2], depth, K, T), caps)
        gap, link, p = bc.min_gap(caps, cloud)
        res.update({"cloud_points": int(len(cloud)), "true_body_gap_mm": round(1000 * gap, 1), "gap_link": link})
    print(json.dumps(res, indent=1))
    json.dump(res, open(os.path.join(ROOT, "logs", "bench_seg.json"), "w"), indent=1)
    save_overlay(bgr, dets, depth, K, T, deg)


def save_overlay(bgr, dets, depth, K, T, deg):
    import cv2
    img = bgr.copy()
    caps = capsules(deg)
    fx, fy, cx, cy = bc._k(K)
    R, t = np.asarray(T)[:3, :3], np.asarray(T)[:3, 3]
    for _, sc, m in dets:
        img[m] = (0.5 * img[m] + 0.5 * np.array([255, 120, 0])).astype(np.uint8)
    main_p = PersonSegmenter.main_person(dets)
    if main_p is not None:
        cloud = bc.exclude_arm(bc.body_points(main_p[2], depth, K, T), caps)
        for p in cloud[::2]:
            g = min(bc._seg_dist(p[None], np.asarray(a_, float), np.asarray(b_, float))[0] - r_
                    for _, a_, b_, r_ in caps)
            col = (0, 0, 255) if g < 0.10 else (0, 140, 255) if g < 0.20 else (0, 220, 0)
            q = R @ p + t
            cv2.circle(img, (int(fx * q[0] / q[2] + cx), int(fy * q[1] / q[2] + cy)), 2, col, -1)
    out = os.path.join(ROOT, "logs", "images", "seg_overlay.jpg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cv2.imwrite(out, img)
    print("overlay:", out)


if __name__ == "__main__":
    main()
