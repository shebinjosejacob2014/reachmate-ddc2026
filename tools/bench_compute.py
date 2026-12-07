#!/usr/bin/env python3
"""Measure where the compute goes on the RDK S100P (read-only: camera + models, never the arm).

  python tools/bench_compute.py [--frames 150]
Reports: camera fps, pose model pre/BPU/post ms, 3D-keypoint lift, IK solve ms (1 core),
3D target search serial vs all cores, CPU load. Output also saved to logs/bench_compute.json.
"""
import argparse
import json
import os
import sys
import time

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]


def pct(a, q):
    return round(float(np.percentile(a, q)), 2)


def bench_pose(n):
    from reachmate.perception.camera_stream import CameraStream
    from p7_first_motion import load_p7_cfg  # noqa: F401  (config path side effects)
    from reachmate.perception.pose import PoseEstimator
    import yaml
    cfg = yaml.safe_load(open(os.path.join(ROOT, "config.yaml")))
    pe = PoseEstimator(cfg)
    stages = {"total": []}
    with CameraStream() as cs:
        time.sleep(1.0)
        t_first, got, last_t = time.monotonic(), 0, None
        while got < n:
            f = cs.latest()
            if f is None or f.t == last_t:
                time.sleep(0.002)
                continue
            last_t = f.t
            t0 = time.perf_counter()
            pe.detect(f.bgr, f.t)
            stages["total"].append(1000 * (time.perf_counter() - t0))
            for k, v in getattr(pe, "last_ms", {}).items():
                stages.setdefault(k, []).append(v)
            got += 1
        cam_fps = got / (time.monotonic() - t_first)
    return {"camera_fps_processed": round(cam_fps, 1),
            **{f"pose_{k}_ms_p50": pct(v, 50) for k, v in stages.items()},
            **{f"pose_{k}_ms_p95": pct(v, 95) for k, v in stages.items()}}


def bench_ik(n=40):
    from reachmate.coach import hand_init
    from p7_first_motion import load_p7_cfg
    from reachmate.motion.p7_ik import gripper_axis, solve
    from reachmate.motion.p7_kinematics import fk_points
    from p7_servo_test import limits
    p7 = load_p7_cfg()
    lim = limits(p7)
    ranges = hand_init.flipped_ranges(lim.safe_range_deg)
    center = [float(v) for v in p7["reach_targets"]["center"]]
    tip, ax = fk_points(center)["fingertips"], gripper_axis(center)
    rng = np.random.default_rng(0)
    ts = []
    for _ in range(n):
        tgt = tip + rng.uniform(-0.08, 0.08, 3)
        t0 = time.perf_counter()
        solve(tgt - 0.028 * ax, ax, ranges, [center], ref=center, reg=3e-4)
        ts.append(1000 * (time.perf_counter() - t0))
    return {"ik_solve_ms_p50": pct(ts, 50), "ik_solve_ms_p95": pct(ts, 95)}


def bench_search(n_cands: int = 60):
    """Same per-candidate checks as the session search, on a fixed subset: 1 core vs all cores."""
    from reachmate.coach import hand_init
    from p7_first_motion import load_p7_cfg
    from p7_servo_test import limits
    from reachmate.perception.reach_hand import Body3D
    from sim_session import Patient
    p7 = load_p7_cfg()
    lim = limits(p7)
    seeds = [[float(v) for v in q] for q in p7["reach_targets"].values()]
    ranges = hand_init.flipped_ranges(lim.safe_range_deg)
    pts = Patient(0.90).frame()
    S = pts["l_sho"]
    H = S + 0.48 * np.array([0.05, -0.99, 0.10])
    ctx = hand_init._Ctx(pts["l_sho"], pts["r_sho"], Body3D(points=pts), seeds, ranges, lim)
    cands = [c for c in hand_init._shell_candidates(S, H)
             if float(np.linalg.norm(c[3][:2])) <= hand_init.WORKSPACE_MAX_M]
    sub = [cands[i] for i in np.linspace(0, len(cands) - 1, min(n_cands, len(cands))).astype(int)]
    hand_init._CTX = ctx
    t0 = time.perf_counter()
    for c in sub:
        hand_init._try_group([c])
    serial = time.perf_counter() - t0
    import multiprocessing as mp
    t0 = time.perf_counter()
    with mp.get_context("fork").Pool(os.cpu_count() or 1) as pool:
        pool.map(hand_init._try_group, [[c] for c in sub], chunksize=1)
    par = time.perf_counter() - t0
    return {"search_candidates": len(sub), "search_serial_1core_s": round(serial, 1),
            "search_parallel_all_cores_s": round(par, 1), "search_speedup_x": round(serial / par, 2),
            "search_ms_per_candidate_1core": round(1000 * serial / len(sub), 0), "cpu_cores": os.cpu_count()}


