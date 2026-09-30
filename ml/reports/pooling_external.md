# Pooling and external test (spiral, 19 features)

ParkinsonHW: 58 people (28 PD), finger on phone. PaHaW: 72 people (36 PD, tested ON medication), pen on tablet, pressure unused.

## 1. Pooling (repeated 10-fold × 5 on the target dataset)

| Target | Training data | Model | Accuracy | AUC | Sensitivity | Specificity |
|---|---|---|---|---|---|---|
| ParkinsonHW | own only | Ensemble | 0.890 ± 0.135 | 0.948 ± 0.109 | 0.893 ± 0.190 | 0.887 ± 0.186 |
| ParkinsonHW | own + PaHaW (normalised) | Ensemble | 0.903 ± 0.117 | 0.928 ± 0.128 | 0.933 ± 0.161 | 0.880 ± 0.188 |
| ParkinsonHW | own + PaHaW (raw, no normalisation) | Ensemble | 0.891 ± 0.126 | 0.947 ± 0.105 | 0.913 ± 0.172 | 0.873 ± 0.189 |
| ParkinsonHW | own only | LogReg | 0.857 ± 0.128 | 0.943 ± 0.104 | 0.810 ± 0.254 | 0.900 ± 0.181 |
| ParkinsonHW | own + PaHaW (normalised) | LogReg | 0.864 ± 0.125 | 0.936 ± 0.102 | 0.870 ± 0.216 | 0.860 ± 0.192 |
| ParkinsonHW | own + PaHaW (raw, no normalisation) | LogReg | 0.891 ± 0.099 | 0.947 ± 0.108 | 0.843 ± 0.206 | 0.940 ± 0.129 |
| PaHaW | own only | Ensemble | 0.541 ± 0.169 | 0.543 ± 0.215 | 0.465 ± 0.242 | 0.627 ± 0.249 |
| PaHaW | own + ParkinsonHW (normalised) | Ensemble | 0.625 ± 0.156 | 0.640 ± 0.189 | 0.500 ± 0.227 | 0.752 ± 0.248 |
| PaHaW | own + ParkinsonHW (raw, no normalisation) | Ensemble | 0.599 ± 0.179 | 0.648 ± 0.212 | 0.572 ± 0.233 | 0.633 ± 0.258 |
| PaHaW | own only | LogReg | 0.590 ± 0.156 | 0.627 ± 0.207 | 0.507 ± 0.243 | 0.683 ± 0.226 |
| PaHaW | own + ParkinsonHW (normalised) | LogReg | 0.604 ± 0.150 | 0.647 ± 0.207 | 0.457 ± 0.246 | 0.755 ± 0.238 |
| PaHaW | own + ParkinsonHW (raw, no normalisation) | LogReg | 0.613 ± 0.186 | 0.611 ± 0.245 | 0.523 ± 0.249 | 0.710 ± 0.264 |

## 2. External test (train on one dataset, test on unseen people from the other)

Calibrated: 10 healthy people from the test dataset are used only to set its healthy reference and are left out of the test; repeated 30 times with different calibration groups.

| Train → test | Calibration | Model | Accuracy | AUC | Sensitivity | Specificity |
|---|---|---|---|---|---|---|
| ParkinsonHW → PaHaW | none (raw features) | Ensemble | 0.542 | 0.621 | 0.889 | 0.194 |
| ParkinsonHW → PaHaW | 10 healthy people | Ensemble | 0.564 ± 0.029 | 0.634 ± 0.031 | 0.386 ± 0.061 | 0.810 ± 0.078 |
| ParkinsonHW → PaHaW | none (raw features) | LogReg | 0.500 | 0.593 | 0.889 | 0.111 |
| ParkinsonHW → PaHaW | 10 healthy people | LogReg | 0.541 ± 0.036 | 0.593 ± 0.045 | 0.469 ± 0.114 | 0.641 ± 0.165 |
| PaHaW → ParkinsonHW | none (raw features) | Ensemble | 0.569 | 0.824 | 0.929 | 0.233 |
| PaHaW → ParkinsonHW | 10 healthy people | Ensemble | 0.713 ± 0.064 | 0.766 ± 0.063 | 0.798 ± 0.087 | 0.593 ± 0.161 |
| PaHaW → ParkinsonHW | none (raw features) | LogReg | 0.534 | 0.818 | 0.036 | 1.000 |
| PaHaW → ParkinsonHW | 10 healthy people | LogReg | 0.645 ± 0.053 | 0.730 ± 0.062 | 0.661 ± 0.087 | 0.623 ± 0.151 |