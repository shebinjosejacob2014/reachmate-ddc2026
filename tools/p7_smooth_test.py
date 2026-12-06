#!/usr/bin/env python3
"""Measure how smooth streamed motion really is, at several streaming rates. NOBODY near the arm.

  python tools/p7_smooth_test.py                      # dry run: path checks
  python tools/p7_smooth_test.py --yes --rates 50,100 # per rate: center -> left -> center at 8 deg/s (S-curve)
For every cycle the commanded and MEASURED joints are recorded (logs/smooth/<rate>hz.csv). Reported per rate:
  - measured J1 acceleration noise (deg/s^2, RMS of the difference from the commanded S-curve acceleration)
  - largest measured acceleration spike, and the number of 'judder' samples (|accel error| > 20 deg/s^2)
  - tracking lag (deg) and loop timing (late cycles)
"""
import argparse
import csv
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p7_first_motion import (estop, load_p7_cfg, log, preflight, read_state, record_stop,  # noqa: E402
                             require_not_moved, to_idle)
from p7_motion_plan import path_problem  # noqa: E402
from p7_random_motion import approach_limits, runtime_limits, segment_limits  # noqa: E402
from p7_servo_test import limits, make_guard  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logs", "smooth")
AMAX = 20.0
LEGS = ("left", "low", "right", "center")      # from center: J1, then J4/J6 (+J1), then J1+J4/J6, then back


def analyse(trace, speed):
    """Per leg (split where the command rests): dominant joint, speed ripple %, accel error RMS (25 Hz grid)."""
    t = np.array([x[0] for x in trace])
    QC = np.array([x[1] for x in trace])
    QM = np.array([x[2] for x in trace])
    moving = np.max(np.abs(np.diff(QC, axis=0)), axis=1) > 1e-6
    legs, i = [], 0
    while i < len(moving):
        if moving[i]:
            j = i
            while j < len(moving) and moving[j]:
                j += 1
            legs.append((i, j + 1))
            i = j
        i += 1
    out = []
    for a, b in legs:
        jd = int(np.argmax(np.ptp(QC[a:b], axis=0)))
        g = np.arange(t[a], t[b - 1], 0.04)
        if len(g) < 10:
            continue
        c, m = np.interp(g, t[a:b], QC[a:b, jd]), np.interp(g, t[a:b], QM[a:b, jd])
        vc, vm = np.gradient(c, g), np.gradient(m, g)
        ac, am = np.gradient(vc, g), np.gradient(vm, g)
        cruise = np.abs(vc) > 0.8 * np.max(np.abs(vc))
        ripple = 100 * np.sqrt(np.mean((vm[cruise] - vc[cruise]) ** 2)) / max(1e-6, np.mean(np.abs(vc[cruise])))
        out.append({"joint": jd + 1, "span": float(np.ptp(QC[a:b, jd])), "ripple_pct": float(ripple),
                    "acc_err": float(np.sqrt(np.mean((am - ac) ** 2))), "acc_peak": float(np.max(np.abs(am))),
                    "acc_cmd_peak": float(np.max(np.abs(ac)))})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rates", default="50")
    ap.add_argument("--speeds", default="8,16", help="deg/s of the largest-moving joint")
    ap.add_argument("--configs", default="", help="speed@scale list, e.g. 8@0.6,18@0.6,18@1.05 (overrides --speeds)")
    ap.add_argument("--shadow", action="store_true", help="tracking/model violations -> gentle stop, never e-stop")
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args()
    rates = [float(r) for r in a.rates.split(",")]
    if a.configs:
        configs = [(float(x.split("@")[0]), float(x.split("@")[1])) for x in a.configs.split(",")]
    else:
        configs = [(float(v), 0.6) for v in a.speeds.split(",")]
    if any(not (1 <= v <= 20) or not (0.56 <= sc <= 3.0) for v, sc in configs):
        raise SystemExit("speeds 1..20 deg/s, scale 0.56..3.0 rad/s")
    if any(not (25 <= r <= 200) for r in rates):
        raise SystemExit("rates 25..200 Hz")
    from arm_p7_sdk import AirbotClient
    from servo_stream import ServoSession

    p7 = load_p7_cfg()
    lim = limits(p7)
    T = {k: [float(v) for v in q] for k, q in p7["reach_targets"].items()}
    center = T["center"]
    with AirbotClient(host=p7["host"], port=p7["port"], client_name="reach-coach-smooth") as c:
        preflight(c)
        _, _, deg0, _ = read_state(c)
        seq = [("to center", deg0, center)]
        prev = center
        for name in LEGS:
            seq.append((f"-> {name}", prev, T[name]))
            prev = T[name]
        for n, a0, b0 in seq:
            why = path_problem(a0, b0, approach_limits(a0, lim, b0))
            if why:
                raise SystemExit(f"{n} rejected: {why}")
        log.info("paths OK")
        if not a.yes:
            return
        os.makedirs(OUT, exist_ok=True)
        results = []
        for rate in rates:
          for speed, scale in configs:
            if not c.acquire_control(lease_ms=15000, renew_period_s=5.0):
                raise SystemExit("could not acquire control")
            try:
                require_not_moved(c)
                s = ServoSession(c, guard=make_guard(segment_limits(lim, read_state(c)[2])), estop_fn=estop, log=log,
                                 record_fn=record_stop, shadow=a.shadow)
                s.rate_hz = rate
                s.servo_speed = scale
                with s:
                    s.goto(center, 8.0, AMAX)
                    if s.wait(60) != "arrived":
                        log.error("to center: %s", s.status().fault)
                        return
                    time.sleep(0.5)
                    s.trace = []
                    for name in LEGS:
                        s.goto(T[name], speed, AMAX)
                        r = s.wait(60)
                        if r != "arrived":
                            log.error("leg %s: %s (%s)", name, r, s.status().fault or s.status().stop_reason)
                            break
                        time.sleep(0.3)
                    tr, s.trace = s.trace, None
                    st = s.status()
                tag = f"{int(speed)}dps_scale{scale}"
                with open(os.path.join(OUT, f"{tag}.csv"), "w", newline="") as f:
                    w = csv.writer(f)
                    w.writerow(["t"] + [f"cmd{j}" for j in range(1, 8)] + [f"meas{j}" for j in range(1, 8)])
                    for t_, qc, qm in tr:
                        w.writerow([f"{t_:.4f}"] + [f"{x:.4f}" for x in qc] + [f"{x:.4f}" for x in qm])
                for leg, r in zip(LEGS, analyse(tr, speed)):
                    log.info("%s -> %-6s J%d %5.1f deg: speed ripple %4.1f%%, accel err %5.1f deg/s^2 "
                             "(peak %.0f vs commanded %.0f)", tag, leg, r["joint"], r["span"], r["ripple_pct"],
                             r["acc_err"], r["acc_peak"], r["acc_cmd_peak"])
                lag = max((max(abs(a_ - b_) for a_, b_ in zip(qc, qm)) for _, qc, qm in tr), default=0.0)
                log.info("%s RESULT: max lag %.2f deg, would-e-stops %d, late cycles %d", tag, lag,
                         len(s.shadow_events), st.late_cycles)
                if s.shadow_events:
                    log.info("%s first would-e-stop: %s", tag, s.shadow_events[0][1])
            finally:
                to_idle(c)
                c.release_control()
            time.sleep(1.0)


if __name__ == "__main__":
    main()
