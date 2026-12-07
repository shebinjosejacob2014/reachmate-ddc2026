"""Collision checks and random waypoint plans for the P7, based on the validated kinematic model.

A joint move (PTP) interpolates all joints together, so a segment is checked at evenly spaced
points of the straight line in joint space. Table = z 0 (arm bolted on the table).
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import List, Optional, Sequence

from reachmate.motion.p7_kinematics import capsules, min_capsule_height, self_clearance, tool_point


@dataclass(frozen=True)
class Limits:
    safe_range_deg: Sequence[Sequence[float]]
    table_clearance_m: float = 0.05     # every moving link surface at least this far above the table
    self_clearance_m: float = 0.03      # non-neighbouring links at least this far apart
    tool_radius_m: tuple = (0.18, 0.55)  # tool point distance from the base axis
    tool_max_z_m: float = 0.70
    max_step_deg: float = 45.0          # largest joint change per segment (keeps paths short)
    samples_per_segment: int = 40
    amplitude: Sequence[float] = field(default=(40, 25, 30, 35, 60, 30, 50))  # random spread per joint
    # Clear space ((x_lo, x_hi), (y_lo, y_hi), z_top) in m, base frame: every moving part's surface stays inside
    box_m: Optional[tuple] = None


def part_extents(deg: Sequence[float]) -> tuple:
    """(lo xyz, hi xyz) over the surfaces of all moving parts (capsules except the fixed column)."""
    caps = [c for c in capsules(deg) if c[0] != "column"]
    lo = [min(min(a[i], b[i]) - r for _, a, b, r in caps) for i in range(3)]
    hi = [max(max(a[i], b[i]) + r for _, a, b, r in caps) for i in range(3)]
    return lo, hi


def box_problem(deg: Sequence[float], box: tuple) -> Optional[str]:
    (x_lo, x_hi), (y_lo, y_hi), z_top = box
    lo, hi = part_extents(deg)
    for name, v, ok in (("left/right", lo[0], lo[0] >= x_lo), ("left/right", hi[0], hi[0] <= x_hi),
                        ("behind", lo[1], lo[1] >= y_lo), ("front", hi[1], hi[1] <= y_hi),
                        ("top", hi[2], hi[2] <= z_top)):
        if not ok:
            return f"outside clear box ({name} wall): a part reaches {1000 * v:.0f} mm"
    return None



def config_problem(deg: Sequence[float], lim: Limits) -> Optional[str]:
    """Why this configuration is not allowed, or None."""
    for i, (a, (lo, hi)) in enumerate(zip(deg, lim.safe_range_deg), start=1):
        if not (lo <= a <= hi):
            return f"J{i}={a:.1f} outside safe range [{lo}, {hi}]"
    low = min_capsule_height(deg)
    if low < lim.table_clearance_m:
        worst = min(capsules(deg)[1:], key=lambda c: min(c[1][2], c[2][2]) - c[3])[0]
        return f"{worst} only {1000 * low:.0f} mm above table (need {1000 * lim.table_clearance_m:.0f})"
    if lim.box_m is not None:
        why = box_problem(deg, lim.box_m)
        if why:
            return why
    gap = self_clearance(deg)
    if gap < lim.self_clearance_m:
        return f"self clearance {1000 * gap:.0f} mm (need {1000 * lim.self_clearance_m:.0f})"
    t = tool_point(deg)
    r = math.hypot(t[0], t[1])
    if not (lim.tool_radius_m[0] <= r <= lim.tool_radius_m[1]):
        return f"tool {1000 * r:.0f} mm from base axis (allowed {lim.tool_radius_m})"
    if t[2] > lim.tool_max_z_m:
        return f"tool {1000 * t[2]:.0f} mm high (max {1000 * lim.tool_max_z_m:.0f})"
    return None


def path_problem(start: Sequence[float], end: Sequence[float], lim: Limits) -> Optional[str]:
    """Why the joint-space straight line start->end is not allowed, or None."""
    step = max(abs(b - a) for a, b in zip(start, end))
    if step > lim.max_step_deg:
        return f"segment too long ({step:.0f} deg > {lim.max_step_deg})"
    n = lim.samples_per_segment
    for k in range(n + 1):
        s = k / n
        q = [a + (b - a) * s for a, b in zip(start, end)]
        why = config_problem(q, lim)
        if why:
            return f"at {100 * s:.0f}% of segment: {why}"
    return None


def _sample_near(rng: random.Random, prev: Sequence[float], home: Sequence[float], lim: Limits) -> List[float]:
    q = []
    for a, h, amp, (lo, hi) in zip(prev, home, lim.amplitude, lim.safe_range_deg):
        lo_k, hi_k = max(lo, h - amp, a - lim.max_step_deg), min(hi, h + amp, a + lim.max_step_deg)
        q.append(round(rng.uniform(lo_k, hi_k), 2) if lo_k < hi_k else round(a, 2))
    return q


def random_plan(rng: random.Random, home: Sequence[float], lim: Limits, n_waypoints: int,
                max_tries: int = 5000) -> List[List[float]]:
    """n_waypoints random configurations; every segment from home onward passes path_problem."""
    if config_problem(home, lim):
        raise ValueError(f"home not allowed: {config_problem(home, lim)}")
    plan, prev = [], list(home)
    for _ in range(max_tries):
        if len(plan) == n_waypoints:
            return plan
        q = _sample_near(rng, prev, home, lim)
        if path_problem(prev, q, lim) is None:
            plan.append(q)
            prev = q
    raise RuntimeError(f"only {len(plan)} of {n_waypoints} waypoints found in {max_tries} tries")


def including(lim: Limits, deg: Sequence[float]) -> Limits:
    """Copy of lim whose joint ranges and tool workspace are stretched just enough to contain deg,
    so a move may start from a pose slightly outside and come back in. Clearances are not relaxed."""
    from dataclasses import replace
    rng = [[min(lo, a), max(hi, a)] for a, (lo, hi) in zip(deg, lim.safe_range_deg)]
    t = tool_point(deg)
    r = math.hypot(t[0], t[1])
    box = lim.box_m
    if box is not None:
        lo, hi = part_extents(deg)
        (x_lo, x_hi), (y_lo, y_hi), z_top = box
        box = ((min(x_lo, lo[0]), max(x_hi, hi[0])), (min(y_lo, lo[1]), max(y_hi, hi[1])), max(z_top, hi[2]))
    return replace(lim, safe_range_deg=rng, tool_max_z_m=max(lim.tool_max_z_m, float(t[2])),
                   tool_radius_m=(min(lim.tool_radius_m[0], r), max(lim.tool_radius_m[1], r)), box_m=box)


def wide_limits(joint_limits_deg: Sequence[Sequence[float]], margin_deg: float,
                sdk_clamp: Optional[dict] = None) -> Limits:
    """Vendor joint limits minus margin, no workspace box; table and self clearances unchanged.
    sdk_clamp: {joint index (0-based): (lo or None, hi or None)} for clamps the SDK applies on top."""
    rng = []
    for i, (lo, hi) in enumerate(joint_limits_deg):
        lo_m, hi_m = lo + margin_deg, hi - margin_deg
        c_lo, c_hi = (sdk_clamp or {}).get(i, (None, None))
        rng.append([max(lo_m, c_lo) if c_lo is not None else lo_m, min(hi_m, c_hi) if c_hi is not None else hi_m])
    return Limits(safe_range_deg=rng, tool_radius_m=(0.0, 10.0), tool_max_z_m=10.0,
                  amplitude=(150, 90, 90, 70, 150, 40, 75))
