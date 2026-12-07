"""Hand initialiser: the arm comes to the patient's held-out hand (comfortable maximum reach), the patient
touches it, and that reach point personalises every target of the session.

Steps (called from tools/p7_rehab_session.py inside one ServoSession):
  1. held_out()  : wait until the training hand is held out and steady (forearm seen, wrist >= MIN_OUT_M from
                   its shoulder, 5-frame-median wrist spread < STEADY_M over 1 s)
  2. plan()      : hand centre -> gripper target (fingertips GAP_M short), IK pre-approach + target (flipped
                   wrist), every leg checked on the model and against the body keep-out (gripper may approach
                   the training forearm only)
  3. execute()   : watcher in "approach" mode (hand must stay within 5 cm), pre-approach at V_IN, final
                   approach at V_FINAL, settle + baseline, wait for the touch, back out, watcher to "rest"
  4. targets()   : personalised targets around the measured reach (targets_personal), IK + checks each
"""
from __future__ import annotations

import os
import time
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from reachmate.coach import targets_personal as tp
from reachmate.motion.p7_ik import solve
from reachmate.motion.p7_kinematics import capsules, fk_points
from reachmate.motion.p7_motion_plan import config_problem, path_problem
from reachmate.perception.reach_hand import hand_target
from reachmate.perception.session_watch import keepout_gap

HAND_EXT_M = 0.09          # hand centre beyond the wrist along the forearm
TIP_BEYOND_TCP_M = 0.028   # fingertips past the TCP along the gripper axis (FK)
GAP_M = 0.025              # fingertips stop this far short of the hand centre
PRE_M = 0.10               # pre-approach point this far back along the axis
STAGES = ((0.10, 0.08), (0.15, 0.12), (0.10, 0.0), (0.20, 0.15))   # staging point: further back (m), up (m)
FOREARM_M = (0.12, 0.40)
MIN_OUT_M = 0.15          # horizontal distance wrist <- shoulder (limited reach must still be measurable)
ELEV_DEG = (-50.0, 40.0)   # wrist elevation relative to the shoulder
MIN_ABOVE_HIP_M = 0.10
STEADY_M = 0.025
STEADY_S = 2.0
BODY_MARGIN_M = 0.10
PATH_SAMPLES = 40
V_IN, V_FINAL, AMAX = 6.0, 3.0, 12.0
TARGET_MARGIN_M = 0.12     # personalised targets: arm >= this from head/torso/forearms at rest ...
REST_ARM_MARGIN_M = 0.20   # ... and >= this from the resting forearms and thighs (hands rest in the lap)
LAP_CLEAR_M = 0.20         # fingertips >= this above the hips (low target was right above the lap)
F_START = 0.90
FORWARD_LEVELS = (0.70, 0.80, 0.90, 1.00)   # fractions of the measured comfortable reach (easy -> challenge)
WORKSPACE_MAX_M = 0.58     # targets/approach within this of the arm base (reach ~0.64): at 0.65 the IK gave
                           # stretched, twisted postures (J3 68 deg) and 51 deg wrist swings for a 10 cm move
IK_REG = 3e-4              # m per deg: pull toward the reference posture (10 deg ~ 3 mm of residual)
MAX_SWING_DEG = 40.0       # max single-joint change between a target and its ready pose. Between targets the arm
                           # goes target -> ready -> next ready -> next target: big posture changes happen at the
                           # ready poses, READY_BACK_M away from the patient, never next to the body
READY_BACK_M = 0.15
FACING_TOL_DEG = 10.0      # gripper axis within this of the blended patient-facing axis
FLIPPED_J5_DEG = (20.0, 165.0)   # wrist stays flipped (barcode away from the camera)


def flipped_ranges(ranges):
    r = [list(x) for x in ranges]
    r[4] = [max(r[4][0], FLIPPED_J5_DEG[0]), min(r[4][1], FLIPPED_J5_DEG[1])]
    return r


