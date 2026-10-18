"""Assembles a ready-to-upload Hugging Face Space (Docker) for the NeuroLens demo.

The Space runs one container: the FastAPI server with the trained models, serving the exported Expo web app on the
same address (port 7860, Hugging Face's default). Upload the CONTENTS of the output folder to an empty Docker Space.

Usage: python deploy/huggingface/make_space.py [output_dir]   (run `npx expo export --platform web` in mobile/ first)
"""
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO.parent / "live_demo" / "huggingface_space"

README = """---
title: NeuroLens
emoji: 🌀
colorFrom: green
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
short_description: Drawing-based Parkinson's and Alzheimer's screening demo
---

# NeuroLens — research demo

Smartphone drawing-based screening for Parkinson's and Alzheimer's disease with explainable machine learning.
FYP S26-022-R, FAST School of Computing, NUCES Islamabad. Team: Fasih Shahid Abbasi (22I-2235), Hamza Ijaz (22I-2330),
Ifrah Naseem (22I-2354). Supervisor: Dr. Qurat Ul Ain. Co-supervisor: Mr. Muhammad Owais Idrees.

Open the app, agree to the research consent, complete the six drawing tasks with a finger (or mouse) and see an
explained result. **This is a research screening tool, not a diagnosis.** Drawings sent to this demo are stored
temporarily and anonymously, and are deleted whenever the Space restarts.
"""

DOCKERFILE = """FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

# Machine-learning stack (CPU-only PyTorch for the clock digit reader), pinned to the training versions.
COPY ml/requirements.txt ml/requirements.txt
RUN pip install --extra-index-url https://download.pytorch.org/whl/cpu -r ml/requirements.txt

# API dependencies (MongoDB is optional: without MONGODB_URI the server stores sessions in local files).
RUN pip install "fastapi>=0.115" "uvicorn>=0.30" "pydantic>=2" "pymongo>=4.8" "PyJWT>=2.9" "cryptography>=43"

# The ML package is used in place (not pip-installed): it finds its model files relative to its own folder.
COPY ml ml
COPY api api
COPY web web

# Hugging Face runs the container as user 1000; /tmp is writable.
ENV PYTHONPATH=/app/ml \\
    NEUROLENS_WEB_DIR=/app/web \\
    NEUROLENS_ARTIFACTS=/app/ml/artifacts \\
    NEUROLENS_STORAGE=/tmp/neurolens_storage

WORKDIR /app/api
EXPOSE 7860
CMD ["uvicorn", "neurolens_api.main:app", "--host", "0.0.0.0", "--port", "7860"]
"""

ARTIFACTS = ["pd_plus.joblib", "pd_plus_spiral.joblib", "pd_hybrid.joblib", "ad_proposal.joblib", "clock_composite.joblib",
             "digit_cnn.pt", "heatmap_reference.json"]


def main():
    web = REPO / "mobile" / "dist"
    if not (web / "index.html").exists():
        sys.exit("mobile/dist is missing: run `npx expo export --platform web` in mobile/ first")
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "ml" / "artifacts").mkdir(parents=True)
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", "tests", "storage_data", "scripts", "*.egg-info")
    shutil.copytree(REPO / "ml" / "neurolens_ml", OUT / "ml" / "neurolens_ml", ignore=ignore)
    for f in ("pyproject.toml", "requirements.txt"):
        shutil.copy(REPO / "ml" / f, OUT / "ml" / f)
    for f in ARTIFACTS:
        shutil.copy(REPO / "ml" / "artifacts" / f, OUT / "ml" / "artifacts" / f)
    shutil.copytree(REPO / "api" / "neurolens_api", OUT / "api" / "neurolens_api", ignore=ignore)
    shutil.copytree(web, OUT / "web")
    (OUT / "README.md").write_text(README, encoding="utf-8")
    (OUT / "Dockerfile").write_text(DOCKERFILE, encoding="utf-8")
    n = sum(1 for _ in OUT.rglob("*") if _.is_file())
    mb = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file()) / 1e6
    print(f"Space ready: {OUT}  ({n} files, {mb:.1f} MB)")


if __name__ == "__main__":
    main()
