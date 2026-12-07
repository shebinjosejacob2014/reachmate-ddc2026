"""Numerical IK for the P7 + G2P: gripper TCP at a point, gripper axis along a direction (damped least squares).

Pure numpy on top of p7_kinematics (FK validated on the real arm). J7 (gripper roll) is held at the seed value.
"""
from __future__ import annotations

from typing import Optional, Sequence

import numpy as np

from reachmate.motion.p7_kinematics import fk_points

AXIS_WEIGHT_M = 0.10      # 1 rad of axis error costs as much as 10 cm of position error
DAMPING = 1e-6            # (m/deg)^2: Jacobian entries are ~5 mm per degree
STEP_DEG = 0.05           # finite-difference step
MAX_STEP_DEG = 5.0        # per iteration, per joint
ITERS = 200
POS_TOL_M = 0.005
ANG_TOL_DEG = 15.0
FREE = (0, 1, 2, 3, 4, 5)  # joints the solver moves
CONV_POS_M = 0.0005       # early exit when this accurate (well inside POS_TOL / ANG_TOL)
CONV_ANG_DEG = 0.5


def gripper_axis(deg: Sequence[float]) -> np.ndarray:
    k = fk_points(deg)
    ax = k["fingertips"] - k["flange"]
    return ax / np.linalg.norm(ax)


def _residual(deg, target, axis) -> np.ndarray:
    k = fk_points(deg)
    ax = k["fingertips"] - k["flange"]
    ax = ax / np.linalg.norm(ax)
    return np.concatenate([k["tool"] - target, AXIS_WEIGHT_M * (ax - axis)])


def _errors(deg, target, axis):
    pos = float(np.linalg.norm(fk_points(deg)["tool"] - target))
    ang = float(np.degrees(np.arccos(np.clip(gripper_axis(deg) @ axis, -1, 1))))
    return pos, ang


def _clip(q, ranges):
    return np.array([min(max(a, lo), hi) for a, (lo, hi) in zip(q, ranges)])


def _solve_one(seed, target, axis, ranges, ref=None, reg=0.0):
    """Damped least squares; with ref, also pulls the redundant DOF toward the reference posture
    (extra residual reg * (q - ref) per free joint, metres per degree)."""
    q = _clip(np.asarray(seed, float), ranges)
    refv = None if ref is None else np.asarray(ref, float)

    def res_of(qq):
        r0 = _residual(qq, target, axis)
        if refv is None or reg <= 0:
            return r0
        return np.concatenate([r0, reg * (qq[list(FREE)] - refv[list(FREE)])])

    for _ in range(ITERS):
        if refv is None or reg <= 0:                         # converged: stop early (saves most iterations)
            pe, ae = _errors(q, target, axis)
            if pe < CONV_POS_M and ae < CONV_ANG_DEG:
                break
        r = res_of(q)
        J = np.zeros((len(r), len(FREE)))
        for c, j in enumerate(FREE):
            dq = q.copy(); dq[j] += STEP_DEG
            J[:, c] = (res_of(dq) - r) / STEP_DEG
        step = -np.linalg.solve(J.T @ J + DAMPING * np.eye(len(FREE)), J.T @ r)
        step = np.clip(step, -MAX_STEP_DEG, MAX_STEP_DEG)
        q_new = q.copy(); q_new[list(FREE)] += step
        q = _clip(q_new, ranges)
        if np.abs(step).max() < (1e-2 if (refv is not None and reg > 0) else 1e-3):
            break
    return q


def solve(target, axis, ranges, seeds, ref=None, reg: float = 0.0, first_ok: bool = True) -> Optional[tuple]:
    """Best (deg, pos_err_m, ang_err_deg) over the seeds that meets the tolerances, or None.
    With ref (a posture) the solver prefers the solution closest to it (natural posture, small swings):
    regularised in the iterations by `reg` and ranked by distance to ref."""
    target, axis = np.asarray(target, float), np.asarray(axis, float) / np.linalg.norm(axis)
    best = None
    if ref is not None and first_ok:                         # the reference posture first; others only if it fails
        res = solve(target, axis, ranges, [ref], ref=ref, reg=reg, first_ok=False)
        if res is not None:
            return res
    for s in seeds:
        q = _solve_one(s, target, axis, ranges, ref, reg)
        if ref is not None and reg > 0:                      # polish without the pull: exact pose, same branch
            q = _solve_one(q, target, axis, ranges)
        pos, ang = _errors(q, target, axis)
        if pos <= POS_TOL_M and ang <= ANG_TOL_DEG:
            anchor = np.asarray(ref if ref is not None else s, float)
            cost = pos + AXIS_WEIGHT_M * np.radians(ang) + 1e-4 * float(np.abs(q - anchor).sum())
            if ref is not None:
                cost += 1e-3 * float(np.max(np.abs(q - anchor)))   # prefer the smallest single-joint swing
            if best is None or cost < best[0]:
                best = (cost, [float(v) for v in q], pos, ang)
    return None if best is None else best[1:]
