# PR #4 acceptance re-run (cursor/lean-acceptance-fixes-4008 @ ca836b4) - 2026-11-03 19:59-20:17 KST
Local test branch box/lean-acceptance-1103-ca836b4 (not pushed, nothing merged, no sync, no upload).
The 463f905 local profile patch was dropped; it is fixed upstream.
FLIPCUT_ROOT=/workspace/lean_main/next6, FC_CACHE=/tmp/fc, FC_RENDER_PROFILE=1, FC_FORCE_META=1, EPJ=3, nice -n 19.
qc/layout.json was deleted once. Reused TTS takes: the hash drift is gone and there is no 'text changed' WARN.

## AS-SHIPPED BLOCKER (new)
Preflight dies in ~25 s with an empty fail list: `TypeError: GlowSplineFX._draw_spline_glow() got multiple values for argument 'gap_rect'`.
- The call `s._draw_spline_glow(s, cv, view, t, al, gap_rect=gap_rect)` passes self twice.
- It appears in fc_actors.py:253 (GlowSplineFX.draw) and fc_arctic.py:136 (ClipGlowSplineFX.draw).
- Every GlowSpline, DateLine or Gap FX draw would crash, which means the render would crash too.
- fastcheck doesn't draw, and the 44 pytest tests don't call the real draw, so neither catches it.
- flipcut also reports a crashed preflight as a plain 'FAIL' with fails=[]. It should surface stderr.

LOCAL one-line fix (drop the extra `s,` at both call sites), saved as _pr4_ca836b4_localfix_spline_glow_self.patch. All results below use it.

## Timings (s)
- Pipeline steps:
  - build→fastcheck: 32.8 (fastcheck 2.1-2.6)
  - preflight crash: 27.8
  - fastcheck again after the fix: 2.7
  - factcheck: 0
  - thumb: 2.5
  - preflight: 164.0 FAIL(10)
  - render: 735.2 (render_s 703.5, EPJ=3, 18 chunks)
  - mix: 5.4
  - qc: 4.3
  - meta: rebuilt
  - package: 0.15
  - cleanup: freed 117 MB
  - sync: skipped
- Total pipeline time is 975 s = 16.3 min, or 15.8 min without the crashed attempt. Wall clock with debugging was about 17.3 min.
- Previous: 463f905 15.5 min, e90e0cc 20.2 min.

## Profile: where the 93% goes
render_stats profile, 12 frames across the timeline:
- map_base 0.317
- actors_draw 0.503
- episode_base_s 11.185 (99% of full_frame)
- episode_post_grade_s 0.097
- full_frame 11.263 (0.94 s/frame)
- encode_sample 1.182
- by_actor_type: GapFX 0.283, DayLightSplitFX 0.066, Cutout 0.059, DateLineFX 0.038, CountryLabel 0.028, CalendarFlipFX 0.018, BigNum 0.006

I drilled into ep.base with timing wrappers on 6 new frames (script: _pr4f_keepout_profile.py):
- ep.base is 0.96-1.0 s/frame. The cause is ggt_kit._flat → fc_keepout.draw_map_actors at 96%.
  - gt.BASE.draw (map layers): 4%, 0.04 s/frame
  - gfx actor draws: 6%
  - keepout_image: 1%
  - The remaining ~85% (~0.85 s/frame) is the knock-out composite: `cv.saveLayer(None)` + `cv.drawImage(ko, paint=_ko_paint())`, a full-frame 1080x1920 CPU ImageFilter chain of Dilate(PAD+FEATHER/2=12.5 px) + ColorMatrix + Blur with DstOut.
  - tilt/globe/roll: 0.
- With fc_keepout.ENABLED[0]=False, ep.base drops to 0.107 s/frame (9x faster). That implies the render would go from about 700 s to under about 120 s at EPJ=3.
- Fix ideas:
  - compute the keep-out mask at 0.25-0.5x scale and upscale
  - restrict saveLayer/filter to the union bbox of the text actors
  - skip the knock-out when no text overlaps any gfx this frame
  - cache the dilated mask while the text boxes are static
  - replace Dilate with a cheaper blur+threshold

