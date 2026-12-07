"""RDK load parsing: /proc/stat deltas, meminfo, BPU ratio file."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from reachmate.live import rdk_load  # noqa: E402

STAT0 = """cpu  100 0 100 800 0 0 0 0 0 0
cpu0 50 0 50 400 0 0 0 0 0 0
cpu1 50 0 50 400 0 0 0 0 0 0
intr 12345
"""
STAT1 = """cpu  250 0 150 900 100 0 0 0 0 0
cpu0 150 0 100 450 0 0 0 0 0 0
cpu1 100 0 50 450 100 0 0 0 0 0
"""


def test_parse_proc_stat_lines():
    t = rdk_load.parse_proc_stat(STAT0)
    assert len(t) == 3 and t[0] == (200, 1000)


def test_cpu_percent_total_and_per_core():
    pct = rdk_load.cpu_percent(rdk_load.parse_proc_stat(STAT0), rdk_load.parse_proc_stat(STAT1))
    assert pct[0] == 50.0                  # busy +200 of total +400 (iowait counts as idle)
    assert pct[1] == 75.0 and pct[2] == 25.0


def test_cpu_percent_zero_delta():
    t = rdk_load.parse_proc_stat(STAT0)
    assert rdk_load.cpu_percent(t, t) == [0.0, 0.0, 0.0]


def test_meminfo():
    assert rdk_load.parse_meminfo("MemTotal: 2048000 kB\nMemAvailable: 1024000 kB\n") == 1000.0
    assert rdk_load.parse_meminfo("garbage") is None


def test_bpu_ratio_file(tmp_path):
    p = tmp_path / "ratio"
    p.write_text("37\n")
    assert rdk_load.RdkLoad(bpu_paths=[str(p)]).bpu_pct() == 37.0
    assert rdk_load.RdkLoad(bpu_paths=[str(tmp_path / "missing")]).bpu_pct() is None


def test_sample_never_raises():
    s = rdk_load.RdkLoad().sample()
    assert set(s) == {"cpu_pct_total", "cpu_pct_per_core", "bpu_pct", "temp_c_max", "mem_used_mb"}
