"""Per-person and global SHAP explanations (M11).

Contributions are in log-odds of the disease class, computed on the model's own
input (after imputation and scaling). Each is paired with the person's raw value
and where that value falls among healthy training subjects.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import shap

from ..models.final import ModelBundle
from .biomarkers import describe


def _explainer(bundle: ModelBundle):
    model = bundle.model
    if hasattr(model, "coef_"):
        return shap.LinearExplainer(model, bundle.background)
    return shap.TreeExplainer(model)


def shap_values(bundle: ModelBundle, X: pd.DataFrame) -> np.ndarray:
    exp = _explainer(bundle)
    sv = exp.shap_values(bundle.transform(X))
    if isinstance(sv, list):  # older API: one array per class
        sv = sv[1]
    sv = np.asarray(sv)
    if sv.ndim == 3:  # (n, features, classes)
        sv = sv[:, :, 1]
    return sv


def healthy_percentile(bundle: ModelBundle, feature: str, value: float) -> float | None:
    ref = bundle.healthy_reference[feature].dropna()
    if not np.isfinite(value) or ref.empty:
        return None
    qs, vals = ref.index.to_numpy(float), ref.to_numpy(float)
    order = np.argsort(vals)
    return float(np.interp(value, vals[order], qs[order], left=0.0, right=1.0) * 100)


def band(pct: float | None) -> str:
    if pct is None:
        return "unknown"
    if pct >= 90:
        return "high"
    if pct <= 10:
        return "low"
    return "typical"


def risk_level(prob: float, threshold: float) -> str:
    if prob >= threshold:
        return "Elevated"
    if prob >= threshold * 0.6:
        return "Moderate"
    return "Low"


def explain_one(bundle: ModelBundle, x: pd.Series | dict, top_k: int = 3) -> dict:
    """Risk and the top-k biomarkers for one person."""
    X = pd.DataFrame([x])[bundle.features].astype(float)
    prob = float(bundle.pipeline.predict_proba(X.to_numpy(float))[0, 1])
    sv = shap_values(bundle, X)[0]
    order = np.argsort(-np.abs(sv))
    items = []
    for i in order[:top_k]:
        f = bundle.features[i]
        val = float(X.iloc[0, i])
        pct = healthy_percentile(bundle, f, val)
        d = describe(f)
        where = {"high": "higher than 90% of healthy people", "low": "lower than 90% of healthy people",
                 "typical": "within the healthy range", "unknown": "not measured"}[band(pct)]
        items.append({
            "feature": f, **d,
            "summary": f"{d['biomarker']}: {d['measure']} in the {d['task']} task is {where}, which {'raises' if sv[i] > 0 else 'lowers'} the risk estimate.",
            "value": None if not np.isfinite(val) else round(val, 4),
            "healthy_percentile": None if pct is None else round(pct),
            "band": band(pct), "shap": round(float(sv[i]), 4),
            "effect": "raises risk" if sv[i] > 0 else "lowers risk",
        })
    return {
        "disease": bundle.disease, "model": bundle.name, "algorithm": bundle.algorithm,
        "probability": round(prob, 3), "threshold": round(bundle.threshold, 3),
        "level": risk_level(prob, bundle.threshold), "top_biomarkers": items,
        "disclaimer": "Screening result only. This is not a diagnosis. Please consult a doctor.",
    }


def global_importance(bundle: ModelBundle, X: pd.DataFrame) -> pd.DataFrame:
    sv = shap_values(bundle, X[bundle.features])
    imp = pd.DataFrame({"feature": bundle.features, "mean_abs_shap": np.abs(sv).mean(0)})
    imp[["biomarker", "task"]] = [(describe(f)["biomarker"], describe(f)["task"]) for f in imp.feature]
    return imp.sort_values("mean_abs_shap", ascending=False).reset_index(drop=True)


def save_summary_plot(bundle: ModelBundle, X: pd.DataFrame, path, max_display=12):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    sv = shap_values(bundle, X[bundle.features])
    names = [f"{describe(f)['measure']} ({describe(f)['task']})" for f in bundle.features]
    shap.summary_plot(sv, bundle.transform(X), feature_names=names, max_display=max_display, show=False)
    plt.title(f"{bundle.disease} model ({bundle.algorithm}): feature impact", fontsize=11)
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()
