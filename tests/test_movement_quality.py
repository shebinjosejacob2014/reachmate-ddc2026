"""Movement quality: smoothness (SPARC, peaks), straightness, joint angles, trunk lean, robustness, summary."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.coach import movement_quality as mq  # noqa: E402

S = np.array([-0.05, 0.85, 0.28])           # left shoulder
R_SHO = np.array([0.29, 0.86, 0.28])
HIPS = {"l_hip": np.array([0.0, 0.85, -0.20]), "r_hip": np.array([0.26, 0.85, -0.20])}
P0 = S + np.array([0.0, -0.15, -0.35])      # palm resting in the lap
P1 = S + np.array([0.0, -0.45, 0.0])        # palm reached forward at shoulder height


def minjerk(tau):
    tau = np.clip(tau, 0, 1)
    return 10 * tau ** 3 - 15 * tau ** 4 + 6 * tau ** 5


def body(palm, sho=S, r_sho=R_SHO):
    d = (palm - sho) / np.linalg.norm(palm - sho)
    wrist = palm - mq.HAND_EXT_M * d
    return {"l_sho": sho.copy(), "r_sho": r_sho.copy(), "l_elbow": wrist - 0.25 * d, "l_wrist": wrist, **HIPS}


def reach_hist(path_fn, T=1.2, pre=0.5, post=0.5, fs=30.0, trunk=None):
    hist = []
    for t in np.arange(0, pre + T + post, 1 / fs):
        tau = (t - pre) / T
        palm = path_fn(tau, t)
        shift = trunk(tau) if trunk else np.zeros(3)
        hist.append((float(t), body(palm + shift, S + shift, R_SHO + shift)))
    return hist


def smooth_path(tau, t):
    return P0 + minjerk(tau) * (P1 - P0)


def tremor_path(tau, t):
    """3 Hz oscillation along the movement (speed modulation, as in intention tremor / jerky control)."""
    on = 1.0 if 0 < tau < 1 else 0.0
    u = (P1 - P0) / np.linalg.norm(P1 - P0)
    return smooth_path(tau, t) + on * 0.012 * np.sin(2 * np.pi * 3.0 * t) * u


def two_sub_path(tau, t):
    mid = P0 + 0.6 * (P1 - P0)
    if tau < 0.5:
        return P0 + minjerk(tau / 0.5) * (mid - P0)
    return mid + minjerk((tau - 0.5) / 0.5) * (P1 - mid)


def curved_path(tau, t):
    s = minjerk(tau)
    return P0 + s * (P1 - P0) + np.array([0.12 * np.sin(np.pi * s), 0, 0])


def test_smooth_minimum_jerk_reach():
    q = mq.rep_quality(reach_hist(smooth_path))
    assert q["n_peaks"] == 1
    assert -1.9 < q["sparc"] < -1.4
    assert q["straightness"] > 0.97
    assert 0.9 < q["movement_time_s"] < 1.4
    assert 0.35 < q["time_to_peak_frac"] < 0.65


def test_tremor_and_submovements_are_less_smooth():
    smooth = mq.rep_quality(reach_hist(smooth_path))
    trem = mq.rep_quality(reach_hist(tremor_path))
    sub = mq.rep_quality(reach_hist(two_sub_path))
    assert trem["sparc"] < smooth["sparc"] - 0.2
    assert sub["sparc"] < smooth["sparc"]
    assert sub["n_peaks"] >= 2
    # small (12 mm) tremor is at the level of markerless keypoint jitter: it must lower smoothness (SPARC, above),
    # but is deliberately not counted as separate submovements (that made noise look like 55 corrections)


def test_curved_path_less_straight():
    assert mq.rep_quality(reach_hist(curved_path))["straightness"] < \
        mq.rep_quality(reach_hist(smooth_path))["straightness"] - 0.03


def test_elbow_and_shoulder_angles_known_geometry():
    sho, elb = S, S + np.array([0, -0.28, 0])          # upper arm horizontal forward
    hist = []
    for t in np.arange(0, 1.5, 1 / 30):
        wrist = elb + np.array([0, -0.25, 0]) if t > 0.75 else elb + np.array([0, 0, -0.25])
        hist.append((t, {"l_sho": sho, "r_sho": R_SHO, "l_elbow": elb, "l_wrist": wrist, **HIPS}))
    grid = np.arange(0, 1.5, 1 / 30)
    a = mq.joint_angles(hist, grid)
    assert abs(a["elbow_ext_max_deg"] - 180) < 2
    assert abs(a["shoulder_elev_max_deg"] - 90) < 3


def test_trunk_lean_detected():
    lean = lambda tau: np.array([0, -0.08, 0]) * minjerk(tau)   # noqa: E731 - 8 cm forward lean
    q = mq.rep_quality(reach_hist(smooth_path, trunk=lean))
    assert 6.5 < q["trunk_disp_max_cm"] < 9.0
    assert q["compensation"] is True
    q0 = mq.rep_quality(reach_hist(smooth_path))
    assert q0["trunk_disp_max_cm"] < 1.0 and q0["compensation"] is False


def test_missing_frames_and_outlier_jumps():
    h = reach_hist(smooth_path)
    clean = mq.rep_quality(h)
    bad = []
    for i, (t, pts) in enumerate(h):
        p = dict(pts)
        if i % 4 == 1:
            p.pop("l_wrist")                                   # 25% frames missing the wrist
        if i in (30, 31):
            p["l_wrist"] = p.get("l_wrist", S) + np.array([0.0, 0.0, 0.9])   # 2-frame detection jump
        if i == 40:
            p["l_wrist"] = p.get("l_wrist", S) + np.array([0.0, 0.2, 0.0])   # 1-frame spike below jump limit
        bad.append((t, p))
    q = mq.rep_quality(bad)
    assert q["n_peaks"] == 1
    assert abs(q["sparc"] - clean["sparc"]) < 0.3
    assert abs(q["peak_speed_m_s"] - clean["peak_speed_m_s"]) / clean["peak_speed_m_s"] < 0.15


def test_empty_and_short_never_raise():
    assert mq.rep_quality([])["sparc"] is None
    assert mq.rep_quality([(0.0, {"l_wrist": S})])["movement_time_s"] is None
    still = [(t, body(P0)) for t in np.arange(0, 1, 1 / 30)]
    assert mq.rep_quality(still)["movement_time_s"] is None
    assert mq.session_summary([])["lines"] == []


def test_touch_time_ends_window():
    h = reach_hist(smooth_path)
    q = mq.rep_quality(h, touch_t=0.5 + 0.6)
    assert q["movement_time_s"] < 0.7


def test_summary_marks_improvement():
    early = [mq.rep_quality(reach_hist(two_sub_path)) for _ in range(3)]
    late = [mq.rep_quality(reach_hist(smooth_path)) for _ in range(3)]
    s = mq.session_summary(early + late)
    assert s["metrics"]["sparc"]["better"] is True
    assert s["metrics"]["n_peaks"]["better"] is True
    assert any(line.startswith("Smoother (SPARC)") and "better" in line for line in s["lines"])


def test_implausible_speed_is_flagged_not_reported():
    fast = [(t / 6, p) for t, p in reach_hist(smooth_path)]           # same path 6x faster: > 2.5 m/s
    q = mq.rep_quality(fast)
    assert q["valid"] is False and q["peak_speed_m_s"] is None and q["sparc"] is None


def test_jittery_tracking_still_one_movement():
    rng = np.random.default_rng(1)
    noisy = [(t, {k: v + (rng.normal(0, 0.008, 3) if k in ("l_wrist", "l_elbow") else 0) for k, v in p.items()})
             for t, p in reach_hist(smooth_path)]                     # 8 mm keypoint jitter, as measured
    q = mq.rep_quality(noisy)
    assert q["n_peaks"] <= 2 and q["sparc"] > -2.5


def test_summary_ignores_misses_and_invalid():
    good = mq.rep_quality(reach_hist(smooth_path))
    s = mq.session_summary([{**good, "touched": False}, {**good, "valid": False}, good, good])
    assert s["n_reps"] == 2


def test_fair_summary_pairs_same_targets():
    jerky = mq.rep_quality(reach_hist(two_sub_path))
    smooth = mq.rep_quality(reach_hist(smooth_path))
    reps = [{**jerky, "phase": "baseline", "target": "95% az+0 el+0"},
            {**jerky, "phase": "baseline", "target": "100% az+25 el+0"},
            {**smooth, "phase": "train", "target": "90% az+0 el+0"},
            {**smooth, "phase": "retest", "target": "95% az+0 el+0"},
            {**smooth, "phase": "retest", "target": "100% az+25 el+0"}]
    f = mq.fair_summary(reps)
    assert f["basis"] == "same targets" and f["n_pairs"] == 2
    assert f["metrics"]["sparc"]["better"] is True and f["metrics"]["n_peaks"]["better"] is True
    assert f["lines"][0].startswith("Same 2 target")


def test_fair_summary_falls_back_and_says_so():
    smooth = mq.rep_quality(reach_hist(smooth_path))
    f = mq.fair_summary([smooth, smooth, smooth])
    assert "different targets" in f["basis"]


def test_shoulder_hike_measured():
    h = []
    for t, p in reach_hist(smooth_path):
        lift = 0.05 if t > 0.9 else 0.0                       # training shoulder rises 5 cm during the reach
        h.append((t, {**p, "l_sho": p["l_sho"] + np.array([0, 0, lift])}))
    assert mq.rep_quality(h)["shoulder_hike_cm"] > 3.5
    assert mq.rep_quality(reach_hist(smooth_path))["shoulder_hike_cm"] < 1.0


def test_fatigue_signal():
    good = {"sparc": -1.6, "movement_time_s": 1.0, "trunk_disp_max_cm": 2.0, "touched": True, "valid": True}
    tired = {"sparc": -2.6, "movement_time_s": 1.6, "trunk_disp_max_cm": 2.0, "touched": True, "valid": True}
    assert mq.fatigue_signal([good] * 4) is None
    assert mq.fatigue_signal([good] * 4 + [tired] * 3) is not None
    assert mq.fatigue_signal([good, tired]) is None                 # too few reps to judge
