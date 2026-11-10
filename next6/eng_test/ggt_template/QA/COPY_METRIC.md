# Stage A copy metric

Gate: SSIM ≥ 0.80 AND MAE ≤ 0.08 AND coastline **median** chamfer ≤ max(8.64 px, NE-structural-floor median) AND p90 ≤ max(24, NE-structural-floor p90 + 6) AND caption IoU ≥ 0.80 AND (if ref clouds ≥ 20%) coverage within ±5 pp AND billow-band contrast (around the ref dominant puff scale) within ±20% of the ref AND billow-band spectrum energy (same band) within ±20% of the ref AND cloud-mask luminance histogram correlation ≥ 0.85 AND darkest 2% of the cloud region no darker than the ref darkest 2% minus 10 L* AND 99th-percentile gradient in the cloud region ≤ 1.3× the ref AND over every 12% of W of hole-contour arc length the tangent turns ≥ 8° AND no hole-contour corner is sharper than 120° interior AND hole-edge 10–90% luminance ramp along normals within ±25% of the ref AND min hole-contour radius of curvature ≥ 6% of W AND cloud alpha is C1-smooth (99.9th-percentile |∇alpha| over the frame ≤ 1.5× the mean |∇alpha| inside the ramp band, and no closed iso-line of alpha outside the ramp band). Clouds are a vendored video/photo plate (no procedural cells, Voronoi or noise). Street-level (hd ≤ 0.20°, legal S2+OSM vs an Esri-looking ref): SSIM ≥ street-floor SSIM − 0.02 instead of the absolute 0.80, and MAE is not gated. The street floor is the same camera rendered with our legal stack (Sentinel-2 cloudless + OSM). Registration still uses the coast limits. Every chrome element (dates, rings, medallions, corridor, labels) must be present with matched position/size (IoU ≥ 0.8). Legal sources stay mandatory; Esri tiles stay forbidden. By-eye review is required. The NE-structural-floor is the chamfer of the style-smoothed NE land mask vs the classified ref at the locked camera (see HARVEST_SPEC). Mean chamfer is reported but not gated (long tails from islands / leftover ink). Edge-IoU @ 6 px is reported but not a gate (see HARVEST_SPEC projection test).
A bright diff is a fail. Clouds must read as puffy cumulus, not flat fog.

| module | t | SSIM | MAE | med | p90 | p90 lim | floor p90 | mean | edgeIoU | capIoU | fog ref/copy | cloudSSIM | cCon ref/copy | spec ref/copy | hist | darkP2 ref/copy | gradP99 ref/copy | scale | turn | gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---:|---|---:|---|---:|---|---:|---|---:|---|
| network | 4.0 | 0.522 | 0.236 | 48.23px | 135.50px |  |  | 60.65px | 0.146 | 0.710 |  |  |  |  |  |  |  |  |  | **FAIL** |
| network | 6.8 | 0.587 | 0.193 | 62.49px | 176.92px |  |  | 79.80px | 0.082 | 0.000 |  |  |  |  |  |  |  |  |  | **FAIL** |
| flow | 4.0 | 0.862 | 0.060 | 7.66px | 39.21px |  |  | 16.47px | 0.277 | 0.945 | 70.7% / 69.0% | 0.947 | 3.66/4.00 | 0.34/0.25 | 0.996 | 24.1/25.1 | 3.61/2.70 | 193px | ok 16.6deg/147int ramp 102/90px R 110px ok aSm ok 0.0111/0.0078 | **FAIL** |
| flow | 6.8 | 0.822 | 0.067 | 8.39px | 29.51px |  |  | 12.58px | 0.261 | 0.938 | 58.2% / 55.9% | 0.951 | 5.48/4.85 | 0.18/0.25 | 0.968 | 24.1/26.4 | 2.50/3.35 | 269px | ok 21.3deg/145int ramp 84/100px R 105px ok aSm ok 0.0111/0.0078 | **FAIL** |
| heatmap | 4.0 | 0.667 | 0.095 | 17.36px | 260.73px |  |  | 66.61px | 0.132 | 0.000 |  |  |  |  |  |  |  |  |  | **FAIL** |
| heatmap | 6.8 | 0.066 (fl 0.066) | 0.250 | 3.00px | 11.54px |  |  | 4.65px | 0.569 | 1.000 |  |  |  |  |  |  |  |  |  | **PASS** |
| timeline | 4.0 | 0.532 | 0.154 | 8.46px | 43.30px |  |  | 16.21px | 0.279 | 0.678 |  |  |  |  |  |  |  |  |  | **FAIL** |
| timeline | 6.8 | 0.360 | 0.213 | 7.53px | 41.62px |  |  | 16.39px | 0.291 | 0.171 |  |  |  |  |  |  |  |  |  | **FAIL** |
| timeline | 9.2 | 0.360 | 0.213 | 7.53px | 41.62px |  |  | 16.39px | 0.291 | 0.171 |  |  |  |  |  |  |  |  |  | **FAIL** |
| boundary | 4.0 | 0.609 | 0.173 | 9.00px | 74.72px |  |  | 25.75px | 0.279 | 0.000 |  |  |  |  |  |  |  |  |  | **FAIL** |
| boundary | 6.8 | 0.608 | 0.173 | 9.00px | 74.72px |  |  | 25.74px | 0.279 | 0.000 |  |  |  |  |  |  |  |  |  | **FAIL** |
| label | 4.0 | 0.066 (fl 0.066) | 0.251 | 3.08px | 12.02px |  |  | 4.80px | 0.561 | 1.000 |  |  |  |  |  |  |  |  |  | **PASS** |
| label | 6.8 | 0.601 | 0.134 | 8.00px | 52.86px |  |  | 19.27px | 0.319 | 0.823 |  |  |  |  |  |  |  |  |  | **FAIL** |
| camera | 4.0 | 0.684 | 0.130 | 20.73px | 124.25px |  |  | 44.26px | 0.149 | 0.000 |  |  |  |  |  |  |  |  |  | **FAIL** |
| camera | 9.2 | 0.068 (fl 0.069) | 0.252 | 3.00px | 12.08px |  |  | 4.85px | 0.565 | 1.000 |  |  |  |  |  |  |  |  |  | **PASS** |
| story | 4.0 | 0.066 (fl 0.067) | 0.237 | 2.50px | 9.80px |  |  | 4.02px | 0.618 | 1.000 |  |  |  |  |  |  |  |  |  | **PASS** |
| story | 6.8 | 0.608 | 0.173 | 9.00px | 74.72px |  |  | 25.74px | 0.279 | 0.000 |  |  |  |  |  |  |  |  |  | **FAIL** |
