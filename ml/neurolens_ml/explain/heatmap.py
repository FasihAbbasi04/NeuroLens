"""Heatmap overlays on the user's drawing (proposal V3 section 3.4: "highlight the specific regions driving the
prediction").

Every point of the drawing gets three local scores, each relative to healthy drawings of the same task
(ParkinsonHW controls, see scripts/build_heatmap_reference.py):
  tremor      local jerk above the healthy 90th percentile
  slowness    local speed below the healthy 10th percentile
  hesitation  inside a pause (speed < 5 mm/s for >= 0.15 s)
The channels are then weighted by how much the matching features pushed this person's risk UP in SHAP, so a
drawing the model found typical shows no hot spots, and a hot spot always points at a feature that raised risk.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

from ..config import RESAMPLE_HZ
from ..features.kinematics import _derivatives, _resample
from ..features.proposal_pd import PAUSE_MIN_S, PAUSE_SPEED_MM_S
from ..io.strokes import Recording

REFERENCE = Path(__file__).resolve().parents[2] / "artifacts" / "heatmap_reference.json"
CHANNELS = {
    "tremor": {"mean_jerk", "jerk_variance", "max_jerk", "integrated_squared_jerk", "mean_acceleration",
               "tremor_band_power", "spiral_deviation", "wave_shape_deviation", "straightness_deviation",
               "line_residual_rms_mm", "symmetry_score"},
    "slowness": {"mean_velocity", "velocity_variance", "speed_cv", "velocity_peaks_per_s", "total_time",
                 "mean_speed_on_paper", "paper_time"},
    "hesitation": {"pause_count", "mean_pause_duration", "in_air_time_pct", "air_time", "num_of_pendown"},
}
LONG_LIFT_S = 2.0          # lifts this long between strokes are marked as hesitations (e.g. while planning a clock)
MAX_POINTS = 400


def local_measures(rec: Recording):
    """Resampled points with local jerk (0.2 s smoothed), speed and a pause mask, stroke by stroke."""
    out = []
    win = max(1, int(0.2 * RESAMPLE_HZ))
    for sx, sy, st in rec.strokes():
        rs = _resample(sx, sy, st)
        if rs is None:
            continue
        x, y, tu = rs
        v, _, j = _derivatives(x, y)
        k = min(win, len(j))                      # short strokes (a clock digit) are shorter than the window
        j = np.convolve(j, np.ones(k) / k, mode="same")
        slow = v < PAUSE_SPEED_MM_S
        pause = np.zeros_like(slow)
        edges = np.diff(np.r_[0, slow.astype(int), 0])
        for a, b in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)):
            if (b - a) / RESAMPLE_HZ >= PAUSE_MIN_S:
                pause[a:b] = True
        out.append((x, y, v, j, pause, tu))
    return out


def _reference():
    return json.loads(REFERENCE.read_text()) if REFERENCE.exists() else {}


def channel_weights(shap_rows: list[dict], task: str) -> dict[str, float]:
    """Share of this task's risk-raising SHAP that each channel carries (0 when nothing raised the risk)."""
    w = {c: 0.0 for c in CHANNELS}
    total = sum(max(r["shap"], 0.0) for r in shap_rows if r.get("task") == task)
    if total <= 0:
        return w
    for r in shap_rows:
        if r.get("task") != task or r["shap"] <= 0:
            continue
        base = r["feature"].split("_", 1)[1] if r["feature"][:3] in ("sp_", "wv_", "ln_") else r["feature"]
        base = re.sub(r"\d+$", "", base)                                       # DARWIN names end in the task number
        for c, names in CHANNELS.items():
            if base in names:
                w[c] += r["shap"] / total
    return {c: round(v, 3) for c, v in w.items()}


def heatmap(rec: Recording, task: str, weights: dict[str, float], deep_spans=None, deep_base: float = 0.5) -> dict:
    """Points [x_mm, y_mm, intensity 0-1, stroke index] (at most MAX_POINTS) and pause markers [x_mm, y_mm, seconds].

    With deep_spans (from models.sequence.SeqModel.window_spans), each point gets a fifth value: how far the deep
    network's PD probability for the windows covering that moment rises above its average (deep_base), 0-1.

    Pauses are slow-downs inside a stroke and lifts of LONG_LIFT_S or more between strokes (marked where the
    next stroke starts)."""
    ref = _reference().get(task)
    parts = local_measures(rec)
    if not parts:
        return {"task": task, "points": [], "pauses": [], "weights": weights}
    pts, pauses = [], []
    prev_end = None
    for k, (x, y, v, j, pause, tu) in enumerate(parts):
        if prev_end is not None and tu[0] - prev_end >= LONG_LIFT_S:          # tu is in seconds
            pauses.append([float(x[0]), float(y[0]), round(float(tu[0] - prev_end), 2)])
        prev_end = tu[-1]
        tremor = np.clip(j / ref["jerk_p90"] - 1, 0, 1) if ref else np.zeros_like(j)
        slowness = np.clip(1 - v / ref["speed_p10"], 0, 1) if ref else np.zeros_like(v)
        wsum = sum(weights.values())
        inten = np.clip((weights["tremor"] * tremor + weights["slowness"] * slowness
                         + weights["hesitation"] * pause.astype(float)) / wsum, 0, 1) if wsum > 0 else np.zeros_like(v)
        cols = [x, y, inten, np.full(len(x), k)]
        if deep_spans is not None:
            deep = np.zeros(len(tu))
            for t0, t1, q, *_ in deep_spans:
                inside = (tu >= t0) & (tu <= t1)
                deep[inside] = np.maximum(deep[inside], q)
            cols.append(np.clip((deep - deep_base) / max(1 - deep_base, 1e-6), 0, 1))
        pts.append(np.column_stack(cols))
        edges = np.diff(np.r_[0, pause.astype(int), 0])
        for a, b in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)):
            pauses.append([float(np.mean(x[a:b])), float(np.mean(y[a:b])), round((b - a) / RESAMPLE_HZ, 2)])
    allp = np.concatenate(pts)
    if len(allp) > MAX_POINTS:
        allp = allp[np.linspace(0, len(allp) - 1, MAX_POINTS).astype(int)]
    out = {"task": task, "points": np.round(allp, 2).tolist(), "pauses": pauses, "weights": weights,
           "hot_share": round(float(np.mean(allp[:, 2] > 0.5)), 3)}
    if deep_spans is not None:
        out["deep_share"] = round(float(np.mean(allp[:, 4] > 0.5)), 3)
    return out
