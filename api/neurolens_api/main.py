"""NeuroLens inference API (M13).

Run:  uvicorn neurolens_api.main:app --reload --app-dir api
Docs: http://localhost:8000/docs
"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import inference, storage
from .schemas import QualityReport, SessionCreate, TaskUpload
from .tasks import TASK_IDS, TASKS

DISCLAIMER = ("NeuroLens is a research screening tool, not a diagnosis. "
              "If a result is Moderate or Elevated, or you have any concerns, please see a doctor.")

app = FastAPI(title="NeuroLens API", version="0.1.0",
              description="Raw drawing strokes in, explainable Parkinson's and Alzheimer's screening results out.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def _require(session_id: str):
    if not storage.exists(session_id):
        raise HTTPException(404, "Session not found")


@app.get("/health")
def health():
    return {"status": "ok", "models": inference.model_versions()}


@app.get("/v1/tasks")
def list_tasks():
    return {"tasks": TASKS}


@app.post("/v1/sessions", status_code=201)
def create_session(body: SessionCreate):
    if not body.consent:
        raise HTTPException(400, "Consent is required before starting.")
    return {"session_id": storage.create_session(body.model_dump())}


@app.post("/v1/sessions/{session_id}/tasks/{task_id}", response_model=QualityReport)
def upload_task(session_id: str, task_id: str, body: TaskUpload):
    _require(session_id)
    if task_id not in TASK_IDS:
        raise HTTPException(404, f"Unknown task '{task_id}'. Valid tasks: {sorted(TASK_IDS)}")
    payload = body.model_dump()
    try:
        report = inference.quality(task_id, payload)
    except Exception as e:  # malformed strokes
        raise HTTPException(422, f"Could not read the drawing: {e}") from e
    if report.accepted:
        payload["uploaded_at"] = storage.now()
        storage.save_task(session_id, task_id, payload)
    return report


@app.post("/v1/sessions/{session_id}/analyze")
def analyze(session_id: str):
    _require(session_id)
    tasks = storage.load_tasks(session_id)
    if not tasks:
        raise HTTPException(400, "No tasks uploaded yet.")
    report = {
        "session_id": session_id,
        "created_at": storage.now(),
        "completed_tasks": sorted(tasks),
        "parkinsons": inference.pd_result(tasks),
        "alzheimers": inference.ad_result(tasks),
        "clock_drawing": inference.clock_result(tasks),
        "models": inference.model_versions(),
        "disclaimer": DISCLAIMER,
    }
    storage.save_report(session_id, report)
    return report


@app.get("/v1/sessions/{session_id}/report")
def get_report(session_id: str):
    _require(session_id)
    report = storage.load_report(session_id)
    if report is None:
        raise HTTPException(404, "No report yet. Call /analyze first.")
    return report
