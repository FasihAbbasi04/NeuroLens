"""Sanity checks for the feature extractor on synthetic spirals with known properties."""
import numpy as np

from neurolens_ml.features.kinematics import extract_features
from neurolens_ml.io.strokes import Recording


def spiral(tremor_mm=0.0, tremor_hz=5.0, seconds=8.0, hz=60, turns=3, growth_mm=8.0):
    t = np.arange(0, seconds, 1 / hz)
    theta = 2 * np.pi * turns * t / seconds
    r = growth_mm * theta / (2 * np.pi) + tremor_mm * np.sin(2 * np.pi * tremor_hz * t)
    return Recording(40 + r * np.cos(theta), 40 + r * np.sin(theta), t * 1000, np.ones_like(t, int))


def test_clean_spiral_geometry():
    f = extract_features(spiral())
    assert abs(f["spiral_turns"] - 3) < 0.3
    assert abs(f["spiral_growth_mm_per_turn"] - 8.0) < 1.0
    assert f["spiral_rmse_rel"] < 0.05
    assert f["lift_time_share"] < 0.01


def test_tremor_raises_band_power_and_jerk():
    clean, shaky = extract_features(spiral()), extract_features(spiral(tremor_mm=0.8))
    assert shaky["tremor_band_power"] > clean["tremor_band_power"] + 0.2
    assert shaky["mean_jerk"] > clean["mean_jerk"]
    assert shaky["spiral_rmse_rel"] > clean["spiral_rmse_rel"]


def test_slower_drawing_lowers_speed():
    fast, slow = extract_features(spiral(seconds=6)), extract_features(spiral(seconds=12))
    assert slow["mean_speed"] < fast["mean_speed"]
    assert slow["total_time"] > fast["total_time"]


def test_pen_lift_is_counted():
    r = spiral()
    pen = r.pen.copy()
    pen[200:230] = 0
    f = extract_features(Recording(r.x, r.y, r.t, pen))
    assert f["n_strokes"] == 2
    assert f["lift_time_share"] > 0.05


def test_sampling_rate_invariance():
    a, b = extract_features(spiral(hz=60)), extract_features(spiral(hz=140))
    for k in ("mean_speed", "spiral_growth_mm_per_turn", "total_time"):
        assert abs(a[k] - b[k]) / abs(b[k]) < 0.05, k


def test_pahaw_loader_units_and_labels():
    """Skips unless the licensed PaHaW data is present locally (it is never committed)."""
    import pytest

    from neurolens_ml.io.datasets import load_pahaw
    try:
        recs = load_pahaw(1)
    except FileNotFoundError:
        pytest.skip("PaHaW not available")
    if not recs:
        pytest.skip("PaHaW not available")
    assert len(recs) == 72 and sum(r.meta["label"] for r in recs) == 36
    widths = [np.ptp(r.x[r.pen == 1]) for r in recs]
    assert 40 < np.median(widths) < 90        # spirals are a few cm wide, so 0.0254 mm units are right
    assert all(r.t[-1] < 10 * 60 * 1000 for r in recs)  # no corrupt epoch timestamps
