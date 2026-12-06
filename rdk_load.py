"""RDK S100P load: CPU (from /proc/stat deltas), BPU utilisation (sysfs ratio), max temperature, memory.

Cheap enough to sample every second inside a session (plain file reads, no subprocess).
  load = RdkLoadThread(period_s=1.0).start();  load.latest -> dict;  load.stop()
"""
from __future__ import annotations

import threading
from typing import Dict, List, Optional, Sequence, Tuple

BPU_RATIO_PATHS = ("/sys/devices/system/bpu/ratio", "/sys/devices/platform/soc/28108000.bpu/ratio")
THERMAL_GLOB = "/sys/class/thermal/thermal_zone*/temp"
CpuTimes = List[Tuple[int, int]]          # per line: (busy, total) jiffies; index 0 = all cores


def parse_proc_stat(text: str) -> CpuTimes:
    """'cpu' and 'cpuN' lines of /proc/stat -> [(busy, total), ...]; busy excludes idle + iowait."""
    out: CpuTimes = []
    for line in text.splitlines():
        if not line.startswith("cpu"):
            continue
        f = [int(x) for x in line.split()[1:]]
        idle = f[3] + (f[4] if len(f) > 4 else 0)
        total = sum(f[:8])                 # user..steal (guest is already inside user)
        out.append((total - idle, total))
    return out


def cpu_percent(prev: CpuTimes, now: CpuTimes) -> List[float]:
    """Busy % per line between two snapshots (index 0 = total)."""
    res = []
    for (b0, t0), (b1, t1) in zip(prev, now):
        dt = t1 - t0
        res.append(round(100.0 * (b1 - b0) / dt, 1) if dt > 0 else 0.0)
    return res


def parse_meminfo(text: str) -> Optional[float]:
    kv = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 2:
            kv[parts[0].rstrip(":")] = int(parts[1])
    if "MemTotal" in kv and "MemAvailable" in kv:
        return round((kv["MemTotal"] - kv["MemAvailable"]) / 1024.0, 0)
    return None


def _read(path: str) -> Optional[str]:
    try:
        with open(path) as f:
            return f.read()
    except OSError:
        return None


class RdkLoad:
    """Call sample() periodically; CPU % is measured since the previous call."""

    def __init__(self, bpu_paths: Sequence[str] = BPU_RATIO_PATHS):
        import glob
        self.bpu_path = next((p for p in bpu_paths if _read(p) is not None), None)
        self.temp_paths = sorted(glob.glob(THERMAL_GLOB))
        self.prev = parse_proc_stat(_read("/proc/stat") or "")

    def bpu_pct(self) -> Optional[float]:
        txt = _read(self.bpu_path) if self.bpu_path else None
        try:
            return float(txt.strip()) if txt else None
        except ValueError:
            return None

    def temp_c_max(self) -> Optional[float]:
        vals = []
        for p in self.temp_paths:
            txt = _read(p)
            try:
                vals.append(int(txt) / 1000.0)
            except (TypeError, ValueError):
                continue
        return round(max(vals), 1) if vals else None

    def sample(self) -> Dict[str, object]:
        now = parse_proc_stat(_read("/proc/stat") or "")
        pct = cpu_percent(self.prev, now) if self.prev and now else []
        self.prev = now
        return {"cpu_pct_total": pct[0] if pct else None, "cpu_pct_per_core": pct[1:],
                "bpu_pct": self.bpu_pct(), "temp_c_max": self.temp_c_max(),
                "mem_used_mb": parse_meminfo(_read("/proc/meminfo") or "")}


class RdkLoadThread:
    """Samples RdkLoad every period_s in a daemon thread; .latest holds the newest dict; .history the last N."""

    def __init__(self, period_s: float = 1.0, keep: int = 600):
        self.period_s, self.keep = period_s, keep
        self.latest: Dict[str, object] = {}
        self.history: List[Dict[str, object]] = []
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> "RdkLoadThread":
        self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=2.0)

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.stop()

    def _run(self) -> None:
        load = RdkLoad()
        while not self._stop.wait(self.period_s):
            try:
                s = load.sample()
            except Exception:  # noqa: BLE001 - monitoring must never disturb the session
                continue
            self.latest = s
            self.history = (self.history + [s])[-self.keep:]
