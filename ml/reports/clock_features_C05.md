# Clock-content features on CDT.v3, held-out people (n = 1486 drawings, 1326 people)

| Feature | Spearman ρ with NHATS score | measurable in | score 0–1 mean | score 5 mean |
|---|---|---|---|---|
| clock_completeness | 0.259 | 100% | 2.64 | 8.50 |
| number_sequence_correct | 0.366 | 92% | 0.21 | 0.76 |
| hands_present | 0.113 | 100% | 0.67 | 1.69 |
| hands_correct | 0.297 | 100% | 0.15 | 1.40 |
| number_spatial_distribution | -0.331 | 90% | 0.79 | 0.39 |
| left_right_balance | -0.151 | 92% | 0.49 | 0.13 |
| number_size_consistency | -0.183 | 92% | 0.28 | 0.22 |

## Composite clock score (ridge on the 7 features, person-grouped 5-fold CV)

- Spearman ρ = 0.413
- QWK = 0.345
- exact = 49.8%, within ±1 = 93.4%
- impaired (NHATS ≤ 3) AUC = 0.754