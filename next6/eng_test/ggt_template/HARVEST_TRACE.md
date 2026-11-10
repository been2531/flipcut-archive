# HARVEST_TRACE

One row per technique observed in any reference used for this factory pass.
A row without an implementation is a failure, not a "later".
Do-not-harvest observations are filled as `NOT HARVESTED` plus the QC rule that forbids them.

Proof frames live under `QA/harvest_proof/` (extracted from the 10 s module demos after the post-fix render). Side-by-side sheets are `QA/<module>_vs_ref.jpg`.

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
- **Demo frame** is the factory proof, not the reference.

---

## Harvestable techniques (must be implemented)

| # | Technique | Ref + timestamp | Implementation | QC rule | Demo frame |
|---|---|---|---|---|---|
| 1 | CAM_TILT_ROLL — signed mid-glide bank, opposite next glide, cap so corners stay filled | ref4 hook 0.17–7.83 s median +4.09 °/s; city 8.50–14.33 s −6.94 °/s; Unified spec C-roll | `core.plan_glides` / `core.glide_roll` / `GLIDE_ROLL_MAX_DEG=8` / `core.crop_basemap` (oversample → rotate → center-crop) | `CAM_ROLL`, `BANK_CAP` | `QA/harvest_proof/camera_t4.0.jpg` (banked dive, no black corners) |
| 2 | DIVE_THROUGH — world/region → city-scale glide, no whip, settle before graphics | ref4 7.90–8.28 s Nagasaki street dive; master H3 crash-zoom; GGT Spain `f3DnZlduEoE` `dive_zoom_through=3` | `core.plan_glides` key `dive_through=True`; story beat focus; `demo_camera` second key | `DIVE_THROUGH`, `CAM_SMOOTH` | `QA/harvest_proof/camera_t9.2.jpg` (landed city frame after the dive) |
| 3 | MUTE_OUTSIDE — surround desaturated/dimmed, subject stays saturated, ocean also muted | ref4 2.2–5.1 s (`f_0025` ~t=4 s) outside `#242424`; LAYOUT river mute; GGT Diomede `kBR3Wi-fmns` `f_0020`; GGT Brazil cloud-mute `_t8ujQL3xnY` `f_0025` | `boundary.mute_outside` / `boundary.MuteOutside` (desat=0.90, dim=0.48, ocean included) | `MUTE` path via heatmap/network `NETWORK_MUTE`; outline 3–5 px in `mute_outside` | `QA/harvest_proof/heatmap_t4.0.jpg` and `QA/harvest_proof/network_t4.0.jpg` |
| 4 | TARGET_RINGS — 2–3 concentric gold rings, date grows beside them | ref4 8.0–11.0 s (`f_0055` ~t=9 s) gold `#CAA736`, outer ~360 px, stroke ~8 px | `extras.TargetRings` (`outer_px=360`, `stroke=8`, `RING_GOLD=(202,167,54)`); `heatmap` default rings; `timeline.format_date` placed beside the geo point | `TARGET_RINGS` | `QA/harvest_proof/label_t4.0.jpg`, `QA/harvest_proof/camera_t9.2.jpg` |
| 5 | FACTION_TINT — saturated political fill, white outline, terrain still reads, no ocean paint | ref4 t=28 s (`f_0169`) Manchuria `#A30002` / USSR `#A1A21B`; GGT Spain `f3DnZlduEoE` `f_0012` terracotta/blue; GGT Märket `o4-ZkUMD0eQ` `f_0035` red vs green; GGT US `p5DfhG_DKSk` `f_0008` real outline | `boundary.FactionTint` / `boundary.fill_rings` palette `FILL_CRIMSON=(163,0,2)`, `OUTLINE_WHITE=(242,238,234)`; rings from `data/ne_rings.json` | `FACTION_TINT` (clip/IoU via land-clip + `NE_RINGS`) | `QA/harvest_proof/boundary_t4.0.jpg` |
| 6 | FRONT_STEAMROLL — opposing marker rows on a real border, attacker advances ≥ 2 s | ref4 28–37 s (`f_0169`) rising-sun vs solid discs ~50 px | `boundary.FrontLine` (`marker_d=50`) + `boundary.Steamroll`; `rising_sun_pin` / `solid_pin` / `pins_along_border` | `FRONT_STEAMROLL`, `PIN_SIZE` | `QA/harvest_proof/boundary_t4.0.jpg` (pins) and `QA/harvest_proof/boundary_t6.8.jpg` (steamroll + hatch) |
| 7 | POST_LAND_CHAIN — graphics start after the glide settles (+0.20–0.80 s) | Bible Part 5 (57 GGT videos); ref4 rings then date ~0.5 s later; Unified C10 settle 549–833 ms; GGT Spain settle_delay_ms=833 | `story.instantiate_modules` schedules extras at `beat.t0 + 0.25`; Timeline `a=` first key (no date during the glide) | `POST_LAND` | `QA/harvest_proof/camera_t4.0.jpg` (no date chrome mid-glide) vs `QA/harvest_proof/camera_t9.2.jpg` (date after land) |
| 8 | CAM_REACT_DIVE — camera zooms at the spoken noun / cut / year flip | ref4 16.33–17.83 s, 46.67 s Hirohito, 56.67 s surrender | `core.apply_reacts` `zoom_log` / `dive` on `cam_reacts`; Network cut and Timeline year change emit reacts | `CAM_REACT`, `CAM_REACT_DIVE` | `QA/harvest_proof/network_t6.8.jpg` (Alexandria cut + camera move) |
| 9 | SEQUENTIAL_LIGHTUP — polygon lights at the frame the route crosses it | Bible M1 (`9Xvc6tkRSVc`, `r4BuA9MNq3E`); ref4 steamroll is the war cousin | `flow._head_ll` / `flow._seq_lightup` / `flow._SEQ_REGIONS`; paints `boundary.country_rings('Egypt')` when the head enters the Red Sea box | `SEQ_LIGHTUP` | `QA/harvest_proof/flow_t6.8.jpg` |
| 10 | NODE_WEIGHT + CUT_HOLD — 90–130 px glow nodes; cut links go red-dashed and hold ≥ 1.2 s | Bible M2; parent Network QC; NEXT3 “4 Cables Cut” | `network.draw` `node_d` 90–130 (default 110); cut → red dashed `_dashed` on=16 off=10; `CUT_HOLD` duration | `NODE_WEIGHT`, `CUT_HOLD`, `DWELL` | `QA/harvest_proof/network_t4.0.jpg` (nodes) and `QA/harvest_proof/network_t6.8.jpg` (cut) |
| 11 | CHOICE_FORK — two branches visible together (Suez vs Cape / surrender vs occupation) | ref4 50–54 s dual white arrows; factory Flow already holds EIA Suez 4.8 vs Cape 9.3 | `flow.from_eia_data` `route_ids=['gulf_to_suez','gulf_to_cape']`; story twist | `CHOICE_FORK`, `SEA_ROUTE`, `VOLUME_BY_YEAR` | `QA/harvest_proof/flow_t4.0.jpg` |
| 12 | CURVED_THREAT — thick gold quadratic arrow, bulge > 0.15, travelling pulse | ref4 42–46 s yellow pincers stroke 18–28 px | `extras.CurvedArrow` (`bulge=0.22`, `stroke=22`, pulse after draw-on) | `CURVED_ARROW` (constructor + harvest API) | `QA/harvest_proof/label_t4.0.jpg` |
| 13 | COUNT_GRID — flat silhouette grid, n ≥ 12, never 3D people | ref4 18–24 s ~40 yellow soldiers; GGT US pop `p5DfhG_DKSk` `f_0015` count silhouettes; Bible Part 4 unit grids | `extras.CountGrid` + `_person` flat head+body | `COUNT_GRID`, `NO_3D_PEOPLE` | `QA/harvest_proof/label_t4.0.jpg` (lower-left grid) |
| 14 | PROHIBITION_STAMP — red circle-slash that stays for the hold | ref4 40.3 s ~180 px over handshake | `extras.Stamp` (`d=180`, spring pop) | `STAMP` | `QA/harvest_proof/label_t4.0.jpg`; story twist stages stamp (`data/story_suez_cape.json`) visible in `QA/harvest_proof/timeline_t4.0.jpg` |
| 15 | DATE_FLIP — full ordinal title (`August 9th, 1945`) in gold beside the rings; year-only keeps the red pill; no date during the glide | ref4 8.4 s / 28 s `August 9, 1945`; 58 s `August 15, 1945`; LAYOUT: we geo-anchor (deviation from ref3 top-centre pill, t885u) | `extras.format_date`; `timeline.draw` skip-before-first-key; gold `RING_GOLD` title grow 0.55 s | `DATE_FLIP` / timeline `PILL_HEIGHT` (year-only) + `DATE_CHROME` | `QA/harvest_proof/label_t4.0.jpg` and `QA/harvest_proof/camera_t9.2.jpg` |
| 16 | MEDALLION_PAIR — angular octagon, thin neutral grey border, greyscale PD bust, gold name pill, dual ~0.25 W | ref4 t=20 s (`f_0121`) Hirohito `#A10312` / Truman `#096DB9`; ref3 LAYOUT circle/octagon + charcoal tag overlapping the rim; ref2 photo card | `extras.Medallion` `shape='octagon'` copying `anim.faction_medallion_sprite`; portraits `hirohito_dress_uniform.jpg`, `truman_loc_1945.jpg` (LoC PD) | `MEDALLION_OCTAGON`, `MEDALLION_SIZE` | `QA/harvest_proof/label_t6.8.jpg` (also t=4.0); story close stages the pair in `QA/harvest_proof/timeline_t9.2.jpg` |
| 17 | KINETIC_SENTENCE — yellow 3–8 word chrome line, mid-frame, above the caption band | ref4 hook ~6 s, twist 24–26 s, closer 72 s “History is never what they taught you” | `extras.KineticTrail` (`fs=40`, `RING_GOLD`/`GOLD`, `ay = min(ay, 1288)`) | `KINETIC`, `CAPGAP` | `QA/harvest_proof/label_t4.0.jpg` and `t6.8` |
| 18 | CLOSE_PULLOUT — last beat hd ≥ 1.8× previous, glide ≥ 0.75 s | ref4 70.50–73.00 s Asia+Australia pull-out; Dimension A end zoom-out | `story.compile_story` close focus; `plan_glides` | `CLOSE_PULLOUT` | `QA/harvest_proof/timeline_t9.2.jpg` (story close) |
| 19 | CHOKE_CALIPER — opposite-coast ticks + one big number off the line, rotation 0 | NEXT3_V12 / V13_8 / BATCH5 (`14 KM GAP`, `29 km`, `3.8 KM`); lesson an | `extras.Caliper` / `flow._maybe_caliper` (Hormuz `39 km`); label offset 32 px | `CALIPER` | `QA/harvest_proof/flow_t4.0.jpg` |
| 20 | LIBRARY_PROP — natural-colour travelling ship on the highlighted sea route | ref4 16–26 s US carrier; GGT Brazil `_t8ujQL3xnY` `f_0025` travelling ship on dashed Cape route; user t947–t949 library sprites | `flow.draw` `_ship_on` cargo library sprite | `ICON_MOTION_MEANING` | `QA/harvest_proof/flow_t4.0.jpg` |
| A | Orthogonal network layers — E–W colour 1, then N–S colour 2 delayed 0.80 s | Bible M2 | `network.draw` (`orthogonal=True`): E–W `CYAN`, N–S `AMBER`, N–S stagger +0.80 s | `ORTHOGONAL_NET` | `QA/harvest_proof/network_t4.0.jpg` |
| B | Shockwave / ExplosionGlow | ref4 ~62 s mushroom/starburst; heatmap Cairo fire `#E27B2B` at t=4 s (`f_0025`) | `extras.ExplosionGlow` (`#E27B2B` soft disc + 12 rays); heatmap hero bloom | `EXPLOSION_GLOW` | `QA/harvest_proof/heatmap_t4.0.jpg` |
| C | FlagPin — national / rising-sun pin on the map | ref4 16 s, 50 s, 58 s flag pins; ref4 t=28 s rising-sun discs | `extras.FlagPin` → `boundary.rising_sun_pin` (japan) or `solid_pin` (other); FrontLine uses the same sprites | `FLAG_PIN`, `PIN_SIZE` | `QA/harvest_proof/label_t4.0.jpg` (center pin) and `QA/harvest_proof/boundary_t4.0.jpg` (border row) |
| D | RoadSign GOOD CHOICE / BAD CHOICE | ref4 ~48 s two-panel choice sign | `extras.RoadSign` (yellow over crimson panels, pole) | `ROAD_SIGN` | `QA/harvest_proof/label_t6.8.jpg` |
| E | Detached floating polygon / shape-drop | Bible M3 / TYPES.md `Shape(drop)` | `extras.ShapeDrop` (NE ring filled and offset in screen space, white outline) | `SHAPE_DROP` | `QA/harvest_proof/boundary_t4.0.jpg` |
| F | Cross-section / inset comparison card | COMPARE.md item 6 (Eiffel / Burj vs depth) | `extras.InsetCard` (title + up to two name/figure rows) | `INSET_CARD` | `QA/harvest_proof/timeline_t6.8.jpg` (EIA 2024 card; figures from the story’s published EIA volumes) |
| G | Stacked glass stat pills, left margin, ≤ 3 | Bible Part 4 | `extras.StatPills` (chrome, word + one figure each, max 3) | `STAT_PILLS`, `CLUTTER`/`NUMBERS` (chrome, not map labels) | `QA/harvest_proof/timeline_t6.8.jpg` |
| H | Diagonal red hatch forbidden zone | Bible H3; NEXT3 Tibet / forbidden-zone sheets | `extras.HatchZone` (diagonal crimson lines clipped to NE rings) | `HATCH_ZONE` | `QA/harvest_proof/boundary_t6.8.jpg` |
| I | Living motion (bob / pulse / ring spin) on factory drawables | lesson al / `LIVING`; ref4 rings and medallions breathe | `core.live_float` used by medallions, flag pins, explosion; rings/arrows pulse | harvest API requires the helpers; motion is in the draw path | `QA/harvest_proof/label_t4.0.jpg` |
| J | Caption band kept clear; kinetic chrome sits near 67 % H (1288) | ref4 median caption y ≈ 1288 (67 % H), size 72–88 px; engine `CAP_Y=1400` is not rewritten here | `extras.KineticTrail` clamps `ay ≤ 1288`; factory does not own karaoke captions | `CAPGAP` | `QA/harvest_proof/label_t6.8.jpg` (kinetic above the caption band) |
| GGT-1 | Real political polygons (admin-0 / admin-1), not kite hulls | GGT Spain `f3DnZlduEoE` `f_0012`; US `p5DfhG_DKSk` `f_0008`; Märket `o4-ZkUMD0eQ` `f_0035`; ref4 t=28 s Manchuria/USSR | `boundary.country_rings` / `nile_subject_rings` load `data/ne_rings.json` (Egypt 464 pts, Nile 315 pts, NE 10m simplify 0.01°) | `NE_RINGS` | `QA/harvest_proof/boundary_t4.0.jpg`, `QA/harvest_proof/heatmap_t4.0.jpg` |
| GGT-2 | Fine sea grid + caliper-clear sea route (smooth Cape dashed path) | GGT Brazil `_t8ujQL3xnY` `f_0025` dashed green Cape route; factory SEA_ROUTE | `searoute.STEP=0.25` (cache `/tmp/ggt_factory_ocean_0p25deg.npy`); `flow` land_frac gate | `SEA_GRID`, `SEA_ROUTE` | `QA/harvest_proof/flow_t4.0.jpg` |
| GGT-3 | Gold historic meridian | GGT Brazil `_t8ujQL3xnY` `f_0010` gold Tordesillas line | `extras.Meridian(lon, dashed=False, col=RING_GOLD, stroke=6)` | `HARVEST_API` (`extras.Meridian`) | `QA/harvest_proof/meridian_solid.jpg` |
| GGT-4 | Dashed date-line / one-side political line | GGT Diomede `kBR3Wi-fmns` `f_0020` dashed date-line + one-side mute | `extras.Meridian(lon, dashed=True)` plus `boundary.MuteOutside` | `HARVEST_API` | `QA/harvest_proof/meridian_dashed.jpg` |
| GGT-5 | Large Title-Case country / place labels, rotation 0 | GGT Spain `f3DnZlduEoE` `f_0012` huge white labels; ref3 ≈60 px Title Case, 0° tilt (LAYOUT) | `modules.labels.propose` + `flush`; WORDS ≤ 3, 1 figure, ROT = 0 | `WORDS`, `NUMBERS`, `CLUTTER`, `ANCHOR`, `ROT` (no `tilt_label`) | `QA/harvest_proof/network_t6.8.jpg` (node name on the cut) |
| GGT-6 | Two-colour split / opposing faction fills | GGT US pop `p5DfhG_DKSk` `f_0008`/`f_0015` 20/80 two-colour split; Märket red vs green; ref4 crimson vs USSR yellow | `boundary.FactionTint` named palette (`japan`, `ussr`, `usa`, `amber`) — call once per ring set; FrontLine opposing pin colours are the war-map split | `FACTION_TINT` | `QA/harvest_proof/boundary_t4.0.jpg` (crimson Egypt + opposing pin colours) |
| EXIST-1 | Legal glides ≥ 0.55 s (target 0.75–1.85 s) | Unified spec / MOTION.md all primary refs (GGT O96 glide_dur etc.) | `core.plan_glides` `GLIDE_MIN` | `GLIDE` | any demo glide, e.g. `QA/harvest_proof/camera_t4.0.jpg` |
| EXIST-2 | CAM_SMOOTH pan ≤ 0.35 H/s, zoom ≤ 40 %/s, accel ≤ 1.2 H/s² | MOTION medians vs factory caps (do not raise to match ref4 peaks) | `core` `PAN_CAP`, `ZOOM_CAP`, `PAN_ACCEL` | `CAM_SMOOTH` | all seven demos (QC `n_block=0`) |
| EXIST-3 | HOLD_DRIFT small pan, no hold zoom | Unified C; GGT hold_ratio typically ~1.00–1.09 | `core.apply_hold_drift`; `HOLD_ROT_DEG_S` in legal band | `HOLD_DRIFT`, `HOLD_ZOOM` | `QA/harvest_proof/label_t4.0.jpg` (held city frame) |
| EXIST-4 | One persistent Flow, year/highlight keys, no redraw | Story EIA 2023→2024 | `flow.FlowRoutes` + `year_at` / `highlight_at` | `FLOW_REDRAW`, `VOLUME_BY_YEAR` | `QA/harvest_proof/timeline_t4.0.jpg` |
| EXIST-5 | Heatmap clipped to land (never paint ocean) | LAYOUT river/terrain rule; ref4 fill stays on land | `heatmap.draw` + `boundary.fill_rings` land clip | `HEATMAP_SEA` | `QA/harvest_proof/heatmap_t4.0.jpg` |
| EXIST-6 | Label house rules (≤ 3 words, 1 figure, ≤ 3 labels, safe clamp, no leaders) | LAYOUT vs GGT ribbons; user t881u / t892u | `modules.labels` | `WORDS`, `NUMBERS`, `CLUTTER`, `SAFE_AREA`, `EDGE`, `OVERLAP`, `DWELL` | `QA/harvest_proof/network_t6.8.jpg` |
| EXIST-7 | Story roles hook → build → twist → close, modules actually instantiate | TYPES.md / FACTORY.md | `story.compile_story` / `call_module` reading `beat['modules']` | `STORY_MODULES`, `STORY_EXTRAS`, `STORY_VALIDATE` | `QA/harvest_proof/timeline_t4.0.jpg` (rings/stamp) and `t9.2` (medallions) |
| EXIST-8 | Hook 1.7× fly-in sized so ease peak stays in cap | MOTION hook grammar | `plan_glides` hook key | hook peak check inside `CAM_SMOOTH` | `QA/harvest_proof/camera_t4.0.jpg` |
| EXIST-9 | Network mute + faction backdrop, no cyan edge stubs | parent Network QC (thin cables / stubs) | `network.draw` default `mute=True`, Egypt crimson fill, skip traces < 14 px, no head ellipse | `NETWORK_MUTE` | `QA/harvest_proof/network_t4.0.jpg` |
| REF3-1 | Charcoal name pill overlapping the lower medallion rim, gold Title Case | ref3 LAYOUT name tag; ref4 t=20 s | `extras.draw_medallion` / copied octagon sprite name pill | `MEDALLION_OCTAGON` | `QA/harvest_proof/label_t6.8.jpg` |
| REF2-1 | People shown as a portrait badge, not a floating headshot | ref2 LAYOUT “photo card”; ref3/ref4 medallions | `extras.Medallion` (octagon is the factory form — circle remains template-only `Person()`) | `MEDALLION_SIZE` | `QA/harvest_proof/label_t6.8.jpg` |
| REF1-1 | Surroundings muted so a subject ribbon/river/country reads through real imagery | ref1 `O96MiXxXz6k` LAYOUT river treatment; primary GGT pack | `boundary.mute_outside` + NE subject rings (Nile admin-1 union) | `NE_RINGS`, heatmap clip | `QA/harvest_proof/heatmap_t4.0.jpg` |
| REF1-2 | Geo-anchored labels (nothing floats) | LAYOUT rule 1; user t885u vs ref3 top-centre year pill | Timeline geo-anchors the date; `labels.propose` requires a point | `ANCHOR`, `DATE_CHROME` | `QA/harvest_proof/label_t4.0.jpg` |

