#!/usr/bin/env python3
"""Rehab rep loop: present a target, the patient reaches and touches it, hands back to rest, next target.

  python tools/p7_rehab_session.py --reps 10                 # DRY: camera + pose + rest gate live, no arm motion
  python tools/p7_rehab_session.py --reps 10 --yes           # real session (servo streaming, gentle stops)

Per rep:
  1. WAIT REST  both hands at rest (below shoulder, still 1 s); the arm never moves toward a raised hand
  2. MOVE       streamed straight joint-space line to the target, path pre-checked on the model (floor, box,
                self) and against the CURRENT body (>= BODY_MARGIN_M); speed 5 deg/s if the path passes within
                NEAR_BODY_M of the body, else 8 deg/s. A hand leaving rest / person lost / stale camera ->
                gentle stop, wait for rest, re-plan, continue. Keep-out breach or model fault -> e-stop.
  3. SETTLE     1 s still: effort baseline (touch thresholds) at this exact pose
  4. CUE        "reach" -> patient reaches; the arm holds still (no camera stops while held)
  5. TOUCH      axial push at the fingertips from joint efforts (touch_detect); timeout -> miss
  6. RETURN     wait until hands are back at rest
Start: arm idle; calibration check with the tag (refuses if > 10 mm off). End: back to center, idle.
Per-rep CSV in logs/sessions/.
"""
import argparse
from typing import Optional, Sequence
import csv
import os
import sys
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

from reachmate.perception import calib_check  # noqa: E402
from reachmate.coach import movement_quality  # noqa: E402
import mq_replay  # noqa: E402

AT_CENTER_DEG = 2.0            # start pose counts as "at center" within this on every joint
from reachmate.coach import hand_init  # noqa: E402
from reachmate.perception import hand_rest  # noqa: E402
from reachmate.coach import praise  # noqa: E402
import json  # noqa: E402
from p7_first_motion import (estop, load_p7_cfg, log, preflight, read_state, record_stop,  # noqa: E402
                             require_not_moved, to_idle)
from reachmate.motion.p7_motion_plan import path_problem  # noqa: E402
from p7_random_motion import approach_limits, runtime_limits, segment_limits  # noqa: E402
from p7_servo_test import limits, make_guard  # noqa: E402
from reachmate.motion.touch_detect import AxialTouchDetector  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CALIB = os.path.join(ROOT, "calib", "T_cam_base.json")
OUT = os.path.join(ROOT, "logs", "sessions")
BODY_MARGIN_M = 0.10
NEAR_BODY_M = 0.30
V_FAR, V_NEAR, AMAX = 18.0, 5.0, 20.0     # 18 deg/s (10%) away from the person, proven at scale 1.05
BASELINE_S = 1.0
SETTLE_S = 2.0
INIT_TRIES = 3
EARLY_TOUCH_S = 0.3        # a "touch" sooner than this after REACH is not a reaction (rep 2 earlier: 0.07 s)
PATH_CLEAR_WAIT_S = 15.0             # arm settling after arrival would inflate the touch baseline
SEAT_RANGE_M = (0.85, 1.10)    # training shoulder to arm base: accepted seating (wide on purpose - nobody sits to the cm)
SEAT_GOOD_M = 0.95
SEAT_REPEAT_S = 8.0            # repeat the same seat instruction at most this often
STANDING_SHO_KNEE_M = 0.65     # shoulder height above the knees: seated ~0.45-0.55 m
MOVE_RETRY_S = 120.0           # gentle-stop retries for one move: time budget (5 instant retries burned in 0.3 s)
RETRY_SETTLE_S = 1.0
SEEN_HOLD_S = 1.0
MIN_SEEN_FRAMES = 15
REST_TIMEOUT_S = 180.0        # waits this long for the patient to sit / rest the hands (arm still)
REMIND_S = 10.0
PATH_SAMPLES = 40


def path_body_gap(start, end, body):
    """Closest approach (m) of the arm to head, torso or either forearm along the joint-space line."""
    return hand_init.path_gap(start, end, body, "")[0]


def wait_rest(w, timeout_s: float) -> bool:
    t_end, last = time.monotonic() + timeout_s, ""
    t_remind = time.monotonic() + 3.0
    while time.monotonic() < t_end:
        ok, why = w.hands_at_rest()
        if ok:
            w.lock_rest()
            return True
        if why != last:
            log.info("waiting: %s", why)
            last = why
        if time.monotonic() >= t_remind:            # spoken reminder: the arm will not move until then
            log.info(">>> Please sit in the chair facing the arm, both hands resting in your lap")
            t_remind = time.monotonic() + REMIND_S
        time.sleep(0.1)
    log.warning("nobody seated with hands at rest after %.0f s", timeout_s)
    return False


def efforts_window(s, seconds: float):
    time.sleep(SETTLE_S)
    rows, last = [], -1
    t_end = time.monotonic() + seconds
    while time.monotonic() < t_end:
        st = s.status()
        if st.cycles != last and st.efforts:
            rows.append(st.efforts)
            last = st.cycles
        time.sleep(0.01)
    return rows


def touch_detector(s, tries: int = 3):
    """Settle, record the resting efforts, build the pose-specific axial touch detector.
    A disturbed baseline (someone touching while it is measured) is re-taken; the threshold is capped anyway."""
    log.info(">>> Keep still for a moment - don't touch the gripper yet")
    for k in range(tries):
        det = AxialTouchDetector(efforts_window(s, BASELINE_S), s.status().q_meas)
        if not det.disturbed:
            return det
        log.warning("resting signal disturbed (touching?) - measuring again")
        if k == 0:
            log.info(">>> Please keep your hand away from the gripper for a moment")
    return det


