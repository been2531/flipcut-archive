# korea-shelters: ggt3 (GGT playbook rebuild), 2026-10-21 23:29 KST

- Final: `korea-shelters.mp4` (45.9 s, 1080x1920). Preview: `korea-shelters_preview_720.mp4` (10.5 MB). Previous final kept as `korea-shelters_ggt2.mp4`. Episode backup: `ggt/ep_ggt_ggt2.py`.
- Length: 44.4 s became 45.9 s. Narration is unchanged; the 0.30 s of silence before L01 was trimmed (VO starts at 0.16 s), and the tail is now 2.3 s so the loop works. Nothing was padded.
- Icons:
  - Higgsfield Seedream 4.5 set (`assets/icons_hf_web`, keyed by `tools_icons_web.py`): siren, shelter_sign, subway_entrance, apartment, bunker, timer, person_walking (route avatar).
  - Built-in image generator set (`assets/icons_hf`): tree, magnifier, phone_pin, underground_parking.
  - Badges, no-sign, flag badge, route and pills are drawn in code.

## QC
| check | ggt3 | ggt2 |
|---|---|---|
| layout (strict clip, 10 fps, 459 frames) | **0 flags** (`ggt/qc/g3final_*`) | 0 |
| hard cuts (`ggt/motion_qc.py`) | **0 real cuts**; 1 detector hit at 17.37 s is the zoom-out through the S2→kor9 layer handover (frames checked, no content change) | 6 |
| max static span | **0.67 s** (20.8 s) | 1.17 s |
| median frame motion | 2.80 | 1.16 |
| loudness | −17.1 LUFS / −2.7 dBTP | −17.1 / −2.9 |
| sea streak | 0.167, 0 flags | 0.212 |
| land-seam flags | 13–17.5, 28.5–31.5, 40–40.5 s are Seoul urban, river and forest edges at 28–34 km (frames checked, no layer box). New `ggt/layer_cover.py` confirms each Seoul detail layer covers the rotated frame whenever its ramp is active (4 ramp-start frames at alpha≈0) | 13.5, 17, 18 |
| sharpness (median / min) | 16.5 / 6.4 | 16.1 / 9.4 |
| loop seam (first vs last) | 1.52 | 1.52 |

## Beat → playbook rule
| t (s) | beat | rules |
|---|---|---|
| 0–3.0 | wide map already zooming. Waving coastline-fitted Taegukgi cut-out. Neon cyan Korea edge with the rest dimmed 38 %. Round flag badge with pulse rings. 3D siren and red pulse. Japan/China white labels | R1 R2 R7 R8 R10 R16 R17 R19 |
| 3.0–6.7 | push to the peninsula. Flag "drops" on "feet". 3D shelter sign | R3 R7 R15a |
| 6.7–10.0 | 17,103 dots reveal from Seoul. 200 px sans count-up. 4 staggered white-disc shelter badges | R3 R11 R20 |
| 10.0–12.9 | rest dimmed. 3D bunker + tree. 360 px red prohibited slash over the bunker | R8 R11 R14 R16 |
| 12.9–17.6 | zoom-through to Seoul (~33→28 km S2). SEOUL pill. Per category: 3D prop (apartment, subway entrance, underground) + 3 badges on real shelters of that category | R4 R7 R11 R15 R19 |
| 17.6–21.4 | pull back. Korea goes grey (grey neon + fill). Magnifier prop + government badge | R8 R10 R22 |
| 21.4–28.0 | "JUNE 30" pill, "2023" count-up. Taegukgi wipe + cyan neon edge. Hero phone prop (500 px) with N/K/T badges | R16 R19 R20 R22 |
| 28.0–31.8 | zoom-through 800 km→30 km→10 km (held on S2). User badge, ring, magnifier. Nearest shelter badge + open ring | R7 R9 R11 |
| 31.8–37.9 | close zoom ~2.7→1.15 km, always moving. Satellite darkened 45 %, white OSM road lines, 12 px yellow glowing route drawn on with a walking avatar, "610 m · 8 min" pill, 180 px "610 m" count-up, timer prop + "8 MIN" | R9 (ZOOM.md) R12 R13 R20 |
| 37.9–41.3 | pull back to the peninsula. All shelters glow. Siren prop. Yellow neon Korea | R5 R7 R10 |
| 41.3–45.9 | "think fast": flag badge with red pulse rings. VO ends at 43.6. Slow drift back to the opening view (loop) | R5 R17 |
Captions: Roboto 38 px at 0.70H, 2–4 words (R18). Rule 6 is kept: no parchment/flip.

