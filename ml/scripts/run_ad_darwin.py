"""AD experiments on DARWIN (PRD E1, E2, E4).

E1: app tasks (2, 4, 24) with all 18 features vs phone-computable features only.
E2: all 25 tasks vs the 3 app tasks (phone-only).
E4: with vs without SMOTE (DARWIN is nearly balanced, so this should change little).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from neurolens_ml.config import REPORTS  # noqa: E402
from neurolens_ml.io.datasets import load_darwin  # noqa: E402
from neurolens_ml.models.evaluate import cross_validate, fmt  # noqa: E402

REPORTS.mkdir(exist_ok=True)
runs = {
    "E1a app tasks, full features (upper bound)": dict(tasks=(2, 4, 24), phone_only=False, smote=True),
    "E1b app tasks, phone-only features (deployable)": dict(tasks=(2, 4, 24), phone_only=True, smote=True),
    "E2 all 25 tasks, phone-only": dict(tasks="all", phone_only=True, smote=True),
    "E4 app tasks, phone-only, no SMOTE": dict(tasks=(2, 4, 24), phone_only=True, smote=False),
}
frames = []
for name, cfg in runs.items():
    X, y = load_darwin(tasks=cfg["tasks"], phone_only=cfg["phone_only"])
    res = cross_validate(X, y, smote=cfg["smote"])
    res.insert(0, "experiment", name)
    res.insert(1, "n_features", X.shape[1])
    frames.append(res)
    print(f"\n== {name}  (n={len(y)}, features={X.shape[1]})")
    print(fmt(res).to_string())

out = pd.concat(frames)
out.to_csv(REPORTS / "ad_darwin_results.csv")
print(f"\nSaved {REPORTS / 'ad_darwin_results.csv'}")
