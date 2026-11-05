# GGT_UNIFIED_SPEC — one merged rule set for the GlobeFlip GGT template

Written 2026-11-05 KST. This doc merges:
- **OLD**: the 10-29 analysis. That is `next6/GGT_MASTER_ANALYSIS_AND_EXPANSION_PIPELINE.md` (57 GeoGlobeTales Shorts, Dimensions A–E, lessons ah–ap), `next6/GGT_PIPELINE_MASTER_SHEET.jpg`, `next6/ref/`, `research/mcs/data_*.json` (the 1,305-Shorts study), `TYPES.md`, `LAYOUT.md` and `COMPARE.md`.
- **NEW**: this round's measurements. That is `MOTION.md`, `motion/*.json` and `ggt_template/refs_metrics.json`: 14 refs, 10 from GeoGlobeTales, at least 3 per type.

Each rule is tagged by source: **[USER]** (owner ruling, with ticket), **[OLD]** (prior analysis) or **[MEAS]** (measured this round).
**Precedence when sources disagree: USER > MEAS > OLD.** Every rule marked *blocking* is enforced by `scenes.py check` (pre-render) and/or `refmeasure.py ours` (video, ggt_build `refgate` stage). Thresholds live only in `ggt_template/refs_metrics.json` (`thresholds`, `thresholds_by_type`), and the checker reads them from there. QC_RULES.md lists each rule once and points here.

Notes:
- `next6/ref/` (refplates.png, f0sheet.png, ours.png) holds references for other formats (crypto, life-hack and egg-character Shorts). It contains no map-camera evidence, so nothing from it is used here.
- The master sheet confirms what is already in the doc: steady holds, staged reveals, and its 5 gates.

## 1. Camera: glides and holds are separate things (like with like)

| # | rule | value | source | enforced |
|---|---|---|---|---|
| C1 | Never mix travel and explanation. The camera either **glides** (travel) or **holds** (explanation). | – | OLD Dim A, confirmed by MEAS (ref hold zoom median 0.275 %/s vs glide 16.3 %/s, GGT group) | `anim.cam_segments` splits every episode (centre pan > 0.06 H/s or zoom > 6 %/s, runs merged across ≤ 0.15 s) |
| C2 | A hold must not zoom > 22 % (max/min scale). | ratio ≤ **1.22** | USER lesson ah ("@GeoGlobeTales Steady Hold Discipline", 2026-10-27; old `geo_template/preflight.py` [camera-hold-zoom] L129-143), MEAS agrees (ref hold-ratio p90 median 1.05; worst type 1.13) | **blocking** HOLD_ZOOM (pre-render, every hold from 1.4 s to end−0.5 s) + HOLD_ZOOM_VIDEO (video p90) |
| C3 | Hold breathing: near-still, barely perceptible | drift **1 %/s, cap 6 %** (hold ratio ≤ 1.06 by construction) | MEAS overrides OLD: ref hold zoom median **0.275 %/s** (GGT), hold-ratio p90 median 1.05; OLD Dim A allowed ≤ 1.12 and round 1 used 4 %/s, which in the built video masked real entrances (frame-diff never settled). OLD 1.12 stays only as an upper bound. | `engine.DRIFT` / Alaska `render.DRIFT` (rate 0.01, cap 0.06) |
| C4 | A still camera during a hold is **correct**. "Static" is judged by graphics, not by the camera. | camera-still / moving-share are **info only** | USER lesson ah + steering ("STATIC reconciled"), supersedes round-1 STATIC cam (t899u). MEAS: ref holds are steady. | info in refs_metrics `info` |
| C5 | Glide duration | ≥ **0.55 s** (blocking); target 0.75–1.85 s | OLD lesson ak / Dim A; MEAS GGT glide median 1.59 s | **blocking** GLIDE |
| C6 | Glide speed must reach the refs: glide zoom and glide pan medians ≥ **0.6 ×** the per-type ref glide median. | see §4 | USER t899u ("≥ 0.6 × per-type median"), applied like with like per steering. MEAS medians below. | **blocking** SPEED (pre-render `anim.glide_speed_check`, video `refmeasure.gate`) |
| C7 | A glide starts 0.05–0.12 s after the previous sentence, follows a min-jerk S-curve with a bell altitude arc for long moves, and lands before the place word. | – | OLD Dim A | engine `cam_at` (quintic ease + `far` altitude bulge), scene key timing (`end(L)+0.05`) |
| C8 | Follow-pan: during a route/arrow draw, the camera tracks the head (k = 0.65 path, 0.45 arrow), crossing the antimeridian the short way. It never pushes a visible place out of the wide frame (k is halved, quartered, or the follow is dropped). | – | OLD TYPES.md route ("camera follows the head") + COMPARE.md; MEAS pan_follow/min 2–7 | `anim.follow_heads` + `_follow_frames_ok` |
| C9 | Wide multi-place frames: every visible geo marker stays inside x 85..995, y 180..1360 at start+0.2 s, mid and end−0.15 s of its life whenever that moment is in a hold. | – | USER lesson ai | **blocking** WIDE_CLIP |
| C10 | Text during fast moves: refs land entrances *after* the move settles. | settle 549–833 ms; entrances-in-glide vs chance 0.34–0.97 (< 1 means avoided) | MEAS | labels in glides are pinned by `anim.pin_safe`; entrances come from word sync (§3), which lands after the glide |
| C11 | No hold-zoom "legs" to fake speed | – | USER lesson ah. The round-2 `drift_legs` experiment was removed. | – |

