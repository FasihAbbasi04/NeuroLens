"""Healthy reference for the drawing heatmaps: ParkinsonHW controls' local jerk (90th pct) and speed (10th pct)
per task. Saves ml/artifacts/heatmap_reference.json."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from neurolens_ml.explain.heatmap import REFERENCE, local_measures  # noqa: E402
from neurolens_ml.io.datasets import load_parkinsonhw  # noqa: E402

out = {}
for task in ("spiral", "wave"):
    j, v = [], []
    for rec in load_parkinsonhw(task):
        if rec.meta["label"] == 0:
            for _, _, vv, jj, _, _ in local_measures(rec):
                j.append(jj); v.append(vv)
    j, v = np.concatenate(j), np.concatenate(v)
    out[task] = {"jerk_p90": float(np.percentile(j, 90)), "speed_p10": float(np.percentile(v, 10)), "n_samples": int(len(j))}
REFERENCE.write_text(json.dumps(out, indent=2))
print(json.dumps(out, indent=2))
