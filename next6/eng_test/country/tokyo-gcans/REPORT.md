# Tokyo G-Cans — GGT-framework build (ggt t4), 2026-10-22 KST
**Status: doNotUpload=true, not in READY_v2.** Final: `tokyo-gcans.mp4` (33.37 s, 1080x1920, 23.6 Mb/s). Previous build kept as `tokyo-gcans_v2_gt_backup.mp4`.
Build: `ggt/ep_ggt.py` (geo_template gt/epkit/ggt_kit/ggt_kit2 + new `ggt_motion.py`), restart log `ggt/PROGRESS.md`, QC `ggt/qc/QC_SUMMARY.md`.

## What changed vs Korea ggt3
- GGT-measured motion (playbook §H) in `geo_template/ggt_motion.py`: pop 1.12@0.13 s settled 0.28 s, pop2 1.28, slam 1.7→1 in 0.5 s, grow/slide 0.5 s; eased exits (shrink/fly 0.35 s, fade 0.30 s, into 0.40 s); idle bob 2 px/2.6 s ±1°.
- Each icon/badge carries its narration word; entries lead the word by 0.08 s (GGT median lead), exits end on the beat.
- EaseCam: one continuous camera, Hermite progress in log-scale with continuous speeds, polynomial velocity bump on moves, radial motion blur on big zooms only; 0 cuts.
- Placement rules from GGT (playbook §I) enforced by `ggt/ggtqc.py`: ≤2 props, prop bbox bottom ≤0.655H (clear of 0.70H captions), centre box x 0.2–0.8 / y 0.15–0.55, badges y 0.10–0.65, no icon overlaps, size family 250–350 px props / 110–160 px badges.
- Seam-free close map: GSI z16 mosaic Poisson-reintegrated (`maps3/gsipois.py`) to the seamless gsi13k base; split gc16_lo/gc16_c (fixes the 11 GB OOM).
- Custom Hinomaru flag badge; waving Japan flag fitted to Honshu.

## QC (details in ggt/qc/QC_SUMMARY.md)
cuts 0 · longest static 0.1 s (pixel) / camera still 0.93 s analytic, 1.9 s measured with the GGT tool · layout flags 0 · icon overlaps 0 · timing flags 0 (d_on −0.08 median) · −17.1 LUFS / −3.0 dBTP · loop seam 5.29 (below frame-to-frame 7.89) · map seam: 0 real seams (2 detector hits reviewed: blur frame, levee edge) · closest 1.85 km.

## Self-review iterations (0.5 s sheets)
- t2: roads/dim faded in at t=0 → visible loop jump (fixed: overlays live −1…TOT+1); gear badges grey-on-white unreadable (blue disc); end drift and tunnel drift too slow by the GGT camera metric (longest still 5.4 s measured) → faster drifts. Two margin flags from the new drift resolved by reframing.
- t4: no awkward moments found in the 0.5 s sheets.

## Licences (exact)
- **Sentinel-2 imagery (kanto11, jp9 wide layers):** EOX `s2cloudless_3857` (2016) — "EOxCloudless https://cloudless.eox.at by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016) released under Creative Commons Attribution 4.0 International License" (EOX WMTS capabilities, saved `ggt/licence/eox_WMTSCapabilities_2026-10-21.xml`). 2017 layer also CC BY 4.0 (empty over this area). 2018+ layers are CC BY-NC-SA 4.0 → not used.
- **"The Curious Kitten" — Aaron Kenny:** YouTube Audio Library, `license_type: 1` = no attribution required (library dump record vid 54ce61d2935c1898, saved `ggt/licence/youtube_audio_library_dump_curious_kitten.json`). Licence covers use in YouTube videos; use outside YouTube not verified. Caveat: our mp3 came from a third-party re-upload — re-download from YouTube Studio → Audio Library before upload. A CC0 claim on tosound is not reliable and was not relied on. Credit line kept anyway.
- GSI aerial: 出典：国土地理院 (commercial use permitted with credit; processed). OSM roads: ODbL, © OpenStreetMap contributors. Natural Earth: public domain. NASA Blue Marble: public domain. Fluent Emoji 3D: MIT. map_pin/bunker: channel's earlier generated icon set (no new generation in this task).
- Facts: MLIT Kanto Regional Development Bureau, Edogawa River Office pages (in description).

## Remaining gaps
- Icon share 0.68 of seconds vs GGT 0.42–0.63 (slightly busy); last 10 s has 0 new groups by design (payoff drift).
- Measured camera still 1.9 s (end drift) vs GGT top 0.93–1.63 s; jerk spikes inside the two big 5-e-fold zooms.
- A few low-resolution (pixelated) GSI blocks near 139.82E 35.955N; not on screen in the held views.
- Close map is muted grey-brown vs GGT's saturated country-scale scenes (see sbs sheet).
- GGT beat timestamps in the side-by-sides are approximate matches.