## 2. Living motion: no frozen sticker

| # | rule | value | source | enforced |
|---|---|---|---|---|
| L1 | Every key actor on screen ≥ 2.2 s (prop, badge, person, loop ring, arrow, route, shape) must visibly change between start+0.45 s, mid and end−0.2 s, with the actor drawn alone at a fixed camera. | MAD ≥ 0.05 at 270×480 | USER lesson al, OLD Dim B | **blocking** LIVING (`anim.living_motion_check`) |
| L2 | Icons/flags float (6 px, 3 incommensurate tones) and sway (±2°). Props bob (6 px) and breathe. | – | OLD Dim B (dy 6 sin, rot 2 cos, scale 2.5 %) | `anim.live_float`, host draw_el |
| L3 | Rings rotate a highlight segment and pulse ±3 %. Arrows carry 2 travelling pulses. Shapes get an outline sweep. Badges get a gloss sweep. | – | OLD Dim B (travelling pulses, rotating reticles, highlighter sweeps) | `anim.live_glint`, `anim.live_ring_r`, `anim.gloss_sweep` |
| L4 | Word-synced staged reveal: sub-elements enter on their spoken nouns, 0.55–1.40 s apart. | snap ±40 ms lead | OLD Dim B/C, USER t900u (word sync) | `anim.snap_to_words` + BEAT_SYNC |
| L5 | A hold must not go without a new entrance (or a glide) for longer than the limit. | per type ≤ ref median `hold_no_entrance_s`; a type may never be looser than the GGT group (2.665 s) | MEAS (like with like: the ref metric counts only entrances and glides, not hold drift), USER t901u (GGT is the primary copy bar) | **blocking** HOLD_EMPTY (pre-render) + HOLD_EMPTY_VIDEO |
| L6 | Entrance rate ≥ ref median, and keyword sync share within ±80 ms ≥ 0.70 | per type | USER t900u/t901u, MEAS | **blocking** BEAT_SYNC / BEAT_SYNC_VIDEO |

## 3. Text and layout (unchanged, already in the template)

The following come from USER rulings and OLD LAYOUT.md (sizes from ref OCR). All are blocking; see QC_RULES.md.
- ≤ 3 labels, ≤ 1 big number, ≤ 3 words per label: t875u, OLD lesson ao "max 3 text groups"
- DWELL, CHURN: t893u
- CAPGAP 77 px, SPACING, EDGE, SIZE: t880u/t881u
- ZONES, ANCHOR: t885u
- no leader lines or dots: t892u
- ROT: t881u
- REGION_MARK: t899u
- META_URL: uploader rule