def swing(a, b) -> float:
    """Largest single-joint change (deg) between two postures."""
    return max(abs(x - y) for x, y in zip(a, b))


def forearm_gap(caps, body) -> float:
    """Smallest gap between ANY arm part (gripper included) and the resting forearms or thighs (the lap)."""
    from reachmate.motion.p7_kinematics import _segment_distance

    gaps = [_segment_distance(a, b, p, q) - r - rb for _, a, b, r in caps
            for label, p, q, rb in __import__("importlib").import_module("reachmate.perception.session_watch").keepout_segments(body)
            if label.endswith("forearm") or label.endswith("thigh")]
    return min(gaps) if gaps else float("inf")


def facing_solve(tool, axis, ranges, seeds, ref=None):
    """IK that must also point the gripper within FACING_TOL_DEG of `axis` (solve() alone allows 15 deg).
    ref: preferred posture (previous target / center) -> the nearest natural solution, not a twisted one."""
    res = solve(tool, axis, ranges, ([ref] if ref is not None else []) + list(seeds),
                ref=ref, reg=IK_REG if ref is not None else 0.0)
    if res is None or res[2] > FACING_TOL_DEG:
        return None
    return res


def held_out(w, side: str, timeout_s: float, log) -> Optional[Dict[str, np.ndarray]]:
    """Body points (median over STEADY_S) once the training hand is held out and steady, else None."""
    wk, ek, sk = f"{side}_wrist", f"{side}_elbow", f"{side}_sho"
    t_end, last = time.monotonic() + timeout_s, ""
    while time.monotonic() < t_end:
        now = time.monotonic()
        hist = [p for t, p in w.history() if t >= now - STEADY_S]
        good = [p for p in hist if wk in p and ek in p and sk in p]
        why = ""
        if len(good) < int(15 * STEADY_S):
            why = "training hand/elbow/shoulder not seen steadily"
        else:
            W = np.array([p[wk] for p in good])
            Wm = np.array([np.median(W[i:i + 5], axis=0) for i in range(len(W) - 4)])
            fore = float(np.median([np.linalg.norm(p[wk] - p[ek]) for p in good]))
            rel = np.median([p[wk] - p[sk] for p in good], axis=0)          # wrist relative to shoulder
            out = float(np.linalg.norm(rel[:2]))                              # horizontal reach
            elev = float(np.degrees(np.arctan2(rel[2], max(out, 1e-6))))
            hip_k = f"{side}_hip"
            above_hip = [p[wk][2] - p[hip_k][2] for p in good if hip_k in p]
            if not (FOREARM_M[0] <= fore <= FOREARM_M[1]):
                why = f"forearm not seen properly ({100 * fore:.0f} cm)"
            elif out < MIN_OUT_M:
                why = f"hand only {100 * out:.0f} cm in front of the shoulder: reach further forward"
            elif not (ELEV_DEG[0] <= elev <= ELEV_DEG[1]):
                why = f"hand {elev:.0f} deg from shoulder height: hold it about chest high"
            elif above_hip and float(np.median(above_hip)) < MIN_ABOVE_HIP_M:
                why = "hand too low (lap/knee): lift it forward toward the gripper"
            elif float(np.max(np.ptp(Wm, axis=0))) > STEADY_M:
                why = "hold the hand still"
        if not why:
            names = set.intersection(*[set(p) for p in good])
            return {k: np.median([p[k] for p in good], axis=0) for k in names}
        if why == "hold the hand still" and last != why:
            log.info(">>> HOLD STILL (%.0f s)", STEADY_S)
        if why != last:
            log.info("initialiser: %s", why)
            last = why
        time.sleep(0.1)
    return None


def path_gap(start, end, body, may: str) -> Tuple[float, str, str]:
    best = (float("inf"), "", "")
    for k in range(PATH_SAMPLES + 1):
        q = [a + (b - a) * k / PATH_SAMPLES for a, b in zip(start, end)]
        g = keepout_gap(capsules(q), body, may)
        if g[0] < best[0]:
            best = g
    return best


