# 11/6 countdown + seam/audit — status (updated as work proceeds, KST)
## 1. Land seams — DONE
- Cause: preclean v5 (2026-10-21 BMNG land fix) silently skipped: `_bmng.jpg` missing/mismatched after the commercial regen; z>9 not covered.
- Defaults now: maps3/deseam.py ensure_bmng (+ band_score); regen_commercial_runner post_deseam (bulk+extent); fc_mapfetch.regenerate_mosaic -> ensure_deseam;
  mapr3 z>9 low-freq land tone-match (land_hz_m=1200) + cache invalidation by bmng mtime; fc_spec grade defaults land_src=bmng, land_hz_m=1200.
- Scan: 141/141 maps have a matching BMNG ref (seam_scan_141.jsonl). raw band >=6 (fixed at render time): tibet7_hr 15.95, mideast6 9.88, bab8_c 9.56, bab10_c 6.91, slc12_hr 6.37, lhasa11_hr 6.25.
- After fix: tibet7_hr 0.55, mideast6 0.32, bab8_c 0.25, bab10_c 3.05 (clean ref chi8_hr 3.85).
- Before/after crops: tibet7_hr_before_after.jpg, bab10_c_before_after.jpg (this dir).
- QC gate: preflight [land-seam] (backup _bak/preflight.py.pre_deseam). Countdown episode: 15/15 layers pass, fix active.
- Lesson: PENDING (flipcut.py add-lesson)
## 2. Regression audit — see AUDIT.md
## 3. Countdown — see SCRIPT.md, STORYBOARD.md, EVIDENCE.md; proxy/preflight below
- Lesson: added (see geo_template/LESSONS.md, preflight:land-seam)
- TTS L03-L07 at speed 1.0 done (WER<=0.12); L01/L02/L08/L09 re-voicing (/tmp/fc_tts2.log)
- spec v0.2 generated (regional->zoom grammar; est 80.8 s); preflight run 2 started (/tmp/fc_build2.log)
- run 3 started (diom13_s2 built 58 s)
## Production time log (KST)
- 14:05 countdown task start · 14:14 first spot maps built · 14:53 script v2 + FACTCHECK · 15:00 TTS v2 done · 15:12 proxy preflight run 1 (87 FAIL)
- 15:30–15:50 script v3 + TTS speed 1.0 (re-voiced 9 lines) · 15:58 run 2 (42 FAIL) · 16:05 diom13_s2 plate (58 s) · 16:14 run 3 in progress
- Interruptions/steering: 14:32, 14:34, 14:43, 15:34, 16:00
- 16:20 run 4 started (run 3: 23 FAIL)
- run 5 started (run 4: 14 FAIL; TRIN label/arrow order fixed)
- 16:34 steering: tempo ~170 wpm -> tts_speed 1.15, re-voicing all (/tmp/fc_tts4.log)
- lines v4 (+21 words to fill flight time; Hamlet/Baltic/Asia-NA facts), re-voicing L03/L05/L07

## 17:30 KST update
- wpm gate: per the parent 17:16 (World Ji Ke 8.9M countdown @138 wpm; hits 138-155), [plan] is now warn-only <130 and FAILs only >230 (geo_template/preflight.py; backup _bak/preflight.py.pre_wpmwarn). No further re-voice.
- L07 re-voiced once (17:02) because its audio was the abandoned v4 take; L03/L05 v4b OK. Supertonic crashed at the L07 takes in run tts5 (OOM: python3 4.3 GB killed per dmesg).
- Preflight run 6: TOT 66.7 s, 171 wpm, 15 FAIL → label re-layout (below the fill window), #5 overlap, thumb ghost → run 7.
