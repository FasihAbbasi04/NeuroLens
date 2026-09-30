"""Model selection with nested CV, final training, and the saved model bundle (M9).

Nested CV: the inner 5-fold GridSearch picks hyperparameters; the outer repeated
10-fold only scores. The reported numbers are therefore not tuned on the data
they are measured on. The final model is refit on all data with the same search.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, RepeatedStratifiedKFold, StratifiedKFold
from sklearn.svm import SVC
from xgboost import XGBClassifier

from ..config import RANDOM_STATE
from .evaluate import _scores, make_pipeline

CANDIDATES = {
    "LogReg": (LogisticRegression(max_iter=5000, class_weight="balanced"),
               {"model__C": [0.05, 0.2, 1.0], "model__penalty": ["l2"]}),
    "RandomForest": (RandomForestClassifier(n_estimators=300, class_weight="balanced",
                                            random_state=RANDOM_STATE, n_jobs=-1),
                     {"model__max_depth": [3, None], "model__min_samples_leaf": [1, 3]}),
    "XGBoost": (XGBClassifier(n_estimators=200, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
                              eval_metric="logloss", random_state=RANDOM_STATE, n_jobs=-1),
                {"model__max_depth": [2, 3], "model__min_child_weight": [1, 3]}),
    "SVM": (SVC(kernel="rbf", gamma="scale", probability=True, class_weight="balanced", random_state=RANDOM_STATE),
            {"model__C": [0.5, 1.0, 2.0]}),
    # The proposal's classifier (V3 section 3.4): soft-voting ensemble of RF, SVM and XGBoost.
    "Ensemble": (VotingClassifier(voting="soft", estimators=[
        ("rf", RandomForestClassifier(n_estimators=300, class_weight="balanced", random_state=RANDOM_STATE, n_jobs=-1)),
        ("svm", SVC(kernel="rbf", gamma="scale", probability=True, class_weight="balanced", random_state=RANDOM_STATE)),
        ("xgb", XGBClassifier(n_estimators=200, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
                              eval_metric="logloss", random_state=RANDOM_STATE, n_jobs=-1)),
    ]), {"model__rf__max_depth": [3, None], "model__svm__C": [0.5, 2.0], "model__xgb__max_depth": [2, 3]}),
}


def _search(name, smote):
    model, grid = CANDIDATES[name]
    inner = StratifiedKFold(5, shuffle=True, random_state=RANDOM_STATE)
    return GridSearchCV(make_pipeline(clone(model), smote), grid, scoring="roc_auc", cv=inner, n_jobs=1)


def nested_cv(X: pd.DataFrame, y: pd.Series, smote=False, n_repeats=3):
    """Returns (summary per model, out-of-fold probabilities per model averaged over repeats)."""
    Xv, yv = X.to_numpy(float), y.to_numpy(int)
    outer = RepeatedStratifiedKFold(n_splits=10, n_repeats=n_repeats, random_state=RANDOM_STATE)
    summary, oof = [], {}
    for name in CANDIDATES:
        folds, probs, counts = [], np.zeros(len(yv)), np.zeros(len(yv))
        for tr, te in outer.split(Xv, yv):
            s = _search(name, smote).fit(Xv[tr], yv[tr])
            p = s.predict_proba(Xv[te])[:, 1]
            probs[te] += p
            counts[te] += 1
            folds.append(_scores(yv[te], p))
        f = pd.DataFrame(folds)
        summary.append({"model": name, **{m: f[m].mean() for m in f}, **{m + "_sd": f[m].std() for m in f}})
        oof[name] = probs / counts
    return pd.DataFrame(summary).set_index("model"), oof


def choose_threshold(y, prob, min_sensitivity=0.80):
    """Screening threshold: the highest specificity among thresholds with sensitivity >= target."""
    best = (0.5, -1.0)
    for thr in np.unique(np.round(prob, 3)):
        pred = prob >= thr
        sens = pred[y == 1].mean()
        spec = (~pred[y == 0]).mean()
        if sens >= min_sensitivity and spec > best[1]:
            best = (float(thr), float(spec))
    return best[0]


@dataclass
class ModelBundle:
    name: str                      # e.g. "pd_spiral_wave"
    disease: str                   # "PD" or "AD"
    algorithm: str
    pipeline: object
    features: list
    threshold: float
    healthy_reference: pd.DataFrame  # per-feature quantiles in healthy training subjects
    background: np.ndarray          # transformed training sample for SHAP
    metrics: dict
    dataset: str
    trained_at: str = field(default_factory=lambda: dt.datetime.now().isoformat(timespec="seconds"))
    version: str = "0.1.0"

    def save(self, path):
        joblib.dump(self, path)

    @staticmethod
    def load(path) -> "ModelBundle":
        return joblib.load(path)

    def transform(self, X: pd.DataFrame) -> np.ndarray:
        """Everything before the classifier (impute + scale), used by SHAP."""
        Z = X[self.features].to_numpy(float)
        for step_name, step in self.pipeline.steps[:-1]:
            if step_name != "smote":
                Z = step.transform(Z)
        return Z

    @property
    def model(self):
        return self.pipeline.steps[-1][1]


def train_final(name, disease, X, y, dataset, smote=False, n_repeats=3, prefer=None) -> tuple[ModelBundle, pd.DataFrame]:
    summary, oof = nested_cv(X, y, smote=smote, n_repeats=n_repeats)
    # Pick by AUC; LogReg wins ties within 0.01 because it is the easiest to explain.
    best = prefer or summary["auc"].idxmax()
    if prefer is None and summary.loc["LogReg", "auc"] >= summary.loc[best, "auc"] - 0.01:
        best = "LogReg"
    search = _search(best, smote).fit(X.to_numpy(float), y.to_numpy(int))
    thr = choose_threshold(y.to_numpy(int), oof[best])
    healthy = X[y == 0]
    ref = healthy.quantile([0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95])
    oof_pred = oof[best] >= thr
    yv = y.to_numpy(int)
    metrics = {
        "nested_cv": summary.loc[best].to_dict(),
        "all_models": summary[["accuracy", "auc", "sensitivity", "specificity"]].round(3).to_dict(orient="index"),
        "best_params": search.best_params_,
        "threshold": thr,
        "at_threshold_oof": {"sensitivity": float(oof_pred[yv == 1].mean()),
                             "specificity": float((~oof_pred[yv == 0]).mean())},
        "n": int(len(y)), "n_positive": int(y.sum()),
    }
    bundle = ModelBundle(name=name, disease=disease, algorithm=best, pipeline=search.best_estimator_,
                         features=list(X.columns), threshold=thr, healthy_reference=ref,
                         background=np.empty(0), metrics=metrics, dataset=dataset)
    bundle.background = bundle.transform(X)
    return bundle, summary