def check_legs(legs, lim, body, may: str, log) -> Optional[str]:
    from p7_random_motion import approach_limits

    for name, a, b in legs:
        why = config_problem(b, lim) or path_problem(a, b, approach_limits(a, lim, b))
        if why:
            return f"{name}: {why}"
        g, arm, part = path_gap(a, b, body, may)
        log.info("  %-15s closest %s to %s keep-out %.0f mm (need %.0f)", name, arm, part, 1000 * g,
                 1000 * BODY_MARGIN_M)
        if g < BODY_MARGIN_M:
            return f"{name}: {arm} passes {1000 * g:.0f} mm from {part}"
    return None


def plan(body_pts, side: str, deg_now, seeds, ranges, lim, log) -> Dict:
    from reachmate.perception.reach_hand import Body3D

    body = Body3D(points=body_pts)
    keys = (f"{side}_wrist", f"{side}_elbow")
    hand, _, _ = hand_target(body, *keys, HAND_EXT_M, 0.0)
    axis = tp.blended_axis(hand, tp.chest_point(body_pts["l_sho"], body_pts["r_sho"]))   # toward the patient
    tool = hand - (GAP_M + TIP_BEYOND_TCP_M) * axis
    P = {"body": body, "keys": keys, "hand": hand, "axis": axis, "why": None}
    if float(np.linalg.norm(hand[:2])) > WORKSPACE_MAX_M + GAP_M:
        P["why"] = (f"hand {100 * np.linalg.norm(hand[:2]):.0f} cm from the arm base (max "
                    f"{100 * (WORKSPACE_MAX_M + GAP_M):.0f}): move the chair closer to the arm")
        return P
    res = facing_solve(tool, axis, ranges, [deg_now] + seeds, ref=deg_now)
    res_pre = facing_solve(tool - PRE_M * axis, axis, ranges, ([res[0]] if res else []) + [deg_now] + seeds,
                           ref=res[0] if res else deg_now)
    if res is None or res_pre is None:
        P["why"] = (f"cannot face the hand within {FACING_TOL_DEG:.0f} deg from here "
                    "(move the chair ~10 cm closer or hold the hand more in front of the arm)")
        return P
    P["goal"], P["pre"] = res[0], res_pre[0]
    may = f"{side}_forearm"
    tail = [("final approach", P["pre"], P["goal"]), ("back out", P["goal"], P["pre"])]
    P["stage"] = None
    P["why"] = check_legs([("to pre-approach", deg_now, P["pre"])] + tail, lim, body, may, log)
    if P["why"]:                       # direct route sweeps near the body: go via a staging point behind/above
        why_direct = P["why"]          # the approach line, then straight in along the axis
        for back, up in STAGES:
            sp = tool - (PRE_M + back) * axis + np.array([0.0, 0.0, up])
            st = facing_solve(sp, axis, ranges, [P["pre"], deg_now] + seeds, ref=P["pre"])
            if st is None or config_problem(st[0], lim):
                continue
            why = check_legs([("to staging", deg_now, st[0]), ("staging -> pre", st[0], P["pre"])] + tail +
                             [("back to staging", P["pre"], st[0])], lim, body, may, log)
            if why is None:
                P["stage"], P["why"] = st[0], None
                log.info("initialiser: direct route rejected (%s) -> via staging point %.0f cm back, %.0f cm up",
                         why_direct, 100 * back, 100 * up)
                break
    log.info("initialiser plan: hand (%.0f, %.0f, %.0f) mm -> %s", *(1000 * hand), P["why"] or "OK")
    return P


