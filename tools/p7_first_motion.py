#!/usr/bin/env python3
"""First AIRBOT P7 motion: upward only, slowest settings, software watchdog.

  python tools/p7_first_motion.py                    # dry run: read-only, prints the plan
  python tools/p7_first_motion.py --stage 0 --yes    # take control, hold 5 s, back to idle (no move)
  python tools/p7_first_motion.py --stage 1 --yes    # straight-line lift of --dz (default 20 mm)

Safety: nobody in reach; one person on the base power button (no hardware e-stop ships with
the P7), support the forearm if power is cut. The watchdog calls the SOFTWARE e-stop, which
depends on the network. An e-stop is left latched for a human to inspect.
"""
import argparse
import logging
import math
import os
import sys
import time

import yaml

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import json  # noqa: E402

from reachmate.motion.p7_guard import Guard, hold_drift, lift_target, moved_since_stop, violation  # noqa: E402

VEL_SCALE = 0.01            # SDK minimum = slowest possible
ACC_SCALE = 0.01
EFF = [8.0] * 7             # effort threshold used by the vendor examples
POLL_S = 0.02
HOLD_CHECK_S = 5.0
MOVE_TIMEOUT_S = 120.0
SETTLED_VEL = 0.003         # rad/s, every joint
SETTLED_FOR_S = 1.0
ON_TARGET_M = 0.002
PLAN_TIME_S = 5.0           # one planning attempt; RPC timeout must exceed it
RPC_TIMEOUT_MS = 15000
REJECT_WATCH_S = 10.0       # after a False reply: keep watching, it may still run
NO_MOTION_M = 0.0005
HOLD_JOINT_TOL_DEG = 0.5    # hold check after brake release: any joint moving more -> e-stop
MOVED_TOL_DEG = 1.5         # creep allowed since the last controlled stop (measured 0.65 deg after ~1 h parked, 0.0 mm drop on release)
LAST_STOP_FILE = os.path.expanduser("~/reach_coach/state/last_stop.json")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("p7_first_motion")


def load_p7_cfg() -> dict:
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    with open(os.path.join(root, "config.yaml")) as f:
        return yaml.safe_load(f)["p7"]


def read_state(c):
    """(xyz, quat, deg, vel) or Nones if the arm did not answer."""
    pose, js = c.get_end_pose(), c.get_arm_joint_state()
    if pose is None or js is None:
        return None, None, None, None
    deg = [math.degrees(a) for a in js.angles]
    return tuple(pose.position), tuple(pose.orientation), deg, list(js.velocities)


def preflight(c) -> None:
    s, m = c.get_service_state(), c.get_arm_motor_state()
    if s is None or not s.valid or s.fsm_state != "IDLE":
        raise SystemExit(f"not IDLE, refusing: {s}")
    if m is None or any(m.error_ids):
        raise SystemExit(f"motor errors, refusing: {m}")


def log_service(c, when: str) -> None:
    s = c.get_service_state()
    log.info("%s: fsm=%s controller=%s", when, s.fsm_state if s else None, s.controller_state if s else None)


def require_fsm(c, expected: str, timeout_s: float = 3.0) -> None:
    """Vendor docs: confirm the mode via fsm_state; a True from switch_controller is not enough."""
    t_end = time.monotonic() + timeout_s
    while time.monotonic() < t_end:
        s = c.get_service_state()
        if s and s.valid and s.fsm_state == expected:
            return
        time.sleep(0.1)
    raise SystemExit(f"fsm_state is not {expected}: {c.get_service_state()}")


