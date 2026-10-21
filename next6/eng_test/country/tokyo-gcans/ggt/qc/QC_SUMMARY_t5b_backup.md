# Tokyo G-Cans t5b (final) — QC summary, 2026-10-22 KST
Final: country/tokyo-gcans/tokyo-gcans.mp4 (= ggt/tokyo-gcans.mp4). 1080x1920, 30 fps, 33.37 s, H.264 ~29 Mb/s, AAC.

| check | t5b | t4 | target / GGT |
|---|---|---|---|
| hard cuts (motion_qc) | **0** | 0 | 0 |
| longest pixel-static span | 0.07 s | 0.1 s | ≤2 s |
| camera still, measured with GGT tool (camprof+camstats) | **1.5 s** | 1.9 s | ≤1.6 s (GGT 0.93–1.63) |
| camera moving share (GGT tool) | 0.86 | 0.80 | GGT 0.81–0.92 |
| camera still, planned path (camqc) | 0.77 s; moving 0.919 | 0.93 s | |
| layer coverage gaps (camqc) | 0 frames | 0 | 0 |
| layout flags (qc_kit strict) | **0** | 0 | 0 |
| icon overlaps / placement / timing flags | 0 / 0 / 0 | 0/0/0 | 0 |
| word→icon onset | median −0.08 s, range −0.28…+0.20 | same | |d_on| ≤0.3 |
| icon on-screen share | **0.529** | 0.676 | 0.42–0.63 |
| icon groups per 10 s | 2, 3, 4, 0 | 5,3,4,0 | GGT 0–5 |
| max props on screen | 2 | 2 | ≤2–3 |
| loudness | −17.0 LUFS, −2.8 dBTP, LRA 3.3 | −17.1/−3.0 | −17 / ≤−1.8 |
| sharpness median / min (1 fps) | 19.39 / 4.70 (min = blurred zoom frame) | 17.22 / 5.41 | |
| loop seam (first vs last MAD) | **1.12** | 5.29 | ≪ frame-to-frame |
| map seams (streak_qc) | sea 0; land detector hits at 2.0–3.0 s (Kanto forest/plain boundary), 20.0/20.5 s (Edogawa levees during push-in), 27.5 s (levee) — all inspected at full res: natural edges, no tile seam. The vivid grade raises edge contrast, so the detector fires more | | 0 real seams |
| closest zoom / widest | 1.35 km / 1850 km | 1.85 / 480 | ≥1 km hold |
| caption x-height FWHM @360 proxy | **7.88 px** (1.23 %H), centre 71.5 %H | 5.76 | GGT 7.72–7.87, 71.2–71.4 % |
| map saturation (close views) | vivid grade (layers `*_v`) | 0.19 | GGT 0.34–0.67 |

Sheets: qc/contact_1s.jpg, qc/contact_0p5s_{0,1,2}.jpg, qc/cam_path.png, research1021/motion2/camplot_ours_tokyo_t5b.png. Preview: qc/tokyo-gcans_preview720.mp4.
Side-by-sides (research only, DO_NOT_UPLOAD): research1021/replica/cmp/tokyo_t5_{flag_vs_userref,edge_closeup,caption_size,sbs_sheet}_DO_NOT_UPLOAD.jpg, tokyo_sbs_0p5s_DO_NOT_UPLOAD.jpg, tokyo_sbs_halfspeed_DO_NOT_UPLOAD.mp4.

## Word ↔ icon timing (t5b_ggtqc.json)
| word | element | word t | on | d_on | off | beat end | in/out |
|---|---|---|---|---|---|---|---|
| L01:football | Prop:lib:soccer_ball | 1.09 | 1.01 | -0.08 | 1.78 | 1.98 | pop/shrink |
| L01:field? | Badge: | 1.39 | 1.31 | -0.08 | 1.78 | 1.98 | pop/shrink |
| L02:Just | FlagBadge: | 2.27 | 2.19 | -0.08 | 3.92 | 4.02 | pop/fly |
| L02:Tokyo, | Prop:lib:tokyo_tower | 2.79 | 2.71 | -0.08 | 3.26 | 3.51 | pop/shrink |
| L02:Tokyo, | Pill:TOKYO | 2.79 | 2.83 | +0.04 | 3.26 | 3.51 | pop/fade |
| L02:Kasukabe, | Pill:KASUKABE | 3.51 | 3.55 | +0.04 | 3.93 | 4.12 | pop/fade |
| L03:twenty-two | BigNum:<function cnt.<locals | 4.91 | 4.83 | -0.08 | 6.35 | 6.5 | slam/fade |
| L04:hundred | BigNum:<function cnt.<locals | 6.8 | 6.72 | -0.08 | 8.42 | 8.57 | slam/fade |
| L05:Fifty-nine | BigNum:<function cnt.<locals | 9.01 | 8.93 | -0.08 | 9.99 | 10.09 | slam/fade |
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
| L10:Four | Badge: | 21.51 | 21.31 | -0.20 | 22.4 | 22.65 | pop/shrink |
| L10:Four | Badge: | 21.51 | 21.43 | -0.08 | 22.4 | 22.65 | pop/shrink |
| L10:Four | Badge: | 21.51 | 21.55 | +0.04 | 22.4 | 22.65 | pop/shrink |
| L10:Four | Badge: | 21.51 | 21.67 | +0.16 | 22.4 | 22.65 | pop/shrink |
| L10:Edogawa | Pill:EDOGAWA | 22.65 | 22.57 | -0.08 | 23.45 | 23.5 | pop/fade |
| L11:two | BigNum:<function cnt.<locals | 23.59 | 23.51 | -0.08 | 25.18 | 25.28 | slam/fade |
| L11:cubic | Prop:lib:water_wave | 23.91 | 23.83 | -0.08 | 25.03 | 25.28 | pop/shrink |
| L12:school | Prop:lib:person_swimming | 25.48 | 25.4 | -0.08 | 27.14 | 27.24 | pop/fly |
| L12:every | Prop:lib:stopwatch | 26.24 | 26.16 | -0.08 | 27.14 | 27.24 | pop/fly |
| L13:play | Prop:lib:goal_net | 30.02 | 29.94 | -0.08 | 30.95 | 31.05 | pop/shrink |
| L13:football. | Prop:lib:soccer_ball | 30.24 | 30.16 | -0.08 | 30.95 | 31.05 | pop/shrink |
