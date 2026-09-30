"""Memory-based shape copying (proposal V3, Task 4): 5 shapes shown for 60 s, hidden, redrawn from memory.

The proposal's 4 memory features, each on 0-1 (1 = perfect):
  shape_recall_accuracy     share of the 5 target shapes redrawn with the right kind
  spatial_position_accuracy mean closeness of each recalled shape to its original place (0 at >= 20 mm off)
  proportion_accuracy       mean size and aspect-ratio agreement of recalled shapes with the originals
  completion_ratio          shapes attempted / 5

No public dataset has this task, so there is no trained model: the features are reported as a memory score
against fixed design thresholds until normative data are collected.
"""
from __future__ import annotations

import numpy as np

# Must match mobile/src/lib/geometry.ts memoryShapes(): centre (x, y) in mm from the canvas centre (y down),
# every shape fits a size x size box.
TARGETS = [
    {"kind": "circle", "x": -18, "y": -18, "size": 12},
    {"kind": "square", "x": 18, "y": -18, "size": 12},
    {"kind": "triangle", "x": 0, "y": 2, "size": 13},
    {"kind": "cross", "x": -18, "y": 22, "size": 12},
    {"kind": "diamond", "x": 18, "y": 22, "size": 13},
]
FEATURES = ["shape_recall_accuracy", "spatial_position_accuracy", "proportion_accuracy", "completion_ratio"]
POSITION_TOLERANCE_MM = 20.0
MATCH_RADIUS_MM = 25.0
# Design thresholds (not data-derived): below these a feature is flagged.
FLAG_BELOW = {"shape_recall_accuracy": 0.8, "spatial_position_accuracy": 0.6, "proportion_accuracy": 0.6,
              "completion_ratio": 0.8}


def _group_items(strokes, pad_mm: float = 2.0):
    """Merge strokes whose padded bounding boxes overlap into drawn items (e.g. the two bars of a cross)."""
    boxes = [(x.min() - pad_mm, y.min() - pad_mm, x.max() + pad_mm, y.max() + pad_mm) for x, y, _ in strokes]
    parent = list(range(len(strokes)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            if a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]:
                parent[find(i)] = find(j)
    groups = {}
    for i in range(len(strokes)):
        groups.setdefault(find(i), []).append(strokes[i])
    return list(groups.values())


def classify_item(item) -> str:
    """circle / square / diamond / triangle / cross / unknown from the drawn points."""
    import cv2

    xs = np.concatenate([s[0] for s in item])
    ys = np.concatenate([s[1] for s in item])
    w, h = np.ptp(xs), np.ptp(ys)
    size = max(w, h, 1e-6)
    cx, cy = (xs.max() + xs.min()) / 2, (ys.max() + ys.min()) / 2
    # A cross has ink through its centre; outlines do not.
    if np.min(np.hypot(xs - cx, ys - cy)) < 0.12 * size and len(item) >= 2:
        return "cross"
    pts = np.c_[(xs - xs.min()) / size * 100, (ys - ys.min()) / size * 100].astype(np.float32)
    hull = cv2.convexHull(pts)
    area, perim = cv2.contourArea(hull), cv2.arcLength(hull, True)
    if perim <= 0 or area < 200:
        return "cross" if len(item) >= 2 else "unknown"
    circularity = 4 * np.pi * area / perim ** 2
    approx = cv2.approxPolyDP(hull, 0.06 * perim, True).reshape(-1, 2)
    if circularity > 0.86:                                   # squares and diamonds are 0.785
        return "circle"
    if len(approx) == 3:
        return "triangle"
    if len(approx) == 4:
        edges = np.diff(np.r_[approx, approx[:1]], axis=0)
        ang = np.degrees(np.arctan2(edges[:, 1], edges[:, 0])) % 90
        off_axis = np.mean(np.minimum(ang, 90 - ang))           # 0 for a square, 45 for a diamond
        return "square" if off_axis < 22.5 else "diamond"
    return "unknown"


def analyze(rec, canvas_mm: tuple[float, float] | None = None) -> dict:
    """Memory features from a recording (app coordinates: mm from the canvas top-left).

    canvas_mm locates the canvas centre, which is where the shapes were shown. Without it the drawing is
    centred on its own bounding box, which makes spatial_position_accuracy relative rather than absolute.
    """
    from scipy.optimize import linear_sum_assignment

    strokes = rec.strokes(gap_ms=10_000)
    out = {f: 0.0 for f in FEATURES}
    out["items"] = []
    if not strokes:
        return out
    if canvas_mm is not None:
        ox, oy = canvas_mm[0] / 2, canvas_mm[1] / 2
    else:
        allx = np.concatenate([s[0] for s in strokes]); ally = np.concatenate([s[1] for s in strokes])
        ox, oy = (allx.max() + allx.min()) / 2, (ally.max() + ally.min()) / 2
    strokes = [(x - ox, y - oy, t) for x, y, t in strokes]
    items = []
    for it in _group_items(strokes):
        xs = np.concatenate([s[0] for s in it]); ys = np.concatenate([s[1] for s in it])
        if max(np.ptp(xs), np.ptp(ys)) < 3.0:                 # dots and slips, not shapes
            continue
        items.append({"kind": classify_item(it), "x": (xs.max() + xs.min()) / 2, "y": (ys.max() + ys.min()) / 2,
                      "w": float(np.ptp(xs)), "h": float(np.ptp(ys))})
    out["completion_ratio"] = min(len(items), len(TARGETS)) / len(TARGETS)
    if not items:
        return out

    cost = np.zeros((len(TARGETS), len(items)))
    for i, tg in enumerate(TARGETS):
        for j, it in enumerate(items):
            d = np.hypot(it["x"] - tg["x"], it["y"] - tg["y"])
            cost[i, j] = d / MATCH_RADIUS_MM + (0 if it["kind"] == tg["kind"] else 1.0)
    rows, cols = linear_sum_assignment(cost)
    recalled, pos, prop = 0, [], []
    for i, j in zip(rows, cols):
        tg, it = TARGETS[i], items[j]
        d = np.hypot(it["x"] - tg["x"], it["y"] - tg["y"])
        if it["kind"] != tg["kind"] or d > MATCH_RADIUS_MM:
            continue
        recalled += 1
        pos.append(max(0.0, 1 - d / POSITION_TOLERANCE_MM))
        size_ratio = max(it["w"], it["h"]) / tg["size"]
        aspect = min(it["w"], it["h"]) / max(it["w"], it["h"], 1e-6)
        target_aspect = 0.0 if tg["kind"] == "cross" and min(it["w"], it["h"]) < 1 else 1.0
        prop.append(min(size_ratio, 1 / size_ratio) * (1 - abs(aspect - target_aspect)) if target_aspect else min(size_ratio, 1 / size_ratio))
        it["matched"] = tg["kind"]
    out["shape_recall_accuracy"] = recalled / len(TARGETS)
    out["spatial_position_accuracy"] = float(np.mean(pos)) if pos else 0.0
    out["proportion_accuracy"] = float(np.mean(prop)) if prop else 0.0
    out["items"] = items
    return out


def memory_score(features: dict) -> dict:
    """0-100 memory score (mean of the 4 features) with per-feature flags against the design thresholds."""
    score = 100 * float(np.mean([features[f] for f in FEATURES]))
    flags = [f for f in FEATURES if features[f] < FLAG_BELOW[f]]
    return {"score": round(score, 1), "flags": flags,
            "features": {f: round(float(features[f]), 3) for f in FEATURES},
            "thresholds": FLAG_BELOW,
            "note": "Design thresholds; no public normative data exist for this task yet."}