Round 2 adds `anim.pin_safe`, which clamps geo/on()-anchored sprites into the safe zone during moves (MEAS C10).

## 4. Measured reference values (refs_metrics.json, 14 refs; recomputed 2026-11-05 KST)

Method: refmeasure.py.
- **Optical flow:** LK + affine-partial at 6 Hz on 270×480. Glide frames are those with zoom > 5 %/s or origin pan > 0.05 H/s, in runs ≥ 0.3 s; hold frames are the rest.
- **Entrances:** frame-diff p98 peaks ≥ 1.8 × the local median.
- **Pan metric:** it is the origin translation, so it includes zoom-induced shift. The pre-render `anim.cam_sim` mirrors this exactly.

Per-type medians:

| type | n | glide zoom %/s | glide pan H/s | glide s | hold zoom %/s | hold ratio p90 | hold no-entrance s | entr/10s | settle ms | entr-in-glide vs chance | all-frame zoom | all-frame pan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| size | 3 | 13.68 | 0.138 | 0.83 | 0.25 | 1.117 | 3.33 | 3.66 | 583.0 | 0.67 | 3.78 | 0.073 |
| people | 3 | 9.04 | 0.075 | 0.83 | 1.36 | 1.131 | 7.17 | 2.28 | 833.0 | 0.34 | 3.45 | 0.036 |
| borders | 3 | 16.69 | 0.123 | 1.83 | 0.86 | 1.043 | 2.5 | 2.16 | 549.0 | 0.77 | 11.85 | 0.089 |
| why | 6 | 16.345 | 0.131 | 1.42 | 0.43 | 1.116 | 3.845 | 2.495 | 566.0 | 0.75 | 10.27 | 0.087 |
| route | 3 | 19.34 | 0.142 | 2.5 | 0.23 | 1.016 | 1.5 | 2.0 | 649.0 | 0.97 | 7.41 | 0.112 |
| **GGT group** | 10 | 16.345 | 0.14 | 1.585 | 0.275 | 1.05 | 2.665 | 3.165 | 566.0 | 0.75 | 8.05 | 0.097 |

Thresholds the checker enforces (`thresholds_by_type`; an episode uses its declared `episode.json type`):

| type | glide zoom ≥ | glide pan ≥ | hold zoom ratio ≤ | hold no-entrance ≤ | entrances ≥ /10 s |
|---|---|---|---|---|---|
| size | 8.21 | 0.0828 | 1.22 | 2.665 (capped at GGT) | 3.66 |
| people | 5.42 | 0.045 | 1.22 | 2.665 (capped at GGT) | 2.28 |
| borders | 10.01 | 0.0738 | 1.22 | 2.5 | 2.16 |
| why | 9.81 | 0.0786 | 1.22 | 2.665 (capped at GGT) | 2.495 |
| route | 11.6 | 0.0852 | 1.22 | 1.5 | 2.0 |
| ggt (no type) | 9.81 | 0.084 | 1.22 | 2.665 | 3.165 |

Disagreements resolved:
- **(a) Round-1 STATIC cam ≤ 3.33 s / moving ≥ 0.76** was derived from all-frame flow. The refs reach it only through glides, and it pushed us into hold zoom. USER lesson ah wins: it is now info only.
- **(b) Round-1 "zoom median ≥ 0.6 × all-frame median"** compared glides plus holds with glides plus holds. Under the GGT grammar, our holds are steadier than the refs' (correct), so all-frame medians are not like with like. The speed gate now uses glide frames only: MEAS plus the steering.
- **(c) Round-1 gfx-still limit (people 1.33 s)** counted any camera move as "graphic". Re-measured like with like as `hold_no_entrance_s`. People refs (History on Maps) hold up to 7.17 s, but the GGT group (USER t901u primary bar) caps it at 2.665 s.
- **(d) OLD glide 0.75–1.85 s vs MEAS glide median 0.83–2.5 s by type.** OLD stays the target; the blocking floor is OLD lesson ak's 0.55 s.

