"""Safety layer. Every arm motion must be approved here first.

Rules (from the project spec):
  1. No motion while the tracked wrist is within `wrist_target_min_dist_m` of the target,
     or inside the arm workspace; motion only when the hand is in the rest zone.
  2. No motion (and freeze) if the person is lost or the newest vision frame is older
     than `max_frame_age_s`.
  3. Speed <= speed_cap whenever a person may be present (hard ceiling 70; operator raised it
     from the spec's 30 on 2026-11-25 because <=50 visibly stutters on the 280). Bench mode
     (no person, vision off) may use bench_speed_cap (hard ceiling 100).
  4. Target coordinates must lie inside the approved workspace box and above min height.
  5. Emergency stop latches: once triggered, all motion is refused until the process restarts.
  6. (Operator confirmation before first move of a phase is handled by the tools/UI.)

Rules 1-2 need vision. Until the camera exists (Phase 1-3), tools run in an explicit
"bench mode" with no person present; that mode must be requested by the caller and is logged.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Optional, Sequence

HARD_SPEED_CEILING = 70        # person may be present. Raised 30->70 by operator 2026-11-25 (spec said 30)
HARD_BENCH_SPEED_CEILING = 100  # bench mode only (no person, vision off); approved 2026-11-25


class SafetyViolation(Exception):
    """Raised when a motion request breaks a safety rule. The motion must not be sent."""


@dataclass
class VisionState:
    """Latest vision snapshot, all positions in arm base frame, metres."""
    timestamp: float                       # time.monotonic() of the frame capture
    person_present: bool
    wrist_xyz: Optional[Sequence[float]] = None
    wrist_in_rest_zone: bool = False
    wrist_in_workspace: bool = False


@dataclass
class SafetyConfig:
    speed_cap: int
    joint_limits_deg: Sequence[Sequence[float]]
    joint_margin_deg: float
    wrist_target_min_dist_m: float = 0.15
    max_frame_age_s: float = 0.5
    workspace_box_mm: Optional[dict] = None   # {"x": [min,max], "y": [...], "z": [...]}
    min_height_mm: Optional[float] = None
    bench_speed_cap: Optional[int] = None     # defaults to speed_cap

    @classmethod
    def from_config(cls, cfg: dict, arm_key: str = "arm") -> "SafetyConfig":
        """arm_key selects the arm section: "arm" (myCobot 280, 6 joints) or "p7" (AIRBOT P7, 7 joints)."""
        a, s = cfg[arm_key], cfg["safety"]
        return cls(
            speed_cap=a["speed_cap"],
            joint_limits_deg=a["joint_limits_deg"],
            joint_margin_deg=a["joint_margin_deg"],
            wrist_target_min_dist_m=s["wrist_target_min_dist_m"],
            max_frame_age_s=s["max_frame_age_s"],
            workspace_box_mm=s.get("workspace_box"),
            min_height_mm=s.get("min_height_mm"),
            bench_speed_cap=a.get("bench_speed_cap"),
        )


class Safety:
    def __init__(self, cfg: SafetyConfig, clock=time.monotonic):
        if cfg.speed_cap > HARD_SPEED_CEILING or cfg.speed_cap <= 0:
            raise SafetyViolation(f"config speed_cap {cfg.speed_cap} not in 1..{HARD_SPEED_CEILING}")
        if cfg.bench_speed_cap is None:
            cfg.bench_speed_cap = cfg.speed_cap
        if not (0 < cfg.bench_speed_cap <= HARD_BENCH_SPEED_CEILING):
            raise SafetyViolation(f"bench_speed_cap {cfg.bench_speed_cap} not in 1..{HARD_BENCH_SPEED_CEILING}")
        self.cfg = cfg
        self._clock = clock
        self._estop = threading.Event()
        self.estop_reason: Optional[str] = None

    # ---- rule 5: emergency stop (latching) ----
    def trigger_estop(self, reason: str = "e-stop") -> None:
        if not self._estop.is_set():
            self.estop_reason = reason
        self._estop.set()

    @property
    def estopped(self) -> bool:
        return self._estop.is_set()

    # ---- rule 3: speed ----
    def check_speed(self, speed, bench_mode: bool = False) -> int:
        """Person may be present -> speed_cap (<=30). Bench (no person) -> bench_speed_cap (<=50)."""
        if not isinstance(speed, (int, float)) or speed <= 0:
            raise SafetyViolation(f"invalid speed {speed!r}")
        cap = self.cfg.bench_speed_cap if bench_mode else self.cfg.speed_cap
        if speed > cap:
            raise SafetyViolation(f"speed {speed} exceeds cap {cap} ({'bench' if bench_mode else 'person'} mode)")
        return int(speed)

    # ---- joint limits (for angle moves) ----
    def check_angles(self, angles: Sequence[float]) -> list:
        """Degrees. The joint count comes from the configured limits (6 for myCobot, 7 for P7)."""
        n = len(self.cfg.joint_limits_deg)
        if len(angles) != n:
            raise SafetyViolation(f"need {n} joint angles, got {len(angles)}")
        m = self.cfg.joint_margin_deg
        for i, (ang, (lo, hi)) in enumerate(zip(angles, self.cfg.joint_limits_deg), start=1):
            if not (lo + m <= ang <= hi - m):
                raise SafetyViolation(f"J{i}={ang:.1f} deg outside safe range [{lo + m}, {hi - m}]")
        return [float(a) for a in angles]

    # ---- rule 4: workspace box ----
    def check_coords(self, xyz_mm: Sequence[float]) -> list:
        box, zmin = self.cfg.workspace_box_mm, self.cfg.min_height_mm
        if box is None or zmin is None:
            raise SafetyViolation("workspace box / min height not approved yet (Phase 4)")
        x, y, z = xyz_mm[:3]
        for name, v in (("x", x), ("y", y), ("z", z)):
            lo, hi = box[name]
            if not (lo <= v <= hi):
                raise SafetyViolation(f"{name}={v:.1f} mm outside box [{lo}, {hi}]")
        if z < zmin:
            raise SafetyViolation(f"z={z:.1f} mm below min height {zmin}")
        return [float(v) for v in xyz_mm]

    # ---- rules 1 & 2: vision gate ----
    def check_vision(self, vision: Optional[VisionState], target_xyz_m: Optional[Sequence[float]] = None) -> None:
        if vision is None:
            raise SafetyViolation("no vision data")
        age = self._clock() - vision.timestamp
        if age > self.cfg.max_frame_age_s:
            raise SafetyViolation(f"vision frame stale ({age:.2f} s)")
        if not vision.person_present or vision.wrist_xyz is None:
            raise SafetyViolation("person / wrist not tracked")
        if vision.wrist_in_workspace:
            raise SafetyViolation("wrist inside arm workspace")
        if not vision.wrist_in_rest_zone:
            raise SafetyViolation("hand not in rest zone")
        if target_xyz_m is not None:
            d = sum((a - b) ** 2 for a, b in zip(vision.wrist_xyz, target_xyz_m)) ** 0.5
            if d < self.cfg.wrist_target_min_dist_m:
                raise SafetyViolation(f"wrist {d * 100:.0f} cm from target (< {self.cfg.wrist_target_min_dist_m * 100:.0f} cm)")

    # ---- single entry point used by arm.py ----
    def approve_motion(self, *, speed, angles=None, coords_mm=None,
                       vision: Optional[VisionState] = None, target_xyz_m=None,
                       bench_mode: bool = False) -> dict:
        """Return sanitized motion parameters, or raise SafetyViolation."""
        if self.estopped:
            raise SafetyViolation(f"e-stop active ({self.estop_reason})")
        out = {"speed": self.check_speed(speed, bench_mode=bench_mode)}
        if angles is not None:
            out["angles"] = self.check_angles(angles)
        if coords_mm is not None:
            out["coords"] = self.check_coords(coords_mm)
        if not bench_mode:
            self.check_vision(vision, target_xyz_m)
        return out
