"""Turns uploaded strokes into PD and AD screening results using the trained bundles."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import numpy as np

from neurolens_ml.explain.shap_explain import explain_one
from neurolens_ml.features.darwin_like import ad_feature_row
from neurolens_ml.features.kinematics import extract_features
from neurolens_ml.io.strokes import Recording
from neurolens_ml.models.final import ModelBundle

from .schemas import QualityReport
from .tasks import AD_TASKS

ARTIFACTS = Path(os.environ.get("NEUROLENS_ARTIFACTS", Path(__file__).resolve().parents[2] / "ml" / "artifacts"))
MIN_POINTS, MIN_SECONDS, MIN_EXTENT_MM, MIN_RATE_HZ = 30, 1.0, 5.0, 30.0


@lru_cache
def bundle(name: str) -> ModelBundle:
    return ModelBundle.load(ARTIFACTS / f"{name}.joblib")


def to_recording(task_id: str, payload: dict) -> Recording:
    return Recording.from_app_json({"task_id": task_id, **payload})


def quality(task_id: str, payload: dict) -> QualityReport:
    rec = to_recording(task_id, payload)
    issues = []
    down = rec.pen == 1
    dur = float(rec.t[-1] / 1000.0) if rec.t.size else 0.0
    rate = float(1000.0 / np.median(np.diff(rec.t[down]))) if down.sum() > 2 else None
    if down.sum() < MIN_POINTS:
        issues.append(f"Too few touch points ({int(down.sum())}); please redo the task.")
    if dur < MIN_SECONDS:
        issues.append("The drawing was too short; please take your time.")
    if down.any() and max(np.ptp(rec.x[down]), np.ptp(rec.y[down])) < MIN_EXTENT_MM:
        issues.append("The drawing is very small; please follow the template.")
    if rate is not None and rate < MIN_RATE_HZ:
        issues.append(f"The screen reported touches at only {rate:.0f} Hz; results may be less reliable.")
    blocking = [i for i in issues if "Hz" not in i]
    return QualityReport(task_id=task_id, accepted=not blocking, n_points=int(rec.t.size),
                         duration_s=round(dur, 2), sampling_hz=None if rate is None else round(rate, 1), issues=issues)


def pd_result(tasks: dict[str, dict]) -> dict | None:
    if "spiral" not in tasks:
        return None
    sp = extract_features(to_recording("spiral", tasks["spiral"]), spiral=True)
    row = {f"sp_{k}": v for k, v in sp.items()}
    if "wave" in tasks:
        wv = extract_features(to_recording("wave", tasks["wave"]), spiral=False)
        row.update({f"wv_{k}": v for k, v in wv.items()})
        b = bundle("pd_spiral_wave")
    else:
        b = bundle("pd_spiral")
    res = explain_one(b, {f: row.get(f, np.nan) for f in b.features})
    res["tasks_used"] = [t for t in ("spiral", "wave") if t in tasks]
    return res


def ad_result(tasks: dict[str, dict]) -> dict | None:
    present = [t for t in AD_TASKS if t in tasks]
    if not present:
        return None
    row = ad_feature_row({t: to_recording(t, tasks[t]) for t in present})
    b = bundle("ad_darwin_app_tasks")
    res = explain_one(b, {f: row.get(f, np.nan) for f in b.features})
    res["tasks_used"] = present
    if len(present) < len(AD_TASKS):
        res["note"] = "Some Alzheimer's tasks were skipped; missing values were filled with typical values, so this result is less reliable."
    return res


def model_versions() -> dict:
    out = {}
    for name in ("pd_spiral_wave", "pd_spiral", "ad_darwin_app_tasks"):
        try:
            b = bundle(name)
            out[name] = {"algorithm": b.algorithm, "version": b.version, "trained_at": b.trained_at}
        except FileNotFoundError:
            out[name] = None
    return out


@lru_cache
def clock_scorer():
    from neurolens_ml.clock.scorer import ClockScorer
    return ClockScorer.load(ARTIFACTS / "clock_scorer.joblib")


def clock_result(tasks: dict[str, dict]) -> dict | None:
    """NHATS-style clock score (0-5) from the rendered clock drawing. Reported alongside the AD result;
    not an input to the AD model, because DARWIN has no clock images to train that combination on."""
    if "clock" not in tasks:
        return None
    try:
        from neurolens_ml.clock.render import render_clock
        res = clock_scorer().score_image(render_clock(to_recording("clock", tasks["clock"])))
    except (FileNotFoundError, ImportError) as e:
        return {"available": False, "note": f"Clock scoring is not available on this server ({type(e).__name__})."}
    res["available"] = True
    res["summary"] = (f"Clock drawing scored {res['score']} out of 5: {res['label'].lower()}. "
                      "Scores of 3 or less are usually followed up with a memory check.")
    return res
