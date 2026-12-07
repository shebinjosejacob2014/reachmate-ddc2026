"""Simulated AIRBOT P7 client for testing the session code without the arm (same calls as arm_p7_sdk.AirbotClient).

Behaviour taken from measurements on the event arm (2026-12-06, logs/smooth, logs/touch):
  - servo streaming: the joints follow the last setpoint as a pure DELAY_S delay (fit residual 0.03 deg at 8 deg/s),
    each joint limited to SPEED_CAP_DEG_S (the arm stopped following between 8 and 11.4 deg/s commanded)
  - servo setpoints are clamped to the SDK command limits (J4 >= -139.77 deg on this arm)
  - efforts: constant rest level + noise (sigma ~0.03); inject_touch() adds the measured touch shape
  - e-stop latches; switch_controller is refused while e-stopped (as on the arm)
Planned moves (planning_control) complete as a straight joint line at the requested speed scale.
"""
from __future__ import annotations

import math
import threading
import time
from collections import deque
from dataclasses import dataclass
from typing import List, Optional

DELAY_S = 0.14            # 0.125 s at 8 deg/s, ~0.15 s at 18 deg/s
SPEED_CAP_DEG_S = 22.0     # at controller setting 1.05: follows 18 deg/s (at 0.6 it capped near 10)
SDK_CMD_LIMITS_DEG = [(-169.77, 169.77), (-147.77, 47.77), (-169.77, 169.77), (-139.77, 9.77), (-169.77, 169.77),
                      (-44.77, 44.77), (-89.77, 69.77)]
EFFORT_REST = [-0.24, 4.6, -0.12, -4.47, 0.1, 0.2, 0.0]
EFFORT_NOISE = 0.015       # measured rest sigma per joint 0.012-0.017 (logs/touch, first 2 s)
PLAN_MAX_DEG_S = 180.0          # planning speed at scale 1.0


@dataclass
class _JS:
    angles: list
    velocities: list
    efforts: list


@dataclass
class _SS:
    service_state: bool
    fsm_state: str
    controller_state: str
    valid: bool = True


@dataclass
class _Pose:
    position: tuple
    orientation: tuple


@dataclass
class _Motor:
    error_ids: list


class SimClient:
    def __init__(self, deg: Optional[List[float]] = None, delay_s: float = DELAY_S,
                 speed_cap: float = SPEED_CAP_DEG_S, seed: int = 0):
        import random

        self.q = list(deg or [90.0, -47.0, 0.0, -57.0, 90.0, -40.0, 0.0])
        self.delay_s, self.speed_cap = delay_s, speed_cap
        self.fsm = "IDLE"
        self.controller = "idle"
        self.estopped = False
        self.estop_count = 0
        self.cmds = deque()                 # (t, setpoint)
        self.plan = None                    # (t0, start, goal, duration)
        self.touch = None                   # (t0, peak) on J2
        self.rng = random.Random(seed)
        self.lock = threading.Lock()
        self.t_last = time.monotonic()
        self.log: list = []

    # ---------- context ----------
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    # ---------- simulation ----------
    def _advance(self) -> None:
        now = time.monotonic()
        dt = max(0.0, now - self.t_last)
        self.t_last = now
        if self.estopped or self.fsm in ("IDLE", "GRAVITY_COMPENSATION"):
            return
        if self.fsm == "PLANNING_CONTROL" and self.plan:
            t0, a, b, dur = self.plan
            f = min(1.0, (now - t0) / dur) if dur > 0 else 1.0
            self.q = [x + (y - x) * f for x, y in zip(a, b)]
            if f >= 1.0:
                self.plan = None
            return
        if self.fsm == "SERVO_CONTROL":
            target = None
            while self.cmds and self.cmds[0][0] <= now - self.delay_s:
                target = self.cmds.popleft()[1]
                self._target = target
            target = getattr(self, "_target", None)
            if target is None:
                return
            step = self.speed_cap * dt
            self.q = [x + max(-step, min(step, t - x)) for x, t in zip(self.q, target)]

    # ---------- SDK surface ----------
    def get_arm_joint_state(self):
        with self.lock:
            self._advance()
            eff = [e + self.rng.gauss(0, EFFORT_NOISE) for e in EFFORT_REST]
            if self.touch:
                t0, peak = self.touch
                el = time.monotonic() - t0
                if el < 0.5:
                    eff[1] += -peak * math.sin(math.pi * el / 0.5)
                elif el < 1.5:
                    eff[1] += 0.3 * (1.5 - el)
                else:
                    self.touch = None
            return _JS(angles=[math.radians(a) for a in self.q], velocities=[0.0] * 7, efforts=eff)

    def get_end_pose(self):
        from reachmate.motion.p7_kinematics import fk_points

        with self.lock:
            self._advance()
            return _Pose(position=tuple(fk_points(self.q)["flange"]), orientation=(0.0, 0.0, 0.0, 1.0))

    def get_service_state(self):
        with self.lock:
            self._advance()
            return _SS(True, "EMERGENCY_STOPPED" if self.estopped else self.fsm, self.controller)

    def get_arm_motor_state(self):
        return _Motor(error_ids=[0] * 7)

    def acquire_control(self, lease_ms=15000, renew_period_s=5.0) -> bool:
        return True

    def release_control(self) -> None:
        pass

    def switch_controller(self, controller, timeout_ms: int = 1000) -> bool:
        with self.lock:
            if self.estopped:
                return False
            name = getattr(controller, "name", str(controller))
            self.controller = name
            self.fsm = {"idle": "IDLE", "servo_control": "SERVO_CONTROL",
                        "planning_control": "PLANNING_CONTROL"}.get(name, "IDLE")
            self.cmds.clear()
            self._target = None
            self.plan = None
            return True

    def set_arm_speed(self, speeds) -> bool:
        return True

    def move_joint(self, pos_rad, options=None, timeout_ms: int = 1000) -> bool:
        with self.lock:
            if self.estopped:
                return False
            self._advance()
            deg = [math.degrees(a) for a in pos_rad]
            if self.fsm == "SERVO_CONTROL":
                deg = [min(hi, max(lo, d)) for d, (lo, hi) in zip(deg, SDK_CMD_LIMITS_DEG)]   # SDK clamp
                self.cmds.append((time.monotonic(), deg))
                return True
            if self.fsm == "PLANNING_CONTROL":
                if self.plan is not None:
                    return False            # a running planned move cannot be pre-empted (measured)
                scale = getattr(options, "velocity_scaling_factor", 0.05) or 0.05
                span = max(abs(b - a) for a, b in zip(self.q, deg))
                self.plan = (time.monotonic(), list(self.q), deg, span / (PLAN_MAX_DEG_S * scale))
                return True
            return False

    def set_arm_emergency_stop(self, on: bool) -> bool:
        with self.lock:
            self.estopped = bool(on)
            if on:
                self.estop_count += 1
                self.fsm = "EMERGENCY_STOPPED"
                self.cmds.clear()
                self.plan = None
            else:
                self.fsm = "IDLE"
            return True

    def enter_gravity_compensation_mode(self, timeout_ms: int = 1000) -> bool:
        self.fsm = "GRAVITY_COMPENSATION"
        return True

    # ---------- test helpers ----------
    def inject_touch(self, peak: float = 2.5) -> None:
        """A tap on the gripper: J2 effort dips by `peak` over 0.5 s, then a small residual (measured shape)."""
        with self.lock:
            self.touch = (time.monotonic(), peak)

    def creep(self, joint: int, deg: float) -> None:
        """Brake creep while parked (measured 0.65 deg on J2 after ~1 h)."""
        with self.lock:
            self.q[joint] += deg