def to_idle(c, attempts: int = 3, wait_s: float = 5.0) -> bool:
    """Switch to idle (brakes on) and CONFIRM fsm_state == IDLE; retry. Never raises."""
    from arm_p7_sdk import Controller

    s0 = c.get_service_state()
    was_idle = bool(s0 and s0.valid and s0.fsm_state == "IDLE")   # brakes never released: nothing to record
    for n in range(1, attempts + 1):
        try:
            c.switch_controller(Controller.idle, timeout_ms=5000)
        except Exception as e:  # noqa: BLE001 - cleanup path must not raise
            log.error("switch to idle attempt %d raised: %s", n, e)
        t_end = time.monotonic() + wait_s
        while time.monotonic() < t_end:
            s = c.get_service_state()
            if s and s.valid and s.fsm_state == "IDLE":
                log_service(c, "after switch to idle")
                if not was_idle:
                    record_stop(c)
                return True
            time.sleep(0.1)
        log.warning("not IDLE after switch attempt %d: %s", n, c.get_service_state())
    log.error("ARM NOT IDLE - still under motor control; switch it to idle before the next move")
    return False


def record_stop(c) -> None:
    """Remember the pose of a controlled stop; the controller's hold target matches it."""
    try:
        deg = [math.degrees(a) for a in c.get_arm_joint_state().angles]
        os.makedirs(os.path.dirname(LAST_STOP_FILE), exist_ok=True)
        with open(LAST_STOP_FILE, "w") as f:
            json.dump({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "deg": deg}, f)
    except Exception as e:  # noqa: BLE001 - cleanup path must not raise
        log.error("could not record stop pose: %s", e)


def require_not_moved(c) -> None:
    """Refuse to release the brakes if the arm moved since the last controlled stop (hand, power-off,
    brake slack after an e-stop): the controller may pull it back to its old target at its own speed."""
    try:
        with open(LAST_STOP_FILE) as f:
            recorded = json.load(f)["deg"]
    except (OSError, ValueError, KeyError):
        recorded = None
    deg = [math.degrees(a) for a in c.get_arm_joint_state().angles]
    why = moved_since_stop(recorded, deg, MOVED_TOL_DEG)
    if why:
        raise SystemExit(f"arm moved since the last controlled stop ({why}); "
                         "run tools/p7_gravity_comp.py first so the controller's target matches the real pose")


def estop(c, reason: str) -> None:
    log.error("E-STOP: %s -> %s", reason, c.set_arm_emergency_stop(True))


def watch(c, guard: Guard, seconds: float, until_done: bool = False):
    """Poll every POLL_S; e-stop on any violation. Returns (ok, last_xyz, max_drop_m)."""
    t_end, still_since, max_drop = time.monotonic() + seconds, None, 0.0
    xyz, deg0 = None, None
    while time.monotonic() < t_end:
        xyz, _, deg, vel = read_state(c)
        reason = violation(guard, xyz, deg)
        if not reason and not until_done and deg is not None:
            deg0 = deg0 or deg
            reason = hold_drift(deg0, deg, HOLD_JOINT_TOL_DEG)
        if reason:
            estop(c, reason)
            return False, xyz, max_drop
        max_drop = max(max_drop, guard.start_xyz[2] - xyz[2])
        if until_done:
            still = max(abs(v) for v in vel) < SETTLED_VEL
            still_since = (still_since or time.monotonic()) if still else None
            near = abs(xyz[2] - guard.target_z) < ON_TARGET_M
            if near and still_since and time.monotonic() - still_since >= SETTLED_FOR_S:
                return True, xyz, max_drop
        time.sleep(POLL_S)
    if until_done:
        estop(c, f"move not finished within {seconds:.0f} s")
        return False, xyz, max_drop
    return True, xyz, max_drop


