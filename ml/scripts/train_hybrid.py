"""Train the deployed hybrid Parkinson's model (saves artifacts/pd_hybrid.joblib and pd_hybrid.card.json).

hybrid probability = (1 - W_DEEP) x ensemble (artifacts/pd_plus.joblib, unchanged) + W_DEEP x deep, where deep is
the mean of a spiral and a wave network (models/sequence.py) trained here on all 58 ParkinsonHW people.

The screening threshold and the deep model's average output (its baseline for explanations) come from the
out-of-fold hybrid predictions of scripts/run_hybrid.py (reports/hybrid_pd_oof.csv), never from in-sample fits.
Run run_hybrid.py first.
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from neurolens_ml.io.datasets import load_parkinsonhw  # noqa: E402
from neurolens_ml.models import sequence  # noqa: E402
from neurolens_ml.models.final import choose_threshold  # noqa: E402

W_DEEP = 0.5
OUT = ROOT / "artifacts"


def main():
    oof = pd.read_csv(ROOT / "reports" / "hybrid_pd_oof.csv")
    pooled = oof.groupby("subject").agg(label=("label", "first"), deep=("deep", "mean"), hybrid=("hybrid", "mean"))
    thr = choose_threshold(pooled.label.to_numpy(), pooled.hybrid.to_numpy())
    pred = pooled.hybrid.to_numpy() >= thr
    y = pooled.label.to_numpy()
    at_thr = {"sensitivity": float(pred[y == 1].mean()), "specificity": float((~pred[y == 0]).mean())}

    models = {}
    for task in ("spiral", "wave"):
        recs = load_parkinsonhw(task)
        print(f"training {task} network on {len(recs)} people ...", flush=True)
        models[task] = sequence.train(recs, [r.meta["label"] for r in recs], task, seed=0)

    md = (ROOT / "reports" / "hybrid_pd.md").read_text(encoding="utf-8")
    cv = {}
    for name in ("Ensemble", "Deep", "Hybrid"):
        m = re.search(rf"^\| {name} \| ([\d.]+) ± [\d.]+ \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \(([\d.]+)–([\d.]+)\)",
                      md, re.M)
        cv[name.lower()] = dict(zip(["accuracy", "auc", "sensitivity", "specificity", "pooled_auc", "auc_ci_low",
                                     "auc_ci_high"], map(float, m.groups())))
    bundle = {"name": "pd_hybrid", "version": "0.1.0", "trained_at": datetime.now().isoformat(timespec="seconds"),
              "ensemble": "pd_plus", "w_deep": W_DEEP, "threshold": thr, "deep_base": float(pooled.deep.mean()),
              "seq": models, "cv": cv, "at_threshold_oof": at_thr}
    joblib.dump(bundle, OUT / "pd_hybrid.joblib")
    card = {k: v for k, v in bundle.items() if k != "seq"}
    card.update({"disease": "PD", "algorithm": "Hybrid: RF+SVM+XGBoost ensemble + 1D-CNN/BiGRU",
                 "dataset": "ParkinsonHW (finger on phone, 28 PD / 30 HC): ensemble on 38 spiral + wave features, "
                            "deep networks on 6 movement signals per task",
                 "validation": "stratified 10-fold x 3, identical folds for ensemble, deep and hybrid (run_hybrid.py)",
                 "n": int(len(pooled)), "n_positive": int(y.sum())})
    (OUT / "pd_hybrid.card.json").write_text(json.dumps(card, indent=2), encoding="utf-8")
    print(f"saved pd_hybrid: threshold {thr:.3f} (OOF sensitivity {at_thr['sensitivity']:.3f}, specificity "
          f"{at_thr['specificity']:.3f}), deep baseline {bundle['deep_base']:.3f}")


if __name__ == "__main__":
    main()
