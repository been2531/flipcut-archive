# PR #4 acceptance re-run (cursor/lean-acceptance-fixes-4008 @ e90e0cc) - 2026-11-03 19:11-19:32 KST
Clone /workspace/lean_main, local test branch box/lean-acceptance-1103-e90e0cc at e90e0cc (not pushed, nothing merged, no sync, no upload).
FLIPCUT_ROOT=/workspace/lean_main/next6, FC_CACHE=/tmp/fc, FC_RENDER_PROFILE=1. Everything ran under `nice -n 19`.
The 2022 midterm job (takes_nolock TTS) ran on the box at the same time (load avg up to 24), so the render used EPJ=3. 0cc9e4f used EPJ=5.
The 0cc9e4f local tweaks are stashed and saved as _pr4_0cc9e4f_localtweaks.patch. They were NOT re-applied, and the fx.py/qc_gt.py path fixes are now in the PR.
qc/layout.json was reset once for the new layout_id schema. The old copy is at /tmp/pr4d_bak/layout_0cc9e4f.json.
Reused TTS takes; spec/tts/maps were cached.

## AS-SHIPPED BLOCKER
On the first run, fc_spec logged `WARN fc_layout.solve: 'Cutout' object has no attribute 'off'`. The solve crashed, no layout.json was written, and fastcheck FAILed with 44.
Cause: fc_layout.solve, flag-cutout branch: `placed.append(dict(..., off=a.off))`. Cutout has no `.off`.
I applied a one-line LOCAL fix (`off=list(getattr(a,"off",(0,0)) or (0,0))`), saved as _pr4_e90e0cc_localfix_cutout_off.patch. All results below use that fix.

## Timings (s)
- Pipeline steps:
  - as-shipped attempt: 6.0
  - build→fastcheck: 33.6 (layout solve about 30, fastcheck 2.65)
  - factcheck: 0
  - thumb: 2.7
  - preflight: 337.1 FAIL(19). 0cc9e4f was 160.7, and the box was contended.
  - render: 821.8 (render_s 787.3, EPJ=3, 18 chunks, includes about 25 s of profile sampling)
  - mix: 5.3
  - qc: 4.2
  - meta: ok
  - package: 0.15
  - cleanup: freed 117 MB
  - sync: skipped
- Total pipeline time is 1211 s = 20.2 min, and wall clock was 19:11:11-19:32:05 = 20.9 min. Maps were warm. 0cc9e4f's reused-takes total was 12.1 min at EPJ=5 on a quieter box.
- render_stats.json profile: frames=24, map_base_s=0.577 (24 ms/frame), full_frame_s=24.452 (1.02 s/frame).
  - Map base is about 2% of frame time. Actors/FX/compose are about 98%.
  - Encode is not measured.
  - The sample covers only t=0-0.8 s (hook), so it is not representative.

## Results vs 0cc9e4f
1. layout.json reset/new layout_id schema: PASS after the local fix. As shipped it FAILs because the solve crashes. layout.json has layout_id per actor and dropped=[].
2. Hook BigNum '3.8 KM' 0-6.7 s: PASS. It is on screen at 2.0 s with the right timing (previously missing).
3. BigNum '4 KM' Oresund 33.8-40.8 and Torres 47.3-52.5: PASS. Both are visible, and there are 0 BigNum-vs-BigNum overlaps (previously 28).
4. Flags present: PASS. All 10 cutouts are kept and none are dropped.
   - Flag cutouts 37/38 (RU/US) last only 0.59 s in layout.json (54.88-55.47).
   - Preflight text-occlusion FAILs at 55.0-55.8 s with 'Cutout under text 8%' (the USA label over the US flag). Unchanged from 0cc9e4f.
5. No unplaced labels: FAIL, unchanged. VENEZUELA, TRINIDAD, DENMARK, SWEDEN and PAPUA NEW GUINEA are still warn=unplaced at off (0,0).
   - Their y1 is 1212-1238 px, below SAFE and the subtitle zone (1060).
   - That gives 15 fastcheck safe-area fails, plus safe-area-clip, subtitle-safe-zone and caption-occlusion x3 fails in preflight.
   - Visually, 'VE..' is clipped at 21.9 s and 'PAP..' sits at y about 1130-1190 at 43.8 s.
