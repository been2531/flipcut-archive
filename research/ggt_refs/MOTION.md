# Motion / region-mark / beat-sync study (t899u / t900u / t901u)

Date: 2026-11-05 KST. Method: `tools/measure_motion.py`.
Never invent numbers — every figure below is from that run (`motion/MOTION_RAW.json`, per-video `motion/<tag>.json`).

## Method
- **Camera:** OpenCV optical flow (affine partial) on frames 6 Hz apart, 270×480. `moving` = zoom > 1 %/s **or** pan > 0.02 screen-heights/s (same cut as `tools/measure.py`). A *camera move* = one contiguous moving run. `moves_per_10s` = n_runs / duration × 10.
- **Graphic entrances:** frame-diff at 10 Hz (p98 local change peak, same detector as `anim/events.py`). Style heuristic from local mean vs p98: `snap_pop` / `draw_or_wipe` / `flash_or_whip` / `soft`.
- **Longest still:** longest contiguous run with `moving=False`. Longest no-graphic: longest run with neither camera moving nor a local entrance within 0.4 s.
- **Region marks (approx):** place names from captions (`*.en.json3`) or our `tts/words.json`, via a fixed toponym regex. A mention counts as marked if a local entrance falls within 1.0 s. **This under-counts refs** (many fills are slow / already on screen); visual inspection of sheets shows refs mark named places with fills, outlines, pins or stickers. Our blocking bar is therefore **every narrated place** (scene audit), not the noisy approx share.
- **Beat sync:** for each place mention, offset = nearest_entrance − word_onset (ms). Negative = graphic before the word.
- **ref3:** the downloaded `.mp4` returned 0 flow (codec). Remeasured from `anim/ref3_h264.mp4`.

## Per-video numbers (primary = 5 GeoGlobeTales)

| video | file | cam/10s | moving | zoom %/s med | pan H/s med | longest no-cam (s) | entrances/10s | longest no-gfx (s) | styles (pop/draw/flash) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| GGT O96 | `ref_O96MiXxXz6k.mp4` | 2.17 | 0.947 | 14.71 | 0.143 | 0.67 | 3.17 | 0.67 | 12/6/1 |
| GGT b-2l | `ref_b-2lOYwi9q8.mp4` | 0.57 | 0.991 | 11.85 | 0.089 | 0.17 | 2.50 | 0.17 | (see json) |
| GGT mB1U | `ref_mB1U5W8nwTg.mp4` | 2.36 | 0.679 | 3.78 | 0.073 | 4.83 | 3.48 | 4.50 | |
| GGT v-LJ | `ref_v-LJaB8y438.mp4` | 1.81 | 0.846 | 8.69 | 0.086 | 6.50 | 1.38 | 5.83 | |
| GGT yMpl | `ref_yMplWGXdA3Q.mp4` | 3.18 | 0.838 | 14.75 | 0.150 | 3.50 | 2.17 | 3.50 | |
| ref2 Coggnize | `ref2_sBbMTPhw91U.mp4` | 2.83 | 0.751 | 1.45 | 0.046 | 2.88 | 1.69 | 2.88 | |
| ref3 Coggnize | `anim/ref3_h264.mp4` | 3.30 | 0.827 | 1.42 | 0.028 | 1.83 | 1.14 | 1.50 | 0/7/2 |
| **ours Alaska before** | `motion/ours_alaska_cur.mp4` | 1.43 | 0.708 | 2.12 | 0.013 | **8.83** | 3.24 | **8.83** | |
| **ours Spain before** | `motion/ours_spain_cur.mp4` | 1.99 | 0.796 | 1.46 | 0.009 | 3.17 | 4.55 | 2.67 | |
| **ours Egypt before** | `motion/ours_egypt_cur.mp4` | 1.91 | 0.766 | 1.90 | 0.011 | **5.50** | 4.15 | 4.67 | |

GGT style totals across 5: snap_pop 56 %, draw_or_wipe 35 %, flash_or_whip 8 %.

## GGT medians, first pass (`tools/measure_motion.py`; superseded for gating by refmeasure.py values in §Thresholds and §After)