def wait_touch(s, det, timeout_s: float):
    """(hit, reaction_s, peak rise x threshold). det: AxialTouchDetector for the current pose."""
    t0, last = time.monotonic(), -1
    while time.monotonic() - t0 < timeout_s:
        st = s.status()
        if st.fault:
            return False, None, det.peak
        if st.cycles != last and st.efforts:
            last = st.cycles
            if det.update(st.efforts) == "touch":
                if time.monotonic() - t0 < EARLY_TOUCH_S:       # faster than a human reaction: already touching
                    log.info("early touch ignored (%.2f s after REACH) - waiting for a real reach",
                             time.monotonic() - t0)
                    continue
                return True, time.monotonic() - t0, det.peak
        time.sleep(0.01)
    return False, None, det.peak


def move_to(s, w, target, lim, name: str) -> bool:
    """Plan from the measured pose, check model + body, stream; on a gentle stop wait for rest and retry."""
    t_budget = time.monotonic() + MOVE_RETRY_S
    attempt = 0
    while time.monotonic() < t_budget:
        attempt += 1
        if not wait_rest(w, REST_TIMEOUT_S):
            log.error("%s: hands never at rest", name)
            return False
        start = s.status().q_meas
        why = path_problem(start, target, approach_limits(start, lim, target))
        if why:
            log.error("%s rejected by model: %s", name, why)
            return False
        b = w.body()
        if b is None:
            log.error("%s: no body data", name)
            return False
        gap = path_body_gap(start, target, b)
        t_wait = time.monotonic() + PATH_CLEAR_WAIT_S
        asked = False
        while gap < BODY_MARGIN_M and time.monotonic() < t_wait:     # e.g. the hand still near the gripper
            if not asked:
                log.info(">>> Please move your hand back to your lap")
                asked = True
            log.info("waiting: path %.0f mm from the body, need %.0f", 1000 * gap, 1000 * BODY_MARGIN_M)
            time.sleep(0.5)
            b = w.body() or b
            gap = path_body_gap(start, target, b)
        if gap < BODY_MARGIN_M:
            log.error("%s rejected: path passes %.0f mm from the body (need %.0f) after waiting %.0f s", name,
                      1000 * gap, 1000 * BODY_MARGIN_M, PATH_CLEAR_WAIT_S)
            return False
        v = V_NEAR if gap < NEAR_BODY_M else V_FAR
        w.moving = True
        s.goto(target, v, AMAX)
        r = s.wait(90.0)
        w.moving = False
        if r == "arrived":
            return True
        if r == "fault":
            log.error("%s: fault %s", name, s.status().fault)
            return False
        log.warning("%s: gentle stop (%s) - waiting for rest, then continuing (attempt %d)", name,
                    s.status().stop_reason, attempt)
        time.sleep(RETRY_SETTLE_S)            # fresh frames only: the stop must not be judged on old history
        if not wait_wrists_seen(w, SEEN_HOLD_S, REST_TIMEOUT_S):
            log.error("%s: hands not visible to the camera after the stop", name)
            return False
    log.error("%s: could not complete the move within %.0f s of retries", name, MOVE_RETRY_S)
    return False


def seat_guidance(sho_dist_m: float, standing: bool = False) -> Optional[str]:
    """None when seated at a usable distance from the arm base, else a short spoken instruction (no numbers that
    change every frame - the instruction is only repeated when its meaning changes)."""
    lo, hi = SEAT_RANGE_M
    if standing:
        return "Please sit down in the chair, facing the arm"
    if sho_dist_m < lo:
        return "Please move the chair back from the arm a little"
    if sho_dist_m > hi:
        return "Please move the chair a little closer to the arm"
    return None


def is_standing(p: dict) -> bool:
    """Shoulders far above the hips' height band of a seated person: hip-to-shoulder height > 0.65 m means the knees
    are not bent under the trunk, i.e. standing (seated trunk ~0.45-0.55 m, standing adds the thigh)."""
    if not all(k in p for k in ("l_sho", "r_sho", "l_knee", "r_knee")):
        return False
    sho_z = (p["l_sho"][2] + p["r_sho"][2]) / 2
    knee_z = (p["l_knee"][2] + p["r_knee"][2]) / 2
    return sho_z - knee_z > STANDING_SHO_KNEE_M


def wait_seated(w, side: str, timeout_s: float) -> bool:
    """Patient seated at a usable distance (2 s steady) before the reach is measured; spoken guidance meanwhile."""
    sk = f"{side}_sho"
    t_end, last, t_ok, t_said = time.monotonic() + timeout_s, None, None, 0.0
    while time.monotonic() < t_end:
        now = time.monotonic()
        recent = [p for t, p in w.history() if t >= now - 1.0 and sk in p]
        pts = [p[sk] for p in recent]
        if len(pts) >= 10:
            d = float(np.linalg.norm(np.median(pts, axis=0)[:2]))
            standing = sum(is_standing(p) for p in recent) > len(recent) / 2
            msg = seat_guidance(d, standing)
            if msg is None:
                t_ok = t_ok or now
                if now - t_ok >= 2.0:
                    log.info("seated: training shoulder %.0f cm from the arm base", 100 * d)
                    return True
            else:
                t_ok = None
                if msg != last or now - t_said > SEAT_REPEAT_S:
                    log.info(">>> %s", msg)
                    log.info("seat: training shoulder %.0f cm from the arm base%s", 100 * d,
                             " (standing)" if standing else "")
                    last, t_said = msg, now
        elif last != "none" or now - t_said > SEAT_REPEAT_S:
            log.info(">>> Please sit in the chair facing the arm")
            last, t_said = "none", now
        time.sleep(0.3)
    return False