class _Ctx:
    """Everything a candidate target is checked against."""

    def __init__(self, l_sho, r_sho, body_rest, seeds, ranges, lim):
        hips = [body_rest.points[k][2] for k in ("l_hip", "r_hip") if k in body_rest.points]
        self.hip_z = float(np.mean(hips)) if hips else None
        self.nose = body_rest.points.get("nose")
        self.chest = tp.chest_point(l_sho, r_sho)
        self.body, self.seeds, self.ranges, self.lim = body_rest, seeds, ranges, lim


def try_target(name: str, f: float, p, ctx: _Ctx, prev) -> Tuple[Optional[tp.Target], str]:
    """(Target, '') if the fingertip point p passes every check, else (None, reason). Same rules everywhere:
    workspace, facing the patient, smooth ready pose, joint ranges, face / body / resting-limb / lap clearance."""
    if float(np.linalg.norm(p[:2])) > WORKSPACE_MAX_M:
        return None, f"{100 * np.linalg.norm(p[:2]):.0f} cm from the arm base (max {100 * WORKSPACE_MAX_M:.0f})"
    ax = tp.blended_axis(p, ctx.chest)                     # fingertips toward the patient, natural posture
    ref = prev if prev is not None else ctx.seeds[0]       # natural posture: previous target, else center
    res = facing_solve(p - TIP_BEYOND_TCP_M * ax, ax, ctx.ranges, ctx.seeds, ref=ref)
    if res is None:
        return None, "arm cannot face you from there"
    rp = p - READY_BACK_M * ax
    rres = facing_solve(rp - TIP_BEYOND_TCP_M * ax, ax, ctx.ranges, [res[0]] + list(ctx.seeds), ref=res[0])
    if rres is None or config_problem(rres[0], ctx.lim) or swing(rres[0], res[0]) > MAX_SWING_DEG:
        return None, "no smooth ready pose" + ("" if rres is None else f" (swing {swing(rres[0], res[0]):.0f} deg)")
    why = config_problem(res[0], ctx.lim)
    tip = fk_points(res[0])["fingertips"]
    if not why and ctx.nose is not None and np.linalg.norm(tip - ctx.nose) < tp.NOSE_MIN_M:
        why = f"fingertips {100 * np.linalg.norm(tip - ctx.nose):.0f} cm from your face"
    if not why:
        g, arm, part = keepout_gap(capsules(res[0]), ctx.body)
        if g < TARGET_MARGIN_M:
            why = f"{arm} {100 * g:.0f} cm from your {part}"
    if not why:
        g = forearm_gap(capsules(res[0]), ctx.body)
        if g < REST_ARM_MARGIN_M:
            why = f"{100 * g:.0f} cm from your resting arm/lap (need {100 * REST_ARM_MARGIN_M:.0f})"
    if not why and ctx.hip_z is not None and tip[2] < ctx.hip_z + LAP_CLEAR_M:
        why = "too low over the lap"
    if why:
        return None, why
    return tp.Target(name=name, fraction=f, point=p, axis=ax, deg=[float(v) for v in res[0]],
                     ready_deg=[float(v) for v in rres[0]]), ""


def personal_targets(S, H, l_sho, r_sho, body_rest, seeds, ranges, lim, log) -> List[tp.Target]:
    """One target per direction at the largest fraction (<= F_START) that passes every check."""
    sign = tp.left_sign_from_shoulders(l_sho, r_sho, H, S)
    ctx = _Ctx(l_sho, r_sho, body_rest, seeds, ranges, lim)
    out, prev = [], None
    for name in tp.DIRECTIONS:
        chosen, whys = None, []
        for f in tp.fractions(F_START):
            t, why = try_target(name, f, tp.target_point(S, H, name, f, sign), ctx, prev)
            if t is None:
                whys.append(f"{100 * f:.0f}%: {why}")
                continue
            chosen, prev = t, t.deg
            break
        if chosen is None:
            log.warning("target %s: rejected - %s", name, "; ".join(whys[:3]))
        else:
            log.info("target %-7s at %3.0f%% of reach: fingertips (%.0f, %.0f, %.0f) mm", name, 100 * chosen.fraction,
                     *(1000 * chosen.point))
            out.append(chosen)
    return out


