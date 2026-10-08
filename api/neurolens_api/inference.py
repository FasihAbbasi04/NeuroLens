"""Turns uploaded strokes into the proposal's screening report (proposal V3, sections 3.3-3.5).

Parkinson's: RF+SVM+XGBoost ensemble on the 14 proposal PD features of the spiral and wave plus 5 additional
             measures per task (ParkinsonHW; team decision, labelled "additional" in the report); the 14 line
             features are measured and shown, but no public PD dataset has line drawings to train on.
Alzheimer's: ensemble on DARWIN-compatible timing, pen-lift, speed and size features of the lines and clock
             tasks, plus two scores shown beside the risk: the clock score (8 proposal clock-content features,
             validated on CDT.v3) and the memory score (4 proposal memory features, design thresholds).
Every model result carries SHAP values, split by activity.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import numpy as np

from neurolens_ml.explain.heatmap import channel_weights, heatmap
from neurolens_ml.explain.shap_explain import explain_one
from neurolens_ml.features import proposal_pd
from neurolens_ml.features.darwin_like import ad_feature_row
from neurolens_ml.io.strokes import Recording
from neurolens_ml.models.final import ModelBundle

from .schemas import QualityReport
from .tasks import AD_TASKS

ARTIFACTS = Path(os.environ.get("NEUROLENS_ARTIFACTS", Path(__file__).resolve().parents[2] / "ml" / "artifacts"))
MIN_POINTS, MIN_SECONDS, MIN_EXTENT_MM, MIN_RATE_HZ = 30, 1.0, 5.0, 30.0
PD_MODEL, PD_SPIRAL_MODEL, AD_MODEL = "pd_plus", "pd_plus_spiral", "ad_proposal"
MODELS = (PD_MODEL, PD_SPIRAL_MODEL, AD_MODEL)


@lru_cache
def bundle(name: str) -> ModelBundle:
    return ModelBundle.load(ARTIFACTS / f"{name}.joblib")


def to_recording(task_id: str, payload: dict) -> Recording:
    return Recording.from_app_json({"task_id": task_id, **payload})


def _event(payload: dict, name: str):
    return next((e.get("value") for e in payload.get("events", []) if e.get("type") == name), None)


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


def _clean(d: dict) -> dict:
    return {k: (None if isinstance(v, float) and not np.isfinite(v) else round(float(v), 4)) for k, v in d.items()}


def pd_result(tasks: dict[str, dict]) -> dict | None:
    if "spiral" not in tasks:
        return None
    row = {f"sp_{k}": v for k, v in proposal_pd.extract(to_recording("spiral", tasks["spiral"]), "spiral", extras=True).items()}
    if "wave" in tasks:
        row.update({f"wv_{k}": v for k, v in proposal_pd.extract(to_recording("wave", tasks["wave"]), "wave", extras=True).items()})
        b = bundle(PD_MODEL)
    else:
        b = bundle(PD_SPIRAL_MODEL)
    res = explain_one(b, {f: row.get(f, np.nan) for f in b.features})
    extra = {f"sp_{k}" for k in proposal_pd.EXTRAS["spiral"]} | {f"wv_{k}" for k in proposal_pd.EXTRAS["wave"]}
    for item in res["top_biomarkers"] + res["all_features"]:
        item["additional"] = item["feature"] in extra        # not one of the proposal's 14 features
    res["heatmaps"] = [heatmap(to_recording(t, tasks[t]), t, channel_weights(res["all_features"], t))
                       for t in ("spiral", "wave") if t in tasks]
    res["tasks_used"] = [t for t in ("spiral", "wave") if t in tasks]
    if "lines" in tasks:                       # proposal 3-line task
        res["lines_measurements"] = {
            "features": _clean(proposal_pd.extract(to_recording("lines", tasks["lines"]), "lines")),
            "note": "Measured from your line drawing but not used by the model: no public Parkinson's dataset "
                    "has this task yet, so there is no healthy reference to compare against.",
        }
    return res


def ad_result(tasks: dict[str, dict]) -> dict | None:
    present = [t for t in AD_TASKS if t in tasks]
    if not present:
        return None
    row = ad_feature_row({t: to_recording(t, tasks[t]) for t in present})
    b = bundle(AD_MODEL)
    res = explain_one(b, {f: row.get(f, np.nan) for f in b.features})
    res["tasks_used"] = present
    shap_task = {"lines_repeat": "line drawing", "clock": "clock drawing"}      # describe() names of DARWIN tasks
    res["heatmaps"] = [{**heatmap(to_recording(t, tasks[t]), t, channel_weights(res["all_features"], shap_task[t])),
                        "task": t} for t in present]
    if len(present) < len(AD_TASKS):
        res["note"] = "Some Alzheimer's tasks were skipped; missing values were filled with typical values, so this result is less reliable."
    return res


def model_versions() -> dict:
    out = {}
    for name in MODELS:
        try:
            b = bundle(name)
            out[name] = {"algorithm": b.algorithm, "version": b.version, "trained_at": b.trained_at}
        except FileNotFoundError:
            out[name] = None
    return out


# ---- clock score -------------------------------------------------------------------------------------------

CLOCK_LABELS = {
    "clock_completeness": ("Numbers present", "numbers found (of 12)", True),
    "number_sequence_correct": ("Number order", "share of numbers in the right place", True),
    "hands_present": ("Hands drawn", "clock hands found (of 2)", True),
    "hands_correct": ("Hands at 11:10", "hands pointing to 11 and 2 (of 2)", True),
    "number_spatial_distribution": ("Number spacing", "unevenness of the gaps between numbers", False),
    "left_right_balance": ("Left-right balance", "imbalance of numbers between the two halves", False),
    "number_size_consistency": ("Number size", "variation in number height", False),
}
SCORE_LABELS = {5: "Normal", 4: "Mild errors", 3: "Moderate errors", 2: "Marked errors", 1: "Severe errors",
                0: "Not recognisable as a clock"}


@lru_cache
def clock_composite():
    import joblib

    return joblib.load(ARTIFACTS / "clock_composite.joblib")


def clock_result(tasks: dict[str, dict]) -> dict | None:
    """The proposal's 8 clock-content and 4 timing features, combined into a 0-5 clock score (NHATS scale)."""
    if "clock" not in tasks:
        return None
    try:
        from neurolens_ml.clock.analyze import analyze_strokes
        comp = clock_composite()
    except (FileNotFoundError, ImportError) as e:
        return {"available": False, "note": f"Clock analysis is not available on this server ({type(e).__name__})."}
    payload = tasks["clock"]
    f = analyze_strokes(to_recording("clock", payload), _event(payload, "first_touch_latency_ms"))
    x = np.array([[f[k] for k in comp["features"]]], float)
    raw = float(comp["model"].predict(x)[0])
    score = int(np.clip(round(raw), 0, 5))
    rows, flags = [], []
    for k in comp["features"]:
        name, measure, higher_better = CLOCK_LABELS[k]
        q = comp["healthy_quantiles"][k]
        lo, hi = q[0.1], q[0.9]
        v = f[k]
        flag = bool(np.isfinite(v) and ((v < lo) if higher_better else (v > hi)))
        if flag:
            flags.append(name)
        rows.append({"feature": k, "name": name, "measure": measure, "value": None if not np.isfinite(v) else round(v, 3),
                     "healthy_range": [round(lo, 3), round(hi, 3)], "flag": flag})
    rows.append({"feature": "circle_before_numbers", "name": "Planning", "measure": "circle drawn before the numbers",
                 "value": f.get("circle_before_numbers"), "healthy_range": [1, 1],
                 "flag": f.get("circle_before_numbers") == 0.0})
    if f.get("circle_before_numbers") == 0.0:
        flags.append("Planning")
    timing = {k: (None if f.get(k) is None or not np.isfinite(f[k]) else round(float(f[k]), 2))
              for k in ("total_completion_time", "pre_execution_pause", "mid_task_pauses", "error_rate")}
    cv = comp["cv"]
    return {
        "available": True, "score": score, "score_raw": round(raw, 2), "label": SCORE_LABELS[score],
        "features": rows, "timing": timing, "flags": flags,
        "validation": {k: round(float(v), 3) for k, v in cv.items()},
        "summary": (f"Clock score {score} out of 5 ({SCORE_LABELS[score].lower()})."
                    + (f" Outside the healthy range: {', '.join(flags)}." if flags else " All clock features are within the healthy range.")),
        "note": "Healthy ranges are the 10th-90th percentiles of clocks scored 5/5 in CDT.v3 (2,980 drawings).",
    }


