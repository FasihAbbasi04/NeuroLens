import numpy as np

from neurolens_ml.explain.heatmap import channel_weights, heatmap
from neurolens_ml.io.strokes import Recording


def _spiral(tremor_mm=0.0, pause=False):
    t = np.arange(0, 6, 1 / 60)
    speed = np.where(pause & (t > 3) & (t < 3.6), 0.0, 1.0)
    th = np.cumsum(speed) / np.sum(speed) * 6 * np.pi
    r = 4 * th / np.pi
    x = 40 + r * np.cos(th) + tremor_mm * np.sin(2 * np.pi * 6 * t)
    y = 40 + r * np.sin(th) + tremor_mm * np.cos(2 * np.pi * 6 * t)
    return Recording(x, y, t * 1000, np.ones_like(t), task="spiral")


def test_no_risk_raising_features_means_no_hot_spots():
    h = heatmap(_spiral(tremor_mm=1.0), "spiral", {"tremor": 0.0, "slowness": 0.0, "hesitation": 0.0})
    assert h["hot_share"] == 0 and all(p[2] == 0 for p in h["points"])


def test_tremor_and_pauses_light_up():
    smooth = heatmap(_spiral(), "spiral", {"tremor": 1.0, "slowness": 0.0, "hesitation": 0.0})
    shaky = heatmap(_spiral(tremor_mm=1.0), "spiral", {"tremor": 1.0, "slowness": 0.0, "hesitation": 0.0})
    assert shaky["hot_share"] > smooth["hot_share"] + 0.3
    paused = heatmap(_spiral(pause=True), "spiral", {"tremor": 0.0, "slowness": 0.0, "hesitation": 1.0})
    assert len(paused["pauses"]) >= 1 and paused["pauses"][0][2] >= 0.15


def test_channel_weights_follow_positive_shap():
    rows = [{"feature": "sp_mean_jerk", "task": "spiral", "shap": 0.3}, {"feature": "sp_pause_count", "task": "spiral", "shap": 0.1},
            {"feature": "sp_mean_velocity", "task": "spiral", "shap": -0.5}, {"feature": "air_time24", "task": "clock drawing", "shap": 0.2}]
    assert channel_weights(rows, "spiral") == {"tremor": 0.75, "slowness": 0.0, "hesitation": 0.25}
    assert channel_weights(rows, "clock drawing")["hesitation"] == 1.0


def test_short_strokes_do_not_break_the_heatmap():
    # Clock digits are strokes of a few hundred milliseconds, shorter than the 0.2 s smoothing window.
    t = np.arange(0, 0.15, 1 / 60) * 1000
    x = np.r_[10 + np.arange(len(t)) * 0.2, 30 + np.arange(len(t)) * 0.2]
    y = np.r_[np.full(len(t), 10.0), np.full(len(t), 12.0)]
    tt = np.r_[t, t + 500]
    rec = Recording(x, y, tt, np.ones_like(tt), task="clock")
    h = heatmap(rec, "clock", {"tremor": 0.0, "slowness": 0.0, "hesitation": 1.0})
    assert len(h["points"]) > 0 and all(0 <= p[2] <= 1 for p in h["points"])
