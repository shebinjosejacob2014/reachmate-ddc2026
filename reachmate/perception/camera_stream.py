"""One always-open camera with a background reader that drains every frame and recovers on its own.

Why: the Gemini 336L resets itself (USB disconnect/reconnect) when a pipeline is left unread for a while or is
opened/closed repeatedly; it streams cleanly when read continuously. So: open once, read in a thread forever,
reopen automatically when frames stop for STALL_S. Users take the latest frame or wait for fresh ones.

  with CameraStream() as cs:
      fr = cs.latest()                 # Frame or None (bgr, depth_mm, t, seq)
      frs = cs.collect(12, timeout_s=3) # 12 consecutive fresh frames (e.g. median depth while still)
      cs.age()                          # seconds since the last frame
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Callable, List, Optional

import numpy as np

STALL_S = 1.0          # no frame this long -> reopen
REOPEN_WAIT_S = 2.0    # wait after a failed/closed pipeline before reopening (USB re-enumeration)
READ_TIMEOUT_MS = 200


@dataclass(frozen=True)
class Frame:
    bgr: np.ndarray
    depth_mm: np.ndarray
    t: float
    seq: int


class CameraStream:
    def __init__(self, factory: Optional[Callable] = None, log=None):
        if factory is None:
            from reachmate.perception.camera3d import Camera3D
            factory = Camera3D
        self.factory = factory
        self.log = log
        self.cam = None
        self.k = None
        self.lock = threading.Condition()
        self.frame: Optional[Frame] = None
        self.seq = 0
        self.reopens = 0
        self.error: Optional[str] = None
        self.stop_evt = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def __enter__(self):
        self._open()
        self.thread.start()
        if self.wait_first(timeout_s=10.0) is None:
            raise RuntimeError(f"camera: no frame within 10 s ({self.error})")
        return self

    def __exit__(self, *exc):
        self.stop_evt.set()
        self.thread.join(timeout=3.0)
        self._close()

    # ---------- readers ----------
    def latest(self) -> Optional[Frame]:
        with self.lock:
            return self.frame

    def age(self) -> float:
        with self.lock:
            return float("inf") if self.frame is None else time.monotonic() - self.frame.t

    def wait_first(self, timeout_s: float) -> Optional[Frame]:
        t_end = time.monotonic() + timeout_s
        with self.lock:
            while self.frame is None and time.monotonic() < t_end:
                self.lock.wait(timeout=0.1)
            return self.frame

    def next_frame(self, after_seq: int, timeout_s: float) -> Optional[Frame]:
        """The first frame with seq > after_seq, or None on timeout."""
        t_end = time.monotonic() + timeout_s
        with self.lock:
            while (self.frame is None or self.frame.seq <= after_seq) and time.monotonic() < t_end:
                self.lock.wait(timeout=0.1)
            return self.frame if self.frame is not None and self.frame.seq > after_seq else None

    def collect(self, n: int, timeout_s: float) -> List[Frame]:
        """n consecutive frames newer than now (fewer if the timeout hits)."""
        out: List[Frame] = []
        t_end = time.monotonic() + timeout_s
        with self.lock:
            last = self.seq
            while len(out) < n and time.monotonic() < t_end:
                self.lock.wait(timeout=0.1)
                if self.seq != last and self.frame is not None:
                    out.append(self.frame)
                    last = self.seq
        return out

    # ---------- thread ----------
    def _open(self) -> bool:
        try:
            self.cam = self.factory()
            self.k = self.cam.k
            return True
        except Exception as e:  # noqa: BLE001 - camera absent / resetting: retry later
            self.cam, self.error = None, f"open failed: {e}"
            return False

    def _close(self) -> None:
        if self.cam is not None:
            try:
                self.cam.stop()
            except Exception:  # noqa: BLE001 - device may already be gone
                pass
            self.cam = None

    def _reopen(self, why: str) -> None:
        self.error = why
        if self.log:
            self.log.warning("camera: %s -> reopening", why)
        self._close()
        while not self.stop_evt.is_set():
            time.sleep(REOPEN_WAIT_S)
            if self._open():
                self.reopens += 1
                if self.log:
                    self.log.warning("camera: reopened (%d so far)", self.reopens)
                return

    def _run(self) -> None:
        t_last = time.monotonic()
        while not self.stop_evt.is_set():
            if self.cam is None:
                self._reopen("not open")
                t_last = time.monotonic()
                continue
            try:
                fr = self.cam.read(READ_TIMEOUT_MS)
            except Exception as e:  # noqa: BLE001
                self._reopen(f"read raised: {e}")
                t_last = time.monotonic()
                continue
            now = time.monotonic()
            if fr is None:
                if now - t_last > STALL_S:
                    self._reopen(f"no frame for {now - t_last:.1f} s")
                    t_last = time.monotonic()
                continue
            t_last = now
            with self.lock:
                self.seq += 1
                self.frame = Frame(bgr=fr[0], depth_mm=fr[1], t=now, seq=self.seq)
                self.lock.notify_all()
