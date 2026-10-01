"""Rule-based Clock Drawing Test analysis: the proposal's AD clock features (V3 section 3.3.2).

Task completion:  clock_completeness (0-12 numbers present), number_sequence_correct (share of numbers in the
                  right place), hands_present (0-2), hands_correct (0-2, for 11:10)
Visuospatial:     number_spatial_distribution (evenness of spacing; 0 = perfectly even), left_right_balance
                  (0 = balanced, 1 = all on one side), circle_before_numbers (1/0, needs stroke order),
                  number_size_consistency (CV of number heights; 0 = identical sizes)
Cognitive processing (needs strokes/timing from the app): total_completion_time, pre_execution_pause,
                  mid_task_pauses, error_rate

The image part runs identically on scanned CDT.v3 clocks (for validation) and on app clocks rendered to an
image, so one pipeline serves both.
"""
from __future__ import annotations

import numpy as np
from PIL import Image

from .digits import classify, normalise_glyph

CONTENT = ["clock_completeness", "number_sequence_correct", "hands_present", "hands_correct",
           "number_spatial_distribution", "left_right_balance", "circle_before_numbers", "number_size_consistency"]
TIMING = ["total_completion_time", "pre_execution_pause", "mid_task_pauses", "error_rate"]
FEATURES = CONTENT + TIMING

TARGET_HOUR_DEG, TARGET_MINUTE_DEG = 330.0, 60.0   # 11:10 -> hour hand near 11, minute hand at 2
HAND_TOLERANCE_DEG = 25.0
MIN_DIGIT_CONFIDENCE = 0.5


def _ink_mask(img: Image.Image, size: int = 360) -> np.ndarray:
    """Binary ink mask; removes the solid black wedges that scan rotation leaves at the image border."""
    import cv2

    g = np.asarray(img.convert("L").resize((size, size), Image.BILINEAR))
    _, m = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    for i in range(1, n):
        x, y, w, h, area = st[i]
        touches = x == 0 or y == 0 or x + w == size or y + h == size
        if touches and area > 0.35 * w * h and area > 0.002 * size * size:   # filled wedge, not a pen line
            m[lab == i] = 0
    return m > 0


def _fit_circle(xs: np.ndarray, ys: np.ndarray) -> tuple[float, float, float]:
    """Clock face from the outermost ink in 72 angular bins (robust to broken outlines), least-squares circle."""
    cx, cy = xs.mean(), ys.mean()
    for _ in range(2):
        ang = np.arctan2(ys - cy, xs - cx)
        r = np.hypot(xs - cx, ys - cy)
        b = ((ang + np.pi) / (2 * np.pi) * 72).astype(int) % 72
        px, py = [], []
        for k in np.unique(b):
            j = np.flatnonzero(b == k)
            j = j[np.argmax(r[j])]
            px.append(xs[j]); py.append(ys[j])
        px, py = np.array(px, float), np.array(py, float)
        A = np.c_[2 * px, 2 * py, np.ones_like(px)]
        sol, *_ = np.linalg.lstsq(A, px ** 2 + py ** 2, rcond=None)
        cx, cy = sol[0], sol[1]
        R = float(np.sqrt(max(sol[2] + cx ** 2 + cy ** 2, 1.0)))
    return float(cx), float(cy), R


def _angle(dx, dy):
    """Clock angle in degrees: 0 at 12 o'clock, increasing clockwise (image y points down)."""
    return (np.degrees(np.arctan2(dx, -dy)) + 360.0) % 360.0


def _circ_diff(a, b):
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def _ring_radius(xs, ys, cx, cy, R, bins: int = 72) -> np.ndarray:
    """Radius of the drawn outline at each of `bins` angles (hand-drawn faces are rarely round).

    Uses the outermost ink per angle, smoothed with a circular median so a number written outside the circle
    does not pull the outline outwards."""
    ang = np.arctan2(ys - cy, xs - cx)
    r = np.hypot(xs - cx, ys - cy)
    b = ((ang + np.pi) / (2 * np.pi) * bins).astype(int) % bins
    out = np.full(bins, np.nan)
    for k in range(bins):
        sel = r[(b == k) & (r > 0.6 * R) & (r < 1.4 * R)]
        if sel.size:
            out[k] = sel.max()
    if np.isnan(out).all():
        return np.full(bins, R)
    idx = np.arange(bins)
    good = ~np.isnan(out)
    out = np.interp(idx, idx[good], out[good], period=bins)
    w = 4
    padded = np.r_[out[-w:], out, out[:w]]
    return np.array([np.median(padded[k:k + 2 * w + 1]) for k in range(bins)])


