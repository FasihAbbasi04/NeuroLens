"""PD experiments (PRD E3, E6).

- ParkinsonHW (finger on phone): spiral, wave, and spiral+wave combined, 10-fold x 5.
- UCI tablet spirals: same features, internal CV.
- E6: train on ParkinsonHW phone spirals, test on UCI tablet spirals (device shift).
- Pressure ablation on UCI: phone features vs phone features + pressure stats.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from neurolens_ml.config import REPORTS  # noqa: E402
from neurolens_ml.features.kinematics import feature_table  # noqa: E402
from neurolens_ml.io.datasets import load_parkinsonhw, load_uci_spiral  # noqa: E402
from neurolens_ml.models.evaluate import cross_validate, external_test, fmt  # noqa: E402

REPORTS.mkdir(exist_ok=True)
frames = []


def run(name, X, y, **kw):
    res = cross_validate(X, y, **kw)
    res.insert(0, "experiment", name)
    res.insert(1, "n_features", X.shape[1])
    frames.append(res)
    print(f"\n== {name}  (n={len(y)}, PD={int(y.sum())}, features={X.shape[1]})")
    print(fmt(res).to_string())


def split(df):
    X = df.drop(columns=["label", "source"])
    return X, df["label"]


spiral = feature_table(load_parkinsonhw("spiral"), spiral=True)
wave = feature_table(load_parkinsonhw("wave"), spiral=False)
spiral.to_csv(REPORTS / "features_parkinsonhw_spiral.csv")
wave.to_csv(REPORTS / "features_parkinsonhw_wave.csv")

run("PHW spiral (phone)", *split(spiral))
run("PHW wave (phone)", *split(wave))
both = spiral.drop(columns=["source"]).add_prefix("sp_").join(
    wave.drop(columns=["label", "source"]).add_prefix("wv_"), how="inner")
run("PHW spiral+wave (phone)", both.drop(columns=["sp_label"]), both["sp_label"])

uci_recs = load_uci_spiral(0)
uci = feature_table(uci_recs, spiral=True)
run("UCI static spiral (tablet, phone-computable features)", *split(uci))

# Pressure ablation: add what a tablet can see and a phone cannot.
press = pd.DataFrame({r.meta["subject"]: {"pressure_mean": np.mean(r.meta["pressure"]),
                                          "pressure_cv": np.std(r.meta["pressure"]) / (np.mean(r.meta["pressure"]) + 1e-9)}
                      for r in uci_recs}).T
Xu, yu = split(uci)
run("UCI static spiral + pressure (tablet-only upper bound)", Xu.join(press), yu)

# E6: device shift, phone -> tablet
common = [c for c in split(spiral)[0].columns if c in Xu.columns]
ext = external_test(spiral[common], spiral["label"], Xu[common], yu)
ext.insert(0, "experiment", "E6 train PHW phone spiral -> test UCI tablet spiral")
print("\n== E6 train ParkinsonHW (phone) -> test UCI (tablet)")
print(ext.round(3).to_string())
frames.append(ext)

pd.concat(frames).to_csv(REPORTS / "pd_results.csv")
print(f"\nSaved {REPORTS / 'pd_results.csv'}")
