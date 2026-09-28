"""Leak-free cross-validation for small tabular datasets (PRD section 11).

Imputation, scaling and SMOTE all live inside an imblearn Pipeline, so they are
fit on training folds only. Scores are reported per fold as mean ± SD.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, f1_score, recall_score, roc_auc_score)
from sklearn.model_selection import RepeatedStratifiedKFold, StratifiedKFold
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from xgboost import XGBClassifier

from ..config import RANDOM_STATE


def make_models() -> dict:
    return {
        "LogReg": LogisticRegression(C=0.5, max_iter=5000, class_weight="balanced"),
        "RandomForest": RandomForestClassifier(n_estimators=500, min_samples_leaf=2,
                                               class_weight="balanced", random_state=RANDOM_STATE, n_jobs=-1),
        "SVM-RBF": SVC(C=1.0, gamma="scale", probability=True, class_weight="balanced", random_state=RANDOM_STATE),
        "XGBoost": XGBClassifier(n_estimators=300, max_depth=3, learning_rate=0.05, subsample=0.8,
                                 colsample_bytree=0.8, eval_metric="logloss", random_state=RANDOM_STATE, n_jobs=-1),
    }


def make_pipeline(model, smote: bool) -> Pipeline:
    steps = [("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]
    if smote:
        steps.append(("smote", SMOTE(random_state=RANDOM_STATE, k_neighbors=3)))
    steps.append(("model", model))
    return Pipeline(steps)


def _scores(y, prob, thr=0.5):
    pred = (prob >= thr).astype(int)
    return {
        "accuracy": accuracy_score(y, pred),
        "sensitivity": recall_score(y, pred, pos_label=1, zero_division=0),
        "specificity": recall_score(y, pred, pos_label=0, zero_division=0),
        "f1": f1_score(y, pred, zero_division=0),
        "auc": roc_auc_score(y, prob) if len(np.unique(y)) > 1 else np.nan,
    }


def cross_validate(X: pd.DataFrame, y: pd.Series, smote: bool = True, n_splits: int = 10,
                   n_repeats: int = 5, models: dict | None = None) -> pd.DataFrame:
    """Repeated stratified k-fold. Returns one row per model with mean and SD of each metric."""
    models = models or make_models()
    cv = RepeatedStratifiedKFold(n_splits=n_splits, n_repeats=n_repeats, random_state=RANDOM_STATE)
    rows = []
    Xv, yv = X.to_numpy(float), y.to_numpy(int)
    for name, model in models.items():
        fold_scores = []
        for tr, te in cv.split(Xv, yv):
            pipe = make_pipeline(model, smote)
            pipe.fit(Xv[tr], yv[tr])
            fold_scores.append(_scores(yv[te], pipe.predict_proba(Xv[te])[:, 1]))
        fs = pd.DataFrame(fold_scores)
        row = {"model": name}
        for m in fs.columns:
            row[m] = fs[m].mean()
            row[m + "_sd"] = fs[m].std()
        rows.append(row)
    return pd.DataFrame(rows).set_index("model")


def external_test(X_train, y_train, X_test, y_test, smote: bool = True, models: dict | None = None) -> pd.DataFrame:
    """Train on one dataset, test on another (cross-dataset generalisation, E6)."""
    models = models or make_models()
    rows = []
    for name, model in models.items():
        pipe = make_pipeline(model, smote)
        pipe.fit(X_train.to_numpy(float), y_train.to_numpy(int))
        rows.append({"model": name, **_scores(y_test.to_numpy(int), pipe.predict_proba(X_test.to_numpy(float))[:, 1])})
    return pd.DataFrame(rows).set_index("model")


def fmt(df: pd.DataFrame, metrics=("accuracy", "sensitivity", "specificity", "f1", "auc")) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    for m in metrics:
        out[m] = [f"{a:.3f} ± {s:.3f}" if f"{m}_sd" in df else f"{a:.3f}"
                  for a, s in zip(df[m], df.get(f"{m}_sd", df[m]))]
    return out
