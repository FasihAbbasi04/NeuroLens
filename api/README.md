# NeuroLens API

FastAPI service: the app uploads raw strokes per task; the API checks quality, computes features
with the same code used for training (`neurolens_ml`), runs the PD and AD models and returns an
explainable report.

## Run

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r api/requirements.txt
cd api
../.venv/Scripts/python -m uvicorn neurolens_api.main:app --reload --port 8000
```

Interactive docs: http://localhost:8000/docs

Environment variables:

| Variable | Default | Meaning |
|---|---|---|
| `NEUROLENS_ARTIFACTS` | `ml/artifacts` | Folder with the trained `.joblib` bundles |
| `NEUROLENS_STORAGE` | `api/storage_data` | Session folders (raw strokes, reports). Not in git |

## Flow

1. `GET /v1/tasks` returns the 6 tasks with instructions and template sizes in mm.
2. `POST /v1/sessions` with `{"consent": true, "age_band": "60-69", ...}` returns `session_id`.
3. For each task: `POST /v1/sessions/{id}/tasks/{task_id}` with raw strokes; returns a quality report. Redo the task if `accepted` is false.
4. `POST /v1/sessions/{id}/analyze` returns the report; `GET /v1/sessions/{id}/report` fetches it again.

## Upload format

```json
{
  "device": {"model": "SM-A145F", "os": "Android 14", "dpi": [401.0, 403.0], "touch_rate_hz": 120, "input": "finger"},
  "hand": "dominant",
  "points": [[x_mm, y_mm, t_ms, pen_state], ...]
}
```

`pen_state` is 1 while the finger touches the screen and 0 at a lift. Convert pixels to mm on the phone with the screen DPI.

## Tasks and models

| Task | Model | Mirrors |
|---|---|---|
| spiral, wave | PD (`pd_spiral_wave`; `pd_spiral` if wave is missing) | ParkinsonHW phone drawings |
| lines, circle, clock | AD (`ad_darwin_app_tasks`) | DARWIN tasks 2, 4, 24 |
| memory | none yet (stored for analysis) | — |

## Report (shortened)

```json
{
  "parkinsons": {"level": "Elevated", "probability": 0.986, "threshold": 0.369, "model": "pd_spiral_wave",
    "top_biomarkers": [{"biomarker": "Tremor / jerkiness", "task": "spiral", "band": "high", "effect": "raises risk",
      "summary": "Tremor / jerkiness: overall jerkiness ... is higher than 90% of healthy people, which raises the risk estimate."}]},
  "alzheimers": {"level": "Low", "...": "..."},
  "disclaimer": "NeuroLens is a research screening tool, not a diagnosis. ..."
}
```

## Demo and tests

```bash
cd api
../.venv/Scripts/python scripts/demo_session.py --subject phw_003   # needs the server running
../.venv/Scripts/python -m pytest -q
```

The report also contains `clock_drawing`: an NHATS-style 0–5 clock score from the rendered clock drawing (needs torch; see `ml/requirements.txt`).

Not done yet: authentication (JWT), MongoDB storage, deployment.
