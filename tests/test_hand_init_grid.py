"""3D target candidates: dense grid, binned direction labels, every level/direction label unique."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.coach import hand_init  # noqa: E402
from reachmate.coach.adapt_agent import direction_of  # noqa: E402


def test_candidates_cover_3d_with_binned_directions():
    S = np.array([-0.05, 0.85, 0.28])
    H = S + 0.48 * np.array([0.05, -0.99, 0.10])
    c = hand_init._shell_candidates(S, H)
    names = [hand_init.candidate_name(f, az, el) for f, az, el, _ in c]
    dirs = {direction_of(n) for n in names}
    assert len(dirs) >= 9                          # left/centre/right x low/mid/high at least
    els = {d.split()[1] for d in dirs}
    azs = {d.split()[0] for d in dirs}
    assert len(els) >= 3 and len(azs) >= 3
