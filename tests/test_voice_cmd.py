"""Voice command decision logic (pure: no audio, no model)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.live.voice_cmd import COMMANDS, CommandFilter  # noqa: E402


def test_mapping_covers_all_commands_and_synonyms():
    f = CommandFilter()
    assert {f.map_keyword(c) for c in COMMANDS} == set(COMMANDS)
    assert f.map_keyword("Too  Hard") == "easier"
    assert f.map_keyword("too_easy") == "harder"
    assert f.map_keyword("hello") is None


def test_confidence_threshold():
    f = CommandFilter(min_conf=0.6)
    assert f.accept("harder", 0.5, 0.0) is None
    assert f.accept("harder", 0.7, 0.1).command == "harder"


def test_debounce_per_command():
    f = CommandFilter(debounce_s=2.0)
    assert f.accept("easier", 1.0, 0.0) is not None
    assert f.accept("easier", 1.0, 1.0) is None          # repeated within 2 s
    assert f.accept("harder", 1.0, 1.0) is not None      # other command not blocked
    assert f.accept("easier", 1.0, 2.5) is not None


def test_stop_has_short_debounce():
    f = CommandFilter(debounce_s=2.0, stop_debounce_s=0.5)
    assert f.accept("stop", 1.0, 0.0) is not None
    assert f.accept("halt", 1.0, 0.3) is None
    assert f.accept("stop", 1.0, 0.6) is not None


def test_unknown_word_never_triggers():
    f = CommandFilter(min_conf=0.0)
    assert all(f.accept(w, 1.0, i) is None for i, w in enumerate(["go", "top", "hard", "easy", "pose"]))
