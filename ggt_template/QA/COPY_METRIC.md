# Stage A copy metric

Gate: SSIM ≥ 0.80 AND MAE ≤ 0.08 AND coastline chamfer ≤ 0.8% of frame width (8.64 px) AND caption IoU ≥ 0.80 AND (if ref clouds ≥ 20%) coverage within ±5 pp. Edge-IoU @ 6 px is reported but not a gate (see HARVEST_SPEC projection test).
A bright diff is a fail. Clouds must read as puffy cumulus, not flat fog.

| module | t | SSIM | MAE | chamfer | edgeIoU | capIoU | fog ref/copy | cloudSSIM | gate |
|---|---:|---:|---:|---:|---:|---:|---|---:|---|
| flow | 4.0 | 0.898 | 0.044 | 13.14px | 0.308 | 0.718 | 70.7% / 71.3% | 0.954 | **FAIL** |
| flow | 6.8 | 0.874 | 0.052 | 21.74px | 0.190 | 0.927 | 58.2% / 56.2% | 0.981 | **FAIL** |
