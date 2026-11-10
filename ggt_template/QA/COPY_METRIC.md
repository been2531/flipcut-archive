# Stage A copy metric

Gate: SSIM ≥ 0.80 AND MAE ≤ 0.08 AND coastline chamfer ≤ 0.8% of frame width (8.64 px) AND caption IoU ≥ 0.80 AND (if ref clouds ≥ 20%) coverage within ±5 pp. Edge-IoU @ 6 px is reported but not a gate (see HARVEST_SPEC projection test).
A bright diff is a fail. Clouds must read as puffy cumulus, not flat fog.

| module | t | SSIM | MAE | chamfer | edgeIoU | capIoU | fog ref/copy | cloudSSIM | gate |
|---|---:|---:|---:|---:|---:|---:|---|---:|---|
| flow | 4.0 | 0.846 | 0.060 | 11.47px | 0.306 | 0.945 | 70.7% / 68.2% | 0.899 | **FAIL** |
| flow | 6.8 | 0.811 | 0.079 | 17.69px | 0.216 | 0.938 | 58.2% / 55.2% | 0.978 | **FAIL** |
