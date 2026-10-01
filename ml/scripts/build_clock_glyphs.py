"""Real handwritten clock digits for training the digit reader (1 Oct 2026).

MNIST digits look too different from numbers written on clocks: every MNIST-trained reader read only ~60% of
real clock digits correctly. On clocks scored 4-5 (numbers present and in place), a single glyph sitting within
10 degrees of hour position 1-9 is labelled with that hour. At 10, 11 and 12, when exactly two glyphs sit within
12 degrees of the position, the left one is labelled 1 and the right one 0, 1 or 2 (the only source of real
"0"s and most real "1"s). The labels are only used for training; the reader
itself sees the glyph image, never its position, so on new clocks a misplaced number is still read as written.

People are split in two halves by a hash of their id. Glyphs come only from the TRAIN half; every evaluation of
the clock features (scripts/validate_clock_features.py) uses only the HELD-OUT half, so no person is in both.
Saves data/cache/clock_glyphs_{train,heldout}.npz (held-out = normal clocks only, for measuring readers).
"""
import sys
import warnings
import zlib
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from neurolens_ml import config  # noqa: E402
from neurolens_ml.clock import analyze as AZ  # noqa: E402
from neurolens_ml.clock.data import load_index  # noqa: E402
from neurolens_ml.clock.digits import normalise_glyph  # noqa: E402

CACHE = config.DATA_ROOT / "data" / "cache"


def half(person: str) -> str:
    return "train" if zlib.crc32(str(person).encode()) % 2 == 0 else "heldout"


def glyphs_from(path: str):
    img = Image.open(path)
    f = AZ.analyze_image(img, debug=True)
    if "_debug" not in f:
        return [], []
    d = f["_debug"]
    cx, cy, R = d["circle"]
    mask = AZ._ink_mask(img)
    H, W = mask.shape
    ys, xs = np.nonzero(mask)
    ring_r = AZ._ring_radius(xs, ys, cx, cy, R)
    rr = np.hypot(np.arange(W)[None, :] - cx, np.arange(H)[:, None] - cy)
    ang = np.arctan2(np.arange(H)[:, None] - cy, np.arange(W)[None, :] - cx)
    b = ((ang + np.pi) / (2 * np.pi) * len(ring_r)).astype(int) % len(ring_r)
    inner = mask & ~(np.abs(rr - ring_r[b]) < 0.07 * R)
    _, lab, _, _ = cv2.connectedComponentsWithStats(inner.astype(np.uint8), 8)
    G, Y = [], []
    glyph = lambda c: normalise_glyph(lab[c["y"]:c["y"] + c["h"], c["x"]:c["x"] + c["w"]] == c["i"])
    cands = [c for c in d["cands"] if not c.get("split")]
    for c in cands:
        a = AZ._angle(c["cx"] - cx, c["cy"] - cy)
        hour = int(round(a / 30)) % 12
        if 1 <= hour <= 9 and AZ._circ_diff(a, hour * 30) <= 10:
            G.append(glyph(c))
            Y.append(hour)
    for number in (10, 11, 12):
        near = [c for c in cands if AZ._circ_diff(AZ._angle(c["cx"] - cx, c["cy"] - cy), (number % 12) * 30) <= 12]
        if len(near) == 2:
            left, right = sorted(near, key=lambda c: c["cx"])
            G += [glyph(left), glyph(right)]
            Y += [1, number - 10]
    return G, Y


if __name__ == "__main__":
    AZ._split_touching_pairs = lambda c, lab: c           # plain components only
    idx = load_index()
    idx["half"] = idx.person.map(half)
    out = {}
    # Training half: all copies (the Roboflow rotations add variety) of clocks scored 4 or 5.
    tr = idx[(idx.half == "train") & (idx.score >= 4)]
    # Held-out half: one copy per normal clock, to measure readers.
    ho = idx[(idx.half == "heldout") & (idx.score == 5)].groupby("source_image").first().reset_index()
    for name, rows in (("train", tr), ("heldout", ho)):
        G, Y = [], []
        for k, r in enumerate(rows.itertuples()):
            g, y = glyphs_from(r.path)
            G += g
            Y += y
            if k % 500 == 0:
                print(name, k, "/", len(rows), "glyphs", len(Y), flush=True)
        np.savez_compressed(CACHE / f"clock_glyphs_{name}.npz", glyphs=np.stack(G).astype(np.float32),
                            labels=np.array(Y), persons=rows.person.nunique())
        out[name] = (len(Y), rows.person.nunique(), len(rows))
    for k, (n, p, c) in out.items():
        print(f"{k}: {n} labelled glyphs from {c} clock images of {p} people")
