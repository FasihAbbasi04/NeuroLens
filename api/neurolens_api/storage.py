"""Session storage: MongoDB when MONGODB_URI is set (production, Render + MongoDB Atlas), else local files.

Both backends store the same records and encrypt everything personal (profile, strokes, report) with
AES-256-GCM before writing (security.encrypt). Records hold no names: only the anonymous session id,
optional demographics, raw strokes and the report.
"""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from .security import decrypt, encrypt

ROOT = Path(os.environ.get("NEUROLENS_STORAGE", Path(__file__).resolve().parents[1] / "storage_data"))


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _valid(session_id: str) -> bool:
    return len(session_id) <= 64 and session_id.replace("-", "").isalnum()


# ---- MongoDB -------------------------------------------------------------------------------------------------

@lru_cache
def _db():
    uri = os.environ.get("MONGODB_URI")
    if not uri:
        return None
    if uri == "mongomock://":                      # tests
        import mongomock
        client = mongomock.MongoClient()
    else:
        from pymongo import MongoClient
        client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    db = client[os.environ.get("MONGODB_DB", "neurolens")]
    db.tasks.create_index([("session_id", 1), ("task_id", 1)], unique=True)
    return db


# ---- File backend helpers ------------------------------------------------------------------------------------

def _dir(session_id: str) -> Path:
    if not _valid(session_id):
        raise KeyError(session_id)
    return ROOT / session_id


def _write(path: Path, obj, context: str) -> None:
    path.write_text(json.dumps({"enc": encrypt(obj, context)}))


def _read(path: Path, context: str):
    return decrypt(json.loads(path.read_text())["enc"], context)


# ---- Public API ------------------------------------------------------------------------------------------------

def create_session(profile: dict) -> str:
    sid = str(uuid.uuid4())
    record = {"created_at": now(), "profile": encrypt(profile, sid)}
    db = _db()
    if db is not None:
        db.sessions.insert_one({"_id": sid, **record})
    else:
        d = _dir(sid)
        (d / "tasks").mkdir(parents=True)
        (d / "session.json").write_text(json.dumps({"session_id": sid, **record}))
    return sid


def exists(session_id: str) -> bool:
    if not _valid(session_id):
        return False
    db = _db()
    if db is not None:
        return db.sessions.count_documents({"_id": session_id}, limit=1) > 0
    return (_dir(session_id) / "session.json").exists()


def load_session(session_id: str) -> dict:
    db = _db()
    rec = db.sessions.find_one({"_id": session_id}) if db is not None else json.loads((_dir(session_id) / "session.json").read_text())
    return {"session_id": session_id, "created_at": rec["created_at"], "profile": decrypt(rec["profile"], session_id)}


def save_task(session_id: str, task_id: str, payload: dict) -> None:
    ctx = f"{session_id}/{task_id}"
    db = _db()
    if db is not None:
        db.tasks.replace_one({"session_id": session_id, "task_id": task_id},
                             {"session_id": session_id, "task_id": task_id, "uploaded_at": now(), "data": encrypt(payload, ctx)},
                             upsert=True)
    else:
        _write(_dir(session_id) / "tasks" / f"{task_id}.json", payload, ctx)


def load_tasks(session_id: str) -> dict[str, dict]:
    db = _db()
    if db is not None:
        return {r["task_id"]: decrypt(r["data"], f"{session_id}/{r['task_id']}")
                for r in db.tasks.find({"session_id": session_id}).sort("task_id", 1)}
    return {p.stem: _read(p, f"{session_id}/{p.stem}") for p in sorted((_dir(session_id) / "tasks").glob("*.json"))}


def save_report(session_id: str, report: dict) -> None:
    ctx = f"{session_id}/report"
    db = _db()
    if db is not None:
        db.sessions.update_one({"_id": session_id}, {"$set": {"report": encrypt(report, ctx), "analysed_at": now()}})
    else:
        _write(_dir(session_id) / "report.json", report, ctx)


def load_report(session_id: str) -> dict | None:
    ctx = f"{session_id}/report"
    db = _db()
    if db is not None:
        rec = db.sessions.find_one({"_id": session_id}, {"report": 1})
        return decrypt(rec["report"], ctx) if rec and rec.get("report") else None
    p = _dir(session_id) / "report.json"
    return _read(p, ctx) if p.exists() else None


def delete_session(session_id: str) -> None:
    """Right to erasure (PRD section 13): removes the session, its strokes and its report."""
    db = _db()
    if db is not None:
        db.tasks.delete_many({"session_id": session_id})
        db.sessions.delete_one({"_id": session_id})
    else:
        import shutil
        shutil.rmtree(_dir(session_id), ignore_errors=True)
