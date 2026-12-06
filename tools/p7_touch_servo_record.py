#!/usr/bin/env python3
"""Record joint efforts while the arm HOLDS STILL in servo streaming mode, for touch-threshold calibration.

  python tools/p7_touch_servo_record.py              # dry run: path check only
  python tools/p7_touch_servo_record.py --yes        # move to center (8 deg/s), hold, record --seconds, idle
  python tools/p7_touch_servo_record.py --yes --targets left,right,low --seconds 40   # several poses in turn
The person taps the gripper (e.g. 5 light taps, then 5 firm presses, ~2 s apart) during the recording.
Output: logs/touch/servo_<time>.csv (t, J1..J7 efforts, J1..J7 measured deg). Camera not used.
"""
import argparse
import csv
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7_first_motion import (estop, load_p7_cfg, log, preflight, read_state, record_stop,  # noqa: E402
                             require_not_moved, to_idle)
from p7_motion_plan import path_problem  # noqa: E402
from p7_random_motion import approach_limits, runtime_limits, segment_limits  # noqa: E402
from p7_servo_test import limits, make_guard  # noqa: E402
from touch_detect import AxialTouchDetector  # noqa: E402

BASELINE_S = 2.0
BAR = 40


def live_line(sc: float, n_touch: int, state: str, x: float) -> str:
    fill = min(BAR, int(round(max(0.0, sc) / 2.0 * BAR)))  # full bar = 2x threshold
    mark = BAR // 2                                         # threshold at the middle
    bar = "".join("#" if i < fill else ("|" if i == mark else ".") for i in range(BAR))
    return f"\r[{bar}] {sc:4.1f}x  {state:<9s} touches {n_touch:2d}   push {x:+5.2f}   "

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logs", "touch")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seconds", type=float, default=45.0)
    ap.add_argument("--min-abs", type=float, default=0.5, help="threshold floor (effort units)")
    ap.add_argument("--k", type=float, default=8.0, help="threshold = max(min-abs, k x baseline std)")
    ap.add_argument("--targets", default="center", help="comma list of p7.reach_targets to test in turn")
    ap.add_argument("--quiet-seconds", type=float, default=15.0, help="DON'T-TOUCH phase first (false-touch check)")
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args()
    if not (5 <= a.seconds <= 120):
        raise SystemExit("--seconds 5..120")
    from arm_p7_sdk import AirbotClient
    from servo_stream import ServoSession

    p7 = load_p7_cfg()
    lim = limits(p7)
    names = a.targets.split(",")
    poses = [(n, [float(v) for v in p7["reach_targets"][n]]) for n in names]
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-touch-rec") as c:
        preflight(c)
        _, _, deg0, _ = read_state(c)
        prev = deg0
        for n, q in poses:
            why = path_problem(prev, q, approach_limits(prev, lim, q))
            if why:
                raise SystemExit(f"move to {n} rejected: {why}")
            prev = q
        log.info("paths OK: %s", " -> ".join(names))
        if not a.yes:
            return
        os.makedirs(OUT, exist_ok=True)
        if not c.acquire_control(lease_ms=15000, renew_period_s=5.0):
            raise SystemExit("could not acquire control")
        try:
            require_not_moved(c)
            with ServoSession(c, guard=make_guard(segment_limits(lim, read_state(c)[2])), estop_fn=estop, log=log,
                              record_fn=record_stop) as s:
                for name, target in poses:
                    path = os.path.join(OUT, time.strftime(f"servo_%Y%m%d_%H%M%S_{name}.csv"))
                    print(f"\n=== moving to {name.upper()} - hands off ===", flush=True)
                    s.goto(target, 8.0, 20.0)
                    if s.wait(90.0) != "arrived":
                        log.error("did not reach %s: %s", name, s.status().fault)
                        return
                    time.sleep(2.0)                      # let the arm settle before the resting signal
                    print("\n>>> HANDS OFF for 2 s: measuring the resting signal...", flush=True)
                    rows, last = [], -1
                    t_b = time.monotonic()
                    while time.monotonic() - t_b < BASELINE_S:
                        st = s.status()
                        if st.cycles != last and st.efforts:
                            rows.append(st.efforts)
                            last = st.cycles
                        time.sleep(0.005)
                    det = AxialTouchDetector(rows, s.status().q_meas)
                    print(f"push threshold: {det.thr:.2f}", flush=True)
                    print(f">>> DON'T TOUCH for {a.quiet_seconds:.0f} s (false-touch check), then TAP when told.\n",
                          flush=True)
                    quiet_false, tapping = 0, False
                    log.info(">>> RECORDING %.0f s", a.seconds)
                    n, last, t0 = 0, -1, time.monotonic()
                    with open(path, "w", newline="") as f:
                        w = csv.writer(f)
                        w.writerow(["t"] + [f"e{j}" for j in range(1, 8)] + [f"q{j}" for j in range(1, 8)])
                        while time.monotonic() - t0 < a.seconds:
                            st = s.status()
                            if st.fault:
                                log.error("fault: %s", st.fault)
                                break
                            if st.cycles != last and st.efforts:
                                last = st.cycles
                                w.writerow([f"{time.monotonic() - t0:.3f}"] + [f"{e:.4f}" for e in st.efforts]
                                           + [f"{q:.3f}" for q in st.q_meas])
                                n += 1
                                el = time.monotonic() - t0
                                if not tapping and el >= a.quiet_seconds:
                                    tapping = True
                                    quiet_false = det.count
                                    print(f"\n>>> NOW TAP ({a.seconds - a.quiet_seconds:.0f} s): light and normal taps."
                                          f" False touches while untouched: {quiet_false}\n", flush=True)
                                det.update(st.efforts)
                                if n % 3 == 0:
                                    x = det.signal(st.efforts)
                                    phase = "TAP" if tapping else f"DON'T TOUCH {a.quiet_seconds - el:4.1f}s"
                                    print(live_line(det.edge(x) / det.thr if not det.in_touch else x / det.thr,
                                                    det.count - (quiet_false if tapping else 0),
                                                    ">>TOUCH<<" if det.in_touch else "", x) + phase + "   ",
                                          end="", flush=True)
                            time.sleep(0.005)
                    qf = quiet_false if tapping else det.count
                    print(f"\n\n{name.upper()} DONE: false touches while untouched {qf}, taps detected {det.count - qf}",
                          flush=True)
                    log.info("recorded %d samples -> %s", n, path)
        finally:
            to_idle(c)
            c.release_control()


if __name__ == "__main__":
    main()
