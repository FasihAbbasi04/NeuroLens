"""Train the proposal-aligned models (rebuild R2/R3, 29 Sep 2026).

pd_proposal         RF+SVM+XGBoost soft-voting ensemble on the 14 proposal PD features x (spiral, wave), ParkinsonHW.
pd_proposal_spiral  same, spiral only (used when the wave task is skipped).
pd_plus, pd_plus_spiral  the same two with the proposal features + proposal_pd.EXTRAS (deployed: team decision).
ad_proposal         same ensemble on DARWIN timing/pen-lift/speed/size features of the clock (task 24) and the
                    horizontal-lines task (task 2) - the proposal's "cognitive processing" features that DARWIN supports.

Horizontal lines are a PD task in the proposal, but no public PD dataset has them, so the PD model cannot use
them; the app still measures and reports all 14 line features. Nested CV compares all five algorithms; the
ensemble is deployed because the proposal specifies it.

Usage: python scripts/train_proposal.py [--only=pd|ad] [--explain-only]
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from neurolens_ml.explain.shap_explain import explain_one, global_importance, save_summary_plot  # noqa: E402
from neurolens_ml.features import proposal_pd as P  # noqa: E402
from neurolens_ml.io.datasets import load_darwin, load_parkinsonhw  # noqa: E402
from neurolens_ml.models.final import ModelBundle, train_final  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "artifacts"
PHW = "ParkinsonHW (finger on phone, 28 PD / 30 HC), proposal PD features"


def jobs():
    sp = P.table(load_parkinsonhw("spiral"), "spiral", extras=True)
    wv = P.table(load_parkinsonhw("wave"), "wave", extras=True)
    y = sp.pop("label")
    wv = wv.drop(columns="label")
    both_plus = sp.add_prefix("sp_").join(wv.add_prefix("wv_"), how="inner")
    sp14, wv14 = sp[P.feature_names("spiral")], wv[P.feature_names("wave")]
    both = sp14.add_prefix("sp_").join(wv14.add_prefix("wv_"), how="inner")
    Xa, ya = load_darwin(tasks=(2, 24), feature_set="robust")
    return {
        "pd_proposal": ("PD", both, y.loc[both.index], PHW + ": spiral + wave (28)"),
        "pd_proposal_spiral": ("PD", sp14.add_prefix("sp_"), y, PHW + ": spiral only (14)"),
        "pd_plus": ("PD", both_plus, y.loc[both_plus.index], PHW + " + 5 extra measures per task: spiral + wave (38)"),
        "pd_plus_spiral": ("PD", sp.add_prefix("sp_"), y, PHW + " + 5 extra measures: spiral only (19)"),
        "ad_proposal": ("AD", Xa, ya, "DARWIN tasks 2 (lines) and 24 (clock): time, on-surface time, pen-up time, "
                                      "pen-downs, speed, size (89 AD / 85 HC)"),
    }


only = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")), None)
explain_only = "--explain-only" in sys.argv
for name, (disease, X, y, dataset) in jobs().items():
    if only and not name.startswith(only):
        continue
    print(f"\n### {name}: n={len(y)}, positives={int(y.sum())}, features={X.shape[1]}", flush=True)
    if explain_only:
        bundle = ModelBundle.load(OUT / f"{name}.joblib")
    else:
        bundle, summary = train_final(name, disease, X, y, dataset, smote=False, prefer="Ensemble")
        print(summary[["accuracy", "accuracy_sd", "auc", "auc_sd", "sensitivity", "specificity"]].round(3).to_string())
        print(f"-> deployed Ensemble {bundle.metrics['best_params']}, threshold {bundle.threshold:.3f}, "
              f"at threshold {bundle.metrics['at_threshold_oof']}", flush=True)
        bundle.save(OUT / f"{name}.joblib")
    imp = global_importance(bundle, X)
    imp.to_csv(OUT / f"{name}.importance.csv", index=False)
    save_summary_plot(bundle, X, OUT / f"{name}.shap.png")
    by_task = imp.groupby("task")["mean_abs_shap"].sum()
    print("global SHAP share by activity:", (100 * by_task / by_task.sum()).round(1).to_dict())
    examples = {k: {"subject": str(X[y == lab].index[0]), **explain_one(bundle, X[y == lab].iloc[0])}
                for k, lab in (("patient", 1), ("control", 0))}
    (OUT / f"{name}.examples.json").write_text(json.dumps(examples, indent=2, default=float))
    card = {"name": name, "disease": disease, "algorithm": bundle.algorithm, "version": bundle.version,
            "trained_at": bundle.trained_at, "dataset": dataset, "features": bundle.features,
            "validation": "nested CV: inner 5-fold GridSearch (AUC), outer 10-fold x 3 repeats", **bundle.metrics}
    (OUT / f"{name}.card.json").write_text(json.dumps(card, indent=2, default=float))
