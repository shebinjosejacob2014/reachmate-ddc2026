"""Streamed joint control for the AIRBOT P7 (servo_control): motion we generate ourselves and can stop at any time.

Why: in planning_control a running move cannot be cancelled except by e-stop (new move and switch-to-idle are both
refused). In servo_control the SDK keeps one latest-wins stream; we send a setpoint every cycle, so stopping is
just braking our own setpoints to rest (servo_traj). Sending must never pause while in servo mode (the server
latches a stream-loss error), so one thread does all arm I/O at RATE_HZ.

Per cycle (on MEASURED joints): tracking error, the caller's guard, a lost reading -> e-stop or gentle stop.
  guard(q_cmd, q_meas) -> None | ("stop", reason) | ("estop", reason)
"""
from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence

from reachmate.motion.servo_traj import TrajState, step_smooth

RATE_HZ = 50.0
TRACK_DEG = 1.5              # measured vs commanded, any joint -> e-stop (arm not following / blocked) ...
TRACK_LAG_S = 0.2            # ... plus the normal lag at speed: the arm trails ~0.13 s (measured 2026-12-06)
SERVO_SPEED_RAD_S = 1.05     # controller speed setting: at 0.6 the arm fell behind above ~10 deg/s;
                             # at 1.05 it follows 18 deg/s with ~0.15 s lag (measured 2026-12-06, logs/smooth)
EFF = [8.0] * 7              # current threshold, as the vendor examples
VMAX_LIMIT_DEG_S = 20.0
AMAX_LIMIT_DEG_S2 = 40.0
JERK_PER_ACC = 4.0           # jerk limit = this x accel limit: accel ramps up/down in 0.25 s (S-curve, no jolt)
HOLD_START_S = 1.0           # stream the start pose this long and verify nothing moves before any motion
HOLD_START_TOL_DEG = 0.3


@dataclass
class Status:
    q_cmd: List[float] = field(default_factory=list)
    q_meas: List[float] = field(default_factory=list)
    efforts: List[float] = field(default_factory=list)
    t_meas: float = 0.0
    arrived: bool = False
    stop_reason: Optional[str] = None     # gentle stop happened (arm at rest, still streaming, still usable)
    fault: Optional[str] = None           # e-stop happened (session dead)
    cycles: int = 0
    late_cycles: int = 0


