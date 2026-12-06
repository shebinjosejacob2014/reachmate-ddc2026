"""Setpoint generator for streamed (servo) joint control: straight line in joint space, speed and acceleration limited.

Pure logic, no SDK. One call to step() advances the commanded joints by one cycle:
  - toward `goal` along the straight joint-space line from the current command (the same lines the motion
    planner checks with split()/path_problem), the largest joint moving at <= vmax, accelerating at <= amax and
    braking so it arrives at rest;
  - goal None = stop: brake at amax along the current direction of travel and come to rest.
A new goal at any time re-aims from the current command; speed carries over, so motion stays continuous.

step_smooth() is the S-curve version used for motion near people: acceleration itself is rate-limited (jerk
<= jmax), so speed-up, slow-down and the gentle stop have no jolt; braking accounts for the jerk ramp.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

ARRIVE_DEG = 0.02
STOP_SPEED = 0.05       # deg/s: below this a stop is complete


@dataclass(frozen=True)
class TrajState:
    q: Tuple[float, ...]          # commanded joints, deg
    speed: float = 0.0            # deg/s of the largest-moving joint along `direction`
    direction: Tuple[float, ...] = ()   # unit vector (max-norm 1) of the current travel, joint space
    acc: float = 0.0              # deg/s^2 along `direction` (step_smooth only)


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _maxabs(v) -> float:
    return max((abs(x) for x in v), default=0.0)


def stopping_distance(speed: float, amax: float) -> float:
    return speed * speed / (2.0 * amax) if amax > 0 else math.inf


def step(s: TrajState, goal: Optional[Sequence[float]], dt: float, vmax: float, amax: float) -> TrajState:
    """Advance one cycle. vmax deg/s, amax deg/s^2, both for the largest-moving joint."""
    if goal is None:                                       # stop: brake along the current direction
        if s.speed <= 0.0 or not s.direction:
            return TrajState(q=s.q)
        v = max(0.0, s.speed - amax * dt)
        d = 0.5 * (s.speed + v) * dt
        q = tuple(x + d * u for x, u in zip(s.q, s.direction))
        return TrajState(q=q, speed=v, direction=s.direction if v > 0 else ())
    goal = tuple(float(g) for g in goal)
    err = _sub(goal, s.q)
    dist = _maxabs(err)
    if dist <= ARRIVE_DEG and s.speed <= amax * dt:
        return TrajState(q=goal)
    u = tuple(e / dist for e in err) if dist > 0 else s.direction
    # speed allowed now: accelerate, cap at vmax, and never more than lets us stop exactly at the goal
    # discrete braking bound: after this step (avg-speed integration) the rest must allow stopping at amax
    rest = max(0.0, dist - 0.5 * s.speed * dt)
    v_brake = amax * (-dt + math.sqrt(dt * dt + 2.0 * rest / amax))
    v = min(vmax, s.speed + amax * dt, v_brake)
    v = max(v, s.speed - amax * dt, 0.0) if v < s.speed else v      # never decelerate faster than amax
    d = min(dist, 0.5 * (s.speed + v) * dt)
    q = tuple(x + d * ui for x, ui in zip(s.q, u))
    if d >= dist:
        return TrajState(q=goal)
    return TrajState(q=q, speed=v, direction=u)


def time_to_reach(dist: float, vmax: float, amax: float) -> float:
    """Rest-to-rest time for a trapezoidal profile over `dist` deg."""
    if dist <= 0:
        return 0.0
    d_acc = vmax * vmax / amax
    if dist >= d_acc:
        return 2.0 * vmax / amax + (dist - d_acc) / vmax
    return 2.0 * math.sqrt(dist / amax)


def braking_speed(rest: float, amax: float, jmax: float) -> float:
    """Highest speed from which an S-curve brake (accel ramp at jmax, then amax) stops within `rest` deg.
    Conservative: v^2/(2A) + v*A/(2J) <= rest."""
    if rest <= 0:
        return 0.0
    k = amax / (2.0 * jmax)
    return amax * (-k + math.sqrt(k * k + 2.0 * rest / amax))


def step_smooth(s: TrajState, goal: Optional[Sequence[float]], dt: float, vmax: float, amax: float,
                jmax: float) -> TrajState:
    """S-curve step: |speed| <= vmax, |acc| <= amax, |d acc/dt| <= jmax (largest-moving joint)."""
    if goal is None:
        if (s.speed <= 0.0 and s.acc >= 0.0) or not s.direction:
            return TrajState(q=s.q)
        u, dist, v_des = s.direction, math.inf, 0.0
    else:
        goal = tuple(float(g) for g in goal)
        err = _sub(goal, s.q)
        dist = _maxabs(err)
        if dist <= ARRIVE_DEG and s.speed <= amax * dt:
            return TrajState(q=goal)
        u = tuple(e / dist for e in err) if dist > 0 else s.direction
        v_des = min(vmax, braking_speed(dist - s.speed * dt, amax, jmax))
    dv = v_des - s.speed                                # time-optimal jerk-limited speed tracking:
    a_des = math.copysign(min(amax, math.sqrt(2.0 * jmax * abs(dv))), dv)   # accel reaches 0 as speed arrives
    a = s.acc + max(-jmax * dt, min(jmax * dt, a_des - s.acc))
    v = max(0.0, min(vmax, s.speed + a * dt))
    if goal is None and v < STOP_SPEED:              # finish the stop (exponential tail otherwise)
        v = 0.0
    if v == 0.0 and a < 0.0:
        a = 0.0
    d = 0.5 * (s.speed + v) * dt
    if goal is not None and d >= dist:
        return TrajState(q=goal)
    q = tuple(x + d * ui for x, ui in zip(s.q, u))
    if goal is None and v == 0.0:
        return TrajState(q=q)
    return TrajState(q=q, speed=v, direction=u, acc=a)
