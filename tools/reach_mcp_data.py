"""Read-only data layer for the ReachMate MCP server (tools/mcp_server.py).

Summarises what the session already writes: logs/live/state.json (live screen), logs/sessions/session_*.csv
(one row per rep) and logs/patients/<patient>.json (per-direction reach model). Nothing here commands the arm.
"""
from __future__ import annotations

import csv
import json
import os
import re
from typing import Callable

SAFE_NAME = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def _sessions_dir(root: str) -> str:
    return os.path.join(root, "logs", "sessions")


def _num(text: str) -> float | None:
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 3) if values else None


def _read_rows(path: str) -> list[dict]:
    with open(path, newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


def session_summary(path: str) -> dict:
    """Totals for one session CSV: touches, success rate, mean reaction time and trunk shift."""
    rows = _read_rows(path)
    touches = sum(r.get("result") == "touch" for r in rows)
    reactions = [v for v in (_num(r.get("reaction_s")) for r in rows) if v is not None]
    trunk = [v for v in (_num(r.get("trunk_shift_cm")) for r in rows) if v is not None]
    return {
        "session": os.path.basename(path)[len("session_"):-len(".csv")],
        "reps": len(rows),
        "touches": touches,
        "success_pct": round(100 * touches / len(rows)) if rows else None,
        "mean_reaction_s": _mean(reactions),
        "mean_trunk_cm": round(sum(trunk) / len(trunk), 1) if trunk else None,
        "lean_flagged_reps": sum(bool((r.get("agent") or "").strip()) for r in rows),
    }


def list_sessions(root: str, limit: int = 10) -> list[dict]:
    """Newest sessions first (by name, which carries the start time)."""
    folder = _sessions_dir(root)
    if not os.path.isdir(folder):
        return []
    names = sorted((n for n in os.listdir(folder) if n.startswith("session_") and n.endswith(".csv")), reverse=True)
    return [session_summary(os.path.join(folder, n)) for n in names[:max(1, min(limit, 100))]]


def get_session(root: str, session: str) -> dict:
    """Every rep of one session, e.g. session='20261207_093000'."""
    if not SAFE_NAME.match(session or ""):
        return {"error": "session must look like 20261207_093000"}
    path = os.path.join(_sessions_dir(root), f"session_{session}.csv")
    if not os.path.exists(path):
        return {"error": f"no session {session}"}
    rows = [{"rep": r.get("rep"), "target": r.get("target"), "result": r.get("result"),
             "reaction_s": _num(r.get("reaction_s")), "trunk_shift_cm": _num(r.get("trunk_shift_cm")),
             "note": (r.get("agent") or "").strip()} for r in _read_rows(path)]
    return {"summary": session_summary(path), "rows": rows}


def reach_history(root: str, patient: str = "demo") -> dict:
    """Per-direction reach estimate (% of the patient's measured arm reach), weakest direction first."""
    if not SAFE_NAME.match(patient or ""):
        return {"error": "patient name may use letters, digits, - and _ only"}
    path = os.path.join(root, "logs", "patients", f"{patient}.json")
    if not os.path.exists(path):
        return {"error": f"no reach history for {patient}"}
    with open(path) as f:
        model = json.load(f)
    dirs = [{"direction": name,
             "estimated_edge_pct": round(100 * d["prior"][0]) if d.get("prior") else None,
             "best_pct": round(100 * d["best"]) if d.get("best") is not None else None}
            for name, d in model.items()]
    dirs.sort(key=lambda d: (d["estimated_edge_pct"] is None, d["estimated_edge_pct"] or 0))
    return {"patient": patient, "directions": dirs,
            "note": "100% = the patient's own reach measured by the camera at the start of a session"}


def live_status(root: str, busy: Callable[[], bool]) -> dict:
    """What the live screen shows right now, without the event list; arm_busy is True while any arm tool runs."""
    path = os.path.join(root, "logs", "live", "state.json")
    try:
        with open(path) as f:
            state = json.load(f)
    except (OSError, ValueError):
        state = {"status": "no live state"}
    state = {k: v for k, v in state.items() if k not in ("events", "directions")}
    return {**state, "arm_busy": bool(busy())}
