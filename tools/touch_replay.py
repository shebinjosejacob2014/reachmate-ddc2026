#!/usr/bin/env python3
"""Replay recorded servo-hold efforts (logs/touch/servo_*.csv) through the touch detector.

  python tools/touch_replay.py logs/touch/servo_*.csv
Baseline = first BASELINE_S of each file (the recorder already waited for the arm to settle and measured its
own baseline just before; here the first seconds are assumed hands-off). Prints each detected touch with its
time and the J2 dip, plus 'candidate' dips (J2 < -0.6) that were NOT detected.
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from p7_touch import TouchRule, make_baseline  # noqa: E402
from touch_detect import TouchDetector  # noqa: E402

BASELINE_S = 1.5


def replay(path: str):
    r = np.array([[float(x) for x in row] for row in list(csv.reader(open(path)))[1:]])
    t, E = r[:, 0], r[:, 1:8]
    rule = TouchRule()
    base = make_baseline([list(e) for e in E[t < BASELINE_S]], rule)
    det = TouchDetector(base)
    hits = []
    for ti, e in zip(t, E):
        if det.update(list(e)) == "touch":
            hits.append(ti)
    j2 = E[:, 1] - np.median(E[t < BASELINE_S, 1])
    dips = []
    below = j2 < -0.6
    for i in np.flatnonzero(below & ~np.r_[False, below[:-1]]):
        dips.append(t[i])
    missed = [d for d in dips if not any(abs(d - h) < 0.5 for h in hits)]
    false = [h for h in hits if not any(abs(d - h) < 0.5 for d in dips)]
    print(f"{os.path.basename(path)}: {len(hits)} touches, {len(dips)} J2 dips (< -0.6), "
          f"missed dips {['%.1f' % m for m in missed]}, touches without a dip {['%.1f' % f for f in false]}")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        replay(p)