## Observed but not harvested (forbidden)

These rows are filled on purpose: the implementation is `NOT HARVESTED`, and the QC rule is what keeps them out of the product.

| # | Technique | Ref + timestamp | Implementation | QC rule | Demo frame |
|---|---|---|---|---|---|
| X1 | Esri / Google Earth 3D tiled basemap, copied satellite grain | ref4 attribution; GGT Tibet `yCNSI_EUDow`, Darien `ulmKClgP85g`, Dingo `iZS0b9U9UPs` often live-action or GE 3D | **NOT HARVESTED** — stay on EOX S2-2016 / Blue Marble / Natural Earth via `core.build_mercator` / `crop_basemap` | `NO_ESRI_TILES` | `QA/harvest_proof/camera_t4.0.jpg` (factory mercator, not GE tiles) |
| X2 | Raise `ZOOM_CAP` above 40 %/s or `PAN_CAP` above 0.35 H/s to match ref4 peaks | ref4 published peaks exceed factory caps | **NOT HARVESTED** — copy dive *shape*, stretch duration | `CAM_SMOOTH` (`ZOOM_CAP`, `PAN_CAP`) | any demo (QC `n_block=0`) |
| X3 | Hold-zoom ratio > 1.22 | lesson ah; some GGT holds (Märket `hold_ratio_max=1.674` is ref behaviour we do not copy) | **NOT HARVESTED** | `HOLD_ZOOM` (ratio ≤ 1.22) | `QA/harvest_proof/label_t4.0.jpg` |
| X4 | Tilted country ribbons / along-the-line slanted labels (4–6°) | ref1 GGT pack LAYOUT (O96 etc. Title Case ribbon tilted 4–6° or italic −25…−35°) | **NOT HARVESTED** — user ROT / t881u; labels stay 0° | `NO_TILTED_LABELS`, `ROT` | `QA/harvest_proof/network_t6.8.jpg` (upright type) |
| X5 | Leader lines / anchor dots | seen on some master-sheet callouts; user t892u forbids | **NOT HARVESTED** | `NO_LEADER_LINES` | factory labels have no leaders (any label proof frame) |
| X6 | Coggnize watermark | ref2 / ref3 / ref4 channel bug | **NOT HARVESTED** | `NO_COGGNIZE_WM` | all factory frames (no watermark) |
| X7 | Whip-blur transitions | published `whip_blur=0` on ref4; some GGT entrance_styles count `flash_or_whip` | **NOT HARVESTED** | `NO_WHIP_BLUR` | `QA/harvest_proof/camera_t4.0.jpg` (legal glide, no whip) |
| X8 | 3D people counts | Bible count grids in other channels use 3D figures; house rule = flat silhouettes | **NOT HARVESTED** as 3D — `extras._person` is a flat head+body | `NO_3D_PEOPLE`, `COUNT_GRID` | `QA/harvest_proof/label_t4.0.jpg` |
| X9 | Hammer-and-sickle (or any copyrighted emblem) as a faction mark | USSR side in ref4 uses yellow land + discs, not a copied emblem (we still call this out) | **NOT HARVESTED** — pins are geometric (`rising_sun_pin` = red disc + white rays; `solid_pin` = disc) | `NO_HAMMER_SICKLE` | `QA/harvest_proof/boundary_t4.0.jpg` |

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
