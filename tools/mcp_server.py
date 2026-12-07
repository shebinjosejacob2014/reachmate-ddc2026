#!/usr/bin/env python3
"""ReachMate MCP server: lets a therapist's AI assistant read session results and stop a session.

  python tools/mcp_server.py            # stdio transport (an MCP client launches it, e.g. over SSH)

Tools: live_status, list_sessions, get_session, reach_history (read-only) and stop_session (brakes the arm where
it is, never an e-stop). Starting a session is deliberately NOT exposed: motion only starts from the live screen,
next to the arm, after the operator checks the area.
"""
import os
import sys

from mcp.server.mcpserver import MCPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import live_server  # noqa: E402
import reach_mcp_data as rd  # noqa: E402

mcp = MCPServer("reachmate", instructions=(
    "ReachMate is a robotic reach-training coach for stroke rehabilitation (AIRBOT P7 arm + depth camera on a "
    "D-Robotics RDK S100P). Reach is in % of the patient's own camera-measured arm reach; directions are azimuth "
    "(az, + = to the patient's left) and elevation (el) in degrees. 'note' on a rep is the coach's posture "
    "feedback (trunk lean or shoulder hiking - that rep was not counted). You cannot start arm motion."))


@mcp.tool()
def live_status() -> dict:
    """Current live-screen state: status, rep x of y, phase, target, instruction, success %, arm_busy."""
    return rd.live_status(ROOT, live_server.arm_busy)


@mcp.tool()
def list_sessions(limit: int = 10) -> list[dict]:
    """Recent sessions, newest first: reps, touches, success %, mean reaction time, mean trunk shift, lean flags."""
    return rd.list_sessions(ROOT, limit)


@mcp.tool()
def get_session(session: str) -> dict:
    """All reps of one session (name as returned by list_sessions, e.g. '20261207_093000')."""
    return rd.get_session(ROOT, session)


@mcp.tool()
def reach_history(patient: str = "demo") -> dict:
    """Per-direction reach model for a patient, weakest direction first (estimated edge and best touch, in %)."""
    return rd.reach_history(ROOT, patient)


@mcp.tool()
def stop_session() -> dict:
    """Stop the running session safely: the arm brakes where it is and the session ends (not an e-stop)."""
    return live_server.stop_session()


if __name__ == "__main__":
    mcp.run()