def steady_body(w, need: Sequence[str], window_s: float = 2.0, timeout_s: float = 20.0):
    """Body from the per-key median of the last window_s (one frame can miss a keypoint); waits with a prompt."""
    from reachmate.perception.reach_hand import Body3D
    t_end, said = time.monotonic() + timeout_s, False
    while time.monotonic() < t_end:
        now = time.monotonic()
        recent = [p for t, p in w.history() if t >= now - window_s]
        keys = {k for p in recent for k in p}
        pts = {k: np.median([p[k] for p in recent if k in p], axis=0) for k in keys
               if sum(1 for p in recent if k in p) >= 5}
        if all(k in pts for k in need):
            return Body3D(points=pts)
        if not said:
            log.info(">>> Please face the arm and keep still for a moment")
            said = True
        time.sleep(0.3)
    return None


def wait_wrists_seen(w, hold_s: float, timeout_s: float) -> bool:
    """Both wrists seen in every frame of the last hold_s (e.g. after the arm hid one from the camera)."""
    t_end, said = time.monotonic() + timeout_s, False
    while time.monotonic() < t_end:
        now = time.monotonic()
        recent = [p for t, p in w.history() if t >= now - hold_s]
        if len(recent) >= MIN_SEEN_FRAMES and all("l_wrist" in p and "r_wrist" in p for p in recent):
            return True
        if not said:
            log.info(">>> Hands in your lap and keep them still, so the camera can see both")
            said = True
        time.sleep(0.2)
    return False


def stream(s, w, goal, v, mode_fn) -> str:
    mode_fn()
    w.moving = True
    s.goto(goal, v, hand_init.AMAX)
    r = s.wait(90.0)
    w.moving = False
    return r


def run_initialiser(s, w, a, p7, lim):
    """Arm comes to the held-out hand, patient touches it -> personalised targets {name: deg}.
    A gentle stop during the approach backs off and retries (up to INIT_TRIES)."""
    side = a.init_hand[0]
    seeds = [[float(v) for v in q] for q in p7["reach_targets"].values()]
    ranges = hand_init.flipped_ranges(lim.safe_range_deg)
    os.makedirs(OUT, exist_ok=True)
    home = [float(v) for v in p7["named_poses"]["init_home"]]
    log.info(">>> Hands in your lap - the arm moves back to give you room")
    if not move_to(s, w, home, lim, "init_home"):              # retracted: room for the outstretched hand
        raise SystemExit("could not reach the retracted start pose (init_home)")
    if a.init_mode == "camera":                      # default: arm stays at init_home, camera measures the reach
        if not wait_seated(w, side, REST_TIMEOUT_S):
            raise SystemExit("nobody seated at the right distance from the arm - check the chair and the camera view")
        log.info(">>> Hands in your lap for a moment")
        wait_rest(w, REST_TIMEOUT_S)
        S, H, measured = hand_init.camera_reach(w, side, log)
        tg = finish_initialiser(s, w, a, p7, lim, S, H, seeds, ranges, allow_empty=measured)
        if not tg:                                   # measured reach gave nothing usable: standard estimate
            log.warning("no targets from the measured reach - retrying with the standard estimate")
            S, H, _ = hand_init.standard_reach(w, side, log)
            tg = finish_initialiser(s, w, a, p7, lim, S, H, seeds, ranges)
        return tg
    w.alog = open(os.path.join(OUT, time.strftime("approach_%Y%m%d_%H%M%S.csv")), "w")
    w.alog.write("t,mode,wrist_mm,forearm_mm,dist_from_plan_mm,wrist_conf\n")
    hit = False
    try:
        for attempt in range(1, INIT_TRIES + 1):
            log.info(">>> Hold your %s hand out as far as is comfortable, palm toward the gripper, and keep it still"
                     " (attempt %d/%d)", a.init_hand, attempt, INIT_TRIES)
            pts = hand_init.held_out(w, side, 60.0, log)
            if pts is None:
                raise SystemExit("initialiser: hand was not held out steadily within 60 s")
            P = hand_init.plan(pts, side, s.status().q_meas, seeds, ranges, lim, log)
            if P["why"]:
                log.warning(">>> Not reachable from here: move your hand a little more IN FRONT of the gripper"
                            " (or the chair ~10 cm closer). (%s)", P["why"])
                time.sleep(2.0)
                continue
            wk, ek = P["keys"]
            fore = float(np.linalg.norm(pts[wk] - pts[ek]))
            log.info("your forearm: %.0f mm (readings outside +-25%% are ignored during the approach)", 1000 * fore)
            reached_pre = False
            r = "arrived"
            if P.get("stage") is not None:       # big posture change away from the body first
                r = stream(s, w, P["stage"], hand_init.V_IN, lambda: w.set_approach(P["keys"], pts[wk], fore))
            if r == "arrived":
                r = stream(s, w, P["pre"], hand_init.V_IN, lambda: w.set_approach(P["keys"], pts[wk], fore))
            if r == "arrived":
                reached_pre = True
                r = stream(s, w, P["goal"], hand_init.V_FINAL, lambda: w.set_approach(P["keys"], pts[wk], fore))
            if r == "fault":
                raise SystemExit(f"initialiser fault: {s.status().fault}")
            if r == "arrived":
                det = touch_detector(s)
                log.info(">>> TOUCH the gripper (threshold %.2f)", det.thr)
                hit, react, peak = wait_touch(s, det, a.timeout)
                log.info("initialiser touch: %s%s (peak %.1fx)", "yes" if hit else "no",
                         f" in {react:.2f} s" if hit else "", peak)
            else:
                log.warning("approach stopped: %s", s.status().stop_reason)
            if reached_pre:
                log.info("backing away from the hand")
                stream(s, w, P["pre"], hand_init.V_IN, w.set_retreat)
                if P.get("stage") is not None:
                    stream(s, w, P["stage"], hand_init.V_IN, w.set_retreat)
            w.set_rest()
            if hit:
                break
    finally:
        w.alog.close()
        w.alog = None
    if not hit:
        raise SystemExit(f"initialiser: no touch after {INIT_TRIES} attempts - nothing personalised")
    return finish_initialiser(s, w, a, p7, lim, pts[f"{side}_sho"], P["hand"], seeds, ranges)