| metric | GGT median | ours Alaska | ours Spain | ours Egypt | gap |
|---|---:|---:|---:|---:|---|
| cam moves / 10 s | **2.17** | 1.43 | 1.99 | 1.91 | Alaska low |
| moving fraction | **0.846** | 0.708 | 0.796 | 0.766 | all low |
| zoom %/s median | **11.85** | 2.12 | 1.46 | 1.90 | **~6× too weak** |
| pan H/s median | **0.089** | 0.013 | 0.009 | 0.011 | **~8× too weak — almost no pans** |
| longest no-camera (s) | **3.50** | 8.83 | 3.17 | 5.50 | Alaska/Egypt over |
| entrances / 10 s | **2.50** | 3.24 | 4.55 | 4.15 | at/above (keep) |
| longest no-graphic (s) | **3.50** | 8.83 | 2.67 | 4.67 | Alaska/Egypt over |

### How refs move (visual + numbers)
- **Zoom pushes** toward the subject on the spoken place (O96, yMpl zoom med 14 %+).
- **Follow-pans** along routes / borders (pan med 0.09 H/s).
- **Slow drift on holds** so the frame never freezes (longest still median 3.5 s; b-2l never sits > 0.2 s).
- **Graphic entrances** land as snap-pops (icons/stickers ~0.25–0.4 s overshoot) or stroke draw-ons / fills; one graphic hands to the next (line draws → icon travels → label grows from the end). Inspect frames: `motion/inspect/ref_O96_22.jpg` (dashed Wallace line + animal stickers), `ref_mB1U_21.jpg` (clean map waiting for the next snap).

### Ours before (visual)
- Hook holds the same Alaska framing for ~8–9 s with portraits already up (`motion/inspect/alaska_5.jpg`, `alaska_8.jpg`) — busy stickers, **static camera**.
- Drift exists (`engine.DRIFT rate=0.045`) but is below the 1 %/s optical-flow bar, so it reads as frozen.
- Pan is near zero: camera keys jump then sit; no follow-pan along routes.
- Some narrated places are text-only (Egypt Damietta / Rosetta / Desert = `Label` without a ring/fill). Labels alone are not a region mark.

## Catalogue: transitions, entrance styles, icons, type coverage (t900u / t902u; numbers from `ggt_template/refs_metrics.json`)

Transition counts per move segment (`refmeasure.py` classifier: push-in / pull-out / follow-pan / whip blur / dive-zoom-through / hard cut):

| ref | group | types | push-in | pull-out | follow-pan | whip | dive/zoom-through | hard cut | snap_pop | draw/wipe | flash/whip | entrances/10s |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ref_O96MiXxXz6k | ggt | borders, why | 4 | 3 | 2 | 0 | 3 | 2 | 9 | 4 | 4 | 2.83 |
| ref_b-2lOYwi9q8 | ggt | borders, why | 1 | 0 | 3 | 0 | 1 | 0 | 18 | 1 | 0 | 2.16 |
| ref_mB1U5W8nwTg | ggt | why, size | 3 | 3 | 3 | 0 | 7 | 4 | 8 | 11 | 8 | 3.6 |
| ref_v-LJaB8y438 | ggt | borders, why | 2 | 2 | 7 | 0 | 1 | 2 | 9 | 7 | 3 | 2.01 |
| ref_yMplWGXdA3Q | ggt | why | 2 | 4 | 3 | 0 | 9 | 2 | 7 | 8 | 6 | 3.5 |
| ref2_sBbMTPhw91U | cog | why | 1 | 2 | 3 | 0 | 2 | 2 | 0 | 2 | 5 | 1.97 |
| ref3_Fbc6mTjcDqg | cog | people | 4 | 3 | 9 | 0 | 8 | 6 | 1 | 4 | 13 | 2.28 |

