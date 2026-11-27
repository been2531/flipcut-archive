# HARVEST_TRACE

One row per technique observed in any reference used for this factory pass.
A row without an implementation is a failure, not a "later".
Do-not-harvest observations are filled as `NOT HARVESTED` plus the QC rule that forbids them.

Two-stage pass (t976u). Stage A (`GGT_STYLE=copy`) is a 1:1 treatment replica matched on sizes, hex, timing, easing and sequencing. Stage B (`GGT_STYLE=ours`) applies GlobeFlip house style on top: natural-colour 3D library props with soft shadows, angular octagon medallions with a thin grey border, no leader lines, no watermark, house fonts and colour tokens.

Side-by-side sheets (same display scale, 360×640 thumbs from 1080×1920 sources): `QA/<module>_copy_vs_ref.jpg` and `QA/<module>_ours_vs_ref.jpg` (the unsuffixed `QA/<module>_vs_ref.jpg` is the ours sheet).

Proof frames live under `QA/harvest_proof/`:
- copy-proof: `QA/harvest_proof/<module>_copy_t<t>.jpg`
- ours-proof: `QA/harvest_proof/<module>_ours_t<t>.jpg`
- legacy unsuffixed `QA/harvest_proof/<module>_t<t>.jpg` is a copy of the ours frame
- destacked extras (removed from the sequenced label moment): `QA/harvest_proof/extras_<name>_{copy,ours}.jpg`

## Reference identity

| Label | File / id | Notes |
|---|---|---|
| **ref1** | No file named `ref1_*`. Earliest measured GeoGlobeTales pack in `/workspace/research/ggt_refs`, led by `ref_O96MiXxXz6k.mp4` (`O96MiXxXz6k`). | MOTION.md primary five: `O96MiXxXz6k`, `b-2lOYwi9q8`, `mB1U5W8nwTg`, `v-LJaB8y438`, `yMplWGXdA3Q`. Companion early files in the same folder (`DjhZuN0woDY`, `odfKkOyob24`, `KAN9tFDLiaM`, `ZzJqfOPwxqQ`, `mtXDt-TJht4`, `6yqQ2N7Yy1Q`, `FmWxPKSGdms`) are cited as **ref1-pack** when they show the same grammar. |
| **ref2** | `ref2_sBbMTPhw91U.mp4` — Coggnize Pakistan (36 s) | LAYOUT.md portrait-card / people grammar. |
| **ref3** | `ref3_Fbc6mTjcDqg.mp4` — Coggnize Taliban (79 s) | LAYOUT.md circle/octagon medallion, charcoal name pill, 0° country labels. |
| **ref4** | `ref4_OwwIxhPXheI.mp4` — Coggnize Japan 1945 (73 s) | `REF4_BREAKDOWN.md`; full-res extracts in `/tmp/ref4_full/`; 6 fps preview `frames/ref4_6fps`. |
| **Master sheets** | `GGT_PIPELINE_MASTER_SHEET.jpg`, `NEXT3_V12_MASTER_SHEET.jpg`, `NEXT3_V13_8_MASTER_SHEET.jpg`, `BATCH5_V13_MASTER_SHEET.jpg`, `GGT_MASTER_50VID_BIBLE.md`, `MOTION.md`, `COMPARE.md`, `GGT_UNIFIED_SPEC.md`, `LAYOUT.md`, `TYPES.md` | Numbered as Bible M1–M3 / H3 / C1–C11 / L5 in the rows below. |
| **GeoGlobeTales (new)** | 12 Shorts in `ggt_refs/ggt_new/` and `refs_metrics.json` | See `GEOGLOBETABLE_BREAKDOWN.md`. Ids: `ZwZo-3ZLbA4`, `v2SCcxmWckI`, `fkAESEp1ZiA`, `iZS0b9U9UPs`, `_t8ujQL3xnY`, `iaeYlPNeZio`, `ulmKClgP85g`, `f3DnZlduEoE`, `p5DfhG_DKSk`, `kBR3Wi-fmns`, `yCNSI_EUDow`, `o4-ZkUMD0eQ`. |

## How to read the table

- **Ref + timestamp** cites the clearest observation (and aliases). Frame names like `f_0025` are ref4 6 fps files (`t ≈ n/6` s). GGT new frames are `/tmp/ggt_frames/ggt_<id>/f_XXXX.jpg` at 1 fps.
- **Implementation** is `file.function` in `/workspace/ggt_factory/modules/`.
- **QC rule** is the blocking name in `modules/qc.py` (also listed in `QC_RULES.md` where updated).
- **Copy-proof / Ours-proof** are the factory frames for each stage, not the reference. A row without both is a failure.

---

## Harvestable techniques (must be implemented)

