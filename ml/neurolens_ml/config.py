"""Paths and constants shared across the ML package.

Raw data is never committed. Point NEUROLENS_DATA_ROOT at the folder that
contains `data/` and the original `NeuroLens (Researcch and Comparisons)/DataSet`.
"""
import os
from pathlib import Path

DATA_ROOT = Path(os.environ.get("NEUROLENS_DATA_ROOT", Path(__file__).resolve().parents[3]))

RAW = DATA_ROOT / "data" / "raw"
LEGACY = DATA_ROOT / "NeuroLens (Researcch and Comparisons)" / "DataSet"

PARKINSONHW_DIR = RAW / "parkinsonhw_smartphone" / "Dataset"
UCI_SPIRAL_DIR = RAW / "uci_pd_spiral"
DARWIN_CSV = LEGACY / "darwin" / "DARWIN.csv"
CDT_DIR = LEGACY / "CDT.v3-icloud_robo.multiclass"

REPORTS = Path(__file__).resolve().parents[1] / "reports"

# Common resampling rate for every stroke before differentiation.
RESAMPLE_HZ = 100.0
RANDOM_STATE = 42