- **Direction (GGT):** the main move is the **dive / zoom-through** (globe → region → closer, 21 across 5 refs), then follow-pans (18) and push-ins (12). Hard cuts are rare (10) and come at chapter changes. No whip blur was detected, so GGT does not use whip pans. Our template matches this: `CAM` place-to-place keys give dive + follow-pan, hold drift gives push-in / pull-out, and `Flash` is kept only for chapter hard cuts.
- **Entrance style / duration:** final detector, GGT totals: snap_pop 49 %, draw_or_wipe 30 %, flash 20 % (first pass: snap_pop about 56 % (sticker or icon scale pop of about 0.25–0.4 s with overshoot), draw_or_wipe about 35 %, flash about 8 %). Snap pops are sticker or icon scale pops of about 0.25–0.4 s with overshoot; draw/wipes are stroke draw-ons or fill wipes of about 0.4–0.8 s. Ours: `anim.env` back-spring 0→110→100 % in 0.25 s (kept equal to the refs; a 0.18 s / 114 % test pushed bboxes into CAPGAP/UI and was reverted). **Handoff:** a line draws, the icon arrives at the line end, then the label pops beside it. Every new beat triggers a new entrance; nothing sits alone for more than about 3.3 s.
- **Keyword offset on refs:** json3 captions are timed per segment, not per word, so ref offsets are coarse (−1.6 s to +1.2 s; GGT median -20.0 ms with the final detector). They are **not** used as the bar. The BEAT_SYNC offset bar (0–80 ms before the word, ±80 ms tolerance) comes from t900u and is measured on our own word-level TTS timings.
- **Region marks:** refs mark a named place with fill, outline, sticker-on-place or ring. The caption-based approx share (GGT median 0.23) under-counts visual marks, so the bar is **every narrated place gets a marker** (REGION_MARK).
- **Icon quality (visual check, `motion/inspect/ref_O96_30b.jpg` vs `motion/inspect/our_props.jpg`):** GGT stickers are photoreal cut-outs with a **thick white die-cut outline** and a soft drop shadow. Our props (glossy3d-v1, our own generation, licence-clean) have as much or more detail, shading and depth, but **lacked the white die-cut stroke**. Fix: `prop_sprite` now adds a white die-cut outline of about 2.2 % of width over the shadow (`motion/inspect/prop_sticker_test.jpg`). No icon needed redrawing. The detail/shading bar is met, and the stroke is now copied.
- **Type coverage (5 types):** borders 3, why 6, **size 1 (mB1U), people 1 (ref3), route 0**. Size, people and route have fewer than 2 references. More references are needed for those (none downloaded, per t902u).
- Judgment items for future references live in `ggt_template/REF_REVIEW_CHECKLIST.md` (batch bot review).

## Thresholds derived (blocking — QC_RULES.md)

Copy the GGT medians; do not loosen. These values are written automatically by `ggt_template/refmeasure.py medians` into `refs_metrics.json.thresholds`, and engine.py and the ggt_build `refgate` stage read them from there. Also blocking: moving_frac ≥ 0.761 (0.9 × GGT median 0.846). Note: the first-pass script `measure_motion.py` gave 3.5 s; refmeasure (finer still-run edges) gives 3.33 s. **Graphic-entrance detector (final):** frame-diff p98 peaks ≥ 1.8 × the rolling median over ±3 s (floor 25), min gap 0.35 s. A global-median threshold let long waving flag fills and textured zooms hide every pop (Alaska 1.56 vs 3.24/10 s). A camera-compensated variant was tested and rejected: the globe projection is not a similarity transform, so the residual stayed high (Egypt 2.23). The final detector re-measured all refs, giving GGT medians entrances 2.83/10 s and no-graphic 2.33 s.

| rule | fails when | threshold | source |
|---|---|---|---|
| **STATIC** (camera) | stretch with no camera motion | **> 3.33 s** | GGT median longest_no_camera_s (refmeasure recompute) |
| **STATIC** (graphic) | stretch with no camera motion and no graphic entrance | **> 2.33 s** | GGT median longest_no_graphic_s (refmeasure recompute) |
| motion definition | “moving” | zoom > **1 %/s** OR pan > **0.02 H/s** | same as measure.py / this study |
| **REGION_MARK** | a narrated place/region in `lines.json` (episode `places` list or auto toponyms) has no geo marker (Loop / CountryFill / FlagFill / OutlineDraw / FillWipe / Person-over-country / geo Badge) visible while it is narrated | missing marker | refs mark named places (visual); approx share under-counts |
| **BEAT_SYNC** rate | graphic entrances / 10 s (scheduler at check; video at refgate) | **< 2.83** | GGT median entrances_per_10s |
| moving share (refgate) | video share of moving frames | **< 0.761** | 0.9 × GGT median 0.846 |
| **BEAT_SYNC** offset | keyword-tied entrance offset from word onset | outside **[-80, +80] ms** (target: 0–80 ms before the word) | t900u; refs land on the spoken word |

