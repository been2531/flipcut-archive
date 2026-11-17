# PR #4 acceptance re-run (cursor/lean-acceptance-fixes-4008 @ 463f905) - 2026-11-03 19:37-19:53 KST
Local test branch box/lean-acceptance-1103-463f905 (not pushed, nothing merged, no sync, no upload).
FLIPCUT_ROOT=/workspace/lean_main/next6, FC_CACHE=/tmp/fc, FC_RENDER_PROFILE=1, nice -n 19, EPJ=3, same as e90e0cc.
The e90e0cc local Cutout.off patch was dropped. It is fixed upstream: the solve no longer crashes, and solve errors are now hard errors.
qc/layout.json was deleted once. Reused TTS takes; spec/tts/maps were cached.
The midterm job and a gymform qc job were running at the same time.

## AS-SHIPPED BLOCKER (new)
FC_RENDER_PROFILE=1 crashed the render at fc_render.py:206 with `NameError: name 'skia' is not defined`. The profile block imports `skia as _skia` but then calls `skia.Surface`.
I applied a one-line LOCAL fix (`_skia.Surface`), saved as _pr4_463f905_localfix_profile_skia.patch. The crash happened before any chunk was rendered, so the result is still one real render.

## Timings (s)
- Pipeline steps:
  - build→fastcheck: 33.6 (fastcheck 2.71)
  - factcheck: 0
  - thumb: 2.5
  - preflight: 160.2 FAIL(22)
  - render crash: 5.5
  - render: 715.7 (render_s 696.3, EPJ=3, 18 chunks)
  - mix: 5.2
  - qc: 4.4
  - meta: kept
  - package: 0.2
  - cleanup: freed 116 MB
  - sync: skipped
- Total pipeline time is 927.8 s = 15.5 min. Wall clock was about 16.0 min (19:37:15-19:53:16).
- Previous runs: e90e0cc 20.2 min (preflight 337 s on a contended box), 0cc9e4f 12.1 min (EPJ=5).
- Profile (12 frames across the timeline):
  - map_base 0.318 s
  - actors_draw 0.525 s
  - full_frame 11.431 s (0.95 s/frame)
  - encode_sample 1.187 s (a 3-frame chunk)
  - by_actor_type: GapFX 0.334 (64% of actor time), DayLightSplitFX 0.067, Cutout 0.066, CountryLabel 0.030, CalendarFlipFX 0.018, BigNum 0.006, PayoffRoutesFX 0.002, FlagCardFX 0.001
  - KEY FINDING: map base plus all actors add up to only 0.84 of the 11.43 s (7%). About 10.6 s (93%) of ep.frame time happens outside draw_base and actor.draw. Likely candidates are per-frame map-layer zoom blending or tile compositing (draw_base in the profile is not the same path), grade, sea_match, clouds/blur post, caption/subtitle raster, or skia→numpy readback. That cost is what keeps the render at about 700 s.

## Results
1. Layout solve, Cutout.off fixed upstream: PASS. layout.json is written. But it has dropped=[DateLineFX] (see 6).
2. Hook BigNum 3.8 KM (2.0 s) and 4 KM (36/38.5/49 s): PASS.
3. Flags present: PASS. All 10 are kept, and the RU/US cutouts now last 1.0 s (54.88-55.88). Text-occlusion still FAILs at 55.0-55.8 s (US flag under the USA label, 8%).
4. No unplaced labels: FAIL. VENEZUELA, TRINIDAD, DENMARK, SWEDEN and PAPUA NEW GUINEA are not warn=unplaced any more, but their off is still (0,0).
   - y1 is 1212-1228 px, below the 1060 subtitle line.
   - That gives 15 fastcheck safe-area fails, plus safe-area-clip, subtitle-safe and caption-occlusion x3 in preflight.
   - The "force-clamp" only shrank their font cap to 27.6 px, which is below the 36 px font floor (L008), and did not move them.
   - Visually, 'VE..' is clipped at 21.9 s and 'PAp' is at y about 1150 at 43.8 s.
