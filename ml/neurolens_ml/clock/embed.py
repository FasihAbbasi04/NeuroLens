"""Frozen ImageNet backbone -> one embedding per clock image.

Only the small classifier on top is trained, which works on CPU and suits ~3k source drawings.
Pretrained weights are downloaded once by torchvision and cached under ~/.cache/torch.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
from PIL import Image, ImageOps

BACKBONE = "efficientnet_b0"
IMG_SIZE = 224


@lru_cache
def _model():
    import torch
    from torchvision.models import EfficientNet_B0_Weights, efficientnet_b0

    m = efficientnet_b0(weights=EfficientNet_B0_Weights.IMAGENET1K_V1)
    m.classifier = torch.nn.Identity()  # 1280-d pooled features
    m.eval()
    return m


def preprocess(img: Image.Image) -> np.ndarray:
    """Grayscale, pad to square on white, resize, ImageNet-normalise. Returns CHW float32."""
    g = ImageOps.grayscale(img)
    w, h = g.size
    side = max(w, h)
    canvas = Image.new("L", (side, side), 255)
    canvas.paste(g, ((side - w) // 2, (side - h) // 2))
    g = canvas.resize((IMG_SIZE, IMG_SIZE), Image.BILINEAR)
    a = np.asarray(g, dtype=np.float32) / 255.0
    rgb = np.stack([a, a, a])
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)[:, None, None]
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)[:, None, None]
    return (rgb - mean) / std


def embed_images(images: list[Image.Image], batch: int = 64) -> np.ndarray:
    import torch

    m = _model()
    out = []
    for i in range(0, len(images), batch):
        x = torch.from_numpy(np.stack([preprocess(im) for im in images[i:i + batch]]))
        with torch.inference_mode():  # per call: grad mode is thread-local and the API uses worker threads
            out.append(m(x).numpy())
    return np.concatenate(out) if out else np.empty((0, 1280), np.float32)


def embed_paths(paths: list[str], batch: int = 64, progress: bool = True) -> np.ndarray:
    out = []
    for i in range(0, len(paths), batch):
        ims = [Image.open(p).convert("RGB") for p in paths[i:i + batch]]
        out.append(embed_images(ims, batch))
        if progress and (i // batch) % 20 == 0:
            print(f"  embedded {i + len(ims)}/{len(paths)}", flush=True)
    return np.concatenate(out)