class ServoSession:
    """with ServoSession(c, guard, estop_fn, log) as s: s.goto(goal, vmax, amax); s.wait(...)"""

    def __init__(self, c, guard: Optional[Callable] = None, estop_fn: Optional[Callable] = None, log=None,
                 record_fn: Optional[Callable] = None, shadow: bool = False):
        self.c = c
        self.guard = guard
        self.estop_fn = estop_fn
        self.log = log
        self.record_fn = record_fn
        self.lock = threading.Lock()
        self.stop_evt = threading.Event()
        self.st = Status()
        self.traj: Optional[TrajState] = None
        self.goal: Optional[List[float]] = None
        self.vmax, self.amax, self.jmax = 5.0, 10.0, 40.0
        self.thread = threading.Thread(target=self._run, daemon=True)
        self._switched = False
        self.trace = None            # list -> (t, q_cmd, q_meas) appended every cycle (diagnosis)
        self.shadow = shadow         # new/changed checks: log "would e-stop" + gentle stop instead of e-stop
        self.servo_speed = SERVO_SPEED_RAD_S
        self.shadow_events: list = []
        self.rate_hz = RATE_HZ

    # ---------- lifecycle ----------
    def __enter__(self):
        from arm_p7_sdk import Controller

        js = self.c.get_arm_joint_state()
        if js is None:
            raise RuntimeError("no joint reading")
        q0 = [math.degrees(a) for a in js.angles]
        if self.guard:                       # a bad START pose: refuse to start - nothing moves, no e-stop
            v = self.guard(list(q0), list(q0))
            if v:
                raise RuntimeError(f"servo start refused (arm stays braked, no e-stop): {v[1]}")
        if not self.c.switch_controller(Controller.servo_control, timeout_ms=5000):
            raise RuntimeError("switch to servo_control failed")
        self._switched = True
        self.c.set_arm_speed([self.servo_speed] * 7)
        self.traj = TrajState(q=tuple(q0))
        self.goal = list(q0)
        self.st.q_cmd, self.st.q_meas = list(q0), list(q0)
        self.thread.start()
        t_end = time.monotonic() + HOLD_START_S
        while time.monotonic() < t_end:
            time.sleep(0.05)
            with self.lock:
                fault, qm = self.st.fault, list(self.st.q_meas)
            if fault:
                raise RuntimeError(f"servo start: {fault}")
            if max(abs(a - b) for a, b in zip(qm, q0)) > HOLD_START_TOL_DEG:
                self._fault(f"moved {max(abs(a - b) for a, b in zip(qm, q0)):.2f} deg while holding the start pose")
                raise RuntimeError("servo start: arm moved while holding")
        self._info("servo streaming at %.0f Hz, start pose held", self.rate_hz)
        return self

    def __exit__(self, *exc):
        from arm_p7_sdk import Controller

        if self.thread.is_alive() and not self.st.fault:
            self.stop("session end")
            self.wait(timeout_s=10.0)
            time.sleep(0.3)                       # keep streaming the rest pose briefly
        self.stop_evt.set()
        self.thread.join(timeout=2.0)
        if self._switched and not self.st.fault:
            try:
                self.c.switch_controller(Controller.idle, timeout_ms=5000)
                if self.record_fn:
                    time.sleep(0.5)
                    self.record_fn(self.c)      # controlled stop: remember the pose for require_not_moved
            except Exception as e:  # noqa: BLE001 - cleanup must not raise
                self._err("switch to idle at session end raised: %s", e)

    # ---------- commands (any thread) ----------
    def goto(self, goal: Sequence[float], vmax: float, amax: float, jmax: Optional[float] = None) -> None:
        """S-curve move: speed <= vmax, accel <= amax, jerk <= jmax (default JERK_PER_ACC x amax)."""
        if not (0 < vmax <= VMAX_LIMIT_DEG_S and 0 < amax <= AMAX_LIMIT_DEG_S2):
            raise ValueError(f"vmax 0..{VMAX_LIMIT_DEG_S} deg/s, amax 0..{AMAX_LIMIT_DEG_S2} deg/s^2")
        with self.lock:
            if self.st.fault:
                raise RuntimeError(f"session faulted: {self.st.fault}")
            self.goal, self.vmax, self.amax = [float(g) for g in goal], vmax, amax
            self.jmax = jmax if jmax else JERK_PER_ACC * amax
            self.st.arrived, self.st.stop_reason = False, None

    def stop(self, reason: str) -> None:
        with self.lock:
            if self.goal is not None:
                self._warn("GENTLE STOP: %s", reason)
            self.goal = None
            self.st.stop_reason = self.st.stop_reason or reason

    def wait(self, timeout_s: float) -> str:
        """Block until arrived / stopped at rest / fault. Returns 'arrived', 'stopped', 'fault' or 'timeout'."""
        t_end = time.monotonic() + timeout_s
        while time.monotonic() < t_end:
            with self.lock:
                st, tr, goal = self.st, self.traj, self.goal
                if st.fault:
                    return "fault"
                if goal is not None and st.arrived:
                    return "arrived"
                if goal is None and tr is not None and tr.speed == 0.0:
                    return "stopped"
            time.sleep(0.02)
        return "timeout"

    def status(self) -> Status:
        with self.lock:
            return Status(**{k: (list(v) if isinstance(v, list) else v) for k, v in self.st.__dict__.items()})

    # ---------- streaming thread ----------
    def _run(self) -> None:
        from arm_p7_sdk import JointMoveOptions

        opts = JointMoveOptions(eff=list(EFF), blocking=False)
        dt = 1.0 / self.rate_hz
        v_recent, decay = 0.0, math.exp(-dt / 0.5)
        t_next = time.monotonic()
        try:
            while not self.stop_evt.is_set():
                js = self.c.get_arm_joint_state()
                if js is None:
                    self._fault("no joint reading")
                    return
                q_meas = [math.degrees(a) for a in js.angles]
                with self.lock:
                    goal, vmax, amax, jmax, tr = self.goal, self.vmax, self.amax, self.jmax, self.traj
                track = max(abs(a - b) for a, b in zip(q_meas, tr.q))
                v_recent = max(tr.speed, v_recent * decay)        # lag persists briefly while slowing down
                allowed = TRACK_DEG + TRACK_LAG_S * v_recent
                verdict = None
                if track > allowed:
                    verdict = ("estop", f"tracking error {track:.2f} deg (allowed {allowed:.2f} at {v_recent:.1f} deg/s)")
                elif self.guard:
                    verdict = self.guard(list(tr.q), q_meas)
                if verdict:
                    level, why = verdict
                    if level == "estop":
                        if not self.shadow:
                            self._fault(why)
                            return
                        if goal is not None:                     # shadow: record, then stop gently instead
                            self.shadow_events.append((time.monotonic(), why))
                            self._warn("WOULD E-STOP (shadow mode, gentle stop instead): %s", why)
                    if goal is not None:
                        self.stop(why)
                        goal = None
                tr = step_smooth(tr, goal, dt, vmax, amax, jmax)
                if not self.c.move_joint([math.radians(a) for a in tr.q], opts):
                    self._fault("servo setpoint rejected")
                    return
                now = time.monotonic()
                with self.lock:
                    self.traj = tr
                    self.st.q_cmd, self.st.q_meas = list(tr.q), q_meas
                    self.st.efforts, self.st.t_meas = list(js.efforts), now
                    self.st.cycles += 1
                    if self.trace is not None:
                        self.trace.append((now, tuple(tr.q), tuple(q_meas)))
                    if goal is not None and list(tr.q) == list(goal) and tr.speed == 0.0 and tr.acc == 0.0:
                        self.st.arrived = True
                t_next += dt
                sleep = t_next - time.monotonic()
                if sleep > 0:
                    time.sleep(sleep)
                else:
                    with self.lock:
                        self.st.late_cycles += 1
                    t_next = time.monotonic()
        except Exception as e:  # noqa: BLE001 - any failure in the stream -> e-stop
            self._fault(f"servo thread raised: {e}")

    # ---------- helpers ----------
    def _fault(self, why: str) -> None:
        with self.lock:
            if self.st.fault:
                return
            self.st.fault = why
        if self.estop_fn:
            self.estop_fn(self.c, why)

    def _info(self, *a):
        if self.log:
            self.log.info(*a)

    def _warn(self, *a):
        if self.log:
            self.log.warning(*a)

    def _err(self, *a):
        if self.log:
            self.log.error(*a)