Camera target (scheduler, not a separate hard fail beyond STATIC): moving_frac ≥ 0.80, zoom median during moves in the ref band, and follow-pans on route/place changes so pan median approaches 0.09.

## After (final builds 2026-11-05 10:30–10:39 KST; refmeasure.py, same method as refs; before = motion/ours_*_cur.mp4)

| metric | GGT median | Alaska before → after | Egypt before → after | Spain before → after |
|---|---:|---:|---:|---:|
| cam moves / 10 s | 2.16 | 1.43 → **2.72** | 1.91 → **1.75** | 1.99 → **3.12** |
| moving share | 0.846 | 0.708 → **0.866** | 0.766 → **0.824** | 0.796 → **0.822** |
| zoom %/s median | 11.85 | 2.12 → **4.63** | 1.9 → **3.73** | 1.46 → **2.56** |
| pan H/s median | 0.089 | 0.013 → **0.026** | 0.011 → **0.022** | 0.009 → **0.015** |
| longest no-camera (s) | 3.33 | 8.67 → **2.33** | 5.33 → **2.0** | 3.0 → **0.83** |
| longest no-graphic (s) | 2.33 | 1.83 → **1.83** | 3.0 → **2.0** | 2.67 → **0.83** |
| entrances / 10 s (video) | 2.83 | 4.67 → **2.85** | 5.89 → **3.5** | 4.97 → **3.97** |
| mark share (approx, caption-based) | 0.18 | 0.65 → **0.5** | 0.69 → **0.5** | 0.65 → **0.65** |
| BEAT_SYNC word sync (±80 ms) | t900u bar 0.70 | 64/67 = 0.955 | 42/45 = 0.933 | 57/59 = 0.966 |
| scheduled entrances / 10 s | 2.83 | 7.78 | 5.73 | 6.67 |
| refgate blocking | 0 | 2 → 0 | 2 → 0 | 1 → 0 |

Open gaps vs the copy bar, reported rather than hidden:
- **Zoom and pan speed are still 2.5–4.5× below the GGT median.** Stronger hold drift pushed geo labels into CUT / CAPGAP on close-ups, so readability won. Next step: bigger place-to-place dive keys rather than hold drift.
- **No follow-pan transitions** in our videos (refs: 18 across 5). Camera pans only between places.
- The approx mark share fell (caption-based estimate). REGION_MARK on word timings shows 0 unmarked narrated places in all 3 episodes.

Sheets: `layout/ours/BA_motion_{alaska,egypt,spain,metrics}.jpg`. Clip: `anim/BA_motion_alaska_64-73.mp4` (9 s; before has an 8.67 s camera still at 68.3 s).

## Implementation map
- `engine.apply_drift` / `ensure_cam_motion` — hold zoom drift (rate 0.10, close-up ×0.35); push keys inserted when the simulated OF is still for > 0.75 × limit (2× motion margin). Alaska render.py also retargets colliding drift keys and alternates push / base (hook fix).
- `anim.snap_to_words` / `schedule_beats` — snap pops/draw-ons to word onsets (0–80 ms before); keep entrance rate ≥ refs_metrics threshold (2.83/10 s); chain handoffs.
- `anim.region_mark_check` + episode `places` — Loop/fill required while the place is spoken.
- `engine.check` / Alaska `scenes.py check` — STATIC (cam 3.33 s, gfx 2.33 s from refs_metrics.json, OF thresholds), REGION_MARK, BEAT_SYNC.
- Episode scenes: add rings/fills for text-only narrated places (Egypt Damietta/Rosetta/Desert; any other misses the checker finds).
- `ggt_template/refmeasure.py` — `ref` / `medians` / `ours`; writes `refs_metrics.json`; `ggt_build` stage `refgate` (blocking). Judgment-only items: `ggt_template/REF_REVIEW_CHECKLIST.md`.
