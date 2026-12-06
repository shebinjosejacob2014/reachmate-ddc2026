#!/usr/bin/env python3
"""Reach to the patient's hand - DRY RUN: camera -> keypoints in the robot frame -> target -> IK -> checks.

  python tools/p7_reach_hand.py                 # plan only, saves logs/reach_hand/plan.jpg
  python tools/p7_reach_hand.py --hand left     # force which wrist (default: the one nearer the arm)

Nothing is sent to the arm. The plan is rejected unless: IK reaches the target (5 mm, 15 deg), the path from the
current pose passes the model checks (floor, self, clear box, joint ranges), and every arm part keeps
BODY_MARGIN_M from the head / torso / reaching forearm keep-out volumes along the whole path.
"""
import argparse
import json
import math
import os
import sys

import cv2
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from camera3d import Camera3D, point_3d  # noqa: E402
from p7_first_motion import load_p7_cfg, log  # noqa: E402
from p7_ik import solve  # noqa: E402
from p7_kinematics import capsules, fk_points  # noqa: E402
from p7_motion_plan import config_problem, path_problem  # noqa: E402
from p7_random_motion import approach_limits  # noqa: E402
from p7_reach_loop import limits  # noqa: E402
from pose import (L_ELBOW, L_HIP, L_SHOULDER, L_WRIST, NOSE, R_ELBOW, R_HIP, R_SHOULDER, R_WRIST,  # noqa: E402
                  PoseEstimator)
from body_watch import FOREARM_M
from reach_hand import Body3D, cam_to_base, closest_pair, hand_target  # noqa: E402

CALIB = os.path.join(ROOT, "calib", "T_cam_base.json")
OUT = os.path.join(ROOT, "logs", "reach_hand")
POSE_MODEL = "/opt/hobot/model/s100/basic/yolo11n_pose_nashe_640x640_nv12.hbm"
KEYS = {"nose": NOSE, "l_sho": L_SHOULDER, "r_sho": R_SHOULDER, "l_hip": L_HIP, "r_hip": R_HIP,
        "l_elbow": L_ELBOW, "r_elbow": R_ELBOW, "l_wrist": L_WRIST, "r_wrist": R_WRIST}
KPT_CONF = 0.5
MIN_VALID = 5               # frames with a valid 3D point per keypoint
HAND_EXT_M = 0.09           # wrist keypoint -> hand centre along the forearm
TIP_GAP_M = 0.02            # gripper FINGERTIPS stop this far short of the hand centre (operator: 2 cm)
TIP_BEYOND_TCP_M = 0.028    # fingertips sit this far past the TCP along the gripper axis (FK)
BODY_MARGIN_M = 0.10        # gap kept between arm capsules and body keep-out volumes along the path
PATH_SAMPLES = 40
PRE_APPROACH_M = 0.10       # first stop this far back from the target on the line to the hand, then go straight in


def capture_body(frames: int, T):
    cam = Camera3D()
    pe = PoseEstimator({"pose": {"model_path": POSE_MODEL}})
    pts = {k: [] for k in KEYS}
    last = None
    try:
        for _ in range(10):
            cam.read()
        n = 0
        while n < frames:
            fr = cam.read()
            if fr is None:
                continue
            bgr, dmm = fr
            p = PoseEstimator.main_person(pe.detect(bgr))
            n += 1
            last = (bgr, p)
            if p is None:
                continue
            for name, i in KEYS.items():
                if p.conf[i] >= KPT_CONF:
                    X = point_3d(dmm, *p.kpts[i], cam.k)
                    if X is not None:
                        pts[name].append(cam_to_base(X, T))
    finally:
        cam.stop()
    body = {k: np.median(np.array(v), axis=0) for k, v in pts.items() if len(v) >= MIN_VALID}
    spread = {k: float(np.linalg.norm(np.std(np.array(v), axis=0))) for k, v in pts.items() if len(v) >= MIN_VALID}
    return Body3D(points=body), spread, last, cam.k


def choose_hand(body: Body3D, want: str):
    sides = [s for s in ("l", "r") if f"{s}_wrist" in body.points and f"{s}_elbow" in body.points]
    if want != "auto":
        sides = [s for s in sides if s == want[0]]
    if not sides:
        raise SystemExit("no usable wrist + elbow seen (need both, steady, in view)")
    return min(sides, key=lambda s: np.linalg.norm(body.points[f"{s}_wrist"][:2]))


