#!/usr/bin/env python3
"""Check pose.py against D-Robotics' official S100 YOLO11-pose sample (run on the RDK S100P).

  python tools/verify_pose_official.py
Runs the official sample class (/app/pydev_demo/04_pose_sample/01_ultralytics_yolo11_pose) and our PoseEstimator on
the official test image and on a camera frame, and prints the largest keypoint difference. The official sample
passes its score threshold as the NMS IoU threshold (code), while its docs give NMS IoU 0.7; both variants are
counted. Reference found with the RDK Docs MCP: rdk_s_doc/Algorithm_Application/Python_Sample/Ultralytics_YOLO11_Pose
"""
import argparse, os, sys
import cv2, numpy as np, yaml
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OFF = "/app/pydev_demo/04_pose_sample/01_ultralytics_yolo11_pose"
sys.path[:0] = [OFF, "/app/pydev_demo"]
os.chdir(OFF)
from ultralytics_yolo11_pose import YoloV11_Pose
sys.path.insert(0, REPO)
from reachmate.perception.pose import PoseEstimator
cfg = yaml.safe_load(open(os.path.join(REPO, "config.yaml")))
MODEL = cfg["pose"]["model_path"]
ours = PoseEstimator(cfg)
def official(score, nms=None):
    o = YoloV11_Pose(argparse.Namespace(model_path=MODEL, score_thres=score, nms_thres=0.7, kpt_conf_thres=0.5))
    if nms is not None: o.nms_thresh = nms
    return o
def run_off(o, img):
    h, w = img.shape[:2]
    ids, s, b, k, ks = o.post_process(o.forward(o.pre_process(img)), h, w)
    return s, k
imgs = {"official bus.jpg": "/app/res/assets/bus.jpg",
        "our camera frame (docs/images)": os.path.join(REPO, "docs", "images", "perception_rdk.jpg")}
for name, path in imgs.items():
    img = cv2.imread(path)
    if img is None: print(name, "missing"); continue
    people = ours.detect(img)
    s_off, k_off = run_off(official(cfg["pose"]["score_thres"], nms=cfg["pose"]["nms_thres"]), img)
    s_def, _ = run_off(official(0.25), img)                  # sample exactly as shipped (NMS IoU = 0.25)
    s_doc, _ = run_off(official(0.25, nms=0.7), img)         # sample as documented (NMS IoU 0.7)
    diffs = []
    for p in people:
        j = int(np.argmin([np.abs(k.reshape(17, 2) - p.kpts).mean() for k in k_off])) if len(k_off) else None
        if j is not None: diffs.append(float(np.abs(k_off[j].reshape(17, 2) - p.kpts).max()))
    print(f"{name}: ours {len(people)} people, official same thresholds {len(s_off)}; "
          f"max keypoint diff {(max(diffs) if diffs else -1):.3f} px | "
          f"sample as shipped {len(s_def)} vs as documented {len(s_doc)} detections")
