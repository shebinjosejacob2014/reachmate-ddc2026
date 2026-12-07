"""BPU body monitor (MONITOR ONLY - never gates motion): person segmentation on the BPU + aligned depth ->
3D body point cloud in the robot frame, at MONITOR_HZ, in its own thread.

Per cycle it records:
  true_gap_mm   closest distance from the arm (capsules at the measured joints) to the real body surface
                (arm self-points removed; during approach the training hand region can be excluded)
  palm_cloud    palm centre from the depth pixels beyond the wrist (many pixels -> less jitter than one keypoint)
  seg_ms / cloud_ms timings, n_pts
Gating motion on this needs shadow data first (see the plan in the session notes).
"""
from __future__ import annotations

import threading
import time
from typing import Callable, List, Optional, Sequence, Tuple

import numpy as np

MONITOR_HZ = 10.0
HIST_S = 12.0
HAND_EXCLUDE_M = 0.10          # during approach: ignore cloud points this close to the target palm


class BodyMonitor:
    def __init__(self, cs, watcher, T, get_q: Optional[Callable[[], Optional[Sequence[float]]]] = None,
                 side: str = "l", log=None, on_update: Optional[Callable[[dict], None]] = None):
        self.cs, self.w, self.T, self.side, self.log = cs, watcher, np.asarray(T), side, log
        self.get_q = get_q
        self.on_update = on_update
        self._last_cb = 0.0
        self.exclude_hand = False
        self.lock = threading.Lock()
        self.latest: dict = {}
        self.hist: List[Tuple[float, dict]] = []
        self.stop_evt = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.seg = None
        self.error: Optional[str] = None

    def __enter__(self):
        try:
            from reachmate.perception.person_seg import PersonSegmenter
            self.seg = PersonSegmenter()
            self.thread.start()
        except Exception as e:  # noqa: BLE001 - the monitor is optional: the session runs without it
            self.error = f"body monitor not started: {e}"
            if self.log:
                self.log.warning(self.error)
        return self

    def __exit__(self, *exc):
        self.stop_evt.set()
        if self.thread.is_alive():
            self.thread.join(timeout=2.0)

    def snapshot(self) -> dict:
        with self.lock:
            return dict(self.latest)

    def min_gap_since(self, t0: float) -> Optional[float]:
        """Smallest true body gap (mm) seen since t0 (monotonic), None if none measured."""
        g = [h["true_gap_mm"] for t, h in self.history() if t >= t0 and h.get("true_gap_mm") is not None]
        return min(g) if g else None

    def history(self) -> List[Tuple[float, dict]]:
        with self.lock:
            return list(self.hist)

    def _cycle(self, f) -> dict:
        from reachmate.perception import body_cloud as bc
        from reachmate.motion.p7_kinematics import capsules
        t0 = time.perf_counter()
        dets = self.seg.segment(f.bgr)
        t1 = time.perf_counter()
        out = {"t": f.t, "seg_ms": 1000 * (t1 - t0), "persons": len(dets)}
        main = self.seg.main_person(dets) if dets else None
        if main is None:
            return out
        mask = main[2]
        cloud = bc.body_points(mask, f.depth_mm, self.cs.k, self.T)
        q = self.get_q() if self.get_q else None
        caps = capsules(list(q)) if q is not None else None
        if caps is not None:
            cloud = bc.exclude_arm(cloud, caps)
        b = self.w.body()
        wk, ek = f"{self.side}_wrist", f"{self.side}_elbow"
        palm = None
        if b is not None and wk in b.points and ek in b.points and len(cloud):
            palm = bc.palm_from_cloud(cloud, b.points[wk], b.points[ek])
        if caps is not None and len(cloud):
            excl = (np.asarray(palm), HAND_EXCLUDE_M) if (self.exclude_hand and palm is not None) else None
            gap, link, _ = bc.min_gap(caps, cloud, exclude_sphere=excl)
            ok = gap is not None and np.isfinite(gap)
            out.update({"true_gap_mm": 1000 * float(gap) if ok else None, "gap_link": link if ok else None})
        out.update({"cloud_ms": 1000 * (time.perf_counter() - t1), "n_pts": int(len(cloud)),
                    "palm_cloud": None if palm is None else [float(v) for v in palm]})
        return out

    def _run(self) -> None:
        last_t = None
        while not self.stop_evt.is_set():
            t_start = time.monotonic()
            try:
                f = self.cs.latest()
                if f is not None and f.t != last_t and self.cs.k is not None:
                    last_t = f.t
                    out = self._cycle(f)
                    with self.lock:
                        self.latest = out
                        self.hist.append((out["t"], out))
                        self.hist = [h for h in self.hist if h[0] >= out["t"] - HIST_S]
                    if self.on_update and time.monotonic() - self._last_cb >= 0.5:
                        self._last_cb = time.monotonic()
                        self.on_update(out)
            except Exception as e:  # noqa: BLE001 - monitor must never disturb the session
                self.error = str(e)
            time.sleep(max(0.0, 1.0 / MONITOR_HZ - (time.monotonic() - t_start)))