def forward_levels(S, H, l_sho, r_sho, body_rest, seeds, ranges, lim, log,
                   levels: Sequence[float] = FORWARD_LEVELS) -> List[tp.Target]:
    """Targets straight toward the measured reach point at several fractions of the reach (difficulty levels).
    The only direction the simulation proved safe from the current arm placement (2026-12-06)."""
    ctx = _Ctx(l_sho, r_sho, body_rest, seeds, ranges, lim)
    out, prev = [], None
    for f in levels:
        t, why = try_target(f"{100 * f:.0f}%", f, tp.target_point(S, H, "forward", f, 1.0), ctx, prev)
        if t is None:
            log.warning("level %3.0f%% of reach: rejected - %s", 100 * f, why)
            continue
        log.info("level %3.0f%% of reach: fingertips (%.0f, %.0f, %.0f) mm", 100 * f, *(1000 * t.point))
        out.append(t)
        prev = t.deg
    return out


# ---------------------------------------------------------------------------------------------------------------
# 3D target search: anywhere in (patient's reach shell) AND (arm's safe workspace), then a well-spread subset.
SHELL = (0.60, 1.15)           # fractions of the measured reach: up to 115% leaves room to improve
AZ_DEG = (-50.0, 50.0)         # around the measured reach direction, horizontal
EL_DEG = (-30.0, 30.0)         # around it, vertical
GRID = (12, 9, 7)              # dense: radius step 5% x azimuth step 12.5 deg x elevation step 10 deg
AZ_BIN_DEG, EL_BIN_DEG = 25.0, 20.0   # direction labels (agent groups targets by these)
SEARCH_WORKERS = 6             # parallel search over the board's cores (S100P: 6)
N_TARGETS = 5


def candidate_name(f: float, daz: float, de: float) -> str:
    """'85% az+25 el-20': level + binned direction (left/right, up/down) relative to the measured reach."""
    az = AZ_BIN_DEG * round(daz / AZ_BIN_DEG) + 0.0
    el = EL_BIN_DEG * round(de / EL_BIN_DEG) + 0.0
    return f"{100 * f:.0f}% az{az:+.0f} el{el:+.0f}"


def _shell_candidates(S, H):
    r_vec = np.asarray(H) - np.asarray(S)
    R = float(np.linalg.norm(r_vec))
    base_az = np.arctan2(r_vec[1], r_vec[0])
    base_el = np.arcsin(r_vec[2] / R)
    out = []
    for f in np.linspace(*SHELL, GRID[0]):
        for daz in np.radians(np.linspace(*AZ_DEG, GRID[1])):
            for de in np.radians(np.linspace(*EL_DEG, GRID[2])):
                az, el = base_az + daz, base_el + de
                d = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
                out.append((float(f), float(np.degrees(daz)), float(np.degrees(de)), np.asarray(S) + f * R * d))
    return out


def _spread(points, k):
    """Farthest-point selection: k points as far apart from each other as possible (first = middle-distance)."""
    if len(points) <= k:
        return list(range(len(points)))
    P = np.array(points)
    first = int(np.argmin(np.linalg.norm(P - P.mean(axis=0), axis=1)))
    chosen = [first]
    d = np.linalg.norm(P - P[first], axis=1)
    while len(chosen) < k:
        nxt = int(np.argmax(d))
        chosen.append(nxt)
        d = np.minimum(d, np.linalg.norm(P - P[nxt], axis=1))
    return chosen


_CTX = None


def _try_group(group):
    """Candidates sharing one name (level + direction bin), nearest the bin centre first: stop at the first safe one."""
    last = (None, "no candidate")
    for f, az, el, p in group:
        last = try_target(candidate_name(f, az, el), f, p, _CTX, None)
        if last[0] is not None:
            return last
    return last


