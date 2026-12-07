"""CameraStream: continuous reading, collect, automatic reopen on stall/exception (fake camera)."""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.perception import camera_stream  # noqa: E402
from reachmate.perception.camera_stream import CameraStream  # noqa: E402

camera_stream.REOPEN_WAIT_S = 0.05
camera_stream.STALL_S = 0.2


class FakeCam:
    opened = 0

    def __init__(self, fail_after=None, raise_after=None):
        FakeCam.opened += 1
        self.k = "K"
        self.n = 0
        self.fail_after, self.raise_after = fail_after, raise_after

    def read(self, timeout_ms):
        self.n += 1
        if self.raise_after is not None and self.n > self.raise_after:
            raise RuntimeError("usb gone")
        if self.fail_after is not None and self.n > self.fail_after:
            time.sleep(timeout_ms / 1000)
            return None
        time.sleep(0.005)
        return np.zeros((2, 2, 3)), np.ones((2, 2))

    def stop(self):
        pass


def test_streams_and_collects():
    FakeCam.opened = 0
    with CameraStream(factory=FakeCam) as cs:
        frs = cs.collect(10, timeout_s=2)
        assert len(frs) == 10
        assert [f.seq for f in frs] == list(range(frs[0].seq, frs[0].seq + 10))
        assert cs.age() < 0.5 and cs.k == "K"


def test_reopens_after_stall():
    FakeCam.opened = 0
    first = [True]

    def factory():
        if first[0]:
            first[0] = False
            return FakeCam(fail_after=5)
        return FakeCam()

    with CameraStream(factory=factory) as cs:
        time.sleep(1.0)
        assert cs.reopens >= 1
        assert len(cs.collect(5, timeout_s=2)) == 5


def test_reopens_after_exception_and_failed_open():
    calls = {"n": 0}

    def factory():
        calls["n"] += 1
        if calls["n"] == 1:
            return FakeCam(raise_after=3)
        if calls["n"] == 2:
            raise RuntimeError("No device found")
        return FakeCam()

    with CameraStream(factory=factory) as cs:
        time.sleep(1.0)
        assert calls["n"] >= 3
        assert len(cs.collect(5, timeout_s=2)) == 5


def test_next_frame_returns_newer():
    with CameraStream(factory=FakeCam) as cs:
        f1 = cs.next_frame(0, 1.0)
        f2 = cs.next_frame(f1.seq, 1.0)
        assert f2 is not None and f2.seq > f1.seq
