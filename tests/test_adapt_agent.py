"""Adaptation agent: staircase per direction, compensation counts as failure, interleaving, persistence."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.coach.adapt_agent import AdaptAgent, Option, direction_of  # noqa: E402

LEVELS = (0.65, 0.75, 0.85, 0.95, 1.05)
DIRS = ("az+0 el+0", "az+30 el+0", "az+0 el+11")


def pool():
    return [Option(d, f, f"{100 * f:.0f}% {d}") for d in DIRS for f in LEVELS]


def test_direction_of_name():
    assert direction_of("82% az+15 el+11") == "az+15 el+11"


def test_starts_at_085_and_steps_up_after_three_clean_successes():
    a = AdaptAgent(pool())
    opt = next(o for o in pool() if o.direction == "az+0 el+0" and o.fraction == 0.85)
    for _ in range(3):
        a.update(opt, True, 1.2, 0.01)
    assert a.dirs["az+0 el+0"].levels[a.dirs["az+0 el+0"].level] == 0.95


def test_failure_steps_down():
    a = AdaptAgent(pool())
    opt = next(o for o in pool() if o.direction == "az+30 el+0" and o.fraction == 0.85)
    note = a.update(opt, False, None, 0.0)
    assert a.dirs["az+30 el+0"].levels[a.dirs["az+30 el+0"].level] == 0.75 and "no touch" in note


def test_trunk_lean_counts_as_failure():
    a = AdaptAgent(pool())
    opt = next(o for o in pool() if o.direction == "az+0 el+11" and o.fraction == 0.85)
    note = a.update(opt, True, 1.0, 0.08)
    assert "compensation" in note and a.dirs["az+0 el+11"].successes == 0


def test_converges_to_patient_limits_and_practises_the_weak_side():
    """Scripted patient: straight ahead reaches 105%, to the right only 75%, up 95%."""
    limit = {"az+0 el+0": 1.05, "az+30 el+0": 0.75, "az+0 el+11": 0.95}
    a = AdaptAgent(pool())
    picks = []
    for _ in range(60):
        opt, _why = a.next()
        picks.append(opt.direction)
        a.update(opt, opt.fraction <= limit[opt.direction] + 1e-9, 1.0, 0.01)
    lvl = {d: a.dirs[d].levels[a.dirs[d].level] for d in DIRS}
    assert lvl["az+0 el+0"] >= 0.95
    assert lvl["az+30 el+0"] <= 0.85
    assert 0.85 <= lvl["az+0 el+11"] <= 1.05
    assert all(picks.count(d) >= 10 for d in DIRS)                 # every direction practised
    assert picks.count("az+30 el+0") >= picks.count("az+0 el+0")   # weak side gets at least as much practice


def test_save_and_load_restores_levels(tmp_path):
    a = AdaptAgent(pool())
    opt = next(o for o in pool() if o.direction == "az+0 el+0" and o.fraction == 0.85)
    for _ in range(3):
        a.update(opt, True, 1.0, 0.0)
    p = str(tmp_path / "patient.json")
    a.save(p)
    b = AdaptAgent(pool())
    assert b.load(p) == len(DIRS)
    assert b.dirs["az+0 el+0"].levels[b.dirs["az+0 el+0"].level] == 0.95


def test_direction_failing_at_closest_level_is_skipped():
    a = AdaptAgent([Option("hard", f, f"{f} hard") for f in (0.85, 0.95)] +
                   [Option("easy", f, f"{f} easy") for f in (0.85, 0.95)])
    hard = next(o for o in a.opts.values() if o.direction == "hard" and o.fraction == 0.85)
    a.update(hard, False, None, 0.0)
    note = a.update(hard, False, None, 0.0)
    assert "out of reach today" in note
    assert all(a.next()[0].direction == "easy" for _ in range(5))
    assert a.summary()["hard"]["out_of_reach"]
