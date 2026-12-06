"""Touch detection from P7 joint efforts (pure logic, no SDK).

Press calibration at the centre target (2026-12-05, 50 Hz): holding noise about +-0.15 per joint,
light taps on J2 -3..-5, firm taps -11..-14, each about 0.6 s; J4 answers at about a third. After
release the controller rebounds J2 by +0.5..+0.8 for a few seconds.

The effort a press produces at each joint depends on the arm pose, so thresholds are set per target:
for each watched joint, max(min_abs, k * robust noise sigma (MAD) of the baseline window). A touch is any watched
joint over its threshold for `consecutive` samples in a row.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class TouchRule:
    joints: tuple = (0, 1, 2, 3)  # J1..J4 (the wrist joints barely load under a press)
    k: float = 8.0                # threshold = k * baseline noise sigma (median/MAD) ...
    min_abs: float = 0.5          # ... but never below this. Servo hold: rest noise max 0.14, light tap 1.9-3.1 (J2)
    consecutive: int = 3          # 60 ms at 50 Hz
    release_frac: float = 0.6     # released once every joint is below release_frac * its threshold


@dataclass(frozen=True)
class Baseline:
    mean: tuple                   # per watched joint
    threshold: tuple


def make_baseline(rows: Sequence[Sequence[float]], rule: TouchRule) -> Baseline:
    """Mean and threshold per watched joint from a still window."""
    if len(rows) < 2:
        raise ValueError("need at least 2 samples for the baseline")
    cols = [[r[j] for r in rows] for j in rule.joints]
    # robust: median and MAD-sigma, so arm settling or a twitch in the window cannot inflate the threshold
    meds = [statistics.median(c) for c in cols]
    sig = [1.4826 * statistics.median([abs(x - m) for x in c]) for c, m in zip(cols, meds)]
    return Baseline(mean=tuple(meds), threshold=tuple(max(rule.min_abs, rule.k * s) for s in sig))


def deltas(row: Sequence[float], base: Baseline, rule: TouchRule) -> tuple:
    return tuple(row[j] - m for j, m in zip(rule.joints, base.mean))


def over(ds: Sequence[float], base: Baseline) -> bool:
    return any(abs(d) >= t for d, t in zip(ds, base.threshold))


def score(ds: Sequence[float], base: Baseline) -> float:
    """Largest |delta| / threshold over the watched joints (>= 1 means over threshold)."""
    return max(abs(d) / t for d, t in zip(ds, base.threshold))


def step(run: int, ds: Sequence[float], base: Baseline) -> int:
    """Next count of consecutive over-threshold samples."""
    return run + 1 if over(ds, base) else 0


def touched(run: int, rule: TouchRule) -> bool:
    return run >= rule.consecutive


def released(ds: Sequence[float], base: Baseline, rule: TouchRule) -> bool:
    return all(abs(d) < rule.release_frac * t for d, t in zip(ds, base.threshold))


def follow(base: Baseline, ds: Sequence[float], alpha: float) -> Baseline:
    """Baseline that slowly follows drift (call only while nobody touches)."""
    return Baseline(mean=tuple(m + alpha * d for m, d in zip(base.mean, ds)), threshold=base.threshold)


def first_touch(rows: Sequence[Sequence[float]], base: Baseline, rule: TouchRule) -> int | None:
    """Index of the sample at which a touch is confirmed, or None."""
    run = 0
    for i, r in enumerate(rows):
        run = step(run, deltas(r, base, rule), base)
        if touched(run, rule):
            return i
    return None


def reach_order(names: Sequence[str], reps: int) -> list[str]:
    """Alternate the centre with the outer targets: center, left, center, right, ... (never the same twice)."""
    if reps < 1:
        raise ValueError("reps must be >= 1")
    if "center" not in names:
        return [names[i % len(names)] for i in range(reps)]
    outer = [n for n in names if n != "center"] or ["center"]
    seq, k = [], 0
    while len(seq) < reps:
        if len(seq) % 2 == 0:
            seq.append("center")
        else:
            seq.append(outer[k % len(outer)])
            k += 1
    return seq
