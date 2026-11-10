# Stage A copy metric

Gate: SSIM ≥ 0.80 AND MAE ≤ 0.08 AND coastline **median** chamfer ≤ max(8.64 px, NE-structural-floor median) AND p90 ≤ max(24, NE-structural-floor p90 + 6) AND caption IoU ≥ 0.80 AND (if ref clouds ≥ 20%) coverage within ±5 pp. The NE-structural-floor is the chamfer of the style-smoothed NE land mask vs the classified ref at the locked camera (see HARVEST_SPEC). Mean chamfer is reported but not gated (long tails from islands / leftover ink). Edge-IoU @ 6 px is reported but not a gate (see HARVEST_SPEC projection test).
A bright diff is a fail. Clouds must read as puffy cumulus, not flat fog.

| module | t | SSIM | MAE | med | p90 | p90 lim | floor p90 | mean | edgeIoU | capIoU | fog ref/copy | cloudSSIM | gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---:|---|
| flow | 4.0 | 0.896 | 0.042 | 5.70px | 21.18px | 27.12px | 21.12px | 8.90px | 0.318 | 0.945 | 70.7% / 66.8% | 0.959 | **PASS** |
| flow | 6.8 | 0.867 | 0.052 | 9.04px | 32.14px | 39.62px | 33.62px | 13.40px | 0.244 | 0.938 | 58.2% / 54.1% | 0.981 | **PASS** |
