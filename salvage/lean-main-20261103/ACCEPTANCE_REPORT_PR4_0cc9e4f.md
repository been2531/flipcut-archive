# PR #4 acceptance re-run (cursor/lean-acceptance-fixes-4008 @ 0cc9e4f) - 2026-11-03 18:40-19:05 KST
Clone /workspace/lean_main, local branch pr4_test reset to 0cc9e4f (not pushed, nothing merged). FLIPCUT_ROOT=/workspace/lean_main/next6, FC_CACHE=/tmp/fc.
Previous local tweaks saved as _pr4_937825d_localtweaks.patch and NOT re-applied, except: fx.py + qc_gt.py sed to clone path (still hardcoded in PR).
venv-* symlinks in clone moved aside during the run (to test FLIPCUT_VENV_ROOT) and restored afterwards.
Test-env data links added: b1/data/geo.pkl (gitignored *.pkl) and 81 maps3 files (flags etc.) symlinked from box (read-only).
Episode qc/layout.json deleted once -> rebuilt with new solver hash. pronunciations.json = PR version (as shipped).
Note: another box job (gymform qc) was using ~3.5 cores during the run.

## Timings (s)
maps 66.6 (cold: mapr3 code changed) | fastcheck 2.4 (cache miss) / 2.7 (cache hit) | factcheck 0 | thumb 2.4 | preflight 160.7 FAIL(31) |
render 478.4 (EPJ=5, 18 chunks, render_s 472.3) | mix 5.4 | qc 4.3 | meta FAIL (playlistId) | package 2.7
Fresh TTS (9 lines, 2 takes + new 1.0x retry): 371.3
Total reused takes ~724 s = 12.1 min (incl. cold maps; ~11.0 min warm) ; fresh TTS ~1095 s = 18.3 min.
Gates had to be bypassed with --from factcheck / --from render / --only package: build stops at fastcheck FAIL, preflight FAIL, meta FAIL.

## Results
- Total time 15-20 min: PASS (fresh 18.3, reused 12.1) - but only with gates bypassed.
- fastcheck time: PASS 2.4-2.7 s. fastcheck result: FAIL 43 (28 BigNum-vs-BigNum, 15 safe-area). Previous: 1 fail.
- Render <=360 s: FAIL 478 s (prev 487, -2%). Prewarm + tile cull ~no effect.
- Preflight first run: FAIL 31 (prev 21). fastcheck FAIL 43.
- Flag-over-text 22-25 s: PASS-ish. 1 sample 22.2 s (18%, <0.3 s) -> WARN under new rule; new rule does FAIL Cutout over text 8% 55.0-55.8 s (Russia/USA).
- Date line vs labels: FAIL. Yellow line still runs through 'INTERNATIONAL DATE LINE' (62.0 s) and through 'ALMOST 1 DAY' (63.6/64.2 s). No gate catches it any more (prev fastcheck did).
- Camera: FAIL, worse. zoom 2.93/s @45.6 (>2.6), zoom snap 7.34/s^2 @12.3 (>7.0) unchanged; NEW pan 3.55 W/s @40.7 (>1.5), pan snap 10.28 @41.4 (>4.0); widest_km 2861 -> 1173 (no cross-region zoom-out any more; ballistic fails demoted to WARN in lean2d: L03->L04..L06->L07 w_max ~1100-1200 km); NEW 4 plate-edge frames (bering10_hr 7.47 s, ore8_c 39.9-39.97 s); NEW empty beat 0.70 s ending 40.80.
- Layout cache: key now includes solver hash (PASS). Min on-screen on cache hit PASS (DJIBOUTI 0.19 -> 1.0 s). BUT cache restore keyed by (type, txt) collides for duplicate texts -> BLOCKER (see bug 1). Fresh solve and cache hit diverge (bug 2).
- venv / hardcoded paths: venv PASS (ran with clone venv symlinks removed). Hardcoded paths: PARTIAL (see bug 6).
- Pronunciations: FAIL - PR pronunciations.json still stale (78 entries vs box 86); 8 'not STT-tested' fails.
- WER (fresh): L03 0.14 PASS (via 1.0x retry), L04 0.08 PASS (via 1.0x retry), L06 0.29 FAIL, L07 0.18 FAIL. L01/L02/L08/L09 0.00, L05 0.13.
- Legacy take migration: FAIL - flipcut st_tts still WARNs 'text changed' for all 9 old takes (migration only in takes_nolock, never reached when wavs exist).
- Land de-seam: PASS (fix_active true on all 16 layers, no land-seam fail, no diagonal stripes on sheet).
- Box-free labels (label_style lean_map default): PASS (visual: no plates).
- tts_speed 1.10: PASS (episode.json top-level + episode 1.1; tts runs at 1.1) - but 1.0x retry takes are recorded as speed 1.1 (bug 9).

