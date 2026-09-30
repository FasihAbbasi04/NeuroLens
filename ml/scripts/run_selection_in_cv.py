"""Improvement 3 (1 Oct 2026): choose the additional measures inside nested cross-validation.

The deployed PD models add 5 measures per task that were picked by looking at the whole ParkinsonHW dataset,
which can make their accuracy optimistic. Here the 14 proposal features per task are always kept, and the inner
cross-validation picks how many of the earlier candidate measures to add (k = 0, 5 or all) and which ones, from
the training folds only. The outer 10-fold x 3 score is therefore an honest estimate of the whole procedure.
Also reports how often each candidate was chosen across outer folds. Writes reports/selection_in_cv.md.
"""
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from imblearn.pipeline import Pipeline
from sklearn.base import clone
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GridSearchCV, RepeatedStratifiedKFold, StratifiedKFold
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from neurolens_ml.config import RANDOM_STATE  # noqa: E402
from neurolens_ml.features import proposal_pd as P  # noqa: E402
from neurolens_ml.features.kinematics import extract_features  # noqa: E402
from neurolens_ml.io.datasets import load_parkinsonhw  # noqa: E402
from neurolens_ml.models.evaluate import _scores  # noqa: E402
from neurolens_ml.models.final import CANDIDATES  # noqa: E402
from neurolens_ml.models.select import KeepPlusBestK  # noqa: E402

# Earlier measures that are not already (near-)duplicates of a proposal feature.
CANDIDATE_EXTRAS = {
    "spiral": ["speed_cv", "velocity_peaks_per_s", "n_strokes", "pause_rate", "path_length_mm", "width_mm",
               "height_mm", "spiral_growth_mm_per_turn", "spiral_turns", "tremor_band_power"],
    "wave": ["speed_cv", "velocity_peaks_per_s", "n_strokes", "pause_rate", "path_length_mm", "width_mm",
             "height_mm", "tremor_band_power", "line_residual_rms_mm"],
}


def task_table(task):
    rows = []
    for r in load_parkinsonhw(task):
        old = extract_features(r, spiral=task == "spiral")
        rows.append({**P.extract(r, task), **{f"x_{k}": old.get(k, np.nan) for k in CANDIDATE_EXTRAS[task]},
                     "subject": r.meta["subject"], "label": r.meta["label"]})
    return pd.DataFrame(rows).set_index("subject")


sp, wv = task_table("spiral"), task_table("wave")
y_all = sp.pop("label")
wv = wv.drop(columns="label")
datasets = {
    "spiral + wave": (sp.add_prefix("sp_").join(wv.add_prefix("wv_"), how="inner")),
    "spiral only": sp.add_prefix("sp_"),
}
lines = ["# Additional measures chosen inside nested cross-validation", "",
         "Proposal features always kept; inner 5-fold CV chooses k ∈ {0, 5, all} extra measures (ANOVA F on training "
         "folds) together with the ensemble settings; outer stratified 10-fold × 3 repeats.", ""]
for dname, X in datasets.items():
    y = y_all.loc[X.index].astype(int)
    keep = [i for i, c in enumerate(X.columns) if not c.split("_", 1)[1].startswith("x_")]
    n_extra = X.shape[1] - len(keep)
    pipe = Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler()),
                     ("select", KeepPlusBestK(keep=keep)), ("model", clone(CANDIDATES["Ensemble"][0]))])
    grid = {"select__k": [0, 5, n_extra], "model__rf__max_depth": [3, None], "model__svm__C": [0.5, 2.0],
            "model__xgb__max_depth": [2]}
    outer = RepeatedStratifiedKFold(n_splits=10, n_repeats=3, random_state=RANDOM_STATE)
    folds, ks, picked = [], Counter(), Counter()
    Xv, yv = X.to_numpy(float), y.to_numpy()
    for i, (tr, te) in enumerate(outer.split(Xv, yv)):
        s = GridSearchCV(pipe, grid, scoring="roc_auc", cv=StratifiedKFold(5, shuffle=True, random_state=RANDOM_STATE),
                         n_jobs=1).fit(Xv[tr], yv[tr])
        folds.append(_scores(yv[te], s.predict_proba(Xv[te])[:, 1]))
        k = s.best_params_["select__k"]
        ks[k] += 1
        sup = s.best_estimator_.named_steps["select"].support_
        picked.update(c for j, c in enumerate(X.columns) if j in set(sup) and j not in set(keep))
        print(f"{dname} fold {i + 1}/30: auc {folds[-1]['auc']:.3f}, k={k}", flush=True)
    f = pd.DataFrame(folds)
    lines += [f"## {dname} ({len(keep)} proposal features + {n_extra} candidates, n = {len(y)})", "",
              "| Accuracy | AUC | Sensitivity | Specificity |", "|---|---|---|---|",
              "| " + " | ".join(f"{f[m].mean():.3f} ± {f[m].std():.3f}" for m in ("accuracy", "auc", "sensitivity", "specificity")) + " |",
              "", "Extra measures chosen (k) across the 30 outer folds: " + ", ".join(f"k={k}: {n}" for k, n in sorted(ks.items())),
              "", "How often each candidate was chosen: " +
              ", ".join(f"{c} {n}/30" for c, n in picked.most_common()), ""]
    print("\n".join(lines[-9:]), flush=True)
(ROOT / "reports" / "selection_in_cv.md").write_text("\n".join(lines), encoding="utf-8")
print("saved reports/selection_in_cv.md")
