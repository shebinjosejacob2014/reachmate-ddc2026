"""Adaptation agent: picks the next reach target from the safe 3D pool, from how the patient is actually doing.

Pool: every target that passed the safety/posture checks (hand_init.workspace_targets(..., return_all=True)),
grouped by DIRECTION (azimuth, elevation around the measured reach direction); each direction has several
DISTANCE levels (fraction of the measured comfortable reach).

Per rep the agent observes: touch (yes/no), reaction time, trunk lean.
  success = touched within the timeout AND trunk lean <= MAX_TRUNK_M (compensation counts as a failure)
Difficulty per direction = staircase on the distance levels: SUCCESSES_UP clean successes in a row -> one level
further; one failure -> one level closer. (3-up/1-down settles near 79% success; target 70-80% from the
rehab-robotics literature, research_notes/Clinical robotic reach training.)
Which direction next: the weakest and least recently practised direction (interleaved practice), deterministic
tie-break. Every decision carries a plain-language reason. State saves/loads per patient between sessions.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

MAX_TRUNK_M = 0.05
SUCCESSES_UP = 3
START_FRACTION = 0.85          # start each direction at the closest level >= this (or the nearest below)
PRIOR_SUCCESS = 0.75           # smoothing prior for a direction's success rate
PRIOR_N = 2.0
RECENCY_WEIGHT = 0.08          # per rep since the direction was last practised
BLOCK_AFTER = 2                # failures in a row at the closest level -> direction "out of reach today"


@dataclass(frozen=True)
class Option:
    direction: str             # e.g. "az+15 el+11"
    fraction: float
    key: str                   # identifies the concrete target in the pool


@dataclass
class DirState:
    levels: List[float]                    # available fractions, ascending
    level: int                             # index into levels
    streak: int = 0
    attempts: int = 0
    successes: int = 0
    last_rep: int = -1000
    rts: List[float] = field(default_factory=list)
    floor_fails: int = 0                   # consecutive failures at the closest available level

    def rate(self) -> float:
        return (self.successes + PRIOR_SUCCESS * PRIOR_N) / (self.attempts + PRIOR_N)


def direction_of(name: str) -> str:
    """'82% az+15 el+11' -> 'az+15 el+11'."""
    parts = name.split()
    return " ".join(parts[1:]) if len(parts) > 1 else name


class AdaptAgent:
    def __init__(self, options: Sequence[Option]):
        self.opts: Dict[Tuple[str, float], Option] = {(o.direction, round(o.fraction, 3)): o for o in options}
        dirs: Dict[str, List[float]] = {}
        for o in options:
            dirs.setdefault(o.direction, []).append(round(o.fraction, 3))
        self.dirs: Dict[str, DirState] = {}
        for d, fr in sorted(dirs.items()):
            fr = sorted(set(fr))
            start = next((i for i, f in enumerate(fr) if f >= START_FRACTION), len(fr) - 1)
            self.dirs[d] = DirState(levels=fr, level=start)
        self.rep = 0
        self.log: List[str] = []

    # ---------- decisions ----------
    def next(self) -> Tuple[Option, str]:
        if not self.dirs:
            raise ValueError("empty target pool")

        def score(item):
            d, st = item
            return ((1.0 - st.rate()) + RECENCY_WEIGHT * min(10, self.rep - st.last_rep), -st.attempts, d)
        open_dirs = {d: st for d, st in self.dirs.items() if st.floor_fails < BLOCK_AFTER}
        d, st = max((open_dirs or self.dirs).items(), key=score)
        f = st.levels[st.level]
        why = (f"direction {d}: success {st.successes}/{st.attempts}, "
               f"{'not practised yet' if st.attempts == 0 else f'last {self.rep - st.last_rep} reps ago'}; "
               f"level {100 * f:.0f}% of reach")
        return self.opts[(d, f)], why

    def update(self, opt: Option, touched: bool, reaction_s: Optional[float], trunk_m: float) -> str:
        st = self.dirs[opt.direction]
        self.rep += 1
        st.attempts += 1
        st.last_rep = self.rep
        lean = trunk_m == trunk_m and trunk_m > MAX_TRUNK_M      # NaN-safe
        ok = bool(touched) and not lean
        if touched and reaction_s is not None:
            st.rts.append(float(reaction_s))
        old = st.levels[st.level]
        if ok:
            st.successes += 1
            st.floor_fails = 0
            st.streak += 1
            if st.streak >= SUCCESSES_UP and st.level < len(st.levels) - 1:
                st.level += 1
                st.streak = 0
                note = f"{SUCCESSES_UP} clean successes -> {opt.direction} {100 * old:.0f}% -> {100 * st.levels[st.level]:.0f}%"
            else:
                note = f"success ({st.streak}/{SUCCESSES_UP} toward the next level)"
        else:
            st.streak = 0
            why = "trunk lean %.0f cm (compensation)" % (100 * trunk_m) if (touched and lean) else "no touch"
            if st.level > 0:
                st.level -= 1
                note = f"{why} -> {opt.direction} {100 * old:.0f}% -> {100 * st.levels[st.level]:.0f}%"
            else:
                st.floor_fails += 1
                note = f"{why} (already at the closest level)"
                if st.floor_fails >= BLOCK_AFTER:
                    note += f" -> {opt.direction} out of reach today, skipped"
        self.log.append(note)
        return note

    # ---------- reporting / persistence ----------
    def summary(self) -> Dict[str, dict]:
        return {d: {"level_pct": round(100 * st.levels[st.level]), "attempts": st.attempts,
                    "out_of_reach": st.floor_fails >= BLOCK_AFTER,
                    "successes": st.successes,
                    "mean_rt_s": round(sum(st.rts) / len(st.rts), 2) if st.rts else None}
                for d, st in self.dirs.items()}

    def save(self, path: str) -> None:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        json.dump({d: {"fraction": st.levels[st.level], "attempts": st.attempts, "successes": st.successes}
                   for d, st in self.dirs.items()}, open(path, "w"), indent=1)

    def load(self, path: str) -> int:
        """Restore per-direction levels from an earlier session (nearest available level). Returns #restored."""
        if not os.path.exists(path):
            return 0
        saved = json.load(open(path))
        n = 0
        for d, v in saved.items():
            if d in self.dirs:
                st = self.dirs[d]
                st.level = min(range(len(st.levels)), key=lambda i: abs(st.levels[i] - v["fraction"]))
                n += 1
        return n