## Bugs for Cursor (0cc9e4f)
1 BLOCKER fc_layout.apply_cached keys entries by (type, txt): duplicate texts collide. BigNum '3.8 KM' (L01 0-6.7 s) gets L07's 57.44-59.29 timing and BigNum '4 KM' (L05 33.8-40.8) gets L06's 47.27-52.47 -> the opening hook number and the Oresund '4 KM' vanish, and two identical BigNums stack (fastcheck 28 fails, preflight 'enters +57.44 s', 'lingers 52.6 s'). Key by actor index / beat+word anchor, or store a list per key in order.
2 fresh solve drops all 10 flag Cutouts (layout.dropped = 10x Cutout, t1=t0) and leaves VENEZUELA, TRINIDAD, DENMARK, SWEDEN, PAPUA NEW GUINEA 'unplaced' at off (0,0) -> they end up at y1 1212-1238 (outside SAFE, subtitle zone >1060, caption-zone fails). New GFX obstacles (spline halo margin glow_w+halo+24) are too big. Dropped actors aren't written to layout.json so cache-hit renders them anyway -> first run and later runs differ. Never drop flag cutouts; shrink obstacle margins; persist drops.
3 DateLineFX line still crosses 'INTERNATIONAL DATE LINE' label and 'ALMOST 1 DAY' BigNum (62-64.6 s); fastcheck no longer reports it. Move label/BigNum off the line x or break the line behind text, and keep a gate.
4 Camera regression: 'camera motion limits after cam bind' removed the cross-region zoom-out (widest 2861 -> 1173 km), giving pan 3.55 W/s @40.7 and pan snap 10.28 @41.4 (Oresund->Torres 13,263 km at ~1,100 km width), plate edges at 7.47 s and 39.9 s, empty beat 0.7 s @40.8. zoom 2.93/s @45.6 and snap 7.34 @12.3 unchanged. Don't demote ballistic to WARN in lean2d; keep zoom-out >=2700 km and fix the two zoom spikes.
5 Render 478 s at EPJ=5 (target 360). prewarm_layer_cache + tile cull didn't move it (487 -> 478). Profile per frame (map layers vs actors vs encode) before more changes.
6 Still hardcoded /workspace/next6 in the pipeline path: remake/geo3d/fx.py:3 (sys.path b1v3), geo_template/qc_gt.py (6,9,10,14,29), fc_bgm.py BGM_DIR, fc_actors.py:783 (world4_bmng.jpg), flipcut.py:355 (new-episode ep_ggt shim), fc_spec docstring, mapr3 except-fallback. Clone also needs data not in git: b1/data/geo.pkl (*.pkl gitignored) and 81 maps3 files incl. flags/*.png - document in RESTORE.md or fetch from Releases.
7 pronunciations.json in PR is stale main version (78 entries; box has 86) -> 8 'not STT-tested' preflight fails (Djibouti, Venezuela, Trinidad, Denmark, Sweden, Australia, Papua New Guinea, America). Take the box file; recheck LESSONS.json / MAP_SOURCES.json too.
8 Legacy take-hash migration lives only in takes_nolock; flipcut.st_tts computes the new hash and WARNs drift for all 9 existing takes without migrating. Move migration into st_tts (or fc_lines) so old takes are re-hashed on read.
9 1.0x WER retry: takes.json records speed 1.1 for the 1.0x take (L03, L04 take 2) -> wrong metadata, mixed-speed VO in one episode without notice. Record actual speed and log it in the stage note. L06 0.29 ('Taurus Strait') and L07 0.18 still ship with WARN: add respellings (Torres -> 'Tor-ess', Saibai) or more takes.
10 Meta: --release now FAILs localizations/firstComment/playlistId (OK), but the meta stage FAILs on missing playlistId and blocks package even in non-release builds; fc_post defaults didn't fill playlistId.
11 '400 YEARS OF SHIP TOLLS' label: clipped at right edge at 36.0 s and lingers into the fast pan at 40.7 s ('SHIP TOLLS' over open desert). DJIBOUTI/TRINIDAD 'lingers 0.81/0.51 s after its beat' now FAIL because min-life extension ignores beat end.
Verified OK: land-seam gate (16 layers fix_active, no fail), lean_map box-free labels, tts_speed 1.1, layout key includes solver hash, min on-screen after cache hit, fastcheck <3 s, FLIPCUT_VENV_ROOT, FC_CACHE via fc_paths.

## Visual (contact sheet _contact12_0cc9e4f.jpg + detail frames)
No 3.8 KM at 0-6 s, no 4 KM at 33-40 s (bug 1). Date line through label text (bug 3). Venezuela flag cutout large but not over label at 22.6 s. 40.7 s mid-pan blur with stray 'SHIP TOLLS'. No diagonal seam stripes. Labels have no plates.

## Merge recommendation: DO NOT MERGE 0cc9e4f. Bugs 1-4 are regressions vs 937825d (missing hook numbers, dropped flags/unplaced labels, worse camera). Fix 1-4 + 7-8 first, then re-run.
Files: mp4 next6/eng_test/country/almost-touch-countdown-lean/almost-touch-countdown-lean.mp4 ; sheet .../almost-touch-countdown-lean_contact12_0cc9e4f.jpg ; logs pr4c_run1.log pr4c_fc2.log pr4c_run2.log pr4c_render.log pr4c_tts.log
