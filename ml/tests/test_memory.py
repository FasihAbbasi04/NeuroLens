import numpy as np

from neurolens_ml.io.strokes import Recording
from neurolens_ml.memory import TARGETS, analyze, memory_score

CANVAS = (80.0, 90.0)


def _outline(kind, x, y, s):
    r = s / 2
    if kind == "circle":
        a = np.linspace(0, 2 * np.pi, 60)
        return [np.c_[x + r * np.cos(a), y + r * np.sin(a)]]
    if kind == "square":
        return [np.array([[x - r, y - r], [x + r, y - r], [x + r, y + r], [x - r, y + r], [x - r, y - r]])]
    if kind == "triangle":
        return [np.array([[x, y - r], [x + r, y + r], [x - r, y + r], [x, y - r]])]
    if kind == "diamond":
        return [np.array([[x, y - r], [x + r, y], [x, y + r], [x - r, y], [x, y - r]])]
    return [np.array([[x - r, y], [x + r, y]]), np.array([[x, y - r], [x, y + r]])]


def _recording(shapes, shift=(0.0, 0.0)):
    pts, t = [], 0.0
    for sh in shapes:
        for poly in _outline(sh["kind"], sh["x"] + shift[0], sh["y"] + shift[1], sh["size"]):
            dense = np.concatenate([np.linspace(poly[k], poly[k + 1], 15) for k in range(len(poly) - 1)])
            for px, py in dense:
                pts.append([px + CANVAS[0] / 2, py + CANVAS[1] / 2, t, 1]); t += 10
            pts[-1][3] = 0; t += 400
    p = np.array(pts)
    return Recording(p[:, 0], p[:, 1], p[:, 2], p[:, 3], task="memory")


def test_perfect_copy_scores_high():
    f = analyze(_recording(TARGETS), CANVAS)
    assert [it["kind"] for it in f["items"]].count("unknown") == 0
    assert f["shape_recall_accuracy"] == 1.0 and f["completion_ratio"] == 1.0
    assert f["spatial_position_accuracy"] > 0.95 and f["proportion_accuracy"] > 0.9
    assert memory_score(f)["flags"] == []


def test_omissions_and_displacement_lower_the_score():
    f = analyze(_recording(TARGETS[:3], shift=(8.0, 6.0)), CANVAS)
    assert f["completion_ratio"] == 0.6 and f["shape_recall_accuracy"] == 0.6
    assert f["spatial_position_accuracy"] < 0.6
    assert "completion_ratio" in memory_score(f)["flags"]
