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
| `ad_darwin_app_tasks` | DARWIN tasks 2, 4, 24, robust app-reproducible features (7 per task), 89 AD / 85 HC | RandomForest | 0.769 ± 0.102 | 0.858 ± 0.095 | 0.441 | 0.854 | 0.753 |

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

## AD features the app can reproduce (M13) — 28 Sep 2026

The AD model must receive the same features from phone strokes that DARWIN computed on its tablet. Features whose exact
published definitions we cannot reproduce (dispersion index, GMRT) or that depend heavily on the tablet's filtering and
sampling rate (acceleration, jerk) were dropped. The deployed model uses 7 features per task: total time, on-surface time,
pen-up time, number of pen-downs, mean speed, x-extent and y-extent.

| AD feature set (tasks 2, 4, 24) | Features | RF accuracy | RF AUC |
|---|---|---|---|
| Phone-computable (11 per task) | 33 | 0.784 | 0.862 |
| Reproducible incl. acc/jerk (9 per task) | 27 | 0.792 | 0.858 |
| **Robust: timing, pen-downs, speed, extent (7 per task) — deployed** | 21 | 0.771 | 0.857 |

(Repeated 10-fold × 3, fixed hyperparameters; the nested-CV result for the deployed model is in the table above.)

Unit mapping, derived from DARWIN itself: coordinates are 0.01 mm with the tablet x axis along the paper's vertical
(task 2 horizontal line: healthy median x-extent 451 vs y-extent 4798), times in ms, speed in 0.01 mm/ms.
A unit test checks that synthetic phone drawings at normal speed land near DARWIN's healthy medians.
Final calibration must use healthy volunteers drawing on the app.

## PaHaW (panel's standard PD benchmark) — 28 Sep 2026

PaHaW: 37 PD (all recorded ON medication) / 38 HC, pen on paper over a Wacom Intuos 4M, 150 Hz, 8 tasks.
Units were checked from the data: coordinates are 1000 lpi (0.0254 mm); the X span over all files is 221.6 mm against the
tablet's 223.5 mm active width. Two files contain corrupt trailing epoch timestamps and are cleaned by the loader.
Repeated stratified 10-fold × 3 (5 for the spiral), fixed hyperparameters.

### Modality ablation, all 8 tasks (`reports/pahaw_modality_ablation.csv`)

| Feature set | Features | LogReg acc | LogReg AUC | SVM AUC |
|---|---|---|---|---|
| **Phone-computable only** | 124 | **0.693** | **0.712** | **0.728** |
| + pressure | 140 | 0.668 | 0.723 | 0.731 |
| + in-air (hover) movement | 156 | 0.723 | 0.750 | 0.697 |
| + pressure + in-air (full tablet) | 172 | 0.704 | 0.753 | 0.685 |
| In-air movement only | 32 | 0.610 | 0.666 | 0.481 |

**Finding:** removing pressure and hover, the two signals a phone cannot record, costs about 0.02–0.04 AUC on PaHaW.
This is direct support for the pressure-agnostic hypothesis on the benchmark the panel asked for.

### Other PaHaW results

| Experiment | Result |
|---|---|
| Spiral only, phone features (n = 72) | LogReg 0.585 acc, AUC 0.678; adding pressure does not help (AUC 0.656) |
| Single tasks (phone features) | AUC 0.57–0.70; best: letter "l" (RF 0.704) and sentence (RF 0.699) |
| Train PaHaW (paper) → test ParkinsonHW (phone), per-dataset healthy normalisation | RF 0.793 acc, AUC 0.869 |
| Train ParkinsonHW (phone) → test PaHaW (paper), per-dataset healthy normalisation | RF 0.583 acc, AUC 0.650 |

Interpretation: PaHaW is harder than ParkinsonHW. Its patients are medicated and further along (mean 8.4 years since
diagnosis), and pen-on-paper spirals barely differ between groups (median turns, width, speed and tremor power are close).
A model trained on tablet data transfers to phone data reasonably well once each dataset is normalised to its own healthy
controls, but not the other way round. Compared with the 97% figures the panel quoted, these results come from generic,
task-level, pressure-free features and honest cross-validation.

## Clock scorer (M10) — 28 Sep 2026

CDT.v3 (Roboflow, CC BY 4.0): 8,058 images = 2,980 source drawings × ~3 augmentations, from 2,662 people, labelled with the
NHATS-style 0–5 score (hands at "ten past eleven"). The shipped valid/test splits only contain scores 2 and 4, so the data is
re-split with 5-fold StratifiedGroupKFold **by person**. Model: frozen ImageNet EfficientNet-B0 embeddings (1280-d, computed once
on CPU) → standardised → balanced multinomial logistic regression (C = 0.005, chosen on fold-1 training data only).

| Metric | Per image (mean ± SD over folds) | Per source drawing |
|---|---|---|
| Exact score accuracy (6 classes) | 0.702 ± 0.017 | **0.723** |
| Within ±1 point | 0.941 ± 0.008 | **0.955** |
| Quadratic weighted kappa | 0.732 ± 0.027 | **0.771** |
| Macro-F1 | 0.527 ± 0.047 | 0.589 |
| Mean absolute error of expected score | 0.473 ± 0.011 | 0.460 |
| **Impaired (0–3) vs normal (4–5) AUC** | 0.909 ± 0.020 | **0.920** |

Confusion matrix and model card: `ml/artifacts/clock_scorer.confusion.png`, `clock_scorer.card.json`. Most errors are between
neighbouring scores (4 vs 5, 3 vs 4); scores 0–2 are rare (34–71 source drawings each).

Deployment: the API renders the app's clock strokes as black ink on white at 180 px (`clock/render.py`) and returns
`clock_drawing` = score, label, expected score and impaired probability. It is reported next to the AD result but is **not** an
input to the AD model, because DARWIN has no clock images to learn that combination from. The app's clock instruction was
changed from 11:05 to the standard 11:10 so hand placement matches what the scorer learned; DARWIN's features only use timing,
speed and size, so they are unaffected. Limitation: training images are scanned pen drawings; finger drawings on a phone look
cleaner, so the score should be checked on volunteer drawings.
