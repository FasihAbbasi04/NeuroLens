# NeuroLens

Smartphone screening for Parkinson's disease (PD) and Alzheimer's disease (AD) from six short drawing tasks,
using pressure-free touch features, RF + SVM + XGBoost ensembles and SHAP explanations.
Final Year Project S26-022-R, FAST School of Computing, NUCES Islamabad.

Team: Fasih Shahid Abbasi (22I-2235), Hamza Ijaz (22I-2330), Ifrah Naseem (22I-2354).
Supervisor: Dr. Qurat Ul Ain. Co-supervisor: Mr. Muhammad Owais Idrees.

> Research screening tool only. Not a diagnostic device.

## Run it on a new laptop (Windows)

Full step-by-step instructions, with screenshots of what to expect: **[docs/SETUP_GUIDE.md](docs/SETUP_GUIDE.md)**.

1. Install **Git**, **Python 3.10–3.12** (tick "Add to PATH") and **Node.js LTS**.
2. `git clone https://github.com/bobmediamarketing-glitch/FYP.git` and open the folder.
3. Double-click **`SETUP.bat`** (one time, 5–10 minutes).
4. Double-click **`RUN DEMO.bat`** (opens the app at http://localhost:8000) or **`RUN PUBLIC DEMO.bat`**
   (also prints a public link and a QR code for phones, saved in `DEMO_LINK.txt` and `DEMO_QR.png`).
   **`STOP DEMO.bat`** stops it.

A Hugging Face Space package and deploy workflow are included (`.github/workflows/deploy-huggingface.yml`); they need a
Hugging Face PRO account, so the team demo uses the laptop link above (demo-day checklist in the guide).

## Layout

| Path | Contents |
|---|---|
| `mobile/` | Expo React Native app: intro, consent, calibration, 6 drawing tasks, explained results |
| `api/` | FastAPI server: sessions (JWT), uploads, quality checks, reports; also serves the web app |
| `ml/neurolens_ml/` | Feature extraction, models, SHAP explanations, clock and memory analysers |
| `ml/artifacts/` | Trained models and model cards used by the server |
| `ml/scripts/` | Training, validation and base-paper re-implementation scripts |
| `ml/reports/` | Results of every experiment (Markdown/CSV) |
| `deploy/huggingface/` | Builds the Hugging Face Space package |
| `docs/` | Setup guide, codebase guide, progress report, slides, video, brand |
| `scripts/` | Setup and demo scripts behind the `.bat` files |

## Tests

```bash
.venv\Scripts\python -m pytest -q ml\tests
.venv\Scripts\python -m pytest -q api\tests
```

Raw datasets (only needed for retraining) are not in git; see `docs/DATA.md`.
