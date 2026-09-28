# NeuroLens

Smartphone screening for Parkinson's disease (PD) and Alzheimer's disease (AD) from drawing tasks,
using pressure-free touch features and explainable ML. Final Year Project, FAST-NUCES Islamabad (S26-022-R).

Team: Hamza Ijaz (22I-2330), Ifrah Naseem (22I-2354), Fasih Shahid Abbasi (22I-2235).
Supervisor: Dr. Qurat Ul Ain. Co-supervisor: Mr. Muhammad Owais Idrees.

> Screening aid for research only. Not a diagnostic device.

## Layout

| Path | Contents |
|---|---|
| `ml/neurolens_ml/io` | One stroke format (`Recording`) and loaders for ParkinsonHW, UCI spiral, DARWIN |
| `ml/neurolens_ml/features` | Feature extractor from raw x, y, t (shared by training and the app) |
| `ml/neurolens_ml/models` | Leak-free cross-validation (imputation, scaling, SMOTE inside folds) |
| `ml/scripts` | Experiments: `run_ad_darwin.py`, `run_pd.py` |
| `ml/reports` | Result tables (CSV) and extracted features |
| `ml/artifacts` | Trained model bundles, model cards, SHAP plots |
| `ml/tests` | Unit tests on synthetic spirals |
| `api/` | FastAPI inference service: sessions, raw-stroke uploads, quality checks, PD/AD reports (see `api/README.md`) |
| `mobile/` | Expo React Native app: consent, calibration, 6 drawing tasks, results (see `mobile/README.md`) |
| `docs/` | Data manifest, results |

## Setup

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r ml/requirements.txt
```

Raw data is not in git. Download it as described in `docs/DATA.md`, then set
`NEUROLENS_DATA_ROOT` to the folder that contains `data/` (defaults to `D:\desktop\Desktop\FYP`).

```bash
cd ml
python -m pytest -q tests
python scripts/run_ad_darwin.py
python scripts/run_pd.py
```

## Results so far

See `docs/RESULTS.md`.
