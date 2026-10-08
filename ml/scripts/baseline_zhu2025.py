"""Re-implementation of the Parkinson's base paper (FYP-2):

Z. Zhu, E. Wu, P. Leng, J. Sun, M. Ma, Z. Pan, "Finger drawing on smartphone screens enables early Parkinson's
disease detection through hybrid 1D-CNN and BiGRU deep learning architecture," PLOS One 20(7): e0327733, 2025.
Same dataset as NeuroLens (ParkinsonHW: 28 PD / 30 HC, finger on a smartphone), so the comparison is like for like.

Following the paper (Methods 3.3-3.6):
- inputs: 8 signals per sample (x, y, vx, vy, ax, ay, jx, jy) as recorded in the dataset; z-score per signal
  (fitted on the training subjects of each fold)
- segmentation: 32-sample sliding windows with 75% overlap; the final partial window zero-padded
- model: two multi-branch 1D-CNN blocks (parallel convolutions with kernel 1, 3, 5 and a 1x3 max-pool branch;
  8 filters per branch in block 1, 16 in block 2; outputs concatenated with the block input as a residual path),
  a bidirectional GRU (64 units per direction), flattened, a fully connected layer with dropout 0.3 and a sigmoid
- training: Adam, learning rate 0.001, batch size 4, binary cross-entropy
- evaluation: stratified 10-fold cross-validation with all windows of a subject in one fold; the drawing's
  probability is the mean of its window probabilities; the fused result averages spiral and wave; > 0.5 = PD
Not stated in the paper, chosen here: 20 epochs, the FC layer width (64), the conv activation (ReLU), and
3 repetitions of the 10-fold CV instead of 10 (CPU time; folds run in parallel, one CPU thread each).
Writes reports/baseline_zhu2025.md.

--no-position drops the absolute screen position (x, y) and keeps the 6 movement signals, to check whether the
model relies on where on the screen people drew (a recording-setup shortcut) rather than on how they moved.
Writes reports/baseline_zhu2025_nopos.md.
"""
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import RepeatedStratifiedKFold

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from neurolens_ml import config  # noqa: E402
from neurolens_ml.io.datasets import PHW_COLS  # noqa: E402

WIN, STEP, EPOCHS, BATCH, LR = 32, 8, 20, 4, 1e-3
NOPOS = "--no-position" in sys.argv
SIGNALS = ["vx", "vy", "ax", "ay", "jx", "jy"] if NOPOS else ["x", "y", "vx", "vy", "ax", "ay", "jx", "jy"]
REPEATS = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--repeats=")), 3))
torch.manual_seed(0)
np.random.seed(0)


def load(task):
    folder = {"spiral": "Spiral", "wave": "Wavy"}[task]
    out = {}
    for f in sorted((config.PARKINSONHW_DIR / folder).glob("*/*.txt")):
        d = pd.read_csv(f, header=None, names=PHW_COLS)
        m = re.match(r"(\d+)_(PD|HC)_", f.name)
        out[int(m.group(1))] = (d[SIGNALS].to_numpy(np.float32), int(m.group(2) == "PD"))
    return out


def windows(seq):
    n = len(seq)
    starts = list(range(0, max(n - WIN, 0) + 1, STEP))
    if not starts or starts[-1] + WIN < n:
        starts.append(starts[-1] + STEP if starts else 0)
    out = np.zeros((len(starts), WIN, seq.shape[1]), np.float32)
    for k, s in enumerate(starts):
        part = seq[s:s + WIN]
        out[k, :len(part)] = part                    # zero padding for the last partial window
    return out


class Block(nn.Module):
    """Multi-branch 1D-CNN block: conv k=1, 3, 5 and max-pool(3)+conv1, concatenated with the input (residual)."""

    def __init__(self, c_in, f):
        super().__init__()
        self.b1 = nn.Conv1d(c_in, f, 1)
        self.b3 = nn.Conv1d(c_in, f, 3, padding=1)
        self.b5 = nn.Conv1d(c_in, f, 5, padding=2)
        self.bp = nn.Sequential(nn.MaxPool1d(3, stride=1, padding=1), nn.Conv1d(c_in, f, 1))
        self.out_ch = c_in + 4 * f

    def forward(self, x):
        y = torch.cat([self.b1(x), self.b3(x), self.b5(x), self.bp(x)], 1)
        return torch.cat([x, torch.relu(y)], 1)


class ZhuNet(nn.Module):
    def __init__(self, c=8):
        super().__init__()
        self.b1 = Block(c, 8)
        self.b2 = Block(self.b1.out_ch, 16)
        self.gru = nn.GRU(self.b2.out_ch, 64, batch_first=True, bidirectional=True)
        self.drop = nn.Dropout(0.3)
        self.fc = nn.Sequential(nn.Linear(WIN * 128, 64), nn.ReLU(), nn.Dropout(0.3), nn.Linear(64, 1))

    def forward(self, x):                           # x: (batch, time, 8)
        z = self.b2(self.b1(x.transpose(1, 2))).transpose(1, 2)
        h, _ = self.gru(z)
        return self.fc(self.drop(h).flatten(1)).squeeze(1)


