"""Deep sequence branch for Parkinson's (hybrid model, FYP-2 final phase).

Architecture of the base paper (Zhu et al. 2025, PLOS One 20(7) e0327733): two multi-branch 1D-CNN blocks and a
bidirectional GRU over 32-sample windows (75% overlap); a drawing's probability is the mean over its windows.

Unlike the base-paper re-implementation (scripts/baseline_zhu2025.py), which reads the velocity and acceleration
columns pre-computed by the ParkinsonHW app, the input here is computed from the raw touch points with our own
code, so phone uploads get exactly the same treatment as training data:
  six movement signals (vx, vy, ax, ay, jx, jy) in mm/s, mm/s^2, mm/s^3, after resampling each stroke to 60 Hz
  (about ParkinsonHW's rate) and Savitzky-Golay differentiation. Screen position is not used; the base-paper
  check without position (reports/baseline_zhu2025_nopos.md) showed it is not needed.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.signal import savgol_filter

from ..io.strokes import Recording

SEQ_HZ = 60
WIN, STEP = 32, 8
N_SIGNALS = 6


def signals(rec: Recording, hz: int = SEQ_HZ, with_times: bool = False):
    """(T, 6) movement signals of all strokes, concatenated in drawing order (and, if asked, each sample's time
    in seconds from the start of the recording)."""
    parts, times = [], []
    win = max(5, int(round(0.07 * hz)) | 1)
    for x, y, t in rec.strokes():
        ts = t / 1000.0
        tu = np.arange(ts[0], ts[-1], 1.0 / hz)
        if tu.size < win + 2:
            continue
        xs, ys = np.interp(tu, ts, x), np.interp(tu, ts, y)
        cols = [savgol_filter(s, win, 3, deriv=k, delta=1.0 / hz, mode="interp") for k in (1, 2, 3) for s in (xs, ys)]
        parts.append(np.stack(cols, 1))          # vx, vy, ax, ay, jx, jy
        times.append(tu)
    seq = np.concatenate(parts).astype(np.float32) if parts else np.zeros((0, N_SIGNALS), np.float32)
    if with_times:
        return seq, (np.concatenate(times) if times else np.zeros(0))
    return seq


def windows(seq: np.ndarray) -> tuple[np.ndarray, list[int]]:
    """32-sample windows with 75% overlap; the last partial window is zero-padded. Returns (windows, start index)."""
    n = len(seq)
    starts = list(range(0, max(n - WIN, 0) + 1, STEP))
    if not starts or starts[-1] + WIN < n:
        starts.append(starts[-1] + STEP if starts else 0)
    out = np.zeros((len(starts), WIN, seq.shape[1]), np.float32)
    for k, s in enumerate(starts):
        part = seq[s:s + WIN]
        out[k, :len(part)] = part
    return out, starts


def _modules():
    import torch
    import torch.nn as nn

    class Block(nn.Module):
        """Multi-branch 1D-CNN block: kernels 1, 3, 5 and max-pool + 1x1 conv, concatenated with the input."""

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

    class SeqNet(nn.Module):
        def __init__(self, c=N_SIGNALS):
            super().__init__()
            self.b1 = Block(c, 8)
            self.b2 = Block(self.b1.out_ch, 16)
            self.gru = nn.GRU(self.b2.out_ch, 64, batch_first=True, bidirectional=True)
            self.drop = nn.Dropout(0.3)
            self.fc = nn.Sequential(nn.Linear(WIN * 128, 64), nn.ReLU(), nn.Dropout(0.3), nn.Linear(64, 1))

        def forward(self, x):                       # x: (batch, time, signals)
            z = self.b2(self.b1(x.transpose(1, 2))).transpose(1, 2)
            h, _ = self.gru(z)
            return self.fc(self.drop(h).flatten(1)).squeeze(1)

    return SeqNet


@dataclass
class SeqModel:
    """One trained network for one task, with the normalisation fitted on its training people."""
    task: str
    mu: np.ndarray
    sd: np.ndarray
    state: dict

    def _net(self):
        import torch

        net = _modules()()
        net.load_state_dict({k: torch.as_tensor(v) for k, v in self.state.items()})
        net.eval()
        return net

    def window_logits(self, rec: Recording) -> tuple[np.ndarray, list[int]]:
        """Network output (log-odds of PD) for each window and the window start indices (into signals(rec))."""
        import torch

        seq = signals(rec)
        if len(seq) == 0:
            return np.zeros(0), []
        w, starts = windows((seq - self.mu) / self.sd)
        with torch.inference_mode():
            return self._net()(torch.from_numpy(w)).numpy(), starts

    def window_probs(self, rec: Recording) -> tuple[np.ndarray, list[int]]:
        """PD probability of each window and the window start indices."""
        z, starts = self.window_logits(rec)
        return 1 / (1 + np.exp(-z)), starts

    def window_spans(self, rec: Recording) -> list[tuple[float, float, float, float]]:
        """(start s, end s, PD probability, log-odds) of each window, for showing where the network reacted.
        The log-odds still differ between windows when the probabilities are all close to 0 or 1."""
        z, starts = self.window_logits(rec)
        _, t = signals(rec, with_times=True)
        return [(float(t[s]), float(t[min(s + WIN, len(t)) - 1]), float(1 / (1 + np.exp(-q))), float(q))
                for s, q in zip(starts, z)]

    def predict(self, rec: Recording) -> float:
        p, _ = self.window_probs(rec)
        return float(p.mean()) if p.size else float("nan")


def train(recs: list[Recording], labels: list[int], task: str, epochs: int = 20, batch: int = 4,
          lr: float = 1e-3, seed: int = 0) -> SeqModel:
    """Train on the windows of the given recordings (all windows of a person share that person's label)."""
    import torch
    import torch.nn as nn

    torch.manual_seed(seed)
    np.random.seed(seed)
    seqs = [signals(r) for r in recs]
    allx = np.concatenate([s for s in seqs if len(s)])
    mu, sd = allx.mean(0), allx.std(0) + 1e-6
    Xw, yw = [], []
    for s, lab in zip(seqs, labels):
        if len(s) == 0:
            continue
        w, _ = windows((s - mu) / sd)
        Xw.append(w)
        yw.append(np.full(len(w), lab, np.float32))
    X, y = torch.from_numpy(np.concatenate(Xw)), torch.from_numpy(np.concatenate(yw))
    net = _modules()()
    opt = torch.optim.Adam(net.parameters(), lr)
    lossf = nn.BCEWithLogitsLoss()
    for _ in range(epochs):
        net.train()
        perm = torch.randperm(len(X))
        for k in range(0, len(X), batch):
            idx = perm[k:k + batch]
            opt.zero_grad()
            lossf(net(X[idx]), y[idx]).backward()
            opt.step()
    state = {k: v.detach().cpu().numpy() for k, v in net.state_dict().items()}
    return SeqModel(task, mu.astype(np.float32), sd.astype(np.float32), state)