6. Date line not crossing text: FAIL. The line is now drawn behind the text and the labels sit on a soft dark backdrop, but the yellow line still runs straight through the centre of 'INTERNATIONAL DATE LINE' (62.0 s) and between '1' and 'DAY' in 'ALMOST 1 DAY' (63.9 s). The new fastcheck spline/text gate does catch it: 22 [dateline] fails, including 4 for 'ORESUND STRAIT' vs the GapFX glow at 32.9-33.9 s.
7. Camera zoom-out present: PASS (partial).
   - widest_km is back to 2861 (from 1173).
   - Pan is fixed: 1.44 W/s, accel 3.73.
   - plate edges: 0 (previously 4).
   - empty beat is 0.3 s (previously 0.7).
   - Still FAILing: ballistic L02->L03 (Bab el-Mandeb->Venezuela, 10916 km) w_max 2679 < 2700 km (marginal); zoom 2.93/s @45.6 s; zoom snap 7.34/s^2 @12.3 s. Both zoom values are unchanged since 937825d.
8. '400 YEARS' not clipped: FAIL.
   - At 36.0 s it reads '400 YEARS OF SHIP TOL', clipped at the right edge. It is complete at 38.5 s.
   - 'SHIP TOLLS' still lingers into the fast pan at 40.7 s, over open desert.
9. Land de-seam: PASS. fix_active is true on all layers, there is no land-seam fail, and no satellite stripes are visible on the sheet.
10. Labels box-free bold with outline: PASS for map labels.
    - WARN: the DateLineFX label and the 'ALMOST 1 DAY' BigNum now have a translucent dark rectangle behind them (new in e90e0cc). That reads as a soft plate. Confirm it is intended.
11. Gates:
    - fastcheck FAIL 39 (2.65 s), as shipped 44. Previously 43.
    - preflight FAIL 19. Previously 31.
    - Breakdown: 8 pronunciations 'not STT-tested', camera-smooth 1, ballistic 1, layout ui 2 (TRINIDAD 23.95-24.15, SWEDEN 32.95-33.05), safe-area-clip 1, short-pop 1 (DJIBOUTI 0.7 s), subtitle-safe 1, caption-occlusion 3, text-occlusion 1.
12. Pronunciations: FAIL.
    - The PR added only Torres Strait / Taurus Strait / Saibai (81 entries; the box file has more).
    - The same 8 places are still missing: Djibouti, Venezuela, Trinidad, Denmark, Sweden, Australia, Papua New Guinea, America.
    - The new entries are marked tested:true without an actual STT test, and 'Taurus Strait' is a mis-transcription, not a place.
13. TTS hash migration: PASS. Only L06 now WARNs 'text changed', and that is real because of the new Torres respelling. The take was kept, so the respelling is not voiced yet. Previously all 9 lines WARNed.
14. 1.0x retry speed metadata: NOT TESTED (no fresh TTS this run).
15. Meta: PASS for the gate. Non-release meta is ok, and playlistId defaults to 'pending-playlist-id'.
    - BUG: meta.json title is the spec note 'visual hook = the real gap on satellite + one number (ref 8B...'. It is not a title, and firstComment duplicates the VO opening.
16. Render time <=360 s: FAIL at 787 s with EPJ=3 under load. That is not comparable to 478 s at EPJ=5 (about 1.0 s/frame single-thread either way). Hardcoded paths: PASS, since qc/fx ran without local sed.

## Remaining bugs for Cursor (e90e0cc)
1. BLOCKER: fc_layout.solve crashes with `'Cutout' object has no attribute 'off'` in the new 'never drop flag cutouts' branch (`placed.append(dict(..., off=a.off))`). Use getattr(a,'off',(0,0)) and add a unit test with a real Cutout that has no off. The crash is swallowed as a WARN, so the build continues with no layout. Make a solve exception a hard FAIL.
2. Five CountryLabels are still unplaced at off (0,0) and render at y about 1210-1240, in the subtitle/caption zone: VENEZUELA, TRINIDAD, DENMARK, SWEDEN, PAPUA NEW GUINEA. The flag cutouts kept at full size probably fill the candidate space.
   - Shrink or offset the flag cutouts, or let labels take the opposite side of the flag.
   - Never leave a label unplaced: drop it or clamp it into SAFE.
   - Also fix the layout 'ui' fails TRINIDAD 23.95-24.15 and SWEDEN 32.95-33.05.
