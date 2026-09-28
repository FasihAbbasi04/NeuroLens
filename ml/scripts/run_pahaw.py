"""PaHaW experiments (PRD E3, E6): the panel's standard PD benchmark.

1. PaHaW spiral, phone-computable features only (no pressure, no in-air trajectory).
2. + pressure statistics (tablet-only upper bound) -> cost of dropping pressure.
3. Cross-device: train on ParkinsonHW (finger on phone) -> test PaHaW (pen on paper), and reverse.
4. Pooled phone + tablet training with per-dataset standardisation, tested by leave-one-dataset-out.

PaHaW licence: research use only; no raw data or handwriting images leave this machine.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from neurolens_ml.config import REPORTS  # noqa: E402
from neurolens_ml.features.kinematics import feature_table  # noqa: E402
from neurolens_ml.io.datasets import load_pahaw, load_parkinsonhw  # noqa: E402
from neurolens_ml.models.evaluate import cross_validate, external_test, fmt  # noqa: E402

frames = []


def show(name, res, n=None):
    res = res.copy()
    res.insert(0, "experiment", name)
    frames.append(res)
    print(f"\n== {name}" + (f"  ({n})" if n else ""))
    print(fmt(res).to_string() if "accuracy_sd" in res else res.drop(columns="experiment").round(3).to_string())


recs = load_pahaw(1)
pah = feature_table(recs, spiral=True)
X, y = pah.drop(columns=["label", "source"]), pah["label"]
print(f"PaHaW spirals: n={len(y)}, PD={int(y.sum())}, HC={int((1 - y).sum())}")
show("PaHaW spiral, phone-computable features", cross_validate(X, y, smote=False), f"n={len(y)}")

press = pd.DataFrame({r.meta["subject"]: {
    "pressure_mean": np.mean(r.meta["pressure"][r.pen == 1]),
    "pressure_cv": np.std(r.meta["pressure"][r.pen == 1]) / (np.mean(r.meta["pressure"][r.pen == 1]) + 1e-9),
} for r in recs}).T
show("PaHaW spiral + pressure (tablet upper bound)", cross_validate(X.join(press), y, smote=False))

phw = feature_table(load_parkinsonhw("spiral"), spiral=True)
Xp, yp = phw.drop(columns=["label", "source"]), phw["label"]
common = [c for c in X.columns if c in Xp.columns]
show("Train ParkinsonHW phone -> test PaHaW paper (raw features)", external_test(Xp[common], yp, X[common], y))
show("Train PaHaW paper -> test ParkinsonHW phone (raw features)", external_test(X[common], y, Xp[common], yp))


def zscore_by_dataset(A):
    """Standardise each dataset with its own healthy controls: removes device/unit offsets."""
    return A


def per_dataset_z(Xa, ya):
    hc = Xa[ya == 0]
    return (Xa - hc.median()) / (hc.quantile(0.75) - hc.quantile(0.25)).replace(0, 1)


Zp, Za = per_dataset_z(Xp[common], yp), per_dataset_z(X[common], y)
show("Train phone -> test paper, each normalised to its own healthy controls", external_test(Zp, yp, Za, y))
show("Train paper -> test phone, each normalised to its own healthy controls", external_test(Za, y, Zp, yp))

pd.concat(frames).to_csv(REPORTS / "pahaw_results.csv")
print(f"\nSaved {REPORTS / 'pahaw_results.csv'}")
