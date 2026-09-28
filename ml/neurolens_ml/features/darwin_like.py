"""DARWIN-compatible features computed from app strokes (AD model input).

DARWIN (Cilia et al. 2022) was recorded on a Wacom tablet under a rotated A4 sheet:
coordinates are in 0.01 mm, times in ms, and the tablet's x axis runs along the
paper's vertical. Evidence from DARWIN itself: for task 2 (horizontal line) the
healthy median max_x_extension is 451 but max_y_extension is 4798.

App task -> DARWIN task: lines -> 2, circle -> 4, clock -> 24.
Only the robust subset (timing, pen lifts, speed, size) is produced; see
datasets.DARWIN_ROBUST for why.
"""
from __future__ import annotations

import numpy as np

from ..io.strokes import Recording
from .kinematics import _derivatives, _resample

APP_TO_DARWIN_TASK = {"lines": 2, "circle": 4, "clock": 24}
UNITS_PER_MM = 100.0           # DARWIN tablet units are 0.01 mm
SPEED_MM_S_TO_DARWIN = UNITS_PER_MM / 1000.0   # mm/s -> units/ms


def darwin_features(rec: Recording, task_no: int) -> dict[str, float]:
    strokes = rec.strokes()
    if not strokes:
        return {}
    t0 = strokes[0][2][0]
    t1 = strokes[-1][2][-1]
    total = float(t1 - t0)
    paper = float(sum(s[2][-1] - s[2][0] for s in strokes))
    speeds = []
    for sx, sy, st in strokes:
        rs = _resample(sx, sy, st)
        if rs is not None:
            speeds.append(_derivatives(rs[0], rs[1])[0])
    xs = np.concatenate([s[0] for s in strokes])
    ys = np.concatenate([s[1] for s in strokes])
    f = {
        "total_time": total,
        "paper_time": paper,
        "air_time": max(total - paper, 0.0),
        "num_of_pendown": float(len(strokes)),
        "mean_speed_on_paper": float(np.mean(np.concatenate(speeds))) * SPEED_MM_S_TO_DARWIN if speeds else np.nan,
        # Swap axes: DARWIN x = paper vertical, DARWIN y = paper horizontal.
        "max_x_extension": float(np.ptp(ys)) * UNITS_PER_MM,
        "max_y_extension": float(np.ptp(xs)) * UNITS_PER_MM,
    }
    return {f"{k}{task_no}": v for k, v in f.items()}


def ad_feature_row(recordings: dict[str, Recording]) -> dict[str, float]:
    """recordings: {'lines': Recording, 'circle': Recording, 'clock': Recording}."""
    row: dict[str, float] = {}
    for app_task, no in APP_TO_DARWIN_TASK.items():
        if app_task in recordings:
            row.update(darwin_features(recordings[app_task], no))
    return row
