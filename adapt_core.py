"""Adaptive rehab core: per-direction reach models + session structure + progression ladder + visible events.
Design: plan/notes/P3_adaptive_coach.md (Psi model, 80% challenge point, clean-hit gating, ladder, probes).

Pool: safe 3D targets (hand_init.workspace_targets(return_all=True)) grouped by DIRECTION ("az+15 el+11") with
DISTANCE levels (fraction of the measured comfortable reach).
Session (n reps): WARMUP (2, easiest) -> BASELINE (1 probe per unlocked direction) -> TRAIN (target at each
direction's 80% point; every 5th rep a probe at the 50% point) -> RETEST (same probes) -> report before/after.
Success = touch within the timeout AND trunk lean <= gate (compensation is a miss, P3 section 3).
Ladder: low/level directions first; HIGH directions unlock once a level direction's threshold lower bound
>= UNLOCK_THETA; trunk gate tightens 1 cm (min GATE_MIN_M) after TIGHTEN_RATE clean success over 10 reps.
Events (for the screen / voice / report): personal best, level up, unlock, gate tightened.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from reach_model import ReachModel

WARMUP = 2
REPEAT_WINDOW = 3          # a target is not shown again within this many reps
MAX_PROBE_DIRS = 3         # baseline / re-test probe at most this many (well-spread) directions
PROBE_EVERY = 5
TRAIN_P = 0.8
PROBE_P = 0.5
GATE_START_M, GATE_MIN_M = 0.05, 0.03
TIGHTEN_RATE = 0.85
UNLOCK_THETA = 0.90


@dataclass(frozen=True)
class Option:
    direction: str
    fraction: float
    key: str


def elevation(direction: str) -> float:
    try:
        return float(direction.split("el")[1])
    except (IndexError, ValueError):
        return 0.0


class AdaptCore:
    def __init__(self, options: Sequence[Option], n_reps: int, priors: Optional[Dict[str, dict]] = None,
                 unlock_all: bool = False):
        self.opts: Dict[Tuple[str, float], Option] = {(o.direction, round(o.fraction, 3)): o for o in options}
        self.levels: Dict[str, List[float]] = {}
        for o in options:
            self.levels.setdefault(o.direction, []).append(round(o.fraction, 3))
        self.levels = {d: sorted(set(v)) for d, v in sorted(self.levels.items())}
        priors = priors or {}
        self.models = {d: ReachModel(*(priors[d]["prior"] if d in priors else ())) for d in self.levels}
        high = [d for d in self.levels if elevation(d) > 3]
        low = [d for d in self.levels if d not in high]
        self.unlocked = set(self.levels) if unlock_all else set(low or self.levels)
        self.locked = set() if unlock_all else (set(high) if low else set())
        self.probe_dirs = _spread_dirs(sorted(self.unlocked), MAX_PROBE_DIRS)
        self.n_reps, self.rep, self.gate = n_reps, 0, GATE_START_M
        self.history: List[dict] = []
        self.events: List[str] = []
        self.best: Dict[str, float] = {d: 0.0 for d in self.levels}
        self.baseline: Dict[str, dict] = {}
        self.last_seen: Dict[str, int] = {d: -100 for d in self.levels}
        self.queue: List[Tuple[str, str]] = []      # (phase, direction) for probe phases
        self.ease_reps = 0                            # fatigue: next training reps one level easier

    def ease(self, n: int = 2) -> None:
        """Make the next n training targets one level easier (called on a fatigue signal)."""
        self.ease_reps = max(self.ease_reps, n)

    # ---------- planning ----------
    def phase(self) -> str:
        n_dirs = len(self.probe_dirs)
        if self.rep < WARMUP:
            return "warmup"
        if self.rep < WARMUP + n_dirs and not self.baseline:
            return "baseline"
        if self.rep >= self.n_reps - n_dirs:
            return "retest"
        return "train"

    def _snap(self, d: str, f: float, prefer_easier: bool) -> float:
        lv = self.levels[d]
        if prefer_easier:
            below = [x for x in lv if x <= f + 1e-9]
            return below[-1] if below else lv[0]
        return min(lv, key=lambda x: abs(x - f))

    def _weakest(self, avoid: Optional[str] = None) -> str:
        def score(d):
            m = self.models[d]
            rel = 1.0 - min(1.0, m.threshold()[0] / max(lv for lv in self.levels[d]))
            return (rel + 0.08 * min(10, self.rep - self.last_seen[d]), -m.n, d)
        pool = [d for d in sorted(self.unlocked) if d != avoid] or sorted(self.unlocked)   # spread in 3D
        return max(pool, key=score)

    def next(self) -> Tuple[Option, str, str]:
        """(option, phase, reason)."""
        ph = self.phase()
        if ph == "retest":                    # fair before/after: the exact baseline targets, same order
            base = [h for h in self.history if h["phase"] == "baseline"]
            done = sum(1 for h in self.history if h["phase"] == "retest")
            if done < len(base):
                b = base[done]
                why = f"re-test: same target as baseline ({100 * b['fraction']:.0f}% {b['direction']})"
                return self.opts[(b["direction"], b["fraction"])], ph, why
        if ph in ("baseline", "retest"):
            done = {h["direction"] for h in self.history if h["phase"] == ph}
            todo = [d for d in self.probe_dirs if d not in done] or list(self.probe_dirs)
            d = todo[0]
            f = self._snap(d, self.models[d].d_at(PROBE_P), False)
            why = f"{ph} probe {d} at your estimated edge ({100 * f:.0f}% of reach)"
        elif ph == "warmup":
            used = {h["direction"] for h in self.history}
            d = min(sorted(self.unlocked), key=lambda x: (x in used, abs(elevation(x))))
            f = self.levels[d][0]
            why = f"warm-up, easiest target ({100 * f:.0f}%)"
        else:
            d = self._weakest(avoid=self.history[-1]["direction"] if self.history else None)
            probe = (self.rep - WARMUP) % PROBE_EVERY == PROBE_EVERY - 1
            p = PROBE_P if probe else TRAIN_P
            f = self._snap(d, self.models[d].d_at(p), prefer_easier=not probe)
            eased = False
            if self.ease_reps > 0 and not probe:      # fatigue: one level easier for a few reps
                lower = [x for x in self.levels[d] if x < f - 1e-9]
                f, eased = (lower[-1] if lower else f), True
                self.ease_reps -= 1
            m = self.models[d].threshold()[0]
            why = (f"{'probe' if probe else 'train'} {d}: your edge ~{100 * m:.0f}% of reach, "
                   f"{'testing the edge' if probe else 'target at your 80% point'} ({100 * f:.0f}%)"
                   + (" - easier while you recover" if eased else ""))
        d, f = self._fresh(d, f, prefer_easier=ph in ("warmup", "train"))
        return self.opts[(d, f)], ph, why

    def _fresh(self, d: str, f: float, prefer_easier: bool) -> Tuple[str, float]:
        """Never show a target used in the last REPEAT_WINDOW reps: nearest other level, else another direction."""
        recent = {(h["direction"], h["fraction"]) for h in self.history[-REPEAT_WINDOW:]}
        if (d, f) not in recent:
            return d, f
        lv = self.levels[d]
        alts = sorted((x for x in lv if (d, x) not in recent),
                      key=lambda x: (abs(x - f), x > f if prefer_easier else x < f))
        if alts:
            return d, alts[0]
        for d2 in sorted(self.unlocked, key=lambda x: self.last_seen[x]):
            free = [x for x in self.levels[d2] if (d2, x) not in recent]
            if free:
                want = self._snap(d2, self.models[d2].d_at(TRAIN_P), True)
                return d2, (want if want in free else min(free, key=lambda x: abs(x - want)))
        return d, f

    # ---------- learning ----------
    def update(self, opt: Option, phase: str, touched: bool, reaction_s: Optional[float], trunk_m: float) -> List[str]:
        d, f = opt.direction, opt.fraction
        lean = trunk_m == trunk_m and trunk_m > self.gate
        ok = bool(touched) and not lean
        before_d80 = self.models[d].d_at(TRAIN_P)
        if phase != "warmup":
            self.models[d].update(f, ok)
        self.rep += 1
        self.last_seen[d] = self.rep
        self.history.append({"rep": self.rep, "phase": phase, "direction": d, "fraction": f, "touched": bool(touched),
                             "clean": ok, "reaction_s": reaction_s, "trunk_m": trunk_m, "gate_m": self.gate})
        ev = []
        if touched and lean:
            ev.append(f"Sit back - reach with your arm (trunk {100 * trunk_m:.0f} cm, not counted)")
        if ok and f > self.best[d] + 1e-9:
            if self.best[d] > 0:
                ev.append(f"New personal best {d}: {100 * self.best[d]:.0f}% -> {100 * f:.0f}% of reach")
            self.best[d] = f
        after_d80 = self.models[d].d_at(TRAIN_P)
        if self._snap(d, after_d80, True) > self._snap(d, before_d80, True) and phase == "train":
            ev.append(f"Level up {d}: training distance {100 * self._snap(d, before_d80, True):.0f}% -> "
                      f"{100 * self._snap(d, after_d80, True):.0f}%")
        if phase == "baseline" and len({h["direction"] for h in self.history if h["phase"] == "baseline"}) == len(self.unlocked):
            self.baseline = {k: m.summary() for k, m in self.models.items()}
            ev.append("Baseline done: your starting reach envelope is measured")
        if self.locked and any(self.models[x].threshold()[1][0] >= UNLOCK_THETA for x in self.unlocked):
            for x in sorted(self.locked):
                ev.append(f"Unlocked: {x} (higher targets - shoulder challenge)")
            self.unlocked |= self.locked
            self.locked = set()
        recent = [h["clean"] for h in self.history[-10:] if h["phase"] == "train"]
        if len(recent) >= 10 and sum(recent) / len(recent) >= TIGHTEN_RATE and self.gate > GATE_MIN_M + 1e-9:
            self.gate = round(self.gate - 0.01, 3)
            ev.append(f"Stricter form: trunk lean allowed now {100 * self.gate:.0f} cm")
        self.events += ev
        return ev

    # ---------- reporting / persistence ----------
    def report(self) -> dict:
        now = {d: m.summary() for d, m in self.models.items()}
        tr = [h for h in self.history if h["phase"] != "warmup"]
        rts = [h["reaction_s"] for h in self.history if h["touched"] and h["reaction_s"] is not None]
        per_dir = {}
        for d in self.levels:
            b = self.baseline.get(d, {}).get("theta")
            per_dir[d] = {"start_edge_pct": None if b is None else round(100 * b),
                          "end_edge_pct": round(100 * now[d]["theta"]),
                          "change_pct": None if b is None else round(100 * (now[d]["theta"] - b)),
                          "best_pct": round(100 * self.best[d]), "reps": sum(1 for h in tr if h["direction"] == d)}
        return {"reps": len(self.history), "clean_success_pct": round(100 * sum(h["clean"] for h in tr) / max(1, len(tr))),
                "mean_reaction_s": round(sum(rts) / len(rts), 2) if rts else None,
                "mean_trunk_cm": round(100 * sum(h["trunk_m"] for h in tr if h["trunk_m"] == h["trunk_m"])
                                       / max(1, sum(1 for h in tr if h["trunk_m"] == h["trunk_m"])), 1),
                "final_trunk_gate_cm": round(100 * self.gate), "directions": per_dir, "events": self.events,
                "retest_pairs": self._pairs()}

    def _pairs(self) -> List[dict]:
        """Baseline vs re-test on the SAME targets (the fair before/after measurement)."""
        def view(h):
            return {"clean": h["clean"], "touched": h["touched"], "reaction_s": h["reaction_s"],
                    "trunk_cm": None if h["trunk_m"] != h["trunk_m"] else round(100 * h["trunk_m"], 1), "rep": h["rep"]}
        base = [h for h in self.history if h["phase"] == "baseline"]
        ret = [h for h in self.history if h["phase"] == "retest"]
        return [{"target": f"{100 * b['fraction']:.0f}% {b['direction']}", "baseline": view(b), "retest": view(r)}
                for b, r in zip(base, ret) if (b["direction"], b["fraction"]) == (r["direction"], r["fraction"])]

    def save(self, path: str) -> None:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        out = {}
        for d, m in self.models.items():
            mean, (lo, hi) = m.threshold()
            out[d] = {"prior": [mean, max(0.05, (hi - lo) / 2.56)], "best": self.best[d]}
        json.dump(out, open(path, "w"), indent=1)

    @staticmethod
    def load_priors(path: str) -> Dict[str, dict]:
        return json.load(open(path)) if os.path.exists(path) else {}


def _azel(d: str) -> Tuple[float, float]:
    p = d.split()
    try:
        return float(p[0][2:]), float(p[1][2:])
    except (IndexError, ValueError):
        return 0.0, 0.0


def _spread_dirs(dirs: Sequence[str], k: int) -> List[str]:
    """Up to k directions far apart in (azimuth, elevation): most central first, then farthest-point picks."""
    if len(dirs) <= k:
        return list(dirs)
    pts = {d: np.array(_azel(d)) for d in dirs}
    chosen = [min(dirs, key=lambda d: (np.linalg.norm(pts[d]), d))]
    while len(chosen) < k:
        chosen.append(max((d for d in dirs if d not in chosen),
                          key=lambda d: (min(np.linalg.norm(pts[d] - pts[c]) for c in chosen), d)))
    return chosen