def _split_touching_pairs(cands: list[dict], labels: np.ndarray) -> list[dict]:
    """10, 11 and 12 are often written with the two digits touching, which makes one wide glyph that the digit
    reader cannot read. Split wide glyphs at their thinnest column; keep the split when the halves read as
    "1" followed by 0, 1 or 2 more confidently than the whole glyph was read."""
    out = []
    for c in cands:
        if c["w"] < 0.85 * c["h"] or c["w"] < 6:
            out.append(c)
            continue
        m = labels[c["y"]:c["y"] + c["h"], c["x"]:c["x"] + c["w"]] == c["i"]
        cols = m.sum(0)
        lo, hi = int(0.25 * c["w"]), int(0.75 * c["w"]) + 1
        cut = lo + int(np.argmin(cols[lo:hi]))
        halves = [m[:, :cut], m[:, cut:]]
        if min(h.sum() for h in halves) < 4:
            out.append(c)
            continue
        (d1, d2), (p1, p2) = classify([normalise_glyph(h) for h in halves])
        if d1 == 1 and d2 in (0, 1, 2) and min(p1, p2) >= MIN_DIGIT_CONFIDENCE and min(p1, p2) > c["conf"] - 0.2:
            for k, (h, d, pr) in enumerate(((halves[0], d1, p1), (halves[1], d2, p2))):
                ys_, xs_ = np.nonzero(h)
                x0 = c["x"] + (0 if k == 0 else cut)
                out.append({"i": c["i"], "x": x0, "y": c["y"], "w": h.shape[1], "h": c["h"],
                            "cx": x0 + xs_.mean(), "cy": c["y"] + ys_.mean(), "digit": int(d), "conf": float(pr),
                            "split": True})
        else:
            out.append(c)
    return out


def analyze_image(img: Image.Image, debug: bool = False) -> dict:
    """Clock-content features from an image (NaN where a feature cannot be measured).

    debug=True adds "_debug" with the fitted circle, every candidate glyph and the rejected components."""
    import cv2

    mask = _ink_mask(img)
    H, W = mask.shape
    out = {k: np.nan for k in CONTENT}
    if mask.sum() < 50:
        out.update(clock_completeness=0.0, hands_present=0.0, hands_correct=0.0)
        return out

    # 1. Clock face: circle fitted to the outermost ink; the outline (ring band) is then cut away so that
    #    numbers and hands touching it become separate components.
    ys, xs = np.nonzero(mask)
    cx, cy, R = _fit_circle(xs, ys)
    if R < 0.15 * min(H, W):
        out.update(clock_completeness=0.0, hands_present=0.0, hands_correct=0.0)
        return out
    rr_all = np.hypot(np.arange(W)[None, :] - cx, np.arange(H)[:, None] - cy)
    ring_r = _ring_radius(xs, ys, cx, cy, R)
    ang_all = np.arctan2(np.arange(H)[:, None] - cy, np.arange(W)[None, :] - cx)
    bin_all = ((ang_all + np.pi) / (2 * np.pi) * len(ring_r)).astype(int) % len(ring_r)
    ring = mask & (np.abs(rr_all - ring_r[bin_all]) < 0.07 * R)
    ring_pixels_share = ring.sum() / max(mask.sum(), 1)
    inner = mask & ~ring
    n, labels, stats, cents = cv2.connectedComponentsWithStats(inner.astype(np.uint8), 8)
    other = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= 4]

    # 2. Hands: long components reaching the centre, then straight segments from the centre outwards.
    hand_mask = np.zeros_like(mask)
    hand_ids = set()
    for i in other:
        yy, xx = np.nonzero(labels == i)
        rr = np.hypot(xx - cx, yy - cy)
        if rr.min() < 0.25 * R and (rr.max() - rr.min()) > 0.25 * R:
            hand_mask[yy, xx] = True
            hand_ids.add(i)
    other = [i for i in other if i not in hand_ids]
    hands = []
    if hand_mask.any():
        lines = cv2.HoughLinesP(hand_mask.astype(np.uint8) * 255, 1, np.pi / 180, threshold=15,
                                minLineLength=int(0.2 * R), maxLineGap=6)
        for (x1, y1, x2, y2) in (lines.reshape(-1, 4) if lines is not None else []):
            d1, d2 = np.hypot(x1 - cx, y1 - cy), np.hypot(x2 - cx, y2 - cy)
            if min(d1, d2) < 0.3 * R:
                (ex, ey), length = ((x1, y1), d1) if d1 > d2 else ((x2, y2), d2)
                a = _angle(ex - cx, ey - cy)
                if all(_circ_diff(a, h[0]) > 20 for h in hands):
                    hands.append((a, length))
    hands = sorted(hands, key=lambda h: -h[1])[:2]
    out["hands_present"] = float(len(hands))
    correct = 0
    if len(hands) == 2:
        (a_long, _), (a_short, _) = hands
        correct += _circ_diff(a_long, TARGET_MINUTE_DEG) <= HAND_TOLERANCE_DEG
        correct += _circ_diff(a_short, TARGET_HOUR_DEG) <= HAND_TOLERANCE_DEG
    elif len(hands) == 1:
        correct += min(_circ_diff(hands[0][0], TARGET_MINUTE_DEG), _circ_diff(hands[0][0], TARGET_HOUR_DEG)) <= HAND_TOLERANCE_DEG
    out["hands_correct"] = float(correct)

    # 3. Numbers: small components inside the face, away from the centre and from the hands.
    cands = []
    for i in other:
        x, y, w, h, area = stats[i]
        ccx, ccy = cents[i]
        rr = np.hypot(ccx - cx, ccy - cy)
        if 0.3 * R < rr < 1.3 * R and 0.05 * R < max(w, h) < 0.45 * R:
            cands.append({"i": i, "x": x, "y": y, "w": w, "h": h, "cx": ccx, "cy": ccy})
    # Digits drawn on the face outline itself are part of the face component; keep what we can find.
    glyphs = [normalise_glyph(labels[c["y"]:c["y"] + c["h"], c["x"]:c["x"] + c["w"]] == c["i"]) for c in cands]
    digits, conf = classify(glyphs)
    for c, d, p in zip(cands, digits, conf):
        c["digit"], c["conf"] = int(d), float(p)
    cands = _split_touching_pairs(cands, labels)
    if debug:
        rejected = [dict(zip("xywh", stats[i][:4].tolist())) for i in other if i not in {c["i"] for c in cands}]
        out["_debug"] = {"circle": (cx, cy, R), "cands": [dict(c) for c in cands], "rejected": rejected,
                         "hands": hands}
    cands = [c for c in cands if c["conf"] >= MIN_DIGIT_CONFIDENCE]

    # Pair neighbouring glyphs into 10, 11 and 12; everything else is a single-digit number.
    used, numbers = set(), []
    for a in sorted(cands, key=lambda c: c["cx"]):
        if id(a) in used:
            continue
        pair = None
        if a["digit"] == 1:
            for b in cands:
                if b is a or id(b) in used:
                    continue
                if 0 < b["cx"] - a["cx"] < 1.6 * max(a["h"], b["h"]) and abs(b["cy"] - a["cy"]) < 0.6 * max(a["h"], b["h"]) \
                        and b["digit"] in (0, 1, 2):
                    pair = b
                    break
        if pair is not None:
            used |= {id(a), id(pair)}
            numbers.append({"value": 10 + pair["digit"], "cx": (a["cx"] + pair["cx"]) / 2, "cy": (a["cy"] + pair["cy"]) / 2,
                            "h": max(a["h"], pair["h"])})
        else:
            used.add(id(a))
            if 1 <= a["digit"] <= 9:
                numbers.append({"value": a["digit"], "cx": a["cx"], "cy": a["cy"], "h": a["h"]})

    values = {nb["value"] for nb in numbers}
    out["clock_completeness"] = float(len(values & set(range(1, 13))))
    if numbers:
        angles = np.array([_angle(nb["cx"] - cx, nb["cy"] - cy) for nb in numbers])
        expected = np.array([(nb["value"] % 12) * 30.0 for nb in numbers])
        out["number_sequence_correct"] = float(np.mean([_circ_diff(a, e) <= 20 for a, e in zip(angles, expected)]))
        sides = [nb["cx"] < cx for nb in numbers if abs(nb["cx"] - cx) > 0.15 * R]   # 12 and 6 sit on the midline
        out["left_right_balance"] = float(abs(2 * sum(sides) - len(sides)) / len(sides)) if sides else 1.0
        heights = np.array([nb["h"] for nb in numbers], float)
        out["number_size_consistency"] = float(heights.std() / (heights.mean() + 1e-6)) if len(numbers) > 1 else 0.0
        if len(numbers) >= 3:
            s = np.sort(angles)
            gaps = np.diff(np.r_[s, s[0] + 360])
            out["number_spatial_distribution"] = float(gaps.std() / (gaps.mean() + 1e-6))
    out["_face_ring_share"] = float(ring_pixels_share)
    out["_numbers"] = sorted(values)
    return out


