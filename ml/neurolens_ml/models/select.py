"""Feature selection that lives inside the pipeline, so it only ever sees training folds."""
from __future__ import annotations

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_selection import f_classif


class KeepPlusBestK(BaseEstimator, TransformerMixin):
    """Always keep the columns in `keep`; add the k best of the remaining columns by ANOVA F-score.

    Used to keep all proposal features and let cross-validation decide how many additional measures help,
    instead of choosing them by hand after looking at the whole dataset.
    """

    def __init__(self, keep=(), k=0):
        self.keep = keep
        self.k = k

    def fit(self, X, y):
        X = np.asarray(X, float)
        keep = np.asarray(self.keep, int)
        rest = np.setdiff1d(np.arange(X.shape[1]), keep)
        chosen = np.array([], int)
        if self.k and len(rest):
            f, _ = f_classif(X[:, rest], y)
            f = np.nan_to_num(f, nan=-1.0)
            chosen = rest[np.argsort(-f)[: min(self.k, len(rest))]]
        self.support_ = np.sort(np.r_[keep, chosen]).astype(int)
        return self

    def transform(self, X):
        return np.asarray(X, float)[:, self.support_]