def _worker_signals() -> None:
    """Search workers must not inherit the session's stop handlers: the pool ends them with SIGTERM."""
    import signal
    signal.signal(signal.SIGTERM, signal.SIG_DFL)
    signal.signal(signal.SIGINT, signal.SIG_IGN)


def _parallel_try(cands, ctx):
    """try_target over all candidates on every CPU core (fork shares ctx); serial fallback."""
    global _CTX
    _CTX = ctx
    by_name = {}
    for c in cands:
        by_name.setdefault(candidate_name(*c[:3]), []).append(c)

    def off_centre(c):
        return abs(c[1] - AZ_BIN_DEG * round(c[1] / AZ_BIN_DEG)) + abs(c[2] - EL_BIN_DEG * round(c[2] / EL_BIN_DEG))
    groups = [sorted(g, key=off_centre) for g in by_name.values()]
    groups.sort(key=len, reverse=True)                   # big groups first: better load balance
    try:
        import multiprocessing as mp
        with mp.get_context("fork").Pool(max(1, min(SEARCH_WORKERS, os.cpu_count() or 1)),
                                         initializer=_worker_signals) as pool:
            return pool.map(_try_group, groups, chunksize=1)
    except Exception:  # noqa: BLE001 - never fail the session because of the pool
        return [_try_group(g) for g in groups]


def workspace_targets(S, H, l_sho, r_sho, body_rest, seeds, ranges, lim, log, n: int = N_TARGETS,
                      return_all: bool = False) -> List[tp.Target]:
    """Search the reach shell for points that pass every check (same try_target rules).
    return_all: the whole safe pool (for the adaptation agent); else n well-spread targets."""
    ctx = _Ctx(l_sho, r_sho, body_rest, seeds, ranges, lim)
    cands = _shell_candidates(S, H)
    cheap = [c for c in cands if float(np.linalg.norm(c[3][:2])) <= WORKSPACE_MAX_M
             and (ctx.nose is None or np.linalg.norm(c[3] - ctx.nose) >= tp.NOSE_MIN_M)
             and (ctx.hip_z is None or c[3][2] >= ctx.hip_z + LAP_CLEAR_M)]
    feas, reasons, seen = [], {}, set()
    for t, why in _parallel_try(cheap, ctx):
        if t is not None and t.name in seen:           # same level + direction bin: keep the first
            continue
        if t is None:
            key = why.split(" (")[0]
            reasons[key] = reasons.get(key, 0) + 1
        else:
            seen.add(t.name)
            feas.append(t)
    log.info("3D search: %d candidates, %d inside the arm workspace, %d pass every check%s", len(cands), len(cheap),
             len(feas), ("; rejected: " + ", ".join(f"{v} {k}" for k, v in sorted(reasons.items(), key=lambda x: -x[1])))
             if reasons else "")
    if return_all:
        return feas
    pick = [feas[i] for i in _spread([t.point for t in feas], n)]
    pick.sort(key=lambda t: (t.fraction, t.point[2]))     # session order: nearer (easier) first
    for t in pick:
        log.info("target %-18s fingertips (%.0f, %.0f, %.0f) mm", t.name, *(1000 * t.point))
    return pick


# ---------------------------------------------------------------------------------------------------------------
# Camera-measured reach (default initialisation): the arm does not move; the patient reaches forward a few
# times; the camera takes the furthest palm position. Never blocks: falls back to a standard estimate.
REACH_TRIALS = 3
REACH_WINDOW_S = 15.0          # time to reach out and hold, per attempt
REACH_EXTRA_TRIES = 2
HAND_SEEN_WAIT_S = 20.0        # wait this long for the hand to become visible (does not use up reach attempts)
REACH_MOVE_M = 0.15            # palm must leave its resting spot by this much to count as a reach
MIN_ELEV_DEG = -35.0           # palm not far below the shoulder (a hand on the knee is ~-60)
REACH_SANE_M = (0.30, 0.70)    # shoulder-to-palm distance accepted as a measured reach
FALLBACK_REACH_M = 0.45        # typical comfortable forward reach from the shoulder (adult, seated)
MIN_FORWARD_M = 0.15
HOLD_S = 0.8                   # the palm must stay out and still this long to count ("palm detected")
HOLD_STILL_M = 0.04            # ...80 % of readings within this radius of the median (keypoint jitter ~1-2 cm)
HOLD_MIN_SAMPLES = 4
HOLD_MAX_GAP_S = 0.35          # no hole in the readings longer than this inside the hold window
HOLD_NUDGE_S = 4.0             # hand out but not still this long -> "hold it still"
BACK_WAIT_S = 8.0              # after a counted reach, wait up to this long for the hand to come back


