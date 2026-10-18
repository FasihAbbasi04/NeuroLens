"""API tests: session flow, validation, and end-to-end on real ParkinsonHW phone recordings."""
import numpy as np
import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client(tmp_path_factory, monkeypatch_module):
    monkeypatch_module.setenv("NEUROLENS_STORAGE", str(tmp_path_factory.mktemp("store")))
    import importlib

    from neurolens_api import security, storage
    importlib.reload(security)
    importlib.reload(storage)
    from neurolens_api import main
    importlib.reload(main)
    return TestClient(main.app)


@pytest.fixture(scope="module")
def monkeypatch_module():
    mp = pytest.MonkeyPatch()
    yield mp
    mp.undo()


def new_session(client, **profile):
    body = client.post("/v1/sessions", json={"consent": True, **profile}).json()
    return body["session_id"], {"Authorization": f"Bearer {body['token']}"}


def to_payload(rec):
    return {"device": {"model": "test", "input": "finger"},
            "points": np.c_[rec.x, rec.y, rec.t, rec.pen].tolist()}


def synthetic(task, seconds, hz=60):
    """Plausible healthy drawings: 18 mm/s-ish lines and a rough clock."""
    t = np.arange(0, seconds, 1 / hz)
    if task == "lines":  # 4 passes back and forth over 48 mm
        phase = (t / seconds) * 4
        x = 10 + 48 * np.abs(((phase + 1) % 2) - 1)
        y = 30 + 0.3 * np.sin(2 * np.pi * 0.7 * t)
        pen = np.ones_like(t)
    else:  # clock: circle then 12 short strokes, with lifts between them
        a = 2 * np.pi * np.clip(t / 8, 0, 1)
        x, y = 30 + 27 * np.cos(a), 30 + 27 * np.sin(a)
        pen = np.where((t > 8) & ((t * 1.5) % 1 > 0.6), 0, 1)
    return {"points": np.c_[x, y, t * 1000, pen].tolist()}


def memory_payload():
    """The five memory shapes redrawn correctly (same helper as the ML memory tests)."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ml" / "tests"))
    from test_memory import CANVAS, _recording
    from neurolens_ml.memory import TARGETS
    rec = _recording(TARGETS)
    return {**to_payload(rec), "events": [{"type": "canvas_mm", "value": list(CANVAS)}]}


def three_lines(hz=60):
    """The proposal's line task: three 48 mm lines, 20 mm apart, with lifts between them."""
    pts, t = [], 0.0
    for row in range(3):
        for x in np.linspace(10, 58, int(2.5 * hz)):
            pts.append([x, 20 + 20 * row + 0.3 * np.sin(x / 3), t, 1]); t += 1000 / hz
        pts[-1][3] = 0; t += 600
    return {"points": pts}


def test_health_and_tasks(client):
    assert client.get("/health").json()["status"] == "ok"
    ids = [t["id"] for t in client.get("/v1/tasks").json()["tasks"]]
    assert ids == ["spiral", "wave", "lines", "lines_repeat", "clock", "memory"]


def test_consent_required(client):
    assert client.post("/v1/sessions", json={"consent": False}).status_code == 400


def test_rejects_bad_uploads(client):
    sid, auth = new_session(client)
    assert client.post(f"/v1/sessions/{sid}/tasks/typing", json={"points": [[0, 0, 0, 1]]}, headers=auth).status_code == 404
    r = client.post(f"/v1/sessions/{sid}/tasks/spiral", json={"points": [[0, 0, i * 16, 1] for i in range(10)]}, headers=auth)
    assert r.status_code == 200 and not r.json()["accepted"]
    assert client.post(f"/v1/sessions/{sid}/analyze", headers=auth).status_code == 400
    assert client.post("/v1/sessions/not-a-session/analyze", headers=auth).status_code == 404


def test_tokens_guard_sessions(client):
    sid, auth = new_session(client)
    other, other_auth = new_session(client)
    url = f"/v1/sessions/{sid}/analyze"
    assert client.post(url).status_code == 401
    assert client.post(url, headers={"Authorization": "Bearer not.a.jwt"}).status_code == 401
    assert client.post(url, headers=other_auth).status_code == 403
    assert client.delete(f"/v1/sessions/{other}", headers=other_auth).status_code == 204
    assert client.post(f"/v1/sessions/{other}/analyze", headers=other_auth).status_code == 404


def test_data_is_encrypted_at_rest(client, tmp_path_factory):
    import os
    from pathlib import Path
    sid, auth = new_session(client, age_band="70-79")
    client.post(f"/v1/sessions/{sid}/tasks/lines", json=synthetic("lines", 10), headers=auth)
    raw = "".join(p.read_text() for p in (Path(os.environ["NEUROLENS_STORAGE"]) / sid).rglob("*.json"))
    assert "70-79" not in raw and "points" not in raw and '"enc"' in raw
    from neurolens_api import storage
    assert storage.load_session(sid)["profile"]["age_band"] == "70-79"


def test_mongodb_backend(monkeypatch):
    """Same storage API on MongoDB (mongomock stands in for Atlas)."""
    monkeypatch.setenv("MONGODB_URI", "mongomock://")
    from neurolens_api import storage
    storage._db.cache_clear()
    try:
        sid = storage.create_session({"age_band": "60-69"})
        storage.save_task(sid, "spiral", {"points": [[1, 2, 3, 1]]})
        storage.save_task(sid, "spiral", {"points": [[4, 5, 6, 1]]})          # re-upload replaces
        storage.save_report(sid, {"ok": True})
        assert storage.exists(sid) and storage.load_session(sid)["profile"]["age_band"] == "60-69"
        assert storage.load_tasks(sid) == {"spiral": {"points": [[4, 5, 6, 1]]}}
        assert storage.load_report(sid) == {"ok": True}
        doc = storage._db().tasks.find_one({"session_id": sid})
        assert "points" not in str(doc)
        storage.delete_session(sid)
        assert not storage.exists(sid)
    finally:
        monkeypatch.delenv("MONGODB_URI")
        storage._db.cache_clear()