def finish_initialiser(s, w, a, p7, lim, S, H, seeds, ranges, allow_empty=False):
    """Reach point known -> hands to the lap -> safe 3D target pool -> {name: (ready, deg)}."""
    summ = hand_init.tp.reach_summary(S, H)
    log.info("measured comfortable reach: %.0f cm from the shoulder, %.0f deg elevation", 100 * summ["reach_m"],
             summ["elevation_deg"])
    log.info(">>> Put both hands in your lap")
    if not wait_rest(w, REST_TIMEOUT_S):
        raise SystemExit("hands never back at rest")
    center = [float(v) for v in p7["reach_targets"]["center"]]
    b = steady_body(w, ("l_sho", "r_sho"))
    if b is None:
        raise SystemExit("shoulders not visible to the camera - check the view")
    log.info(">>> Preparing your targets...")
    t_s = time.monotonic()
    tg = hand_init.workspace_targets(S, H, b.points["l_sho"], b.points["r_sho"], b, [center] + seeds, ranges, lim,
                                     log, return_all=True)
    log.info("target search took %.0f s", time.monotonic() - t_s)
    if not tg:
        if allow_empty:
            return {}
        raise SystemExit("no personalised target is reachable and clear")
    os.makedirs(OUT, exist_ok=True)
    rec = {"side": a.init_hand, "shoulder_m": S.tolist(), "reach_point_m": H.tolist(), **summ,
           "targets": [{"name": t.name, "fraction": t.fraction, "point_m": t.point.tolist(), "deg": t.deg,
                        "ready_deg": t.ready_deg} for t in tg]}
    jp = os.path.join(OUT, time.strftime("init_%Y%m%d_%H%M%S.json"))
    json.dump(rec, open(jp, "w"), indent=1)
    log.info("personalised targets saved: %s", jp)
    return {t.name: (t.ready_deg, t.deg) for t in tg}


def preview_initialiser(w, cs, T, a, p7, lim, deg0):
    """No motion: measure the held-out hand, plan the approach, compute personalised targets, save a picture."""
    import cv2
    from reachmate.motion.p7_kinematics import capsules, fk_points
    from reachmate.perception.reach_hand import Body3D

    side = a.init_hand[0]
    log.info(">>> PREVIEW: hold your %s hand out as far as is comfortable, palm toward the gripper", a.init_hand)
    pts = hand_init.held_out(w, side, 60.0, log)
    if pts is None:
        raise SystemExit("preview: hand not held out steadily within 60 s")
    seeds = [[float(v) for v in q] for q in p7["reach_targets"].values()]
    ranges = hand_init.flipped_ranges(lim.safe_range_deg)
    P = hand_init.plan(pts, side, deg0, seeds, ranges, lim, log)
    rest_body = Body3D(points={k: v for k, v in pts.items() if k not in (f"{side}_wrist", f"{side}_elbow")})
    center = [float(v) for v in p7["reach_targets"]["center"]]
    tg = hand_init.workspace_targets(pts[f"{side}_sho"], P["hand"], pts["l_sho"], pts["r_sho"], rest_body,
                                     [center] + seeds, ranges, lim, log) if not P["why"] else []
    summ = hand_init.tp.reach_summary(pts[f"{side}_sho"], P["hand"])
    log.info("PREVIEW reach %.0f cm, elevation %.0f deg; approach plan: %s; %d targets", 100 * summ["reach_m"],
             summ["elevation_deg"], P["why"] or "OK", len(tg))
    f = cs.latest()
    img = f.bgr.copy()
    R, t, k = T[:3, :3], T[:3, 3], cs.k

    def px(pb):
        c = R @ np.asarray(pb) + t
        return int(k.fx * c[0] / c[2] + k.cx), int(k.fy * c[1] / c[2] + k.cy)

    for name, pb in pts.items():
        cv2.circle(img, px(pb), 5, (255, 255, 0), 2)
    cv2.circle(img, px(P["hand"]), 10, (255, 0, 0), 3)
    if P.get("goal"):
        for _, pa, pb, _ in capsules(P["goal"]):
            cv2.line(img, px(pa), px(pb), (0, 255, 0) if not P["why"] else (0, 0, 255), 2)
    from reachmate.motion.p7_ik import gripper_axis
    if P.get("goal"):                                   # arrow: where the gripper points (should be at you)
        tip = fk_points(P["goal"])["fingertips"]
        cv2.arrowedLine(img, px(tip), px(tip + 0.12 * gripper_axis(P["goal"])), (0, 255, 0), 3, tipLength=0.3)
    for tgt in tg:
        if tgt.ready_deg:                                # ready pose: thin grey arrow
            tr3 = fk_points(tgt.ready_deg)["fingertips"]
            cv2.arrowedLine(img, px(tr3), px(tr3 + 0.08 * gripper_axis(tgt.ready_deg)), (180, 180, 180), 1, tipLength=0.3)
        tip3 = fk_points(tgt.deg)["fingertips"]
        cv2.arrowedLine(img, px(tip3), px(tip3 + 0.10 * gripper_axis(tgt.deg)), (0, 200, 255), 2, tipLength=0.3)
        q = px(tip3)
        cv2.drawMarker(img, q, (0, 200, 255), cv2.MARKER_CROSS, 22, 3)
        cv2.putText(img, f"{tgt.name} {100 * tgt.fraction:.0f}%", (q[0] + 8, q[1] - 8), 0, 0.6, (0, 200, 255), 2)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "init_preview.jpg")
    cv2.imwrite(path, img)
    log.info("preview image: %s", path)


STILL_CMD_DEG = 0.02       # commanded change per cycle below this = the arm is not (yet) moving


