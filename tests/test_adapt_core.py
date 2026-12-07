"""Adaptive core: phases, 80% targeting, compensation gating, unlock, events, before/after report."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.coach.adapt_core import AdaptCore, Option  # noqa: E402
from reachmate.coach.reach_model import p_clean  # noqa: E402

LEVELS = (0.65, 0.75, 0.85, 0.95, 1.05, 1.15)
DIRS = ("az+0 el-2", "az+15 el-2", "az+0 el+11")


def pool():
    return [Option(d, f, f"{100 * f:.0f}% {d}") for d in DIRS for f in LEVELS]


def run(core, true_theta, n, seed=0, lean=0.01, improve=0.0):
    rng = np.random.default_rng(seed)
    phases = []
    for i in range(n):
        opt, ph, why = core.next()
        phases.append(ph)
        th = true_theta[opt.direction] + improve * i / n
        touched = rng.random() < p_clean(opt.fraction, th, 0.04)
        core.update(opt, ph, touched, 1.5, lean)
    return phases


def test_phase_order():
    core = AdaptCore(pool(), n_reps=20)
    ph = run(core, {d: 1.0 for d in DIRS}, 20)
    assert ph[:2] == ["warmup", "warmup"]
    assert ph[2] == "baseline" and ph[-1] == "retest"
    assert "train" in ph


def test_high_direction_locked_until_unlocked():
    core = AdaptCore(pool(), n_reps=40)
    assert "az+0 el+11" in core.locked
    run(core, {d: 1.1 for d in DIRS}, 40)
    assert "az+0 el+11" in core.unlocked
    assert any("Unlocked" in e for e in core.events)


def test_compensated_touch_is_not_success():
    core = AdaptCore(pool(), n_reps=10)
    run(core, {d: 1.2 for d in DIRS}, 10, lean=0.08)
    assert all(not h["clean"] for h in core.history)
    assert any("Sit back" in e for e in core.events)


def test_improving_patient_report_shows_gain_and_events():
    core = AdaptCore(pool(), n_reps=50)
    run(core, {"az+0 el-2": 0.85, "az+15 el-2": 0.8, "az+0 el+11": 0.85}, 50, seed=2, improve=0.25)
    rep = core.report()
    gains = [v["change_pct"] for v in rep["directions"].values() if v["change_pct"] is not None]
    assert gains and max(gains) > 5
    assert any("Level up" in e or "personal best" in e for e in core.events)


def test_targets_track_80_percent_point():
    core = AdaptCore(pool(), n_reps=60)
    run(core, {d: 0.95 for d in DIRS}, 60, seed=4)
    train = [h for h in core.history if h["phase"] == "train"]
    rate = sum(h["clean"] for h in train) / len(train)
    assert 0.55 <= rate <= 0.95


def test_save_load_priors(tmp_path):
    core = AdaptCore(pool(), n_reps=20)
    run(core, {d: 1.0 for d in DIRS}, 20)
    p = str(tmp_path / "p.json")
    core.save(p)
    pri = AdaptCore.load_priors(p)
    core2 = AdaptCore(pool(), n_reps=20, priors=pri)
    for d in DIRS:
        assert abs(core2.models[d].threshold()[0] - core.models[d].threshold()[0]) < 0.05


def test_no_same_direction_twice_in_a_row_when_alternatives_exist():
    core = AdaptCore(pool(), n_reps=30)
    run(core, {d: 1.1 for d in DIRS}, 30, seed=5)
    train = [h["direction"] for h in core.history if h["phase"] == "train"]
    assert len(train) > 5
    assert all(a != b for a, b in zip(train, train[1:]))


DEMO_DIRS = ("az+0 el+0", "az+25 el+0", "az+50 el+0", "az+0 el+20", "az+25 el+20", "az-25 el+0")


def demo_pool():
    return [Option(d, f, f"{100 * f:.0f}% {d}") for d in DEMO_DIRS for f in LEVELS]


def test_demo_unlocks_all_and_never_repeats_recent_targets():
    core = AdaptCore(demo_pool(), n_reps=12, unlock_all=True)
    assert core.unlocked == set(DEMO_DIRS) and not core.locked
    names = []
    for i in range(12):
        opt, ph, _ = core.next()
        names.append(opt.key)
        core.update(opt, ph, True, 1.5, 0.01)
    for i in range(len(names)):
        assert names[i] not in names[max(0, i - 3):i], names
    assert len({n.split(" ", 1)[1] for n in names}) >= 5          # spread over most directions
    assert "train" in [h["phase"] for h in core.history]         # probes capped: training still happens


def test_retest_repeats_exact_baseline_targets_and_reports_pairs():
    core = AdaptCore(demo_pool(), n_reps=14, unlock_all=True)
    for _ in range(14):
        opt, ph, _ = core.next()
        core.update(opt, ph, True, 1.5, 0.01)
    base = [(h["direction"], h["fraction"]) for h in core.history if h["phase"] == "baseline"]
    ret = [(h["direction"], h["fraction"]) for h in core.history if h["phase"] == "retest"]
    assert base and ret == base
    pairs = core.report()["retest_pairs"]
    assert len(pairs) == len(base) and all(p["baseline"]["clean"] and p["retest"]["clean"] for p in pairs)


def test_ease_lowers_next_training_targets():
    core = AdaptCore(demo_pool(), n_reps=30, unlock_all=True)
    while core.phase() != "train":
        opt, ph, _ = core.next(); core.update(opt, ph, True, 1.5, 0.01)
    opt, ph, _ = core.next()
    normal = opt.fraction
    core.ease(2)
    eased, _, why = core.next()
    assert "easier" in why
    lv = core.levels[eased.direction]
    assert eased.fraction <= core._snap(eased.direction, core.models[eased.direction].d_at(0.8), True)
