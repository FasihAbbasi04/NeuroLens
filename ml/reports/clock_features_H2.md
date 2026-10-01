# Clock-content features on CDT.v3, held-out people (n = 1486 drawings, 1326 people)

| Feature | Spearman ρ with NHATS score | measurable in | score 0–1 mean | score 5 mean |
|---|---|---|---|---|
| clock_completeness | 0.365 | 100% | 3.61 | 9.79 |
| number_sequence_correct | 0.381 | 100% | 0.29 | 0.78 |
| hands_present | 0.027 | 100% | 1.18 | 1.80 |
| hands_correct | 0.325 | 100% | 0.45 | 1.61 |
| number_spatial_distribution | -0.306 | 99% | 0.86 | 0.42 |
| left_right_balance | -0.162 | 100% | 0.45 | 0.12 |
| number_size_consistency | -0.145 | 100% | 0.28 | 0.24 |

## Composite clock score (ridge on the 7 features, person-grouped 5-fold CV)

- Spearman ρ = 0.469
- QWK = 0.480
- exact = 50.1%, within ±1 = 94.5%
- impaired (NHATS ≤ 3) AUC = 0.805