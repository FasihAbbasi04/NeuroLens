# NeuroLens data manifest

Verified 28 Sep 2026: every dataset below loads in Python (`NeuroLens-repo/.venv`).
Raw data stays out of git. Paths are relative to the folder that contains this repository (override with NEUROLENS_DATA_ROOT).

`OLD` = `NeuroLens (Researcch and Comparisons)/DataSet`

## Ready

| Dataset | Disease | Size | Signal | Path | Licence / cite | Role |
|---|---|---|---|---|---|---|
| **ParkinsonHW (smartphone finger drawing)** | PD | 58 subjects (28 PD, H&Y 1–2.5 / 30 HC), spiral + wave, right hand | Raw x, y (px), t (ms), vx, vy, ax, ay, jx, jy at ~59 Hz on a Vivo X27; DPI x 403.411, y 401.594 | `data/raw/parkinsonhw_smartphone/Dataset/` | CC BY 4.0. Cite PLOS ONE 2025, doi:10.1371/journal.pone.0327733 | **Primary PD dataset.** Same setting as the app (finger on phone) |
| UCI PD spiral drawings (graphics tablet) | PD | 77 (62 PD / 15 HC): `hw_dataset` 25 PD + 15 HC, `new_dataset` 37 PD | Raw X;Y;Z;Pressure;GripAngle;Timestamp;TestID (0 static, 1 dynamic, 2 stability), 7 ms ≈ 143 Hz | `data/raw/uci_pd_spiral/` | CC BY 4.0. Isenkul et al. 2014, doi:10.24432/C5Q01S | PD external test set, pressure ablation |
| DARWIN | AD | 174 (89 AD / 85 HC), 25 tasks × 18 features | Precomputed features only | `OLD/darwin/DARWIN.csv` (`data.csv` is an identical copy) | CC BY 4.0 (UCI 732). Cite Cilia et al. 2022, Eng. Appl. AI 111:104822 | **AD model.** Use tasks 2 (lines), 4 (circle), 24 (clock) |
| CDT.v3 (Roboflow) | Clock quality 0–5 | 8,058 images (train 7,617 / valid 286 / test 155) | Images; labels in `_classes.csv` | `OLD/CDT.v3-icloud_robo.multiclass/` | CC BY 4.0 | Clock scorer → AD feature. **Re-split**: valid/test only contain classes 2 and 4 |
| Kaggle PD augmented A | PD | 1,020 images = 204 originals × 5 augmentations, spiral + wave | Static images | `OLD/Parkinsons Augmented Handwriting DataSet/` | Kaggle (sowmyabarla) | Optional CNN comparison. **Group splits by original ID** |
| Kaggle PD augmented B | PD | 3,264 images (1,632 / 1,632) | Static images | `OLD/Parkinson's Disease Augmented Data of Handdrawings(2)/` | Kaggle (banilkumar20phd7071) | Optional CNN comparison |

## Requested / to request

| Dataset | Why | How | Status |
|---|---|---|---|
| **PaHaW** (37 PD / 38 HC, raw x, y, t, pen status, pressure, tilt, 150 Hz, spiral + words) | Standard PD benchmark the panel expects | Licence signed by Dr. Qurat Ul Ain; access granted 28 Sep 2026 | **Downloaded** to `data/raw/pahaw/PaHaW/` (password-protected zip; password kept out of the repo). Loader: `load_pahaw(task)`; units 0.0254 mm |
| **DARWIN-RAW** (raw x, y, t, pen-down, pressure for all 25 tasks) | Lets the AD side use the same raw-signal feature extractor as the app, instead of precomputed features | Email fontanella@unicas.it (draft in `access_requests/`) | Not sent |

PaHaW licence terms to remember: research use only, no redistribution, no handwriting images as figures without written permission, cite Drotár et al. 2016 (Artif Intell Med 67:39–46) and Drotár et al. 2014 (Comput Methods Programs Biomed 117:405–411), 2-year term.

## Not usable for the kinematic models
- `musaru/PD_PaHaW` (GitHub): precomputed features for 33 of 75 PaHaW subjects, redistributed without a licence file. Cite Shin et al. 2025 (Sci Rep 15:28027) in the literature review only.
- NewHandPD / HandPD: sensor-pen signals without x, y trajectories.

## Papers
- `data/papers/ParkinsonHW_PLOSOne_2025_finger_drawing_smartphone.pdf` (reports 91.2% accuracy with a fused 1D-CNN + BiGRU; the closest prior work to NeuroLens, so it must go in the literature review)
