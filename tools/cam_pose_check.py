#!/usr/bin/env python3
"""Camera + pose check on the RDK (read-only, no arm): Orbbec colour/depth, YOLO11-pose on the BPU.

  python tools/cam_pose_check.py --frames 30
Saves logs/cam_check/annotated.jpg (skeleton + wrist depth) and depth.png; prints timing per stage.
"""
import argparse
import os
import sys
import time

import cv2
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
from pose import L_WRIST, R_WRIST, SKELETON, PoseEstimator  # noqa: E402

S100_POSE_MODEL = "/opt/hobot/model/s100/basic/yolo11n_pose_nashe_640x640_nv12.hbm"
OUT = os.path.join(ROOT, "logs", "cam_check")
KPT_CONF = 0.5


def to_bgr(frame):
    from pyorbbecsdk import OBFormat

    w, h, fmt = frame.get_width(), frame.get_height(), frame.get_format()
    data = np.asanyarray(frame.get_data())
    if fmt == OBFormat.MJPG:
        return cv2.imdecode(data, cv2.IMREAD_COLOR)
    if fmt == OBFormat.RGB:
        return cv2.cvtColor(data.reshape(h, w, 3), cv2.COLOR_RGB2BGR)
    if fmt == OBFormat.BGR:
        return data.reshape(h, w, 3)
    if fmt == OBFormat.YUYV:
        return cv2.cvtColor(data.reshape(h, w, 2), cv2.COLOR_YUV2BGR_YUYV)
    raise RuntimeError(f"colour format {fmt} not handled")


def main() -> None:
    from pyorbbecsdk import Config, OBSensorType, Pipeline

    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=30)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    pe = PoseEstimator({"pose": {"model_path": S100_POSE_MODEL, "score_thres": 0.4, "nms_thres": 0.7}})
    pipe, cfg = Pipeline(), Config()
    for sensor in (OBSensorType.DEPTH_SENSOR, OBSensorType.COLOR_SENSOR):
        prof = pipe.get_stream_profile_list(sensor).get_default_video_stream_profile()
        print(f"{sensor}: {prof.get_width()}x{prof.get_height()} {prof.get_format()} {prof.get_fps()} fps")
        cfg.enable_stream(prof)
    pipe.start(cfg)
    stats, people, bgr, dmm = [], [], None, None
    try:
        t_start, n = time.perf_counter(), 0
        while n < a.frames:
            fs = pipe.wait_for_frames(1000)
            if fs is None or fs.get_color_frame() is None:
                continue
            t0 = time.perf_counter()
            bgr = to_bgr(fs.get_color_frame())
            t1 = time.perf_counter()
            people = pe.detect(bgr, t1)
            stats.append({"decode": (t1 - t0) * 1e3, **pe.last_ms})
            d = fs.get_depth_frame()
            if d is not None:
                dmm = np.frombuffer(d.get_data(), dtype=np.uint16).reshape(d.get_height(), d.get_width())
                dmm = dmm.astype(np.float32) * d.get_depth_scale()
            n += 1
        fps = n / (time.perf_counter() - t_start)
    finally:
        pipe.stop()
    keys = stats[0].keys()
    print(f"{n} frames, {fps:.1f} fps end to end; median ms: "
          + ", ".join(f"{k} {np.median([s[k] for s in stats[3:]]):.1f}" for k in keys))
    main = PoseEstimator.main_person(people)
    print(f"people in last frame: {len(people)}" + (f", main person score {main.score:.2f}, confident keypoints "
          f"{int((main.conf >= KPT_CONF).sum())}/17" if main else ""))
    if main is not None:
        for i, j in SKELETON:
            if main.conf[i] >= KPT_CONF and main.conf[j] >= KPT_CONF:
                cv2.line(bgr, tuple(map(int, main.kpts[i])), tuple(map(int, main.kpts[j])), (0, 255, 0), 3)
        for k, name in ((L_WRIST, "L wrist"), (R_WRIST, "R wrist")):
            if main.conf[k] >= KPT_CONF:
                x, y = map(int, main.kpts[k])
                txt = name
                if dmm is not None:     # depth not aligned to colour yet: rough lookup by scaling only
                    dx, dy = int(x * dmm.shape[1] / bgr.shape[1]), int(y * dmm.shape[0] / bgr.shape[0])
                    patch = dmm[max(0, dy - 3):dy + 4, max(0, dx - 3):dx + 4]
                    if (patch > 0).any():
                        txt += f" ~{np.median(patch[patch > 0]):.0f} mm (unaligned)"
                cv2.circle(bgr, (x, y), 10, (0, 0, 255), 3)
                cv2.putText(bgr, txt, (x + 12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                print(f"{name}: px ({x}, {y}) conf {main.conf[k]:.2f} {txt}")
    cv2.imwrite(os.path.join(OUT, "annotated.jpg"), bgr)
    if dmm is not None:
        vis = cv2.applyColorMap(255 - np.clip(dmm / 2500 * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_JET)
        vis[dmm == 0] = 0
        cv2.imwrite(os.path.join(OUT, "depth.png"), vis)
    print("saved", OUT)


if __name__ == "__main__":
    main()
