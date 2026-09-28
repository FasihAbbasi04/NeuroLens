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
