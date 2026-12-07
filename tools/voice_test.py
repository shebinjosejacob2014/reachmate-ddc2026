#!/usr/bin/env python3
"""Listen for 30 s and print recognised commands + latency + CPU use. Never touches the arm.

  python tools/voice_test.py [--seconds 30] [--device default]
Needs: a microphone (arecord -l), sherpa-onnx, and a keyword-spotting model in models/kws/.
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from reachmate.live.voice_cmd import VoiceCommands  # noqa: E402


def cpu_seconds() -> float:
    t = os.times()
    return t.user + t.system


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=30.0)
    ap.add_argument("--device", default="default")
    a = ap.parse_args()
    vc = VoiceCommands(lambda d: print(f"  {d.command:9s} ('{d.keyword}') latency {1000 * (d.latency_s or 0):.0f} ms",
                                       flush=True), device=a.device)
    ok, why = vc.available()
    if not ok:
        print(f"voice commands not available: {why}")
        return 1
    print(f"say: stop / pause / easier / harder / continue  ({a.seconds:.0f} s)")
    c0, t0 = cpu_seconds(), time.monotonic()
    with vc:
        time.sleep(a.seconds)
    wall = time.monotonic() - t0
    print(f"CPU: {100 * (cpu_seconds() - c0) / wall:.0f}% of one core; detections {len(vc.latencies)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