| # | Technique | Ref + timestamp | Implementation | QC rule | Copy-proof | Ours-proof |
|---|---|---|---|---|---|---|
| 1 | CAM_TILT_ROLL — signed mid-glide bank, opposite next glide, cap so corners stay filled | ref4 hook 0.17–7.83 s median +4.09 °/s; city 8.50–14.33 s −6.94 °/s; Unified spec C-roll | `core.plan_glides` / `core.glide_roll` / `GLIDE_ROLL_MAX_DEG=8` / `core.crop_basemap` (oversample → rotate → center-crop) | `CAM_ROLL`, `BANK_CAP` | `QA/harvest_proof/camera_copy_t4.0.jpg` (banked dive, no black corners) | `QA/harvest_proof/camera_ours_t4.0.jpg` (banked dive, no black corners) |
| 2 | DIVE_THROUGH — world/region → city-scale glide, no whip, settle before graphics | ref4 7.90–8.28 s Nagasaki street dive; master H3 crash-zoom; GGT Spain `f3DnZlduEoE` `dive_zoom_through=3` | `core.plan_glides` key `dive_through=True`; story beat focus; `demo_camera` second key. MuteOutside + FactionTint end at 6.50 s so the landed frame is bare satellite + rings (ref4 t=8.5), not a still-tinted country. | `DIVE_THROUGH`, `CAM_SMOOTH` | `QA/harvest_proof/camera_copy_t9.2.jpg` (bare satellite + rings after the dive) | `QA/harvest_proof/camera_ours_t9.2.jpg` (bare satellite + rings after the dive) |
| 3 | MUTE_OUTSIDE — surround desaturated/dimmed, subject stays saturated, ocean also muted | ref4 2.2–5.1 s (`f_0025` ~t=4 s) outside `#242424`; LAYOUT river mute; GGT Diomede `kBR3Wi-fmns` `f_0020`; GGT Brazil cloud-mute `_t8ujQL3xnY` `f_0025` | `boundary.mute_outside` / `boundary.MuteOutside` (desat=0.90, dim=0.48, ocean included) | `MUTE` path via heatmap/network `NETWORK_MUTE`; outline 3–5 px in `mute_outside` | `QA/harvest_proof/heatmap_copy_t4.0.jpg` and `QA/harvest_proof/network_copy_t4.0.jpg` | `QA/harvest_proof/heatmap_ours_t4.0.jpg` and `QA/harvest_proof/network_ours_t4.0.jpg` |
| 4 | TARGET_RINGS — 2–3 concentric gold rings, date grows beside them | ref4 8.0–11.0 s (`f_0055` ~t=9 s) gold `#CAA736`, outer ~360 px, stroke ~8 px | `extras.TargetRings` (`outer_px=450` default, clamp 240–480, `stroke=8`); copy date gold `#D3CB33` / ours `RING_GOLD=#CAA736`; `timeline.draw` centres the date over the rings (f_0055 cy relationship) | `TARGET_RINGS` | `QA/harvest_proof/label_copy_t4.0.jpg`, `QA/harvest_proof/camera_copy_t9.2.jpg` | `QA/harvest_proof/label_ours_t4.0.jpg`, `QA/harvest_proof/camera_ours_t9.2.jpg` |
| 5 | FACTION_TINT — saturated political fill, white outline, terrain still reads, no ocean paint | ref4 t=28 s (`f_0169`) Manchuria `#A30002` / USSR `#A1A21B`; GGT Spain `f3DnZlduEoE` `f_0012` terracotta/blue; GGT Märket `o4-ZkUMD0eQ` `f_0035` red vs green; GGT US `p5DfhG_DKSk` `f_0008` real outline | `boundary.FactionTint` / `boundary.fill_rings` palette `FILL_CRIMSON=(163,0,2)`, `OUTLINE_WHITE=(242,238,234)`; rings from `data/ne_rings.json` | `FACTION_TINT` (clip/IoU via land-clip + `NE_RINGS`) | `QA/harvest_proof/boundary_copy_t4.0.jpg` | `QA/harvest_proof/boundary_ours_t4.0.jpg` |
| 6 | FRONT_STEAMROLL — opposing marker rows on a real border, attacker advances ≥ 2 s | ref4 28–37 s (`f_0169`) rising-sun vs solid discs ~50 px | `boundary.FrontLine` (`marker_d=50`) + `boundary.Steamroll`; `rising_sun_pin` / `solid_pin` / `pins_along_border` | `FRONT_STEAMROLL`, `PIN_SIZE` | `QA/harvest_proof/boundary_copy_t4.0.jpg` (pins) and `QA/harvest_proof/boundary_copy_t6.8.jpg` (steamroll + hatch) | `QA/harvest_proof/boundary_ours_t4.0.jpg` (pins) and `QA/harvest_proof/boundary_ours_t6.8.jpg` (steamroll + hatch) |
| 7 | POST_LAND_CHAIN — graphics start after the glide settles (+0.20–0.80 s) | Bible Part 5 (57 GGT videos); ref4 rings then date ~0.5 s later; Unified C10 settle 549–833 ms; GGT Spain settle_delay_ms=833 | `story.instantiate_modules` schedules extras at `beat.t0 + 0.25`; Timeline `a=` first key (no date during the glide) | `POST_LAND` | `QA/harvest_proof/camera_copy_t4.0.jpg` (no date chrome mid-glide) vs `QA/harvest_proof/camera_copy_t9.2.jpg` (date after land) | `QA/harvest_proof/camera_ours_t4.0.jpg` (no date chrome mid-glide) vs `QA/harvest_proof/camera_ours_t9.2.jpg` (date after land) |
| 8 | CAM_REACT_DIVE — camera zooms at the spoken noun / cut / year flip | ref4 16.33–17.83 s, 46.67 s Hirohito, 56.67 s surrender | `core.apply_reacts` `zoom_log` / `dive` on `cam_reacts`; Network cut and Timeline year change emit reacts | `CAM_REACT`, `CAM_REACT_DIVE` | `QA/harvest_proof/network_copy_t6.8.jpg` (Alexandria cut + camera move) | `QA/harvest_proof/network_ours_t6.8.jpg` (Alexandria cut + camera move) |
| 9 | SEQUENTIAL_LIGHTUP — polygon lights at the frame the route crosses it | Bible M1 (`9Xvc6tkRSVc`, `r4BuA9MNq3E`); ref4 steamroll is the war cousin | `flow._head_ll` / `flow._seq_lightup` / `flow._SEQ_REGIONS`; paints `boundary.country_rings('Egypt')` when the head enters the Red Sea box | `SEQ_LIGHTUP` | `QA/harvest_proof/flow_copy_t6.8.jpg` | `QA/harvest_proof/flow_ours_t6.8.jpg` |
| 10 | NODE_WEIGHT + CUT_HOLD — 90–130 px glow nodes; cut links go red-dashed and hold ≥ 1.2 s | Bible M2; parent Network QC; NEXT3 “4 Cables Cut” | `network.draw` `node_d` 90–130 (default 110); cut → red dashed `_dashed` on=16 off=10; `CUT_HOLD` duration | `NODE_WEIGHT`, `CUT_HOLD`, `DWELL` | `QA/harvest_proof/network_copy_t4.0.jpg` (nodes) and `QA/harvest_proof/network_copy_t6.8.jpg` (cut) | `QA/harvest_proof/network_ours_t4.0.jpg` (nodes) and `QA/harvest_proof/network_ours_t6.8.jpg` (cut) |
| 11 | CHOICE_FORK — two branches visible together (Suez vs Cape / surrender vs occupation) | ref4 50–54 s dual white arrows; factory Flow already holds EIA Suez 4.8 vs Cape 9.3 | `flow.from_eia_data` `route_ids=['gulf_to_suez','gulf_to_cape']`; story twist | `CHOICE_FORK`, `SEA_ROUTE`, `VOLUME_BY_YEAR` | `QA/harvest_proof/flow_copy_t4.0.jpg` | `QA/harvest_proof/flow_ours_t4.0.jpg` |
| 12 | CURVED_THREAT — thick gold quadratic arrow, bulge > 0.15, travelling pulse | ref4 42–46 s yellow pincers stroke 18–28 px | `extras.CurvedArrow` (`bulge=0.22`, `stroke=22`, pulse after draw-on) | `CURVED_ARROW` (constructor + harvest API) | `QA/harvest_proof/extras_curvedarrow_copy.jpg` | `QA/harvest_proof/extras_curvedarrow_ours.jpg` |
| 13 | COUNT_GRID — flat silhouette grid, n ≥ 12, never 3D people | ref4 18–24 s ~40 yellow soldiers; GGT US pop `p5DfhG_DKSk` `f_0015` count silhouettes; Bible Part 4 unit grids | `extras.CountGrid` + Openclipart/FreeSVG CC0 rifle-soldier pictogram `assets/icons/props/soldier_rifle_oc.png` (tinted ref yellow, thin dark edge; 11×3, cell=46, gap=8, aspect≈2). Replaced OpenMoji 1F9CD people which packed into a yellow block. Licence: `assets/icons/props/LICENSES.md`. | `COUNT_GRID`, `NO_3D_PEOPLE` | `QA/harvest_proof/label_copy_t6.8.jpg` | `QA/harvest_proof/extras_countgrid_ours.jpg` |
| 14 | PROHIBITION_STAMP — red circle-slash that stays for the hold | ref4 40.3 s ~180 px over handshake | `extras.Stamp` (`d=180`, spring pop) | `STAMP` | `QA/harvest_proof/extras_stamp_copy.jpg`; story twist also stages stamp in `QA/harvest_proof/timeline_copy_t4.0.jpg` | `QA/harvest_proof/extras_stamp_ours.jpg`; `QA/harvest_proof/timeline_ours_t4.0.jpg` |
| 15 | DATE_FLIP — full ordinal title (`August 9th, 1945`) in gold beside the rings; year-only keeps the red pill; no date during the glide | ref4 8.4 s / 28 s `August 9, 1945`; 58 s `August 15, 1945`; LAYOUT: we geo-anchor (deviation from ref3 top-centre pill, t885u) | `extras.format_date`; `timeline.draw` skip-before-first-key; copy gold `#D3CB33` (211,203,51) fs=80 over the rings; ours `RING_GOLD`; grow 0.55 s | `DATE_FLIP` / timeline `PILL_HEIGHT` (year-only) + `DATE_CHROME` | `QA/harvest_proof/label_copy_t4.0.jpg` and `QA/harvest_proof/camera_copy_t9.2.jpg` | `QA/harvest_proof/label_ours_t4.0.jpg` and `QA/harvest_proof/camera_ours_t9.2.jpg` |
| 16 | MEDALLION_PAIR — angular octagon, thin neutral grey border, greyscale PD bust, gold name pill, dual ~0.25 W | ref4 t=20 s (`f_0121`) Hirohito `#A10312` / Truman `#096DB9`; ref3 LAYOUT circle/octagon + charcoal tag overlapping the rim; ref2 photo card | `extras.Medallion` `shape='octagon'` d=0.28W; copy = thicker faction-colored rim (ref4 t=20s); ours = thin grey border + soft shadow; portraits `hirohito_dress_uniform.jpg`, `truman_loc_1945.jpg` (LoC PD) | `MEDALLION_OCTAGON`, `MEDALLION_SIZE` | `QA/harvest_proof/label_copy_t6.8.jpg` (also t=4.0); story close stages the pair in `QA/harvest_proof/timeline_copy_t9.2.jpg` | `QA/harvest_proof/label_ours_t6.8.jpg` (also t=4.0); story close stages the pair in `QA/harvest_proof/timeline_ours_t9.2.jpg` |
| 17 | KINETIC_SENTENCE — yellow 3–8 word chrome line, mid-frame, above the caption band | ref4 hook ~6 s, twist 24–26 s, closer 72 s “History is never what they taught you” | `extras.KineticTrail` (`fs=40`, `RING_GOLD`/`GOLD`, `ay = min(ay, 1288)`) | `KINETIC`, `CAPGAP` | `QA/harvest_proof/label_copy_t4.0.jpg` (white `9th,` under the rings, matching f_0055) | `QA/harvest_proof/label_ours_t4.0.jpg` (house word `Cairo` under the rings) |
| 18 | CLOSE_PULLOUT — last beat hd ≥ 1.8× previous, glide ≥ 0.75 s | ref4 70.50–73.00 s Asia+Australia pull-out; Dimension A end zoom-out | `story.compile_story` close focus; `plan_glides` | `CLOSE_PULLOUT` | `QA/harvest_proof/timeline_copy_t9.2.jpg` (story close) | `QA/harvest_proof/timeline_ours_t9.2.jpg` (story close) |
| 19 | CHOKE_CALIPER — opposite-coast ticks + one big number off the line, rotation 0 | NEXT3_V12 / V13_8 / BATCH5 (`14 KM GAP`, `29 km`, `3.8 KM`); lesson an | `extras.Caliper` / `flow._maybe_caliper` (Hormuz `39 km`); label-collision solver tries both sides, several offsets and along-shifts, then `labels.propose` (kind=`caliper`) so flush + `LABEL_OVERLAP` keep “39 km” off the Hormuz node and name | `CALIPER`, `LABEL_OVERLAP` | `QA/harvest_proof/flow_copy_t4.0.jpg` | `QA/harvest_proof/flow_ours_t4.0.jpg` |
| 20 | LIBRARY_PROP — natural-colour travelling ship on the highlighted sea route | ref4 16–26 s US carrier; GGT Brazil `_t8ujQL3xnY` `f_0025` travelling ship on dashed Cape route; user t947–t949 library sprites | `flow.draw` `_ship_on` cargo library sprite | `ICON_MOTION_MEANING` | `QA/harvest_proof/flow_copy_t4.0.jpg` | `QA/harvest_proof/flow_ours_t4.0.jpg` |
| A | Orthogonal network layers — E–W colour 1, then N–S colour 2 delayed 0.80 s | Bible M2 | `network.Corridor` / `_draw_straight_corridor`: straight line + red teardrop pins + red X on land crossings (GGT `6yqQ2N7Yy1Q`). copy = yellow `(255,224,17)`; ours = cyan + 3D plane. Landing-city orthogonal net remains available via `from_landing_data`. | `ORTHOGONAL_NET` | `QA/harvest_proof/network_copy_t4.0.jpg` | `QA/harvest_proof/network_ours_t4.0.jpg` |
| B | Shockwave / ExplosionGlow | ref4 ~62 s mushroom/starburst; heatmap Cairo fire `#E27B2B` at t=4 s (`f_0025`) | `extras.photo_blast_sprite` composites Kenney CC0 explosion + black-smoke + spark plates (`assets/blasts/`, see `LICENSES.md`) with an additive orange-red core; `heatmap.draw` scales r so plates do not overlap (min neighbour gap) | `EXPLOSION_GLOW` | `QA/harvest_proof/heatmap_copy_t4.0.jpg` | `QA/harvest_proof/heatmap_ours_t4.0.jpg` |
| C | FlagPin — national / rising-sun pin on the map | ref4 16 s, 50 s, 58 s flag pins; ref4 t=28 s rising-sun discs | `extras.FlagPin` → `boundary.rising_sun_pin` (japan) or `solid_pin` (other); FrontLine uses the same sprites | `FLAG_PIN`, `PIN_SIZE` | `QA/harvest_proof/extras_flagpin_copy.jpg` and `QA/harvest_proof/boundary_copy_t4.0.jpg` (border row) | `QA/harvest_proof/extras_flagpin_ours.jpg` and `QA/harvest_proof/boundary_ours_t4.0.jpg` |
| D | RoadSign GOOD CHOICE / BAD CHOICE | ref4 ~48 s two-panel choice sign | `extras.RoadSign` (yellow over crimson panels, pole) | `ROAD_SIGN` | `QA/harvest_proof/extras_roadsign_copy.jpg` | `QA/harvest_proof/extras_roadsign_ours.jpg` |
| E | Detached floating polygon / shape-drop | Bible M3 / TYPES.md `Shape(drop)` | `extras.ShapeDrop` (NE ring filled and offset; demo starts at 5.6 s so t=4 is destacked from the fill+pins moment) | `SHAPE_DROP` | `QA/harvest_proof/boundary_copy_t4.0.jpg` | `QA/harvest_proof/boundary_ours_t4.0.jpg` |
| F | Cross-section / inset comparison card | COMPARE.md item 6 (Eiffel / Burj vs depth) | `extras.InsetCard` (title + up to two name/figure rows) | `INSET_CARD` | `QA/harvest_proof/timeline_copy_t6.8.jpg` (EIA 2024 card; figures from the story’s published EIA volumes) | `QA/harvest_proof/timeline_ours_t6.8.jpg` (EIA 2024 card; figures from the story’s published EIA volumes) |
| G | Stacked glass stat pills, left margin, ≤ 3 | Bible Part 4 | `extras.StatPills` (chrome, word + one figure each, max 3) | `STAT_PILLS`, `CLUTTER`/`NUMBERS` (chrome, not map labels) | `QA/harvest_proof/timeline_copy_t6.8.jpg` | `QA/harvest_proof/timeline_ours_t6.8.jpg` |
| H | Diagonal red hatch forbidden zone | Bible H3; NEXT3 Tibet / forbidden-zone sheets | `extras.HatchZone` (diagonal crimson lines clipped to NE rings) | `HATCH_ZONE` | `QA/harvest_proof/boundary_copy_t6.8.jpg` | `QA/harvest_proof/boundary_ours_t6.8.jpg` |
| I | Living motion (bob / pulse / ring spin) on factory drawables | lesson al / `LIVING`; ref4 rings and medallions breathe | `core.live_float` used by medallions, flag pins, explosion; rings/arrows pulse | harvest API requires the helpers; motion is in the draw path | `QA/harvest_proof/label_copy_t4.0.jpg` | `QA/harvest_proof/label_ours_t4.0.jpg` |
| J | Caption band kept clear; kinetic chrome sits near 67 % H (1288) | ref4 median caption y ≈ 1288 (67 % H), size 72–88 px; engine `CAP_Y=1400` is not rewritten here | `extras.KineticTrail` clamps `ay ≤ 1288`; factory does not own karaoke captions | `CAPGAP` | `QA/harvest_proof/label_copy_t6.8.jpg` (kinetic above the caption band) | `QA/harvest_proof/label_ours_t6.8.jpg` (kinetic above the caption band) |
| GGT-1 | Real political polygons (admin-0 / admin-1), not kite hulls | GGT Spain `f3DnZlduEoE` `f_0012`; US `p5DfhG_DKSk` `f_0008`; Märket `o4-ZkUMD0eQ` `f_0035`; ref4 t=28 s Manchuria/USSR | `boundary.country_rings` / `nile_subject_rings` load `data/ne_rings.json` (Egypt 464 pts, Nile 315 pts, NE 10m simplify 0.01°) | `NE_RINGS` | `QA/harvest_proof/boundary_copy_t4.0.jpg`, `QA/harvest_proof/heatmap_copy_t4.0.jpg` | `QA/harvest_proof/boundary_ours_t4.0.jpg`, `QA/harvest_proof/heatmap_ours_t4.0.jpg` |
| GGT-2 | Fine sea grid + caliper-clear sea route (smooth Cape dashed path) | GGT Brazil `_t8ujQL3xnY` `f_0025` dashed green Cape route; factory SEA_ROUTE | `searoute.STEP=0.25`; `searoute.smooth_sea_path` (Chaikin ×3 + coast-buffer despike + 10 km spacing) after the sea graph; `flow` `route_stops` keeps the African fork on-frame | `SEA_GRID`, `SEA_ROUTE`, `ROUTE_JAG`, `ROUTE_OFFFRAME` | `QA/harvest_proof/flow_copy_t4.0.jpg` | `QA/harvest_proof/flow_ours_t4.0.jpg` |
| GGT-2b | Colour grade + drifting clouds layered on the *normal* mercator (Brazil parchment is not a second basemap) | GGT Brazil `_t8ujQL3xnY` t=25/30 parchment+clouds; ref4 f_0025 mute grade | `extras.ColorGrade` presets `brazil_warm` / `ref4_mute` / `ge_teal`; `extras.CloudVignette` presets `brazil_puff` / `brazil_edge` / `light_edge` | `HARVEST_API` | `QA/flow_copy_overlay.jpg` | house style leaves grade/clouds off |
| GGT-2c | Puffy self-shaded cumulus (뭉글뭉글) from OUR billow; match ref by measurement (never ref pixels) | Brazil t=25/30 thick rounded puffs; coverage ±5 pp; puff scale / lum hist / lit-belly; cloud-region SSIM ≥ 0.6 with our texture | `extras.draw_clouds` domain-warped multi-octave billow + lighting; `copy_register` measures window/coverage/lit/belly/land/sea RGB (no plate extraction); coastline edge-IoU uses 6 px dilation (~0.56 % of 1080); `assets/clouds/LICENSES.md` | `HARVEST_API` | `QA/flow_cloud_crop.jpg`, `QA/flow_copy_overlay.jpg` | same generative billow |
| GGT-3 | Gold historic meridian | GGT Brazil `_t8ujQL3xnY` `f_0010` gold Tordesillas line | `extras.Meridian(lon, dashed=False, col=RING_GOLD, stroke=6)` | `HARVEST_API` (`extras.Meridian`) | `QA/harvest_proof/meridian_solid.jpg` | `QA/harvest_proof/meridian_solid.jpg` |
| GGT-4 | Dashed date-line / one-side political line | GGT Diomede `kBR3Wi-fmns` `f_0020` dashed date-line + one-side mute | `extras.Meridian(lon, dashed=True)` plus `boundary.MuteOutside` | `HARVEST_API` | `QA/harvest_proof/meridian_dashed.jpg` | `QA/harvest_proof/meridian_dashed.jpg` |
| GGT-5 | Large Title-Case country / place labels, rotation 0 | GGT Spain `f3DnZlduEoE` `f_0012` huge white labels; ref3 ≈60 px Title Case, 0° tilt (LAYOUT) | `modules.labels.propose` + `flush`; WORDS ≤ 3, 1 figure, ROT = 0 | `WORDS`, `NUMBERS`, `CLUTTER`, `ANCHOR`, `ROT` (no `tilt_label`) | `QA/harvest_proof/network_copy_t6.8.jpg` (node name on the cut) | `QA/harvest_proof/network_ours_t6.8.jpg` (node name on the cut) |
| GGT-6 | Two-colour split / opposing faction fills | GGT US pop `p5DfhG_DKSk` `f_0008`/`f_0015` 20/80 two-colour split; Märket red vs green; ref4 crimson vs USSR yellow | `boundary.FactionTint` named palette (`japan`, `ussr`, `usa`, `amber`) — call once per ring set; FrontLine opposing pin colours are the war-map split | `FACTION_TINT` | `QA/harvest_proof/boundary_copy_t4.0.jpg` (crimson Egypt + opposing pin colours) | `QA/harvest_proof/boundary_ours_t4.0.jpg` (crimson Egypt + opposing pin colours) |
| EXIST-1 | Legal glides ≥ 0.55 s (target 0.75–1.85 s) | Unified spec / MOTION.md all primary refs (GGT O96 glide_dur etc.) | `core.plan_glides` `GLIDE_MIN` | `GLIDE` | any demo glide, e.g. `QA/harvest_proof/camera_copy_t4.0.jpg` | any demo glide, e.g. `QA/harvest_proof/camera_ours_t4.0.jpg` |
| EXIST-2 | CAM_SMOOTH pan ≤ 0.35 H/s, zoom ≤ 40 %/s, accel ≤ 1.2 H/s² | MOTION medians vs factory caps (do not raise to match ref4 peaks) | `core` `PAN_CAP`, `ZOOM_CAP`, `PAN_ACCEL` | `CAM_SMOOTH` | all seven demos (QC `n_block=0`) | all seven demos (QC `n_block=0`) |
| EXIST-3 | HOLD_DRIFT small pan, no hold zoom | Unified C; GGT hold_ratio typically ~1.00–1.09 | `core.apply_hold_drift`; `HOLD_ROT_DEG_S` in legal band | `HOLD_DRIFT`, `HOLD_ZOOM` | `QA/harvest_proof/label_copy_t4.0.jpg` (held city frame) | `QA/harvest_proof/label_ours_t4.0.jpg` (held city frame) |
| EXIST-4 | One persistent Flow, year/highlight keys, no redraw | Story EIA 2023→2024 | `flow.FlowRoutes` + `year_at` / `highlight_at` | `FLOW_REDRAW`, `VOLUME_BY_YEAR` | `QA/harvest_proof/timeline_copy_t4.0.jpg` | `QA/harvest_proof/timeline_ours_t4.0.jpg` |
| EXIST-5 | Heatmap clipped to land (never paint ocean) | LAYOUT river/terrain rule; ref4 fill stays on land | `heatmap.draw` + `boundary.fill_rings` land clip | `HEATMAP_SEA` | `QA/harvest_proof/heatmap_copy_t4.0.jpg` | `QA/harvest_proof/heatmap_ours_t4.0.jpg` |
| EXIST-6 | Label house rules (≤ 3 words, 1 figure, ≤ 3 labels, safe clamp, no leaders) | LAYOUT vs GGT ribbons; user t881u / t892u | `modules.labels` | `WORDS`, `NUMBERS`, `CLUTTER`, `SAFE_AREA`, `EDGE`, `OVERLAP`, `DWELL` | `QA/harvest_proof/network_copy_t6.8.jpg` | `QA/harvest_proof/network_ours_t6.8.jpg` |
| EXIST-7 | Story roles hook → build → twist → close, modules actually instantiate | TYPES.md / FACTORY.md | `story.compile_story` / `call_module` reading `beat['modules']` | `STORY_MODULES`, `STORY_EXTRAS`, `STORY_VALIDATE` | `QA/harvest_proof/timeline_copy_t4.0.jpg` (rings/stamp) and `t9.2` (medallions) | `QA/harvest_proof/timeline_ours_t4.0.jpg` (rings/stamp) and `t9.2` (medallions) |
| EXIST-8 | Hook 1.7× fly-in sized so ease peak stays in cap | MOTION hook grammar | `plan_glides` hook key | hook peak check inside `CAM_SMOOTH` | `QA/harvest_proof/camera_copy_t4.0.jpg` | `QA/harvest_proof/camera_ours_t4.0.jpg` |
| EXIST-9 | Network mute + faction backdrop, no cyan edge stubs | parent Network QC (thin cables / stubs) | `network.draw` default `mute=True`, Egypt crimson fill, skip traces < 14 px, no head ellipse | `NETWORK_MUTE` | `QA/harvest_proof/network_copy_t4.0.jpg` | `QA/harvest_proof/network_ours_t4.0.jpg` |
| REF3-1 | Charcoal name pill overlapping the lower medallion rim, gold Title Case | ref3 LAYOUT name tag; ref4 t=20 s | `extras.draw_medallion` / copied octagon sprite name pill | `MEDALLION_OCTAGON` | `QA/harvest_proof/label_copy_t6.8.jpg` | `QA/harvest_proof/label_ours_t6.8.jpg` |
| REF2-1 | People shown as a portrait badge, not a floating headshot | ref2 LAYOUT “photo card”; ref3/ref4 medallions | `extras.Medallion` (octagon is the factory form — circle remains template-only `Person()`) | `MEDALLION_SIZE` | `QA/harvest_proof/label_copy_t6.8.jpg` | `QA/harvest_proof/label_ours_t6.8.jpg` |
| REF1-1 | Surroundings muted so a subject ribbon/river/country reads through real imagery | ref1 `O96MiXxXz6k` LAYOUT river treatment; primary GGT pack | `boundary.mute_outside` + NE subject rings (Nile admin-1 union) | `NE_RINGS`, heatmap clip | `QA/harvest_proof/heatmap_copy_t4.0.jpg` | `QA/harvest_proof/heatmap_ours_t4.0.jpg` |
| REF1-2 | Geo-anchored labels (nothing floats) | LAYOUT rule 1; user t885u vs ref3 top-centre year pill | Timeline geo-anchors the date; `labels.propose` requires a point | `ANCHOR`, `DATE_CHROME` | `QA/harvest_proof/label_copy_t4.0.jpg` | `QA/harvest_proof/label_ours_t4.0.jpg` |

