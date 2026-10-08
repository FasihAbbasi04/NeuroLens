# Base paper re-implementation: Zhu et al. 2025 (1D-CNN + BiGRU) on ParkinsonHW

Stratified 10-fold CV × 3, subject-level folds, 32-sample windows (75% overlap), Adam 1e-3, batch 4, 20 epochs.

| Task | Accuracy | Sensitivity | Specificity | AUC | Paper reports (accuracy) |
|---|---|---|---|---|---|
| spiral | 0.941 ± 0.100 | 0.911 | 0.967 | 0.994 | 87.93% |
| wave | 0.929 ± 0.112 | 0.917 | 0.933 | 0.981 | 87.24% |
| fused | 0.970 ± 0.069 | 0.944 | 0.989 | 0.993 | 91.20% (AUC 0.949) |