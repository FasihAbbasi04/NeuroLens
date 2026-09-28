# Results log

Repeated stratified 10-fold CV × 5 repeats, mean ± SD across folds. Preprocessing and SMOTE are fit inside each training fold.
Fixed, untuned hyperparameters (tuning via nested CV is a later step). Full tables: `ml/reports/*.csv`.

## Alzheimer's (DARWIN, 89 AD / 85 HC) — 28 Sep 2026

| Experiment | Features | Best model | Accuracy | AUC |
|---|---|---|---|---|
| E1a App tasks (2, 4, 24), all features incl. pressure and in-air | 54 | SVM / RF | 0.804 / 0.800 | 0.837 / 0.864 |
| **E1b App tasks, phone-computable features only (deployable)** | 33 | RF | **0.787** | **0.861** |
| E2 All 25 tasks, phone-computable only | 275 | RF | 0.889 | 0.966 |
| E4 E1b without SMOTE | 33 | RF | 0.788 | 0.863 |

Findings: dropping pressure and hover costs almost nothing (AUC 0.864 → 0.861). The gap to 25 tasks comes from the shorter task battery.
SMOTE has no effect on a balanced dataset, as expected.

## Parkinson's — 28 Sep 2026

| Experiment | n (PD) | Best model | Accuracy | AUC |
|---|---|---|---|---|
| ParkinsonHW spiral, finger on phone | 58 (28) | LogReg | 0.884 | 0.957 |
| ParkinsonHW wave, finger on phone | 58 (28) | LogReg | 0.868 | 0.947 |
| **ParkinsonHW spiral + wave** | 58 (28) | LogReg | **0.942** | **0.987** |
| UCI static spiral, tablet, phone-computable features | 76 (61) | XGBoost / RF | 0.839 | 0.869–0.886 |
| UCI static spiral + pressure (tablet upper bound) | 76 (61) | SVM / XGBoost | 0.897 / 0.893 | 0.868 / 0.906 |
| E6 Train phone (ParkinsonHW) → test tablet (UCI) | 76 (61) | RF | 0.789 | 0.727, specificity 0.13 |

Findings: phone finger-drawing features alone separate early PD (H&Y 1–2.5) from controls with an interpretable model,
matching the 91.2% reported by the ParkinsonHW authors with a CNN-BiGRU. Pressure adds a little on tablet data.
A model trained on phone data does not transfer to tablet pens (it flags almost everyone), so the app needs
calibration on its own healthy-volunteer data and per-device normalisation. UCI has only 15 controls, so its
specificity estimates are unstable.

Caveats: small samples (wide fold SD); no hyperparameter tuning yet; no held-out external phone dataset yet.

## Final models (M9) — nested CV, 28 Sep 2026

Inner 5-fold GridSearch (AUC) picks hyperparameters; outer stratified 10-fold × 3 repeats only scores, so these numbers
are not tuned on their own test folds. Logistic regression is preferred when within 0.01 AUC of the best model.
The screening threshold is the one with the highest specificity at ≥ 80% sensitivity on out-of-fold predictions.
Bundles, model cards, SHAP plots and example explanations are in `ml/artifacts/`.

| Model | Data | Algorithm | Accuracy | AUC | Threshold | Sensitivity @thr | Specificity @thr |
|---|---|---|---|---|---|---|---|
| `pd_spiral_wave` | ParkinsonHW, 28 PD / 30 HC | LogReg (C=1) | 0.927 ± 0.096 | 0.967 ± 0.088 | 0.369 | 0.929 | 0.967 |
| `pd_spiral` | ParkinsonHW, spiral only | LogReg (C=1) | 0.899 ± 0.121 | 0.950 ± 0.097 | 0.475 | 0.821 | 0.933 |
| `ad_darwin_app_tasks` | DARWIN tasks 2, 4, 24, phone features, 89 AD / 85 HC | RandomForest | 0.778 ± 0.109 | 0.857 ± 0.091 | 0.497 | 0.820 | 0.765 |

## Explainability (M11)

Top global biomarkers (mean |SHAP|):
- **PD (spiral + wave):** speed peaks per second on the spiral (lower in PD, since patients draw more slowly), wobble around the wave,
  speed variability on the spiral, jerk on the wave.
- **AD:** time to finish and pen-lifted time on the line task, then time and pauses on the clock task. This agrees with the DARWIN
  SHAP study (Healthcare Technology Letters 2025), which found time-related features most discriminative.

Each prediction returns a risk level (Low / Moderate / Elevated), the probability and threshold, and the top 3 biomarkers.
Each biomarker comes with the person's value, its percentile among healthy training subjects, its SHAP contribution and a
plain-language sentence, for example: "Tremor / jerkiness: average jerk in the wave task is higher than 90% of healthy people,
which raises the risk estimate."

Caveat: the healthy reference ranges come from the training datasets for now. They should be replaced with ranges from our own
app volunteers once that data is collected.
