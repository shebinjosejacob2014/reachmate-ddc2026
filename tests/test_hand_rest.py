"""Hand-at-rest rules."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.perception.hand_rest import hand_out, hands_at_rest, rest_positions, trunk_shift  # noqa: E402

SHO_Z = 0.40


def frame(lw=(-0.1, 0.9, 0.10), rw=(0.1, 0.9, 0.10), sho_shift=0.0):
    return {"l_wrist": np.array(lw), "r_wrist": np.array(rw),
            "l_sho": np.array([-0.18 + sho_shift, 0.95, SHO_Z]), "r_sho": np.array([0.18 + sho_shift, 0.95, SHO_Z])}


def hist_of(frames, dt=0.05, t0=0.0):
    return [(t0 + i * dt, f) for i, f in enumerate(frames)]


def test_rest_when_low_and_still():
    h = hist_of([frame()] * 30)
    ok, why = hands_at_rest(h, now=h[-1][0])
    assert ok, why


def test_not_rest_when_raised():
    h = hist_of([frame(lw=(-0.1, 0.8, 0.30))] * 30)
    ok, why = hands_at_rest(h, now=h[-1][0])
    assert not ok and "l_wrist" in why


def test_not_rest_when_moving():
    h = hist_of([frame(rw=(0.1 + 0.005 * i, 0.9, 0.10)) for i in range(30)])
    ok, why = hands_at_rest(h, now=h[-1][0])
    assert not ok and "moving" in why


def test_not_rest_when_unseen():
    f = frame()
    del f["r_wrist"]
    h = hist_of([f] * 30)
    assert not hands_at_rest(h, now=h[-1][0])[0]


def test_hand_out_raised_or_moved_or_lost():
    h = hist_of([frame()] * 30)
    now = h[-1][0]
    rest = rest_positions(h, now)
    assert hand_out(h, now, rest) is None
    h2 = h + hist_of([frame(lw=(-0.1, 0.8, 0.32))] * 5, t0=now + 0.05)
    assert "raised" in hand_out(h2, h2[-1][0], rest)
    h3 = h + hist_of([frame(rw=(0.25, 0.9, 0.10))] * 5, t0=now + 0.05)
    assert "moved" in hand_out(h3, h3[-1][0], rest)
    assert "not seen" in hand_out(h, now + 2.0, rest)


def test_trunk_shift_measures_lean():
    h = hist_of([frame()] * 5 + [frame(sho_shift=0.06)] * 5)
    ref = (frame()["l_sho"] + frame()["r_sho"]) / 2
    assert abs(trunk_shift(h, ref, since=0.0) - 0.06) < 1e-9


def test_rest_despite_keypoint_jitter():
    rng = np.random.default_rng(1)
    frames = [frame(lw=(-0.1 + rng.normal(0, 0.012), 0.9 + rng.normal(0, 0.012), 0.10 + rng.normal(0, 0.012)),
                    rw=(0.1 + rng.normal(0, 0.012), 0.9, 0.10)) for _ in range(30)]
    h = hist_of(frames)
    ok, why = hands_at_rest(h, now=h[-1][0])
    assert ok, why


def _trunk_hist(shifts, width=0.34):
    import numpy as np
    out = []
    for i, s in enumerate(shifts):
        l = np.array([0.0, 0.9 - s, 0.3]); r = l + np.array([width, 0.0, 0.0])
        out.append((float(i) / 30, {"l_sho": l, "r_sho": r}))
    return out


def test_trunk_shift_ignores_single_frame_glitch():
    import numpy as np
    from reachmate.perception.hand_rest import trunk_shift
    shifts = [0.02] * 20 + [0.58] + [0.03] * 20             # one bad frame (as in the 2026-12-06 final run)
    h = _trunk_hist(shifts)
    ref = np.array([0.17, 0.9, 0.3])
    assert trunk_shift(h, ref, 0.0) < 0.05


def test_trunk_shift_detects_sustained_lean():
    import numpy as np
    from reachmate.perception.hand_rest import trunk_shift
    shifts = [0.0] * 10 + [0.08] * 15 + [0.0] * 10
    assert abs(trunk_shift(_trunk_hist(shifts), np.array([0.17, 0.9, 0.3]), 0.0) - 0.08) < 0.01


def test_trunk_shift_drops_implausible_shoulder_width():
    import numpy as np
    from reachmate.perception.hand_rest import trunk_shift
    h = _trunk_hist([0.02] * 20) + [(1.0 + i / 30, {"l_sho": np.array([0.0, 0.3, 0.3]), "r_sho": np.array([0.05, 0.3, 0.3])}) for i in range(5)]
    assert trunk_shift(h, np.array([0.17, 0.9, 0.3]), 0.0) < 0.05


def test_trunk_shift_other_person_is_not_measurable():
    import math
    import numpy as np
    from reachmate.perception.hand_rest import trunk_shift
    h = _trunk_hist([0.45] * 20)                  # all frames 45 cm away: someone else, not a lean
    assert math.isnan(trunk_shift(h, np.array([0.17, 0.9, 0.3]), 0.0))
