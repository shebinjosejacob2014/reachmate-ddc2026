"""Per-direction psychometric reach model (Psi / QUEST+ style grid posterior), as designed in
plan/notes/P3_adaptive_coach.md section 1.

Distance d is a FRACTION of the measured comfortable reach (1.0 = the initialiser's touch point).
  P(clean touch | d) = gamma + (1 - gamma - lam) / (1 + exp((d - theta) / s))
theta = reach threshold (50% point, the envelope edge in that direction), s = spread.
Grid posterior over (theta, s); prior theta ~ N(1.0, 0.15) (by construction the comfortable reach), s uniform.
  d_at(0.8) -> training distance (80% success, the evidence-based challenge point)
  threshold() -> posterior mean theta and an 80% credible interval (the envelope edge with uncertainty)
"""
from __future__ import annotations

from typing import Tuple

import numpy as np

GAMMA = 0.02          # touch by chance / lucky
LAMBDA = 0.05         # lapse (missed despite being able: distraction, detection miss)
THETA_GRID = np.arange(0.40, 1.50001, 0.01)
S_GRID = np.geomspace(0.02, 0.25, 10)
PRIOR_MEAN, PRIOR_SD = 1.0, 0.15


def p_clean(d, theta, s):
    return GAMMA + (1.0 - GAMMA - LAMBDA) / (1.0 + np.exp((np.asarray(d) - theta) / s))


class ReachModel:
    def __init__(self, prior_mean: float = PRIOR_MEAN, prior_sd: float = PRIOR_SD):
        T, S = np.meshgrid(THETA_GRID, S_GRID, indexing="ij")
        self.T, self.S = T, S
        logp = -0.5 * ((T - prior_mean) / prior_sd) ** 2
        self.logpost = logp - logp.max()
        self.n = 0

    def _post(self) -> np.ndarray:
        p = np.exp(self.logpost - self.logpost.max())
        return p / p.sum()

    def update(self, d: float, success: bool) -> None:
        pc = np.clip(p_clean(d, self.T, self.S), 1e-9, 1 - 1e-9)
        self.logpost += np.log(pc if success else 1.0 - pc)
        self.n += 1

    def predict(self, d: float) -> float:
        """Posterior-predictive probability of a clean touch at distance d."""
        return float((self._post() * p_clean(d, self.T, self.S)).sum())

    def d_at(self, p: float, lo: float = 0.3, hi: float = 1.6) -> float:
        """Distance where the predicted clean-touch probability equals p (predict() decreases with d)."""
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if self.predict(mid) > p:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    def threshold(self, ci: float = 0.8) -> Tuple[float, Tuple[float, float]]:
        pt = self._post().sum(axis=1)
        mean = float((pt * THETA_GRID).sum())
        cdf = np.cumsum(pt)
        a = (1.0 - ci) / 2.0
        return mean, (float(THETA_GRID[np.searchsorted(cdf, a)]), float(THETA_GRID[np.searchsorted(cdf, 1 - a)]))

    def summary(self) -> dict:
        m, (lo, hi) = self.threshold()
        return {"theta": round(m, 3), "ci80": [round(lo, 3), round(hi, 3)], "d80": round(self.d_at(0.8), 3),
                "n": self.n}
