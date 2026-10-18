"""Hybrid Parkinson's model: explainable ensemble + deep sequence network, evaluated on identical folds.

For each outer fold (stratified 10-fold x 3 repeats over the 58 ParkinsonHW people, the NeuroLens protocol):
  ensemble   RF + SVM + XGBoost on the 38 spiral + wave features, hyper-parameters by inner 5-fold grid search
  deep       1D-CNN + BiGRU (models/sequence.py) on 6 movement signals computed from the raw touch points,
             one network per task, spiral and wave probabilities averaged
  hybrid     0.5 x ensemble + 0.5 x deep (fixed weights, nothing tuned on the test fold)
All three are trained on the same training people and scored on the same test people, so the comparison is paired.
Writes reports/hybrid_pd.md and reports/hybrid_pd_oof.csv (out-of-fold probabilities).

Usage: python scripts/run_hybrid.py [--repeats=3] [--workers=6]
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import RepeatedStratifiedKFold

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from neurolens_ml.config import RANDOM_STATE  # noqa: E402

REPEATS = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--repeats=")), 3))
WORKERS = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--workers=")), 6))
W_DEEP = 0.5


def load():
    from neurolens_ml.features import proposal_pd as P
    from neurolens_ml.io.datasets import load_parkinsonhw

    recs = {t: {r.meta["subject"]: r for r in load_parkinsonhw(t)} for t in ("spiral", "wave")}
    sp = P.table(list(recs["spiral"].values()), "spiral", extras=True)
    wv = P.table(list(recs["wave"].values()), "wave", extras=True)
    y = sp.pop("label")
    X = sp.add_prefix("sp_").join(wv.drop(columns="label").add_prefix("wv_"), how="inner")
    ids = [i for i in X.index if i in recs["wave"]]
    return X.loc[ids], y.loc[ids], recs


def scores(y, p, thr=0.5):
    pred = (p >= thr).astype(int)
    return {"accuracy": (pred == y).mean(), "sensitivity": pred[y == 1].mean(), "specificity": 1 - pred[y == 0].mean(),
            "auc": roc_auc_score(y, p) if len(set(y)) > 1 else np.nan}


def fold_job(args):
    k, tr, te = args
    import torch

    torch.set_num_threads(1)
    from neurolens_ml.models import sequence
    from neurolens_ml.models.final import _search

    X, y, recs = load()
    ids = np.array(X.index)
    s = _search("Ensemble", False)
    s.estimator.set_params(model__rf__n_jobs=1, model__xgb__n_jobs=1)
    s.fit(X.iloc[tr].to_numpy(float), y.iloc[tr].to_numpy(int))
    p_ens = s.predict_proba(X.iloc[te].to_numpy(float))[:, 1]
    p_task = []
    for task in ("spiral", "wave"):
        m = sequence.train([recs[task][i] for i in ids[tr]], list(y.iloc[tr]), task, seed=k)
        p_task.append(np.array([m.predict(recs[task][i]) for i in ids[te]]))
    p_deep = np.mean(p_task, 0)
    return k, ids[te], y.iloc[te].to_numpy(int), p_ens, p_deep, p_task[0], p_task[1]


def main():
    from multiprocessing import Pool

    X, y, _ = load()
    print(f"people {len(y)} ({int(y.sum())} PD), features {X.shape[1]}", flush=True)
    cv = RepeatedStratifiedKFold(n_splits=10, n_repeats=REPEATS, random_state=RANDOM_STATE)
    jobs = [(k, tr, te) for k, (tr, te) in enumerate(cv.split(X, y))]
    rows, oof, t0 = [], [], time.time()
    with Pool(WORKERS) as pool:
        for k, ids, yt, pe, pd_, ps, pw in pool.imap_unordered(fold_job, jobs):
            ph = (1 - W_DEEP) * pe + W_DEEP * pd_
            for name, p in (("Ensemble", pe), ("Deep", pd_), ("Hybrid", ph), ("Deep spiral", ps), ("Deep wave", pw)):
                rows.append({"fold": k, "model": name, **scores(yt, p)})
            oof += [{"fold": k, "repeat": k // 10, "subject": i, "label": l, "ensemble": a, "deep": b, "hybrid": c}
                    for i, l, a, b, c in zip(ids, yt, pe, pd_, ph)]
            hy = scores(yt, ph)
            print(f"fold {k + 1}/{len(jobs)}: ensemble {scores(yt, pe)['accuracy']:.3f}  deep {scores(yt, pd_)['accuracy']:.3f}"
                  f"  hybrid {hy['accuracy']:.3f}  ({time.time() - t0:.0f} s)", flush=True)

    f = pd.DataFrame(rows)
    o = pd.DataFrame(oof)
    o.to_csv(ROOT / "reports" / "hybrid_pd_oof.csv", index=False)
    rng = np.random.default_rng(0)
    pooled = o.groupby("subject").agg(label=("label", "first"), ensemble=("ensemble", "mean"),
                                       deep=("deep", "mean"), hybrid=("hybrid", "mean"))
    lines = ["# Hybrid Parkinson's model: ensemble + deep sequence network (ParkinsonHW, 58 people)", "",
             f"Stratified 10-fold × {REPEATS}, identical folds for all models (random_state={RANDOM_STATE}); "
             f"hybrid = {1 - W_DEEP:.1f} × ensemble + {W_DEEP:.1f} × deep. Deep input: 6 movement signals computed "
             "from the raw touch points (60 Hz, Savitzky–Golay), one network per task.", "",
             "| Model | Accuracy | AUC | Sensitivity | Specificity | Pooled AUC (95% CI) |", "|---|---|---|---|---|---|"]
    for name in ("Ensemble", "Deep", "Hybrid", "Deep spiral", "Deep wave"):
        g = f[f.model == name]
        col = name.lower() if name in ("Ensemble", "Deep", "Hybrid") else None
        ci = ""
        if col:
            yy, pp = pooled.label.to_numpy(), pooled[col].to_numpy()
            boots = []
            for _ in range(2000):
                b = rng.integers(0, len(yy), len(yy))
                if len(set(yy[b])) > 1:
                    boots.append(roc_auc_score(yy[b], pp[b]))
            ci = f"{roc_auc_score(yy, pp):.3f} ({np.percentile(boots, 2.5):.3f}–{np.percentile(boots, 97.5):.3f})"
        lines.append(f"| {name} | {g.accuracy.mean():.3f} ± {g.accuracy.std():.3f} | {g.auc.mean():.3f} | "
                     f"{g.sensitivity.mean():.3f} | {g.specificity.mean():.3f} | {ci} |")
    d = f.pivot(index="fold", columns="model", values="accuracy")
    lines += ["", f"Paired fold-wise accuracy difference, hybrid − ensemble: {(d.Hybrid - d.Ensemble).mean():+.3f} "
              f"(hybrid better in {(d.Hybrid > d.Ensemble).sum()}, equal in {(d.Hybrid == d.Ensemble).sum()}, "
              f"worse in {(d.Hybrid < d.Ensemble).sum()} of {len(d)} folds)."]
    (ROOT / "reports" / "hybrid_pd.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
