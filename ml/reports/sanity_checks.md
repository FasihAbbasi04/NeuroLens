# Sanity checks on the deployed models

## pd_plus (n = 58, 28 patients, 38 features)

- Duplicate subjects / identical rows: **0 / 0**
- Strongest single features (AUC alone): sp_speed_cv 0.93, sp_tremor_band_power 0.83, sp_velocity_peaks_per_s 0.81, wv_speed_cv 0.80, sp_velocity_variance 0.79
- Permutation test (100 shuffles): real AUC 0.939; shuffled labels AUC 0.493 ± 0.111; p = 0.010
- Pooled out-of-fold AUC 0.956, 95% CI [0.886, 0.999]; accuracy 0.897, 95% CI [0.810, 0.966]

## ad_proposal (n = 174, 89 patients, 14 features)

- Duplicate subjects / identical rows: **0 / 1**
- Strongest single features (AUC alone): total_time2 0.79, air_time2 0.77, paper_time2 0.74, total_time24 0.73, mean_speed_on_paper2 0.72
- Permutation test (100 shuffles): real AUC 0.870; shuffled labels AUC 0.509 ± 0.064; p = 0.010
- Pooled out-of-fold AUC 0.879, 95% CI [0.826, 0.928]; accuracy 0.799, 95% CI [0.741, 0.856]