## Checklist
1. Layout solve, nothing dropped: PASS. dropped=[], and DateLineFX lives 59.64-64.59.
2. Hook BigNums 3.8 KM (2.0 s) and 4 KM (36/38.5/49 s): PASS.
3. Flags present: PASS (all 10).
4. Date line present 59.6-64.6 s: PASS. It is visible at 60.3, 61.0, 62.0, 63.9 and 64.3 s.
5. Date line not crossing text: FAIL.
   - The line runs through the middle of the 'INTERNATIONAL DATE LINE' label (between DATE and LINE) at 62.0 s and between '1' and 'DAY' at 64.0 s. Only the keep-out halo separates them.
   - The gap clip is not applied (or is not wide enough) for the BigNum 'ALMOST 1 DAY', which layout flags as unplaced_bignum.
   - fastcheck: 14 dateline-label + 4 BigNum-vs-line + 5 layout overlap (DateLineFX vs BigNum 63.5-64.5 s).
6. No soft dark plate behind date-line labels: FAIL, regressed vs 463f905. The dark translucent rectangle is back behind both labels. It is the keep-out DstOut cutting the wide yellow glow halo around the text, which leaves a darker box.
7. Labels bottom <=1060 px & font >=36 px: PASS.
   - The 5 labels moved to off (0,-280), cap 46 px; safe-area, subtitle and caption gates are clear.
   - NEW FAIL as a side effect: the labels now sit on the flag cutouts. text-occlusion is 22-25% at 22.2-23.2 s (VENEZUELA on the Venezuela flag) and 14-34% at 31.4-32.6 s (DENMARK/SWEDEN on their flags), plus 55.0-55.8 s USA 8% (old).
   - The 'nudge flag cutouts off country labels' change did not separate them.
   - Layout ui fails remain: DJIBOUTI 13.05, TRINIDAD 24.25-24.35, SWEDEN 32.95-33.05. So do the linger fails: DJIBOUTI 0.81 s, TRINIDAD 0.51 s.
8. Camera widths >=2700 km: FAIL (1).
   - The 463f905 regression is reverted: widest 2861 km, pan within limits.
   - L02->L03 is still w_max 2679 < 2700. Root cause: `(a, b) in _widen_pairs` compares the segment time anchors (e.g. 'w:L03:10-4.15', 'w:L03:10-0.15') with ('L02','L03'), so it never matches and no widening is applied.
   - The scale direction (kind[1] * peak/min, where kind[1]=2800 is the 'arc2' divisor) is also still unverified.
   - zoom 2.93/s @45.6 and zoom snap 7.34/s^2 @12.3 are still open.
9. Map edges: PASS. partial_plate_edges 0, and no plate-edge fail.
10. '400 YEARS' not clipped: FAIL. At 36.0 s it reads '400 YEARS OF SHIP TOL' (cap now 49.9 px, sane). 'SHIP TOLLS' still lingers into the fast pan at 40.7 s.
11. Land de-seam: PASS.
12. Labels box-free bold with outline: PASS for map labels. See item 6 for the plate under the date-line labels.
13. Pronunciations: PASS. There are 0 'not STT-tested' fails, and there is no TTS text drift.
14. Meta: title FAIL, firstComment PASS-ish.
    - FC_FORCE_META=1 rebuilt meta.json (no crash), but the title is still 'visual hook = the real gap on satellite + one number (ref 8B8n6ULL_aY thumbnail style: map + fl'.
    - _upload_title falls through to thumb.why because the episode has no title or upload_title, and 'why' has no 'title:' marker, so the draft check misses it.
    - firstComment is now the generic fallback 'Which place on this map surprised you most? 🌍'. It is sensible but generic.
    - playlistId is 'pending-playlist-id'.
15. Gates: fastcheck FAIL 27 (463f905: 21). preflight FAIL 10 (463f905: 22):
    - camera-smooth 1
    - ballistic 1
    - layout ui 3
    - linger 2
    - text-occlusion 3
16. Render <=360 s: FAIL at 703.5 s (EPJ=3). The cause is identified: keep-out knock-out filter, about 85% of frame time.

