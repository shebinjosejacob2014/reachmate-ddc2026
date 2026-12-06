"""Person instance segmentation on the RDK S100 BPU (YOLO11n-seg, hbm_runtime).

Based on the official sample /app/pydev_demo/03_instance_segmentation_sample/02_ultralytics_yolo11_seg
(pre/post-processing reused). Returns full-frame boolean masks for COCO class 0 (person) only.

  seg = PersonSegmenter()                  # default model path below
  for box, score, mask in seg.segment(bgr):  # box xyxy px, mask (H, W) bool
      ...
  seg.last_ms -> {"pre": ms, "bpu": ms, "post": ms}
"""
from __future__ import annotations

import sys
import time
from typing import List, Tuple

import numpy as np

PYDEV = "/app/pydev_demo"
if PYDEV not in sys.path:
    sys.path.append(PYDEV)

MODEL_PATH = "/opt/hobot/model/s100/basic/yolo11n_seg_nashe_640x640_nv12.hbm"
PERSON = 0
SCORE_THRES = 0.4
NMS_THRES = 0.7
MASK_THRES = 0.5            # on the raw proto combination, as in the official sample

Detection = Tuple[np.ndarray, float, np.ndarray]     # box xyxy (px), score, mask (H, W) bool


class PersonSegmenter:
    def __init__(self, model_path: str = MODEL_PATH, score_thres: float = SCORE_THRES):
        import hbm_runtime
        self.model = hbm_runtime.HB_HBMRuntime(model_path)
        self.name = self.model.model_names[0]
        self.in_names = self.model.input_names[self.name]
        self.out_names = self.model.output_names[self.name]
        shp = self.model.input_shapes[self.name][self.in_names[0]]
        self.split_nv12 = len(self.in_names) == 2          # S100: separate Y and UV inputs
        self.H, self.W = (shp[1], shp[2]) if self.split_nv12 else (shp[2], shp[3])
        self.quants = self.model.output_quants[self.name]
        self.raw_thres = -np.log(1 / score_thres - 1)
        self.resize_type = 1                               # letterbox
        self.strides, self.anchors = [8, 16, 32], [80, 40, 20]
        self.w_static = np.arange(16, dtype=np.float32)[np.newaxis, np.newaxis, :]
        self.last_ms = {}

    def _pre(self, img):
        import utils.preprocess_utils as pre_utils
        r = pre_utils.resized_image(img, self.W, self.H, self.resize_type)
        y, uv = pre_utils.bgr_to_nv12_planes(r)
        if self.split_nv12:
            return {self.name: {self.in_names[0]: y, self.in_names[1]: uv}}
        nv12 = np.concatenate((y.reshape(-1), uv.reshape(-1))).reshape((1, self.H * 3 // 2, self.W, 1))
        return {self.name: {self.in_names[0]: nv12}}

    def _post(self, outputs, h: int, w: int) -> List[Detection]:
        import utils.postprocess_utils as post_utils
        fp = post_utils.dequantize_outputs(outputs, self.quants)
        protos = fp[self.out_names[9]][0]
        mh, mw = protos.shape[:2]
        B, S, I, M = [], [], [], []
        for i, (stride, anc) in enumerate(zip(self.strides, self.anchors)):
            cls_k, box_k, mc_k = self.out_names[3 * i], self.out_names[3 * i + 1], self.out_names[3 * i + 2]
            scores, ids, valid = post_utils.filter_classification(fp[cls_k], self.raw_thres)
            B.append(post_utils.decode_boxes(fp[box_k], valid, anc, stride, self.w_static))
            M.append(post_utils.filter_mces(fp[mc_k], valid))
            S.append(scores)
            I.append(ids)
        boxes, scores, ids, mces = np.concatenate(B), np.concatenate(S), np.concatenate(I), np.concatenate(M)
        person = ids == PERSON
        boxes, scores, ids, mces = boxes[person], scores[person], ids[person], mces[person]
        if len(scores) == 0:
            return []
        keep = post_utils.NMS(boxes, scores, ids, NMS_THRES)
        boxes, scores, mces = boxes[keep], scores[keep], mces[keep]
        masks = post_utils.decode_masks(mces, boxes, protos, self.W, self.H, mw, mh, mask_thresh=MASK_THRES)
        xyxy = post_utils.scale_coords_back(boxes.copy(), w, h, self.W, self.H, self.resize_type)
        crops = post_utils.resize_masks_to_boxes(masks, xyxy, w, h, do_morph=True)
        out = []
        for box, sc, crop in zip(xyxy, scores, crops):
            full = np.zeros((h, w), dtype=bool)
            x1, y1 = max(int(box[0]), 0), max(int(box[1]), 0)
            ch, cw = crop.shape[:2]
            full[y1:y1 + ch, x1:x1 + cw] = crop[:h - y1, :w - x1] > 0
            out.append((np.asarray(box, dtype=float), float(sc), full))
        return out

    def segment(self, bgr: np.ndarray) -> List[Detection]:
        h, w = bgr.shape[:2]
        t0 = time.perf_counter()
        inp = self._pre(bgr)
        t1 = time.perf_counter()
        out = self.model.run(inp)[self.name]
        t2 = time.perf_counter()
        dets = self._post(out, h, w)
        t3 = time.perf_counter()
        self.last_ms = {"pre": (t1 - t0) * 1e3, "bpu": (t2 - t1) * 1e3, "post": (t3 - t2) * 1e3}
        return dets

    @staticmethod
    def main_person(dets: List[Detection]):
        """Largest mask (the seated patient is the biggest person in view)."""
        return max(dets, key=lambda d: int(d[2].sum())) if dets else None
