# Stage A copy metric

Gate: SSIM ≥ 0.80 AND MAE ≤ 0.08 AND coastline chamfer ≤ 0.8% of frame width (8.64 px) AND caption IoU ≥ 0.80 AND (if ref clouds ≥ 20%) coverage within ±5 pp. Edge-IoU @ 6 px is reported but not a gate (see HARVEST_SPEC projection test).
A bright diff is a fail. Clouds must read as puffy cumulus, not flat fog.

| module | t | SSIM | MAE | chamfer | edgeIoU | capIoU | fog ref/copy | cloudSSIM | gate |
|---|---:|---:|---:|---:|---:|---:|---|---:|---|
| flow | 4.0 | 0.894 | 0.048 | 13.35px | 0.299 | 0.945 | 70.7% / 72.9% | 0.951 | **FAIL** |
| flow | 6.8 | 0.873 | 0.052 | 20.67px | 0.183 | 0.938 | 58.2% / 62.3% | 0.977 | **FAIL** |
