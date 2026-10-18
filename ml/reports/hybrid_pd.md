# Hybrid Parkinson's model: ensemble + deep sequence network (ParkinsonHW, 58 people)

Stratified 10-fold × 3, identical folds for all models (random_state=42); hybrid = 0.5 × ensemble + 0.5 × deep. Deep input: 6 movement signals computed from the raw touch points (60 Hz, Savitzky–Golay), one network per task.

| Model | Accuracy | AUC | Sensitivity | Specificity | Pooled AUC (95% CI) |
|---|---|---|---|---|---|
| Ensemble | 0.900 ± 0.121 | 0.952 | 0.922 | 0.878 | 0.955 (0.880–0.999) |
| Deep | 0.972 ± 0.063 | 1.000 | 0.956 | 0.989 | 0.994 (0.978–1.000) |
| Hybrid | 0.961 ± 0.072 | 0.996 | 0.956 | 0.967 | 0.994 (0.978–1.000) |
| Deep spiral | 0.927 ± 0.086 | 1.000 | 0.900 | 0.956 |  |
| Deep wave | 0.914 ± 0.098 | 0.993 | 0.944 | 0.889 |  |

Paired fold-wise accuracy difference, hybrid − ensemble: +0.061 (hybrid better in 9, equal in 21, worse in 0 of 30 folds).