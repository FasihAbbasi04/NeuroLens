"""File-based session storage. One folder per session; easy to inspect and export.

Swap for MongoDB later behind the same functions. Session folders hold no names:
only the anonymous session id, optional demographics, raw strokes and the report.
"""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(os.environ.get("NEUROLENS_STORAGE", Path(__file__).resolve().parents[1] / "storage_data"))


def _dir(session_id: str) -> Path:
    if not session_id.replace("-", "").isalnum():
        raise KeyError(session_id)
    return ROOT / session_id


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def create_session(profile: dict) -> str:
    sid = str(uuid.uuid4())
    d = _dir(sid)
    (d / "tasks").mkdir(parents=True)
    (d / "session.json").write_text(json.dumps({"session_id": sid, "created_at": now(), "profile": profile}, indent=2))
    return sid


def exists(session_id: str) -> bool:
    try:
        return (_dir(session_id) / "session.json").exists()
    except KeyError:
        return False


def load_session(session_id: str) -> dict:
    return json.loads((_dir(session_id) / "session.json").read_text())


def save_task(session_id: str, task_id: str, payload: dict) -> None:
    (_dir(session_id) / "tasks" / f"{task_id}.json").write_text(json.dumps(payload))


def load_tasks(session_id: str) -> dict[str, dict]:
    return {p.stem: json.loads(p.read_text()) for p in sorted((_dir(session_id) / "tasks").glob("*.json"))}


def save_report(session_id: str, report: dict) -> None:
    (_dir(session_id) / "report.json").write_text(json.dumps(report, indent=2))


def load_report(session_id: str) -> dict | None:
    p = _dir(session_id) / "report.json"
    return json.loads(p.read_text()) if p.exists() else None
