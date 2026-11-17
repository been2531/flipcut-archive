# Lean pipeline acceptance test (PR #3, 5bff173) - 2026-11-03 KST
Test tree: /workspace/lean_main (fresh clone of main, local branch lean_test; NOT pushed)
Episode: next6/eng_test/country/almost-touch-countdown-lean (copy of the 11/6 countdown, style=lean2d, lines locked, tts_speed 1.10)

## Stage timings (s)
tts 352.3 | maps 52.1 | assets 0 | build 0 | fastcheck 49.2 FAIL | factcheck 0.01 | thumb 48.6 | preflight 236.0 FAIL(34) | render 726.1 (EPJ=5, 18 chunks, 2097 fr) | mix 5.9 | qc 4.6 | package 0.07
Total ~1475 s = 24.6 min (> 20 min)

## Bugs for Cursor
1. REGRESSION: PR #3 was based on the 14:11 sync and drops the box's 11/03 afternoon fixes: fc_spec land-seam defaults (land_src=bmng, land_hz_m=1200), fc_mapfetch.ensure_deseam, mapr3 land_hz_m high-zoom tone match + _bmng cache invalidation, preflight [land-seam] gate, ggt_motion arc2, preflight lon unwrap + camera_limits, fc_spec flag:/rings pts, takes_nolock per-episode tts_speed. Also LESSONS.json(L057), pronunciations.json, assets/MAP_SOURCES.json are stale on main. => Re-apply on main (diff: lean_main commit 5cf3c26 vs e80aa29).
2. "locked": true in lines.json crashes the build: epkit.Timeline iterates every key -> tts/locked_c.wav FileNotFoundError. Same unfiltered read in fc_wordalign.merge_or_fallback, fc_factcheck._texts (also changes lines_sha), fc_post.meta. Use fc_lines.load_lines everywhere.
3. fc_layout.solve runs on every episode load (~47 s: 27 s in 29 fc_place.suggest calls + candidate search). Runs in each process (maps, thumb, fastcheck, preflight, render) -> fastcheck takes 49 s instead of <10 s (checks themselves take ~1 s). Cache by layout.json key / skip in fastcheck.
4. fc_layout.solve ignores time: each actor's box is the union over its life and is checked against every placed box regardless of time windows -> 10 BigNums 'unplaced', 11 labels shrunk; overlaps remain (BigNum #2 vs TORRES STRAIT 42.0-42.6 s, DENMARK vs ORESUND, AUSTRALIA vs PNG/TORRES, RUSSIA vs BERING). The fc_place refine pass then overrides offsets without re-checking. No SAFE/caption-zone fix either (SWEDEN y1=1222 > 1060).
5. LEAN2D_FX_OFF / spec "_lean2d_fx_off" is set but never consumed by any renderer -> lean2d still renders photoreal/3D actors; render 726 s at EPJ=5 for 70 s.
6. st_tts reads tts_speed from episode.json["episode"]["tts_speed"] only; takes hash doesn't include speed, so a speed change never re-voices existing takes. takes_nolock writes takes.json/words.json from 2 threads without a lock (lost updates) - patched locally with a lock.
7. Lessons gate false-fails in lean2d: 'L044 duplicate-marker, L045 ship-label-overlap, L047 text-occlusion, L050 zoom-fit, L054 heading-consistency, L055 text-occlusion' reported as nonexistent gates.
8. fastcheck overlap message doesn't name the actors ("overlap at t=42.00s between boxes").
9. fc_licence / code use ROOT-relative maps3 while other code hardcodes /workspace/next6 paths -> worktree/clone runs are not self-contained (63 files hardcode /workspace/next6).
10. Takes quality at speed 1.10, max 2 takes: L04 0.16, L06 0.29, L07 0.18 WER (> 0.15) shipped with only a WARN.
Visual (contact sheet): 43.7 s 'AUSTRALIA' with a stray 'AIT' fragment of TORRES STRAIT; 49.5 s 'MAINL' label cut off.
