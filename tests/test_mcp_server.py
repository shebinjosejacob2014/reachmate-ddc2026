"""ReachMate MCP server data layer: read-only summaries of live state, sessions and reach history, and a safe stop.
No arm commands; starting motion is deliberately not exposed."""
import json
import os
import sys

sys.path[:0] = [os.path.join(os.path.dirname(__file__), ".."), os.path.join(os.path.dirname(__file__), "..", "tools")]
import reach_mcp_data as rd  # noqa: E402

CSV = ("rep,target,result,reaction_s,peak_x_threshold,trunk_shift_cm,agent\n"
       "1,115% az+0 el+0,touch,3.23,2.2,2.3,\n"
       "2,110% az+30 el+0,touch,2.92,2.0,2.4,\n"
       '3,120% az-30 el+20,timeout,,,6.1,"Sit back - reach with your arm"\n')


def make_root(tmp_path):
    for d in ("logs/live", "logs/sessions", "logs/patients"):
        (tmp_path / d).mkdir(parents=True)
    (tmp_path / "logs/sessions/session_20261207_093000.csv").write_text(CSV)
    (tmp_path / "logs/sessions/session_20261206_200000.csv").write_text(CSV.split("\n")[0] + "\n" + CSV.split("\n")[1] + "\n")
    (tmp_path / "logs/patients/demo.json").write_text(json.dumps(
        {"az+0 el+0": {"prior": [1.12, 0.14], "best": 1.15}, "az-30 el+20": {"prior": [0.95, 0.2], "best": 0.9}}))
    (tmp_path / "logs/live/state.json").write_text(json.dumps(
        {"status": "running", "rep": 2, "reps": 3, "phase": "baseline", "target": "115% az+0 el+0",
         "instruction": "REACH and touch the gripper", "success_pct": 100, "events": [1, 2, 3], "directions": {}}))
    return str(tmp_path)


def test_session_summary_counts_touches_and_means(tmp_path):
    s = rd.session_summary(os.path.join(make_root(tmp_path), "logs/sessions/session_20261207_093000.csv"))
    assert s["reps"] == 3 and s["touches"] == 2
    assert s["success_pct"] == 67
    assert abs(s["mean_reaction_s"] - 3.075) < 0.01   # only reps with a reaction time
    assert s["mean_trunk_cm"] == 3.6
    assert s["lean_flagged_reps"] == 1


def test_list_sessions_newest_first_and_limited(tmp_path):
    root = make_root(tmp_path)
    out = rd.list_sessions(root, limit=1)
    assert len(out) == 1 and out[0]["session"] == "20261207_093000"
    assert [s["session"] for s in rd.list_sessions(root)] == ["20261207_093000", "20261206_200000"]


def test_get_session_rows_and_unknown_name(tmp_path):
    root = make_root(tmp_path)
    rows = rd.get_session(root, "20261207_093000")["rows"]
    assert rows[2]["result"] == "timeout" and rows[2]["note"] == "Sit back - reach with your arm"
    assert "error" in rd.get_session(root, "nope")


def test_session_name_cannot_escape_folder(tmp_path):
    root = make_root(tmp_path)
    assert "error" in rd.get_session(root, "../../etc/passwd")
    assert "error" in rd.reach_history(root, "../demo")


def test_reach_history_sorted_weakest_first(tmp_path):
    h = rd.reach_history(make_root(tmp_path), "demo")
    assert [d["direction"] for d in h["directions"]] == ["az-30 el+20", "az+0 el+0"]
    assert h["directions"][0] == {"direction": "az-30 el+20", "estimated_edge_pct": 95, "best_pct": 90}


def test_reach_history_missing_patient(tmp_path):
    assert "error" in rd.reach_history(make_root(tmp_path), "nobody")


def test_live_status_drops_event_list(tmp_path):
    st = rd.live_status(make_root(tmp_path), busy=lambda: True)
    assert st["status"] == "running" and st["arm_busy"] is True and "events" not in st


def test_live_status_when_no_state_file(tmp_path):
    st = rd.live_status(str(tmp_path), busy=lambda: False)
    assert st["status"] == "no live state" and st["arm_busy"] is False
