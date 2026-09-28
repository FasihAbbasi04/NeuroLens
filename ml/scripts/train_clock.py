"""Train and evaluate the clock scorer (M10).

1. Embed all CDT.v3 images with a frozen EfficientNet-B0 (cached to data/cache).
2. 5-fold StratifiedGroupKFold by person, with a small C search on the first fold's training data.
3. Refit on everything and save ml/artifacts/clock_scorer.joblib + model card + confusion matrix.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, cohen_kappa_score, confusion_matrix, f1_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from neurolens_ml import config  # noqa: E402
from neurolens_ml.clock import SCORE_LABELS  # noqa: E402
from neurolens_ml.clock.data import load_index  # noqa: E402
from neurolens_ml.clock.embed import BACKBONE, embed_paths  # noqa: E402
from neurolens_ml.clock.scorer import IMPAIRED_MAX_SCORE, ClockScorer, make_model  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "artifacts"
CACHE = config.DATA_ROOT / "data" / "cache"
CACHE.mkdir(parents=True, exist_ok=True)

idx = load_index()
cache_file = CACHE / f"cdt_{BACKBONE}.npz"
if cache_file.exists() and np.load(cache_file)["n"] == len(idx):
    E = np.load(cache_file)["E"]
    print(f"Loaded cached embeddings {E.shape}")
else:
    print(f"Embedding {len(idx)} images with {BACKBONE} (CPU)...")
    E = embed_paths(idx["path"].tolist())
    np.savez_compressed(cache_file, E=E, n=len(idx))
y = idx["score"].to_numpy()
groups = idx["person"].to_numpy()


def evaluate(y_true, P):
    pred = P.argmax(1)
    exp = (P * np.arange(6)).sum(1)
    impaired_true = (y_true <= IMPAIRED_MAX_SCORE).astype(int)
    return {
        "accuracy": accuracy_score(y_true, pred),
        "within_1": float(np.mean(np.abs(pred - y_true) <= 1)),
        "macro_f1": f1_score(y_true, pred, average="macro", labels=range(6), zero_division=0),
        "qwk": cohen_kappa_score(y_true, pred, weights="quadratic"),
        "mae_expected": float(np.mean(np.abs(exp - y_true))),
        "impaired_auc": roc_auc_score(impaired_true, P[:, : IMPAIRED_MAX_SCORE + 1].sum(1)),
    }


cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=config.RANDOM_STATE)
folds = list(cv.split(E, y, groups))

# Choose C on the first fold's training data only (inner grouped split), then keep it fixed.
tr0 = folds[0][0]
inner = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=config.RANDOM_STATE)
best_C, best_q = None, -1
for C in (0.005, 0.02, 0.05, 0.2):
    qs = []
    for a, b in inner.split(E[tr0], y[tr0], groups[tr0]):
        m = make_model(C).fit(E[tr0][a], y[tr0][a])
        full = np.zeros((len(b), 6)); full[:, m.classes_] = m.predict_proba(E[tr0][b])
        qs.append(cohen_kappa_score(y[tr0][b], full.argmax(1), weights="quadratic"))
    print(f"  C={C}: inner QWK {np.mean(qs):.3f}")
    if np.mean(qs) > best_q:
        best_C, best_q = C, np.mean(qs)
print(f"Chosen C={best_C}")

rows, P_oof = [], np.zeros((len(y), 6))
for k, (tr, te) in enumerate(folds):
    m = make_model(best_C).fit(E[tr], y[tr])
    P = np.zeros((len(te), 6)); P[:, m.classes_] = m.predict_proba(E[te])
    P_oof[te] = P
    rows.append(evaluate(y[te], P))
    print(f"  fold {k + 1}: " + ", ".join(f"{a}={b:.3f}" for a, b in rows[-1].items()))
cvres = pd.DataFrame(rows)
summary = {m: {"mean": float(cvres[m].mean()), "sd": float(cvres[m].std())} for m in cvres}

# Per source drawing: average the probabilities of its augmented copies.
src = idx.assign(**{f"p{k}": P_oof[:, k] for k in range(6)}).groupby("source_image")
Ps = src[[f"p{k}" for k in range(6)]].mean().to_numpy()
ys = src["score"].first().to_numpy()
per_source = evaluate(ys, Ps)
cm = confusion_matrix(ys, Ps.argmax(1), labels=range(6))

print("\nCV (per image):", {m: f"{v['mean']:.3f} ± {v['sd']:.3f}" for m, v in summary.items()})
print("Per source drawing:", {m: round(v, 3) for m, v in per_source.items()})
print("Confusion matrix (rows = true score 0-5, per source drawing):\n", cm)

final = ClockScorer(pipeline=make_model(best_C).fit(E, y), metrics={
    "validation": "5-fold StratifiedGroupKFold by person; C chosen on fold-1 training data only",
    "C": best_C, "cv_per_image": summary, "per_source_drawing": per_source,
    "confusion_matrix_per_source": cm.tolist(), "n_images": int(len(y)),
    "n_source_drawings": int(len(ys)), "n_people": int(len(set(groups))),
    "class_counts_images": {int(k): int(v) for k, v in pd.Series(y).value_counts().sort_index().items()},
})
final.save(OUT / "clock_scorer.joblib")
card = {"name": "clock_scorer", "backbone": BACKBONE, "labels": SCORE_LABELS, **final.metrics}
(OUT / "clock_scorer.card.json").write_text(json.dumps(card, indent=2, default=float))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
fig, ax = plt.subplots(figsize=(5.5, 4.8))
cmn = cm / cm.sum(1, keepdims=True).clip(min=1)
ax.imshow(cmn, cmap="Blues", vmin=0, vmax=1)
for i in range(6):
    for j in range(6):
        ax.text(j, i, cm[i, j], ha="center", va="center", color="white" if cmn[i, j] > 0.5 else "black", fontsize=9)
ax.set_xlabel("Predicted score"); ax.set_ylabel("True score"); ax.set_xticks(range(6)); ax.set_yticks(range(6))
ax.set_title(f"Clock scorer (per drawing), QWK {per_source['qwk']:.2f}")
fig.tight_layout(); fig.savefig(OUT / "clock_scorer.confusion.png", dpi=160)
print(f"\nSaved {OUT / 'clock_scorer.joblib'}")
