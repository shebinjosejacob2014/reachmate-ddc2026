#!/usr/bin/env python3
"""Full rehab session in simulation: the REAL session code (initialiser, personalised targets, ready-pose routing,
touch detection, rest gate, keep-out) against the simulated arm (sim_arm) and a scripted patient.

  python tools/sim_session.py [--shoulder-y 0.90] [--reps 4] [--shadow]
Reports every gentle stop, would-e-stop and e-stop. Run this after every change, before any live run.
The patient: rests both hands in the lap; holds the training hand out when asked; taps the gripper ~1.5 s after
"REACH"/"TOUCH"; hands back to the lap. Body geometry is synthetic (seated, facing the arm).
"""
import argparse
import os
import sys
import threading
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reachmate.perception import hand_rest  # noqa: E402
from reachmate.coach import praise  # noqa: E402
import p7_rehab_session as sess  # noqa: E402
from p7_first_motion import load_p7_cfg  # noqa: E402
from p7_random_motion import segment_limits  # noqa: E402
from p7_servo_test import limits, make_guard  # noqa: E402
from reachmate.perception.reach_hand import Body3D  # noqa: E402
from reachmate.motion.servo_stream import ServoSession  # noqa: E402
from reachmate.perception.session_watch import keepout_gap  # noqa: E402
from reachmate.motion.sim_arm import SimClient  # noqa: E402
from reachmate.motion.p7_kinematics import capsules  # noqa: E402


class Patient:
    """Synthetic seated person facing the arm; training hand = left."""

    def __init__(self, sho_y: float, reach: float = 0.46):
        y = sho_y
        self.base = {"nose": [0.13, y + 0.03, 0.50], "l_sho": [-0.04, y, 0.27], "r_sho": [0.30, y + 0.02, 0.27],
                     "l_hip": [0.0, y, -0.20], "r_hip": [0.26, y, -0.20], "l_knee": [0.0, y - 0.40, -0.18],
                     "r_knee": [0.26, y - 0.40, -0.18], "r_elbow": [0.27, y - 0.10, -0.02],
                     "r_wrist": [0.25, y - 0.30, -0.05]}
        self.rest_l = {"l_elbow": [0.0, y - 0.10, -0.02], "l_wrist": [0.02, y - 0.30, -0.05]}
        d = np.array([-0.06, -0.99, 0.12]) / np.linalg.norm([-0.06, -0.99, 0.12])
        sho = np.array(self.base["l_sho"])
        self.out_l = {"l_elbow": list(sho + 0.15 * d), "l_wrist": list(sho + (reach - 0.09) * d)}
        self.state = "rest"
        self.rng = np.random.default_rng(0)

    def frame(self):
        pts = {k: np.array(v) for k, v in self.base.items()}
        arm = self.out_l if self.state == "out" else self.rest_l
        pts.update({k: np.array(v) for k, v in arm.items()})
        return {k: v + self.rng.normal(0, 0.006, 3) for k, v in pts.items()}


