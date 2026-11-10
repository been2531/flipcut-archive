# Stage A copy metric

Gate: SSIM ≥ 0.80 AND MAE ≤ 0.08 AND coastline edge-IoU ≥ 0.70 AND caption IoU ≥ 0.80 AND (if the ref is a cloudy parchment frame) coverage within ±5 pp.
A bright diff is a fail. Clouds must read as puffy cumulus, not flat fog.

| module | t | SSIM | MAE | edgeIoU | capIoU | fog ref/copy | cloudSSIM | gate |
|---|---:|---:|---:|---:|---:|---|---:|---|
| network | 4.0 | 0.500 | 0.234 | 0.119 | 0.000 |  |  | **FAIL** |
| network | 6.8 | 0.423 | 0.337 | 0.076 | 0.054 |  |  | **FAIL** |
| flow | 4.0 | 0.895 | 0.031 | 0.195 | 0.640 | 70.7% / 70.0% | 1.000 | **FAIL** |
| flow | 6.8 | 0.842 | 0.044 | 0.151 | 0.821 | 58.2% / 57.7% | 1.000 | **FAIL** |
| heatmap | 4.0 | 0.379 | 0.172 | 0.058 | 0.000 |  |  | **FAIL** |
| heatmap | 6.8 | 0.113 | 0.319 | 0.030 | 1.000 |  |  | **FAIL** |
| timeline | 4.0 | 0.487 | 0.218 | 0.072 | 0.217 |  |  | **FAIL** |
| timeline | 6.8 | 0.322 | 0.276 | 0.027 | 0.000 |  |  | **FAIL** |
| boundary | 4.0 | 0.380 | 0.281 | 0.035 | 0.032 |  |  | **FAIL** |
| boundary | 6.8 | 0.380 | 0.281 | 0.035 | 0.032 |  |  | **FAIL** |
| label | 4.0 | 0.146 | 0.246 | 0.031 | 1.000 |  |  | **FAIL** |
| label | 6.8 | 0.524 | 0.195 | 0.151 | 0.000 |  |  | **FAIL** |
| camera | 4.0 | 0.680 | 0.149 | 0.099 | 0.006 |  |  | **FAIL** |
| camera | 9.2 | 0.164 | 0.241 | 0.017 | 0.000 |  |  | **FAIL** |
