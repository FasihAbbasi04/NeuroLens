"""Deep sequence branch: signal extraction, windowing and inference on an untrained network (no training here)."""
import numpy as np

from neurolens_ml.io.strokes import Recording
from neurolens_ml.models import sequence


def spiral(n=600, hz=120.0, lift_at=None):
    t = np.arange(n) / hz * 1000.0
    th = np.linspace(0, 6 * np.pi, n)
    pen = np.ones(n, int)
    if lift_at:
        pen[lift_at:lift_at + 5] = 0
    return Recording(40 + 3 * th * np.cos(th), 40 + 3 * th * np.sin(th), t, pen)


def test_signals_are_resampled_and_device_independent():
    s = sequence.signals(spiral())
    assert s.shape[1] == sequence.N_SIGNALS
    assert abs(len(s) - 5.0 * sequence.SEQ_HZ) <= 2          # 5 s drawing at 60 Hz, whatever the input rate
    fast = sequence.signals(spiral(n=1200, hz=240.0))         # same drawing sampled twice as often
    assert abs(len(fast) - len(s)) <= 2
    assert np.allclose(np.abs(fast).mean(0), np.abs(s).mean(0), rtol=0.05)


def test_finger_lifts_split_strokes():
    whole, lifted = sequence.signals(spiral()), sequence.signals(spiral(lift_at=300))
    assert len(lifted) < len(whole)                           # the gap is not interpolated across


def test_windows_cover_the_whole_drawing():
    w, starts = sequence.windows(np.ones((100, 6), np.float32))
    assert w.shape[1:] == (sequence.WIN, 6)
    assert starts[-1] + sequence.WIN >= 100
    assert np.all(np.diff(starts) == sequence.STEP)


def test_untrained_model_predicts_probabilities():
    net = sequence._modules()()
    state = {k: v.detach().numpy() for k, v in net.state_dict().items()}
    m = sequence.SeqModel("spiral", np.zeros(6, np.float32), np.ones(6, np.float32), state)
    p, starts = m.window_probs(spiral())
    assert len(p) == len(starts) > 0 and np.all((p >= 0) & (p <= 1))
    assert 0 <= m.predict(spiral()) <= 1
