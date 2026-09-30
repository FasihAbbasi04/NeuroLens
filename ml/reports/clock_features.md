# Clock-content features on CDT.v3 (n = 2980 drawings, 2662 people)

| Feature | Spearman ρ with NHATS score | measurable in | score 0–1 mean | score 5 mean |
|---|---|---|---|---|
| clock_completeness | 0.234 | 100% | 4.00 | 8.42 |
| number_sequence_correct | 0.345 | 96% | 0.17 | 0.59 |
| hands_present | 0.130 | 100% | 0.77 | 1.72 |
| hands_correct | 0.313 | 100% | 0.12 | 1.43 |
| number_spatial_distribution | -0.289 | 94% | 0.80 | 0.51 |
| left_right_balance | -0.120 | 96% | 0.33 | 0.15 |
| number_size_consistency | -0.239 | 96% | 0.45 | 0.34 |

## Composite clock score (ridge on the 7 features, person-grouped 5-fold CV)

- Spearman ρ = 0.395
- QWK = 0.312
- exact = 48.6%, within ±1 = 92.8%
- impaired (NHATS ≤ 3) AUC = 0.775