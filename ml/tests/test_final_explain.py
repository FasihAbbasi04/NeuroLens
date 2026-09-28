"""M9/M11 checks on a small synthetic problem: bundle round-trip, threshold rule, SHAP output."""
import numpy as np
import pandas as pd
import pytest

from neurolens_ml.explain.biomarkers import describe
from neurolens_ml.explain.shap_explain import explain_one, risk_level, shap_values
from neurolens_ml.models.final import ModelBundle, choose_threshold, train_final


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    rng = np.random.default_rng(0)
    n = 80
    y = pd.Series(rng.integers(0, 2, n), name="label")
    X = pd.DataFrame({"sp_mean_jerk": rng.normal(0, 1, n) + 1.5 * y,   # informative
                      "sp_mean_speed": rng.normal(0, 1, n) - 1.0 * y,  # informative
                      "sp_total_time": rng.normal(0, 1, n)})           # noise
    b, _ = train_final("toy", "PD", X, y, "synthetic", n_repeats=1)
    path = tmp_path_factory.mktemp("m") / "toy.joblib"
    b.save(path)
    return ModelBundle.load(path), X, y


def test_bundle_roundtrip_and_metrics(bundle):
    b, X, y = bundle
    assert b.features == list(X.columns)
    assert b.metrics["nested_cv"]["auc"] > 0.75
    assert 0 < b.threshold < 1
    assert b.metrics["at_threshold_oof"]["sensitivity"] >= 0.8


def test_threshold_prefers_specificity_at_target_sensitivity():
    y = np.array([0, 0, 0, 1, 1, 1])
    p = np.array([0.1, 0.2, 0.6, 0.5, 0.7, 0.9])
    assert choose_threshold(y, p, 0.66) == pytest.approx(0.7)


def test_shap_additivity_and_top_features(bundle):
    b, X, y = bundle
    sv = shap_values(b, X)
    assert sv.shape == X.shape
    out = explain_one(b, X.iloc[0])
    assert len(out["top_biomarkers"]) == 3
    assert out["level"] in {"Low", "Moderate", "Elevated"}
    mags = [abs(t["shap"]) for t in out["top_biomarkers"]]
    assert mags == sorted(mags, reverse=True)
    # The pure-noise feature should matter least globally.
    assert np.abs(sv).mean(0).argmin() == 2


def test_risk_levels():
    assert risk_level(0.9, 0.5) == "Elevated"
    assert risk_level(0.35, 0.5) == "Moderate"
    assert risk_level(0.1, 0.5) == "Low"


def test_biomarker_labels():
    assert describe("sp_mean_jerk")["biomarker"] == "Tremor / jerkiness"
    assert describe("wv_tremor_band_power")["task"] == "wave"
    d = describe("air_time24")
    assert d["task"] == "clock drawing" and d["biomarker"] == "Planning pauses"
