# Stage A copy metric

Gate: SSIM ≥ 0.80 AND MAE ≤ 0.08 AND coastline chamfer ≤ 0.8% of frame width (8.64 px) AND caption IoU ≥ 0.80 AND (if ref clouds ≥ 20%) coverage within ±5 pp. Edge-IoU @ 6 px is reported but not a gate (see HARVEST_SPEC projection test).
A bright diff is a fail. Clouds must read as puffy cumulus, not flat fog.

| module | t | SSIM | MAE | chamfer | edgeIoU | capIoU | fog ref/copy | cloudSSIM | gate |
|---|---:|---:|---:|---:|---:|---:|---|---:|---|
| flow | 4.0 | 0.883 | 0.051 | 18.50px | 0.235 | 0.701 | 70.7% / 71.7% | 0.944 | **FAIL** |
| flow | 6.8 | 0.842 | 0.074 | 21.46px | 0.206 | 0.930 | 58.2% / 53.7% | 0.978 | **FAIL** |