class SimWatcher:
    """Same interface as session_watch.SessionWatcher, fed by the scripted patient (30 fps history)."""

    def __init__(self, patient: Patient):
        self.p = patient
        self.lock = threading.Lock()
        self.hist = []
        self.moving, self.mode, self.hand_keys, self.hand_ref, self.forearm_ref = False, "rest", ("", ""), None, None
        self.rest, self.alog, self.fps, self.error = {}, None, 30.0, None
        self.stop_evt = threading.Event()
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while not self.stop_evt.is_set():
            now = time.monotonic()
            with self.lock:
                self.hist.append((now, self.p.frame()))
                self.hist = [h for h in self.hist if h[0] > now - 12.0]
            time.sleep(1 / 30)

    def history(self):
        with self.lock:
            return list(self.hist)

    def body(self):
        fr = [p for _, p in self.history()[-3:]]
        return Body3D(points={k: np.median([f[k] for f in fr], axis=0) for k in fr[-1]}) if fr else None

    def hands_at_rest(self):
        return hand_rest.hands_at_rest(self.history(), time.monotonic())

    def lock_rest(self):
        self.rest = hand_rest.rest_positions(self.history(), time.monotonic())

    def set_approach(self, keys, ref, fore=None):
        self.mode, self.hand_keys, self.hand_ref, self.forearm_ref = "approach", tuple(keys), np.asarray(ref), fore

    def set_retreat(self):
        self.mode = "retreat"

    def set_rest(self):
        self.mode, self.hand_keys, self.hand_ref = "rest", ("", ""), None

    def check_move(self, deg):
        why = None if self.mode in ("approach", "retreat") else hand_rest.hand_out(self.history(), time.monotonic(),
                                                                                    self.rest)
        if why:
            return ("stop", why)
        b = self.body()
        may = "l_forearm" if self.mode in ("approach", "retreat") else ""
        gap, arm, part = keepout_gap(capsules(deg), b, may)
        if gap < 0.05:
            return ("estop", f"arm ({arm}) {1000 * gap:.0f} mm from {part} keep-out")
        return None


