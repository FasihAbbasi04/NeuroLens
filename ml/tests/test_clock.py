"""Clock renderer and scorer checks (M10)."""
from pathlib import Path

import numpy as np
import pytest

from neurolens_ml.clock.render import SIZE, render_clock
from neurolens_ml.io.strokes import Recording

ARTIFACT = Path(__file__).resolve().parents[1] / "artifacts" / "clock_scorer.joblib"


def clock_recording(with_hands=True, with_numbers=True, hz=60):
    """Synthetic 11:10 clock: face, 12 numbers as short marks, hour hand to 11, minute hand to 2."""
    strokes, t = [], 0.0
    def add(xy):
        nonlocal t
        n = len(xy)
        ts = t + np.arange(n) * 1000 / hz
        strokes.append(np.c_[xy, ts, np.ones(n)])
        strokes.append(np.array([[*xy[-1], ts[-1] + 5, 0]]))
        t = ts[-1] + 400
    a = np.linspace(0, 2 * np.pi, 240)
    add(np.c_[30 + 25 * np.cos(a), 30 + 25 * np.sin(a)])
    if with_numbers:
        for h in range(1, 13):
            ang = h / 12 * 2 * np.pi - np.pi / 2
            cx, cy = 30 + 20 * np.cos(ang), 30 + 20 * np.sin(ang)
            add(np.c_[np.linspace(cx - 1.5, cx + 1.5, 12), cy + np.sin(np.linspace(0, np.pi, 12))])
    if with_hands:
        for deg, length in ((330, 11), (60, 18)):  # hour hand at 11, minute hand at 2 (ten past)
            ang = np.deg2rad(deg) - np.pi / 2
            r = np.linspace(0, length, 30)
            add(np.c_[30 + r * np.cos(ang), 30 + r * np.sin(ang)])
    p = np.vstack(strokes)
    return Recording(p[:, 0], p[:, 1], p[:, 2], p[:, 3].astype(int), task="clock")


def test_render_fills_frame_with_dark_ink_on_white():
    img = np.asarray(render_clock(clock_recording()).convert("L"))
    assert img.shape == (SIZE, SIZE)
    ink = img < 128
    assert 0.02 < ink.mean() < 0.25                     # a line drawing, not a blob
    ys, xs = np.nonzero(ink)
    assert xs.min() < SIZE * 0.15 and xs.max() > SIZE * 0.85   # clock spans the frame like CDT samples
    assert img[0, 0] == 255                              # white background


def test_render_is_scale_invariant():
    a = np.asarray(render_clock(clock_recording()).convert("L")) < 128
    r = clock_recording()
    b = np.asarray(render_clock(Recording(r.x * 2, r.y * 2, r.t, r.pen)).convert("L")) < 128
    assert (a == b).mean() > 0.97


@pytest.mark.skipif(not ARTIFACT.exists(), reason="clock scorer not trained")
def test_scorer_ranks_complete_clock_above_bare_circle():
    from neurolens_ml.clock.scorer import ClockScorer
    s = ClockScorer.load(ARTIFACT)
    full = s.score_image(render_clock(clock_recording()))
    bare = s.score_image(render_clock(clock_recording(with_hands=False, with_numbers=False)))
    assert set(full) >= {"score", "label", "expected_score", "probabilities", "impaired_probability"}
    assert abs(sum(full["probabilities"]) - 1) < 1e-6
    assert full["expected_score"] > bare["expected_score"]
    assert bare["impaired_probability"] > full["impaired_probability"]


def _synthetic_clock(hands=((330, 0.45), (60, 0.7)), numbers=range(1, 13)):
    import cv2
    from PIL import Image

    img = np.full((360, 360), 255, np.uint8)
    c, R = (180, 180), 140
    cv2.circle(img, c, R, 0, 3)
    for n in numbers:
        a = np.radians(n * 30)
        x, y = int(c[0] + 0.78 * R * np.sin(a)), int(c[1] - 0.78 * R * np.cos(a))
        (w, h), _ = cv2.getTextSize(str(n), cv2.FONT_HERSHEY_SIMPLEX, 0.9, 2)
        cv2.putText(img, str(n), (x - w // 2, y + h // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.9, 0, 2)
    for ang, length in hands:
        a = np.radians(ang)
        cv2.line(img, c, (int(c[0] + length * R * np.sin(a)), int(c[1] - length * R * np.cos(a))), 0, 3)
    return Image.fromarray(img)


def test_clock_content_features_on_a_correct_clock():
    from neurolens_ml.clock.analyze import analyze_image

    f = analyze_image(_synthetic_clock())
    assert f["clock_completeness"] >= 11 and f["number_sequence_correct"] > 0.9
    assert f["hands_present"] == 2 and f["hands_correct"] == 2
    assert f["left_right_balance"] < 0.2 and f["number_spatial_distribution"] < 0.2


def test_clock_content_features_detect_errors():
    from neurolens_ml.clock.analyze import analyze_image

    f = analyze_image(_synthetic_clock(hands=((90, 0.45), (180, 0.7)), numbers=range(1, 7)))
    assert f["clock_completeness"] <= 7 and f["hands_correct"] == 0
    assert f["left_right_balance"] > 0.8
