"""Pressure- and hover-free features from raw strokes (PRD section 9, PD set P1-P14).

The same function runs on public datasets during training and on phone uploads
at inference time, so every feature here must be computable from (x_mm, y_mm, t_ms, pen)
alone. Units are physical (mm, s) so values are comparable across devices.
"""
from __future__ import annotations

import numpy as np
from scipy.signal import savgol_filter

from ..config import RESAMPLE_HZ
from ..io.strokes import Recording

PAUSE_SPEED_MM_S = 5.0
PAUSE_MIN_S = 0.15
TREMOR_BAND_HZ = (4.0, 7.0)


def _resample(x, y, t_ms, hz=RESAMPLE_HZ):
    t = t_ms / 1000.0
    tu = np.arange(t[0], t[-1], 1.0 / hz)
    if tu.size < 7:
        return None
    return np.interp(tu, t, x), np.interp(tu, t, y), tu


def _derivatives(x, y, hz=RESAMPLE_HZ):
    """Smoothed speed, acceleration and jerk magnitudes (Savitzky-Golay, 70 ms window)."""
    win = max(5, int(round(0.07 * hz)) | 1)
    dt = 1.0 / hz
    d = {}
    for name, sig in (("x", x), ("y", y)):
        d[name] = [savgol_filter(sig, win, 3, deriv=k, delta=dt, mode="interp") for k in (1, 2, 3)]
    v = np.hypot(d["x"][0], d["y"][0])
    a = np.hypot(d["x"][1], d["y"][1])
    j = np.hypot(d["x"][2], d["y"][2])
    return v, a, j


def _polar(x, y, cx, cy):
    r = np.hypot(x - cx, y - cy)
    theta = np.unwrap(np.arctan2(y - cy, x - cx))
    if theta[-1] < theta[0]:
        theta = -theta
    return r, theta


def _spiral_geometry(x, y):
    """Fit r = a + b*theta; the centre is chosen so the spiral is as linear in (theta, r) as possible."""
    from scipy.optimize import minimize

    def cost(c):
        r, theta = _polar(x, y, *c)
        b, a = np.polyfit(theta, r, 1)
        return np.mean((r - a - b * theta) ** 2)

    starts = [((x.min() + x.max()) / 2, (y.min() + y.max()) / 2), (np.median(x), np.median(y))]
    best = min((minimize(cost, s, method="Nelder-Mead", options={"xatol": 0.01, "fatol": 1e-6})
                for s in starts), key=lambda res: res.fun)
    r, theta = _polar(x, y, *best.x)
    b, a = np.polyfit(theta, r, 1)
    resid = r - (a + b * theta)
    turns = (theta[-1] - theta[0]) / (2 * np.pi)
    return resid, theta, r, b, turns


def _band_power_fraction(sig, hz, band, total=(0.5, 15.0)):
    sig = sig - np.mean(sig)
    if sig.size < 32:
        return np.nan
    f = np.fft.rfftfreq(sig.size, 1.0 / hz)
    p = np.abs(np.fft.rfft(sig * np.hanning(sig.size))) ** 2
    tot = p[(f >= total[0]) & (f <= total[1])].sum()
    return float(p[(f >= band[0]) & (f <= band[1])].sum() / tot) if tot > 0 else np.nan


