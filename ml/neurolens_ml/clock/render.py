"""Draw app clock strokes as an image that looks like a CDT.v3 sample (black ink on white, ~180 px)."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from ..io.strokes import Recording

SIZE = 180
MARGIN = 0.08          # CDT samples leave a small border around the clock
INK_MM = 0.9           # pen-like line width in mm; ~3 px at 180 px, like the scanned CDT strokes


def render_clock(rec: Recording, size: int = SIZE) -> Image.Image:
    img = Image.new("L", (size, size), 255)
    strokes = rec.strokes(gap_ms=10_000)
    if not strokes:
        return img
    xs = np.concatenate([s[0] for s in strokes])
    ys = np.concatenate([s[1] for s in strokes])
    span = max(np.ptp(xs), np.ptp(ys), 1e-6)
    scale = size * (1 - 2 * MARGIN) / span
    ox = (size - np.ptp(xs) * scale) / 2 - xs.min() * scale
    oy = (size - np.ptp(ys) * scale) / 2 - ys.min() * scale
    width = max(2, int(round(INK_MM * scale)))
    d = ImageDraw.Draw(img)
    for sx, sy, _ in strokes:
        pts = list(zip(sx * scale + ox, sy * scale + oy))
        if len(pts) == 1:
            x, y = pts[0]
            d.ellipse([x - width / 2, y - width / 2, x + width / 2, y + width / 2], fill=0)
        else:
            d.line(pts, fill=0, width=width, joint="curve")
    return img.convert("RGB")
