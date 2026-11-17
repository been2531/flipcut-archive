# Longest flight vs shortest hop

`FRAME_MATCH` scores every pair at 64×114 (land/sea IoU and edge correlation). Map pairs are required to clear 0.70. `ggt.py frame-solve` searched Web Mercator center, zoom, and `xs` (coarse grid, then Nelder-Mead) and wrote the best camera into each map beat. `qc_stage` passes, including OCCLUSION. `FRAME_MATCH` does not.

Measured full-frame IoU after that search:

| Ref | Beat | IoU | What the search found |
|---|---|---|---|
| 6 s | f01_europe | 0.29 | Best Mercator window IoU 0.32 (lon 8.61, lat 16.40, hd 230, xs 1.73). |
| 8 s | f02_pins | 0.37 | Best window IoU 0.38 (lon 61.61, lat 12.07, hd 249, xs 1.70). |
| 11 s | f03_count | 0.22 | Same window as 8 s. The mileage labels pull the frame below the plate score. |
| 38.5 s | f04_names | 0.65 | Best plate IoU 0.68 (lon -3.02, lat 59.02, hd 2.50, xs 0.95). |
| 45 s | f05_caliper | 0.64 | Best plate IoU 0.70 on the nose (lon -2.95, lat 59.34, hd 0.14). The rendered frame, with the caliper, is 0.64. |
| 56 s | f06_ban | 0.48 | Best plate IoU 0.54. The prohibition sign covers coast the reference mask drops (it is red) and the bridge drawing changes the inlet. |
| 70 s | f07_hop | 0.26 | Reference land is 11% of the frame. The best plate overlap is 0.29 (lon -2.57, lat 59.43, hd 0.50, xs 0.90). Edge correlation of that fit is 0.12. |

Why 6/8/11 stay under 0.60: the reference land is a globe limb. Greenland is enlarged in the top corner and Antarctica is a curved cap across the bottom. A Web Mercator plate of the same window, and a globe render of the same mask, both top out near 0.35–0.38. Shifting the solved mask by up to 12 pixels does not get past 0.40, so the miss is the coastline shape, not the center. The beats are Mercator, as requested.

Why 70 s stays under 0.60: the reference is a dark stylized map. The dashed arc and the flat sea do not share a coastline with the satellite plate, so mask IoU and edge correlation both stay low. The camera is the best island overlap the search found.