## Observed but not harvested (forbidden)

These rows are filled on purpose: the implementation is `NOT HARVESTED`, and the QC rule is what keeps them out of the product.

| # | Technique | Ref + timestamp | Implementation | QC rule | Copy-proof | Ours-proof |
|---|---|---|---|---|---|---|
| X1 | Esri / Google Earth 3D tiled basemap, copied satellite grain | ref4 attribution; GGT Tibet `yCNSI_EUDow`, Darien `ulmKClgP85g`, Dingo `iZS0b9U9UPs` often live-action or GE 3D | **NOT HARVESTED** — stay on EOX S2-2016 / Blue Marble / Natural Earth via `core.build_mercator` / `crop_basemap` | `NO_ESRI_TILES` | `QA/harvest_proof/camera_copy_t4.0.jpg` (factory mercator, not GE tiles) | `QA/harvest_proof/camera_ours_t4.0.jpg` (factory mercator, not GE tiles) |
| X2 | Raise `ZOOM_CAP` above 40 %/s or `PAN_CAP` above 0.35 H/s to match ref4 peaks | ref4 published peaks exceed factory caps | **NOT HARVESTED** — copy dive *shape*, stretch duration | `CAM_SMOOTH` (`ZOOM_CAP`, `PAN_CAP`) | any demo (QC `n_block=0`) | any demo (QC `n_block=0`) |
| X3 | Hold-zoom ratio > 1.22 | lesson ah; some GGT holds (Märket `hold_ratio_max=1.674` is ref behaviour we do not copy) | **NOT HARVESTED** | `HOLD_ZOOM` (ratio ≤ 1.22) | `QA/harvest_proof/label_copy_t4.0.jpg` | `QA/harvest_proof/label_ours_t4.0.jpg` |
| X4 | Tilted country ribbons / along-the-line slanted labels (4–6°) | ref1 GGT pack LAYOUT (O96 etc. Title Case ribbon tilted 4–6° or italic −25…−35°); recent UK t≈49 "Ireland" | **BOUNDED, 2026-11-15** — ribbons still forbidden; a *place name* may be set as rotated serif type (`MapLabel(angle_deg, style='text')`, row R2) | `TILT_LABEL` (8–42°, place names only, ≤1 per clip); `NO_TILTED_LABELS` still blocks `tilt_label`/`rotate_label` ribbons | `QA/hook_proof/tilt_label.jpg` | `QA/harvest_proof/network_ours_t6.8.jpg` (upright pill labels unchanged) |
| X5 | Leader lines / anchor dots | seen on some master-sheet callouts; user t892u forbids; recent UK t≈34 icon badges on stands | **BOUNDED, 2026-11-15** — only an `IconBubble` stand may carry one (row R4) | `ICON_BUBBLE` (2–5 px stroke, 40–420 px, ≤3); `NO_LEADER_LINES` still blocks any other element | `QA/hook_proof/icon_bubble.jpg` | factory labels have no leaders (any label proof frame) |
| X6 | Coggnize watermark | ref2 / ref3 / ref4 channel bug | **NOT HARVESTED** | `NO_COGGNIZE_WM` | all factory frames (no watermark) | all factory frames (no watermark) |
| X7 | Whip-blur transitions | published `whip_blur=0` on ref4; some GGT entrance_styles count `flash_or_whip` | **NOT HARVESTED** | `NO_WHIP_BLUR` | `QA/harvest_proof/camera_copy_t4.0.jpg` (legal glide, no whip) | `QA/harvest_proof/camera_ours_t4.0.jpg` (legal glide, no whip) |
| X8 | 3D people counts | Bible count grids in other channels use 3D figures; house rule = flat silhouettes | **NOT HARVESTED** as 3D — `extras._person` is a flat head+body | `NO_3D_PEOPLE`, `COUNT_GRID` | `QA/harvest_proof/label_copy_t4.0.jpg` | `QA/harvest_proof/label_ours_t4.0.jpg` |
| X9 | Hammer-and-sickle (or any copyrighted emblem) as a faction mark | USSR side in ref4 uses yellow land + discs, not a copied emblem (we still call this out) | **NOT HARVESTED** — pins are geometric (`rising_sun_pin` = red disc + white rays; `solid_pin` = disc) | `NO_HAMMER_SICKLE` | `QA/harvest_proof/boundary_copy_t4.0.jpg` | `QA/harvest_proof/boundary_ours_t4.0.jpg` |