5. Date line not crossing text: PASS where it shows. The line is now cut out around 'INTERNATIONAL DATE LINE' (60.3 s), with no text crossing.
6. Date line present through its beat: FAIL, new regression. The solver dropped DateLineFX (layout.dropped), so it only lives 59.64-60.64 s via the min-life.
   - At 61-64.6 s, where the VO says 'runs between them... almost a day ahead', there is no date line or label. Only the SAT/SAT calendars and the 'ALMOST 1 DAY' BigNum show.
   - Two [dateline] fastcheck fails remain at 59.99/60.34. 'ORESUND STRAIT' over the GapFX glow (32.85-33.9 s) is still 4 fails.
7. No soft dark plate behind date-line labels: PASS. The drop shadow is off, there is no backdrop, and the outline is kept.
8. Camera zoom-out: FAIL, regressed.
   - The 'widen lean arc to 3000 km' change made arcs narrower. 5 ballistic fails: L02->L03 w_max 1707, L03->L04 2250, L04->L05 2250, L05->L06 2056, L06->L07 2072 km (e90e0cc: 1 fail at 2679).
   - New camera-smooth fails: pan 2.01 W/s @8.3 s and pan snap 5.19 @9.2 s. zoom 2.93 @45.6 and zoom snap 7.34 @12.3 are unchanged.
   - Plate edges are back: bering10_hr 7.4 s, ore8_c 39.83 s.
   - In _widen_lean_arc_kind, kind[1] is scaled by peak/min (<1). That evidently narrows the arc, so either the units or the direction are inverted.
9. '400 YEARS' not clipped: FAIL. It still reads '400 YEARS OF SHIP TOL' at 36.0 s, and layout.json shows cap 0.032 for this label, which is nonsense. 'SHIP TOLLS' still lingers into the fast pan at 40.7 s.
10. Land de-seam: PASS. No stripes are visible, and there is no land-seam fail.
11. Labels box-free bold with outline: PASS.
12. Pronunciations complete: FAIL.
    - The 8 names were added WITHOUT "tested", so preflight still fails all 8 'not STT-tested'.
    - They were added as invented respellings ('Swee-den', 'Den-mark', 'Trin-ih-dad', 'Oss-tray-lee-a', 'Pap-wah New Gin-ee', 'Jih-boo-tee', 'Ven-eh-zway-la').
    - The box file already has STT-verified plain spellings (tested: true, Whisper verbatim, 2026-11-03).
    - The respellings also changed the TTS hash for L03-L06 ('text changed since synthesis', takes kept), so the next forced re-voice would use untested respellings.
13. Meta title/first comment sensible: FAIL.
    - The meta stage keeps an existing meta.json, so the old spec-note title and the VO first comment are still there ('kept').
    - When meta.json is removed, the new fc_post.meta CRASHES: `AttributeError: 'dict' object has no attribute 'strip'`. In this spec, payoff is a dict ({'line':'L09','word':6,'tag':'payoff_lbl'}) and _upload_first_comment calls .strip() on it.
    - The old meta.json was restored afterwards.
14. Gates:
    - fastcheck FAIL 21 (e90e0cc 39): safe-area 15, dateline 6.
    - preflight FAIL 22 (e90e0cc 19): plan/pronunciation 8, camera-smooth 1 (4 items), ballistic 1 (5 transitions), plate-edge 1, layout ui 3 (DJIBOUTI 13.05, TRINIDAD 24.25-24.35, SWEDEN 32.95-33.05), timing linger 2 (DJIBOUTI 0.81 s, TRINIDAD 0.51 s), safe-area-clip 1, subtitle-safe 1, caption-occlusion 3, text-occlusion 1.
    - short-pop is gone, but linger FAILs returned.
15. Render <=360 s: FAIL at 696 s with EPJ=3 (e90e0cc 787 s with EPJ=3 under heavier load).

