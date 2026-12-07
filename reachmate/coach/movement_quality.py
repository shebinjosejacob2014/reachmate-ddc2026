"""Movement quality of one reach from the 3D keypoint history (robot base frame, metres).

Input: a rep's history as returned by SessionWatcher.history(): list of (t, {name: xyz}) with names such as
l_sho, r_sho, l_elbow, l_wrist, l_hip, r_hip. Pure functions; never raise on short or missing data (fields None).

Per rep (rep_quality):
  movement_time_s, peak_speed_m_s, time_to_peak_frac, path_length_m, straightness, sparc, n_peaks,
  elbow_ext_max_deg, shoulder_elev_max_deg, trunk_disp_max_cm, compensation
Session (session_summary): first third vs last third of reps, change and whether it is better.

SPARC: spectral arc length of the speed profile (Balasubramanian et al. 2012, 2015); a minimum-jerk reach is
about -1.6, less smooth movement is more negative.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

FS_HZ = 30.0                  # uniform resampling rate
HAND_EXT_M = 0.09             # palm centre beyond the wrist along the forearm (as hand_init._palm)
MAX_JUMP_M = 0.5              # a keypoint jumping further than this between samples is a detection error
SPIKE_M = 0.08                # a raw sample this far from its neighbourhood median is a detection spike
MAX_GAP_S = 0.5               # longer gaps in a track are not interpolated
ONSET_SPEED = 0.05            # m/s, sustained for ONSET_HOLD samples = movement onset
ONSET_HOLD = 3
SPARC_PAD_S = 0.3             # speed profile window around the movement for SPARC
SPARC_FC_HZ = 10.0
SPARC_AMP_TH = 0.05
PEAK_MIN_FRAC = 0.10          # velocity peaks below this fraction of the max are ignored
PEAK_DIP_FRAC = 0.05          # two peaks count separately if the speed dips this much (of max) between them
REST_S = 0.3                  # trunk reference: median of the first REST_S of history
TRUNK_GATE_CM = 5.0
MIN_SAMPLES = 8
MEDIAN_K = 3                  # running median (1-frame spikes)
LOWPASS_HZ = 4.0              # zero-phase Butterworth (2nd order, forward-backward): reaching content < 3 Hz,
                              # markerless keypoint jitter (~13 mm/frame lateral, measured 2026-12-06) is broadband
ONSET_FRAC = 0.10             # movement onset / end: speed crosses 10% of the rep's peak speed
PEAK_PROM_FRAC = 0.20         # a speed peak (submovement) must stand out by 20% of the peak speed
MAX_PLAUSIBLE_SPEED = 2.5     # m/s; faster = tracking error -> speed-based metrics not reported
SMOOTH_K = 3                  # moving average after the median

Sample = Tuple[float, Dict[str, np.ndarray]]

METRICS = (  # name, label, higher is better, format
    ("movement_time_s", "Movement time", False, "{:.2f} s"),
    ("peak_speed_m_s", "Peak hand speed", True, "{:.2f} m/s"),
    ("straightness", "Straighter path", True, "{:.2f}"),
    ("sparc", "Smoother (SPARC)", True, "{:.2f}"),
    ("n_peaks", "Fewer corrections (speed peaks)", False, "{:.1f}"),
    ("elbow_ext_max_deg", "Elbow extension", True, "{:.0f} deg"),
    ("shoulder_elev_max_deg", "Shoulder elevation", True, "{:.0f} deg"),
    ("trunk_disp_max_cm", "Less trunk lean", False, "{:.1f} cm"),
    ("shoulder_hike_cm", "Less shoulder hiking", False, "{:.1f} cm"),
)


def _empty() -> Dict[str, Optional[float]]:
    out: Dict[str, Optional[float]] = {m[0]: None for m in METRICS}
    out.update({"time_to_peak_frac": None, "path_length_m": None, "compensation": None, "n_samples": 0,
                "valid": None})
    return out


# ---------------------------------------------------------------- tracks
def _raw_track(hist: Sequence[Sample], key: str) -> Tuple[np.ndarray, np.ndarray]:
    """Times and positions where the keypoint exists, outlier jumps removed."""
    ts: List[float] = []
    ps: List[np.ndarray] = []
    for t, pts in sorted(hist, key=lambda s: s[0]):
        p = pts.get(key)
        if p is None:
            continue
        p = np.asarray(p, dtype=float)
        if p.shape != (3,) or not np.all(np.isfinite(p)):
            continue
        if ps and np.linalg.norm(p - ps[-1]) > MAX_JUMP_M:
            continue
        ts.append(float(t))
        ps.append(p)
    if not ps:
        return np.array(ts), np.zeros((0, 3))
    return _drop_spikes(np.array(ts), np.array(ps))


def _drop_spikes(ts: np.ndarray, ps: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Hampel-style: drop samples farther than SPIKE_M from the median of their 5-sample neighbourhood
    (on raw samples, before interpolation can spread a spike over several grid points)."""
    if len(ps) < 5:
        return ts, ps
    keep = np.ones(len(ps), dtype=bool)
    for i in range(len(ps)):
        lo, hi = max(0, i - 2), min(len(ps), i + 3)
        if np.linalg.norm(ps[i] - np.median(ps[lo:hi], axis=0)) > SPIKE_M:
            keep[i] = False
    return ts[keep], ps[keep]