## API completeness

`qc.check_harvest_api` blocks if any of these constructors are missing:

`extras.TargetRings`, `Stamp`, `CountGrid`, `Medallion`, `KineticTrail`, `Caliper`, `CurvedArrow`, `ExplosionGlow`, `RoadSign`, `FlagPin`, `HatchZone`, `ShapeDrop`, `InsetCard`, `StatPills`, `Meridian`, `format_date`;
`boundary.MuteOutside`, `FactionTint`, `FrontLine`, `Steamroll`, `rising_sun_pin`, `solid_pin`, `country_rings`, `nile_subject_rings`, `mute_outside`, `fill_rings`;
`network.Network`, `from_landing_data`;
`flow.FlowRoutes`, `from_eia_data`, `_SEQ_REGIONS`;
`heatmap.Heatmap`, `from_ne_egypt`;
`timeline.Timeline`, `from_events`;
`core.plan_glides`, `pose_at`, `glide_roll`, `GLIDE_ROLL_MAX_DEG`.

Episodes call the same objects through `story.call_module` (`engine`/`action` pairs, including `explosion`, `road_sign`, `flag_pin`, `hatch`, `shape_drop`, `inset`, `stat_pills`, `meridian`). Episode folders were not edited.

## QC status at trace time

`python3 -c 'from modules.qc import run_demos; …'` reported `n_block=0` for network, flow, heatmap, timeline, story, boundary, label, camera.

