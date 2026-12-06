#!/usr/bin/env python3
"""Serve the live session screen: http://<board>:8080  (open in Chrome on the Mac / big screen).

  python tools/live_server.py [--port 8080] [--session-args "--init-hand left --reps 12 --shadow --demo ..."]
Serves tools/live_page.html and logs/live/{state.json, frame.jpg} (written by the session, live_state.py).
POST api/start  clears the history (as api/clear) and starts one session (logs/run_session.sh) if none is running
                (the page asks for confirmation).
POST api/clear  archives the previous session's screen state and the patient's reach history, then resets them.
Never commands the arm itself; the session it starts runs all of its own preflight and safety checks.
"""
import argparse
import functools
import http.server
import json
import os
import shlex
import shutil
import subprocess
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
LIVE = os.path.join(ROOT, "logs", "live")
PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "live_page.html")
PATIENTS = os.path.join(ROOT, "logs", "patients")
ARCHIVE = os.path.join(ROOT, "logs", "archive")
DEFAULT_ARGS = "--init-hand left --reps 12 --shadow --demo --patient demo --yes"
BUSY_PATTERN = "[p]7_rehab_session.py|[p]7_calib_capture.py|[p]7_random_motion.py|[p]7_gravity_comp.py"


def arm_busy() -> bool:
    """True if any tool that drives the arm is running."""
    return subprocess.run(["pgrep", "-f", BUSY_PATTERN], capture_output=True).returncode == 0


def start_session(args: str) -> dict:
    if arm_busy():
        return {"ok": False, "message": "A session or arm tool is already running."}
    if subprocess.run(["pgrep", "-f", "[l]ive_preview.py"], capture_output=True).returncode == 0:
        open(os.path.join(ROOT, "STOP_PREVIEW"), "w").close()        # preview holds the camera: stop it first
        time.sleep(3.0)
    os.makedirs(os.path.join(ROOT, "logs", "sessions"), exist_ok=True)
    out = open(os.path.join(ROOT, "logs", "sessions", time.strftime("web_start_%Y%m%d_%H%M%S.log")), "w")
    subprocess.Popen(["bash", os.path.join(ROOT, "logs", "run_session.sh"), *shlex.split(args)], cwd=ROOT,
                     stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
    return {"ok": True, "message": "Session starting - follow the instructions on screen."}


def stop_session() -> dict:
    """Ask the running session to stop: it brakes the arm (idle) and exits; never an e-stop."""
    r = subprocess.run(["pkill", "-TERM", "-f", "^.venv/bin/python -u tools/p7_rehab_session"], capture_output=True)
    return {"ok": r.returncode == 0, "message": "Stopping - the arm brakes where it is." if r.returncode == 0
            else "No session is running."}


def clear_history(patient: str) -> dict:
    if arm_busy():
        return {"ok": False, "message": "Stop the running session first."}
    dest = os.path.join(ARCHIVE, time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(dest, exist_ok=True)
    moved = []
    for src in (os.path.join(LIVE, "state.json"), os.path.join(PATIENTS, f"{patient}.json")):
        if os.path.exists(src):
            shutil.move(src, os.path.join(dest, os.path.basename(src)))
            moved.append(os.path.basename(src))
    fresh = {"t": time.time(), "instruction": "Ready for a new session", "instr_id": 0, "events": [], "event_id": 0,
             "rep": 0, "reps": 0, "phase": "", "target": "", "success_pct": None, "directions": {}, "status": "idle"}
    tmp = os.path.join(LIVE, "state.json.tmp")
    with open(tmp, "w") as f:
        json.dump(fresh, f)
    os.replace(tmp, os.path.join(LIVE, "state.json"))
    return {"ok": True, "message": f"Cleared. Archived {', '.join(moved) or 'nothing'} to logs/archive/."}


class Handler(http.server.SimpleHTTPRequestHandler):
    session_args = DEFAULT_ARGS

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *a):
        pass

    def _json(self, code: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _patient(self) -> str:
        pat = shlex.split(self.session_args) + ["--patient", "demo"]
        return pat[pat.index("--patient") + 1]

    def do_POST(self):
        try:
            if self.path.rstrip("/").endswith("/api/start"):          # a new session starts from a clean history
                cleared = clear_history(self._patient())
                if not cleared["ok"]:
                    self._json(200, cleared)
                    return
                self._json(200, start_session(self.session_args))
            elif self.path.rstrip("/").endswith("/api/stop"):
                self._json(200, stop_session())
            elif self.path.rstrip("/").endswith("/api/clear"):
                self._json(200, clear_history(self._patient()))
            else:
                self._json(404, {"ok": False, "message": "unknown action"})
        except Exception as e:  # noqa: BLE001 - report to the page, never crash the server
            self._json(500, {"ok": False, "message": f"error: {e}"})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--session-args", default=DEFAULT_ARGS)
    a = ap.parse_args()
    os.makedirs(LIVE, exist_ok=True)
    shutil.copy(PAGE, os.path.join(LIVE, "index.html"))
    assets = os.path.join(os.path.dirname(PAGE), "live_assets")   # bundled font etc. (board is offline)
    if os.path.isdir(assets):
        shutil.copytree(assets, os.path.join(LIVE, "assets"), dirs_exist_ok=True)
    Handler.session_args = a.session_args
    srv = http.server.ThreadingHTTPServer(("0.0.0.0", a.port), functools.partial(Handler, directory=LIVE))
    print(f"live screen on http://0.0.0.0:{a.port}  (Ctrl-C to stop)", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
