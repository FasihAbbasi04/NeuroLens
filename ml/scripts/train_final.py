"""Train the deployable PD and AD models (M9) and produce SHAP outputs (M11).

Writes to ml/artifacts/:
  <name>.joblib          model bundle used by the API
  <name>.card.json       model card: data, algorithm, nested-CV metrics, threshold
  <name>.shap.png        global SHAP summary for the thesis
  <name>.importance.csv  mean |SHAP| per feature with biomarker labels
  <name>.examples.json   explanations for one patient and one control
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from neurolens_ml.explain.shap_explain import explain_one, global_importance, save_summary_plot  # noqa: E402
from neurolens_ml.features.kinematics import feature_table  # noqa: E402
from neurolens_ml.io.datasets import load_darwin, load_parkinsonhw  # noqa: E402
from neurolens_ml.models.final import ModelBundle, train_final  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "artifacts"
OUT.mkdir(exist_ok=True)


def pd_data():
    sp = feature_table(load_parkinsonhw("spiral"), spiral=True).drop(columns=["source"])
    wv = feature_table(load_parkinsonhw("wave"), spiral=False).drop(columns=["source", "label"])
    both = sp.add_prefix("sp_").join(wv.add_prefix("wv_"), how="inner")
    y = both.pop("sp_label")
    sp_y = sp.pop("label")
    return {"pd_spiral_wave": (both, y), "pd_spiral": (sp.add_prefix("sp_"), sp_y)}


def build_jobs():
    jobs = {k: ("PD", X, y, "ParkinsonHW (phone finger drawing, 28 PD / 30 HC)") for k, (X, y) in pd_data().items()}
    Xa, ya = load_darwin(tasks=(2, 4, 24), feature_set="robust")
    jobs["ad_darwin_app_tasks"] = ("AD", Xa, ya, "DARWIN tasks 2, 4, 24, robust app-reproducible features "
                                   "(timing, pen lifts, speed, size; 89 AD / 85 HC)")
    return jobs


explain_only = "--explain-only" in sys.argv
only = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")), None)
cards = {}
for name, (disease, X, y, dataset) in build_jobs().items():
    if only and not name.startswith(only):
        continue
    print(f"\n### {name}: n={len(y)}, positives={int(y.sum())}, features={X.shape[1]}")
    if explain_only:
        bundle = ModelBundle.load(OUT / f"{name}.joblib")
    else:
        bundle, summary = train_final(name, disease, X, y, dataset, smote=False)
        print(summary[["accuracy", "accuracy_sd", "auc", "auc_sd", "sensitivity", "specificity"]].round(3).to_string())
        print(f"-> chosen {bundle.algorithm} {bundle.metrics['best_params']}, threshold {bundle.threshold:.3f}, "
              f"OOF at threshold {bundle.metrics['at_threshold_oof']}")
        bundle.save(OUT / f"{name}.joblib")

    imp = global_importance(bundle, X)
    imp.to_csv(OUT / f"{name}.importance.csv", index=False)
    save_summary_plot(bundle, X, OUT / f"{name}.shap.png")
    print("top global features:", ", ".join(f"{r.biomarker} [{r.task}]" for r in imp.head(5).itertuples()))

    examples = {
        "patient": {"subject": str(X[y == 1].index[0]), **explain_one(bundle, X[y == 1].iloc[0])},
        "control": {"subject": str(X[y == 0].index[0]), **explain_one(bundle, X[y == 0].iloc[0])},
    }
    (OUT / f"{name}.examples.json").write_text(json.dumps(examples, indent=2))

    card = {"name": name, "disease": disease, "algorithm": bundle.algorithm, "version": bundle.version,
            "trained_at": bundle.trained_at, "dataset": dataset, "features": bundle.features,
            "validation": "nested CV: inner 5-fold GridSearch (AUC), outer 10-fold x 3 repeats",
            **bundle.metrics}
    (OUT / f"{name}.card.json").write_text(json.dumps(card, indent=2, default=float))
    cards[name] = card

rows = [{"model": n, "disease": c["disease"], "algorithm": c["algorithm"],
         "accuracy": c["nested_cv"]["accuracy"], "accuracy_sd": c["nested_cv"]["accuracy_sd"],
         "auc": c["nested_cv"]["auc"], "auc_sd": c["nested_cv"]["auc_sd"],
         "threshold": c["threshold"], "sens_at_thr": c["at_threshold_oof"]["sensitivity"],
         "spec_at_thr": c["at_threshold_oof"]["specificity"]}
        for n, c in ((p.name.removesuffix(".card.json"), json.loads(p.read_text()))
                     for p in sorted(OUT.glob("*.card.json")))]
pd.DataFrame(rows).to_csv(OUT / "final_models_summary.csv", index=False)
print("\n" + pd.DataFrame(rows).round(3).to_string(index=False))