class LiveLog:
    """Forwards to the real log; '>>>' lines become the on-screen (spoken) instruction."""

    def __init__(self, base, live):
        self.b, self.live = base, live

    def _m(self, a):
        return a[0] % a[1:] if len(a) > 1 else str(a[0])

    def info(self, *a):
        m = self._m(a)
        if m.startswith(">>> "):
            self.live.instruction(m[4:])
        self.b.info(m)

    def warning(self, *a):
        m = self._m(a)
        if m.startswith(">>> "):
            self.live.instruction(m[4:])
        self.b.warning(m)

    def error(self, *a):
        self.b.error(self._m(a))


LEAN_POLL_S = 0.2              # live lean check rate during a reach
LEAN_WINDOW_S = 0.5            # current lean = sustained shift over the last 0.5 s
LEAN_CLEAR_FRAC = 0.8          # banner clears below 80 % of the gate (no flicker)
HIKE_CM = 10.0                # shoulder hiking feedback only for big lifts (normal reaches 0.5-1.5 cm, noise up to ~4)
HIKE_WARN_M = 0.10             # live shoulder-hiking warning during a reach
FATIGUE_GAP_REPS = 4          # at most one fatigue rest every 4 reps
REST_BREAK_S = 10
MQ_LIVE_KEYS = ("shoulder_hike_cm", "sparc", "n_peaks", "peak_speed_m_s", "movement_time_s", "elbow_ext_max_deg",
                "shoulder_elev_max_deg", "trunk_disp_max_cm", "straightness")


def rep_movement_quality(w, a, agent, rep, t_cue, react):
    """Movement quality of this rep from the 3D keypoint history; also saved for replay. Never raises."""
    try:
        now = time.monotonic()
        hist = [(t, p) for t, p in w.history() if t_cue - 0.5 <= t <= now]
        touch_t = t_cue + react if react is not None else None
        gate_cm = 100 * agent.gate if agent else 5.0
        q = movement_quality.rep_quality(hist, (a.init_hand or "left")[0], touch_t=touch_t, trunk_gate_cm=gate_cm)
        os.makedirs(OUT, exist_ok=True)
        mq_replay.save_history(os.path.join(OUT, time.strftime(f"kp_%Y%m%d_%H%M_rep{rep:02d}.jsonl")), hist, touch_t)
        log.info("rep %d quality: smoothness %s (%s speed peaks), peak speed %s m/s, elbow %s deg, shoulder %s deg, "
                 "trunk %s cm", rep, _r(q.get("sparc"), 2), q.get("n_peaks"), _r(q.get("peak_speed_m_s"), 2),
                 _r(q.get("elbow_ext_max_deg"), 0), _r(q.get("shoulder_elev_max_deg"), 0),
                 _r(q.get("trunk_disp_max_cm"), 1))
        return {"rep": rep, "touched": react is not None, **q}
    except Exception as e:  # noqa: BLE001 - analysis must never stop a session
        log.warning("movement quality failed for rep %d: %s", rep, e)
        return {"rep": rep}


def body_fields(o: dict) -> dict:
    g = o.get("true_gap_mm")
    return {"body_gap_cm": None if g is None else round(g / 10.0, 1), "seg_ms": _r(o.get("seg_ms"), 1),
            "persons": o.get("persons")}


def cloud_palm_quality(bm, a, t_cue, react):
    """Same movement-quality metrics, palm taken from the BPU segmentation + depth cloud (comparison only)."""
    try:
        side = (a.init_hand or "left")[0]
        now = time.monotonic()
        h = [(t, {f"{side}_palm": np.asarray(o["palm_cloud"])}) for t, o in bm.history()
             if t_cue - 0.5 <= t <= now and o.get("palm_cloud") is not None]
        if len(h) < 8:
            return None
        q = movement_quality.rep_quality(h, side, touch_t=None if react is None else t_cue + react)
        return {k: q.get(k) for k in ("sparc", "n_peaks", "peak_speed_m_s", "movement_time_s", "valid")}
    except Exception as e:  # noqa: BLE001
        log.warning("cloud palm quality failed: %s", e)
        return None


class LeanWatch:
    """Live trunk-lean warning during a reach: spoken at once + red banner on the page while the patient leans past
    the gate; cleared when they sit back. (The rep's 'not counted' decision is still made after the touch.)"""

    def __init__(self, w, trunk0, live, gate_m: float, side: str = "l"):
        self.w, self.trunk0, self.live, self.gate = w, trunk0, live, gate_m
        self.side, self.other = side, ("r" if side == "l" else "l")
        self.stop_evt = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        if self.trunk0 is not None:
            self.thread.start()
        return self

    def stop(self) -> None:
        self.stop_evt.set()
        if self.thread.is_alive():
            self.thread.join(timeout=1.0)
        self.live.set(lean_warning=False)

    def _hike_ref(self) -> Optional[float]:
        """Training-shoulder height above the other shoulder at rest (median of the second before the cue)."""
        now = time.monotonic()
        d = [p[f"{self.side}_sho"][2] - p[f"{self.other}_sho"][2] for t, p in self.w.history()
             if now - 1.5 <= t <= now and f"{self.side}_sho" in p and f"{self.other}_sho" in p]
        return float(np.median(d)) if len(d) >= 5 else None

    def _hike_now(self) -> Optional[float]:
        now = time.monotonic()
        d = [p[f"{self.side}_sho"][2] - p[f"{self.other}_sho"][2] for t, p in self.w.history()
             if t >= now - LEAN_WINDOW_S and f"{self.side}_sho" in p and f"{self.other}_sho" in p]
        return float(np.median(d)) if len(d) >= 5 else None

    def _run(self) -> None:
        said, active = set(), None
        hike_ref = self._hike_ref()
        while not self.stop_evt.wait(LEAN_POLL_S):
            now = time.monotonic()
            d = hand_rest.trunk_shift(self.w.history(), self.trunk0, now - LEAN_WINDOW_S)   # current lean (robust)
            h = self._hike_now()
            hike = None if (h is None or hike_ref is None) else h - hike_ref
            want = None
            if d == d and d > self.gate:
                want = ("lean", "Don't lean forward - sit back and reach with your arm")
            elif hike is not None and hike > HIKE_WARN_M:
                want = ("hike", "Relax your shoulder - don't lift it while you reach")
            if want and (active is None or active != want[0]):
                active = want[0]
                self.live.set(lean_warning=True, warn_text=want[1].replace(" - ", " – "))
                if want[0] not in said:           # each warning spoken once per rep; the banner stays
                    log.info(">>> %s", want[1])
                    said.add(want[0])
            elif not want and active is not None:
                calm = ((d != d or d < LEAN_CLEAR_FRAC * self.gate) and
                        (hike is None or hike < LEAN_CLEAR_FRAC * HIKE_WARN_M))
                if calm:
                    active = None
                    self.live.set(lean_warning=False)


