"""Re-implementation of the Alzheimer's base paper's benchmark protocol (FYP-2):

N. D. Cilia, G. De Gregorio, C. De Stefano, F. Fontanella, A. Marcelli, A. Parziale, "Diagnosing Alzheimer's
disease from on-line handwriting: A novel dataset and performance benchmarking," Eng. Appl. Artif. Intell. 111,
104822, 2022 (the DARWIN dataset paper).

Protocol as summarised by Ul Rehman & Mitra (Information 16, 249, 2025, Table 2/11): one classifier per
handwriting task, chosen per task among RF, LR, KNN, LDA, GNB, SVM, DT and MLP (LVQ is not in scikit-learn and
is left out), and the task classifiers combined by majority vote. Reported result: 94.28% accuracy,
88.24% sensitivity, 100% specificity.

Here the per-task choice is made by inner 5-fold CV on the training subjects only, and everything is scored by
stratified 10-fold CV x 3 (subject-level), the same outer protocol as NeuroLens. Two settings:
  A. base paper setting: all 25 tasks, all 18 features per task (incl. pressure and in-air, pen tablet)
  B. NeuroLens constraints: the 2 tasks the app reproduces (lines, clock) and phone-measurable features only
Writes reports/baseline_cilia2022.md.
"""
import re
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import RepeatedStratifiedKFold, StratifiedKFold, cross_val_score
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from neurolens_ml.io.datasets import load_darwin  # noqa: E402

MODELS = {
    "RF": RandomForestClassifier(n_estimators=200, random_state=0, n_jobs=1),
    "LR": LogisticRegression(max_iter=2000),
    "KNN": KNeighborsClassifier(5),
    "LDA": LinearDiscriminantAnalysis(),
    "GNB": GaussianNB(),
    "SVM": SVC(probability=True, random_state=0),
    "DT": DecisionTreeClassifier(random_state=0),
    "MLP": MLPClassifier(hidden_layer_sizes=(50,), max_iter=1000, random_state=0),
}


def pipe(m):
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), clone(m))


def task_columns(X, task_no):
    """DARWIN columns are <feature name without digits><task number>, e.g. air_time2 (task 2), air_time24."""
    return [c for c in X.columns if re.fullmatch(rf"[A-Za-z_]+{task_no}", c)]


def fit_ensemble(X, y, tasks):
    """Per task: pick the classifier with the best inner-CV accuracy, fit it; return (task, cols, model) list."""
    inner = StratifiedKFold(5, shuffle=True, random_state=0)
    members = []
    for t in tasks:
        cols = task_columns(X, t)
        best = max(MODELS, key=lambda k: cross_val_score(pipe(MODELS[k]), X[cols], y, cv=inner, scoring="accuracy").mean())
        members.append((t, cols, pipe(MODELS[best]).fit(X[cols], y), best))
    return members


def predict(members, X):
    probs = np.array([m.predict_proba(X[cols])[:, 1] for _, cols, m, _ in members])
    votes = (probs >= 0.5).mean(0)
    return votes, probs.mean(0)


def _fold(X, y, tasks, tr, te):
    members = fit_ensemble(X.iloc[tr], y.iloc[tr], tasks)
    votes, pmean = predict(members, X.iloc[te])
    yt = y.iloc[te].to_numpy()
    pred = (votes > 0.5).astype(int)
    return ({"accuracy": (pred == yt).mean(), "sensitivity": pred[yt == 1].mean(),
             "specificity": 1 - pred[yt == 0].mean(), "auc": roc_auc_score(yt, pmean)},
            [name for _, _, _, name in members])


def evaluate(X, y, tasks, label):
    """Outer stratified 10-fold x 3; folds run in parallel on all cores."""
    from joblib import Parallel, delayed

    cv = RepeatedStratifiedKFold(n_splits=10, n_repeats=3, random_state=0)
    out = Parallel(n_jobs=-1, verbose=5)(delayed(_fold)(X, y, tasks, tr, te) for tr, te in cv.split(X, y))
    chosen = {}
    for _, names in out:
        for name in names:
            chosen[name] = chosen.get(name, 0) + 1
    f = pd.DataFrame([r for r, _ in out])
    print(f"{label}: accuracy {f.accuracy.mean():.3f}, AUC {f.auc.mean():.3f}", flush=True)
    return f, chosen


def main():
    out = ["# Base paper protocol re-implementation: Cilia et al. 2022 (DARWIN benchmark)", "",
           "Per-task classifier selection (RF, LR, KNN, LDA, GNB, SVM, DT, MLP) by inner 5-fold CV, majority vote over "
           "tasks; outer stratified 10-fold × 3, subject-level.", "",
           "| Setting | Tasks | Features | Accuracy | Sensitivity | Specificity | AUC |", "|---|---|---|---|---|---|---|"]
    settings = [("A. Base paper setting (pen tablet)", "all", "full", range(1, 26)),
                ("B. NeuroLens constraints (phone)", (2, 24), "robust", (2, 24))]
    picks = [""]
    for label, tasks, fs, tlist in settings:
        X, y = load_darwin(tasks=tasks, feature_set=fs)
        f, chosen = evaluate(X, y, list(tlist), label)
        out.append(f"| {label} | {len(list(tlist))} | {X.shape[1]} | {f.accuracy.mean():.3f} ± {f.accuracy.std():.3f} | "
                   f"{f.sensitivity.mean():.3f} | {f.specificity.mean():.3f} | {f.auc.mean():.3f} |")
        picks += [f"Classifiers chosen per task ({label}): " + ", ".join(f"{k} {v}" for k, v in sorted(chosen.items(), key=lambda kv: -kv[1])), ""]
    out += picks
    out.append("With only two tasks, a majority vote needs both task classifiers to agree on Alzheimer's, which explains "
               "the low sensitivity in setting B.")
    out.append("")
    out.append("Reported by the base paper (as summarised in Ul Rehman & Mitra 2025): 94.28% accuracy, "
               "88.24% sensitivity, 100% specificity.")
    (ROOT / "reports" / "baseline_cilia2022.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
