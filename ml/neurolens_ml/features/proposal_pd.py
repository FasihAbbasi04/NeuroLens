"""The proposal's PD feature set (proposal V3, section 3.3.1): 14 features per task.

Kinematic (7): mean velocity, velocity variance, mean acceleration, mean jerk, jerk variance,
               maximum jerk, integrated squared jerk (smoothness).
Temporal (4):  total task time, in-air (finger-lifted) time %, pause count, mean pause duration.
Geometric (3): task specific -
    spiral: spiral deviation from the ideal template, spiral tightness, symmetry score   (as proposed)
    lines:  straightness deviation, line length inconsistency, line angle deviation     (proposal task 2)
    wave:   wave shape deviation, wave amplitude inconsistency, period inconsistency     (wave task added
            by the user's decision of 29 Sep 2026; geometric features chosen to mirror the spiral's)

All values come from (x_mm, y_mm, t_ms, pen) only, so they can be computed identically on the phone
data used for training and on app uploads. Velocity etc. are magnitudes after resampling to 100 Hz and a
Savitzky-Golay filter (kinematics._derivatives).
"""
from __future__ import annotations

import numpy as np

from ..config import RESAMPLE_HZ
from ..io.strokes import Recording
from .kinematics import _derivatives, _resample, _spiral_geometry

PAUSE_SPEED_MM_S = 5.0   # below this speed the finger is treated as stopped
PAUSE_MIN_S = 0.15       # ...for at least this long, counted as one pause

KINEMATIC = ["mean_velocity", "velocity_variance", "mean_acceleration", "mean_jerk", "jerk_variance",
             "max_jerk", "integrated_squared_jerk"]
TEMPORAL = ["total_time", "in_air_time_pct", "pause_count", "mean_pause_duration"]
GEOMETRIC = {
    "spiral": ["spiral_deviation", "spiral_tightness", "symmetry_score"],
    "lines": ["straightness_deviation", "line_length_inconsistency", "line_angle_deviation"],
    "wave": ["wave_shape_deviation", "wave_amplitude_inconsistency", "wave_period_inconsistency"],
}


def feature_names(task: str) -> list[str]:
    return KINEMATIC + TEMPORAL + GEOMETRIC[task]


def _kinematic_and_temporal(rec: Recording):
    strokes = rec.strokes()
    v_all, a_all, j_all, xs, ys, stroke_xy = [], [], [], [], [], []
    on_surface, pauses = 0.0, []
    for sx, sy, st in strokes:
        rs = _resample(sx, sy, st)
        if rs is None:
            continue
        x, y, tu = rs
        v, a, j = _derivatives(x, y)
        v_all.append(v); a_all.append(a); j_all.append(j); xs.append(x); ys.append(y); stroke_xy.append((x, y))
        on_surface += tu[-1] - tu[0]
        slow = np.r_[0, (v < PAUSE_SPEED_MM_S).astype(int), 0]
        edges = np.diff(slow)
        lengths = (np.flatnonzero(edges == -1) - np.flatnonzero(edges == 1)) / RESAMPLE_HZ
        pauses += [float(L) for L in lengths if L >= PAUSE_MIN_S]
    if not v_all:
        return None
    v, a, j = np.concatenate(v_all), np.concatenate(a_all), np.concatenate(j_all)
    total = float(rec.t[-1] / 1000.0)
    f = {
        "mean_velocity": float(np.mean(v)),
        "velocity_variance": float(np.var(v)),
        "mean_acceleration": float(np.mean(a)),
        "mean_jerk": float(np.mean(j)),
        "jerk_variance": float(np.var(j)),
        # 99th percentile rather than the single largest sample, so one touch glitch cannot dominate.
        "max_jerk": float(np.percentile(j, 99)),
        # Integrated squared jerk, made dimensionless (Hogan & Sternad 2009) so size and duration cancel out.
        "integrated_squared_jerk": float(0.5 * np.sum(j ** 2) / RESAMPLE_HZ * on_surface ** 5
                                         / max(np.sum(v) / RESAMPLE_HZ, 1e-6) ** 2),
        "total_time": total,
        "in_air_time_pct": float(100.0 * max(total - on_surface, 0.0) / max(total, 1e-6)),
        "pause_count": float(len(pauses)),
        "mean_pause_duration": float(np.mean(pauses)) if pauses else 0.0,
    }
    return f, np.concatenate(xs), np.concatenate(ys), stroke_xy


