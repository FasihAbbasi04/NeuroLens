"""Clock drawing vs cognitive impairment on the MCI-multiple-drawings dataset (deep + explainable + hybrid).

Data: Ruengchaijatuporn et al., "An explainable self-attention deep neural network for detecting mild cognitive
impairment using multi-input digital drawing tasks," Alzheimer's Research & Therapy 14:111, 2022
(github.com/cccnlab/MCI-multiple-drawings): 918 people from King Chulalongkorn Memorial Hospital, digital drawings
of the clock at 11:10 (plus cube and trail-making, not used: the app has no such tasks), MoCA score per person;
MCI = MoCA < 25 (267 MCI / 651 healthy). Used for non-commercial research with citation; not redistributed.
Place it in <DATA_ROOT>/data/raw/mci_multiple_drawings/{label.csv, images.zip}.

1. Zero-shot: the deployed NeuroLens clock score (artifacts/clock_composite.joblib, built on CDT.v3 quality
   scores) applied without retraining - does it detect MCI?
2. Explainable: the 7 clock-content features + logistic regression.
3. Deep: ImageNet-pretrained EfficientNet-B0 (frozen) embeddings + logistic regression; with --finetune, the
   network's last blocks are also fine-tuned on each training fold.
4. Hybrid: mean of the explainable and deep probabilities.
Stratified 5-fold x 3 (one drawing per person), identical folds for all models.
Writes reports/clock_mci.md; per-person features/embeddings are cached under <DATA_ROOT>/data/cache (not in git).

Usage: python scripts/run_clock_mci.py [--finetune] [--limit=N]
"""
import io
import sys
import zipfile
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GridSearchCV, RepeatedStratifiedKFold, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from neurolens_ml import config  # noqa: E402

SRC = config.DATA_ROOT / "data" / "raw" / "mci_multiple_drawings"
CACHE = config.DATA_ROOT / "data" / "cache"
FINETUNE = "--finetune" in sys.argv
LIMIT = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--limit=")), 0))
MOCA_CUT = 25


