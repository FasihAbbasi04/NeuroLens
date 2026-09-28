"""API tests: session flow, validation, and end-to-end on real ParkinsonHW phone recordings."""
import numpy as np
import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client(tmp_path_factory, monkeypatch_module):
    monkeypatch_module.setenv("NEUROLENS_STORAGE", str(tmp_path_factory.mktemp("store")))
    import importlib

    from neurolens_api import storage
    importlib.reload(storage)
    from neurolens_api import main
    importlib.reload(main)
    return TestClient(main.app)


@pytest.fixture(scope="module")
def monkeypatch_module():
    mp = pytest.MonkeyPatch()
    yield mp
    mp.undo()


def to_payload(rec):
    return {"device": {"model": "test", "input": "finger"},
            "points": np.c_[rec.x, rec.y, rec.t, rec.pen].tolist()}


def synthetic(task, seconds, hz=60):
    """Plausible healthy drawings: 18 mm/s-ish lines, a 42 mm circle traced 4 times, a rough clock."""
    t = np.arange(0, seconds, 1 / hz)
    if task == "lines":  # 4 passes back and forth over 48 mm
        phase = (t / seconds) * 4
        x = 10 + 48 * np.abs(((phase + 1) % 2) - 1)
        y = 30 + 0.3 * np.sin(2 * np.pi * 0.7 * t)
        pen = np.ones_like(t)
    elif task == "circle":
        a = 2 * np.pi * 4 * t / seconds
        x, y, pen = 35 + 21 * np.cos(a), 35 + 21 * np.sin(a), np.ones_like(t)
    else:  # clock: circle then 12 short strokes, with lifts between them
        a = 2 * np.pi * np.clip(t / 8, 0, 1)
        x, y = 30 + 27 * np.cos(a), 30 + 27 * np.sin(a)
        pen = np.where((t > 8) & ((t * 1.5) % 1 > 0.6), 0, 1)
    return {"points": np.c_[x, y, t * 1000, pen].tolist()}


def test_health_and_tasks(client):
    assert client.get("/health").json()["status"] == "ok"
    ids = [t["id"] for t in client.get("/v1/tasks").json()["tasks"]]
    assert ids == ["spiral", "wave", "lines", "circle", "clock", "memory"]


def test_consent_required(client):
    assert client.post("/v1/sessions", json={"consent": False}).status_code == 400


def test_rejects_bad_uploads(client):
    sid = client.post("/v1/sessions", json={"consent": True}).json()["session_id"]
    assert client.post(f"/v1/sessions/{sid}/tasks/typing", json={"points": [[0, 0, 0, 1]]}).status_code == 404
    r = client.post(f"/v1/sessions/{sid}/tasks/spiral", json={"points": [[0, 0, i * 16, 1] for i in range(10)]})
    assert r.status_code == 200 and not r.json()["accepted"]
    assert client.post(f"/v1/sessions/{sid}/analyze").status_code == 400
    assert client.post("/v1/sessions/not-a-session/analyze").status_code == 404


def test_darwin_units_are_plausible():
    from neurolens_ml.features.darwin_like import ad_feature_row
    from neurolens_ml.io.strokes import Recording
    recs = {k: Recording.from_app_json({"task_id": k, **synthetic(k, s)}) for k, s in (("lines", 10), ("circle", 20))}
    f = ad_feature_row(recs)
    # DARWIN healthy medians: task 2 speed 1.79, y-extension 4798; task 4 speed 1.53, extents ~4200-4300
    assert 0.8 < f["mean_speed_on_paper2"] < 4
    assert 4000 < f["max_y_extension2"] < 5500 and f["max_x_extension2"] < 600
    assert 0.8 < f["mean_speed_on_paper4"] < 4
    assert 3800 < f["max_x_extension4"] < 4600


@pytest.mark.parametrize("subject_label", [1, 0])
def test_end_to_end_on_real_phone_recordings(client, subject_label):
    try:
        from neurolens_ml.io.datasets import load_parkinsonhw
        spirals, waves = load_parkinsonhw("spiral"), load_parkinsonhw("wave")
    except Exception:
        pytest.skip("ParkinsonHW data not available")
    sp = next(r for r in spirals if r.meta["label"] == subject_label)
    wv = next(r for r in waves if r.meta["subject"] == sp.meta["subject"])
    sid = client.post("/v1/sessions", json={"consent": True, "age_band": "60-69"}).json()["session_id"]
    for task, payload in (("spiral", to_payload(sp)), ("wave", to_payload(wv)),
                          ("lines", synthetic("lines", 10)), ("circle", synthetic("circle", 20)),
                          ("clock", synthetic("clock", 30))):
        q = client.post(f"/v1/sessions/{sid}/tasks/{task}", json=payload).json()
        assert q["accepted"], (task, q)
    rep = client.post(f"/v1/sessions/{sid}/analyze").json()
    pd_ = rep["parkinsons"]
    assert pd_["model"] == "pd_spiral_wave" and pd_["tasks_used"] == ["spiral", "wave"]
    assert len(pd_["top_biomarkers"]) == 3 and all(b["summary"] for b in pd_["top_biomarkers"])
    # These subjects were in training, so this checks the plumbing, not generalisation.
    assert (pd_["level"] == "Elevated") == bool(subject_label)
    assert rep["alzheimers"]["tasks_used"] == ["lines", "circle", "clock"]
    clock = rep["clock_drawing"]
    assert clock["available"] and 0 <= clock["score"] <= 5 and clock["summary"]
    assert client.get(f"/v1/sessions/{sid}/report").json()["session_id"] == sid
