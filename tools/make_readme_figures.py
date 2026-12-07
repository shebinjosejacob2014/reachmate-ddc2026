#!/usr/bin/env python3
"""README figures from live camera data on the RDK S100P (the arm is not moved; its joint angles are only read).

  python tools/make_readme_figures.py [--out docs/images] [--wait 120]
Refuses to run while the live preview holds the camera (stop it first). Waits until a person is in view, then from
ONE frame writes:
  perception_rdk.jpg  camera frame + BPU person mask + BPU pose skeleton + 3D body cloud (coloured by distance to the
                      arm) + palm + measured per-stage timings
  body_cloud_3d.png   the body point cloud and keypoints in the robot base frame, the arm from its joint angles, the camera
  depth_view.jpg      aligned depth with the person outline
  figures.json        the numbers printed on the figures
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time

import cv2
import numpy as np
import yaml

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]
from reachmate.perception import body_cloud as bc  # noqa: E402
from reachmate.perception import calib_check  # noqa: E402
from reachmate.motion.p7_kinematics import capsules  # noqa: E402
from reachmate.perception.person_seg import PersonSegmenter  # noqa: E402
from reachmate.perception.pose import SKELETON, PoseEstimator  # noqa: E402

STOP_PREVIEW = os.path.join(ROOT, "STOP_PREVIEW")
GAP_COLOURS = ((0.10, (0, 0, 255)), (0.20, (0, 140, 255)), (9e9, (0, 200, 0)))   # BGR: <10 cm, <20 cm, further


def preview_running() -> bool:
    return subprocess.run(["pgrep", "-f", r"^\S*python[0-9.]* tools/live_preview\.py$"], capture_output=True).returncode == 0


def joint_deg():
    from arm_p7_sdk import AirbotClient
    from p7_first_motion import load_p7_cfg
    p7 = load_p7_cfg()
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-figures") as c:
        return [math.degrees(x) for x in c.get_arm_joint_state().angles]


def grab_person(pe, wait_s):
    """(bgr, depth_mm, K) of the first frame with a confident person (left wrist and elbow seen)."""
    from reachmate.perception.camera_stream import CameraStream
    t_end = time.monotonic() + wait_s
    with CameraStream() as cs:
        time.sleep(1.5)
        while time.monotonic() < t_end:
            f = cs.latest()
            p = PoseEstimator.main_person(pe.detect(f.bgr))
            if p is not None and p.conf[9] >= 0.5 and p.conf[7] >= 0.5 and p.conf[5] >= 0.5:
                time.sleep(0.5)                                  # settled frame
                f = cs.latest()
                return f.bgr.copy(), f.depth_mm.copy(), [cs.k.fx, cs.k.fy, cs.k.cx, cs.k.cy]
            time.sleep(0.3)
    raise SystemExit("nobody in view - sit in the chair facing the arm and run again")


def timed(fn, n=30):
    fn()
    ts = []
    out = None
    for _ in range(n):
        t0 = time.perf_counter()
        out = fn()
        ts.append(1000 * (time.perf_counter() - t0))
    return out, float(np.median(ts))


def to_base(uv, depth, K, T, r=3):
    """Pixel -> 3D point in the robot base frame (median depth in a small window), or None."""
    fx, fy, cx, cy = bc._k(K)
    u, v = int(round(uv[0])), int(round(uv[1]))
    win = depth[max(0, v - r):v + r + 1, max(0, u - r):u + r + 1].astype(float)
    win = win[win > 0]
    if not len(win):
        return None
    z = np.median(win) / 1000.0
    p = np.array([(u - cx) * z / fx, (v - cy) * z / fy, z])
    R, t = np.asarray(T)[:3, :3], np.asarray(T)[:3, 3]
    return R.T @ (p - t)


def gap_of(p, caps):
    return min(bc._seg_dist(p[None], np.asarray(a, float), np.asarray(b, float))[0] - r for _, a, b, r in caps)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "docs", "images"))
    ap.add_argument("--wait", type=float, default=45.0)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    cfg = yaml.safe_load(open(os.path.join(ROOT, "config.yaml")))
    pe, seg = PoseEstimator(cfg), PersonSegmenter()
    deg = joint_deg()
    if preview_running():               # only one program may hold the camera; never start or stop it from here
        raise SystemExit("the live preview holds the camera - stop it first (touch STOP_PREVIEW and wait for it to exit)")
    bgr, depth, K = grab_person(pe, a.wait)
    T, _ = calib_check.load(os.path.join(ROOT, "calib", "T_cam_base.json"))
    people, pose_ms = timed(lambda: pe.detect(bgr))
    dets, seg_ms = timed(lambda: seg.segment(bgr))
    person = PoseEstimator.main_person(people)
    main_p = PersonSegmenter.main_person(dets)
    if person is None or main_p is None:
        raise SystemExit("person lost between frames - run again")
    caps = capsules(deg)
    t0 = time.perf_counter()
    cloud = bc.exclude_arm(bc.body_points(main_p[2], depth, K, T), caps)
    gap, link, _ = bc.min_gap(caps, cloud)
    cloud_ms = 1000 * (time.perf_counter() - t0)
    kp3 = {i: to_base(person.kpts[i], depth, K, T) for i in range(17) if person.conf[i] >= 0.5}
    wrist, elbow = kp3.get(9), kp3.get(7)                             # left wrist / elbow (COCO 9 / 7)
    palm = bc.palm_from_cloud(cloud, wrist, elbow) if wrist is not None and elbow is not None else None
    stats = {"pose_bpu_ms": round(pose_ms, 1), "seg_bpu_ms": round(seg_ms, 1), "cloud_ms": round(cloud_ms, 1),
             "cloud_points": int(len(cloud)), "closest_body_to_arm_mm": round(1000 * gap, 0), "closest_link": link,
             "joint_deg": [round(x, 1) for x in deg], "time": time.strftime("%Y-%m-%d %H:%M")}
    perception_image(bgr, main_p[2], person, cloud, caps, palm, K, T, stats, os.path.join(a.out, "perception_rdk.jpg"))
    depth_image(depth, main_p[2], os.path.join(a.out, "depth_view.jpg"))
    cloud_3d(cloud, kp3, caps, palm, T, stats, os.path.join(a.out, "body_cloud_3d.png"))
    json.dump(stats, open(os.path.join(a.out, "figures.json"), "w"), indent=1)
    print(json.dumps(stats, indent=1))


def perception_image(bgr, mask, person, cloud, caps, palm, K, T, st, path):
    img = bgr.copy()
    img[mask] = (0.55 * img[mask] + 0.45 * np.array([255, 140, 40])).astype(np.uint8)
    fx, fy, cx, cy = bc._k(K)
    R, t = np.asarray(T)[:3, :3], np.asarray(T)[:3, 3]

    def proj(p):
        q = R @ p + t
        return int(fx * q[0] / q[2] + cx), int(fy * q[1] / q[2] + cy)

    for p in cloud[::2]:
        g = gap_of(p, caps)
        cv2.circle(img, proj(p), 2, next(c for lim, c in GAP_COLOURS if g < lim), -1)
    k, c = person.kpts, person.conf
    for i, j in SKELETON:
        if c[i] >= 0.5 and c[j] >= 0.5:
            cv2.line(img, tuple(map(int, k[i])), tuple(map(int, k[j])), (255, 255, 255), 3, cv2.LINE_AA)
    for i in range(17):
        if c[i] >= 0.5:
            cv2.circle(img, tuple(map(int, k[i])), 5, (255, 255, 255), -1, cv2.LINE_AA)
    if palm is not None:
        cv2.circle(img, proj(palm), 12, (255, 0, 255), 3, cv2.LINE_AA)
    lines = [f"RDK S100P BPU: YOLO11n-pose {st['pose_bpu_ms']} ms  |  YOLO11n-seg {st['seg_bpu_ms']} ms",
             f"3D body cloud {st['cloud_points']} pts in {st['cloud_ms']:.0f} ms (CPU)  |  closest body to arm "
             f"{st['closest_body_to_arm_mm']:.0f} mm",
             "cloud: red <10 cm, orange <20 cm, green further from the arm   |   magenta ring: palm"]
    h = 34 * len(lines) + 16
    cv2.rectangle(img, (0, 0), (img.shape[1], h), (20, 20, 20), -1)
    for n, s in enumerate(lines):
        cv2.putText(img, s, (16, 34 + 34 * n), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.imwrite(path, img, [cv2.IMWRITE_JPEG_QUALITY, 88])


def depth_image(depth, mask, path):
    d = depth.astype(float)
    valid = d > 0
    lo, hi = np.percentile(d[valid], [2, 98]) if valid.any() else (0, 1)
    norm = np.clip((d - lo) / max(hi - lo, 1), 0, 1)
    img = cv2.applyColorMap((255 * (1 - norm)).astype(np.uint8), cv2.COLORMAP_TURBO)
    img[~valid] = 0
    cnts, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(img, cnts, -1, (255, 255, 255), 3, cv2.LINE_AA)
    cv2.rectangle(img, (0, 0), (img.shape[1], 50), (20, 20, 20), -1)
    cv2.putText(img, f"Gemini 336L aligned depth ({lo / 1000:.1f}-{hi / 1000:.1f} m)  |  white: person outline (BPU)",
                (16, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.imwrite(path, img, [cv2.IMWRITE_JPEG_QUALITY, 88])


def cloud_3d(cloud, kp3, caps, palm, T, st, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(10, 8), dpi=130)
    ax = fig.add_subplot(projection="3d")
    sub = cloud[::3]
    g = np.array([gap_of(p, caps) for p in sub])
    col = np.where(g < 0.10, "#dc2626", np.where(g < 0.20, "#f59e0b", "#16a34a"))
    ax.scatter(sub[:, 0], sub[:, 1], sub[:, 2], s=2, c=col, alpha=0.55, label="body cloud (BPU mask + depth)")
    for i, j in SKELETON:
        if kp3.get(i) is not None and kp3.get(j) is not None:
            ax.plot(*zip(kp3[i], kp3[j]), color="#111827", lw=2.5)
    pts = np.array([p for p in kp3.values() if p is not None])
    if len(pts):
        ax.scatter(pts[:, 0], pts[:, 1], pts[:, 2], s=25, c="#111827", label="pose keypoints (BPU)")
    for n, (_, a_, b_, r_) in enumerate(caps):
        ax.plot(*zip(a_, b_), color="#2563eb", lw=max(2, 120 * r_), alpha=0.85,
                label="AIRBOT P7 (from joint angles)" if n == 0 else None)
    if palm is not None:
        ax.scatter(*palm, s=90, facecolors="none", edgecolors="#d946ef", linewidths=2.5, label="palm")
    R, t = np.asarray(T)[:3, :3], np.asarray(T)[:3, 3]
    ax.scatter(*(-R.T @ t), marker="^", s=120, c="#6b7280", label="camera")
    ax.scatter(0, 0, 0, marker="s", s=80, c="#2563eb")
    allp = np.vstack([sub, pts if len(pts) else sub[:1], np.zeros((1, 3))])
    c0, span = allp.mean(axis=0), (allp.max(axis=0) - allp.min(axis=0)).max() / 2 + 0.05
    ax.set_xlim(c0[0] - span, c0[0] + span)
    ax.set_ylim(c0[1] - span, c0[1] + span)
    ax.set_zlim(max(c0[2] - span, -0.6), c0[2] + span)
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.set_zlabel("z (m)")
    ax.view_init(elev=22, azim=-60)
    ax.set_title(f"Patient body in the robot frame, computed on the RDK S100P\n{st['cloud_points']} points, "
                 f"closest body surface to the arm {st['closest_body_to_arm_mm']:.0f} mm", fontsize=11)
    ax.legend(loc="upper left", fontsize=8, markerscale=1)
    fig.tight_layout()
    fig.savefig(path)


if __name__ == "__main__":
    main()
