"""Offline voice commands for the session (CPU only): 'stop', 'pause', 'easier', 'harder', 'continue'.

Design:
  - Audio: `arecord` (alsa-utils) subprocess, 16 kHz mono s16le -> no Python audio dependency.
  - Recogniser: sherpa-onnx keyword spotter (fixed keyword list = no open-vocabulary false triggers),
    model under models/ in the project. Imported lazily; without it VoiceCommands.available() is False.
  - CommandFilter (pure, unit-tested): keyword -> command mapping, confidence threshold, per-command debounce,
    'stop' always wins and is never debounced longer than STOP_DEBOUNCE_S.
Never touches the arm: it only calls on_command(cmd, info). The session decides what a command does.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass
from typing import Callable, Dict, Optional, Tuple

COMMANDS = ("stop", "pause", "easier", "harder", "continue")
SYNONYMS: Dict[str, str] = {            # spoken keyword -> command (keep short and acoustically distinct)
    "stop": "stop", "halt": "stop",
    "pause": "pause", "wait": "pause",
    "easier": "easier", "too hard": "easier",
    "harder": "harder", "too easy": "harder",
    "continue": "continue", "go on": "continue", "resume": "continue",
}
MIN_CONFIDENCE = 0.5
DEBOUNCE_S = 2.0                         # same command ignored again within this time
STOP_DEBOUNCE_S = 0.5
SAMPLE_RATE = 16000
CHUNK_S = 0.1
MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "models", "kws")


@dataclass(frozen=True)
class Detection:
    command: str
    keyword: str
    confidence: float
    t: float                             # monotonic time of the detection
    latency_s: Optional[float] = None    # end of audio chunk -> detection


class CommandFilter:
    """Pure decision logic: map, threshold, debounce. No audio, no threads."""

    def __init__(self, min_conf: float = MIN_CONFIDENCE, debounce_s: float = DEBOUNCE_S,
                 stop_debounce_s: float = STOP_DEBOUNCE_S):
        self.min_conf, self.debounce_s, self.stop_debounce_s = min_conf, debounce_s, stop_debounce_s
        self._last: Dict[str, float] = {}

    @staticmethod
    def map_keyword(keyword: str) -> Optional[str]:
        return SYNONYMS.get(" ".join(keyword.lower().replace("_", " ").split()))

    def accept(self, keyword: str, confidence: float, t: float) -> Optional[Detection]:
        cmd = self.map_keyword(keyword)
        if cmd is None or confidence < self.min_conf:
            return None
        hold = self.stop_debounce_s if cmd == "stop" else self.debounce_s
        last = self._last.get(cmd)
        if last is not None and t - last < hold:
            return None
        self._last = {**self._last, cmd: t}
        return Detection(cmd, keyword, float(confidence), t)


def _load_spotter(model_dir: str):
    """sherpa-onnx KeywordSpotter from model_dir (encoder/decoder/joiner/tokens + keywords.txt), or None."""
    try:
        import sherpa_onnx  # noqa: F401
    except ImportError:
        return None
    files = {k: os.path.join(model_dir, v) for k, v in
             (("encoder", "encoder.onnx"), ("decoder", "decoder.onnx"), ("joiner", "joiner.onnx"),
              ("tokens", "tokens.txt"), ("keywords_file", "keywords.txt"))}
    if not all(os.path.exists(p) for p in files.values()):
        return None
    import sherpa_onnx
    return sherpa_onnx.KeywordSpotter(num_threads=1, provider="cpu", keywords_threshold=0.25,
                                      keywords_score=1.5, max_active_paths=4, **files)


class VoiceCommands:
    """Background listener: arecord -> keyword spotter -> CommandFilter -> on_command(Detection)."""

    def __init__(self, on_command: Callable[[Detection], None], model_dir: str = MODEL_DIR,
                 device: str = "default", log=None):
        self.on_command, self.device, self.log = on_command, device, log
        self.filter = CommandFilter()
        self.spotter = _load_spotter(model_dir)
        self.stop_evt = threading.Event()
        self.thread: Optional[threading.Thread] = None
        self.proc: Optional[subprocess.Popen] = None
        self.latencies: list = []

    @staticmethod
    def has_microphone() -> Tuple[bool, str]:
        if shutil.which("arecord") is None:
            return False, "arecord not installed (alsa-utils)"
        r = subprocess.run(["arecord", "-l"], capture_output=True, text=True)
        out = r.stdout + r.stderr
        if "card" not in out or "no soundcards" in out:
            return False, "no capture device (plug a USB microphone; snd-usb-audio is available)"
        return True, out.strip().splitlines()[0]

    def available(self) -> Tuple[bool, str]:
        ok, why = self.has_microphone()
        if not ok:
            return False, why
        if self.spotter is None:
            return False, f"keyword model / sherpa-onnx missing (expected in {MODEL_DIR})"
        return True, "ready"

    def __enter__(self):
        ok, why = self.available()
        if not ok:
            if self.log:
                self.log.warning("voice commands off: %s", why)
            return self
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.stop_evt.set()
        if self.proc is not None:
            self.proc.terminate()
        if self.thread is not None:
            self.thread.join(timeout=2.0)

    def _run(self) -> None:
        import numpy as np
        self.proc = subprocess.Popen(["arecord", "-D", self.device, "-q", "-f", "S16_LE", "-c", "1",
                                      "-r", str(SAMPLE_RATE), "-t", "raw"], stdout=subprocess.PIPE)
        stream = self.spotter.create_stream()
        n = int(SAMPLE_RATE * CHUNK_S) * 2
        while not self.stop_evt.is_set():
            buf = self.proc.stdout.read(n)
            if not buf:
                break
            t_chunk = time.monotonic()
            stream.accept_waveform(SAMPLE_RATE, np.frombuffer(buf, dtype=np.int16).astype(np.float32) / 32768.0)
            while self.spotter.is_ready(stream):
                self.spotter.decode_stream(stream)
            kw = self.spotter.get_result(stream)
            if kw:
                now = time.monotonic()
                det = self.filter.accept(kw, 1.0, now)      # spotter already applied its own threshold
                if hasattr(self.spotter, "reset_stream"):
                    self.spotter.reset_stream(stream)
                if det is not None:
                    det = Detection(det.command, det.keyword, det.confidence, det.t, now - t_chunk)
                    self.latencies = self.latencies + [det.latency_s]
                    try:
                        self.on_command(det)
                    except Exception as e:  # noqa: BLE001 - a callback error must not kill listening
                        if self.log:
                            self.log.warning("voice callback failed: %s", e)