def _spiral_geometric(x, y):
    resid, theta, r, b, turns = _spiral_geometry(x, y)
    r_max = np.max(r) + 1e-6
    q = (np.mod(theta, 2 * np.pi) // (np.pi / 2)).astype(int)
    qe = [np.sqrt(np.mean(resid[q == k] ** 2)) for k in range(4) if np.any(q == k)]
    half = len(r) // 2
    g1 = np.polyfit(theta[:half], r[:half], 1)[0] if half > 10 else np.nan
    g2 = np.polyfit(theta[half:], r[half:], 1)[0] if half > 10 else np.nan
    return {
        "spiral_deviation": float(np.sqrt(np.mean(resid ** 2)) / r_max),         # RMS radial error / radius
        # Tightness: change in spacing between turns (late / early). <1 means turns get tighter (micrographia).
        "spiral_tightness": float(g2 / g1) if np.isfinite(g1) and g1 != 0 else np.nan,
        # Symmetry: worst / best quadrant error; 1 = even all round, larger = one side worse.
        "symmetry_score": float(max(qe) / (min(qe) + 1e-6)) if len(qe) == 4 else np.nan,
    }


def _lines_geometric(stroke_xy):
    devs, lengths, angles = [], [], []
    for x, y in stroke_xy:
        if len(x) < 10:
            continue
        pts = np.c_[x - x.mean(), y - y.mean()]
        _, s, vt = np.linalg.svd(pts, full_matrices=False)
        direction = vt[0]
        perp = pts @ vt[1]
        devs.append(np.sqrt(np.mean(perp ** 2)))
        proj = pts @ direction
        lengths.append(np.ptp(proj))
        ang = np.degrees(np.arctan2(direction[1], direction[0]))
        angles.append(min(abs(ang), 180 - abs(ang)))                               # 0 = horizontal
    if not lengths:
        return {k: np.nan for k in GEOMETRIC["lines"]}
    return {
        "straightness_deviation": float(np.mean(devs)),                             # mm off the best-fit line
        "line_length_inconsistency": float(np.std(lengths) / (np.mean(lengths) + 1e-6)),
        "line_angle_deviation": float(np.mean(angles)),                             # degrees from horizontal
    }


def _wave_geometric(x, y):
    # Work along the wave's own long axis. ParkinsonHW (and the app) draw it vertically: 114 x 54 mm,
    # two periods, top to bottom. Rotate so the long axis becomes "x" and the swing becomes "y".
    pts = np.c_[x - x.mean(), y - y.mean()]
    _, _, vt = np.linalg.svd(pts, full_matrices=False)
    along, across = pts @ vt[0], pts @ vt[1]
    order = np.argsort(along)
    xs, ys = along[order], across[order]
    if len(xs) < 30 or np.ptp(xs) < 5:
        return {k: np.nan for k in GEOMETRIC["wave"]}
    grid = np.linspace(xs.min(), xs.max(), 400)
    yy = np.interp(grid, xs, ys) - np.mean(ys)
    spec = np.abs(np.fft.rfft(yy * np.hanning(len(yy))))
    k = int(np.argmax(spec[1:40]) + 1)                                               # dominant number of periods
    phase = 2 * np.pi * k * (grid - grid[0]) / np.ptp(grid)
    A = np.c_[np.sin(phase), np.cos(phase)]
    coef, *_ = np.linalg.lstsq(A, yy, rcond=None)
    fit = A @ coef
    amp = np.hypot(*coef) + 1e-6
    crossings = grid[np.flatnonzero(np.diff(np.sign(yy)) != 0)]
    half_periods = np.diff(crossings) if len(crossings) > 2 else np.array([np.nan])
    peaks = [np.ptp(yy[(phase >= 2 * np.pi * i) & (phase < 2 * np.pi * (i + 1))]) for i in range(k)]
    return {
        "wave_shape_deviation": float(np.sqrt(np.mean((yy - fit) ** 2)) / amp),     # RMS error / amplitude
        "wave_amplitude_inconsistency": float(np.std(peaks) / (np.mean(peaks) + 1e-6)) if k > 1 else np.nan,
        "wave_period_inconsistency": float(np.nanstd(half_periods) / (np.nanmean(half_periods) + 1e-6)),
    }


# Additional measures beyond the proposal's 14 (team decision, 29 Sep 2026): the strongest non-duplicate features
# of the earlier kinematic set, which lifted ParkinsonHW accuracy. Reports label them as additional measures.
EXTRAS = {
    "spiral": ["velocity_peaks_per_s", "speed_cv", "tremor_band_power", "spiral_turns", "spiral_growth_mm_per_turn"],
    "wave": ["velocity_peaks_per_s", "speed_cv", "tremor_band_power", "line_residual_rms_mm", "height_mm"],
    "lines": [],
}


def extract(rec: Recording, task: str, extras: bool = False) -> dict[str, float]:
    """The 14 proposal features for one task recording ('spiral', 'lines' or 'wave'), plus EXTRAS[task] if asked."""
    base = _extract14(rec, task)
    if extras and EXTRAS[task]:
        from .kinematics import extract_features

        old = extract_features(rec, spiral=task == "spiral")
        base.update({k: old.get(k, np.nan) for k in EXTRAS[task]})
    return base


def _extract14(rec: Recording, task: str) -> dict[str, float]:
    out = _kinematic_and_temporal(rec)
    if out is None:
        return {k: np.nan for k in feature_names(task)}
    f, x, y, stroke_xy = out
    if task == "spiral":
        f.update(_spiral_geometric(x, y))
    elif task == "lines":
        f.update(_lines_geometric(stroke_xy))
    elif task == "wave":
        f.update(_wave_geometric(x, y))
    else:
        raise ValueError(task)
    return {k: f[k] for k in feature_names(task)}


def table(recs: list[Recording], task: str, extras: bool = False):
    import pandas as pd

    rows = []
    for r in recs:
        rows.append({**extract(r, task, extras), "subject": r.meta["subject"], "label": r.meta["label"]})
    return pd.DataFrame(rows).set_index("subject")
