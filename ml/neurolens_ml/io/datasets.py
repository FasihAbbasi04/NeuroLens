"""Loaders for the public datasets. Each returns Recordings or a feature table."""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from .. import config
from .strokes import Recording

MM_PER_INCH = 25.4

# --- ParkinsonHW (PLOS ONE 2025): finger on a Vivo X27 smartphone, ~60 Hz -----------------
PHW_DPI_X, PHW_DPI_Y = 403.411, 401.594
PHW_COLS = ["x", "y", "t", "vx", "vy", "ax", "ay", "jx", "jy"]


def load_parkinsonhw(task: str = "spiral") -> list[Recording]:
    """task: 'spiral' or 'wave'. Label 1 = PD. Subject IDs 1-28 PD, 29-58 HC."""
    folder = {"spiral": "Spiral", "wave": "Wavy"}[task]
    recs = []
    for f in sorted((config.PARKINSONHW_DIR / folder).glob("*/*.txt")):
        d = pd.read_csv(f, header=None, names=PHW_COLS)
        m = re.match(r"(\d+)_(PD|HC)_", f.name)
        recs.append(Recording(
            x=d.x / PHW_DPI_X * MM_PER_INCH,
            y=d.y / PHW_DPI_Y * MM_PER_INCH,
            t=d.t, pen=np.ones(len(d), int), task=task,
            meta={"subject": f"phw_{int(m.group(1)):03d}", "label": int(m.group(2) == "PD"),
                  "source": "parkinsonhw", "device": "phone_finger"},
        ))
    return recs


# --- UCI spiral drawings (Isenkul 2014): Wacom Cintiq 12WX, ~143 Hz -------------------------
# Coordinates are screen pixels of the 1280x800 Cintiq 12WX (261.1 x 163.2 mm active area).
UCI_MM_PER_PX_X, UCI_MM_PER_PX_Y = 261.1 / 1280, 163.2 / 800
UCI_COLS = ["x", "y", "z", "pressure", "grip", "t", "test"]


def load_uci_spiral(test: int = 0) -> list[Recording]:
    """test 0 = static spiral, 1 = dynamic spiral. Label 1 = PD."""
    recs = []
    for f in sorted(config.UCI_SPIRAL_DIR.glob("*_dataset/*/*.txt")):
        d = pd.read_csv(f, sep=";", names=UCI_COLS)
        d = d[d.test == test]
        if len(d) < 50:
            continue
        group = f.parent.name
        recs.append(Recording(
            x=d.x * UCI_MM_PER_PX_X, y=d.y * UCI_MM_PER_PX_Y, t=d.t,
            pen=(d.pressure > 0).astype(int), task="spiral",
            meta={"subject": f"uci_{f.stem}", "label": int(group == "parkinson"),
                  "source": "uci_spiral", "device": "tablet_pen",
                  "pressure": d.pressure.to_numpy()},
        ))
    return recs


# --- DARWIN (Cilia et al. 2022): Alzheimer's, 174 subjects, precomputed features ----------
DARWIN_FEATURES = [
    "air_time", "disp_index", "gmrt_in_air", "gmrt_on_paper", "max_x_extension",
    "max_y_extension", "mean_acc_in_air", "mean_acc_on_paper", "mean_gmrt",
    "mean_jerk_in_air", "mean_jerk_on_paper", "mean_speed_in_air", "mean_speed_on_paper",
    "num_of_pendown", "paper_time", "pressure_mean", "pressure_var", "total_time",
]
# A phone sees neither pressure nor the hovering finger. Pen-up *duration* (air_time) is fine.
DARWIN_NOT_ON_PHONE = {"pressure_mean", "pressure_var", "gmrt_in_air", "mean_acc_in_air",
                       "mean_jerk_in_air", "mean_speed_in_air", "mean_gmrt"}
DARWIN_PHONE = [f for f in DARWIN_FEATURES if f not in DARWIN_NOT_ON_PHONE]
# Subset the app can reproduce from raw strokes without depending on DARWIN's exact filtering:
# timing, pen lifts, speed and size. Same AUC as DARWIN_PHONE in CV (0.857 vs 0.862, RF).
DARWIN_ROBUST = ["air_time", "paper_time", "total_time", "num_of_pendown",
                 "mean_speed_on_paper", "max_x_extension", "max_y_extension"]
DARWIN_FEATURE_SETS = {"full": DARWIN_FEATURES, "phone": DARWIN_PHONE, "robust": DARWIN_ROBUST}

# Tasks mirrored by the NeuroLens app (see PRD section 7).
DARWIN_APP_TASKS = (2, 4, 24)  # horizontal lines, circle retrace, clock drawing


def load_darwin(tasks=DARWIN_APP_TASKS, phone_only: bool = True, feature_set: str | None = None
                ) -> tuple[pd.DataFrame, pd.Series]:
    """Returns X (one row per subject) and y (1 = Alzheimer's patient, 0 = healthy).

    feature_set overrides phone_only: 'full', 'phone' or 'robust'.
    """
    df = pd.read_csv(config.DARWIN_CSV)
    feats = DARWIN_FEATURE_SETS[feature_set or ("phone" if phone_only else "full")]
    tasks = range(1, 26) if tasks == "all" else tasks
    cols = [f"{f}{t}" for t in tasks for f in feats]
    X = df[cols].astype(float)
    X.index = df["ID"]
    y = (df["class"] == "P").astype(int).rename("ad")
    y.index = df["ID"]
    return X, y
