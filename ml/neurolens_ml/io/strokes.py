"""One stroke format for every source: tablet datasets, phone datasets and the app.

A recording is a sequence of samples (x_mm, y_mm, t_ms, pen) where pen=1 means
the finger/pen touches the surface. Phones cannot see hover, so pen-up samples
only ever mark gaps; features must not rely on in-air trajectories.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class Recording:
    x: np.ndarray  # mm
    y: np.ndarray  # mm
    t: np.ndarray  # ms, starting at 0
    pen: np.ndarray  # 1 = on surface, 0 = lifted
    task: str = "spiral"
    meta: dict = field(default_factory=dict)

    def __post_init__(self):
        self.x = np.asarray(self.x, float)
        self.y = np.asarray(self.y, float)
        self.t = np.asarray(self.t, float)
        self.pen = np.asarray(self.pen, int)
        order = np.argsort(self.t, kind="stable")
        self.x, self.y, self.t, self.pen = self.x[order], self.y[order], self.t[order], self.pen[order]
        # Drop duplicate timestamps, which break differentiation.
        keep = np.r_[True, np.diff(self.t) > 0]
        self.x, self.y, self.t, self.pen = self.x[keep], self.y[keep], self.t[keep], self.pen[keep]
        self.t = self.t - self.t[0]

    def strokes(self, gap_ms: float = 80.0) -> list[tuple[np.ndarray, np.ndarray, np.ndarray]]:
        """Split on-surface samples into strokes at pen lifts or time gaps."""
        idx = np.flatnonzero(self.pen == 1)
        if idx.size == 0:
            return []
        breaks = np.flatnonzero((np.diff(idx) > 1) | (np.diff(self.t[idx]) > gap_ms)) + 1
        out = []
        for seg in np.split(idx, breaks):
            if seg.size >= 5:
                out.append((self.x[seg], self.y[seg], self.t[seg]))
        return out

    @classmethod
    def from_app_json(cls, payload: dict) -> "Recording":
        """Build from the app's upload format: points = [[x_mm, y_mm, t_ms, pen, ...], ...]."""
        pts = np.asarray(payload["points"], float)
        return cls(pts[:, 0], pts[:, 1], pts[:, 2], pts[:, 3].astype(int),
                   task=payload.get("task_id", "spiral"), meta=payload.get("device", {}))
