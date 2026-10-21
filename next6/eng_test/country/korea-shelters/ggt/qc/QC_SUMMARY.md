# Korea shelters — GGT build QC (2026-10-21, KST)
| check | result |
|---|---|
| Layout bbox QC, 10 fps (443 frames) | **0 flags**. 2 "margin (allowed)" spans at 3.55 s: the Japan/China labels slide out while the camera zooms (moving elements; the same rule as the replica). `qc/final_summary.md` |
| Text overlaps (text vs text, icons, lines, captions) | 0 |
| Minimum sizes | map labels ≥ 34 px glyph height (replica 38–46 px label boxes); props ≥ replica-derived widths (`REFS` in `ep_ggt.py`): 0 small. The tree icon is now 300 px (it was 0.82 of its reference at 12.65–12.85 s) |
| Safe margins | 0 resting violations |
| Streak QC (`streak_qc.py`, 2 fps, sea v; lower = cleaner) | new **median 0.212, 0 flagged**; clean v2 0.754 (flags at 0 s and 31 s); replica original 0.489 |
| Destreak before/after (same frames, preclean off vs on) | sea v 1.0 s 1.40→0.46 · 8.5 s 0.71→0.20 · 42.5 s 1.31→0.32 (`qc/destreak_korea_before_after.jpg`) |
| Loudness | **−17.1 LUFS integrated, −2.5 dBTP** (ffmpeg ebur128); mixer −17.0 / −2.9 |
| Music under voice | curious-kitten at 88.2 bpm (tempo 0.9665); −15 dB vs speech RMS plus −4 dB duck ≈ 19 dB under the voice |
| Loop seam | first vs last frame mean abs diff 1.38 (frame 0 vs frame 1: 2.37), so the cut is smoother than an ordinary frame step |
| Sharpness (Laplacian RMS, 1 fps, map area) | median 16.7 (clean v2 23.7). It is lower by design on the parchment beat (18–23 s), on the dimmed "not bunkers" beat, and on the smoothed sea. The OSM street close-up is vector, crisp at full res (crop checked at 34.5 s) |
| Format | 1080x1920, 30 fps, H.264 ~10.5 Mb/s, AAC 48 kHz stereo, 44.40 s, no end card |