def run_stage(c, stage: int, dz: float, limits) -> None:
    from arm_p7_sdk import CartesianMoveOptions, CartesianPose, Controller

    preflight(c)
    xyz0, q0, deg0, _ = read_state(c)
    if not c.acquire_control(lease_ms=15000, renew_period_s=5.0):
        raise SystemExit("could not acquire control (another client?)")
    stopped = False
    try:
        require_not_moved(c)
        if not c.switch_controller(Controller.planning_control, timeout_ms=5000):
            raise SystemExit("switch to planning_control failed")
        log_service(c, "after switch to planning_control")
        require_fsm(c, "PLANNING_CONTROL")
        hold_guard = Guard.make(xyz0, deg0, limits, dz_m=0.001)
        ok, xyz, drop = watch(c, hold_guard, HOLD_CHECK_S)
        log.info("hold check after brake release: ok=%s max drop %.1f mm", ok, 1000 * drop)
        stopped = not ok
        if stopped or stage == 0:
            return
        txyz, tq = lift_target(xyz0, q0, dz)
        rad0 = [math.radians(a) for a in deg0]
        opts = CartesianMoveOptions(
            velocity_scaling_factor=VEL_SCALE, acceleration_scaling_factor=ACC_SCALE, eff=EFF,
            allow_planning_time=PLAN_TIME_S, max_retry_attempts=1, blocking=False,
            has_seed_start=True, seed_start=rad0, has_seed_goal=True, seed_goal=rad0)
        accepted = c.move_end_pose_linear(CartesianPose(xyz0, q0), CartesianPose(txyz, tq), opts,
                                          timeout_ms=RPC_TIMEOUT_MS)
        log.info("LIN +%.0f mm sent, accepted=%s (False does not prove it is not running)",
                 1000 * dz, accepted)
        guard = Guard.make(xyz0, deg0, limits, dz)
        if not accepted:
            ok, xyz, drop = watch(c, guard, REJECT_WATCH_S)
            if ok and xyz and abs(xyz[2] - xyz0[2]) < NO_MOTION_M:
                log.info("plan rejected and arm did not move (z %.1f mm); nothing to stop", 1000 * xyz[2])
                return
            stopped = not ok
            if stopped:
                return
        ok, xyz, drop = watch(c, guard, MOVE_TIMEOUT_S, until_done=True)
        stopped = not ok
        log.info("lift %s: z %.1f -> %.1f mm (target %.1f), max drop %.1f mm",
                 "done" if ok else "STOPPED", 1000 * xyz0[2], 1000 * xyz[2] if xyz else float("nan"),
                 1000 * txyz[2], 1000 * drop)
    finally:
        if not stopped:
            to_idle(c)
            xyz_idle = read_state(c)[0]
            if xyz_idle:
                log.info("after brakes on: z %.1f mm", 1000 * xyz_idle[2])
        c.release_control()


def dry_run(c, dz: float, limits) -> None:
    preflight(c)
    xyz, q, deg, _ = read_state(c)
    txyz, _ = lift_target(xyz, q, dz)
    g = Guard.make(xyz, deg, limits, dz)
    log.info("DRY RUN - nothing is sent to the arm")
    log_service(c, "now")
    log.info("stage 1 aborts unless fsm_state == PLANNING_CONTROL after the switch")
    log.info("start xyz mm %s  quat %s", [round(1000 * v, 1) for v in xyz], [round(v, 4) for v in q])
    log.info("start deg %s", [round(a, 1) for a in deg])
    log.info("target xyz mm %s (orientation unchanged)", [round(1000 * v, 1) for v in txyz])
    log.info("speed: velocity %.2f, acceleration %.2f of max (SDK minimum); eff %s", VEL_SCALE, ACC_SCALE, EFF[0])
    log.info("watchdog every %d ms: z >= %.1f mm, z <= %.1f mm, sideways <= 5 mm, timeout %d s",
             int(1000 * POLL_S), 1000 * (xyz[2] - 0.002), 1000 * (txyz[2] + 0.005), MOVE_TIMEOUT_S)
    for i, (lo, hi) in enumerate(g.bands, start=1):
        log.info("  J%d %6.1f deg  allowed [%6.1f, %6.1f]", i, deg[i - 1], lo, hi)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stage", type=int, choices=[0, 1])
    ap.add_argument("--dz", type=float, default=0.02, help="lift in metres (max 0.05)")
    ap.add_argument("--yes", action="store_true", help="really move (without it: dry run)")
    a = ap.parse_args()
    from arm_p7_sdk import AirbotClient

    p7 = load_p7_cfg()
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-first-motion") as c:
        if a.stage is None or not a.yes:
            dry_run(c, a.dz, p7["joint_limits_deg"])
        else:
            run_stage(c, a.stage, a.dz, p7["joint_limits_deg"])


if __name__ == "__main__":
    main()
