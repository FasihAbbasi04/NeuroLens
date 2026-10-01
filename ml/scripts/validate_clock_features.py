"""Validate the proposal's clock-content features on CDT.v3 (one image per source drawing).

Since the digit reader is trained on real clock digits from half of the CDT.v3 people (build_clock_glyphs.py),
validation uses only the other, held-out half, so no person is both in the reader's training data and here.

Reports each feature's Spearman correlation with the NHATS 0-5 score and fits the composite clock score
(ordinal ridge on the 7 image features), evaluated with person-grouped 5-fold CV: QWK, exact accuracy and
AUC for impaired (score <= 3). Saves artifacts/clock_composite.joblib and reports/clock_features.{csv,md}.
"""
import sys, warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from PIL import Image
from scipy.stats import spearmanr
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import cohen_kappa_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from neurolens_ml.clock.analyze import CONTENT, analyze_image  # noqa: E402
from neurolens_ml.clock.data import load_index  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts"))
from build_clock_glyphs import half  # noqa: E402

IMAGE_FEATURES = [f for f in CONTENT if f != "circle_before_numbers"]
# Comparison runs: --tag=name writes reports/clock_features_<name>.* and does not replace the deployed score;
# --weights=path and --min-conf=x try another digit reader or confidence cut-off.
ARGS = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
TAG = ARGS.get("tag")
if "weights" in ARGS:
    from neurolens_ml.clock import digits as _digits
    _digits.WEIGHTS = Path(ARGS["weights"])
if "min-conf" in ARGS:
    from neurolens_ml.clock import analyze as _analyze
    _analyze.MIN_DIGIT_CONFIDENCE = float(ARGS["min-conf"])
suffix = f"_{TAG}" if TAG else ""
cache = ROOT / "reports" / f"clock_features{suffix}.csv"
if cache.exists():
    df = pd.read_csv(cache)
else:
    idx = load_index()
    idx = idx[idx.person.map(half) == "heldout"]
    one = idx.groupby("source_image").first().reset_index()
    rows = []
    for k, r in enumerate(one.itertuples()):
        f = analyze_image(Image.open(r.path))
        rows.append({"source_image": r.source_image, "person": r.person, "score": r.score, **{c: f[c] for c in IMAGE_FEATURES}})
        if k % 250 == 0:
            print(k, "/", len(one), flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(cache, index=False)

lines = [f"# Clock-content features on CDT.v3, held-out people (n = {len(df)} drawings, {df.person.nunique()} people)", "",
         "| Feature | Spearman ρ with NHATS score | measurable in | score 0–1 mean | score 5 mean |", "|---|---|---|---|---|"]
for c in IMAGE_FEATURES:
    d = df[["score", c]].dropna()
    lines.append(f"| {c} | {spearmanr(d.score, d[c])[0]:.3f} | {len(d) / len(df):.0%} | "
                 f"{df.loc[df.score <= 1, c].mean():.2f} | {df.loc[df.score == 5, c].mean():.2f} |")

X, y, g = df[IMAGE_FEATURES].values, df.score.values, df.person.values
make = lambda: make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=1.0))
pred = np.zeros(len(df))
for tr, te in GroupKFold(5).split(X, y, g):
    pred[te] = make().fit(X[tr], y[tr]).predict(X[te])
cls = np.clip(np.rint(pred), 0, 5).astype(int)
qwk = cohen_kappa_score(y, cls, weights="quadratic")
acc = (cls == y).mean()
within1 = (abs(cls - y) <= 1).mean()
auc = roc_auc_score(y <= 3, -pred)
rho = spearmanr(y, pred)[0]
lines += ["", "## Composite clock score (ridge on the 7 features, person-grouped 5-fold CV)", "",
          f"- Spearman ρ = {rho:.3f}", f"- QWK = {qwk:.3f}", f"- exact = {acc:.1%}, within ±1 = {within1:.1%}",
          f"- impaired (NHATS ≤ 3) AUC = {auc:.3f}"]
final = make().fit(X, y)
healthy = df[df.score == 5][IMAGE_FEATURES].quantile([0.1, 0.5, 0.9]).to_dict()
if not TAG:
    joblib.dump({"model": final, "features": IMAGE_FEATURES, "healthy_quantiles": healthy,
             "cv": {"qwk": qwk, "exact": acc, "within1": within1, "impaired_auc": auc, "spearman": rho}},
            ROOT / "artifacts" / "clock_composite.joblib")
(ROOT / "reports" / f"clock_features{suffix}.md").write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
