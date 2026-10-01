# Clock-content features on CDT.v3, held-out people (n = 1486 drawings, 1326 people)

| Feature | Spearman ρ with NHATS score | measurable in | score 0–1 mean | score 5 mean |
|---|---|---|---|---|
| clock_completeness | 0.193 | 100% | 3.27 | 8.48 |
| number_sequence_correct | 0.361 | 94% | 0.18 | 0.66 |
| hands_present | 0.113 | 100% | 0.67 | 1.69 |
| hands_correct | 0.297 | 100% | 0.15 | 1.40 |
| number_spatial_distribution | -0.302 | 92% | 0.84 | 0.44 |
| left_right_balance | -0.110 | 94% | 0.41 | 0.14 |
| number_size_consistency | -0.208 | 94% | 0.39 | 0.28 |

## Composite clock score (ridge on the 7 features, person-grouped 5-fold CV)

- Spearman ρ = 0.403
- QWK = 0.315
- exact = 48.6%, within ±1 = 92.8%
- impaired (NHATS ≤ 3) AUC = 0.759