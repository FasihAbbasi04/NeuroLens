# Base paper protocol re-implementation: Cilia et al. 2022 (DARWIN benchmark)

Per-task classifier selection (RF, LR, KNN, LDA, GNB, SVM, DT, MLP) by inner 5-fold CV, majority vote over tasks; outer stratified 10-fold × 3, subject-level.

| Setting | Tasks | Features | Accuracy | Sensitivity | Specificity | AUC |
|---|---|---|---|---|---|---|
| A. Base paper setting (pen tablet) | 25 | 450 | 0.883 ± 0.091 | 0.836 | 0.934 | 0.971 |
| B. NeuroLens constraints (phone) | 2 | 14 | 0.686 ± 0.083 | 0.461 | 0.921 | 0.862 |

Classifiers chosen per task (A. Base paper setting (pen tablet)): RF 290, LR 170, LDA 75, GNB 69, SVM 68, MLP 48, KNN 17, DT 13

Classifiers chosen per task (B. NeuroLens constraints (phone)): SVM 17, LR 16, MLP 11, RF 11, LDA 5

With only two tasks, a majority vote needs both task classifiers to agree on Alzheimer's, which explains the low sensitivity in setting B.

Reported by the base paper (as summarised in Ul Rehman & Mitra 2025): 94.28% accuracy, 88.24% sensitivity, 100% specificity.