class RdkLoadFeed:
    """Pushes BPU / CPU load to the live screen once a second (optional: skipped if rdk_load is unavailable)."""

    def __init__(self, live):
        self.live, self.t = live, None

    def __enter__(self):
        try:
            from reachmate.live.rdk_load import RdkLoadThread
            self.t = RdkLoadThread(period_s=1.0)
            self.t.start() if hasattr(self.t, "start") and not getattr(self.t, "is_alive", lambda: False)() else None
            self._stop = threading.Event()
            threading.Thread(target=self._push, daemon=True).start()
        except Exception as e:  # noqa: BLE001
            log.info("RDK load display not available: %s", e)
        return self

    def _push(self):
        while not self._stop.is_set():
            v = getattr(self.t, "latest", None)
            if v:
                self.live.set(rdk=v)
            time.sleep(1.0)

    def __exit__(self, *exc):
        if self.t is not None:
            self._stop.set()
            for m in ("stop", "close"):
                if hasattr(self.t, m):
                    getattr(self.t, m)()
                    break


def _r(v, nd):
    return None if v is None else round(float(v), nd)


def live_update(live, agent, rep, reps, phase, name):
    if agent is None:
        live.set(rep=rep, reps=reps, phase=phase, target=name)
        return
    r = agent.report()
    live.set(rep=rep, reps=reps, phase=phase, target=name, success_pct=r["clean_success_pct"],
             mean_reaction_s=r["mean_reaction_s"], trunk_gate_cm=r["final_trunk_gate_cm"],
             directions=r["directions"], retest_pairs=r.get("retest_pairs", []))


def make_session_guard(model_guard, w):
    """Model faults e-stop. Camera keep-out e-stops only while the arm MOVES; if the person comes close to a
    stationary arm it is a gentle stop (refuse to start) - braking a parked arm helps nobody."""
    last = {"q": None}

    def guard(q_cmd, q_meas):
        v = model_guard(q_cmd, q_meas)
        if v:
            return v
        if not getattr(w, "moving", False):
            return None
        v = w.check_move(q_meas)
        prev, last["q"] = last["q"], list(q_cmd)
        if v and v[0] == "estop" and "keep-out" in v[1]:
            still = prev is None or max(abs(a - b) for a, b in zip(q_cmd, prev)) < STILL_CMD_DEG
            if still:
                return ("stop", v[1] + " (arm not moving: refusing to start, no e-stop)")
        return v
    return guard