# ---- Alzheimer's: combined level ---------------------------------------------------------------------------

LEVEL_RANK = {"Low": 0, "Moderate": 1, "Elevated": 2}


def combine_alzheimers(ad: dict | None, clock: dict | None, memory: dict | None) -> dict | None:
    """The proposal's hybrid Alzheimer's output: risk model + clock content + memory, in one level.

    The risk model sees only timing, pen lifts, speed and size (what DARWIN supports), so a clock with wrong
    numbers or hands drawn at a normal pace looks healthy to it. The level is therefore raised when the content
    checks show problems: clock score <= 3 is "impaired" on the NHATS scale (the cut-off the clock score was
    validated on, AUC 0.805), <= 2 counts as marked errors, and an impaired clock together with a memory score
    below the expected level means two independent tests agree. The model's own level is kept in model_level.
    """
    if ad is None:
        return None
    clock_s = clock.get("score") if clock and clock.get("available") else None
    mem_low = bool(memory and (memory.get("flags") or memory.get("score", 100) < 60))
    level, reasons = None, []
    if clock_s is not None and clock_s <= 3:
        level = "Elevated" if clock_s <= 2 else "Moderate"
        reasons.append(f"Clock drawing score {clock_s} out of 5 ({clock.get('label', '').lower()}): "
                       + (", ".join(clock.get("flags", [])) or "content errors") + ".")
        if mem_low:
            level = "Elevated"
            reasons.append(f"Shape memory score {memory['score']:.0f} out of 100, below the expected level.")
    if level is None:
        return ad
    base = ad["level"]
    if base in LEVEL_RANK and LEVEL_RANK[base] >= LEVEL_RANK[level]:
        return ad
    ad["model_level"] = base
    ad["level"] = level
    ad["level_reasons"] = reasons
    ad["level_note"] = ("Raised from the timing model's result (" + base.lower() + ") because the content of the drawings "
                        "shows errors that the timing model cannot see.")
    return ad


# ---- memory score ------------------------------------------------------------------------------------------

def memory_result(tasks: dict[str, dict]) -> dict | None:
    if "memory" not in tasks:
        return None
    from neurolens_ml.memory import analyze, memory_score

    payload = tasks["memory"]
    canvas = _event(payload, "canvas_mm")
    f = analyze(to_recording("memory", payload), tuple(canvas) if canvas else None)
    res = memory_score(f)
    res["shapes_found"] = [{"kind": it["kind"], "matched": it.get("matched")} for it in f["items"]]
    res["summary"] = (f"Memory score {res['score']:.0f} out of 100."
                      + (f" Below the expected level: {', '.join(x.replace('_', ' ') for x in res['flags'])}." if res["flags"] else ""))
    return res