def _median3(x: np.ndarray, k: int = 5) -> np.ndarray:
    """Running median per axis (kills 1-2 frame spikes)."""
    if len(x) < k:
        return x.copy()
    h = k // 2
    pad = np.concatenate([np.repeat(x[:1], h, 0), x, np.repeat(x[-1:], h, 0)])
    return np.array([np.median(pad[i:i + k], axis=0) for i in range(len(x))])


def _smooth(x: np.ndarray, k: int = 5) -> np.ndarray:
    if len(x) < k:
        return x.copy()
    w = np.ones(k) / k
    pad = np.concatenate([np.repeat(x[:1], k // 2, 0), x, np.repeat(x[-1:], k // 2, 0)])
    return np.stack([np.convolve(pad[:, i], w, mode="valid") for i in range(x.shape[1])], axis=1)


def resample(ts: np.ndarray, ps: np.ndarray, grid: np.ndarray) -> np.ndarray:
    """Linear interpolation onto grid; NaN outside the data and inside gaps > MAX_GAP_S."""
    out = np.full((len(grid), 3), np.nan)
    if len(ts) < 2:
        return out
    for i in range(3):
        out[:, i] = np.interp(grid, ts, ps[:, i], left=np.nan, right=np.nan)
    gaps = np.where(np.diff(ts) > MAX_GAP_S)[0]
    for g in gaps:
        out[(grid > ts[g]) & (grid < ts[g + 1])] = np.nan
    return out


def palm_track(hist: Sequence[Sample], side: str = "l") -> Tuple[np.ndarray, np.ndarray]:
    """(grid times, palm xyz) at FS_HZ; filtered. Empty arrays if not enough data."""
    tp_, pp_ = _raw_track(hist, f"{side}_palm")             # direct palm samples (e.g. from the depth cloud)
    if len(tp_) >= MIN_SAMPLES:
        grid = np.arange(tp_[0], tp_[-1] + 1e-9, 1.0 / FS_HZ)
        pm = resample(tp_, pp_, grid)
        ok = np.all(np.isfinite(pm), axis=1)
        if ok.sum() >= MIN_SAMPLES:
            return grid[ok], lowpass(_median3(pm[ok], MEDIAN_K))
    tw, pw = _raw_track(hist, f"{side}_wrist")
    te, pe = _raw_track(hist, f"{side}_elbow")
    if len(tw) < MIN_SAMPLES or len(te) < 2:
        return np.zeros(0), np.zeros((0, 3))
    grid = np.arange(tw[0], tw[-1] + 1e-9, 1.0 / FS_HZ)
    w = resample(tw, pw, grid)
    e = resample(te, pe, grid)
    ok = np.all(np.isfinite(w), axis=1) & np.all(np.isfinite(e), axis=1)
    if ok.sum() < MIN_SAMPLES:
        return np.zeros(0), np.zeros((0, 3))
    grid, w, e = grid[ok], w[ok], e[ok]
    d = w - e
    n = np.linalg.norm(d, axis=1, keepdims=True)
    palm = w + HAND_EXT_M * d / np.maximum(n, 1e-6)
    return grid, lowpass(_median3(palm, MEDIAN_K))


def lowpass(x: np.ndarray, fc: float = LOWPASS_HZ, fs: float = FS_HZ) -> np.ndarray:
    """Zero-phase 2nd-order Butterworth low-pass per column; light moving average if too short."""
    x = np.asarray(x, dtype=float)
    try:
        from scipy.signal import butter, filtfilt
        b, a = butter(2, fc / (fs / 2.0))
        if len(x) > 3 * max(len(a), len(b)):
            return filtfilt(b, a, x, axis=0)
    except Exception:  # noqa: BLE001 - scipy missing or too short: fall back
        pass
    return _smooth(x, SMOOTH_K)


# ---------------------------------------------------------------- kinematics
def speed_profile(grid: np.ndarray, pos: np.ndarray) -> np.ndarray:
    if len(grid) < 3:
        return np.zeros(len(grid))
    v = np.gradient(pos, grid, axis=0)
    return np.linalg.norm(v, axis=1)


def sparc(speed: np.ndarray, fs: float = FS_HZ, pad_level: int = 4, fc: float = SPARC_FC_HZ,
          amp_th: float = SPARC_AMP_TH) -> Optional[float]:
    """Spectral arc length (Balasubramanian 2015). None if the profile is flat or too short."""
    if len(speed) < 4 or not np.isfinite(speed).all() or np.max(speed) <= 1e-9:
        return None
    nfft = int(2 ** (np.ceil(np.log2(len(speed))) + pad_level))
    f = np.arange(0, fs, fs / nfft)
    mag = np.abs(np.fft.fft(speed, nfft))
    mag = mag / np.max(mag)
    sel = f <= fc
    f_sel, m_sel = f[sel], mag[sel]
    above = np.nonzero(m_sel >= amp_th)[0]
    if len(above) < 2:
        return None
    f_sel, m_sel = f_sel[above[0]:above[-1] + 1], m_sel[above[0]:above[-1] + 1]
    span = f_sel[-1] - f_sel[0]
    if span <= 0:
        return None
    return float(-np.sum(np.sqrt((np.diff(f_sel) / span) ** 2 + np.diff(m_sel) ** 2)))


def count_peaks(speed: np.ndarray) -> int:
    """Submovements: speed peaks above and standing out by PEAK_PROM_FRAC of the peak speed."""
    if len(speed) < 3 or np.max(speed) <= 1e-9:
        return 0
    try:
        from scipy.signal import find_peaks
        top = float(np.max(speed))
        padded = np.concatenate([[0.0], speed, [0.0]])        # a peak at either end still counts
        idx, _ = find_peaks(padded, height=PEAK_PROM_FRAC * top, prominence=PEAK_PROM_FRAC * top)
        return max(1, len(idx))
    except Exception:  # noqa: BLE001
        return _count_peaks_simple(speed)


def _count_peaks_simple(speed: np.ndarray) -> int:
    """Velocity peaks (submovements): local maxima above PEAK_MIN_FRAC of the max, separated by a dip."""
    if len(speed) < 3 or np.max(speed) <= 1e-9:
        return 0
    top = float(np.max(speed))
    loc = [i for i in range(1, len(speed) - 1)
           if speed[i] >= speed[i - 1] and speed[i] > speed[i + 1] and speed[i] >= PEAK_MIN_FRAC * top]
    peaks: List[int] = []
    for i in loc:
        if not peaks:
            peaks.append(i)
            continue
        dip = float(np.min(speed[peaks[-1]:i + 1]))
        if min(speed[peaks[-1]], speed[i]) - dip >= PEAK_DIP_FRAC * top:
            peaks.append(i)
        elif speed[i] > speed[peaks[-1]]:
            peaks[-1] = i
    return len(peaks)


def onset_index(speed: np.ndarray) -> Optional[int]:
    above = speed > ONSET_SPEED
    for i in range(len(speed) - ONSET_HOLD + 1):
        if above[i:i + ONSET_HOLD].all():
            return i
    return None


def _angle(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    na, nb = np.linalg.norm(a, axis=-1), np.linalg.norm(b, axis=-1)
    c = np.sum(a * b, axis=-1) / np.maximum(na * nb, 1e-9)
    return np.degrees(np.arccos(np.clip(c, -1.0, 1.0)))


def _tracks_on(hist: Sequence[Sample], keys: Sequence[str], grid: np.ndarray) -> Dict[str, np.ndarray]:
    out = {}
    for k in keys:
        t, p = _raw_track(hist, k)
        r = resample(t, p, grid)
        ok = np.all(np.isfinite(r), axis=1)
        if ok.sum() > 6:
            r = r.copy()
            r[ok] = lowpass(_median3(r[ok], MEDIAN_K))
        out[k] = r
    return out


def _nanmax(x: np.ndarray) -> Optional[float]:
    x = x[np.isfinite(x)]
    return float(np.max(x)) if len(x) else None


def joint_angles(hist: Sequence[Sample], grid: np.ndarray, side: str = "l") -> Dict[str, Optional[float]]:
    """Max elbow extension (180 = straight) and max shoulder elevation (0 = arm down, 90 = forward/level)."""
    s, e, w = f"{side}_sho", f"{side}_elbow", f"{side}_wrist"
    tr = _tracks_on(hist, (s, e, w, "l_sho", "r_sho", "l_hip", "r_hip"), grid)
    elbow = _angle(tr[s] - tr[e], tr[w] - tr[e])
    down = np.tile(np.array([0.0, 0.0, -1.0]), (len(grid), 1))
    hips = np.nanmean(np.stack([tr["l_hip"], tr["r_hip"]]), axis=0) if len(grid) else down
    shs = np.nanmean(np.stack([tr["l_sho"], tr["r_sho"]]), axis=0) if len(grid) else down
    trunk_down = hips - shs
    trunk_down = np.where(np.all(np.isfinite(trunk_down), axis=1, keepdims=True), trunk_down, down)
    elev = _angle(tr[e] - tr[s], trunk_down)
    return {"elbow_ext_max_deg": _nanmax(elbow), "shoulder_elev_max_deg": _nanmax(elev)}


def trunk_displacement_cm(hist: Sequence[Sample], grid: np.ndarray) -> Optional[float]:
    """Max horizontal shift of the shoulder midpoint from its rest position (first REST_S of history)."""
    if len(grid) == 0:
        return None
    tl, pl = _raw_track(hist, "l_sho")
    tr_, pr = _raw_track(hist, "r_sho")
    if len(tl) < 2 or len(tr_) < 2:
        return None
    t0 = min(tl[0], tr_[0])
    rest_l = pl[tl <= t0 + REST_S]
    rest_r = pr[tr_ <= t0 + REST_S]
    if len(rest_l) == 0 or len(rest_r) == 0:
        return None
    ref = (np.median(rest_l, axis=0) + np.median(rest_r, axis=0)) / 2
    mid = (resample(tl, pl, grid) + resample(tr_, pr, grid)) / 2
    d = np.linalg.norm((mid - ref)[:, :2], axis=1)
    m = _nanmax(d)
    return None if m is None else 100.0 * m


def shoulder_hike_cm(hist: Sequence[Sample], grid: np.ndarray, side: str = "l") -> Optional[float]:
    """Max rise of the training shoulder relative to the other shoulder, vs rest (cm). Shoulder hiking is a
    classic compensation; using the shoulder-height difference keeps it independent of trunk lean."""
    if len(grid) == 0:
        return None
    other = "r" if side == "l" else "l"
    ta, pa = _raw_track(hist, f"{side}_sho")
    tb, pb = _raw_track(hist, f"{other}_sho")
    if len(ta) < 4 or len(tb) < 4:
        return None
    t0 = min(ta[0], tb[0])
    ra, rb = pa[ta <= t0 + REST_S], pb[tb <= t0 + REST_S]
    if len(ra) == 0 or len(rb) == 0:
        return None
    ref = float(np.median(ra[:, 2]) - np.median(rb[:, 2]))
    a, b = resample(ta, pa, grid)[:, 2], resample(tb, pb, grid)[:, 2]
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 4:
        return None
    diff = _median3((a[ok] - b[ok])[:, None], MEDIAN_K)[:, 0]
    return max(0.0, 100.0 * (float(np.max(diff)) - ref))


FATIGUE_MIN_REPS = 6
FATIGUE_SPARC_DROP = 0.5       # recent smoothness this much below the session's early level
FATIGUE_TIME_RATIO = 1.4       # recent movements 40% slower
FATIGUE_TRUNK_RISE_CM = 2.0    # recent trunk lean 2 cm more


def fatigue_signal(reps: Sequence[Dict[str, object]]) -> Optional[str]:
    """Plain-English reason if the last 3 measurable reaches are clearly worse than the early ones, else None."""
    ok = [r for r in reps if _usable(r)]
    if len(ok) < FATIGUE_MIN_REPS:
        return None
    early, recent = ok[:max(3, len(ok) // 2 - 1)], ok[-3:]

    def m(rs, k):
        return _mean([r.get(k) for r in rs])
    es, rs_ = m(early, "sparc"), m(recent, "sparc")
    if es is not None and rs_ is not None and rs_ < es - FATIGUE_SPARC_DROP:
        return f"movements less smooth (SPARC {es:.2f} -> {rs_:.2f})"
    et, rt = m(early, "movement_time_s"), m(recent, "movement_time_s")
    if et and rt and rt > FATIGUE_TIME_RATIO * et:
        return f"movements slower ({et:.1f} s -> {rt:.1f} s)"
    el, rl = m(early, "trunk_disp_max_cm"), m(recent, "trunk_disp_max_cm")
    if el is not None and rl is not None and rl > el + FATIGUE_TRUNK_RISE_CM:
        return f"more trunk lean ({el:.1f} -> {rl:.1f} cm)"
    return None


# ---------------------------------------------------------------- per rep
def _window(grid: np.ndarray, palm: np.ndarray, hist: Sequence[Sample], side: str,
            touch_t: Optional[float]) -> Optional[Tuple[int, int]]:
    """Reach segment: end = touch (or furthest extension); onset = last time before the peak speed that the
    speed was below ONSET_FRAC of that peak (standard relative threshold, robust to tracking noise)."""
    sp = speed_profile(grid, palm)
    if touch_t is not None and grid[0] <= touch_t <= grid[-1]:
        i1 = int(np.searchsorted(grid, touch_t))
    else:
        ts, ps = _raw_track(hist, f"{side}_sho")
        sho = np.median(ps, axis=0) if len(ps) else palm[0]
        i1 = int(np.argmax(np.linalg.norm(palm - sho, axis=1)))
    i1 = min(max(i1, 2), len(grid) - 1)
    k = int(np.argmax(sp[:i1 + 1]))
    top = float(sp[k])
    if top <= ONSET_SPEED:
        return None
    below = np.nonzero(sp[:k + 1] < ONSET_FRAC * top)[0]
    i0 = int(below[-1]) if len(below) else 0
    return (i0, i1) if i1 > i0 + 1 else None


def rep_quality(hist: Sequence[Sample], side: str = "l", touch_t: Optional[float] = None,
                trunk_gate_cm: float = TRUNK_GATE_CM) -> Dict[str, Optional[float]]:
    """Movement-quality metrics of one reach. touch_t: detected touch time (same clock as hist)."""
    out = _empty()
    try:
        grid, palm = palm_track(hist, side)
        out["n_samples"] = int(len(grid))
        if len(grid) < MIN_SAMPLES:
            return out
        win = _window(grid, palm, hist, side, touch_t)
        if win is None:
            return out
        i0, i1 = win
        sp = speed_profile(grid, palm)
        seg, sp_seg, g_seg = palm[i0:i1 + 1], sp[i0:i1 + 1], grid[i0:i1 + 1]
        path = float(np.sum(np.linalg.norm(np.diff(seg, axis=0), axis=1)))
        straight = float(np.linalg.norm(seg[-1] - seg[0]))
        pad = int(round(SPARC_PAD_S * FS_HZ))
        sp_sparc = sp[max(0, i0 - pad):min(len(sp), i1 + 1 + pad)]
        k = int(np.argmax(sp_seg))
        dur = float(g_seg[-1] - g_seg[0])
        out.update({
            "movement_time_s": dur,
            "peak_speed_m_s": float(sp_seg[k]),
            "time_to_peak_frac": float((g_seg[k] - g_seg[0]) / dur) if dur > 0 else None,
            "path_length_m": path,
            "straightness": straight / path if path > 1e-6 else None,
            "sparc": sparc(sp_sparc),
            "n_peaks": count_peaks(sp_seg),
        })
        if out["peak_speed_m_s"] > MAX_PLAUSIBLE_SPEED:              # tracking error: do not report speed metrics
            for key in ("peak_speed_m_s", "time_to_peak_frac", "sparc", "n_peaks", "path_length_m", "straightness"):
                out[key] = None
            out["valid"] = False
        else:
            out["valid"] = True
        out.update(joint_angles(hist, g_seg, side))
        out["trunk_disp_max_cm"] = trunk_displacement_cm(hist, g_seg)
        out["shoulder_hike_cm"] = shoulder_hike_cm(hist, g_seg, side)
        if out["trunk_disp_max_cm"] is not None:
            out["compensation"] = bool(out["trunk_disp_max_cm"] > trunk_gate_cm)
    except Exception:  # noqa: BLE001 - quality metrics must never break a session
        return {**_empty(), "n_samples": out.get("n_samples", 0)}
    return out


# ---------------------------------------------------------------- session
def _mean(vals: Sequence[Optional[float]]) -> Optional[float]:
    v = [float(x) for x in vals if x is not None and np.isfinite(x)]
    return float(np.mean(v)) if v else None


def session_summary(reps: Sequence[Dict[str, Optional[float]]]) -> Dict[str, object]:
    """First third vs last third of the reps with data: mean, change, better? and plain-English lines."""
    valid = [r for r in reps if r and r.get("movement_time_s") is not None
             and r.get("valid") is not False and r.get("touched", True)]       # measurable reaches that touched
    res: Dict[str, object] = {"n_reps": len(valid), "metrics": {}, "lines": []}
    if len(valid) < 2:
        return res
    k = max(1, len(valid) // 3)
    first, last = valid[:k], valid[-k:]
    metrics: Dict[str, Dict[str, Optional[float]]] = {}
    lines: List[str] = []
    for name, label, higher, fmt in METRICS:
        a, b = _mean([r.get(name) for r in first]), _mean([r.get(name) for r in last])
        if a is None or b is None:
            continue
        ch = b - a
        better = (ch > 0) if higher else (ch < 0)
        metrics[name] = {"first": a, "last": b, "change": ch, "better": bool(better) if abs(ch) > 1e-9 else None}
        arrow = "better" if better and abs(ch) > 1e-9 else ("worse" if abs(ch) > 1e-9 else "same")
        lines.append(f"{label}: {fmt.format(a)} -> {fmt.format(b)} ({arrow})")
    res["metrics"], res["lines"], res["reps_compared"] = metrics, lines, k
    return res


def _usable(r: Optional[Dict[str, Optional[float]]]) -> bool:
    return bool(r) and r.get("movement_time_s") is not None and r.get("valid") is not False \
        and r.get("touched", True)


def paired_summary(reps: Sequence[Dict[str, object]]) -> Dict[str, object]:
    """Fair before/after: baseline vs re-test reps on the SAME target (reps carry 'phase' and 'target')."""
    base = [r for r in reps if r and r.get("phase") == "baseline"]
    ret = [r for r in reps if r and r.get("phase") == "retest"]
    pairs = [(b, r) for b, r in zip(base, ret) if b.get("target") == r.get("target") and _usable(b) and _usable(r)]
    res: Dict[str, object] = {"n_pairs": len(pairs), "metrics": {}, "lines": [], "basis": "same targets"}
    if not pairs:
        return res
    for name, label, higher, fmt in METRICS:
        a = _mean([b.get(name) for b, _ in pairs])
        c = _mean([r.get(name) for _, r in pairs])
        if a is None or c is None:
            continue
        ch = c - a
        better = (ch > 0) if higher else (ch < 0)
        res["metrics"][name] = {"before": a, "after": c, "change": ch, "better": bool(better) if abs(ch) > 1e-9 else None}
        arrow = "better" if better and abs(ch) > 1e-9 else ("worse" if abs(ch) > 1e-9 else "same")
        res["lines"].append(f"{label}: {fmt.format(a)} -> {fmt.format(c)} ({arrow})")
    return res


def fair_summary(reps: Sequence[Dict[str, object]]) -> Dict[str, object]:
    """Same-target baseline vs re-test when available; else first vs last third, labelled as not like-for-like."""
    p = paired_summary(reps)
    if p["n_pairs"]:
        p["lines"] = [f"Same {p['n_pairs']} target(s), start vs end of session:"] + p["lines"]
        return p
    s = session_summary(reps)
    s["basis"] = "first vs last third (different targets)"
    if s["lines"]:
        s["lines"] = ["First vs last third (different targets - indicative only):"] + s["lines"]
    return s