## Deviations / notes
- Closest frame is ~1.15 km wide, not 2.5–3 km. The 610 m walk only covers 213×274 m: at 2.5 km the route was ~90 px and hidden under the markers. The shot stays >1 km and never holds (ZOOM.md "never hold <1 km"); it is darkened with a vector overlay.
- OSM: a wider road extract was fetched for the close zoom (`data/osm_wide.osm`, Overpass, ODbL).
- Satellite layer is the EOX s2cloudless 2016 layer, believed CC BY 4.0. ZOOM.md warns about the CC BY-NC-SA vintage: confirm before any upload.
- Seoul detail-layer ramps were changed (s2 140k–170k, z14 295k–430k px/rad) so no layer box shows. As a result, the Seoul beat sits at ~28–33 km instead of 40 km.
- `meta.json`: the Illustrations line now says the prop icons are AI-generated with the built-in image generator, not Higgsfield. Note added. `doNotUpload` stays true. With the Higgsfield web icons now used, the credit line should mention Higgsfield Seedream 4.5 for those 7 icons before any upload.

## Deliverables
- `ggt/qc/sheet_1s_ggt3_vs_ggt2.jpg`: 1 s sheet.
- `ggt/qc/sbs_vs_ggt_top_DO_NOT_UPLOAD.jpg` and `research1021/replica/cmp/korea_ggt3_sbs_vs_ggt_top_DO_NOT_UPLOAD.mp4` (kept under research1021 so the sync treats it as a third-party ref and never uploads it): 10 beats vs ulmK / v-LJ / yCNSI / mtXDt / f3Dn. Research only, never upload.
- New code:
  - `geo_template/ggt_kit2.py`: NeonTerr, Badge, NoSign, FlagBadge, StreetLines, GlowRoute, Pill.
  - `geo_template/tools_icons_web.py`.
  - `icons_hf.enable_web()` / `web_path()`.
  - `qc_kit` classes.
  - `ggt/motion_qc.py`, `ggt/layer_cover.py`, `ggt/sbs_ggt.py`, `ggt/sheets_g3.py`.

## t7 (2026-10-22, upload build) — installed as korea-shelters.mp4 (ggt3 kept as korea-shelters_ggt3_backup.mp4)
- All current rules: GGT captions (50 px), thin-edge + soft-shadow Taegukgi cut-outs (GGT_CUTOUT), SOUTH KOREA GGT country label with arrow, premium BigNums (17,103 count-up, June 30, 2013->2023, 610 m, 8 MIN), "You" word-timed label, HeroFocus on the nearest shelter ("nearest"), SatDim <= 0.12, no thick neon/dim.
- Icon-vs-graphic + ambiguous-icon ban: dropped the opening flag badge, the city/category badge clusters, the grey "gov" glyph badge (now a "Government sites" label), the L07 magnifier and the timer prop. Icon share 0.605. Kept Higgsfield 3D props only (siren, shelter sign, bunker+no-sign, tree, apartment, subway entrance, underground parking, magnifier, phone).
- VO: original narration time-stretched x1.24 (pitch kept) to 180 wpm (GGT 176-211); originals in ggt/tts_slow_t7. Length 37.5 s.
- Camera: stronger zoom/pan keys so no analytic still > 1.33 s; optical QC moving 82.9 %, longest still 1.27 s.
- Music: self-made synth BGM loop75-b (no samples). QC: I -17.1 LUFS, TP -2.9 dBFS.
- Known minor: ~0.5 s at 22.6 s where the L08 flag fill is still fading while the camera dives into Seoul (large pale flag wash for a moment).
- Renders: 1.

## t8 rework (2026-10-22 KST) — replaces ykRkDA4SZwU with kg7YO29SpRg (same slot 2026-10-23 18:00 KST)
- Opening: own signature (lesson q). Whole country at a 960 km frame, camera drifts NW to Seoul, and the Taegukgi spreads out of Seoul as a circular siren wavefront (`RadialCut`). Red siren rings sit on Seoul at "siren". The flag fill is smoothed (mainland + Jeju, inlets closed, same thin 2.3 px edge + soft shadow), the cloth is calm, and the fill leaves before the zoom so captions never sit on white.
- Removed: the 22.6 s pale flag-fill flash, the flat phone prop, screen-fixed stickers, the 2013->2023 counter, "610 m" (now "600 m" = narration), and the Japan/China labels that had no narration.
- New graphics: siren rings (drawn, on-map), map pins dropping onto real shelters plus NAVER / Kakao Map / T map pills, and a green safe-ring payoff on the nearest shelter at "where to go". Props are anchored to real places (shelter sign on Seoul, bunker on Bukhansan, tree on the Taebaek ridge, category props on real shelters of that category). The apartment icon is cream-tinted (`apartment_warm`) because the white tower read pale.
- TTS: L02 re-take (the t7 take stuttered) and L10 "Seoul" respelled "Soul" (STT: "Sewell" -> "Seoul").
- Thumbnail: "WHERE WOULD / YOU RUN?" over siren rings on Seoul with the glowing shelter dots (thumb/make_thumb_t8.py). t7 thumbnail kept as *_t7_backup.
- QC: preflight --release PASS, one render, 0 cuts, max static 0.0 s, -17.1 LUFS / -2.8 dBTP, seamless loop.
