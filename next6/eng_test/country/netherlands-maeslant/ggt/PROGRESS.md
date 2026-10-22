# netherlands-maeslant GGT t6b-template build (2026-10-22 KST) — restart log
Rules: preflight (geo_template/preflight.py) must PASS before ONE full render; fix on stills only; no sbs/comparison sheets; nohup renders; sync once at end.
- [x] PRERENDER_CHECKLIST.md + geo_template/preflight.py written (tested on Tokyo t6b)
- [x] layers: nl8 (EOX s2cloudless z8, new) + bmng for nl8/nl9/delta_s2_11/ms_s2_13; vivid ms14_ng_v/ms16_ng_v/ms17_ng_v
- [x] ggt/ep_ggt.py written (reuses existing Supertonic TTS + lines from v2; storm-Pia fact checked: RWS = all 6 storm surge barriers closed 21-12-2023)
- [ ] preflight loop
- [x] preflight PASS (sat median 0.423, still 0.73 s, share 0.61, layout 0); meta updated (ggt-nl-t1); v2 video/meta/result backed up as *_v2_backup
- [x] full render #1 done 05:11 (started 2026-10-22 05:05 KST EPJ=2 (EPJ=6 would OOM: 4.6 GB/process), log /tmp/render_nl.log
- [x] QC done (see ../QC_SUMMARY.md); final copied to ../netherlands-maeslant.mp4; REPORT/MISSING_ICONS/result written
- [x] synced 05:19 KST
- [x] t2 graphics (ggt_fx: WaterSurge/StormFX/HeroFocus); gate segment render 1140-1368 started 07:46 KST (no full render per user)
- [x] gate segment preview done (07:51 KST): qc/netherlands-maeslant_gates_preview720.mp4; preflight (with L semantics) PASS; playbook L + checklist §10; NO full render until user confirms
- [x] t3: all-beat upgrade (flood WaterSurge on Zeeland, OSM dam traces, ShipFX, cyclone StormFX, trophy, 2 hours BigNum, doors dropped); beat stills checked
- [x] full render t3 #1 done (started 08:07 KST (old parts -> build_ggt/parts_t1, t1 video -> netherlands-maeslant_t1.mp4)
- [x] QC + review done; final installed; t3 docs
- [x] t4 (upload fixes: no orb/calendar, dates as BigNum, doors hero ring, thicker dams, still fix, sat layers v2, self-made BGM loop75-a): preflight+render started 08:38 KST

- t4 RENDERDONE + QC (08:46 KST): I -17.0 LUFS, TP -2.9; optical cam moving 0.805, longest still 1.8 s at 12.5-14.2 (storm-intro drift ease-in; gate close-ups <=1.6 s). Installed as ../netherlands-maeslant.mp4 (t3 kept as netherlands-maeslant_t3_backup.mp4). preflight still threshold tightened to |zv|<0.08 / pv<0.04 (calibrated on this miss).
- Korea t7 + Tokyo t7: preflight PASS (stills), single render each queued.
- 2026-10-22 09:25 KST: Korea t7 + Tokyo t7 rendered (1 each), QC done. Next: upload NL/KR/JP via country/upload/upload_country.py.
- 2026-10-22 uploaded qHDEMrLuEQg (private, publishAt 2026-10-22 18:00 KST), EN captions ok, doNotUpload=false, READY_v2 + upload.json written; queue: country/UPLOAD_QUEUE.json