## Remaining bugs for Cursor (463f905)
1. BLOCKER: fc_render profile block uses `skia.Surface` but imports `skia as _skia` (line ~206), so FC_RENDER_PROFILE=1 crashes the render. Add a test that runs render_video with FC_RENDER_PROFILE=1 on a tiny episode.
2. BLOCKER: the layout solver drops DateLineFX (layout.dropped), so the date line and its label exist only 59.64-60.64 s and are missing for the 61-64.6 s VO. Never drop GlowSpline/DateLineFX hero FX: treat it as an obstacle, or move only its label candidates.
3. CountryLabel 'force-clamp into SAFE' doesn't move anything. VENEZUELA, TRINIDAD, DENMARK, SWEDEN and PAPUA NEW GUINEA stay at off (0,0) with y1 1212-1228, and their cap is cut to 27.6 px (below the 36 px floor).
   - Clamp the position into SAFE (y1 <= 1060) and never shrink below 36 px.
   - Also fix the layout ui fails (DJIBOUTI 13.05, TRINIDAD 24.25-24.35, SWEDEN 32.95-33.05) and the DJIBOUTI/TRINIDAD linger fails.
4. Camera regression from _widen_lean_arc_kind: arcs got narrower (w_max 1707-2250 km on 5 transitions vs 2861 widest before). The new fails are pan 2.01 W/s @8.3 s, pan snap 5.19 @9.2 s, and plate edges at bering10_hr 7.4 s and ore8_c 39.83 s.
   - Check the units and direction of kind[1] (the scale goes the wrong way), or revert to the e90e0cc camera and widen only L02->L03.
   - zoom 2.93/s @45.6 and snap 7.34 @12.3 are still open.
5. '400 YEARS OF SHIP TOLLS': layout cap 0.032 (a broken value). It is still clipped at the right edge at 36.0 s and lingers into the pan at 40.7 s.
6. 'ORESUND STRAIT' label still overlaps the GapFX glow at 32.85-33.9 s; apply the same spline gap/clear logic to GapFX. US flag cutout under the USA label at 55.0-55.8 s (8%).
7. pronunciations.json: replace the 8 invented respellings with the box entries, which are plain spelling, tested: true, and verified by Whisper medium.en on 2026-11-03. Copy them from /workspace/next6/eng_test/geo_template/pronunciations.json. Don't add untested respellings, because they change the TTS hash (L03-L06 now drift).
8. fc_post.meta crashes when payoff is a dict (`'dict' object has no attribute 'strip'`). Also, the meta stage keeps an existing meta.json, so a bad title is never fixed. Regenerate the title/firstComment when they look like spec notes, or add a --force meta path that rebuilds them.
   - The current title is 'visual hook = the real gap on satellite + one number (ref 8B8n6ULL_aY ...'.
   - The current firstComment is the VO opening line.
9. Render performance: the profile shows map_base + actor draws = 0.84 s of 11.43 s full-frame (7%). Instrument the rest of ep.frame (layer blending/tiles, grade/sea_match, clouds/blur, caption raster, readback) before optimising. GapFX is the top actor (64% of actor time), but actors are a small share overall.
Fixed vs e90e0cc:
- layout solve crash, with hard-fail on solve error
- dark plate/drop shadow behind labels
- date-line label no longer crossed by the line, via the clip gap
- RU/US flag min-life 1 s
- short-pop fails
- per-actor-type profiling, once the local fix is applied

## Merge recommendation: DO NOT MERGE 463f905. It has 2 new blockers (profile render crash, DateLineFX dropped) and a camera regression, and labels, pronunciations and meta are still open.

## Files
- mp4: next6/eng_test/country/almost-touch-countdown-lean/almost-touch-countdown-lean.mp4
- sheet: .../almost-touch-countdown-lean_contact12_463f905.jpg (t = 2.0, 11, 13.5, 22.5, 32, 36, 38.5, 43.8, 49, 55.2, 62, 63.9)
- detail: .../_463f905_strip.jpg (8.3, 19, 21.9, 36, 40.7, 59.8, 60.3, 61), .../_463f905_dateline.png
- render_stats: .../ggt/build_ggt/render_stats.json
- logs: pr4e_run1.log, pr4e_run2.log, pr4e_render.log
- Cleanup: removed the duplicate ggt mp4 (89 MB), the /tmp/fc chunk cache and the temp frames. Backups of the e90e0cc layout/preflight/render_stats/meta are in /tmp/pr4d_bak/.