def _palm(p, side):
    w, e = p[f"{side}_wrist"], p[f"{side}_elbow"]
    d = w - e
    return w + HAND_EXT_M * d / max(np.linalg.norm(d), 1e-6)


def held_palm(samples, hold_s: float = HOLD_S, still_m: float = HOLD_STILL_M):
    """samples: [(t, palm, shoulder)] of palm readings that were out (reaching), oldest first.
    -> (palm, shoulder) medians if the newest hold_s of readings is continuous and still, else None."""
    if not samples:
        return None
    t_end = samples[-1][0]
    win = [x for x in samples if x[0] >= t_end - hold_s]
    if len(win) < HOLD_MIN_SAMPLES or t_end - win[0][0] < 0.8 * hold_s:
        return None
    if any(b[0] - a[0] > HOLD_MAX_GAP_S for a, b in zip(win, win[1:])):
        return None
    palms = np.array([x[1] for x in win])
    med = np.median(palms, axis=0)
    if np.percentile(np.linalg.norm(palms - med, axis=1), 80) > still_m:   # robust to single jittery readings
        return None
    return med, np.median(np.array([x[2] for x in win]), axis=0)


def _reach_sample(p, side, rest_palm):
    """(palm, shoulder) if this reading shows the palm out in front (a reach), else None."""
    wk, ek, sk = f"{side}_wrist", f"{side}_elbow", f"{side}_sho"
    if not all(k in p for k in (wk, ek, sk)):
        return None
    if not (FOREARM_M[0] <= np.linalg.norm(p[wk] - p[ek]) <= FOREARM_M[1]):
        return None
    palm = _palm(p, side)
    v = palm - p[sk]
    fwd = float(np.linalg.norm(v[:2]))
    elev = float(np.degrees(np.arctan2(v[2], max(fwd, 1e-6))))
    if np.linalg.norm(palm - rest_palm) >= REACH_MOVE_M and fwd >= MIN_FORWARD_M and elev >= MIN_ELEV_DEG:
        return palm, p[sk]
    return None


def _wait_hand_back(w, side, rest_palm, timeout_s: float = BACK_WAIT_S) -> None:
    """Return once the palm is back near its resting spot for 0.5 s (or after timeout_s)."""
    wk, ek = f"{side}_wrist", f"{side}_elbow"
    t_end, t_in = time.monotonic() + timeout_s, None
    while time.monotonic() < t_end:
        time.sleep(0.1)
        recent = [_palm(p, side) for t, p in w.history() if t >= time.monotonic() - 0.3 and wk in p and ek in p]
        if recent and np.linalg.norm(np.median(recent, axis=0) - rest_palm) < REACH_MOVE_M:
            t_in = t_in or time.monotonic()
            if time.monotonic() - t_in >= 0.5:
                return
        else:
            t_in = None