def run(c, a, p7, lim, dry: bool):
    from reachmate.perception.camera_stream import CameraStream
    from reachmate.motion.servo_stream import ServoSession
    from reachmate.perception.session_watch import SessionWatcher

    T, _ = calib_check.load(CALIB)
    names = a.targets.split(",")
    targets = {n: (None, [float(v) for v in p7["reach_targets"][n]]) for n in names}   # name -> (ready, target)
    center = [float(v) for v in p7["reach_targets"]["center"]]
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, time.strftime("session_%Y%m%d_%H%M%S.csv"))
    patient_file = os.path.join(ROOT, "logs", "patients", f"{a.patient}.json")
    from reachmate.live.live_state import FrameWriter, LiveState
    global log
    live = LiveState()
    live.set(reps=a.reps, status="running")
    log = LiveLog(log, live)
    from reachmate.perception.body_monitor import BodyMonitor
    with CameraStream(log=log) as cs, SessionWatcher(cs, T, log=log) as w, FrameWriter(cs, w, T) as fw, \
            BodyMonitor(cs, w, T, side=(a.init_hand or "left")[0], log=log,
                        on_update=lambda o: live.set(**body_fields(o))) as bm, RdkLoadFeed(live):
        _, _, deg0, _ = read_state(c)
        ok, msg = calib_check.check(cs, deg0, CALIB)
        log.info(msg)
        center0 = [float(v) for v in p7["reach_targets"]["center"]]
        at_center = max(abs(x - y) for x, y in zip(deg0, center0)) < AT_CENTER_DEG
        # The tag is only calibrated to be read reliably at the center pose (faces the camera). Anywhere else a
        # failed check (grazing angle, image edge) means "check it at center", not "calibration broken".
        tag_hidden = not ok and ("tag seen in only" in msg or not at_center)
        if tag_hidden and dry:
            log.warning("calibration NOT re-checked at this pose (tag hidden); preview only, no arm motion")
        elif not ok and not tag_hidden:
            raise SystemExit(f"refusing to start: {msg}")
        if dry and a.init_hand:
            preview_initialiser(w, cs, T, a, p7, lim, deg0)
            return
        if dry:
            log.info("DRY RUN: watching the rest gate for %d s (no arm motion)", a.dry_seconds)
            t_end, last = time.monotonic() + a.dry_seconds, None
            while time.monotonic() < t_end:
                r = w.hands_at_rest()
                if r != last:
                    log.info("rest gate: %s (pose %.1f fps)", r[1], w.fps)
                    last = r
                time.sleep(0.2)
            return
        if not c.acquire_control(lease_ms=15000, renew_period_s=5.0):
            raise SystemExit("could not acquire control")
        hits = 0
        cheer = praise.Praise()
        with open(path, "w", newline="") as f:
            wr = csv.writer(f)
            wr.writerow(["rep", "target", "result", "reaction_s", "peak_x_threshold", "trunk_shift_cm", "agent"])
            try:
                require_not_moved(c)
                with ServoSession(c, guard=make_session_guard(make_guard(segment_limits(lim, read_state(c)[2])), w),
                                  estop_fn=estop, log=log, record_fn=record_stop, shadow=a.shadow) as s:
                    bm.get_q = lambda: s.status().q_meas          # body monitor removes the arm's own points
                    if tag_hidden:            # tag not readable at the start pose: go to center, check there
                        log.info(">>> Hands in your lap - the arm moves to its center pose to check the camera")
                        if not move_to(s, w, center, lim, "center"):
                            raise SystemExit("could not reach center for the calibration check")
                        time.sleep(1.0)
                        ok, msg = calib_check.check(cs, s.status().q_meas, CALIB)
                        log.info(msg)
                        if not ok:
                            raise SystemExit(f"refusing to continue: {msg}")
                    agent = None
                    mq = []                   # per-rep movement quality
                    rest_pending, last_fatigue = False, -100
                    if a.init_hand:
                        targets = run_initialiser(s, w, a, p7, lim)
                        names = list(targets)
                        if a.adaptive:
                            from reachmate.coach.adapt_agent import direction_of
                            from reachmate.coach.adapt_core import AdaptCore, Option
                            # demo: start fresh every session. History is stored in % of the reach measured in
                            # that session, which varied 15-28 cm between sessions (2026-12-06): old estimates then
                            # start the patient at targets they cannot reach.
                            priors = {} if getattr(a, "demo", False) else AdaptCore.load_priors(patient_file)
                            agent = AdaptCore([Option(direction_of(nm), float(nm.split("%")[0]) / 100.0, nm)
                                               for nm in names], n_reps=a.reps, priors=priors,
                                              unlock_all=getattr(a, "demo", False))
                            log.info("adaptive core: %d directions (%s), %d remembered from earlier sessions; "
                                     "locked until earned: %s", len(agent.levels), ", ".join(sorted(agent.unlocked)),
                                     len(priors), ", ".join(sorted(agent.locked)) or "none")
                    for rep in range(1, 0 if a.init_only else a.reps + 1):
                        if agent:
                            opt, phase, why = agent.next()
                            name = opt.key
                            log.info("rep %d/%d [%s]: target %s | agent: %s", rep, a.reps, phase, name, why)
                        else:
                            name = names[(rep - 1) % len(names)]
                            log.info("rep %d/%d: target %s", rep, a.reps, name)
                        ready, goal = targets[name]
                        if rest_pending:                          # fatigue: short rest before the next target
                            live.set(move_stage="rest", move_t=time.time())
                            log.info(">>> Take a short rest - hands in your lap for %d seconds", REST_BREAK_S)
                            time.sleep(REST_BREAK_S)
                            rest_pending = False
                        fw.target_deg, fw.label = goal, name
                        live_update(live, agent, rep, a.reps, phase if agent else "train", name)
                        live.set(move_stage="moving", move_t=time.time())
                        if ready is not None and not move_to(s, w, ready, lim, f"{name} ready"):
                            break
                        t_mv = time.monotonic()
                        if not move_to(s, w, goal, lim, name):
                            break
                        g = bm.min_gap_since(t_mv)
                        log.info("rep %d body monitor (BPU): closest real body surface during the move %s mm", rep,
                                 "n/a" if g is None else f"{g:.0f}")
                        det = touch_detector(s)
                        trunk0 = hand_rest.trunk_point(w.body().points) if w.body() else None
                        t_cue = time.monotonic()
                        live.set(move_stage="reach", move_t=time.time())
                        log.info(">>> REACH and touch the gripper")
                        bm.exclude_hand = True                    # the touching hand is meant to be close
                        lw = LeanWatch(w, trunk0, live, (agent.gate if agent else 0.05), (a.init_hand or "left")[0]).start()
                        hit, react, peak = wait_touch(s, det, a.timeout)
                        lw.stop()
                        bm.exclude_hand = False
                        shift = hand_rest.trunk_shift(w.history(), trunk0, t_cue) if trunk0 is not None else float("nan")
                        hits += hit
                        live.set(move_stage="touched" if hit else "missed", move_t=time.time())
                        gate = agent.gate if agent else 0.05
                        log.info(">>> %s", cheer.after_rep(hit, praise.is_clean(hit, shift, gate)))   # + hand back down
                        cloud_cmp = cloud_palm_quality(bm, a, t_cue, react if hit else None)
                        if cloud_cmp:
                            log.info("rep %d palm from depth cloud (BPU): smoothness %s, %s speed peaks, peak %s m/s",
                                     rep, _r(cloud_cmp.get("sparc"), 2), cloud_cmp.get("n_peaks"),
                                     _r(cloud_cmp.get("peak_speed_m_s"), 2))
                        q = {**rep_movement_quality(w, a, agent, rep, t_cue, react if hit else None),
                             "cloud_palm": cloud_cmp,
                             "phase": phase if agent else "train", "target": name}
                        mq.append(q)
                        hike = q.get("shoulder_hike_cm")
                        if hike is not None and hike > HIKE_CM:
                            ev = f"Relax your shoulder - reach without lifting it (shoulder up {hike:.0f} cm)"
                            log.info("EVENT: %s", ev)
                            live.event(ev)
                        reason = movement_quality.fatigue_signal(mq)
                        if reason and agent and rep - last_fatigue >= FATIGUE_GAP_REPS and rep < a.reps - 2:
                            agent.ease(2)
                            rest_pending, last_fatigue = True, rep
                            ev = f"Movement quality dropped ({reason}) - short rest, then easier targets"
                            log.info("EVENT: %s", ev)
                            live.event(ev)
                        log.info("rep %d: %s%s, peak %.1fx threshold, trunk shift %.1f cm", rep,
                                 "TOUCH" if hit else "no touch", f" in {react:.2f} s" if hit else "", peak,
                                 100 * shift)
                        evs = agent.update(opt, phase, hit, react, shift) if agent else []
                        for ev in evs:
                            log.info("EVENT: %s", ev)
                            live.event(ev)
                        live.event(("Touch! %.1f s" % react) if hit else "No touch this time")
                        live.set(mq_last={k: q.get(k) for k in MQ_LIVE_KEYS},
                                 mq_lines=movement_quality.fair_summary(mq)["lines"])
                        live_update(live, agent, rep, a.reps, phase if agent else "train", name)
                        note = " | ".join(evs)
                        wr.writerow([rep, name, "touch" if hit else "miss", "" if react is None else f"{react:.3f}",
                                     f"{peak:.2f}", f"{100 * shift:.1f}", note])
                        f.flush()
                        if s.status().fault:
                            break
                        live.set(move_stage="returning", move_t=time.time())
                        if ready is not None and not move_to(s, w, ready, lim, f"{name} back to ready"):
                            break
                    if agent:
                        agent.save(patient_file)
                        rep_ = {**agent.report(),
                                "movement_quality": {"per_rep": mq, "summary": movement_quality.fair_summary(mq)}}
                        json.dump(rep_, open(path.replace(".csv", "_report.json"), "w"), indent=1)
                        live.instruction("Session complete - well done!")
                        live.set(status="done")
                        log.info("SESSION REPORT: %d reps, clean success %d%%, mean reaction %s s, mean trunk "
                                 "lean %.1f cm, trunk limit now %d cm", rep_["reps"], rep_["clean_success_pct"],
                                 rep_["mean_reaction_s"], rep_["mean_trunk_cm"], rep_["final_trunk_gate_cm"])
                        for d, v in rep_["directions"].items():
                            log.info("REPORT %-12s reach edge %s%% -> %s%% of your reach (%s), best %s%%, %d reps", d,
                                     v["start_edge_pct"], v["end_edge_pct"],
                                     "n/a" if v["change_pct"] is None else f"{v['change_pct']:+d}",
                                     v["best_pct"], v["reps"])
                    for line in movement_quality.fair_summary(mq)["lines"]:
                        log.info("REPORT MQ %s", line)
                    if agent:
                        for pr in agent.report()["retest_pairs"]:
                            log.info("REPORT SAME TARGET %s: start %s (%s s) -> end %s (%s s)", pr["target"],
                                     "clean" if pr["baseline"]["clean"] else "miss", pr["baseline"]["reaction_s"],
                                     "clean" if pr["retest"]["clean"] else "miss", pr["retest"]["reaction_s"])
                    log.info("session: %d/%d touches; returning to center", hits, a.reps)
                    move_to(s, w, center, lim, "center")
            finally:
                to_idle(c)
                c.release_control()
    log.info("per-rep log: %s", path)


