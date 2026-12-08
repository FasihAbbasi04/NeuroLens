"""Export every collected session (MongoDB or local files) into a study dataset for analysis and retraining.

Writes exports/<date>/:
  sessions.csv          one row per session: profile, completed tasks, PD/AD results, clock and memory scores
  strokes/<session>.json  the raw strokes of every task (decrypted), for retraining the models
Join sessions.csv to the clinical data sheets with the session id written on each sheet.

Run on the laptop that holds the encryption keys (api/storage_data/.dev_keys.json, or the NEUROLENS_* variables):
  .venv\\Scripts\\python api\\scripts\\export_dataset.py            (local files)
  set MONGODB_URI first (or use database.txt via RUN DEMO) to export from MongoDB Atlas
The export contains health data: keep it on university-controlled storage, never commit or share it.
"""
import csv
import json
import os
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "api"), str(REPO / "ml")]
db_file = REPO / "database.txt"
if not os.environ.get("MONGODB_URI") and db_file.exists():
    os.environ["MONGODB_URI"] = db_file.read_text().strip()

from neurolens_api import storage  # noqa: E402


def session_ids() -> list[str]:
    db = storage._db()
    if db is not None:
        return [r["_id"] for r in db.sessions.find({}, {"_id": 1})]
    return sorted(p.name for p in storage.ROOT.iterdir() if (p / "session.json").exists())


def main():
    out = REPO / "exports" / date.today().isoformat()
    (out / "strokes").mkdir(parents=True, exist_ok=True)
    rows = []
    for sid in session_ids():
        try:
            s, tasks, rep = storage.load_session(sid), storage.load_tasks(sid), storage.load_report(sid) or {}
        except Exception as e:                       # e.g. written with another key
            print(f"skipped {sid}: {type(e).__name__}")
            continue
        pd_, ad = rep.get("parkinsons") or {}, rep.get("alzheimers") or {}
        rows.append({"session_id": sid, "created_at": s["created_at"], **{f"profile_{k}": v for k, v in (s["profile"] or {}).items()},
                     "tasks": " ".join(sorted(tasks)),
                     "pd_probability": pd_.get("probability"), "pd_level": pd_.get("level"),
                     "pd_ensemble": (pd_.get("components") or {}).get("ensemble"), "pd_deep": (pd_.get("components") or {}).get("deep"),
                     "ad_probability": ad.get("probability"), "ad_level": ad.get("level"), "ad_model_level": ad.get("model_level"),
                     "clock_score": (rep.get("clock_score") or {}).get("score"), "memory_score": (rep.get("memory_score") or {}).get("score")})
        (out / "strokes" / f"{sid}.json").write_text(json.dumps(tasks), encoding="utf-8")
    cols = sorted({k for r in rows for k in r}, key=lambda k: (not k.startswith("session"), k))
    with open(out / "sessions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"exported {len(rows)} sessions to {out}")


if __name__ == "__main__":
    main()
