# Additional measures chosen inside nested cross-validation

Proposal features always kept; inner 5-fold CV chooses k ∈ {0, 5, all} extra measures (ANOVA F on training folds) together with the ensemble settings; outer stratified 10-fold × 3 repeats.

## spiral + wave (28 proposal features + 19 candidates, n = 58)

| Accuracy | AUC | Sensitivity | Specificity |
|---|---|---|---|
| 0.911 ± 0.129 | 0.959 ± 0.094 | 0.922 ± 0.168 | 0.900 ± 0.199 |

Extra measures chosen (k) across the 30 outer folds: k=5: 4, k=19: 26

How often each candidate was chosen: sp_x_speed_cv 30/30, sp_x_velocity_peaks_per_s 30/30, wv_x_speed_cv 30/30, wv_x_line_residual_rms_mm 30/30, wv_x_velocity_peaks_per_s 29/30, sp_x_pause_rate 27/30, sp_x_n_strokes 26/30, sp_x_path_length_mm 26/30, sp_x_width_mm 26/30, sp_x_height_mm 26/30, sp_x_spiral_growth_mm_per_turn 26/30, sp_x_spiral_turns 26/30, sp_x_tremor_band_power 26/30, wv_x_n_strokes 26/30, wv_x_pause_rate 26/30, wv_x_path_length_mm 26/30, wv_x_width_mm 26/30, wv_x_height_mm 26/30, wv_x_tremor_band_power 26/30

## spiral only (14 proposal features + 10 candidates, n = 58)

| Accuracy | AUC | Sensitivity | Specificity |
|---|---|---|---|
| 0.910 ± 0.115 | 0.946 ± 0.106 | 0.911 ± 0.174 | 0.911 ± 0.174 |

Extra measures chosen (k) across the 30 outer folds: k=5: 20, k=10: 10

How often each candidate was chosen: sp_x_speed_cv 30/30, sp_x_velocity_peaks_per_s 30/30, sp_x_n_strokes 30/30, sp_x_pause_rate 30/30, sp_x_tremor_band_power 30/30, sp_x_path_length_mm 10/30, sp_x_width_mm 10/30, sp_x_height_mm 10/30, sp_x_spiral_growth_mm_per_turn 10/30, sp_x_spiral_turns 10/30
