"""Collect everything the comprehensive SHAP report needs into reports/shap_report.json.

Per deployed model: dataset, nested-CV comparison of all five algorithms, the deployed ensemble's metrics,
global SHAP (mean |SHAP| per feature and share per activity) and the worked patient/control examples.
Plus the clock score validation (CDT.v3), the heatmap validation (ParkinsonHW) and the memory score design.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from neurolens_ml.explain.biomarkers import describe  # noqa: E402
from neurolens_ml.explain.shap_explain import explain_one  # noqa: E402
from neurolens_ml.io.datasets import load_darwin  # noqa: E402
from neurolens_ml.models.final import ModelBundle  # noqa: E402
from neurolens_ml.explain.heatmap import heatmap  # noqa: E402
from neurolens_ml.features import proposal_pd as P  # noqa: E402
from neurolens_ml.features.proposal_pd import EXTRAS  # noqa: E402
from neurolens_ml.io.datasets import load_parkinsonhw  # noqa: E402
from neurolens_ml.memory import FLAG_BELOW, TARGETS  # noqa: E402

A = ROOT / "artifacts"
# Feature tables, to recompute the worked examples with the current explanation code.
_sp = P.table(load_parkinsonhw("spiral"), "spiral", extras=True)
_wv = P.table(load_parkinsonhw("wave"), "wave", extras=True).drop(columns="label")
_ypd = _sp.pop("label")
_pd = _sp.add_prefix("sp_").join(_wv.add_prefix("wv_"), how="inner")
_ad, _yad = load_darwin(tasks=(2, 24), feature_set="robust")
TABLES = {"pd": (_pd, _ypd.loc[_pd.index]), "ad": (_ad, _yad)}
extra = {f"sp_{k}" for k in EXTRAS["spiral"]} | {f"wv_{k}" for k in EXTRAS["wave"]}
out = {"models": {}}
for name in ("pd_plus", "pd_plus_spiral", "pd_proposal", "pd_proposal_spiral", "ad_proposal"):
    card_p = A / f"{name}.card.json"
    if not card_p.exists():
        continue
    card = json.loads(card_p.read_text())
    imp = pd.read_csv(A / f"{name}.importance.csv")
    rows = []
    for r in imp.itertuples():
        d = describe(r.feature)
        rows.append({"feature": r.feature, "mean_abs_shap": round(float(r.mean_abs_shap), 5), "biomarker": d["biomarker"],
                     "measure": d["measure"], "task": d["task"], "additional": r.feature in extra})
    share = imp.assign(task=[describe(f)["task"] for f in imp.feature]).groupby("task")["mean_abs_shap"].sum()
    saved = json.loads((A / f"{name}.examples.json").read_text())
    bundle = ModelBundle.load(A / f"{name}.joblib")
    X, _ = TABLES["ad" if name.startswith("ad") else "pd"]
    ex = {}
    for k, v in saved.items():
        e = explain_one(bundle, X.loc[v["subject"], bundle.features])
        e.pop("all_features", None)
        ex[k] = {"subject": v["subject"], **e}
    out["models"][name] = {
        "disease": card["disease"], "dataset": card["dataset"], "n": card["n"], "n_positive": card["n_positive"],
        "n_features": len(card["features"]), "validation": card["validation"], "all_models": card["all_models"],
        "deployed": {k: round(float(v), 3) for k, v in card["nested_cv"].items()}, "threshold": card["threshold"],
        "at_threshold": card["at_threshold_oof"], "importance": rows,
        "activity_share_pct": {k: round(100 * v / share.sum(), 1) for k, v in share.items()},
        "examples": ex,
    }

# Heatmap validation: share of each drawing highlighted per channel, PD vs healthy (ParkinsonHW).
hv = {}
for task in ("spiral", "wave"):
    recs = load_parkinsonhw(task)
    for ch in ("tremor", "slowness", "hesitation"):
        w = {c: float(c == ch) for c in ("tremor", "slowness", "hesitation")}
        vals = {lab: [heatmap(r, task, w)["hot_share"] for r in recs if r.meta["label"] == lab] for lab in (0, 1)}
        hv[f"{task}/{ch}"] = {"pd": round(float(np.mean(vals[1])), 3), "healthy": round(float(np.mean(vals[0])), 3)}
out["heatmap_validation"] = hv

out["clock"] = (ROOT / "reports" / "clock_features.md").read_text(encoding="utf-8")
import joblib  # noqa: E402
comp = joblib.load(A / "clock_composite.joblib")
ridge = comp["model"][-1]
out["clock_composite"] = {"cv": {k: round(float(v), 3) for k, v in comp["cv"].items()},
                          "coefficients": dict(zip(comp["features"], np.round(ridge.coef_, 3).tolist()))}
out["memory"] = {"targets": TARGETS, "flag_below": FLAG_BELOW}
(ROOT / "reports" / "shap_report.json").write_text(json.dumps(out, indent=2, default=float))
print("models:", list(out["models"]), "| heatmap:", hv)

# Render the shareable page: the template with this JSON embedded.
from datetime import date  # noqa: E402
out["generated"] = date.today().isoformat()
tpl = (ROOT / "reports" / "shap_report_template.html").read_text(encoding="utf-8")
payload = json.dumps(out, default=float).replace("</", "<\/")
(ROOT / "reports" / "shap_report.html").write_text(tpl.replace("__DATA__", payload), encoding="utf-8")
print("wrote reports/shap_report.html")
