# Tokyo G-Cans (ggt t4 = final) — QC summary, 2026-10-22 KST
Final: country/tokyo-gcans/tokyo-gcans.mp4 (= ggt/tokyo-gcans.mp4). 1080x1920, 30 fps, 33.37 s, H.264 23.6 Mb/s, AAC.

| check | result | target / GGT |
|---|---|---|
| hard cuts (motion_qc) | 0 | 0 |
| longest static span (pixel) | 0.1 s | ≤ 2 s |
| camera, analytic (camqc) | longest still 0.93 s, moving 0.897, max zoom 5.86/s, acc p95 7.33 | GGT still 0.93–1.63 s, moving 0.61–0.92 |
| camera, measured with GGT tool (camprof+camstats) | moving 0.796, longest still 1.9 s, zoom p95 1.27/s, acc p95 7.0, seg dur med 2.83 s | GGT ulmK 0.918/0.93 s/2.36/6.2/2.37 s; yCNSI 0.813/1.63 s/1.02/3.0/1.4 s |
| jerk spikes (analytic, >30/s³) | only inside the two 5-e-fold zooms (1.3–2.2 s, 3.4–4.3 s) | GGT big zooms show the same |
| layout flags (qc_kit strict) | 0 | 0 |
| icon–icon overlaps / placement flags | 0 / 0 | 0 |
| word timing flags (|d_on|>0.3, lingers, flashes) | 0; d_on median −0.08 s, range −0.28…+0.20 | ≤0.3 s |
| max props / icons on screen | 2 / 6 (6 = shaft badge row) | ≤2–3 props |
| share of seconds with an icon | 0.676 | GGT 0.42–0.63 (slightly above) |
| icon groups per 10 s | 5, 3, 4, 0 (12) | GGT 0–5 |
| loudness | −17.1 LUFS, −3.0 dBTP, LRA 3.3 | −17 / ≤ −1.8 |
| sharpness (Laplacian RMS, 1 fps) | median 17.22, min 5.41 (min = zoom-blur frame) | |
| loop seam (first vs last frame MAD) | 5.29 (< normal frame-to-frame 7.89) | fixed (was 7.13 vs 4.99 in t2) |
| map seams (streak_qc) | sea flags 0; land step max 6.74 at 13.5 s (radial zoom blur frame) and 4.85 at 15.5 s (straight Edogawa levee edge) — both inspected, no visible seam | |
| closest zoom width | 1.85 km (hold ≥ 1 km) ; widest 480 km | |

Sheets: qc/contact_1s.jpg, qc/contact_0p5s_{0,1,2}.jpg, camera plot qc/cam_path.png + research1021/motion2/camplot_ours_tokyo_t4.png.
Preview: qc/tokyo-gcans_preview720.mp4 (12.7 MB).
Side-by-sides (research only): research1021/replica/cmp/tokyo_sbs_*_DO_NOT_UPLOAD.*

## Word ↔ icon timing (final_ggtqc.json)
| word | element | word t | on | d_on | off | beat end | in/out |
|---|---|---|---|---|---|---|---|
| L01:football | Prop:lib:soccer_ball | 1.09 | 1.01 | -0.08 | 1.78 | 1.98 | pop/shrink |
| L01:field? | Badge: | 1.39 | 1.31 | -0.08 | 1.78 | 1.98 | pop/shrink |
| L02:Just | FlagBadge: | 2.27 | 2.19 | -0.08 | 3.92 | 4.02 | pop/fly |
| L02:Tokyo, | Pill:TOKYO | 2.79 | 2.71 | -0.08 | 3.05 | 3.51 | pop/fade |
| L02:Kasukabe, | Prop:hw:map_pin | 3.51 | 3.43 | -0.08 | 3.93 | 4.12 | pop/shrink |
| L02:Kasukabe, | Pill:KASUKABE | 3.51 | 3.55 | +0.04 | 3.93 | 4.12 | pop/fade |
| L03:concrete | Prop:hw:bunker | 4.33 | 4.25 | -0.08 | 6.3 | 6.5 | pop/shrink |
| L03:twenty-two | BigNum:<function cnt.<locals | 4.91 | 4.83 | -0.08 | 6.35 | 6.5 | slam/fade |
| L04:hundred | BigNum:<function cnt.<locals | 6.8 | 6.72 | -0.08 | 8.42 | 8.57 | slam/fade |
| L05:Fifty-nine | BigNum:<function cnt.<locals | 9.01 | 8.93 | -0.08 | 9.99 | 10.09 | slam/fade |
| L05:pillars, | Prop:lib:classical_building | 9.35 | 9.27 | -0.08 | 10.04 | 10.09 | pop/shrink |
| L05:five | BigNum:<function cnt.<locals | 10.25 | 10.17 | -0.08 | 11.37 | 11.47 | slam/fade |
| L05:floating | Prop:lib:up_arrow | 11.87 | 11.79 | -0.08 | 12.58 | 12.63 | pop/shrink |
| L05:up. | NoSign: | 12.21 | 12.13 | -0.08 | 12.58 | 12.63 | pop2/shrink |
| L07:fifty | BigNum:<function cnt.<locals | 14.85 | 14.77 | -0.08 | 16.1 | 16.25 | slam/fade |
| L08:overflow, | Prop:lib:cloud_with_rain | 17.01 | 16.93 | -0.08 | 18.29 | 18.39 | grow/shrink |
| L08:drops | Badge: | 17.83 | 17.55 | -0.28 | 18.93 | 19.63 | pop/shrink |
| L08:drops | Badge: | 17.83 | 17.67 | -0.16 | 18.98 | 19.63 | pop/shrink |
| L08:drops | Badge: | 17.83 | 17.79 | -0.04 | 19.03 | 19.63 | pop/shrink |
| L08:drops | Badge: | 17.83 | 17.91 | +0.08 | 19.08 | 19.63 | pop/shrink |
| L08:drops | Badge: | 17.83 | 18.03 | +0.20 | 19.13 | 19.63 | pop/shrink |
| L10:Four | Badge: | 21.51 | 21.31 | -0.20 | 23.35 | 23.5 | pop/shrink |
| L10:Four | Badge: | 21.51 | 21.43 | -0.08 | 23.35 | 23.5 | pop/shrink |
| L10:Four | Badge: | 21.51 | 21.55 | +0.04 | 23.35 | 23.5 | pop/shrink |
| L10:Four | Badge: | 21.51 | 21.67 | +0.16 | 23.35 | 23.5 | pop/shrink |
| L10:Edogawa | Pill:EDOGAWA | 22.65 | 22.57 | -0.08 | 23.45 | 23.5 | pop/fade |
| L11:two | BigNum:<function cnt.<locals | 23.59 | 23.51 | -0.08 | 25.18 | 25.28 | slam/fade |
| L11:cubic | Prop:lib:water_wave | 23.91 | 23.83 | -0.08 | 25.03 | 25.28 | pop/shrink |
| L12:school | Prop:lib:person_swimming | 25.48 | 25.4 | -0.08 | 27.14 | 27.24 | pop/fly |
| L12:every | Prop:lib:stopwatch | 26.24 | 26.16 | -0.08 | 27.14 | 27.24 | pop/fly |
| L13:People | Badge: | 29.66 | 29.58 | -0.08 | 30.85 | 31.05 | pop/shrink |
| L13:football. | Prop:lib:soccer_ball | 30.24 | 30.16 | -0.08 | 31.5 | 31.65 | pop/shrink |
