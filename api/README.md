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
| `NEUROLENS_STORAGE` | `api/storage_data` | File backend folder (used when `MONGODB_URI` is unset). Not in git |
| `MONGODB_URI` | unset | MongoDB connection string (Atlas in production). Unset = local files |
| `MONGODB_DB` | `neurolens` | Database name |
| `NEUROLENS_JWT_SECRET` | dev key file | Signs session tokens (HS256, 24 h) |
| `NEUROLENS_DATA_KEY` | dev key file | AES-256-GCM key material for data at rest |
| `NEUROLENS_ENV` | unset | `production` refuses to start without the two keys |
| `NEUROLENS_CORS` | `*` | Allowed origins, comma separated |

## Security

- `POST /v1/sessions` returns a JWT; send it as `Authorization: Bearer <token>` on every session call. A token
  opens only its own session (401 without or with a bad token, 403 for another session's).
- Profiles, strokes and reports are encrypted with AES-256-GCM before storage, bound to their session and task
  so a blob cannot be swapped between records. `DELETE /v1/sessions/{id}` erases a session.

## Deploy (Render + MongoDB Atlas)

1. Create a free MongoDB Atlas cluster, a database user, and allow access from anywhere (0.0.0.0/0) or Render's
   outbound IPs. Copy the connection string.
2. Render dashboard -> New -> Blueprint -> this repository. `render.yaml` defines the service and generates
   the JWT and data keys.
3. In the service's Environment tab, set `MONGODB_URI`. Deploy, then open `https://<service>.onrender.com/health`.
4. In the app's Settings, set the server address to the Render URL.

## Flow

1. `GET /v1/tasks` returns the 5 tasks with instructions and template sizes in mm.
2. `POST /v1/sessions` with `{"consent": true, "age_band": "60-69", ...}` returns `session_id` and `token`.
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

| Task | Used by | Mirrors |
|---|---|---|
| spiral, wave | PD ensemble (`pd_proposal`; `pd_proposal_spiral` if wave is missing), 14 proposal features per task | ParkinsonHW phone drawings |
| lines | AD ensemble (timing, pen lifts, speed, size); the 14 PD line features are measured and shown | DARWIN task 2 |
| clock | AD ensemble (same DARWIN features) + clock score from 8 content and 4 timing features | DARWIN task 24, CDT.v3 |
| memory | memory score from 4 features (design thresholds) | no public dataset |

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