## box/ggt-factory-modules-b — network, timeline, boundary, story (2026-11-10)

Source-first, look-first pass on the four modules this branch owns. Cameras are similarity (scale + translation, rotation 0). No Esri / Google / Mapbox imagery. Ref pixels were never composited.

### Identified sources (what the refs most likely used → our legal stand-in)

| Module | Ref | Likely original | Our source (licence) |
|---|---|---|---|
| Network | GGT `6yqQ2N7Yy1Q` t5 / t12 | Google Earth / cinematic satellite world view; t12 is a tilted 3D map plane with a blue grid beyond the north edge | NASA Blue Marble land + Natural Earth 10m bathymetry mercator (`bm_land_ne_bathy_8192.jpg`), public domain; `ge_teal` grade. Dateline wrap added so a Pacific-centred camera works. |
| Timeline | Coggnize ref3 `Fbc6mTjcDqg` t5.5 / t8 | Esri World Imagery (attribution on the frame) + bright USSR wash + year chrome | Same BM+NE bathy (PD), never Esri. 1979 USSR = Natural Earth 10m union of the 15 republics (PD). Year typography is Montserrat (OFL 1.1) with a horizontal flare. Invasion bursts are Kenney CC0 photo plates. No hammer-and-sickle. |
| Boundary | ref4 `OwwIxhPXheI` f_0169 / fill_28.0 | Esri World Imagery with a chartreuse grade; Manchuria+Korea crimson wash; rising-sun pins; white date title; Hirohito medallion | BM+NE bathy (PD) + `ref4_chartreuse` grade. Fill rings from NE 10m China∩bbox ∪ Korea (PD). Japan fill is a green faction wash on the same NE rings. Date: Montserrat OFL. Portrait: LoC PD Hirohito already licensed. |
| Story | compiled ref4 hook→build→twist→close | Same ref4 chrome, composed | `data/story_ref4_manchuria.json` via `compile_story`. t=4.0 holds Nagasaki rings+date at hd=6.5 (regional, not the street-level f_0055 plate — street is the other worktree's OSM+S2 stack). t=6.8 holds the Manchuria lock. |

### Locked cameras (by eye, then confirmed)

- network t=4.0: lon=-42, lat=8, hd=340  (`ggt_6yqQ_corridor_t5.jpg`)
- network t=6.8: lon=180, lat=-30, hd=200  (`ggt_6yqQ_corridor_t12.jpg`, Pacific-centred, wrap)
- timeline t=4.0: lon=70, lat=55, hd=95  (`ref3_year_t5.5.jpg`)
- timeline t=6.8: lon=65.565, lat=29.774, hd=12.05  (`ref3_year_t8.jpg`, land IoU 0.971)
- boundary t=4.0 / 6.8: lon=127.0, lat=46.226, hd=29.74  (`f_0169.jpg`, land IoU 0.916)

Corridor endpoints (Natural Earth / measured, PD): Acapulco (−99.88, 16.86) → eastern Med (35.0, 32.8); Pacific path (172, 62) → Antarctic coast (−166, −75) with the ref's distance label `10,931 mi (17,593 km)`.

### Basemap variants (picked by eye, numbers last)

A = BM + grade, B = Natural Earth II, C = BM raw. **A / C won on every module** (NE2 is too pale and flat against these satellite refs). Grade is a separate overlay, not baked into the raster.

### Side-by-side sheets

`QA/network_copy_vs_ref.jpg`, `QA/timeline_copy_vs_ref.jpg`, `QA/boundary_copy_vs_ref.jpg`, `QA/story_copy_vs_ref.jpg` (also under `QA/b_work/`). Stills: `QA/harvest_proof/{network,timeline,boundary,story}_copy_t{4.0,6.8}.jpg`.

### Numeric gate (final confirmation only) — all FAIL the absolute 0.80 / 0.08 bar

The refs are Esri or Google-Earth-like world/region plates. Our legal stack cannot hit SSIM 0.80 against those, same reason the street floor exists. Numbers from `QA/b_work/metrics.json`:

| still | SSIM | MAE |
|---|---:|---:|
| network 4.0 | 0.506 | 0.232 |
| network 6.8 | 0.583 | 0.194 |
| timeline 4.0 | 0.474 | 0.237 |
| timeline 6.8 | 0.427 | 0.210 |
| boundary 4.0 | 0.552 | 0.206 |
| story 4.0 vs f_0055 | 0.148 | 0.240 |
| story 6.8 vs f_0169 | 0.520 | 0.226 |

### Honest by-eye verdict (not a Telegram ✅)

- **Network:** Same graphic as the 6yqQ false-route and Pacific-to-Antarctica shots (yellow corridor, red teardrop pins, land-crossing X's, distance, target pin, captions). Remaining misses: t5 Med pin sits lower than the ref (mercator residual vs the GGT world projection); the mid-Atlantic "?" is weaker than the ref's; t12 has no 3D tilt / blue grid above the north edge.
- **Timeline:** t5.5 is a fair copy of the 1979 USSR year-counter (bright red union, flared "1979", "and") without the forbidden emblem. t8 camera is right, but the close-up still lacks the ref's darker Afghan fill, yellow city path, bold "Washington", and crisp blast cores.
- **Boundary:** Recognisable Manchuria+Korea crimson, Japan green, white "August 9, 1945", labels, Hirohito medallion, white outline. Remaining misses: surroundings are not as chartreuse as the Esri-graded ref; rising-sun pins cluster on Korea instead of the numbered northern border; fill is flatter (less terrain) than the ref.
- **Story:** `compile_story` now holds Nagasaki through t=4.0 then lands on the Manchuria lock at t=6.8, emitting timeline + rings + faction tints + medallion + kinetic. t=4.0 is a regional rings+date, not the street-level f_0055 plate. t=6.8 is the same Manchuria beat as Boundary, with some gold-date / label overlap still to tidy.

## box/ggt-factory-modules-b review fixes (2026-11-10, not approved)

Review of the first sheets. Concrete misses addressed; none of the four modules are approved yet.

### Floor rule (satellite-style refs)

Legal stack (BM+NE bathy + grade, no chrome — or S2+OSM at street scale) rendered at the locked camera is the floor SSIM. Ours must be ≥ floor − 0.02. MAE vs the Esri/Google-like ref is not the pass bar. Coast registration and chrome IoU ≥ 0.8 still apply; by-eye is required.

Floors from `QA/b_work/metrics.json`:

| still | ours SSIM | floor SSIM | delta | floor gate |
|---|---:|---:|---:|---|
| network 4.0 | 0.520 | 0.525 | −0.004 | PASS |
| network 6.8 | 0.513 | 0.518 | −0.005 | PASS |
| timeline 4.0 | 0.474 | 0.478 | −0.005 | PASS |
| timeline 6.8 | 0.399 | 0.394 | +0.005 | PASS |
| boundary 4.0 | 0.560 | 0.631 | −0.071 | FAIL |
| story 4.0 | 0.104 | 0.107 | −0.004 | PASS |
| story 6.8 | 0.580 | 0.631 | −0.051 | FAIL |

### What changed

- Network t5: camera (−32, 12, 260) so Greenland is closer to 30% of width; endpoints are Acapulco (−99.88, 16.86) → Istanbul (28.97, 41.01). Mercator cannot put both pin tips and Greenland on the ref pixels at once (kx/ky ≈ 2); pins stay on true geography.
- Network t12: new `tilt_map.py` perspective camera on the mercator plane (not a sphere), blue grid beyond the sheet, Kamchatka → Antarctic coast. Look-at (170, −25, 200), tilt 50°, fov 40°.
- Boundary: 1945 Manchukuo from NE 10m admin-1 (PD), union with Korea and Japan, all crimson; rising-sun pins on the western/northern Manchukuo border; camera (129.2, 43.2, 27.5) so Korea/Japan sit lower right.
- Timeline t8: darker Afghan multiply, yellow city path, bolder Washington, larger blast plates.
- Story t4: OSM+S2 street stack at hd=0.016, camera (129.862, 32.775).

Sheets: `QA/{network,timeline,boundary,story}_copy_vs_ref.jpg`.

## 2026-11-15 — recent Shorts devices (R1–R8, `modules/refdevices.py`)

Recorded 2026-11-15 KST. Source: the last eight uploads of `@GeoGlobeTales`
(`work/ggt_recent_shorts_analysis.md`, 28 captured frames). The 51-row sheet above
describes one map grammar; these eight devices live *outside* it and are what the
last month of reference Shorts added. Every row is implemented in a factory
module, wired through `story.call_module`, and bounded by a measured QC gate.

Proof frames: `QA/hook_proof/<slug>.jpg` (1080×1920 stills from
`modules.demo_render.render_still`), sheet `QA/hook_proof/_sheet.jpg`,
regenerable with `python3 QA/hook_upgrade_proof.py`.

| # | Technique | Ref + timestamp | Implementation | QC rule | Proof |
|---|---|---|---|---|---|
| R1 | Oversized serif country wordmark as the hook, letters locked in the map plane so the camera dives *between* them | UK `X4xOSvcREyI` t≈0–8 | `refdevices.WordmarkHook` (Playfair Display Black, cream, soft glow, per-line dx/dy, `reline` redraws the coastline over the letters, k = hd_ref/hd) | `WORDMARK_SERIF`, `WORDMARK_SIZE` (≥42 % W), `WORDMARK_WORDS`, `WORDMARK_CAPTION`, `WORDMARK_EDGE`, `FONT_LICENSE` | `hook_proof/wordmark_wide.jpg`, `wordmark_dive.jpg` |
| R2 | Serif place name rotated along the landform (not a 0° pill) | UK t≈49 "Ireland"; Congress `ZwZo-3ZLbA4` "Congressmen" | `extras.MapLabel(angle_deg=…, style='text', font='playfair_…')` | `TILT_LABEL` (8–42°, place name only, `style='text'`, ≤1 per clip) | `hook_proof/tilt_label.jpg` |
| R3 | Hand-drawn yellow marker ellipse around a word | Congress ≈0:07 | `refdevices.MarkerOval` (jittered two-pass stroke + optional `Caveat` label) | `TILT_LABEL` sibling: drawn box recorded, marker window bounded to its beat | `hook_proof/marker_oval.jpg` |
| R4 | Circular icon badge on a thin leader stand | UK t≈34 | `refdevices.IconBubble` (field disc + white glyph from `assets/icons`, ring, 3 px stand + dot) | `ICON_BUBBLE` (d 90–150, stroke 2–5, stand 40–420, ≤3, icon must be a library file) | `hook_proof/icon_bubble.jpg` |
| R5 | Small clean flag card beside the filled country | UK t≈16 | `refdevices.FlagCard` (white border, tilt, shadow; `load_flag` + KR/KP added) | `FLAG_CARD` (w 108–195, needs a visible fill of the same country) — relaxes `NO_FLAG_CARD` for this case only | `hook_proof/flag_card.jpg` |
| R6 | White-framed archive photo card: tilt, slide, motion-blur ghosts, shadow, optional marker oval | Congress ≈0:07–0:12 | `refdevices.ArchivePhotoCard` | `ARCHIVE_CARD` (W 28–58 %, |tilt| ≤16°, library image, ≥30 px entry travel) | `hook_proof/archive_card.jpg` |
| R7 | Bloom post pass (neon outline / route glow) | Dingo `iZS0b9U9UPs` t≈0:06–0:12; time-zone band outlines `v2SCcxmWckI` | `refdevices.Bloom` (highlight threshold → downsampled blur → additive) + `NeonLine` for a glowing route/fence | `BLOOM` (bright-band lift 1.5–30 %, dark-half haze ≤6 %) | `hook_proof/bloom_on.jpg` vs `bloom_off.jpg` |
| R8 | Plate swap: flat sand / sepia archive map / blueprint grid | Dingo t≈0:22; New Orleans `iaeYlPNeZio` t≈0:28; Congress t≈0:21 | `basemap_style.paint_sand/paint_sepia/paint_blueprint` + `refdevices.PlateStyle` (per-beat cross-fade); smooth vector-sampled coast (`crop_land_mask_smooth`) | `PLATE_STYLE` (mean Δ ≥ 8 vs un-plated; `WARN` below hd 6°) | `hook_proof/plate_sand.jpg`, `plate_sepia.jpg`, `plate_blueprint.jpg` |

The R rows are deliberately outside the declared-technique contract
(`reference_applied.parse_harvest_trace` still reads 51 harvestable + 9 forbidden
rows): they are a *device library*, and what keeps them honest is the measured QC
gate per row plus `QA/hook_gates_proof.py` (20/20 gates fire on a defect case),
not a per-shot declaration. `story.json` still marks them by module, and
`QC_RULES.md` carries the numbers.

Careful notes recorded from the work:

- The plates are *illustrations*: `crop_land_mask` point-samples a 4096-px world
  raster, so at a 6° camera the coast arrives as 15-px stair steps. `paint_sand`
  and `paint_blueprint` therefore use `crop_land_mask_smooth` (blur-then-threshold,
  radius follows `cam.k`), and `PLATE_STYLE` warns below hd 6°.
- `paint_sepia` is its own painter for the same reason; it does not touch
  `paint_parchment`, which is frozen against the flow proofs.
- `ArchivePhotoCard` is licensed by what `assets/portraits` holds (Hirohito,
  Truman). A Korean War photograph needs its own PD/LOC row in
  `ASSET_LICENSES.json` before an episode can card it.

## Pilot 1 — Red Sea Europe–Asia cables (Hidden Networks)

Recorded 2026-11-10 KST / Asia/Seoul. Built on the frozen ready-branch modules (`scenes.py` → `Network` / `BasemapStyle` / `KineticTrail` / `Stamp` / `ExplosionGlow` / `CurvedArrow` / `plan_glides`). Stopped after this pilot; Black Sea wheat and Bir Tawil were not started.

| Item | Choice | Notes |
|---|---|---|
| Playlist | Hidden Networks | Beat pattern: full corridor → pinch / land bridge → cut a node → Africa bypass → close pull-out |
| Builder | `pilots/red-sea-europe-asia-cables/scenes.py` | `compile_story` always loads the full landing-city graph, so the pilot instantiates `Network(nodes, links)` directly |
| Basemap | `satellite` | Infrastructure story; parchment reserved for history / exploration (`HARVEST_SPEC` presets) |
| Cut | `jeddah` at t=28.5 s | Fails `suez–jeddah` and `jeddah–djibouti`; `cape_town–lisbon–london` stays live |
| Geometry | Sea-only polylines via `searoute` + NE marine/open-ocean vias (Red Sea, Suez Canal, Med, Atlantic Africa bypass) | Not TeleGeography cable shapefiles (CC BY-NC-SA, not harvested). QC `CABLE_SEA`: interior land_frac ≤ 0.02 after 60 km landing exemption. |
| Mute | Egypt, Saudi Arabia, Yemen, Djibouti, Eritrea, Sudan | `faction_fill=False`, `mute=True`, `orthogonal=True` |
| QC | `modules.qc.check_clip` | 0 blocking; max pan 0.352 H/s, max zoom 39.7 %/s |
| Deliverable | `pilots/red-sea-europe-asia-cables/out/` | 1080×1920 mp4 @ 30 fps CRF 20, 6 stills at 3.75 / 11.25 / 18.75 / 26.25 / 33.75 / 41.25 s, plus `contact_sheet.jpg` |
| Captions | KineticTrail white fs=80 at y=1288, one or two lines (~18 chars/line) | Approved label / ref4 caption spec (72–88 px, 67% H). Key phrases from `script.md` / `sources.json` (Europe to Asia; Over 90% of / Europe–Asia capacity — locked TeleGeography capacity claim, not “90% of data”; Through the Red Sea; Via the Suez Canal; Cables cut near Jeddah; Detour around Africa — no unverified km figure; One narrow sea). Pre-render caption sheet + completeness/claim/shot check runs before the encode (`modules.caption_review`, `pilots/CHECKLIST.md`). Continuous windows cover every still. Jeddah cut uses approved place-label callout (white 60 px, stroke 8). |
| Traveler | glowing data pulse | `Network(traveler='pulse')` — no plane icon. Procedural soft_disc, no new sprite. |
| New assets | none | No new third-party files. Claims recorded in `sources.json`; licences in `ASSET_LICENSES.md` § Pilot 1 |

Fact sources (claims only, not geometries): TeleGeography Mauldin 2024-01-17 (90 % Europe–Asia capacity on Red Sea cables); BBC 2024-02-26 citing HGC (~25 % Asia–Europe traffic affected in Feb 2024 faults); TeleGeography follow-up on AAE-1 / EIG / SEACOM-TGN faults.

### Dateline wrap in `legacy_a` (flow t4 seam)

The approved flow t4 still had a horizontal smear at x ≈ 0.88–1.0 W, y ≈ 0.38 H: a near-360° FOV made `x1` exceed the mercator width, and the no-wrap `int()` crop repeated Kamchatka’s last column across the ocean. `_crop_basemap_legacy_a` now tiles in X (keeping isotropic `k` and truncating `int()` resize/paste) and `crop_land_mask` uses `np.mod` on X in the `legacy_a` path. Other module stills are unchanged; flow t4 is a deliberate improvement (`QA/drift/flow_t4_seam_before_after.jpg`).

