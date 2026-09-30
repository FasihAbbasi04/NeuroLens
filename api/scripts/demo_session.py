"""Send one full session to a running API, using a real ParkinsonHW subject for spiral and wave.

Usage: python scripts/demo_session.py [--subject phw_001] [--url http://localhost:8000]
The AD tasks use simple synthetic drawings (no raw DARWIN data is public), so the AD
result only demonstrates the plumbing.
"""
import argparse
import json
import sys
from pathlib import Path

import httpx
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from test_api import memory_payload, synthetic, three_lines, to_payload  # noqa: E402

from neurolens_ml.io.datasets import load_parkinsonhw  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--subject", default="phw_001")
ap.add_argument("--url", default="http://localhost:8000")
a = ap.parse_args()

sp = next(r for r in load_parkinsonhw("spiral") if r.meta["subject"] == a.subject)
wv = next(r for r in load_parkinsonhw("wave") if r.meta["subject"] == a.subject)
c = httpx.Client(base_url=a.url, timeout=60)
body = c.post("/v1/sessions", json={"consent": True, "age_band": "60-69", "dominant_hand": "right"}).json()
sid = body["session_id"]
c.headers["Authorization"] = f"Bearer {body['token']}"
print("session", sid, "| true label:", "PD" if sp.meta["label"] else "healthy")
for task, payload in (("spiral", to_payload(sp)), ("wave", to_payload(wv)), ("lines", three_lines()),
                      ("lines_repeat", synthetic("lines", 10)), ("clock", synthetic("clock", 30)),
                      ("memory", memory_payload())):
    q = c.post(f"/v1/sessions/{sid}/tasks/{task}", json=payload).json()
    print(f"  upload {task:12s} accepted={q['accepted']} points={q['n_points']} rate={q['sampling_hz']} Hz {q['issues']}")
rep = c.post(f"/v1/sessions/{sid}/analyze").json()
for key in ("parkinsons", "alzheimers"):
    r = rep[key]
    print(f"\n{key.upper()}: {r['level']} (probability {r['probability']}, threshold {r['threshold']}, model {r['model']})")
    for b in r["top_biomarkers"]:
        print("  -", b["summary"])
for key in ("clock_score", "memory_score"):
    if rep.get(key):
        print(f"
{key.replace('_', ' ').upper()}: {rep[key]['summary']}")
print("\n" + rep["disclaimer"])
Path(f"demo_report_{a.subject}.json").write_text(json.dumps(rep, indent=2))
