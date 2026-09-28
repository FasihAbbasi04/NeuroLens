"""PaHaW modality ablation: how much do pressure and in-air (hover) movement add over phone-computable features?

A phone sees neither. PaHaW records both, so this measures the cost of phone-only screening on the
panel's standard PD benchmark (all 8 tasks; patients recorded ON medication).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from neurolens_ml.config import REPORTS  # noqa: E402
from neurolens_ml.features.kinematics import _derivatives, _resample, feature_table  # noqa: E402
from neurolens_ml.io.datasets import load_pahaw  # noqa: E402
from neurolens_ml.models.evaluate import cross_validate, make_models  # noqa: E402

MODELS = {k: v for k, v in make_models().items() if k in ("LogReg", "RandomForest", "SVM-RBF")}


def inair_features(r):
    """Tablet-only: kinematics of the pen moving above the paper, plus in-air time share."""
    idx = np.flatnonzero(r.pen == 0)
    out = {"air_speed": np.nan, "air_acc": np.nan, "air_jerk": np.nan,
           "air_time_share": float((r.pen == 0).mean())}
    segs = [s for s in np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1) if s.size >= 8]
    v, a, j = [], [], []
    for s in segs:
        rs = _resample(r.x[s], r.y[s], r.t[s])
        if rs is not None:
            vv, aa, jj = _derivatives(rs[0], rs[1])
            v.append(vv); a.append(aa); j.append(jj)
    if v:
        out.update(air_speed=np.mean(np.concatenate(v)), air_acc=np.mean(np.concatenate(a)),
                   air_jerk=np.mean(np.concatenate(j)))
    return out


phone, press, air, labels = [], [], [], None
for t in range(1, 9):
    recs = load_pahaw(t)
    ft = feature_table(recs, spiral=(t == 1)).drop(columns=["source"])
    labels = ft["label"] if labels is None else labels
    phone.append(ft.drop(columns=["label"]).add_prefix(f"t{t}_"))
    press.append(pd.DataFrame({r.meta["subject"]: {
        f"t{t}_p_mean": np.mean(r.meta["pressure"][r.pen == 1]),
        f"t{t}_p_cv": np.std(r.meta["pressure"][r.pen == 1]) / (np.mean(r.meta["pressure"][r.pen == 1]) + 1e-9),
    } for r in recs}).T)
    air.append(pd.DataFrame({r.meta["subject"]: {f"t{t}_{k}": v for k, v in inair_features(r).items()} for r in recs}).T)


def join(parts):
    X = parts[0]
    for p in parts[1:]:
        X = X.join(p, how="inner")
    return X


P, PR, AIR = join(phone), join(press), join(air)
rows = []
for name, X in [("phone-computable only", P), ("+ pressure", P.join(PR)), ("+ in-air movement", P.join(AIR)),
                ("+ pressure + in-air (full tablet)", P.join(PR).join(AIR)), ("in-air movement only", AIR)]:
    r = cross_validate(X, labels.loc[X.index], smote=False, n_repeats=3, models=MODELS)
    rows.append({"feature set": name, "n": len(X), "features": X.shape[1],
                 **{f"{k} acc": round(r.loc[k, "accuracy"], 3) for k in r.index},
                 **{f"{k} AUC": round(r.loc[k, "auc"], 3) for k in r.index}})
out = pd.DataFrame(rows)
print(out.to_string(index=False))
out.to_csv(REPORTS / "pahaw_modality_ablation.csv", index=False)
