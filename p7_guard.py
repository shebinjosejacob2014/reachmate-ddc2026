"""Watchdog rules for slow, upward-only P7 test moves (pure logic, no SDK import).

All positions in metres (arm base frame), angles in degrees.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence

MAX_LIFT_M = 0.05          # first-motion lifts are small by design
DROP_TOL_M = 0.002         # flange may not sink more than 2 mm below its start height
OVERSHOOT_TOL_M = 0.005    # ... nor rise more than 5 mm above the target
SIDEWAYS_TOL_M = 0.005     # ... nor leave the vertical line by more than 5 mm
LIMIT_CLEARANCE_DEG = 1.0  # stay 1 deg inside vendor joint limits
NEAR_LIMIT_SLACK_DEG = 0.5 # a joint that starts inside that clearance may move 0.5 deg further
HARD_STOP_DEG = 0.2        # never closer than this to a vendor limit


def lift_target(xyz: Sequence[float], quat: Sequence[float], dz_m: float) -> tuple:
    """Same x, y and orientation; z raised by dz_m (must be > 0 and <= MAX_LIFT_M)."""
    if not (0 < dz_m <= MAX_LIFT_M):
        raise ValueError(f"lift must be in (0, {MAX_LIFT_M}] m, got {dz_m}")
    x, y, z = xyz
    return (x, y, z + dz_m), tuple(quat)


def joint_bands(start_deg: Sequence[float], limits_deg: Sequence[Sequence[float]]) -> list:
    """Allowed range per joint during the move."""
    bands = []
    for a, (lo, hi) in zip(start_deg, limits_deg):
        lo_ok = min(lo + LIMIT_CLEARANCE_DEG, a - NEAR_LIMIT_SLACK_DEG)
        hi_ok = max(hi - LIMIT_CLEARANCE_DEG, a + NEAR_LIMIT_SLACK_DEG)
        bands.append(_cap((lo_ok, hi_ok), a, lo, hi))
    return bands


def _cap(band, a: float, lo: float, hi: float) -> tuple:
    """Keep a band HARD_STOP_DEG inside the limits, but a joint that already starts closer than that
    may stay where it is (+0.2 deg slack) and move away; it may never go further into the limit."""
    lo_cap = min(lo + HARD_STOP_DEG, a - 0.2)
    hi_cap = max(hi - HARD_STOP_DEG, a + 0.2)
    return (max(band[0], lo_cap), min(band[1], hi_cap))


@dataclass(frozen=True)
class Guard:
    start_xyz: tuple
    target_z: float
    bands: tuple

    @classmethod
    def make(cls, start_xyz, start_deg, limits_deg, dz_m: float) -> "Guard":
        (_, _, tz), _ = lift_target(start_xyz, (0, 0, 0, 1), dz_m)
        return cls(tuple(start_xyz), tz, tuple(joint_bands(start_deg, limits_deg)))


def violation(g: Guard, xyz: Optional[Sequence[float]], deg: Optional[Sequence[float]]) -> Optional[str]:
    """Reason to e-stop now, or None if the state is fine."""
    if xyz is None or deg is None:
        return "no reading from arm"
    x0, y0, z0 = g.start_xyz
    x, y, z = xyz
    if z < z0 - DROP_TOL_M:
        return f"flange dropped {1000 * (z0 - z):.1f} mm below start"
    if z > g.target_z + OVERSHOOT_TOL_M:
        return f"flange {1000 * (z - g.target_z):.1f} mm above target"
    side = math.hypot(x - x0, y - y0)
    if side > SIDEWAYS_TOL_M:
        return f"flange moved {1000 * side:.1f} mm sideways"
    for i, (a, (lo, hi)) in enumerate(zip(deg, g.bands), start=1):
        if not (lo <= a <= hi):
            return f"J{i}={a:.2f} deg outside allowed [{lo:.1f}, {hi:.1f}]"
    return None


# ---- base rotation: J1 only; height, radius from the base axis and joints 2-7 stay put ----
MAX_ROTATION_DEG = 30.0
OTHER_JOINT_TOL_DEG = 1.0
J1_OVERSHOOT_DEG = 1.0
RADIUS_TOL_M = 0.005
ROT_RISE_TOL_M = 0.005


@dataclass(frozen=True)
class RotationGuard:
    start_xyz: tuple
    target_deg: tuple
    bands: tuple

    @classmethod
    def make(cls, start_xyz, start_deg, limits_deg, dj1_deg: float) -> "RotationGuard":
        if not (0 < abs(dj1_deg) <= MAX_ROTATION_DEG):
            raise ValueError(f"rotation must be 0 < |dj1| <= {MAX_ROTATION_DEG} deg, got {dj1_deg}")
        j1, (lo1, hi1) = start_deg[0] + dj1_deg, limits_deg[0]
        if not (lo1 + LIMIT_CLEARANCE_DEG <= j1 <= hi1 - LIMIT_CLEARANCE_DEG):
            raise ValueError(f"target J1={j1:.1f} deg outside [{lo1 + 1}, {hi1 - 1}]")
        bands = [(min(start_deg[0], j1) - J1_OVERSHOOT_DEG, max(start_deg[0], j1) + J1_OVERSHOOT_DEG)]
        for a, (lo, hi) in zip(start_deg[1:], limits_deg[1:]):
            bands.append((max(a - OTHER_JOINT_TOL_DEG, lo + HARD_STOP_DEG),
                          min(a + OTHER_JOINT_TOL_DEG, hi - HARD_STOP_DEG)))
        return cls(tuple(start_xyz), (j1,) + tuple(start_deg[1:]), tuple(bands))


def rotation_violation(g: RotationGuard, xyz, deg) -> Optional[str]:
    """Reason to e-stop now during a base rotation, or None."""
    if xyz is None or deg is None:
        return "no reading from arm"
    x0, y0, z0 = g.start_xyz
    x, y, z = xyz
    if z < z0 - DROP_TOL_M:
        return f"flange dropped {1000 * (z0 - z):.1f} mm below start"
    if z > z0 + ROT_RISE_TOL_M:
        return f"flange rose {1000 * (z - z0):.1f} mm during rotation"
    dr = math.hypot(x, y) - math.hypot(x0, y0)
    if abs(dr) > RADIUS_TOL_M:
        return f"radius from base axis changed {1000 * dr:.1f} mm"
    for i, (a, (lo, hi)) in enumerate(zip(deg, g.bands), start=1):
        if not (lo <= a <= hi):
            return f"J{i}={a:.2f} deg outside allowed [{lo:.1f}, {hi:.1f}]"
    return None


# ---- single joint move: one joint moves, the rest stay put; the flange may rise but never drop ----
WRONG_WAY_SLACK_DEG = 0.2


@dataclass(frozen=True)
class JointGuard:
    joint: int                 # 1-based
    start_xyz: tuple
    target_deg: tuple
    bands: tuple
    min_z: float               # flange may never go below this (m)

    @classmethod
    def make(cls, start_xyz, start_deg, limits_deg, joint: int, delta_deg: float,
             floor_z: Optional[float] = None, max_delta_deg: float = MAX_ROTATION_DEG) -> "JointGuard":
        """floor_z: explicit lowest flange height for a deliberate descent; default start - 2 mm."""
        min_z = start_xyz[2] - DROP_TOL_M if floor_z is None else floor_z
        if min_z > start_xyz[2]:
            raise ValueError(f"floor {1000 * min_z:.1f} mm is above the start height {1000 * start_xyz[2]:.1f} mm")
        if not (1 <= joint <= len(limits_deg)):
            raise ValueError(f"joint must be 1..{len(limits_deg)}, got {joint}")
        if not (0 < abs(delta_deg) <= max_delta_deg):
            raise ValueError(f"move must be 0 < |delta| <= {max_delta_deg} deg, got {delta_deg}")
        i = joint - 1
        lo, hi = limits_deg[i]
        a0, a1 = start_deg[i], start_deg[i] + delta_deg
        if not (lo + LIMIT_CLEARANCE_DEG <= a1 <= hi - LIMIT_CLEARANCE_DEG):
            raise ValueError(f"target J{joint}={a1:.2f} deg outside [{lo + LIMIT_CLEARANCE_DEG}, "
                             f"{hi - LIMIT_CLEARANCE_DEG}]")
        if delta_deg > 0:
            band = (a0 - WRONG_WAY_SLACK_DEG, a1 + J1_OVERSHOOT_DEG)
        else:
            band = (a1 - J1_OVERSHOOT_DEG, a0 + WRONG_WAY_SLACK_DEG)
        bands = []
        for k, (a, (jlo, jhi)) in enumerate(zip(start_deg, limits_deg)):
            b = band if k == i else (a - OTHER_JOINT_TOL_DEG, a + OTHER_JOINT_TOL_DEG)
            bands.append(_cap(b, a, jlo, jhi))
        target = tuple(a1 if k == i else a for k, a in enumerate(start_deg))
        return cls(joint, tuple(start_xyz), target, tuple(bands), min_z)


def joint_violation(g: JointGuard, xyz, deg) -> Optional[str]:
    """Reason to e-stop now during a single-joint move, or None."""
    if xyz is None or deg is None:
        return "no reading from arm"
    z = xyz[2]
    if z < g.min_z:
        return f"flange at {1000 * z:.1f} mm, below floor {1000 * g.min_z:.1f} mm"
    for i, (a, (lo, hi)) in enumerate(zip(deg, g.bands), start=1):
        if not (lo <= a <= hi):
            return f"J{i}={a:.2f} deg outside allowed [{lo:.2f}, {hi:.2f}]"
    return None


# ---- gravity compensation (hand guiding): brake if floor, joint limit or runaway speed ----
GC_LIMIT_MARGIN_DEG = 0.5   # brake when a joint gets this close to a vendor limit
GC_MAX_VEL_RAD_S = 2.0      # ~115 deg/s; fast hand guiding reached 1.25 rad/s (2026-12-05)


def gc_violation(xyz, deg, vel, limits_deg, floor_z: float) -> Optional[str]:
    """Reason to leave gravity compensation (brakes on) now, or None."""
    if xyz is None or deg is None or vel is None:
        return "no reading from arm"
    if xyz[2] < floor_z:
        return f"flange at {1000 * xyz[2]:.1f} mm, below floor {1000 * floor_z:.1f} mm"
    for i, (a, (lo, hi)) in enumerate(zip(deg, limits_deg), start=1):
        if a < lo + GC_LIMIT_MARGIN_DEG or a > hi - GC_LIMIT_MARGIN_DEG:
            return f"J{i}={a:.2f} deg within {GC_LIMIT_MARGIN_DEG} deg of limit [{lo}, {hi}]"
    v = max(abs(x) for x in vel)
    if v > GC_MAX_VEL_RAD_S:
        return f"joint speed {v:.2f} rad/s above {GC_MAX_VEL_RAD_S}"
    return None


ESCAPE_SLACK_DEG = 0.1   # jitter allowed further into a limit when a session starts at that limit
NEAR_START_DEG = 3.0     # a joint starting this close to a limit may sag (gravity comp take-over) ...
END_STOP_GAP_DEG = 0.1   # ... to this far from the end stop before braking


def escape_limits(deg, limits_deg, margin_deg: float = None) -> list:
    """Limits for a session that starts at a joint limit: that end moves to the start angle (+ slack) so only
    motion AWAY from the limit is allowed; pushing further in still trips gc_violation. Other ends unchanged."""
    m = GC_LIMIT_MARGIN_DEG if margin_deg is None else margin_deg
    out = []
    for a, (lo, hi) in zip(deg, limits_deg):
        if a < lo + m:                                   # at/over the limit: only away from it
            lo2 = min(lo, a - m - ESCAPE_SLACK_DEG)
        elif a < lo + NEAR_START_DEG:                    # near it: may sag to END_STOP_GAP_DEG from the stop
            lo2 = lo - (m - END_STOP_GAP_DEG)
        else:
            lo2 = lo
        if a > hi - m:
            hi2 = max(hi, a + m + ESCAPE_SLACK_DEG)
        elif a > hi - NEAR_START_DEG:
            hi2 = hi + (m - END_STOP_GAP_DEG)
        else:
            hi2 = hi
        out.append([lo2, hi2])
    return out


# ---- joint sweep: chunked moves to each end of a joint's range, stopping early near the floor ----
def sweep_ends(limit, margin_deg: float) -> tuple:
    """Sweep end points: margin_deg inside each vendor limit."""
    lo, hi = limit
    return (lo + margin_deg, hi - margin_deg)


def sweep_chunks(a0: float, target: float, step_deg: float) -> list:
    """Intermediate targets from a0 to target, at most step_deg apart, ending exactly at target."""
    n = math.ceil(abs(target - a0) / step_deg) if step_deg > 0 else 0
    if n == 0:
        return []
    d = step_deg if target > a0 else -step_deg
    return [a0 + d * k for k in range(1, n)] + [target]


def height_ok_for_next(z_prev: float, z: float, floor_z: float, margin_m: float) -> bool:
    """True if the flange (now z, before the last chunk z_prev) should stay above floor + margin next chunk."""
    predicted = z + min(0.0, z - z_prev)
    return min(z, predicted) >= floor_z + margin_m


# ---- move completion from joint ANGLES (the SDK has no completion signal for non-blocking moves) ----
def is_settled(samples, target: float, window_s: float, still_deg: float, near_deg: float) -> bool:
    """samples: [(t, angle_deg), ...] oldest first. True if the angle stayed within still_deg over the
    last window_s seconds and is within near_deg of target."""
    if not samples or samples[-1][0] - samples[0][0] < window_s:
        return False
    t_last, a_last = samples[-1]
    recent = [a for t, a in samples if t >= t_last - window_s]
    return max(recent) - min(recent) <= still_deg and abs(a_last - target) <= near_deg


def hold_drift(start_deg: Sequence[float], deg: Sequence[float], tol_deg: float) -> Optional[str]:
    """Joint that moved more than tol_deg from start_deg while the arm should be holding, or None."""
    for i, (a0, a) in enumerate(zip(start_deg, deg), start=1):
        if abs(a - a0) > tol_deg:
            return f"J{i} moved {abs(a - a0):.2f} deg while holding (limit {tol_deg})"
    return None


def moved_since_stop(recorded_deg: Optional[Sequence[float]], deg: Sequence[float], tol_deg: float) -> Optional[str]:
    """Why the arm is not where the last controlled stop left it, or None.
    After such a move the controller may pull the arm back to its old target on brake release."""
    if recorded_deg is None:
        return "no recorded stop pose"
    for i, (a0, a) in enumerate(zip(recorded_deg, deg), start=1):
        if abs(a - a0) > tol_deg:
            return f"J{i} is {a - a0:+.2f} deg from the last controlled stop"
    return None
