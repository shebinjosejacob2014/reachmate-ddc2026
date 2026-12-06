"""YOLO11-pose on the RDK X5 / S100 BPU (hbm_runtime), based on the official sample
/app/pydev_demo/04_pose_sample/01_ultralytics_yolo11_pose (pre/post-processing reused).

Returns the main person's COCO-17 keypoints in image pixels + confidences.
"""
from __future__ import annotations

import sys
import time
from dataclasses import dataclass
from typing import Optional

import numpy as np

PYDEV = "/app/pydev_demo"
if PYDEV not in sys.path:
    sys.path.append(PYDEV)
import hbm_runtime  # noqa: E402
import utils.postprocess_utils as post_utils  # noqa: E402
import utils.preprocess_utils as pre_utils  # noqa: E402

# COCO-17 keypoint indices
NOSE, L_EYE, R_EYE, L_EAR, R_EAR = 0, 1, 2, 3, 4
L_SHOULDER, R_SHOULDER, L_ELBOW, R_ELBOW, L_WRIST, R_WRIST = 5, 6, 7, 8, 9, 10
L_HIP, R_HIP, L_KNEE, R_KNEE, L_ANKLE, R_ANKLE = 11, 12, 13, 14, 15, 16
SKELETON = [(5, 6), (5, 7), (7, 9), (6, 8), (8, 10), (5, 11), (6, 12), (11, 12),
            (11, 13), (13, 15), (12, 14), (14, 16), (0, 5), (0, 6)]


@dataclass
class Person:
    box: np.ndarray          # x1, y1, x2, y2 (px)
    score: float
    kpts: np.ndarray         # (17, 2) px
    conf: np.ndarray         # (17,)
    t: float                 # capture time of the source frame (monotonic)

    def kp(self, i: int, min_conf: float) -> Optional[np.ndarray]:
        return self.kpts[i] if self.conf[i] >= min_conf else None


class PoseEstimator:
    def __init__(self, cfg: dict):
        p = cfg["pose"]
        self.model = hbm_runtime.HB_HBMRuntime(p["model_path"])
        self.name = self.model.model_names[0]
        self.in_names = self.model.input_names[self.name]
        self.out_names = self.model.output_names[self.name]
        shp = self.model.input_shapes[self.name][self.in_names[0]]
        # X5 (bayes-e): one NV12 input (1, 1, H*3/2, W) -> H, W at [2], [3].
        # S100 (nash-e): separate Y (1, H, W, 1) and UV (1, H/2, W/2, 2) inputs -> H, W at [1], [2].
        self.split_nv12 = len(self.in_names) == 2
        self.H, self.W = (shp[1], shp[2]) if self.split_nv12 else (shp[2], shp[3])
        self.quants = self.model.output_quants[self.name]
        self.score_thres = p.get("score_thres", 0.4)
        self.raw_thres = -np.log(1 / self.score_thres - 1)
        self.nms_thres = p.get("nms_thres", 0.7)
        self.resize_type = 1                     # letterbox, as in the sample
        self.strides, self.anchors = [8, 16, 32], [80, 40, 20]
        self.w_static = np.arange(16, dtype=np.float32)[np.newaxis, np.newaxis, :]
        self.last_ms = {}

    def _pre(self, img):
        r = pre_utils.resized_image(img, self.W, self.H, self.resize_type)
        y, uv = pre_utils.bgr_to_nv12_planes(r)
        if self.split_nv12:
            return {self.name: {self.in_names[0]: y, self.in_names[1]: uv}}
        nv12 = np.concatenate((y.reshape(-1), uv.reshape(-1))).reshape((1, self.H * 3 // 2, self.W, 1))
        return {self.name: {self.in_names[0]: nv12}}

    def _post(self, outputs, h, w):
        fp = post_utils.dequantize_outputs(outputs, self.quants)
        B, S, I, K, KS = [], [], [], [], []
        for i, (stride, anc) in enumerate(zip(self.strides, self.anchors)):
            cls_k, box_k, kpt_k = self.out_names[3 * i], self.out_names[3 * i + 1], self.out_names[3 * i + 2]
            scores, ids, valid = post_utils.filter_classification(fp[cls_k], self.raw_thres)
            B.append(post_utils.decode_boxes(fp[box_k], valid, anc, stride, self.w_static))
            kxy, ks = post_utils.decode_kpts(fp[kpt_k], valid, anc, stride)
            S.append(scores); I.append(ids); K.append(kxy); KS.append(ks)
        boxes, scores, ids = np.concatenate(B), np.concatenate(S), np.concatenate(I)
        kxy, ks = np.concatenate(K), np.concatenate(KS)
        if len(scores) == 0:
            return [], [], [], []
        keep = post_utils.NMS(boxes, scores, ids, self.nms_thres)
        xyxy = post_utils.scale_coords_back(boxes[keep], w, h, self.W, self.H, self.resize_type)
        kxy, ks = post_utils.scale_keypoints_to_original_image(kxy[keep], ks[keep], xyxy, w, h,
                                                               self.W, self.H, self.resize_type)
        return xyxy, scores[keep], kxy, ks

    def detect(self, img: np.ndarray, t: float = 0.0) -> list:
        h, w = img.shape[:2]
        t0 = time.perf_counter()
        inp = self._pre(img)
        t1 = time.perf_counter()
        out = self.model.run(inp)[self.name]
        t2 = time.perf_counter()
        boxes, scores, kxy, ks = self._post(out, h, w)
        t3 = time.perf_counter()
        self.last_ms = {"pre": (t1 - t0) * 1e3, "bpu": (t2 - t1) * 1e3, "post": (t3 - t2) * 1e3}
        ks = np.asarray(ks)
        if ks.size and ks.max() > 1.0 or (ks.size and ks.min() < 0.0):   # logits -> probability
            ks = 1 / (1 + np.exp(-ks))
        return [Person(np.asarray(b), float(s), np.asarray(k).reshape(17, 2), np.asarray(c).reshape(17), t)
                for b, s, k, c in zip(boxes, scores, kxy, ks)]

    @staticmethod
    def main_person(people: list) -> Optional[Person]:
        """Largest box = the seated patient closest to the camera."""
        if not people:
            return None
        return max(people, key=lambda p: (p.box[2] - p.box[0]) * (p.box[3] - p.box[1]))
