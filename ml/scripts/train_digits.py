"""Train the digit recogniser used by the clock analyser (saves ml/artifacts/digit_cnn.pt).

Real clock digits (1 Oct 2026): with --real, the glyphs from scripts/build_clock_glyphs.py (training half of
the CDT.v3 people only) are mixed in, repeated so they make up about half of each epoch. MNIST keeps the
reader general and supplies the digit 0; the real glyphs teach it how people write numbers on clocks.

Domain-matched training (1 Oct 2026). Clock glyphs reach the network as binary masks cut from a scan or a
finger drawing, then normalise_glyph(). So every MNIST digit goes through the same path: upscale, binarise,
random stroke thickness, rotation/shear/stretch, sometimes a clipped edge (numbers touching the clock face are
cut by the outline removal), then normalise_glyph(). A 10th class, "not a digit", is trained on synthetic
stray marks (hand fragments, arrowheads, arcs, dots, crossings) so they are rejected instead of read as numbers.
"""
import sys
from pathlib import Path

import cv2
import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset
from torchvision.datasets import MNIST

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from neurolens_ml import config  # noqa: E402
from neurolens_ml.clock.digits import NOT_A_DIGIT, WEIGHTS, _net, normalise_glyph  # noqa: E402

# --junk=none trains digits only; --junk=marks adds the "not a digit" class with shapes that cannot be confused
# with a digit (arrowheads, dots, crossings: no single straight lines, which look like a "1").
JUNK = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--junk=")), "marks")
REAL = "--real" in sys.argv
OUT = Path(next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--out=")), str(WEIGHTS)))
torch.manual_seed(config.RANDOM_STATE)
root = config.DATA_ROOT / "data" / "raw" / "mnist"
S = 64


def to_mask(img28: np.ndarray, rng, augment: bool) -> np.ndarray:
    big = cv2.resize(img28, (S, S), interpolation=cv2.INTER_LINEAR)
    mask = (big > 100).astype(np.uint8)
    if not augment:
        return mask.astype(bool)
    k = rng.integers(-2, 4)                                   # thinner or thicker pen
    if k > 0:
        mask = cv2.dilate(mask, np.ones((k + 1, k + 1), np.uint8))
    elif k < 0:
        mask = cv2.erode(mask, np.ones((2, 2), np.uint8))
    ang = rng.uniform(-30, 30)
    sx, sy = rng.uniform(0.75, 1.25), rng.uniform(0.75, 1.25)
    sh = rng.uniform(-0.3, 0.3)
    M = cv2.getRotationMatrix2D((S / 2, S / 2), ang, 1.0)
    M[:, :2] = M[:, :2] @ np.array([[sx, sh], [0, sy]])
    mask = cv2.warpAffine(mask, M, (S, S), flags=cv2.INTER_NEAREST)
    if rng.random() < 0.25:                                   # clipped by the outline removal
        side = rng.integers(4)
        cut = int(rng.uniform(0.1, 0.25) * S)
        ys, xs = np.nonzero(mask)
        if len(xs):
            if side == 0:
                mask[:, : xs.min() + cut] = 0
            elif side == 1:
                mask[:, xs.max() - cut:] = 0
            elif side == 2:
                mask[: ys.min() + cut, :] = 0
            else:
                mask[ys.max() - cut:, :] = 0
    if rng.random() < 0.2:                                    # a small break in the stroke
        x, y = rng.integers(0, S, 2)
        mask[max(0, y - 3):y + 3, max(0, x - 3):x + 3] = 0
    return mask.astype(bool)


def stray_mark(rng) -> np.ndarray:
    m = np.zeros((S, S), np.uint8)
    t = int(rng.integers(2, 6))
    kind = rng.integers(3)
    if kind == 0:                                             # arrowhead
        cx, cy = rng.integers(16, 48, 2)
        a = rng.uniform(0, 2 * np.pi)
        for d in (-0.5, 0.5):
            cv2.line(m, (int(cx), int(cy)), (int(cx + 25 * np.cos(a + d)), int(cy + 25 * np.sin(a + d))), 1, t)
    elif kind == 1:                                           # dot or blob
        cv2.circle(m, tuple(int(v) for v in rng.integers(20, 44, 2)), int(rng.integers(3, 9)), 1, -1)
    else:                                                     # crossing lines (hand meets hand)
        for _ in range(2):
            x1, y1, x2, y2 = rng.integers(0, S, 4)
            cv2.line(m, (int(x1), int(y1)), (int(x2), int(y2)), 1, t)
    return m.astype(bool)


class ClockGlyphs(Dataset):
    def __init__(self, train: bool, junk_share: float = 0.06 if JUNK == "marks" else 0.0):
        self.mnist = MNIST(root, train=train)
        self.train = train
        self.n_junk = int(len(self.mnist) * junk_share)

    def __len__(self):
        return len(self.mnist) + self.n_junk

    def __getitem__(self, i):
        rng = np.random.default_rng(None if self.train else i)
        if i < len(self.mnist):
            img, y = self.mnist[i]
            mask = to_mask(np.asarray(img), rng, augment=self.train)
        else:
            mask, y = stray_mark(rng), NOT_A_DIGIT
        x = (normalise_glyph(mask) - 0.1307) / 0.3081
        return torch.from_numpy(x[None].astype(np.float32)), int(y)


class RealGlyphs(Dataset):
    """Weakly labelled glyphs cut from real clocks (already normalised 28x28), with light augmentation."""

    def __init__(self, path, repeat):
        d = np.load(path)
        self.g, self.y, self.repeat = d["glyphs"], d["labels"].astype(int), repeat

    def __len__(self):
        return len(self.y) * self.repeat

    def __getitem__(self, i):
        i %= len(self.y)
        rng = np.random.default_rng()
        g = self.g[i]
        M = cv2.getRotationMatrix2D((14, 14), rng.uniform(-12, 12), rng.uniform(0.9, 1.1))
        g = cv2.warpAffine(g, M, (28, 28))
        x = (g - 0.1307) / 0.3081
        return torch.from_numpy(x[None].astype(np.float32)), int(self.y[i])


train_set = ClockGlyphs(True)
if REAL:
    real = RealGlyphs(config.DATA_ROOT / "data" / "cache" / "clock_glyphs_train.npz", repeat=1)
    real.repeat = max(1, round(len(train_set) / len(real.y)))
    train_set = torch.utils.data.ConcatDataset([train_set, real])
    print(f"real clock glyphs: {len(real.y)} x {real.repeat}", flush=True)
train = DataLoader(train_set, batch_size=128, shuffle=True, num_workers=0)
test = DataLoader(ClockGlyphs(False), batch_size=512)

net = _net()
opt = torch.optim.Adam(net.parameters(), 1e-3)
sched = torch.optim.lr_scheduler.StepLR(opt, 2, 0.3)
for epoch in range(5):
    net.train()
    for x, y in train:
        opt.zero_grad()
        torch.nn.functional.cross_entropy(net(x), y).backward()
        opt.step()
    sched.step()
    net.eval()
    correct = digits = digit_correct = 0
    with torch.inference_mode():
        for x, y in test:
            pred = net(x).argmax(1)
            correct += (pred == y).sum().item()
            d = y != NOT_A_DIGIT
            digits += d.sum().item()
            digit_correct += (pred[d] == y[d]).sum().item()
    print(f"epoch {epoch + 1}: test accuracy {correct / len(test.dataset):.4f} "
          f"(digits only {digit_correct / digits:.4f})", flush=True)
torch.save(net.state_dict(), OUT)
print("saved", OUT, OUT.stat().st_size // 1024, "KB")
