"""Improvements 1 and 2 (1 Oct 2026): pool PaHaW with ParkinsonHW, and test on unseen people from another device.

Healthy-referenced normalisation: every feature is re-expressed relative to the healthy controls of the same
dataset (robust z: (x - median_HC) / IQR_HC). A phone and a tablet pen give different raw speeds and sizes; after
this step "2 IQR slower than healthy people on this device" means the same thing on both. The app will do the same
with each device's healthy reference, which is also how it will be calibrated in the field.
Reference statistics are always computed from training people only (or, for the external test, from a separate
calibration group of controls that is then excluded from testing).

1. Pooling: repeated 10-fold CV on ParkinsonHW spirals; does adding all 72 PaHaW spirals to each training fold help?
   Also the reverse (PaHaW folds, with ParkinsonHW added to training).
2. External test: train on all ParkinsonHW, test on PaHaW people never seen in training (and the reverse),
   with and without a 10-control calibration group.

Features: the deployed spiral set (14 proposal + 5 additional). Model: the deployed ensemble settings
(pd_plus_spiral best params) and logistic regression. Writes reports/pooling_external.md.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import RepeatedStratifiedKFold

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from neurolens_ml.features import proposal_pd as P  # noqa: E402
from neurolens_ml.io.datasets import load_pahaw, load_parkinsonhw  # noqa: E402
from neurolens_ml.models.evaluate import _scores, make_pipeline  # noqa: E402
from neurolens_ml.models.final import CANDIDATES  # noqa: E402

FEATS = P.feature_names("spiral") + P.EXTRAS["spiral"]


def models():
    ens = make_pipeline(clone(CANDIDATES["Ensemble"][0]), smote=False)
    ens.set_params(model__rf__max_depth=3, model__svm__C=2.0, model__xgb__max_depth=2)
    lr = make_pipeline(clone(CANDIDATES["LogReg"][0]), smote=False).set_params(model__C=0.2)
    return {"Ensemble": ens, "LogReg": lr}


def ref_stats(X, y):
    hc = X[y == 0]
    med = hc.median()
    iqr = (hc.quantile(0.75) - hc.quantile(0.25)).replace(0, np.nan)
    return med, iqr.fillna(hc.std().replace(0, 1.0)).fillna(1.0)


def norm(X, stats):
    med, iqr = stats
    return (X - med) / iqr


def table(recs):
    t = P.table(recs, "spiral", extras=True)
    return t[FEATS], t["label"].astype(int)


Xh, yh = table(load_parkinsonhw("spiral"))
Xp, yp = table(load_pahaw(1))
print(f"ParkinsonHW {len(yh)} ({yh.sum()} PD), PaHaW {len(yp)} ({yp.sum()} PD)", flush=True)
lines = ["# Pooling and external test (spiral, 19 features)", "",
         f"ParkinsonHW: {len(yh)} people ({yh.sum()} PD), finger on phone. PaHaW: {len(yp)} people ({yp.sum()} PD, "
         "tested ON medication), pen on tablet, pressure unused.", ""]


def summarise(folds):
    f = pd.DataFrame(folds)
    return {m: (f[m].mean(), f[m].std()) for m in ("accuracy", "auc", "sensitivity", "specificity")}


def fmt(s):
    return " | ".join(f"{s[m][0]:.3f} ± {s[m][1]:.3f}" for m in ("accuracy", "auc", "sensitivity", "specificity"))


# ---- 1. Pooling ---------------------------------------------------------------------------------------------
lines += ["## 1. Pooling (repeated 10-fold × 5 on the target dataset)", "",
          "| Target | Training data | Model | Accuracy | AUC | Sensitivity | Specificity |", "|---|---|---|---|---|---|---|"]
cv = RepeatedStratifiedKFold(n_splits=10, n_repeats=5, random_state=0)
for tname, (Xt, yt), (Xo, yo), oname in (("ParkinsonHW", (Xh, yh), (Xp, yp), "PaHaW"),
                                          ("PaHaW", (Xp, yp), (Xh, yh), "ParkinsonHW")):
    other_n = norm(Xo, ref_stats(Xo, yo))
    for mname, model in models().items():
        res = {"own only": [], f"own + {oname} (normalised)": [], f"own + {oname} (raw, no normalisation)": []}
        for tr, te in cv.split(Xt, yt):
            st = ref_stats(Xt.iloc[tr], yt.iloc[tr])
            Xtr, Xte = norm(Xt.iloc[tr], st), norm(Xt.iloc[te], st)
            p = clone(model).fit(Xtr, yt.iloc[tr]).predict_proba(Xte)[:, 1]
            res["own only"].append(_scores(yt.iloc[te].to_numpy(), p))
            m = clone(model).fit(pd.concat([Xtr, other_n]), pd.concat([yt.iloc[tr], yo]))
            res[f"own + {oname} (normalised)"].append(_scores(yt.iloc[te].to_numpy(), m.predict_proba(Xte)[:, 1]))
            m = clone(model).fit(pd.concat([Xt.iloc[tr], Xo]), pd.concat([yt.iloc[tr], yo]))
            res[f"own + {oname} (raw, no normalisation)"].append(
                _scores(yt.iloc[te].to_numpy(), m.predict_proba(Xt.iloc[te])[:, 1]))
        for k, v in res.items():
            lines.append(f"| {tname} | {k} | {mname} | {fmt(summarise(v))} |".replace(" ± ", " ± "))
        print("\n".join(lines[-3:]), flush=True)

# ---- 2. External test -------------------------------------------------------------------------------------------
lines += ["", "## 2. External test (train on one dataset, test on unseen people from the other)", "",
          "Calibrated: 10 healthy people from the test dataset are used only to set its healthy reference and are "
          "left out of the test; repeated 30 times with different calibration groups.", "",
          "| Train → test | Calibration | Model | Accuracy | AUC | Sensitivity | Specificity |", "|---|---|---|---|---|---|---|"]
rng = np.random.default_rng(0)
for (Xa, ya, an), (Xb, yb, bn) in (((Xh, yh, "ParkinsonHW"), (Xp, yp, "PaHaW")), ((Xp, yp, "PaHaW"), (Xh, yh, "ParkinsonHW"))):
    for mname, model in models().items():
        raw = clone(model).fit(Xa, ya)
        s = _scores(yb.to_numpy(), raw.predict_proba(Xb)[:, 1])
        lines.append(f"| {an} → {bn} | none (raw features) | {mname} | " +
                     " | ".join(f"{s[m]:.3f}" for m in ("accuracy", "auc", "sensitivity", "specificity")) + " |")
        fitted = clone(model).fit(norm(Xa, ref_stats(Xa, ya)), ya)
        runs = []
        hc_idx = np.flatnonzero(yb.to_numpy() == 0)
        for _ in range(30):
            cal = rng.choice(hc_idx, 10, replace=False)
            test = np.setdiff1d(np.arange(len(yb)), cal)
            st = ref_stats(Xb.iloc[cal], yb.iloc[cal])
            p = fitted.predict_proba(norm(Xb.iloc[test], st))[:, 1]
            runs.append(_scores(yb.iloc[test].to_numpy(), p))
        lines.append(f"| {an} → {bn} | 10 healthy people | {mname} | {fmt(summarise(runs))} |")
        print("\n".join(lines[-2:]), flush=True)

(ROOT / "reports" / "pooling_external.md").write_text("\n".join(lines), encoding="utf-8")
print("saved reports/pooling_external.md")