def extract_features(rec: Recording, spiral: bool = True) -> dict[str, float]:
    strokes = rec.strokes()
    total_s = rec.t[-1] / 1000.0 if rec.t.size else np.nan
    feats: dict[str, float] = {}
    vs, as_, js, xs, ys = [], [], [], [], []
    on_surface_s, path_mm, pauses = 0.0, 0.0, 0
    for sx, sy, st in strokes:
        rs = _resample(sx, sy, st)
        if rs is None:
            continue
        x, y, tu = rs
        v, a, j = _derivatives(x, y)
        vs.append(v); as_.append(a); js.append(j); xs.append(x); ys.append(y)
        on_surface_s += tu[-1] - tu[0]
        path_mm += float(np.sum(np.hypot(np.diff(x), np.diff(y))))
        slow = v < PAUSE_SPEED_MM_S
        runs = np.diff(np.r_[0, slow.astype(int), 0])
        lengths = (np.flatnonzero(runs == -1) - np.flatnonzero(runs == 1)) / RESAMPLE_HZ
        pauses += int(np.sum(lengths >= PAUSE_MIN_S))
    if not vs:
        return {}
    v, a, j = np.concatenate(vs), np.concatenate(as_), np.concatenate(js)
    x, y = np.concatenate(xs), np.concatenate(ys)

    feats["mean_speed"] = float(np.mean(v))                                  # P1
    feats["speed_cv"] = float(np.std(v) / (np.mean(v) + 1e-9))                # P2
    feats["mean_acc"] = float(np.mean(a))                                     # P3
    feats["mean_jerk"] = float(np.mean(j))                                    # P4
    T = on_surface_s
    feats["norm_jerk"] = float(np.sqrt(0.5 * np.sum(j ** 2) / RESAMPLE_HZ * T ** 5 / max(path_mm, 1e-6) ** 2))  # P5
    feats["velocity_peaks_per_s"] = float(np.sum((v[1:-1] > v[:-2]) & (v[1:-1] > v[2:])) / max(T, 1e-6))  # P7
    feats["total_time"] = float(total_s)                                      # P8
    feats["lift_time_share"] = float(max(total_s - T, 0.0) / max(total_s, 1e-6))  # P9
    feats["n_strokes"] = float(len(strokes))
    feats["pause_rate"] = float(pauses / max(T, 1e-6))                        # P10 (per second)
    feats["path_length_mm"] = path_mm
    w, h = np.ptp(x), np.ptp(y)
    feats["width_mm"], feats["height_mm"] = float(w), float(h)

    if spiral:
        resid, theta, r, b, turns = _spiral_geometry(x, y)
        r_max = np.max(r) + 1e-6
        feats["spiral_rmse_rel"] = float(np.sqrt(np.mean(resid ** 2)) / r_max)  # P11
        feats["spiral_growth_mm_per_turn"] = float(b * 2 * np.pi)                # P12
        feats["spiral_turns"] = float(turns)
        feats["tremor_band_power"] = _band_power_fraction(resid, RESAMPLE_HZ, TREMOR_BAND_HZ)  # P6
        q = ((np.mod(theta, 2 * np.pi)) // (np.pi / 2)).astype(int)
        qe = [np.sqrt(np.mean(resid[q == k] ** 2)) for k in range(4) if np.any(q == k)]
        feats["quadrant_asymmetry"] = float(max(qe) / (min(qe) + 1e-6)) if len(qe) == 4 else np.nan  # P14
        # Tightness change: does the spacing between turns shrink (micrographia) as drawing goes on?
        half = len(r) // 2
        g1 = np.polyfit(theta[:half], r[:half], 1)[0] if half > 10 else np.nan
        g2 = np.polyfit(theta[half:], r[half:], 1)[0] if half > 10 else np.nan
        feats["growth_ratio_late_early"] = float(g2 / g1) if g1 and np.isfinite(g1) and g1 != 0 else np.nan
    else:
        # Wave / line tasks: tremor from the high-pass residual of y around a smooth trend.
        trend = savgol_filter(y, max(7, int(0.5 * RESAMPLE_HZ) | 1), 2, mode="interp") if y.size > 60 else y
        feats["tremor_band_power"] = _band_power_fraction(y - trend, RESAMPLE_HZ, TREMOR_BAND_HZ)
        feats["line_residual_rms_mm"] = float(np.sqrt(np.mean((y - trend) ** 2)))
    return feats


def feature_table(recs: list[Recording], spiral: bool = True):
    import pandas as pd

    rows = []
    for r in recs:
        f = extract_features(r, spiral=spiral)
        f.update(subject=r.meta["subject"], label=r.meta["label"], source=r.meta.get("source"))
        rows.append(f)
    return pd.DataFrame(rows).set_index("subject")
