"""Handwritten digit recogniser for clock numbers (0-9), trained on MNIST.

Glyphs cut from a clock drawing are normalised the MNIST way (white ink on black, digit fitted into a
20x20 box, centred by mass in 28x28) before classification. Two-digit numbers (10, 11, 12) are read as
two glyphs side by side by the clock analyser.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np

WEIGHTS = Path(__file__).resolve().parents[2] / "artifacts" / "digit_cnn.pt"
NOT_A_DIGIT = 10          # 11th output: stray marks (hand pieces, arrowheads, dots) that are not numbers


def _net():
    import torch.nn as nn

    return nn.Sequential(
        nn.Conv2d(1, 32, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
        nn.Conv2d(32, 64, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
        nn.Flatten(), nn.Dropout(0.3), nn.Linear(64 * 7 * 7, 128), nn.ReLU(), nn.Linear(128, 11),
    )


def normalise_glyph(mask: np.ndarray) -> np.ndarray:
    """Binary glyph mask (True = ink) -> 28x28 float in [0, 1], MNIST-style."""
    import cv2

    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return np.zeros((28, 28), np.float32)
    crop = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32)
    h, w = crop.shape
    s = 20.0 / max(h, w)
    crop = cv2.resize(crop, (max(1, round(w * s)), max(1, round(h * s))), interpolation=cv2.INTER_AREA)
    out = np.zeros((28, 28), np.float32)
    h, w = crop.shape
    y0, x0 = (28 - h) // 2, (28 - w) // 2
    out[y0:y0 + h, x0:x0 + w] = crop
    # centre by mass, as MNIST was prepared
    cy, cx = np.array(np.nonzero(out > 0.1)).mean(1) if (out > 0.1).any() else (14, 14)
    M = np.float32([[1, 0, 14 - cx], [0, 1, 14 - cy]])
    return np.clip(cv2.warpAffine(out, M, (28, 28)), 0, 1)


@lru_cache
def _model():
    import torch

    m = _net()
    m.load_state_dict(torch.load(WEIGHTS, map_location="cpu"))
    m.eval()
    return m


def classify(glyphs: list[np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """glyphs: list of 28x28 arrays. Returns (predicted digit, confidence); digit -1 means "not a digit"."""
    import torch

    if not glyphs:
        return np.array([], int), np.array([])
    x = torch.from_numpy(np.stack(glyphs)[:, None].astype(np.float32))
    x = (x - 0.1307) / 0.3081
    with torch.inference_mode():
        p = torch.softmax(_model()(x), 1).numpy()
    pred = p.argmax(1)
    return np.where(pred == NOT_A_DIGIT, -1, pred), p.max(1)
