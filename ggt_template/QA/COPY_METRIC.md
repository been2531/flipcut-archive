# Stage A copy metric

Gate: SSIM ≥ 0.80 AND MAE ≤ 0.08 AND coastline **median** chamfer ≤ 0.8% of frame width (8.64 px) AND p90 ≤ 24 px AND caption IoU ≥ 0.80 AND (if ref clouds ≥ 20%) coverage within ±5 pp. Mean chamfer is reported but not gated (long tails from islands / leftover ink). Edge-IoU @ 6 px is reported but not a gate (see HARVEST_SPEC projection test).
A bright diff is a fail. Clouds must read as puffy cumulus, not flat fog.

| module | t | SSIM | MAE | med | p90 | mean | edgeIoU | capIoU | fog ref/copy | cloudSSIM | gate |
|---|---:|---:|---:|---:|---:|---:|---|---:|---|
| flow | 4.0 | 0.869 | 0.046 | 6.23px | 47.90px | 15.00px | 0.285 | 0.945 | 70.7% / 68.2% | 0.919 | **FAIL** |
| flow | 6.8 | 0.831 | 0.057 | 13.82px | 44.95px | 19.75px | 0.191 | 0.938 | 58.2% / 62.4% | 0.891 | **FAIL** |