## 5. Sound, licences, build (unchanged)

- **SFX:** OLD Dim E plus `anim.sfx`.
- **Licences:** ASSET_LICENSES.md/json (t868u). Commercial-safe only; refs are technique-only, never their assets.
- **Build:** one build at a time under nice (box rule).

## 6. ICON_QUALITY: premium icons only (USER t911u, 2026-11-05 KST; merges OLD lesson ap "polygon-box ban")

| # | rule | source | enforced |
|---|---|---|---|
| I1 | Icons must be refined, not simple: layered or 3D-shaded, one consistent key light (top-left), soft contact + ambient shadows, subtle gloss, framed badges/medallions. No flat clip-art or plain primitives. | USER t911u, OLD lesson ap | review + I2 |
| I2 | Every prop/badge/route icon must be on the premium whitelist (`ASSET_LICENSES.json` `icon_quality: premium` for 3D-rendered props, `premium_medallion` for flat licence-clean flags that are only drawn through `anim.premium_medallion`). Rejected: `anim.icon_sprite` primitives, string route icons (`PathProp('ship')`), `cartoon:` clip-art and emoji. | USER t911u | **blocking** ICON_QUALITY (`anim.icon_quality_check`) |
| I3 | Flags render as premium medallions: bevelled silver rim with keyline, cloth folds + vignette, inner shadow, gloss, 2-layer drop shadow. | USER t911u | `anim.premium_medallion` (engine/Alaska `badge_sprite`, `flag_badge`) |
| I4 | New icons are our own generated assets (GenerateImage on green screen, no reference assets) or PD/CC0/CC BY, added to ASSET_LICENSES first (sha1). | ASSET_LICENSES rules | LICENCE (validate) |

Current whitelist: 12 premium props (raw_*, including the new `egypt/raw_ship.jpg` felucca that replaced the primitive ship; `raw_sun` is **retired** per t884u and rejected) and 9 premium-medallion flags.

## 7. Lessons: which were already in the template, which were ported

- **Already present:** text rules (t875u–t893u), REGION_MARK, BEAT_SYNC, word snap, the white die-cut sticker keyline, props bob/breathe, LICENCE and META_URL.
- **Ported in round 2** (from `geo_template/preflight.py`):
  - lesson ah HOLD_ZOOM
  - lesson ai WIDE_CLIP (it caught a real follow-pan bug: the Bering arrow head was interpolated the long way round the globe)
  - lesson ak GLIDE
  - lesson al LIVING (it caught frozen loops, arrows, shapes and badges)
  - lesson ap as ICON_QUALITY (with t911u)
- **Changed:** STATIC cam became info only; SPEED became glide-only; STATIC gfx became HOLD_EMPTY.

## 8. Implementation notes (round 2)

- **HOLD_EMPTY (pre-render)** resets only on real entrances: `anim.real_starts()` = scene elements + speech bubbles, *excluding* the scheduler's invisible BEATS (they would have hidden empty holds). It also resets on glides. The message carries `from {t}s`, so separate gaps are not merged. Limit `hold_no_entrance_max_s` per type, capped at the GGT value 2.665 s (t901u: GGT is the primary bar).
- **HOLD_EMPTY_VIDEO (refgate)** uses the same metric on the built mp4 (frame-diff entrance peaks; ±0.4 s around each; glides count as motion).
- **Debug:** `python3 scenes.py starts T0 T1` lists entrances after word-snap and declutter.
- **Follow-pans** (`anim.follow_heads`) unwrap longitude across the antimeridian and are only applied if every visible geo anchor stays inside the WIDE_CLIP frame (k = 1, 0.5, 0.25, else skipped).
