#!/usr/bin/env python3
"""Coach voice on the Mac (independent of the browser): reads the live state from the board's page server and
speaks each new instruction and milestone with macOS `say`.

  python3 tools/mac_voice.py [--url http://127.0.0.1:8080/state.json] [--voice Samantha] [--rate 175]
Needs the page server reachable (ssh forward of port 8080). Keep the page's own voice OFF to avoid double speech.
Stops with Ctrl-C.
"""
import argparse
import json
import re
import subprocess
import time
import urllib.request

SAME_TEXT_GAP_S = 8.0          # the same sentence is not repeated within this time (sessions repeat prompts)
GUIDANCE_GAP_S = 60.0          # seat / position guidance: at most once a minute, whatever the numbers in it
GUIDANCE = re.compile(r"please move|move the chair|move about|turn the chair|sit (down|in the chair)|too close|"
                      r"shoulders? \d+ cm|left shoulder|good position|hands in your lap and keep", re.I)
SKIP_EVENTS = re.compile(r"^touch!|^no touch", re.I)


def clean(text: str) -> str:
    """Spoken form: drop bracketed details, turn direction labels into words."""
    t = re.sub(r"\(.*?\)", "", text or "")

    def direction(m):
        az, el = int(m.group(1)), int(m.group(2))
        side = "ahead" if az == 0 else f"{abs(az)} degrees to the {'right' if az > 0 else 'left'}"
        return ("high, " if el > 3 else "low, " if el < -3 else "") + side
    t = re.sub(r"az([+-]?\d+)\s+el([+-]?\d+)", direction, t)
    return re.sub(r"\s*->\s*", " to ", t).strip()


def fetch(url: str):
    with urllib.request.urlopen(url + "?t=%d" % int(time.time() * 1000), timeout=2) as r:
        return json.loads(r.read())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8080/state.json")
    ap.add_argument("--voice", default="Samantha")
    ap.add_argument("--rate", type=int, default=175)
    a = ap.parse_args()
    last_instr, last_event, said = None, None, {}
    speaker = None
    print("coach voice on - Ctrl-C to stop", flush=True)
    while True:
        try:
            s = fetch(a.url)
        except Exception:  # noqa: BLE001 - page server not reachable yet: keep trying
            time.sleep(1.0)
            continue
        lines = []
        if s.get("instr_id") != last_instr:
            if last_instr is not None:
                lines.append(s.get("instruction", ""))
            last_instr = s.get("instr_id")
        evs = s.get("events") or []
        top = evs[0]["id"] if evs else None
        if top != last_event:
            if last_event is not None:
                lines += [e["text"] for e in reversed(evs) if e["id"] > (last_event or 0) and not SKIP_EVENTS.match(e["text"])]
            last_event = top
        now = time.monotonic()
        for line in lines:
            text = clean(line)
            if not text:
                continue
            guidance = bool(GUIDANCE.search(text))
            key = re.sub(r"\d+", "#", text.lower())             # numbers changing every frame are the same message
            key = "guidance:" + GUIDANCE.search(text).group(0).lower() if guidance else key
            if now - said.get(key, -1e9) < (GUIDANCE_GAP_S if guidance else SAME_TEXT_GAP_S):
                continue
            said[key] = now
            if "REACH" in line.upper() and speaker is not None and speaker.poll() is None:
                speaker.terminate()                          # the go-signal must not wait behind older speech
            speaker = subprocess.Popen(["say", "-v", a.voice, "-r", str(a.rate), text])
            print(time.strftime("%H:%M:%S"), text, flush=True)
        time.sleep(0.3)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
