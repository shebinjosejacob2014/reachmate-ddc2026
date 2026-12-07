#!/usr/bin/env python3
"""Replay movement-quality metrics on recorded keypoint histories (no camera, no arm).

  python tools/mq_replay.py logs/sessions/kp_rep01.jsonl [more.jsonl ...] [--side l]

File format (JSON lines), one object per camera frame, robot base frame, metres:
  {"t": 12.345, "pts": {"l_sho": [x, y, z], "l_elbow": [...], "l_wrist": [...], "r_sho": [...], ...},
   "touch_t": 13.1}          # optional on any line: detected touch time (same clock as t)
save_history(path, hist, touch_t) writes this format from SessionWatcher.history() output.
Prints per-file rep metrics, then the session summary (first third vs last third).
"""
import argparse
import json
import os
import sys
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from reachmate.coach import movement_quality as mq  # noqa: E402

Sample = Tuple[float, Dict[str, np.ndarray]]


def save_history(path: str, hist: Sequence[Sample], touch_t: Optional[float] = None) -> None:
    """Write a rep's keypoint history as JSON lines (format above)."""
    with open(path, "w") as f:
        for i, (t, pts) in enumerate(hist):
            row = {"t": float(t), "pts": {k: [float(v) for v in np.asarray(p)] for k, p in pts.items()}}
            if i == 0 and touch_t is not None:
                row["touch_t"] = float(touch_t)
            f.write(json.dumps(row) + "\n")


def load_history(path: str) -> Tuple[List[Sample], Optional[float]]:
    hist: List[Sample] = []
    touch: Optional[float] = None
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
                hist.append((float(row["t"]), {k: np.asarray(v, dtype=float) for k, v in row["pts"].items()}))
                if row.get("touch_t") is not None:
                    touch = float(row["touch_t"])
            except (ValueError, KeyError, TypeError) as e:
                print(f"{path}: skipped bad line ({e})", file=sys.stderr)
    return hist, touch


def _fmt(v) -> str:
    return f"{v:.3f}" if isinstance(v, float) else str(v)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--side", default="l", choices=["l", "r"])
    a = ap.parse_args()
    reps = []
    for p in a.files:
        hist, touch = load_history(p)
        q = mq.rep_quality(hist, a.side, touch)
        reps.append(q)
        print(os.path.basename(p), " ".join(f"{k}={_fmt(v)}" for k, v in q.items()))
    s = mq.session_summary(reps)
    print(f"\nsummary over {s['n_reps']} reps (first {s.get('reps_compared', 0)} vs last):")
    for line in s["lines"]:
        print("  " + line)


if __name__ == "__main__":
    main()
