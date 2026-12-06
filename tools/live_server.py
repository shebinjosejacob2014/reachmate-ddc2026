#!/usr/bin/env python3
"""Serve the live session screen: http://<board>:8080  (open in Chrome on the Mac / big screen).

  python tools/live_server.py [--port 8080]
Serves tools/live_page.html and logs/live/{state.json, frame.jpg} (written by the session, live_state.py).
Read-only; never touches the arm.
"""
import argparse
import functools
import http.server
import os
import shutil

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LIVE = os.path.join(ROOT, "logs", "live")
PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "live_page.html")


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *a):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8080)
    a = ap.parse_args()
    os.makedirs(LIVE, exist_ok=True)
    shutil.copy(PAGE, os.path.join(LIVE, "index.html"))
    srv = http.server.ThreadingHTTPServer(("0.0.0.0", a.port), functools.partial(Handler, directory=LIVE))
    print(f"live screen on http://0.0.0.0:{a.port}  (Ctrl-C to stop)", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
