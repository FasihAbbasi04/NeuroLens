"""Turns uploaded strokes into the proposal's screening report (proposal V3, sections 3.3-3.5).

Parkinson's: hybrid model (team decision after the FYP-2 mid evaluation): 0.5 x the RF+SVM+XGBoost ensemble on the
             14 proposal PD features of the spiral and wave plus 5 additional measures per task + 0.5 x deep
             1D-CNN/BiGRU networks on the raw movement signals (models/sequence.py). The ensemble keeps its SHAP
             explanation; the deep part is reported as one more contributor and shown on the drawing. With the
             spiral only, the ensemble alone is used. The 14 line features are measured and shown, but no public
             PD dataset has line drawings to train on.
Alzheimer's: ensemble on DARWIN-compatible timing, pen-lift, speed and size features of the lines and clock
             tasks, plus two scores shown beside the risk: the clock score (8 proposal clock-content features,
             validated on CDT.v3) and the memory score (4 proposal memory features, design thresholds).
Every model result carries SHAP values, split by activity.
"""
from __future__ import annotations

import os
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

from neurolens_ml.explain.heatmap import channel_weights, heatmap
from neurolens_ml.explain.shap_explain import explain_one, risk_level
from neurolens_ml.features import proposal_pd
from neurolens_ml.features.darwin_like import ad_feature_row
from neurolens_ml.io.strokes import Recording
from neurolens_ml.models.final import ModelBundle

from .schemas import QualityReport
from .tasks import AD_TASKS

ARTIFACTS = Path(os.environ.get("NEUROLENS_ARTIFACTS", Path(__file__).resolve().parents[2] / "ml" / "artifacts"))
MIN_POINTS, MIN_SECONDS, MIN_EXTENT_MM, MIN_RATE_HZ = 30, 1.0, 5.0, 30.0
# Spiral and wave drawn faster than any healthy ParkinsonHW participant (fastest: 3.0 s and 2.8 s) fall outside the
# models' training range and end up Inconclusive, so ask for a calmer redo instead.
TRACE_MIN_SECONDS = {"spiral": 2.5, "wave": 2.5}
PD_MODEL, PD_SPIRAL_MODEL, AD_MODEL, PD_HYBRID = "pd_plus", "pd_plus_spiral", "ad_proposal", "pd_hybrid"
MODELS = (PD_MODEL, PD_SPIRAL_MODEL, AD_MODEL)


@lru_cache
def bundle(name: str) -> ModelBundle:
    return ModelBundle.load(ARTIFACTS / f"{name}.joblib")


@lru_cache
def hybrid_bundle() -> dict | None:
    """Deep networks + settings of the hybrid PD model (scripts/train_hybrid.py), or None if not available."""
    path = ARTIFACTS / f"{PD_HYBRID}.joblib"
    if not path.exists():
        return None
    import joblib

    return joblib.load(path)


def _apply_hybrid(res: dict, recs: dict[str, Recording]) -> tuple[dict, dict | None]:
    """Turn the ensemble result into the hybrid result. Returns (result, deep shading spans per task or None).

    The hybrid score is (1 - w) x ensemble + w x deep. Its explanation stays additive: the ensemble part is
    (1 - w) x its SHAP values, the deep part is w x (deep output - the deep model's average output), so each
    activity's share and the deep model's share add up to 100%."""
    hb = hybrid_bundle()
    if hb is None:
        return res, None
    try:
        spans = {t: hb["seq"][t].window_spans(recs[t]) for t in ("spiral", "wave")}
    except Exception:                                    # e.g. PyTorch missing on this server: keep the ensemble
        return res, None
    p_task = {t: float(np.mean([q for _, _, q, _ in sp])) for t, sp in spans.items() if sp}
    if len(p_task) < 2:
        return res, None
    w, p_ens = hb["w_deep"], res["probability"]
    p_deep = float(np.mean(list(p_task.values())))
    p = (1 - w) * p_ens + w * p_deep
    ens_abs = (1 - w) * sum(abs(f["shap"]) for f in res["all_features"])
    deep_delta = w * (p_deep - hb["deep_base"])
    deep_share = round(100 * abs(deep_delta) / ((ens_abs + abs(deep_delta)) or 1.0))
    for t in res["by_task"]:
        t["share_pct"] = round(t["share_pct"] * (100 - deep_share) / 100)
        t["summary"] = re.sub(r"accounts for \d+% of", f"accounts for {t['share_pct']}% of", t["summary"])
    raised = deep_delta > 0
    res["by_task"].append({
        "task": "deep movement model", "share_pct": deep_share, "shap_sum": round(deep_delta, 4),
        "effect": "raises risk" if raised else "lowers risk", "main_feature": "learned movement patterns",
        "summary": f"The deep movement model (a neural network that reads the raw speed, acceleration and jerk of "
                   f"your spiral and wave) {'raised' if raised else 'lowered'} the score and accounts for "
                   f"{deep_share}% of the explanation. Blue shading shows where it reacted most."})
    res["components"] = {"ensemble": round(p_ens, 3), "deep": round(p_deep, 3),
                         "deep_by_task": {t: round(v, 3) for t, v in p_task.items()}, "w_deep": w}
    res.update(model=PD_HYBRID, algorithm="Hybrid (RF+SVM+XGBoost ensemble + deep 1D-CNN/BiGRU)",
               probability=round(p, 3), threshold=round(hb["threshold"], 3), model_output=round(p, 4))
    # Where to shade: when the deep model raised the risk, the 30% of each drawing it found most abnormal (ranked by
    # log-odds, so a confident network still points somewhere specific); nothing when it lowered the risk.
    shade = {}
    for t, sp in spans.items():
        z = np.array([s[3] for s in sp])
        pct = (np.argsort(np.argsort(z)) + 0.5) / max(len(z), 1)
        inten = np.clip((pct - 0.7) / 0.3, 0, 1) if raised else np.zeros(len(z))
        shade[t] = [(a, b, float(i)) for (a, b, _, _), i in zip(sp, inten)]
    spans = shade
    if res["reliability"] == "out_of_range":             # stays Inconclusive; report the hybrid score in the note
        res["notes"] = [re.sub(r"The score \(\d+/100\)", f"The score ({round(p * 100)}/100)", n) for n in res["notes"]]
    else:
        res["level"] = risk_level(p, hb["threshold"])
    return res, spans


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
    elif dur < TRACE_MIN_SECONDS.get(task_id, 0):
        issues.append(f"You drew this very fast ({dur:.1f} s). Please redo it slowly, at a calm and steady pace "
                      "(about 5 seconds).")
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
    recs = {t: to_recording(t, tasks[t]) for t in ("spiral", "wave") if t in tasks}
    spans = None
    if "wave" in tasks:
        res, spans = _apply_hybrid(res, recs)
    else:
        res["notes"] = res["notes"] + ["Only the spiral was drawn, so the explainable model was used without the deep "
                                       "movement model, which needs both the spiral and the wave."]
    hb = hybrid_bundle()
    res["heatmaps"] = [heatmap(recs[t], t, channel_weights(res["all_features"], t),
                               deep_spans=spans[t] if spans else None,
                               deep_base=0.0)
                       for t in recs]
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
    hb = hybrid_bundle()
    out[PD_HYBRID] = ({"algorithm": "Hybrid (ensemble + deep)", "version": hb["version"], "trained_at": hb["trained_at"]}
                      if hb else None)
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
