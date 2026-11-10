# Stage A copy metric

Gate: SSIM ≥ 0.80 AND MAE ≤ 0.08 AND coastline **median** chamfer ≤ max(8.64 px, NE-structural-floor median) AND p90 ≤ max(24, NE-structural-floor p90 + 6) AND caption IoU ≥ 0.80 AND (if ref clouds ≥ 20%) coverage within ±5 pp AND cloud-region local-contrast (high-pass std) within ±15% of the ref. The NE-structural-floor is the chamfer of the style-smoothed NE land mask vs the classified ref at the locked camera (see HARVEST_SPEC). Mean chamfer is reported but not gated (long tails from islands / leftover ink). Edge-IoU @ 6 px is reported but not a gate (see HARVEST_SPEC projection test).
A bright diff is a fail. Clouds must read as puffy cumulus, not flat fog.

| module | t | SSIM | MAE | med | p90 | p90 lim | floor p90 | mean | edgeIoU | capIoU | fog ref/copy | cloudSSIM | cCon ref/copy | gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---:|---|---:|---|
| flow | 4.0 | 0.851 | 0.063 | 5.70px | 21.11px | 27.12px | 21.12px | 9.05px | 0.310 | 0.945 | 70.7% / 67.1% | 0.910 | 6.07/5.68 | **PASS** |
| flow | 6.8 | 0.829 | 0.063 | 9.45px | 33.92px | 39.62px | 33.62px | 13.95px | 0.237 | 0.938 | 58.2% / 58.6% | 0.869 | 5.27/5.56 | **PASS** |
