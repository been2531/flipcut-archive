# Tokyo G-Cans ggt build — progress (restart pointer)
- [x] t2 render + QC (0 layout/placement/timing flags); 0.5 s self-review -> gear badges low contrast, loop seam (roads fade at t=0)
- [x] fixes: SatDim/StreetLines life -1..TOT+1 (loop), gear badges blue disc, drifts sped up (tunnel 9.9->7.4 km, end 1.85->2.35 km) so GGT-tool longest still <=~1 s
- [x] analytic camqc: longest still 0.93 s, moving 0.897, closest 1.85 km; ggtqc t4: 0 flags
- [x] t4 render done 01:25 (ggt/tokyo-gcans.mp4); t3 kept at /tmp/t3.mp4
- [ ] t4 QC: motion_qc, sharp_seam, streak, loudness, camprof+camstats (nohup -> /tmp/qc_t4.log)
- [ ] sheets (contact_1s, contact_0p5s_*), preview720, sbs_ggt.py (research1021/replica/cmp/tokyo_*)
- [ ] copy final to country/tokyo-gcans/tokyo-gcans.mp4 (old -> tokyo-gcans_v2_gt_backup.mp4), meta.json, REPORT.md, qc/QC_SUMMARY.md
- [ ] flipcut_sync.sh, final report
- [x] t4 QC: cuts 0, static 0.1, -17.1 LUFS/-3.0 dBTP, loop seam 5.29 (<last2 7.89), camstats moving 0.796 still 1.9 s; STREAK land_flagged 13.5,15.5 (step 6.74) -> investigating
- [x] streak flags reviewed: 13.5 = radial zoom blur frame (BLURS 12.7-14.0); 15.5 = straight Edogawa levee edge at x~1006 (natural feature, visually no seam, crop /tmp/c15x.jpg). Treated as false positives.
- [x] final copied to country/tokyo-gcans/tokyo-gcans.mp4 (old -> tokyo-gcans_v2_gt_backup.mp4); meta.json updated (backup meta_v2_backup.json), doNotUpload true
- [x] qc/QC_SUMMARY.md written
- [x] REPORT.md written
- [x] playbook note appended; next: flipcut_sync.sh
- [x] flipcut_sync 01:40 pushed (skip_young=2) — rerun
- [x] flipcut_sync rerun 01:50 OK (skip_young 0). ALL DONE — only final report left.

# t5 (user review of t4, 2026-10-22 02:48 KST)
Asks: 1) captions = GGT size (measure) 2) thin white edge + soft drop shadow, flag cloth shading, neon only where GGT uses it 3) opening shows all Japan w/ flag then continuous zoom 4) brighter saturated grade, measured still <=1.6 s, icon share 0.42-0.63. Fold into playbook + shared template.
- [ ] measure captions / edge from user ref + GGT frames
- [x] MEASURED (research1021/captions/{capmeas,xh}.py, xh.json):
  captions GGT = Roboto Medium ~50 px @1080 (implied 50.7/52.0/49.7 from 3 known lines; cap-height 35.5 px=1.85%H, x-height 26 px=1.37%H), centre 0.713H, off-white (glyph luma 204-214 @360 vs ours 228), no stroke, shadow invisible (2-4 px ring 1.01-1.11x bg). Ours t4 = 38 px (x-height FWHM 5.8 vs GGT 7.8 @360).
  edge (user ref, x0.916 to 1080): white line ~2.3 px, peak 1.3x cloth; no glow; drop shadow below edge 0.62-0.75x ambient over ~20 px (offset ~+8 px down, blur ~8), sides ~0.83x over 4-6 px. Cloth shading luma p5/p50/p95 142/180/236 (white field).
  map grade GGT sat 0.34-0.67 (med ~0.47), V 0.38-0.68; ours close sat 0.19 V 0.42 (brown R>G).
