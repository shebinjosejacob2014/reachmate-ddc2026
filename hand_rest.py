"""Hand-at-rest logic for the rehab rep loop (pure, testable).

The arm may only move while BOTH hands are confirmed at rest; it stops gently as soon as one leaves rest.
  at rest : wrist at least REST_BELOW_SHO_M below its shoulder AND moved < REST_STILL_M during the last REST_HOLD_S
  out     : wrist higher than OUT_BELOW_SHO_M below its shoulder, OR > OUT_MOVE_M from where it rested (hysteresis)
  unknown : wrist/shoulder not seen -> not at rest (never start), and "out" if unseen for > LOST_S during a move.
Positions are robot-base metres (z up).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

REST_BELOW_SHO_M = 0.15
OUT_BELOW_SHO_M = 0.10
REST_STILL_M = 0.05          # spread of the 5-frame-median wrist track over REST_HOLD_S
SMOOTH_N = 5
REST_HOLD_S = 1.0
OUT_MOVE_M = 0.10
LOST_S = 0.5
SIDES = (("l_wrist", "l_sho"), ("r_wrist", "r_sho"))

Sample = Tuple[float, Dict[str, np.ndarray]]      # (t, {key: xyz})


def _rolling_median(x: np.ndarray, n: int) -> np.ndarray:
    if len(x) < n:
        return x
    return np.array([np.median(x[i:i + n], axis=0) for i in range(len(x) - n + 1)])


def _series(hist: Sequence[Sample], wk: str, sk: str, since: float):
    return [(t, p[wk], p[sk]) for t, p in hist if t >= since and wk in p and sk in p]


def side_at_rest(hist: Sequence[Sample], wk: str, sk: str, now: float) -> Tuple[bool, str]:
    s = _series(hist, wk, sk, now - REST_HOLD_S)
    if len(s) < 5 or s[0][0] > now - REST_HOLD_S * 0.8:
        return False, f"{wk} not seen steadily"
    w = _rolling_median(np.array([x[1] for x in s]), SMOOTH_N)     # keypoint/depth jitter is several cm raw
    below = float(np.median([sh[2] - wr[2] for _, wr, sh in s]))
    if below < REST_BELOW_SHO_M:
        return False, f"{wk} only {100 * below:.0f} cm below shoulder"
    spread = float(np.max(np.ptp(w, axis=0)))
    if spread > REST_STILL_M:
        return False, f"{wk} moving ({100 * spread:.0f} cm)"
    return True, "rest"


def hands_at_rest(hist: Sequence[Sample], now: float) -> Tuple[bool, str]:
    for wk, sk in SIDES:
        ok, why = side_at_rest(hist, wk, sk, now)
        if not ok:
            return False, why
    return True, "both hands at rest"


def rest_positions(hist: Sequence[Sample], now: float) -> Dict[str, np.ndarray]:
    out = {}
    for wk, sk in SIDES:
        s = _series(hist, wk, sk, now - REST_HOLD_S)
        if s:
            out[wk] = np.median([x[1] for x in s], axis=0)
    return out


def hand_out(hist: Sequence[Sample], now: float, rest: Dict[str, np.ndarray]) -> Optional[str]:
    """Reason a hand has left rest (stop the arm), or None."""
    for wk, sk in SIDES:
        recent = _series(hist, wk, sk, now - LOST_S)
        if not recent:
            return f"{wk} not seen for {LOST_S:.1f} s"
        t, w, sh = recent[-1]
        if sh[2] - w[2] < OUT_BELOW_SHO_M:
            return f"{wk} raised ({100 * (sh[2] - w[2]):.0f} cm below shoulder)"
        if wk in rest:
            d = float(np.linalg.norm(np.median([x[1] for x in recent[-3:]], axis=0) - rest[wk]))   # last 3 frames
            if d > OUT_MOVE_M:
                return f"{wk} moved {100 * d:.0f} cm from rest"
    return None


def trunk_point(p: Dict[str, np.ndarray]) -> Optional[np.ndarray]:
    if "l_sho" in p and "r_sho" in p:
        return (p["l_sho"] + p["r_sho"]) / 2.0
    return None


def trunk_shift(hist: Sequence[Sample], ref: np.ndarray, since: float) -> float:
    """Largest horizontal displacement (m) of the shoulder midpoint from ref since `since`."""
    best = 0.0
    for t, p in hist:
        if t < since:
            continue
        c = trunk_point(p)
        if c is not None:
            best = max(best, float(np.linalg.norm((c - ref)[:2])))
    return best


def as_list(hist) -> List[Sample]:
    return list(hist)
