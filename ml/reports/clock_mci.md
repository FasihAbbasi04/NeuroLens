# Clock drawing vs MCI (MCI-multiple-drawings, Ruengchaijatuporn et al. 2022)

918 people, 267 MCI (MoCA < 25). One clock drawing (11:10) per person.

## 1. Deployed clock score, no retraining

AUC for MCI = **0.673** (score trained on CDT.v3 clock-quality labels only). Mean score: healthy 4.42, MCI 4.04 (0–5 scale).

- clock_completeness: AUC 0.629 (lower in MCI)
- number_sequence_correct: AUC 0.665 (lower in MCI)
- hands_present: AUC 0.504 (lower in MCI)
- hands_correct: AUC 0.602 (lower in MCI)
- number_spatial_distribution: AUC 0.601 (higher in MCI)
- left_right_balance: AUC 0.574 (higher in MCI)
- number_size_consistency: AUC 0.551 (higher in MCI)

## 2. Trained on this data (stratified 5-fold × 3, identical folds)

| Model | AUC | Balanced acc. | Sensitivity | Specificity |
|---|---|---|---|---|
| Explainable (7 clock features) | 0.672 ± 0.041 | 0.625 | 0.527 | 0.723 |
| Deep (EfficientNet-B0 embeddings) | 0.696 ± 0.043 | 0.640 | 0.525 | 0.755 |
| Hybrid (mean) | 0.715 ± 0.040 | 0.655 | 0.546 | 0.763 |