- [x] t5 measurement done; template backups in research1021/replica/cmp/*_before_t5.py; NEW steering: apt icon choice table + MISSING_ICONS.md
- [x] template patched: ggt_kit CAP 50px/0.713/off-white; gt.Cutout shadow=(dx,dy,blur,a) + thick=0; ggt_kit2 NeonTerr style='ggt' default (GGT_AREA), GGT_CUTOUT preset, pump glyph
- [x] ep_ggt.py t5 edits (backup ep_ggt_t4.py): camera Japan-wide open/close, FadeCut GGT flag, Kasukabe fill, tokyo_tower, Dots pillars, droplet shaft badges, pump glyph, goal_net, vivid *_v layers (maps3/vivid.py), BLURS. next: stills
- [x] stills OK (edge thin+shadow, pillars grid readable, Kanto vivid); cloth white too bright (229 vs GGT 180) -> tex_tint 0.8
- [x] t5 pre-render QC: cam cover 0, longest still 0.93 analytic, moving 0.906, closest 1.45 km; ggtqc t5 0 flags, icon share 0.529. Layer ramps raised (portrait height coverage). RENDER t5 started 03:02 -> /tmp/render_t5.log (t4 copy /tmp/t4.mp4)
- [x] MISSING_ICONS.md + playbook section J written
- [x] sbs_t5.py written (run after render)
- [x] t5 render wrote ggt/tokyo-gcans.mp4; next QC (nohup /tmp/qc_t5.log)
- [x] t5 self-review: Hokkaido tip 6.5% from right edge (under Shorts UI) -> J0 (137.75,37.65,1850 km); flag fill lingered to 1.5 s over close map -> t1 1.15. Re-render as t5b after QC t5
- [x] t5a QC: 1 'cut' at 12.7 (fast accel out of a zoom reversal, not a real cut), measured still 2.23 s @10.4 and 1.87 s @14.0, seam-detector hits = natural edges (forest/levee) + blur frames. Fixes: no reversal before the pull-out (5.3-8.55 in to 1.35 km, 8.55-12.35 out to 1.75 km + pan), pull-out 12.35-14.35 to 10.5 km, tunnel drift 10.5->7.4, Kanto centre 35.915N, tower/pill raised. camqc cover 0, still 0.77; ggtqc t5b 0 flags, share 0.529. RENDER t5b 03:25 (t5a kept /tmp/t5a.mp4)
- [x] icon choice table drafted (/tmp/icon_table.md)
- [x] t5b render done; QC running (/tmp/qc_t5b.log)
- [x] t5b QC: cuts 0, static 0.07, still(GGT tool) 1.5 s, moving 0.86, -17.0 LUFS/-2.8 dBTP, loop seam 1.12, sharp med 19.39; seam hits 2.0-3.0 (Kanto forest edge), 20.0/20.5, 27.5 (levee) -> reviewing 20.5
- [x] seam hits reviewed: all natural edges (Edogawa levees, Kanto forest/plain) or blur frames; no fix needed. next: sbs_t5, preview, copy, meta, report
- [x] final t5b copied (t4 -> tokyo-gcans_t4_backup.mp4), meta updated (backup meta_t4_backup.json)
- [x] QC_SUMMARY.md (t5b) written
- [x] REPORT.md (t5b, icon table, licences) written
- [x] flipcut_sync 03:46 + rerun done. ALL DONE (t5b) — final report only

# t6 (2026-10-22 03:50): GGT big country-name labels (user-approved exception) + curved hand-drawn arrow; template element + playbook K; JAPAN (+TOKYO if GGT-like) in Tokyo t6
- [ ] measure labels (user ref + GGT top frames)
- [x] measured (user ref + TIP_4/f3Dn/kBR3 frames): cap 3.4-5.2 %H, Fredoka Bold best width match, tilt 3-16 deg, shadow (0,6) s7 a0.55, arrow 6 px ~8 %H, letter-pop entrance 0.05 s stagger (0.37 s), letter-shrink exit 0.32 s
- [x] template: ggt_motion.CountryLabel (backups replica/cmp/*_before_t6.py), qc_kit TEXT + leader split + 'ui' right-column flag, ggtqc labels section
- [x] ep_ggt.py t6 (backup ep_ggt_t5b.py): JAPAN open+payoff w/ arrow, Tokyo/Kasukabe city labels replace pills. next: stills
- [x] ggtqc t6: 0 flags (layout/placement/overlap/timing), share 0.529. RENDER t6 04:02 -> /tmp/render_t6.log (t5b copy /tmp/t5b.mp4)
- [x] t6 render done 04:04; QC running (/tmp/qc_t6.log)
- [x] t6a self-review: arrow pointed at Sado -> retarget to Noto coast (downward like GGT); exit tracking +30 % (GGT 'C o u n t r y'). ggtqc 0 flags. RENDER t6b 04:09 -> /tmp/render_t6b.log (t6a /tmp/t6a.mp4)
- [x] t6b render done 04:14; QC running (/tmp/qc_t6.log)
- [x] final t6b copied (t5b -> tokyo-gcans_t5b_backup.mp4), meta/result t6b (backups *_t5b_backup.json)
- [x] REPORT/QC_SUMMARY t6b written (backups *_t5b_backup.md); sync 04:19
- [x] synced 2x. ALL DONE (t6b) — final report only
- 2026-10-22 t7: preflight PASS (stills), ONE render done, QC done, final installed in the episode dir; upload next.
- 2026-10-22 uploaded OfaOBaLUmmk (private, publishAt 2026-10-24 18:00 KST), EN captions ok, doNotUpload=false, READY_v2 + upload.json written; queue: country/UPLOAD_QUEUE.json