def camera_reach(w, side: str, log, trials: int = REACH_TRIALS):
    """(shoulder S, reach point H, measured: bool). The patient reaches out to a comfortable distance and holds;
    a reach is counted only once the palm is seen out in front and held still (held_palm), and the count is
    announced only then. Median over the counted reaches."""
    wk, ek = f"{side}_wrist", f"{side}_elbow"
    side_name = "left" if side == "l" else "right"
    points, shoulders = [], []
    attempts, waited, rest_palm = 0, 0.0, None
    while len(points) < trials and attempts < trials + REACH_EXTRA_TRIES:
        attempts += 1
        now = time.monotonic()
        rest = [_palm(p, side) for t, p in w.history() if t >= now - 1.0 and wk in p and ek in p]
        if not rest:                                   # waiting for the hand does not use up an attempt
            attempts -= 1
            waited += 1.0
            if waited > HAND_SEEN_WAIT_S:
                log.warning("the %s hand was not visible for %.0f s", side_name, waited)
                break
            if int(waited) % 8 == 1:
                log.info(">>> Please rest your %s hand on your lap where the camera can see it", side_name)
            time.sleep(1.0)
            continue
        waited = 0.0
        if rest_palm is None:                          # the lap position, taken once: later attempts may start
            rest_palm = np.median(rest, axis=0)        # while the hand is still on its way back
        log.info(">>> Reach your %s hand out toward the gripper, to a comfortable distance, and hold it there",
                 side_name)
        t0, out, got, t_first_out, nudged, seen_upto = time.monotonic(), [], None, None, False, 0.0
        while time.monotonic() - t0 < REACH_WINDOW_S and got is None:
            time.sleep(0.1)
            for t, p in w.history():
                if t < t0 or t <= seen_upto:
                    continue
                seen_upto = t
                smp = _reach_sample(p, side, rest_palm)
                if smp is None:                        # one bad reading is skipped; held_palm rejects real gaps
                    continue
                out.append((t, smp[0], smp[1]))
                t_first_out = t_first_out or t
            got = held_palm(out)
            if got is None and t_first_out is not None and not nudged and \
                    time.monotonic() - t_first_out > HOLD_NUDGE_S:
                log.info(">>> Hold it still for a moment")
                nudged = True
        if got is None:
            if t_first_out is None:
                log.info(">>> I can't see your hand yet - reach out toward the gripper and hold it still")
            else:                                      # seen out, but never held still long enough
                log.info(">>> Let's try once more - reach out toward the gripper and hold it still")
            continue
        palm, sho = got
        reach = float(np.linalg.norm(palm - sho))
        if not (REACH_SANE_M[0] <= reach <= REACH_SANE_M[1]):
            log.warning("reach %.0f cm is outside %d-%d cm - not used", 100 * reach, 100 * REACH_SANE_M[0],
                        100 * REACH_SANE_M[1])
            log.info(">>> Hand back to your lap, then once more please")
            _wait_hand_back(w, side, rest_palm)
            continue
        points.append(palm)
        shoulders.append(sho)
        log.info(">>> Got it - %d of %d. Hand back to your lap", len(points), trials)
        log.info("reach %d: %.0f cm from the shoulder", len(points), 100 * reach)
        if len(points) < trials:
            _wait_hand_back(w, side, rest_palm)
    if points:
        S, H = np.median(shoulders, axis=0), np.median(points, axis=0)
        spread = max(np.linalg.norm(p - H) for p in points)
        log.info("measured reach point from %d reach(es), spread %.0f cm", len(points), 100 * spread)
        return S, H, True
    return standard_reach(w, side, log)


def standard_reach(w, side: str, log):
    """Fallback: FALLBACK_REACH_M straight toward the arm base, at shoulder height."""
    sk = f"{side}_sho"
    b = w.body()
    S = b.points[sk] if b is not None and sk in b.points else None
    if S is None:
        raise SystemExit("cannot see the patient's shoulder - check the camera view")
    to_arm = -S[:2] / max(np.linalg.norm(S[:2]), 1e-6)
    H = S + FALLBACK_REACH_M * np.array([to_arm[0], to_arm[1], 0.0])
    log.warning("reach not measured - using a standard estimate (%.0f cm); the session adapts from the first reps",
                100 * FALLBACK_REACH_M)
    return S, H, False