def _stop_requested(signum, frame):
    """Ctrl-C / stop button / kill: raise inside the main thread so every finally runs (arm to idle, brakes on)."""
    raise KeyboardInterrupt(f"stop requested (signal {signum})")


def main():
    import signal
    # A session started in the background inherits SIGINT as ignored (2026-12-06: "kill" did nothing);
    # install handlers explicitly so a stop request always stops the arm cleanly.
    signal.signal(signal.SIGINT, _stop_requested)
    signal.signal(signal.SIGTERM, _stop_requested)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reps", type=int, default=10)
    ap.add_argument("--targets", default="center,left,right,low")
    ap.add_argument("--init-hand", choices=["left", "right"], help="hand initialiser first: personalised targets")
    ap.add_argument("--init-only", action="store_true", help="with --init-hand: initialiser, then back to center")
    ap.add_argument("--demo", action="store_true", help="all target directions unlocked from the start")
    ap.add_argument("--init-mode", choices=["camera", "touch"], default="camera",
                    help="camera: patient reaches, camera measures (default); touch: arm comes to the held-out hand")
    ap.add_argument("--timeout", type=float, default=10.0)
    ap.add_argument("--min-abs", type=float, default=0.5)
    ap.add_argument("--dry-seconds", type=int, default=30)
    ap.add_argument("--shadow", action="store_true", help="checks log WOULD E-STOP and stop gently instead")
    ap.add_argument("--patient", default="demo", help="patient id: adaptation levels saved per patient")
    ap.add_argument("--fixed", dest="adaptive", action="store_false", help="cycle targets instead of the agent")
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args()
    if not (1 <= a.reps <= 50 and 3 <= a.timeout <= 30):
        raise SystemExit("--reps 1..50, --timeout 3..30")
    from arm_p7_sdk import AirbotClient

    p7 = load_p7_cfg()
    lim = limits(p7)
    unknown = [n for n in a.targets.split(",") if n not in p7["reach_targets"]]
    if unknown:
        raise SystemExit(f"unknown targets {unknown}")
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-rehab") as c:
        from reachmate.motion import preflight_check
        from p7_first_motion import LAST_STOP_FILE, MOVED_TOL_DEG

        ok, msgs = preflight_check.check(c, p7["joint_limits_deg"], LAST_STOP_FILE, MOVED_TOL_DEG)
        for m in msgs:
            log.warning("PREFLIGHT: %s", m)
        if not ok and a.yes:
            raise SystemExit("preflight refused (arm stays braked, nothing moved) - see PREFLIGHT lines")
        preflight(c) if a.yes else None
        run(c, a, p7, lim, dry=not a.yes)


if __name__ == "__main__":
    main()