def analyze_strokes(rec, first_touch_latency_ms: float | None = None) -> dict:
    """Stroke-order and timing features that only the app recording provides."""
    from .render import render_clock

    img = render_clock(rec)
    f = analyze_image(img)
    strokes = rec.strokes(gap_ms=10_000)
    # circle_before_numbers: the first stroke is the longest-extent (face) stroke.
    if strokes:
        extents = [max(np.ptp(s[0]), np.ptp(s[1])) for s in strokes]
        f["circle_before_numbers"] = float(int(np.argmax(extents)) == 0)
    t = rec.t / 1000.0
    f["total_completion_time"] = float(t[-1]) if t.size else np.nan
    f["pre_execution_pause"] = (first_touch_latency_ms / 1000.0) if first_touch_latency_ms is not None else np.nan
    starts = [s[2][0] for s in strokes]
    ends = [s[2][-1] for s in strokes]
    gaps = (np.array(starts[1:]) - np.array(ends[:-1])) / 1000.0 if len(strokes) > 1 else np.array([])
    f["mid_task_pauses"] = float(np.sum(gaps > 2.0))            # hesitations longer than 2 s
    expected_marks = 12 + 2 + 1                                 # numbers, hands, face
    found = f["clock_completeness"] + f["hands_present"] + 1
    f["error_rate"] = float(np.clip(1 - found / expected_marks, 0, 1))
    return f
