# Stage A copy metric

Each ref frame is decomposed as **normal mercator + ColorGrade + overlay layers + CloudVignette**.
The parchment/cloud look is not a separate basemap.

Sheet: `QA/<module>_copy_overlay.jpg` = ref | copy | 50/50 blend | abs-diff.

Pass bar: **SSIM (luminance) ≥ 0.50** and **MAE ≤ 0.16**.
Histogram correlation is reported but not the gate — drifting cloud texture moves histograms even when structure matches.

| Module | t | ref | SSIM | hist | MAE | result |
|---|---:|---|---:|---:|---:|---|
| flow | 4.0 | `ggt_brazil_cape_t25.jpg` | 0.795 | 0.593 | 0.095 | PASS |
| flow | 6.8 | `ggt_brazil_cape_t30.jpg` | 0.766 | 0.495 | 0.131 | PASS |
| **flow overall** | | | | | | PASS |
| network | 4.0 | `ggt_6yqQ_corridor_t5.jpg` | 0.510 | 0.448 | 0.228 | FAIL |
| network | 6.8 | `ggt_6yqQ_corridor_t12.jpg` | 0.432 | 0.376 | 0.340 | FAIL |
| **network overall** | | | | | | FAIL |
| heatmap | 4.0 | `f_0025.jpg` | 0.373 | -0.064 | 0.174 | FAIL |
| heatmap | 6.8 | `f_0055.jpg` | 0.110 | 0.234 | 0.326 | FAIL |
| **heatmap overall** | | | | | | FAIL |
| timeline | 4.0 | `ref3_year_t5.5.jpg` | 0.495 | 0.245 | 0.220 | FAIL |
| timeline | 6.8 | `ref3_year_t8.jpg` | 0.329 | 0.244 | 0.270 | FAIL |
| **timeline overall** | | | | | | FAIL |
| boundary | 4.0 | `f_0169.jpg` | 0.379 | 0.201 | 0.283 | FAIL |
| boundary | 6.8 | `f_0169.jpg` | 0.373 | 0.185 | 0.288 | FAIL |
| **boundary overall** | | | | | | FAIL |
| label | 4.0 | `f_0055.jpg` | 0.144 | 0.369 | 0.248 | FAIL |
| label | 6.8 | `f_0121.jpg` | 0.523 | 0.034 | 0.196 | FAIL |
| **label overall** | | | | | | FAIL |
| camera | 4.0 | `ref4_dive_t1.0.jpg` | 0.687 | 0.588 | 0.142 | PASS |
| camera | 9.2 | `ref4_dive_t8.50.jpg` | 0.161 | 0.350 | 0.247 | FAIL |
| **camera overall** | | | | | | FAIL |

Notes:
- Flow both timestamps pass (Brazil parchment = `ColorGrade(brazil_warm)` + `CloudVignette(brazil_edge)` on the normal map, Old-World then Americas framing).
- Camera t=4.0 (Japan red fill) passes. Camera t=9.2 is framed on Nagasaki (129.7E, 32.7N) but SSIM stays low because we cannot copy Esri street-level tiles (`NO_ESRI_TILES`); our Sentinel-2 mercator has no building grain.
- Remaining modules have the same layer API applied; cameras and overlay contents still need iteration before a 9.
