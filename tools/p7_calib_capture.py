#!/usr/bin/env python3
"""Capture depth + colour + tag at the reach targets for camera-to-arm calibration. NOBODY near the arm.

  python tools/p7_calib_capture.py          # dry run: path checks only
  python tools/p7_calib_capture.py --yes    # streamed moves (8 deg/s) center -> left -> right -> low -> center,
                                            #   capture at each pose into logs/calib2/<pose>.npz
The camera is opened once and read continuously (camera_stream) so it never sits unread during motion.
At each pose: settle 1.5 s, 12 fresh frames, median depth; rejected if the arm moved > 0.05 deg meanwhile.
"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7_first_motion import (estop, load_p7_cfg, log, preflight, read_state, record_stop,  # noqa: E402
                             require_not_moved, to_idle)
from reachmate.motion.p7_kinematics import tool_point  # noqa: E402
from reachmate.motion.p7_motion_plan import path_problem  # noqa: E402
from p7_random_motion import approach_limits, runtime_limits, segment_limits  # noqa: E402
from p7_servo_test import limits, make_guard  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logs", "calib2")
POSES = ("center", "left", "right", "low", "center")
VMAX, AMAX = 8.0, 20.0
N_FRAMES = 12
MOVED_TOL_DEG = 0.05


def tag_corners(bgr):
    import cv2

    det = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50),
                                  cv2.aruco.DetectorParameters())
    corners, ids, _ = det.detectMarkers(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY))
    if ids is None or 0 not in ids.flatten():
        return np.zeros((4, 2))
    return corners[list(ids.flatten()).index(0)][0]


def median_depth(frames):
    d = np.stack([f.depth_mm for f in frames]).astype(np.float32)
    valid = d > 0
    med = np.nanmedian(np.where(valid, d, np.nan), axis=0)
    return np.where(valid.sum(0) >= len(frames) // 2, np.nan_to_num(med), 0).astype(np.float32)


def plan(deg0, p7, lim):
    out, prev = [], deg0
    names = [f"{p}{i}" if p == "center" else p for i, p in enumerate(POSES)]
    for name, p in zip(names, POSES):
        q = [float(v) for v in p7["reach_targets"][p]]
        why = path_problem(prev, q, approach_limits(prev, lim, q))
        if why:
            raise SystemExit(f"{name} rejected: {why}")
        out.append((name, q))
        prev = q
    return out


def capture(cs, s, name, k):
    time.sleep(1.5)
    q0 = s.status().q_meas
    frames = cs.collect(N_FRAMES, timeout_s=3.0)
    q1 = s.status().q_meas
    if len(frames) < N_FRAMES:
        log.error("%s: only %d fresh frames (camera reopens %d)", name, len(frames), cs.reopens)
        return False
    moved = max(abs(a - b) for a, b in zip(q0, q1))
    if moved > MOVED_TOL_DEG:
        log.error("%s: arm moved %.3f deg during capture", name, moved)
        return False
    bgr = frames[-1].bgr
    tag = tag_corners(bgr)
    np.savez(os.path.join(OUT, f"{name}.npz"), bgr=bgr, depth_mm=median_depth(frames),
             K=np.array([k.fx, k.fy, k.cx, k.cy]), deg=np.array(q1), tool_xyz=tool_point(q1), tag=tag)
    log.info("%s captured (arm moved %.3f deg, tag %s)", name, moved, "found" if tag.any() else "MISSING")
    return True


def run(c, legs, lim):
    from reachmate.perception.camera_stream import CameraStream
    from reachmate.motion.servo_stream import ServoSession

    os.makedirs(OUT, exist_ok=True)
    with CameraStream(log=log) as cs:
        log.info("camera streaming (age %.2f s)", cs.age())
        if not c.acquire_control(lease_ms=15000, renew_period_s=5.0):
            raise SystemExit("could not acquire control")
        try:
            require_not_moved(c)
            with ServoSession(c, guard=make_guard(segment_limits(lim, read_state(c)[2])), estop_fn=estop, log=log,
                              record_fn=record_stop) as s:
                done = 0
                for name, q in legs:
                    s.goto(q, VMAX, AMAX)
                    r = s.wait(90.0)
                    if r != "arrived":
                        log.error("%s: %s (%s)", name, r, s.status().fault)
                        break
                    if not capture(cs, s, name, cs.k):
                        break
                    done += 1
                log.info("captured %d of %d poses; camera reopens during run: %d", done, len(legs), cs.reopens)
        finally:
            to_idle(c)
            c.release_control()


def main():
    from arm_p7_sdk import AirbotClient

    p7 = load_p7_cfg()
    lim = limits(p7)
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-calib-capture") as c:
        preflight(c)
        _, _, deg0, _ = read_state(c)
        legs = plan(deg0, p7, lim)
        log.info("all %d legs path-checked", len(legs))
        if "--yes" not in sys.argv:
            log.info("DRY RUN - nothing sent")
            return
        run(c, legs, lim)


if __name__ == "__main__":
    main()