def test_darwin_units_are_plausible():
    from neurolens_ml.features.darwin_like import ad_feature_row
    from neurolens_ml.io.strokes import Recording
    recs = {"lines_repeat": Recording.from_app_json({"task_id": "lines_repeat", **synthetic("lines", 10)})}
    f = ad_feature_row(recs)
    # DARWIN healthy medians for task 2: speed 1.79, y-extension 4798
    assert 0.8 < f["mean_speed_on_paper2"] < 4
    assert 4000 < f["max_y_extension2"] < 5500 and f["max_x_extension2"] < 600


@pytest.mark.parametrize("subject_label", [1, 0])
def test_end_to_end_on_real_phone_recordings(client, subject_label):
    try:
        from neurolens_ml.io.datasets import load_parkinsonhw
        spirals, waves = load_parkinsonhw("spiral"), load_parkinsonhw("wave")
    except Exception:
        pytest.skip("ParkinsonHW data not available")
    sp = next(r for r in spirals if r.meta["label"] == subject_label)
    wv = next(r for r in waves if r.meta["subject"] == sp.meta["subject"])
    sid, auth = new_session(client, age_band="60-69")
    for task, payload in (("spiral", to_payload(sp)), ("wave", to_payload(wv)),
                          ("lines", three_lines()), ("lines_repeat", synthetic("lines", 10)),
                          ("clock", synthetic("clock", 30)),
                          ("memory", memory_payload())):
        q = client.post(f"/v1/sessions/{sid}/tasks/{task}", json=payload, headers=auth).json()
        assert q["accepted"], (task, q)
    rep = client.post(f"/v1/sessions/{sid}/analyze", headers=auth).json()
    pd_ = rep["parkinsons"]
    assert pd_["model"] == "pd_hybrid" and pd_["tasks_used"] == ["spiral", "wave"]
    assert len(pd_["top_biomarkers"]) == 3 and all(b["summary"] for b in pd_["top_biomarkers"])
    # These subjects were in training, so this checks the plumbing, not generalisation.
    assert (pd_["level"] == "Elevated") == bool(subject_label)
    c = pd_["components"]
    assert abs(pd_["probability"] - (1 - c["w_deep"]) * c["ensemble"] - c["w_deep"] * c["deep"]) < 0.01
    shares = {t["task"]: t["share_pct"] for t in pd_["by_task"]}
    assert set(shares) == {"spiral", "wave", "deep movement model"} and abs(sum(shares.values()) - 100) <= 2
    assert pd_["lines_measurements"]["features"]["mean_velocity"] > 0
    hm = {h["task"]: h for h in pd_["heatmaps"]}
    assert set(hm) == {"spiral", "wave"} and all(0 <= p[2] <= 1 and 0 <= p[4] <= 1 for p in hm["spiral"]["points"])
    assert (hm["spiral"]["deep_share"] > 0) == bool(subject_label)   # shading only where the deep model raised risk
    assert {h["task"] for h in rep["alzheimers"]["heatmaps"]} == {"lines_repeat", "clock"}
    assert rep["alzheimers"]["tasks_used"] == ["lines_repeat", "clock"]
    clock = rep["clock_score"]
    assert clock["available"] and 0 <= clock["score"] <= 5 and clock["summary"]
    assert {r["feature"] for r in clock["features"]} >= {"clock_completeness", "hands_correct", "circle_before_numbers"}
    mem = rep["memory_score"]
    assert mem["score"] > 80 and mem["flags"] == []
    assert client.get(f"/v1/sessions/{sid}/report", headers=auth).json()["session_id"] == sid


def test_alzheimers_level_raised_by_clock_and_memory():
    """A wrong clock drawn at a normal pace must not read as "no signs": clock and memory errors raise the level."""
    from neurolens_api.inference import combine_alzheimers

    def ad(level="Low"):
        return {"level": level, "probability": 0.15, "threshold": 0.5}

    good_clock = {"available": True, "score": 5, "label": "Normal", "flags": []}
    bad_clock = {"available": True, "score": 3, "label": "Moderate errors", "flags": ["Number order", "Hands at 11:10"]}
    poor_clock = {"available": True, "score": 2, "label": "Marked errors", "flags": ["Numbers present"]}
    good_mem, low_mem = {"score": 95.0, "flags": []}, {"score": 64.0, "flags": ["shape_recall_accuracy"]}

    assert combine_alzheimers(ad(), good_clock, good_mem)["level"] == "Low"
    r = combine_alzheimers(ad(), bad_clock, good_mem)
    assert (r["level"], r["model_level"]) == ("Moderate", "Low") and "Number order" in r["level_reasons"][0]
    assert combine_alzheimers(ad(), bad_clock, low_mem)["level"] == "Elevated"
    assert combine_alzheimers(ad(), poor_clock, None)["level"] == "Elevated"
    assert combine_alzheimers(ad("Inconclusive"), bad_clock, None)["level"] == "Moderate"
    assert "model_level" not in combine_alzheimers(ad("Elevated"), bad_clock, good_mem)   # never lowered
    assert combine_alzheimers(ad(), {"available": False}, low_mem)["level"] == "Low"      # memory alone: no change