def load():
    lab = pd.read_csv(SRC / "label.csv")
    z = zipfile.ZipFile(SRC / "images.zip")
    have = {n.split("/")[1] for n in z.namelist() if n.endswith("/clock.png") and n.startswith("images/")}
    lab = lab[lab.patient_id.astype(str).isin(have)].reset_index(drop=True)
    if LIMIT:
        lab = lab.groupby(lab.MoCA_score < MOCA_CUT, group_keys=False).head(LIMIT // 2).reset_index(drop=True)
    imgs = [Image.open(io.BytesIO(z.read(f"images/{p}/clock.png"))).convert("RGB") for p in lab.patient_id.astype(str)]
    return lab, (lab.MoCA_score < MOCA_CUT).astype(int).to_numpy(), imgs


def clock_features(lab, imgs):
    from neurolens_ml.clock.analyze import analyze_image

    path = CACHE / f"mci_clock_features{'_limit' if LIMIT else ''}.csv"
    if path.exists():
        f = pd.read_csv(path, dtype={"patient_id": str}).set_index("patient_id")
        if len(f) == len(lab):
            return f.loc[lab.patient_id.astype(str)]
    rows = []
    for k, (pid, im) in enumerate(zip(lab.patient_id.astype(str), imgs)):
        rows.append({"patient_id": pid, **analyze_image(im)})
        if k % 100 == 0:
            print(f"  clock features {k}/{len(imgs)}", flush=True)
    f = pd.DataFrame(rows).set_index("patient_id")
    CACHE.mkdir(parents=True, exist_ok=True)
    f.to_csv(path)
    return f


def embeddings(lab, imgs):
    from neurolens_ml.clock.embed import embed_images

    path = CACHE / f"mci_clock_effb0{'_limit' if LIMIT else ''}.npy"
    if path.exists():
        e = np.load(path)
        if len(e) == len(lab):
            return e
    e = embed_images(imgs)
    np.save(path, e)
    return e


def finetune_probs(imgs, y, tr, te, seed, epochs=8):
    """Fine-tune EfficientNet-B0 (last two blocks + new head) on the training fold; return test probabilities."""
    import torch
    from torchvision.models import EfficientNet_B0_Weights, efficientnet_b0
    from neurolens_ml.clock.embed import preprocess

    torch.manual_seed(seed)
    m = efficientnet_b0(weights=EfficientNet_B0_Weights.IMAGENET1K_V1)
    m.classifier = torch.nn.Sequential(torch.nn.Dropout(0.3), torch.nn.Linear(1280, 1))
    for p in m.features[:-2].parameters():
        p.requires_grad = False
    X = torch.from_numpy(np.stack([preprocess(im) for im in imgs]))
    pos_w = torch.tensor((y[tr] == 0).sum() / max((y[tr] == 1).sum(), 1), dtype=torch.float32)
    opt = torch.optim.AdamW([p for p in m.parameters() if p.requires_grad], lr=3e-4, weight_decay=1e-4)
    lossf = torch.nn.BCEWithLogitsLoss(pos_weight=pos_w)
    rng = np.random.default_rng(seed)
    for _ in range(epochs):
        m.train()
        for b in np.array_split(rng.permutation(tr), max(1, len(tr) // 16)):
            xb = X[b]
            if rng.random() < 0.5:                                    # light augmentation: small shifts
                xb = torch.roll(xb, shifts=(int(rng.integers(-8, 9)), int(rng.integers(-8, 9))), dims=(2, 3))
            opt.zero_grad()
            lossf(m(xb).squeeze(1), torch.from_numpy(y[b]).float()).backward()
            opt.step()
    m.eval()
    with torch.inference_mode():
        return torch.sigmoid(m(X[te]).squeeze(1)).numpy()


def lr_search():
    pipe = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                         LogisticRegression(max_iter=5000, class_weight="balanced"))
    return GridSearchCV(pipe, {"logisticregression__C": [0.003, 0.01, 0.03, 0.1, 0.3, 1.0]}, scoring="roc_auc",
                        cv=StratifiedKFold(5, shuffle=True, random_state=config.RANDOM_STATE))


def scores(y, p):
    pred = (p >= 0.5).astype(int)
    sens, spec = pred[y == 1].mean(), 1 - pred[y == 0].mean()
    return {"auc": roc_auc_score(y, p), "bal_acc": (sens + spec) / 2, "sensitivity": sens, "specificity": spec}


def main():
    lab, y, imgs = load()
    print(f"people {len(y)} ({y.sum()} MCI, MoCA < {MOCA_CUT})", flush=True)
    F = clock_features(lab, imgs)
    comp = joblib.load(ROOT / "artifacts" / "clock_composite.joblib")
    Xf = F[comp["features"]].to_numpy(float)
    E = embeddings(lab, imgs)

    lines = ["# Clock drawing vs MCI (MCI-multiple-drawings, Ruengchaijatuporn et al. 2022)", "",
             f"{len(y)} people, {y.sum()} MCI (MoCA < {MOCA_CUT}). One clock drawing (11:10) per person.", ""]
    raw = comp["model"].predict(np.nan_to_num(Xf, nan=np.nanmedian(Xf, 0)))
    zs_auc = roc_auc_score(y, -raw)
    lines += ["## 1. Deployed clock score, no retraining", "",
              f"AUC for MCI = **{zs_auc:.3f}** (score trained on CDT.v3 clock-quality labels only). "
              f"Mean score: healthy {raw[y == 0].mean():.2f}, MCI {raw[y == 1].mean():.2f} (0–5 scale).", ""]
    for k in comp["features"]:
        v = F[k].to_numpy(float)
        ok = np.isfinite(v)
        if ok.sum() > 10 and len(set(y[ok])) > 1:
            a = roc_auc_score(y[ok], v[ok])
            lines.append(f"- {k}: AUC {max(a, 1 - a):.3f} ({'higher' if a > 0.5 else 'lower'} in MCI)")
    lines.append("")

    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=1 if FINETUNE else 3, random_state=config.RANDOM_STATE)
    rows = []
    for k, (tr, te) in enumerate(cv.split(Xf, y)):
        p_f = lr_search().fit(Xf[tr], y[tr]).predict_proba(Xf[te])[:, 1]
        p_d = lr_search().fit(E[tr], y[tr]).predict_proba(E[te])[:, 1]
        res = {"Explainable (7 clock features)": p_f, "Deep (EfficientNet-B0 embeddings)": p_d,
               "Hybrid (mean)": (p_f + p_d) / 2}
        if FINETUNE:
            p_ft = finetune_probs(imgs, y, tr, te, seed=k)
            res["Deep (EfficientNet-B0 fine-tuned)"] = p_ft
            res["Hybrid (features + fine-tuned)"] = (p_f + p_ft) / 2
        for name, p in res.items():
            rows.append({"fold": k, "model": name, **scores(y[te], p)})
        print(f"fold {k + 1}: " + "  ".join(f"{n.split(' (')[0]} {scores(y[te], p)['auc']:.3f}" for n, p in res.items()), flush=True)
    f = pd.DataFrame(rows)
    lines += [f"## 2. Trained on this data (stratified 5-fold × {1 if FINETUNE else 3}, identical folds)", "",
              "| Model | AUC | Balanced acc. | Sensitivity | Specificity |", "|---|---|---|---|---|"]
    for name, g in f.groupby("model", sort=False):
        lines.append(f"| {name} | {g.auc.mean():.3f} ± {g.auc.std():.3f} | {g.bal_acc.mean():.3f} | "
                     f"{g.sensitivity.mean():.3f} | {g.specificity.mean():.3f} |")
    out = ROOT / "reports" / f"clock_mci{'_finetune' if FINETUNE else ''}{'_limit' if LIMIT else ''}.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