3. The date line still crosses text. The line is behind the text now, but runs through the middle of 'INTERNATIONAL DATE LINE' (60-64.5 s) and through 'ALMOST 1 DAY' (63.3-64.3 s). The new date-line candidates (dx ±90/140) are not being chosen.
   - Place the label fully on one side of the line x, or cut the line with a gap around the text box.
   - Also fix 'ORESUND STRAIT' over the GapFX glow (32.9-33.9 s).
   - The new dark rectangle behind these labels looks like a plate, which breaks the box-free rule. Remove it.
4. Camera:
   - zoom 2.93/s @45.6 s (>2.6) and zoom snap 7.34/s^2 @12.3 s (>7.0) are unchanged across 3 commits.
   - The L02->L03 ballistic w_max is 2679 km against a 2700 floor; give it a margin (about 3000 km).
5. '400 YEARS OF SHIP TOLLS' is clipped at the right edge at 36.0 s. Fit or wrap it within SAFE. 'SHIP TOLLS' still lingers into the fast pan at 40.7 s; end it at beat end before the pan (the _MAX_LINGER cap doesn't cover it).
6. Short-pop: DJIBOUTI is on screen 0.7 s (fastcheck says 0.47 s), and TRINIDAD 0.77 s. The beat_end cap now conflicts with the 1.0 s minimum. Start the label earlier or drop it.
   - RU/US flag cutouts last 0.59 s in layout.json (54.88-55.47). The 1 s minimum is applied after the layout entry is written.
   - text-occlusion: Cutout under the USA label at 55.0-55.8 s (8%).
7. pronunciations.json still lacks the 8 places the box file has: Djibouti, Venezuela, Trinidad, Denmark, Sweden, Australia, Papua New Guinea, America. Copy the box /workspace/next6/eng_test/geo_template/pronunciations.json.
   - Don't mark new respellings tested:true until they are STT-tested.
   - Drop the 'Taurus Strait' pseudo-place.
8. Render performance: FC_RENDER_PROFILE samples only frames 0-23 (the hook) and measures only map_base and full frame.
   - It shows about 1.0 s/frame, with map base only 24 ms (2%), so actors/FX dominate.
   - Spread the samples across the timeline and break full_frame into per-actor-type time plus encode. Optimise the top actor (likely Cutout/flag textures, GlowSpline glow, or the SeaSurface/FBM FX).
   - Profiling adds about 25 s inside the render stage. Keep it off by default (it is).
9. meta.json title is a spec note ('visual hook = the real gap on satellite + one number (ref 8B...') rather than a title. fc_post should build the title from the spec title or hook, and firstComment shouldn't just copy the VO.
10. Not verified this run (no fresh TTS): the actual-speed record for 1.0x retry takes, and the WER of L06/L07 with the Torres/Saibai respellings. Re-voicing L06 needs `--force tts:L06`.
Fixed vs 0cc9e4f:
- duplicate-key layout collision: hook numbers back
- flag cutouts no longer dropped and dropped[] persisted
- widest zoom-out restored to 2861 km
- pan speed/accel within limits
- plate edges 0
- empty beat 0.3 s
- TTS hash migration
- hardcoded paths in qc_gt/fx
- the meta playlistId gate
- the date-line fastcheck gate is back

## Merge recommendation: DO NOT MERGE e90e0cc. Bug 1 crashes the layout solve as shipped. Bugs 2, 3, 5 and 7 still fail the user-visible checks.

## Files
- mp4: next6/eng_test/country/almost-touch-countdown-lean/almost-touch-countdown-lean.mp4 (rendered with the local fix)
- sheet: next6/eng_test/country/almost-touch-countdown-lean/almost-touch-countdown-lean_contact12_e90e0cc.jpg (t = 2.0, 11, 13.5, 22.5, 32, 36, 38.5, 43.8, 49, 55.2, 62, 63.9)
- details: _e90e0cc_zoomstrip.jpg (14.5-21.9 s, 40.7, 41.5), _e90e0cc_detail.jpg, _e90e0cc_dateline.png (same dir)
- render_stats: next6/eng_test/country/almost-touch-countdown-lean/ggt/build_ggt/render_stats.json
- logs: pr4d_run0_asshipped.log, pr4d_run1.log, pr4d_run2.log, pr4d_render.log
- Cleanup: removed the duplicate ggt/ mp4 (89 MB) and the /tmp/fc chunk cache (112 MB); build parts were removed by the cleanup stage.
