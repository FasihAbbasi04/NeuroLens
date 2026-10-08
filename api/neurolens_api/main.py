"""NeuroLens inference API (M13).

Run:  uvicorn neurolens_api.main:app --reload --app-dir api
Docs: http://localhost:8000/docs

Creating a session returns a JWT; every other session endpoint needs it as "Authorization: Bearer <token>",
and a token only opens its own session.
"""
from __future__ import annotations

import os

import jwt
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import inference, security, storage
from .schemas import QualityReport, SessionCreate, TaskUpload
from .tasks import TASK_IDS, TASKS

DISCLAIMER = ("NeuroLens is a research screening tool, not a diagnosis. "
              "If a result is Moderate or Elevated, or you have any concerns, please see a doctor.")

app = FastAPI(title="NeuroLens API", version="0.1.0",
              description="Raw drawing strokes in, explainable Parkinson's and Alzheimer's screening results out.")
app.add_middleware(CORSMiddleware, allow_origins=os.environ.get("NEUROLENS_CORS", "*").split(","),
                   allow_methods=["*"], allow_headers=["*"])


def _require(session_id: str, authorization: str | None = Header(None)) -> str:
    """The session must exist and the bearer token must have been issued for it."""
    if not storage.exists(session_id):
        raise HTTPException(404, "Session not found")
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Missing session token.", headers={"WWW-Authenticate": "Bearer"})
    try:
        sub = security.session_from_token(authorization.split(" ", 1)[1])
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid or expired session token.", headers={"WWW-Authenticate": "Bearer"}) from None
    if sub != session_id:
        raise HTTPException(403, "This token belongs to a different session.")
    return session_id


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
    sid = storage.create_session(body.model_dump())
    return {"session_id": sid, "token": security.issue_token(sid), "token_type": "bearer",
            "expires_in_s": security.TOKEN_HOURS * 3600}


@app.post("/v1/sessions/{session_id}/tasks/{task_id}", response_model=QualityReport)
def upload_task(task_id: str, body: TaskUpload, session_id: str = Depends(_require)):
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
def analyze(session_id: str = Depends(_require)):
    tasks = storage.load_tasks(session_id)
    if not tasks:
        raise HTTPException(400, "No tasks uploaded yet.")
    report = {
        "session_id": session_id,
        "created_at": storage.now(),
        "completed_tasks": sorted(tasks),
        "parkinsons": inference.pd_result(tasks),
        "alzheimers": inference.ad_result(tasks),
        # Shown beside the Alzheimer's risk (proposal output: scores with healthy ranges and flags).
        "clock_score": inference.clock_result(tasks),
        "memory_score": inference.memory_result(tasks),
        "models": inference.model_versions(),
        "disclaimer": DISCLAIMER,
    }
    inference.combine_alzheimers(report["alzheimers"], report["clock_score"], report["memory_score"])
    storage.save_report(session_id, report)
    return report


@app.get("/v1/sessions/{session_id}/report")
def get_report(session_id: str = Depends(_require)):
    report = storage.load_report(session_id)
    if report is None:
        raise HTTPException(404, "No report yet. Call /analyze first.")
    return report


@app.delete("/v1/sessions/{session_id}", status_code=204)
def delete_session(session_id: str = Depends(_require)):
    """Deletes the session, its drawings and its report (right to erasure)."""
    storage.delete_session(session_id)


# ---- Web app (optional): serve the exported Expo web build from the same origin -------------------------------------
# Set NEUROLENS_WEB_DIR to mobile/dist (after `npx expo export --platform web`) to host the app and the API on one
# address, e.g. behind a tunnel or on Hugging Face Spaces. API routes above take precedence; any other path returns
# the app's index.html so client-side routes like /task/spiral load on refresh.
_WEB = os.environ.get("NEUROLENS_WEB_DIR")
if _WEB and os.path.isdir(_WEB):
    from fastapi.responses import FileResponse
    from fastapi.staticfiles import StaticFiles

    app.mount("/_expo", StaticFiles(directory=os.path.join(_WEB, "_expo")), name="expo-static")
    if os.path.isdir(os.path.join(_WEB, "assets")):
        app.mount("/assets", StaticFiles(directory=os.path.join(_WEB, "assets")), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def web_app(path: str):
        f = os.path.normpath(os.path.join(_WEB, path))
        if path and f.startswith(os.path.normpath(_WEB)) and os.path.isfile(f):
            return FileResponse(f)
        return FileResponse(os.path.join(_WEB, "index.html"))