def bench_pipeline(seconds: float = 20.0):
    """Full perception load: camera + pose (BPU) + segmentation (BPU) + body cloud (CPU) concurrently,
    while sampling CPU % / BPU % / temperature with rdk_load."""
    import threading
    import yaml
    from reachmate.perception import calib_check
    from reachmate.perception import body_cloud
    from reachmate.perception.camera_stream import CameraStream
    from reachmate.perception.person_seg import PersonSegmenter
    from reachmate.perception.pose import PoseEstimator
    from reachmate.live.rdk_load import RdkLoadThread
    cfg = yaml.safe_load(open(os.path.join(ROOT, "config.yaml")))
    T, _ = calib_check.load(os.path.join(ROOT, "calib", "T_cam_base.json"))
    pe, seg = PoseEstimator(cfg), PersonSegmenter()
    counts = {"pose": 0, "seg": 0}
    cloud_ms = []
    stop = threading.Event()
    with CameraStream() as cs, RdkLoadThread(period_s=1.0) as load:
        time.sleep(1.0)

        def pose_loop():
            last = None
            while not stop.is_set():
                f = cs.latest()
                if f is None or f.seq == last:
                    time.sleep(0.002)
                    continue
                last = f.seq
                pe.detect(f.bgr, f.t)
                counts["pose"] += 1

        def seg_loop():
            last = None
            while not stop.is_set():
                f = cs.latest()
                if f is None or f.seq == last:
                    time.sleep(0.002)
                    continue
                last = f.seq
                dets = seg.segment(f.bgr)
                counts["seg"] += 1
                m = PersonSegmenter.main_person(dets)
                if m is not None:
                    t0 = time.perf_counter()
                    body_cloud.body_points(m[2], f.depth_mm, cs.k, T)
                    cloud_ms.append(1000 * (time.perf_counter() - t0))
        th = [threading.Thread(target=pose_loop, daemon=True), threading.Thread(target=seg_loop, daemon=True)]
        t_start = time.monotonic()
        for t in th:
            t.start()
        time.sleep(seconds)
        stop.set()
        for t in th:
            t.join(timeout=2.0)
        dur = time.monotonic() - t_start
        hist = [h for h in load.history if h.get("cpu_pct_total") is not None][1:]
    def mean(key):
        v = [h[key] for h in hist if h.get(key) is not None]
        return round(float(np.mean(v)), 1) if v else None
    return {"pipeline_s": round(dur, 1), "pipeline_pose_fps": round(counts["pose"] / dur, 1),
            "pipeline_seg_fps": round(counts["seg"] / dur, 1),
            "pipeline_cloud_ms_p50": pct(cloud_ms, 50) if cloud_ms else None,
            "pipeline_cpu_pct_mean": mean("cpu_pct_total"), "pipeline_bpu_pct_mean": mean("bpu_pct"),
            "pipeline_bpu_pct_max": max((h["bpu_pct"] for h in hist if h.get("bpu_pct") is not None), default=None),
            "pipeline_temp_c_max": max((h["temp_c_max"] for h in hist if h.get("temp_c_max") is not None),
                                       default=None)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=150)
    a = ap.parse_args()
    res = {}
    res.update(bench_pose(a.frames))
    res.update(bench_ik())
    res.update(bench_search())
    res.update(bench_pipeline())
    print(json.dumps(res, indent=1))
    os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)
    json.dump(res, open(os.path.join(ROOT, "logs", "bench_compute.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
