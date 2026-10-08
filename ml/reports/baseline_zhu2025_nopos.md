# Base paper re-implementation: Zhu et al. 2025 (1D-CNN + BiGRU) on ParkinsonHW, without screen position (6 movement signals)

Stratified 10-fold CV × 1, subject-level folds, 32-sample windows (75% overlap), Adam 1e-3, batch 4, 20 epochs.

| Task | Accuracy | Sensitivity | Specificity | AUC | Paper reports (accuracy) |
|---|---|---|---|---|---|
| spiral | 0.930 ± 0.120 | 0.883 | 0.967 | 0.961 | 87.93% |
| wave | 0.947 ± 0.086 | 0.950 | 0.933 | 0.989 | 87.24% |
| fused | 0.963 ± 0.078 | 0.950 | 0.967 | 1.000 | 91.20% (AUC 0.949) |