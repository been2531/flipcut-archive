# korea-shelters: FlipCut Clean v1 pass (2026-10-21, 15:46 KST)
- Final: `korea-shelters.mp4` (33.13 s, 1080x1920, 30 fps, CRF 15, stereo AAC 256k). Episode script: `ep_clean.py`, build dir `build_clean/`.
- Before: `korea-shelters_p3_before_clean.mp4` (also `build_gt/korea-shelters_p3.mp4`). `ep_gt.py` is unchanged. TTS backup: `tts_p3_backup/`.
- Sheet: `build_clean/before_after_beats.jpg` (11 beats; columns geoevum | GGT | before | after).

## QC
| metric | before p3 | after | target |
|---|---|---|---|
| duration | 33.5 s | 33.13 s | 33–35 s |
| held-still frames (qc_clean, 10 fps) | 0.0% | **20.6%** | 12–25% |
| visual change events/s | 0.36 | 0.45 | ≤0.5 |
| sea hue | 212° | 200° | 188–198° (GGT 193°) |
| corner/centre lightness | 0.55 | 0.55 | ≥0.75 (not met; content-driven, see weaknesses) |
| loudness / true peak | −17.1 / −2.8 | **−17.2 LUFS / −2.6 dBTP** | −17 / ≤−1.8 |
| stereo side/mid | −53 dB (dual mono) | **−18.7 dB** | −16 to −22 |
| loop seam (first vs last frame) | 4.73 | 1.99 (qc_clean), 0.87 MAD (qc_gt) | low |
| sharpness median / min | — | 404 / 37 (soft: 24.3–27.3 s, street zoom) | ≥110 floor |
| narration | 12 separate lines, 0.90× | one continuous read, 0.97×, words/s 2.88 | 0.95–1.0× |