def path_body_gap(start, end, body, keys):
    """Closest (gap_m, arm part, body part, fraction of path) along the joint-space path."""
    best = (float("inf"), "", "", 0.0)
    for k in range(PATH_SAMPLES + 1):
        q = [a + (b - a) * k / PATH_SAMPLES for a, b in zip(start, end)]
        g, arm, part = closest_pair(capsules(q), body, keys)
        if g < best[0]:
            best = (g, arm, part, k / PATH_SAMPLES)
    return best


def project(P, k, T):
    R, t = np.asarray(T)[:3, :3], np.asarray(T)[:3, 3]
    c = R @ np.asarray(P) + t
    return int(k.fx * c[0] / c[2] + k.cx), int(k.fy * c[1] / c[2] + k.cy)


def draw(bgr, k, T, body, deg_now, deg_goal, hand, tool, ok: bool, text: str, deg_pre=None):
    img = bgr.copy()
    for name, p in body.points.items():
        cv2.circle(img, project(p, k, T), 6, (255, 255, 0), 2)
    for deg, col in ((deg_now, (160, 160, 160)), (deg_pre, (0, 200, 255)), (deg_goal, (0, 255, 0) if ok else (0, 0, 255))):
        if deg is None:
            continue
        for _, a, b, _ in capsules(deg):
            cv2.line(img, project(a, k, T), project(b, k, T), col, 3)
    cv2.circle(img, project(hand, k, T), 10, (255, 0, 0), 3)
    cv2.drawMarker(img, project(tool, k, T), (0, 255, 0) if ok else (0, 0, 255), cv2.MARKER_CROSS, 24, 3)
    for i, line in enumerate(text.split("\n")):
        cv2.putText(img, line, (15, 30 + 28 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 5)
        cv2.putText(img, line, (15, 30 + 28 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
    return img


FLIPPED_J5_DEG = (20.0, 165.0)     # wrist flipped (barcode away from camera): J5 stays positive, never flips back


def flipped_wrist_ranges(ranges):
    r = [list(x) for x in ranges]
    r[4] = [max(r[4][0], FLIPPED_J5_DEG[0]), min(r[4][1], FLIPPED_J5_DEG[1])]
    return r


def plan(a, p7, lim, T, deg_now):
    """Camera -> hand target -> IK (pre-approach + target) -> all checks. Returns a dict (why=None when OK)."""
    body, spread, (bgr, _), k = capture_body(a.frames, T)
    for name, p in sorted(body.points.items()):
        log.info("%-8s (%5.0f, %5.0f, %5.0f) mm  jitter %3.0f mm", name, *(1000 * p), 1000 * spread[name])
    side = choose_hand(body, a.hand)
    keys = (f"{side}_wrist", f"{side}_elbow")
    fore = float(np.linalg.norm(body.points[keys[0]] - body.points[keys[1]]))
    if not (FOREARM_M[0] <= fore <= FOREARM_M[1]):
        raise SystemExit(f"forearm not seen properly ({1000 * fore:.0f} mm elbow-wrist): raise the hand, palm to the arm")
    hand, tool, axis = hand_target(body, *keys, HAND_EXT_M, a.gap + TIP_BEYOND_TCP_M)
    log.info("hand: %s, centre (%.0f, %.0f, %.0f) mm; gripper target (%.0f, %.0f, %.0f) mm", side,
             *(1000 * hand), *(1000 * tool))
    home = [float(v) for v in p7["reach_targets"]["center"]]
    seeds = [deg_now] + [[float(v) for v in q] for q in p7["reach_targets"].values()]
    ranges = flipped_wrist_ranges(lim.safe_range_deg)
    res = solve(tool, axis, ranges, seeds)
    res_pre = solve(tool - PRE_APPROACH_M * axis, axis, ranges, ([res[0]] if res else []) + seeds)
    P = {"body": body, "bgr": bgr, "k": k, "side": side, "keys": keys, "hand": hand, "tool": tool,
         "home": home, "goal": None, "pre": None, "why": None, "in": [], "out": []}
    if res is None or res_pre is None:
        P["why"] = "IK: target not reachable with the gripper pointing at the hand"
        return P
    P["goal"], P["pre"] = res[0], res_pre[0]
    log.info("IK pre-approach: %s", " ".join(f"{v:6.1f}" for v in P["pre"]))
    log.info("IK target:       %s", " ".join(f"{v:6.1f}" for v in P["goal"]))
    low = [float(v) for v in p7["reach_targets"]["low"]]
    routes = {"direct": [deg_now, P["pre"]], "via low": [deg_now, low, P["pre"]]}
    for route, way in routes.items():     # first route whose every leg passes; the way back mirrors it
        legs = [(f"in {k + 1}", a0, b0) for k, (a0, b0) in enumerate(zip(way, way[1:]))]
        legs += [("final approach", P["pre"], P["goal"]), ("back out", P["goal"], P["pre"])]
        back = way[1:-1][::-1] + [home]
        legs += [(f"return {k + 1}", a0, b0) for k, (a0, b0) in enumerate(zip([P["pre"]] + back, back))]
        P["why"] = _check_legs(legs, lim, body, keys)
        log.info("route %s: %s", route, P["why"] or "OK")
        if P["why"] is None:
            P["in"], P["out"] = way[1:], back
            return P
    return P


def _check_legs(legs, lim, body, keys):
    for name, a0, b0 in legs:
        why = config_problem(b0, lim) or path_problem(a0, b0, approach_limits(a0, lim, b0))
        if why:
            return f"{name}: {why}"
        gap, arm, part, frac = path_body_gap(a0, b0, body, keys)
        log.info("  %-16s closest arm-to-body gap %.0f mm (%s to %s at %.0f%%), need %.0f", name, 1000 * gap,
                 arm, part, 100 * frac, 1000 * BODY_MARGIN_M)
        if gap < BODY_MARGIN_M:
            return f"{name}: {arm} passes {1000 * gap:.0f} mm from {part} keep-out (need {1000 * BODY_MARGIN_M:.0f})"
    return None


def save_plan_image(P, T, deg_now, standoff):
    ok = P["why"] is None
    text = (f"PLAN OK ({P['side']} hand): fingertips stop {100 * standoff:.0f} cm short of hand centre" if ok
            else f"REJECTED: {P['why']}") + ("\nblue = hand, cross = gripper target, grey = arm now, "
                                               "orange = pre-approach, green/red = at target")
    os.makedirs(OUT, exist_ok=True)
    cv2.imwrite(os.path.join(OUT, "plan.jpg"), draw(P["bgr"], P["k"], T, P["body"], deg_now, P["goal"], P["hand"],
                                                    P["tool"], ok, text, P["pre"]))


def report_arrival(w, P, T, deg) -> None:
    """Live gap between the gripper fingertips and the hand, plus a photo with the arm model drawn in."""
    b = w.body()
    tip = fk_points(deg)["fingertips"]
    wk, ek = P["keys"]
    if b is not None and wk in b.points and ek in b.points:
        hand, _, _ = hand_target(b, wk, ek, HAND_EXT_M, 0.0)
        log.info("live: fingertips (%.0f, %.0f, %.0f) mm, hand centre (%.0f, %.0f, %.0f) mm, gap %.0f mm; "
                 "wrist moved %.0f mm since planning", *(1000 * tip), *(1000 * hand),
                 1000 * np.linalg.norm(hand - tip), 1000 * np.linalg.norm(b.points[wk] - P["body"].points[wk]))
    if w.last_bgr is not None:
        img = draw(w.last_bgr, w.cam.k, T, b or P["body"], None, deg, P["hand"], P["tool"], True, "at hand (live)")
        cv2.imwrite(os.path.join(OUT, "arrival.jpg"), img)


def execute(c, P, T, lim, a) -> None:
    """Approach (camera-watched), wait for touch, back out, return home."""
    from arm_p7_sdk import Controller

    from body_watch import BodyWatcher
    from p7_first_motion import HOLD_CHECK_S, Guard, estop, preflight, read_state, require_fsm, require_not_moved
    from p7_first_motion import to_idle, watch
    from p7_random_motion import run_segment, segment_limits
    from p7_reach_loop import wait_for_touch
    from p7_touch import TouchRule

    preflight(c)
    xyz0, _, deg0, _ = read_state(c)
    import time as _t
    log_path = os.path.join(OUT, f"watch_{_t.strftime('%Y%m%d_%H%M%S')}.csv")
    with BodyWatcher(T, KEYS, POSE_MODEL, log_path=log_path) as w:
        w.deg = list(deg0)
        w.arm_for_reach(P["keys"], P["body"].points[P["keys"][0]])
        if not w.wait_ready():
            raise SystemExit("camera watcher not ready")
        _t.sleep(0.6)                      # collect valid wrist readings before the first check
        why = w.check(deg0)
        if why:
            raise SystemExit(f"not starting: {why}")
        if not c.acquire_control(lease_ms=15000, renew_period_s=5.0):
            raise SystemExit("could not acquire control")
        stopped = False
        try:
            require_not_moved(c)
            if not c.switch_controller(Controller.planning_control, timeout_ms=5000):
                raise SystemExit("switch to planning_control failed")
            require_fsm(c, "PLANNING_CONTROL")
            ok, _, _ = watch(c, Guard.make(xyz0, deg0, load_p7_cfg()["joint_limits_deg"], dz_m=0.001), HOLD_CHECK_S)
            if not ok:
                stopped = True
                return
            way = [deg0] + P["in"]
            moves = [(f"in {k + 1}", s0, s1, a.speed) for k, (s0, s1) in enumerate(zip(way, way[1:]))]
            moves.append(("final approach", P["pre"], P["goal"], a.final_speed))
            for name, s0, s1, speed in moves:
                log.info("%s ...", name)
                if not run_segment(c, s0, s1, speed, segment_limits(lim, s0), extra_check=w.check):
                    stopped = True
                    log.error("stopped during %s", name)
                    return
            log.info("AT YOUR HAND - touch the gripper")
            report_arrival(w, P, T, read_state(c)[2])
            res = wait_for_touch(c, TouchRule(), a.timeout, segment_limits(lim, P["goal"]))
            if res is None:
                stopped = True
                return
            log.info("%s  reaction %s  peak %.1fx threshold (thresholds J1-J4 %s)", "TOUCH" if res["hit"] else "no touch",
                     f"{res['reaction_s']:.2f} s" if res["hit"] else "-", res["peak"],
                     " ".join(f"{t:.2f}" for t in res["base"].threshold))
            w.watch_hand = False          # the hand moves after the touch; keep the body-distance check
            way = [P["goal"], P["pre"]] + P["out"]
            for name, s0, s1 in [(f"out {k + 1}", s0, s1) for k, (s0, s1) in enumerate(zip(way, way[1:]))]:
                log.info("%s ...", name)
                if not run_segment(c, s0, s1, a.speed, segment_limits(lim, s0), extra_check=w.check):
                    stopped = True
                    log.error("stopped during %s", name)
                    return
            log.info("reach to hand complete")
        finally:
            if not stopped:
                to_idle(c)
            c.release_control()


def main() -> None:
    from arm_p7_sdk import AirbotClient

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hand", choices=("auto", "left", "right"), default="auto")
    ap.add_argument("--frames", type=int, default=10)
    ap.add_argument("--gap", type=float, default=TIP_GAP_M, help="fingertips to hand centre, metres")
    ap.add_argument("--speed", type=float, default=0.05)
    ap.add_argument("--final-speed", type=float, default=0.03)
    ap.add_argument("--timeout", type=float, default=8.0)
    ap.add_argument("--yes", action="store_true", help="really move (after the plan passes)")
    a = ap.parse_args()
    if not (0.02 <= a.gap <= 0.20) or not (5 <= a.frames <= 30):
        raise SystemExit("--gap 0.02..0.20 m, --frames 5..30")
    if not (0.01 <= a.speed <= 0.08) or not (0.01 <= a.final_speed <= 0.05) or not (2 <= a.timeout <= 30):
        raise SystemExit("--speed 0.01..0.08, --final-speed 0.01..0.05, --timeout 2..30")
    T = np.array(json.load(open(CALIB))["T_cam_base"])
    p7 = load_p7_cfg()
    lim = limits(p7)
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-reach-hand") as c:
        deg_now = [math.degrees(v) for v in c.get_arm_joint_state().angles]
        P = plan(a, p7, lim, T, deg_now)
        save_plan_image(P, T, deg_now, a.gap)
        if P["why"]:
            log.info("plan rejected: %s - nothing sent to the arm", P["why"])
            return
        log.info("plan OK; gripper tip at target (%.0f, %.0f, %.0f) mm", *(1000 * fk_points(P["goal"])["fingertips"]))
        if not a.yes:
            log.info("DRY RUN - nothing sent to the arm")
            return
        execute(c, P, T, lim, a)


if __name__ == "__main__":
    main()