## Remaining bugs for Cursor (ca836b4)
1. BLOCKER: `s._draw_spline_glow(s, cv, ...)` passes self twice in fc_actors.py:253 and fc_arctic.py:136 → TypeError, so every GlowSpline/DateLine/ClipGlowSpline draw crashes (preflight and render).
   - Add a test that calls the real .draw() of each spline FX on a skia surface.
   - Make flipcut print preflight stderr / the traceback when stdout lacks a verdict.
2. Render speed: fc_keepout.draw_map_actors's knock-out (saveLayer + full-frame Dilate+Blur DstOut image filter) is about 0.85 of 0.96 s/frame. Disabling it gives 0.107 s/frame.
   - Fix it with a low-res mask, a bbox-limited layer, skipping when there is no text/gfx overlap, or caching the mask.
   - Also add this stage to FC_RENDER_PROFILE ('keepout_s').
3. Date line still crosses text. Make the gap clip cover the DateLineFX label and the 'ALMOST 1 DAY' BigNum, which is unplaced_bignum and overlaps DateLineFX at 63.5-64.5 s. Or move the BigNum/label fully to one side of the line x.
4. Dark plate behind the date-line labels is back. It is caused by the keep-out DstOut knocking the wide glow halo out around the text.
   - Clip the halo with the same gap rect, or exclude text that sits on its own spline from the keep-out.
5. Country labels now overlap their flag cutouts (text-occlusion: VENEZUELA 22-25% at 22.2-23.2 s, DENMARK/SWEDEN 14-34% at 31.4-32.6 s, USA 8% at 55.0-55.8 s). Place labels beside the flags, or shrink/offset the flags.
   - Also clear the layout ui fails (DJIBOUTI 13.05, TRINIDAD 24.25-24.35, SWEDEN 32.95-33.05) and the lingers (DJIBOUTI 0.81 s, TRINIDAD 0.51 s).
6. Camera: widen_arc_beats never matches because segs use word anchors ('w:L03:10-4.15'), not beat ids. Match on the beat prefix of the anchor (e.g. b startswith 'w:L03:'), then verify that w_max >= 2700 km for L02->L03.
   - zoom 2.93/s @45.6 s and snap 7.34 @12.3 s are unchanged.
7. '400 YEARS OF SHIP TOLLS' is clipped at the right edge at 36.0 s, and 'SHIP TOLLS' lingers into the pan at 40.7 s.
8. Meta title: _upload_title returns thumb.why ('visual hook = ...'). Treat thumb.why as never a title; build one from the hook BigNum + topic (e.g. '5 Countries That Almost Touch') or require spec episode.upload_title.

Fixed vs 463f905:
- profile NameError
- DateLineFX no longer dropped (present 59.6-64.6)
- labels in SAFE with fonts >=36 px
- camera regression reverted (widest 2861, pan ok, no plate edges)
- pronunciations now plain and tested (0 fails, no TTS drift)
- meta payoff crash
- FC_FORCE_META rebuild
- profile now shows base vs post

## Verdict: NOT PASS. DO NOT MERGE ca836b4.
Blocker 1 crashes preflight and render as shipped. The date line still crosses text, the plate is back, labels sit on flags, L02->L03 is 2679 km, 400 YEARS is clipped, and the meta title is wrong.
Good news: the render-time cause is found (the keep-out filter), and fixing it should get the render well under 360 s.

## Files
- mp4: next6/eng_test/country/almost-touch-countdown-lean/almost-touch-countdown-lean.mp4 (rendered with the local fix)
- sheet: .../almost-touch-countdown-lean_contact12_ca836b4.jpg (t = 2.0, 11, 13.5, 22.5, 32, 36, 38.5, 43.8, 49, 55.2, 62, 63.9)
- detail: .../_ca836b4_strip.jpg (8.3, 19, 21.9, 23.5, 31.8, 40.7, 61, 64.3) and .../_ca836b4_dateline.png (62.0 / 64.0 s crops)
- render_stats: .../ggt/build_ggt/render_stats.json
- logs: pr4f_run1.log, pr4f_run2.log (crash), pr4f_run3.log, pr4f_render.log; /tmp/pr4f_pre.err (traceback)
- Cleanup: removed the duplicate ggt mp4 and the /tmp/fc chunk cache (about 117 MB) plus the temp frames. Backups are in /tmp/pr4f_bak/.
