"""Clock score model: standardised backbone embedding -> multinomial logistic regression over scores 0-5."""
from __future__ import annotations

from dataclasses import dataclass, field

import joblib
import numpy as np
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from . import SCORE_LABELS
from .embed import BACKBONE, embed_images

IMPAIRED_MAX_SCORE = 3  # 0-3 = impaired clock, 4-5 = normal (NHATS convention)


def make_model(C: float = 0.05) -> Pipeline:
    return Pipeline([
        ("scale", StandardScaler()),
        ("model", LogisticRegression(C=C, max_iter=3000, class_weight="balanced")),
    ])


@dataclass
class ClockScorer:
    pipeline: Pipeline
    backbone: str = BACKBONE
    metrics: dict = field(default_factory=dict)
    version: str = "0.1.0"

    def save(self, path):
        joblib.dump(self, path)

    @staticmethod
    def load(path) -> "ClockScorer":
        return joblib.load(path)

    def predict_embeddings(self, E: np.ndarray) -> np.ndarray:
        """Probabilities over all 6 scores (columns 0-5), even if a class was absent in training."""
        p = self.pipeline.predict_proba(E)
        full = np.zeros((len(E), 6))
        full[:, self.pipeline.classes_] = p
        return full

    def score_image(self, img: Image.Image) -> dict:
        p = self.predict_embeddings(embed_images([img]))[0]
        score = int(p.argmax())
        return {
            "score": score,
            "label": SCORE_LABELS[score],
            "expected_score": round(float((p * np.arange(6)).sum()), 2),
            "probabilities": [round(float(v), 3) for v in p],
            "impaired_probability": round(float(p[: IMPAIRED_MAX_SCORE + 1].sum()), 3),
        }