def run_task(data, tr_ids, te_ids):
    """Train on the training subjects' windows; return the mean window probability per test subject."""
    allx = np.concatenate([data[i][0] for i in tr_ids])
    mu, sd = allx.mean(0), allx.std(0) + 1e-6
    Xw, yw = [], []
    for i in tr_ids:
        w = windows((data[i][0] - mu) / sd)
        Xw.append(w)
        yw.append(np.full(len(w), data[i][1], np.float32))
    X, y = torch.from_numpy(np.concatenate(Xw)), torch.from_numpy(np.concatenate(yw))
    net = ZhuNet(len(SIGNALS))
    opt = torch.optim.Adam(net.parameters(), LR)
    lossf = nn.BCEWithLogitsLoss()
    for _ in range(EPOCHS):
        net.train()
        perm = torch.randperm(len(X))
        for k in range(0, len(X), BATCH):
            idx = perm[k:k + BATCH]
            opt.zero_grad()
            lossf(net(X[idx]), y[idx]).backward()
            opt.step()
    net.eval()
    out = {}
    with torch.inference_mode():
        for i in te_ids:
            w = torch.from_numpy(windows((data[i][0] - mu) / sd))
            out[i] = torch.sigmoid(net(w)).mean().item()
    return out


def scores(y, p):
    pred = (p > 0.5).astype(int)
    return {"accuracy": (pred == y).mean(), "sensitivity": pred[y == 1].mean(), "specificity": 1 - pred[y == 0].mean(),
            "auc": roc_auc_score(y, p) if len(set(y)) > 1 else np.nan}


def fold_job(args):
    k, tr_ids, te_ids, yt = args
    torch.set_num_threads(1)
    torch.manual_seed(k)
    sp, wv = load("spiral"), load("wave")
    ps, pw = run_task(sp, tr_ids, te_ids), run_task(wv, tr_ids, te_ids)
    a = np.array([ps[i] for i in te_ids])
    b = np.array([pw[i] for i in te_ids])
    return k, scores(yt, a), scores(yt, b), scores(yt, (a + b) / 2)


def main():
    from multiprocessing import Pool

    sp, wv = load("spiral"), load("wave")
    ids = np.array(sorted(set(sp) & set(wv)))
    y = np.array([sp[i][1] for i in ids])
    print(f"subjects {len(ids)} ({y.sum()} PD); windows per spiral ~{np.mean([len(windows(sp[i][0])) for i in ids]):.0f}", flush=True)
    cv = RepeatedStratifiedKFold(n_splits=10, n_repeats=REPEATS, random_state=0)
    folds = {"spiral": [], "wave": [], "fused": []}
    t0 = time.time()
    jobs = [(k, ids[tr], ids[te], y[te]) for k, (tr, te) in enumerate(cv.split(ids, y))]
    with Pool(6) as pool:
        for k, s_sp, s_wv, s_fu in pool.imap_unordered(fold_job, jobs):
            folds["spiral"].append(s_sp)
            folds["wave"].append(s_wv)
            folds["fused"].append(s_fu)
            print(f"fold {k + 1}/{len(jobs)} done: fused acc {s_fu['accuracy']:.3f}  ({time.time() - t0:.0f} s)", flush=True)
    lines = ["# Base paper re-implementation: Zhu et al. 2025 (1D-CNN + BiGRU) on ParkinsonHW"
             + (", without screen position (6 movement signals)" if NOPOS else ""), "",
             f"Stratified 10-fold CV × {REPEATS}, subject-level folds, 32-sample windows (75% overlap), "
             f"Adam 1e-3, batch 4, {EPOCHS} epochs.", "",
             "| Task | Accuracy | Sensitivity | Specificity | AUC | Paper reports (accuracy) |", "|---|---|---|---|---|---|"]
    paper = {"spiral": "87.93%", "wave": "87.24%", "fused": "91.20% (AUC 0.949)"}
    for t in ("spiral", "wave", "fused"):
        f = pd.DataFrame(folds[t])
        lines.append(f"| {t} | {f.accuracy.mean():.3f} ± {f.accuracy.std():.3f} | {f.sensitivity.mean():.3f} | "
                     f"{f.specificity.mean():.3f} | {f.auc.mean():.3f} | {paper[t]} |")
    (ROOT / "reports" / ("baseline_zhu2025_nopos.md" if NOPOS else "baseline_zhu2025.md")).write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
