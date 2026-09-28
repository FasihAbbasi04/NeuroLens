"""CDT.v3 (Roboflow) index.

8,058 images = 2,980 source drawings x ~3 Roboflow augmentations (rotation, brightness, blur), from 2,592
people (the number before the first underscore). All splits must be grouped by person so that copies and
repeat drawings of one person never sit on both sides of a split. The shipped valid/test splits contain
only scores 2 and 4, so they are ignored and re-split here.
"""
from __future__ import annotations

import pandas as pd

from .. import config


def load_index() -> pd.DataFrame:
    frames = []
    for split in ("train", "valid", "test"):
        c = pd.read_csv(config.CDT_DIR / split / "_classes.csv")
        c.columns = [x.strip() for x in c.columns]
        c["filename"] = c["filename"].str.strip()
        c["path"] = [str(config.CDT_DIR / split / f) for f in c["filename"]]
        frames.append(c)
    df = pd.concat(frames, ignore_index=True)
    df["score"] = df.iloc[:, 1:7].to_numpy().argmax(1)
    df["source_image"] = df["filename"].str.replace(r"\.rf\..*$", "", regex=True)
    df["person"] = df["source_image"].str.extract(r"^(\d+)_")[0]
    # 193 images (mostly scores 0-3) are named "<score>-<id>_png", e.g. "1-497_png": group them by that id.
    alt = "b" + df["source_image"].str.extract(r"^\d-([0-9a-z]+?)_png$")[0]
    df["person"] = df["person"].fillna(alt).fillna(df["source_image"])
    return df[["path", "source_image", "person", "score"]]
