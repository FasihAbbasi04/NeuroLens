"""Are the reported accuracies real? Checks for the deployed models.

1. Duplicates: each person appears once (no subject on both sides of a split).
2. Single-feature AUCs: a feature that alone separates the classes almost perfectly hints at leakage.
3. Permutation test: the same pipeline on shuffled labels must fall to chance (AUC ~0.5).
4. 95% confidence intervals: out-of-fold predictions from 10-fold x 10 repeats, bootstrap over people.
Writes reports/sanity_checks.md.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold, permutation_test_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from neurolens_ml.features import proposal_pd as P  # noqa: E402
from neurolens_ml.io.datasets import load_darwin, load_parkinsonhw  # noqa: E402
from neurolens_ml.models.final import ModelBundle  # noqa: E402

rng = np.random.default_rng(0)
sp = P.table(load_parkinsonhw("spiral"), "spiral", extras=True)
wv = P.table(load_parkinsonhw("wave"), "wave", extras=True).drop(columns="label")
y_pd = sp.pop("label")
X_pd = sp.add_prefix("sp_").join(wv.add_prefix("wv_"), how="inner")
y_pd = y_pd.loc[X_pd.index]
X_ad, y_ad = load_darwin(tasks=(2, 24), feature_set="robust")

lines = ["# Sanity checks on the deployed models", ""]
for name, X, y in (("pd_plus", X_pd, y_pd), ("ad_proposal", X_ad, y_ad)):
    b = ModelBundle.load(ROOT / "artifacts" / f"{name}.joblib")
    X = X[b.features]
    lines += [f"## {name} (n = {len(y)}, {int(y.sum())} patients, {X.shape[1]} features)", ""]
    dup_rows = int(X.round(6).duplicated().sum())
    lines.append(f"- Duplicate subjects / identical rows: **{X.index.duplicated().sum()} / {dup_rows}**")
    single = {f: roc_auc_score(y, X[f].fillna(X[f].median())) for f in X.columns}
    single = {f: max(a, 1 - a) for f, a in single.items()}
    top = sorted(single.items(), key=lambda kv: -kv[1])[:5]
    lines.append("- Strongest single features (AUC alone): " + ", ".join(f"{f} {a:.2f}" for f, a in top))
    model = clone(b.pipeline)
    score, perm, p = permutation_test_score(model, X, y, cv=StratifiedKFold(10, shuffle=True, random_state=0),
                                            scoring="roc_auc", n_permutations=100, random_state=0, n_jobs=-1)
    lines.append(f"- Permutation test (100 shuffles): real AUC {score:.3f}; shuffled labels AUC "
                 f"{perm.mean():.3f} ± {perm.std():.3f}; p = {p:.3f}")
    oof = np.zeros((10, len(y)))
    for r in range(10):
        for tr, te in StratifiedKFold(10, shuffle=True, random_state=r).split(X, y):
            oof[r, te] = clone(b.pipeline).fit(X.iloc[tr], y.iloc[tr]).predict_proba(X.iloc[te])[:, 1]
    p_mean = oof.mean(0)
    aucs, accs = [], []
    yv = y.to_numpy()
    for _ in range(2000):
        i = rng.integers(0, len(yv), len(yv))
        if yv[i].min() == yv[i].max():
            continue
        aucs.append(roc_auc_score(yv[i], p_mean[i]))
        accs.append(np.mean((p_mean[i] >= 0.5) == yv[i]))
    lines.append(f"- Pooled out-of-fold AUC {roc_auc_score(yv, p_mean):.3f}, 95% CI "
                 f"[{np.percentile(aucs, 2.5):.3f}, {np.percentile(aucs, 97.5):.3f}]; accuracy "
                 f"{np.mean((p_mean >= 0.5) == yv):.3f}, 95% CI [{np.percentile(accs, 2.5):.3f}, {np.percentile(accs, 97.5):.3f}]")
    lines.append("")
    print("\n".join(lines[-7:]), flush=True)
(ROOT / "reports" / "sanity_checks.md").write_text("\n".join(lines), encoding="utf-8")