class Narrator:
    """Wraps the session log: prints, counts stops, and drives the scripted patient from the >>> prompts."""

    def __init__(self, base_log, patient, client):
        self.b, self.p, self.c = base_log, patient, client
        self.events = {"gentle": [], "would_estop": [], "touch_prompts": 0}

    def _drive(self, msg: str):
        if "Hold your" in msg and "hand out" in msg:
            self.p.state = "out"
        elif "Reach your" in msg:                 # camera-measured reach: out and hold until counted
            threading.Timer(self.react_s, lambda: setattr(self.p, "state", "out")).start()
        elif ">>> Got it -" in msg or "then once more" in msg or "can't see your hand" in msg or "try once more" in msg:
            self.p.state = "rest"
        elif "TOUCH the gripper" in msg or "REACH and touch" in msg:
            self.events["touch_prompts"] += 1
            if self.can_reach():
                threading.Timer(1.5, lambda: self.c.inject_touch(2.5)).start()
            if "REACH" in msg:
                self.p.state = "out"
                threading.Timer(2.5, lambda: setattr(self.p, "state", "rest")).start()
        elif "Put both hands in your lap" in msg or "backing away" in msg:
            self.p.state = "rest"

    react_s = 2.5                      # slow patient: starts reaching 2.5 s after the prompt
    current = None                     # adapt_core.Option of the current rep (None during the initialiser)
    rep_i = 0                          # scripted improvement: reach edge grows 0.10 over the session
    n_reps = 16

    def can_reach(self) -> bool:
        o = self.current
        if o is None:
            return True
        az = float(o.direction.split()[0][2:])
        edge = (0.85 if az > 0 else 0.95) + 0.10 * self.rep_i / max(1, self.n_reps)
        return o.fraction <= edge + 1e-9

    def _fmt(self, a):
        return a[0] % a[1:] if len(a) > 1 else str(a[0])

    def info(self, *a):
        m = self._fmt(a)
        self._drive(m)
        self.b.info(m)

    def warning(self, *a):
        m = self._fmt(a)
        if "GENTLE STOP" in m:
            self.events["gentle"].append(m)
        if "WOULD E-STOP" in m:
            self.events["would_estop"].append(m)
        self._drive(m)
        self.b.warning(m)

    def error(self, *a):
        self.b.error(self._fmt(a))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shoulder-y", type=float, default=0.90)
    ap.add_argument("--reps", type=int, default=4)
    ap.add_argument("--shadow", action="store_true")
    ap.add_argument("--init-mode", choices=["camera", "touch"], default="camera")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    p7 = load_p7_cfg()
    lim = limits(p7)
    center = [float(v) for v in p7["reach_targets"]["center"]]
    c = SimClient(center)
    patient = Patient(a.shoulder_y)
    w = SimWatcher(patient)
    narr = Narrator(sess.log, patient, c)
    sess.log = narr
    from reachmate.coach import hand_init
    hand_init_log = narr
    a2 = argparse.Namespace(init_hand="left", timeout=10.0, init_only=False, reps=a.reps, init_mode=a.init_mode, demo=a.demo)
    time.sleep(1.5)
    result = "ok"
    try:
        with ServoSession(c, guard=sess.make_session_guard(make_guard(segment_limits(lim, center)), w),
                          estop_fn=lambda c_, why: (narr.events.setdefault("estop", []).append(why),
                                                    c_.set_arm_emergency_stop(True)),
                          log=narr, shadow=a.shadow) as s:
            targets = sess.run_initialiser(s, w, a2, p7, lim)
            from reachmate.coach.adapt_agent import direction_of
            from reachmate.coach.adapt_core import AdaptCore, Option
            agent = AdaptCore([Option(direction_of(nm), float(nm.split("%")[0]) / 100.0, nm) for nm in targets],
                              n_reps=a.reps, unlock_all=a.demo)
            narr.n_reps = a.reps
            narr.info("core: %d directions: %s | locked: %s", len(agent.levels),
                      ", ".join(f"{d} {[int(100 * f) for f in lv]}" for d, lv in agent.levels.items()),
                      sorted(agent.locked))
            hits = 0
            cheer = praise.Praise()
            for rep in range(1, a.reps + 1):
                opt, phase, why = agent.next()
                narr.current, narr.rep_i = opt, rep
                name = opt.key
                ready, goal = targets[name]
                narr.info("rep %d/%d [%s]: target %s | %s", rep, a.reps, phase, name, why)
                if ready is not None and not sess.move_to(s, w, ready, lim, f"{name} ready"):
                    result = f"failed moving to {name} ready"
                    break
                if not sess.move_to(s, w, goal, lim, name):
                    result = f"failed moving to {name}"
                    break
                det = sess.touch_detector(s)
                narr.info(">>> REACH and touch the gripper")
                hit, react, peak = sess.wait_touch(s, det, 10.0)
                hits += hit
                lean = 0.07 if rep % 7 == 0 else 0.015          # leans now and then
                narr.info(">>> %s", cheer.after_rep(hit, praise.is_clean(hit, lean, agent.gate)))   # gate before update
                evs = agent.update(opt, phase, hit, react, lean)
                narr.info("rep %d: %s (peak %.1fx)%s", rep, "TOUCH" if hit else "no touch", peak,
                          "".join(f" | EVENT: {e}" for e in evs))
                if ready is not None:
                    sess.move_to(s, w, ready, lim, f"{name} back to ready")
            sess.move_to(s, w, center, lim, "center")
            rp = agent.report()
            narr.info("REPORT reps %d, clean %d%%, trunk gate %d cm", rp["reps"], rp["clean_success_pct"],
                      rp["final_trunk_gate_cm"])
            for d, v in rp["directions"].items():
                narr.info("REPORT %-12s edge %s%% -> %s%% (%s) best %s%% reps %d", d, v["start_edge_pct"],
                          v["end_edge_pct"], v["change_pct"], v["best_pct"], v["reps"])
    except SystemExit as e:
        result = f"session ended: {e}"
    w.stop_evt.set()
    ev = narr.events
    print("\n=== SIM RESULT:", result)
    print("touch prompts %d, gentle stops %d, would-e-stops %d, e-stops %d (arm e-stop count %d)" % (
        ev["touch_prompts"], len(ev["gentle"]), len(ev["would_estop"]), len(ev.get("estop", [])), c.estop_count))
    for k in ("gentle", "would_estop", "estop"):
        for m in ev.get(k, [])[:5]:
            print("  %s: %s" % (k, m))


if __name__ == "__main__":
    main()
