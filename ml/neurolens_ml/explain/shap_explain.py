"""Per-person and global SHAP explanations (M11).

SHAP values are computed on the model's own input (after imputation and scaling).
Units depend on the model: logistic regression (PD) -> log-odds of disease;
random forest (AD) -> probability of disease. In both cases
    base value + sum(SHAP values) = the model's output for this person,
so each feature's SHAP value is its share of the distance from the average person.
Per-activity contributions are the sum of SHAP values of that activity's features.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import shap

from ..models.final import ModelBundle
from .biomarkers import describe


ENSEMBLE_BACKGROUND = 60  # training rows used as the SHAP background for the ensemble


def _is_ensemble(bundle: ModelBundle) -> bool:
    return hasattr(bundle.model, "estimators_") and hasattr(bundle.model, "voting")


def _explainer(bundle: ModelBundle):
    model = bundle.model
    if _is_ensemble(bundle):
        # Model-agnostic, exactly additive SHAP on the ensemble's own probability of disease.
        rng = np.random.default_rng(0)
        bg = bundle.background
        bg = bg[rng.choice(len(bg), min(ENSEMBLE_BACKGROUND, len(bg)), replace=False)]
        return shap.PermutationExplainer(lambda Z: model.predict_proba(Z)[:, 1], shap.maskers.Independent(bg))
    if hasattr(model, "coef_"):
        return shap.LinearExplainer(model, bundle.background)
    return shap.TreeExplainer(model)


def _shap_on_z(bundle: ModelBundle, Z: np.ndarray) -> tuple[np.ndarray, float]:
    """SHAP values for the disease class on already-transformed input, and the base value."""
    exp = _explainer(bundle)
    if _is_ensemble(bundle):
        ex = exp(Z, max_evals=max(2 * Z.shape[1] + 1, 500), silent=True)
        return np.asarray(ex.values), float(np.atleast_1d(ex.base_values)[0])
    sv = exp.shap_values(Z)
    if isinstance(sv, list):  # older API: one array per class
        sv = sv[1]
    sv = np.asarray(sv)
    if sv.ndim == 3:  # (n, features, classes)
        sv = sv[:, :, 1]
    base = np.atleast_1d(exp.expected_value)
    return sv, float(base[-1])


def shap_values(bundle: ModelBundle, X: pd.DataFrame) -> np.ndarray:
    return _shap_on_z(bundle, bundle.transform(X))[0]


def shap_units(bundle: ModelBundle) -> str:
    return "log-odds" if hasattr(bundle.model, "coef_") and not _is_ensemble(bundle) else "probability"


def clip_to_training(bundle: ModelBundle, Z: np.ndarray) -> tuple[np.ndarray, list[int]]:
    """Clip each (scaled) feature to the range seen in training.

    Linear models extrapolate without limit, so one drawing far outside the training data (e.g. a mouse
    drawing) could otherwise dominate the result. Returns the clipped input and the clipped columns.
    """
    lo, hi = bundle.background.min(0), bundle.background.max(0)
    span = np.maximum(hi - lo, 1e-9)
    out = [i for i in range(Z.shape[1]) if Z[0, i] < lo[i] - 0.05 * span[i] or Z[0, i] > hi[i] + 0.05 * span[i]]
    return np.clip(Z, lo, hi), out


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


TASK_ORDER = ["spiral", "wave", "lines", "line drawing", "clock drawing", "memory"]
# If this many measurements fall outside the training range, the drawing is too unlike the training data
# for the risk level to mean anything, so the result is reported as Inconclusive instead.
MAX_OUT_OF_RANGE = 3
# Measures that mostly reflect the template's size and shape (the app's spiral and wave templates differ slightly
# from ParkinsonHW's). They are still capped to the training range, but they do not count towards Inconclusive,
# which is meant to catch unusual movement (mouse input, many finger lifts), not template differences.
TEMPLATE_DEPENDENT = {"sp_spiral_turns", "sp_spiral_growth_mm_per_turn", "wv_height_mm"}


def _feature_row(bundle, f, val, sv_i, clipped):
    pct = healthy_percentile(bundle, f, val)
    d = describe(f)
    b, up = band(pct), sv_i > 0
    if b == "high":
        where = "higher than in 9 out of 10 healthy people"
    elif b == "low":
        where = "lower than in 9 out of 10 healthy people"
    elif b == "typical":
        where = f"in the normal range, a little {'above' if pct >= 50 else 'below'} the healthy average"
    else:
        where = "could not be measured"
    effect = ("so it raised your score" if up else "so it lowered your score") if b in ("high", "low") else \
             ("so it nudged your score up slightly" if up else "so it nudged your score down slightly")
    return {
        "feature": f, **d,
        "summary": f"{d['biomarker']} \u2014 {d['measure']} ({d['task']}): {where}, {effect}.",
        "value": None if not np.isfinite(val) else round(val, 4),
        "healthy_percentile": None if pct is None else round(pct),
        "band": band(pct), "shap": round(float(sv_i), 4),
        "effect": "raises risk" if sv_i > 0 else "lowers risk",
        "out_of_range": clipped,
    }


def explain_one(bundle: ModelBundle, x: pd.Series | dict, top_k: int = 3) -> dict:
    """Risk, per-activity contributions, the top-k biomarkers and every feature's SHAP value for one person."""
    X = pd.DataFrame([x])[bundle.features].astype(float)
    Z, clipped = clip_to_training(bundle, bundle.transform(X))
    prob = float(bundle.model.predict_proba(Z)[0, 1])
    sv, base = _shap_on_z(bundle, Z)
    sv = sv[0]
    order = np.argsort(-np.abs(sv))
    rows = [_feature_row(bundle, bundle.features[i], float(X.iloc[0, i]), sv[i], i in clipped) for i in order]

    total_abs = float(np.abs(sv).sum()) or 1.0
    by_task = {}
    for r in rows:
        t = by_task.setdefault(r["task"], {"task": r["task"], "shap_sum": 0.0, "abs_sum": 0.0, "n_features": 0})
        t["shap_sum"] += r["shap"]
        t["abs_sum"] += abs(r["shap"])
        t["n_features"] += 1
    tasks = []
    for name in sorted(by_task, key=lambda k: TASK_ORDER.index(k) if k in TASK_ORDER else 99):
        t = by_task[name]
        share = round(100 * t["abs_sum"] / total_abs)
        effect = "raised" if t["shap_sum"] > 0 else "lowered"
        top = max((r for r in rows if r["task"] == name), key=lambda r: abs(r["shap"]))
        tasks.append({**t, "shap_sum": round(t["shap_sum"], 4), "abs_sum": round(t["abs_sum"], 4),
                      "share_pct": share, "effect": "raises risk" if t["shap_sum"] > 0 else "lowers risk",
                      "main_feature": top["measure"],
                      "summary": f"Your {name} drawing {effect} the score and accounts for {share}% of the "
                                 f"explanation, mainly through {top['measure']}."})
    notes = []
    level = risk_level(prob, bundle.threshold)
    reliability = "ok"
    if clipped:
        measures = sorted({describe(bundle.features[i])["measure"] for i in clipped})
        tasks_hit = sorted({describe(bundle.features[i])["task"] for i in clipped})
        if sum(bundle.features[i] not in TEMPLATE_DEPENDENT for i in clipped) >= MAX_OUT_OF_RANGE:
            level, reliability = "Inconclusive", "out_of_range"
            notes.append(f"Your {' and '.join(tasks_hit)} drawing{'s were' if len(tasks_hit) > 1 else ' was'} very different "
                         "from the drawings this model learned from (" + ", ".join(measures) + "). This often happens when "
                         "the finger is lifted several times or a mouse is used. Please redo "
                         + ("these tasks" if len(tasks_hit) > 1 else "this task") + " in one smooth, continuous movement. "
                         f"The score ({round(prob * 100)}/100) is shown for reference only: outside the range the model "
                         "learned from, it is not reliable enough to call the result low or elevated.")
        else:
            reliability = "partly_out_of_range"
            notes.append("A few measurements were outside the range the model was trained on and were capped ("
                         + ", ".join(measures) + "). Treat this result with some caution.")
    return {
        "disease": bundle.disease, "model": bundle.name, "algorithm": bundle.algorithm,
        "probability": round(prob, 3), "threshold": round(bundle.threshold, 3),
        "level": level, "reliability": reliability,
        "shap_units": shap_units(bundle), "base_value": round(base, 4),
        "model_output": round(base + float(sv.sum()), 4),
        "by_task": tasks,
        "top_biomarkers": rows[:top_k],
        "all_features": rows,
        "out_of_range": [bundle.features[i] for i in clipped],
        "notes": notes,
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
