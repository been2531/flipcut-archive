# Replica gaps (orig vs ours), round 2 (passes 5–6, 21 Oct 2026 17:15–18:35 KST)

## Metric
- **v2 (`gap2.py`, new):** grain is masked first (median 5 and blur 1.2, 180x320). It gives three separate scores per second, and gap2 is their mean (0 = identical):
  - **struct:** 1 − tolerant edge F1 (edges within 3 px count as matched).
  - **colour:** Cb/Cr difference of 20-px block means, divided by 20.
  - **tone:** luma difference of block means, divided by 40.
- **v1 (`compare.py`):** kept for continuity.
- The v2 metric caught a pass-5 regression that v1 averaged away: shot D had lost its territory fills in an edit.

| shot | p4 struct/colour/tone/**gap2** | p6 (final) |
|---|---|---|
| A sat 0–19.8 | .439/.525/.605/**.523** | .421/.506/.634/**.520** |
| B 19.8–34.6 | .435/.270/.236/**.314** | .401/.268/.237/**.302** |
| C 34.6–41.3 | .341/.264/.233/**.279** | .291/.256/.225/**.257** |
| D 41.3–49.2 | .450/.293/.236/**.326** | .371/.269/.205/**.281** |
| F 49.2–63.3 | .423/.273/.219/**.305** | .382/.259/.192/**.277** |
| G 63.3–67 | .555/.243/.199/**.333** | .536/.225/.191/**.317** |
| H sat 67–73 | .440/.327/.317/**.361** | .389/.265/.308/**.321** |
| **all** | **.373** (v1 .529) | **.354** (v1 .508) |

Per-pass mean gap2:

| pass | gap2 |
|---|---|
| p4 | .373 |
| p5 | .393 (regression: shot D fills lost) |
| p6 | .365 |
| p6b | .356 |
| p6e | **.354** |

The worst seconds are still the wide satellite ones (7–11 and 15–17 s).

## TOP PRIORITY: layout QC (`geo_template/qc_kit.py`, `qc.py`, reports in `qc/`)
- **How it works:** each element (text, icon, line, caption) is rendered alone, giving its alpha mask and bbox.
- **Flags:**
  - Text overlap: the text mask dilated 8 px, intersected with any other element.
  - Size below the original: 41 references measured on the original (`measure.py`, `qc/measure_*.jpg`), with ±10% tolerance in the hold state.
  - Outside the safe box: l .05 / r .95 / t .065 / b .80. This is allowed only while an element is entering, exiting or zooming (motion test per 0.25 s, width and height).

Flag spans per run:

| run | spans |
|---|---|
| b0 (pass 4, 4 fps) | overlap 34, margin 13 |
| p5a | big 15, overlap 15, margin 15, small 3 |
| p5f | 0 |
| final at 10 fps, first try | overlap 14, margin 2, small 4 |
| **final (p6d/p6e, 10 fps, 731 frames)** | **0** (19 allowed margin spans for entering/zooming elements) |

- Reports: `qc/final_summary.md`, `final_flags.json`, `final_bboxes.json`.
- Before/after crops (orig | p4 | p6): `qc/fixes_before_after.jpg`.

Fixes made at 10 fps:
- The two French Guiana labels no longer crossfade into each other.
- The label and the 4,225 mi measure clear before the COLONIALISM stamp. The stamp moved up to 0.45 so it no longer hits the caption.
- The Monaco label was moved down 14 px, clear of its pulse.
- PORTUGAL is split around the zooms at 46.2–47.6, 53.35–54.75 and 57.45–58.2, so it never sweeps through a caption or icon.
- The battle flags are now screen-anchored. Before, the 53.2–54.2 zoom flung them off-screen.
- The BRITISH GUIANA leader ends before DUTCH GUIANA fades.
- Earlier, in p5:
  - Labels resized to the original's px heights, with auto-placed offsets and leaders (`place.py` → `qc/placement.json`).
  - Hard cuts: `clip_to_shots`.
  - Props scaled to the measured sizes.

## Requested gaps: before → after
1. **Globe camera.**
   - Added `K.GlobeEpisode(globe=[(t,g)])` with curvature 0…1: orthographic at 1, flat at 0, and a continuous "unroll" in between, which gives the globe→flat zoom. It includes limb darkening, an atmosphere rim/halo, stars and polar fill. The flat frame (base + map actors) is resampled, so overlays stay registered.
   - Finding: the original's 16.5 s frame does not fit any isotropic globe. A 6-landmark fit gives ~126 px rms for every g, so their wide shots are a stylised flat map, not a visible globe.
   - The replica therefore uses subtle curvature (g .15 at 15.6–18.25 and 67–67.6, easing to 0 by 19.75 and 68.4) and keeps the frame filled.
   - A stronger g (.3–.45) looked wrong: a visible disc and Antarctica bulging.
   - Shot A zoom was refitted (8.7–11.45 s at s 1450 instead of 1260).
2. **Grade.**
   - `ggt2` = per-class (sea/land) per-channel CDF match fitted on 13 frames (`gradefit2.py`).
   - Sea mean went from [25,68,76] to the original's [21,72,89].
   - Flat-map fills were re-measured: Spain (196,118,34)→(172,98,23), Portugal (37,112,5)→(33,100,4). They now land on the original's (163,93,22) and (34,97,7).
   - Colour score: .346 → .328 overall, .525 → .506 in the sat shots.
3. **Props.** v2 illustrated icons with outline, two-tone shading, highlight and drop shadow (galleon2, caravel2 with flag, columbus2, fists, dust2, mosquito2, euro2, passport2). FlagChar can be angry, talking or wear a party hat.
4. **Serif font.** `fontfit.py` scores ink-IoU against crops of the original: Playfair Display SC Bold for map lettering (x-condensed 0.66) and Regular for 1493 (0.74). IM Fell, used in p4, ranked 22nd.
5. **Labels and captions.**
   - Label offsets: measured and auto-placed (QC above).
   - Caption onsets (`captime2.py` + `capfix.py`): 61 of 89 chunks were re-timed by 0.05–0.35 s. Confident visual onsets win; otherwise the whisper first-word start plus the calibrated lead (+0.03 s) is used. Before the fix, the confident onsets were off by a mean of 0.128 s.
   - Map fix: the Guianas are unclaimed (beige) from 41.3 s, as in the original.
6. **Music and SFX.**
   - Music tempo went from 91 to **88.2 bpm** (mixer `tempo` = 0.9665).
   - `sfxmatch.py` matches each event to the original's hi-band onset and picks the closest library variant by residual spectrum, within the same sound family. It retimed and revoiced 8 of 43 events (mostly pop→click). The rest showed no clean onset in the busy mix.

## Still open
- Wide satellite shots: the original's stylised projection (anisotropic) and its mosaic texture.
- Prop art is still vector, not hand-painted.
- Voice timbre (Supertonic).

## Pass 7 — wide satellite shots (19:50 KST)
**Finding:** the original's wide shots are a flat Web-Mercator map with **camera roll** (in-plane rotation, up to ~±15–20°), not a globe and not a different projection (projections.py fits: no roll-free projection explains the landmarks). 8.5–11 s ≈ lon 3.7 / lat 49.0 / s≈1790 / roll +14°; 16 s ≈ lon −38.9 / lat 7.6 / s≈496 / roll −18.6°.
**Method:** `widefit.py` / `widefit_run.py` register every 0.25 s of the original to the world texture by land/sea mask (polygon-rasterised land mask, coarse-to-fine search over lon, lat, scale, roll); `widekeys.py` accepts a fit only if it clearly beats the current camera (cost < 0.85·cur and < 0.25), median-smooths it and writes `fit/wide_keys.json`. The episode swaps those keys in and uses a roll track (`GlobeEpisode(roll=…)`); globe curvature is off when wide keys exist. Run 69.75–73 is skipped (`WIDE_SKIP`) because it made gap2 worse. `widefit2.py` (flag pixels excluded) confirmed the 10 s fit.
**Grade:** per-mosaic LUTs were fitted (`gradefit3.py`). A leave-one-out test showed only the guy8 LUT helps, so the default grade is `ggt3b` = ggt2 + guy8 LUT.
**Flags/labels (shot A):** the original's flags float about 55 px above the map (a sweep of lift and scale picked lift 55, scale 1.0). The flags are muted and warm with a thin edge (`tex_tint`, `edge_w`/`edge_a`). Labels now sit above their dots, as in the original, and are drawn after all cut-outs (`label_late`), so a later flag can no longer hide a label (it used to hide "France" at 7.7 s). Bigger labels (×1.15) were tried and rejected by the size QC.
**Numbers (gap2, lower is better):** 7–11 s 0.660 → 0.352; 15–17 s 0.641 → 0.182; 0 s 0.493 → 0.220; 67–72 s all better. Whole-video mean 0.354 → 0.296, no second worse by >0.01 (table: `qc/wide_gap_table.md`; sheet: `qc/wide_before_after.jpg`). Layout QC p7final at 10 fps: 0 flags (only the allowed margin spans while elements move).
**Still differs:**
- 7–7.7 s: the original's flags look larger than the land under them and the frame sits slightly wider and further left; our camera is a little tighter.
- 15.5 s: the original already shows the "6,220 mi" measure and a bolder French Guiana label; ours appears later.
- Shot H (70–72 s, gap2 ≈ 0.40–0.45): the original texture is softer and its sea darker and flatter; our high-res mosaic shows rivers and shelf ridges. Softening the guy8 mosaic did not help: those frames come from other layers.
- Labels in shot A are the same size as the QC references, but the original's look heavier (bolder weight and shadow).
- The texture source differs (the original's land is smoother and more uniform green-brown), so struct ≈ 0.3–0.4 remains in the shot-A frames.

## Pass 9 — destreak (user feedback 19:57 KST: faint vertical streaks on the satellite map)
**Cause (measured, not tile seams):** (1) the GGT LUT grade (`ggt2`/`ggt3b`) has a steep curve in dark blues, so it amplifies the source mosaics' JPEG 4:2:0 chroma blocks (8/16-px blocks that line up in columns) and the faint bathymetry ridges in the sea; (2) on land, the EOX Sentinel-2 cloudless world mosaic (`world4`) carries near-vertical swath stripes that the grade also lifts. Seams between tiles/layers, mip-mapping, the roll resampling and grain were checked and ruled out (no column-periodic energy at tile edges; streaks are present in the graded mosaic PNG itself).
**Fix (shared renderer, opt-in, cache-keyed):** `mapr3.set_preclean(...)` runs `preclean()` on each mosaic *before* the LUT grade: edge-aware chroma deblock (σ 4, ice/snow/cloud excluded), sea-only normalised smoothing of Y/Cb/Cr (polygon sea × blue-water colour, light shelf water and ice excluded so coasts stay sharp), bounded FFT wedge notch for near-vertical stripes on land only (±18°, |ΔY| ≤ 8, never on ice/snow), ±0.5 LSB dither against banding. Cache file names carry `PRECLEAN_VER` (v4), so episodes without `set_preclean` are byte-identical. A first version (pass 8) left pink/green stripes on Greenland/Antarctic ice (LUT acting on tiny luma shifts in near-white); v4 excludes bright low-saturation pixels, which removed them.
**Detector:** `geo_template/streak_qc.py` — luma horizontal high-pass (x − 9-px box) → 41-row vertical box (keeps only vertically coherent structure) → RMS over strict open-water pixels (eroded to the filter support so coasts/captions/labels cannot leak in); same on natural land (`vl`). CLI compares against a reference video per 0.5 s.
**Numbers (2 fps, sea v, lower = cleaner):** pass 7 median 0.706 (p90 0.846), **pass 9 0.240 (p90 0.496)**, original 0.489 (p90 1.058). Flags vs original: p7 18 half-seconds → **p9 0**. Land `vl` 1.61 → 1.68 (original 1.37; this metric is dominated by real terrain texture, the visible swath stripes over North America at 16.5 s are gone — see crops). gap2 whole-video mean 0.2955 → 0.295, no second worse by > 0.01. Layout QC p9 at 10 fps: 0 flags (21 allowed margin spans while elements move, same as p7).
**Artifacts:** `qc/destreak_before_after.jpg` (orig | pass 7 | pass 9 at 0.3/12.5/67.5/16.5 s, normal + 4× contrast, with scores), `qc/streak_p7.json`, `qc/streak_p9.json`, `cmp/replica_pass9_DO_NOT_UPLOAD.mp4`, `cmp/p9_gap2.json`.
**Still differs:** the original's sea is a little more textured than ours now (our median is below the original's); the ggt2 LUT still paints thin light-green fringes on some sea-ice edges (Antarctica, also in pass 7).

## Pass 10–11 — land swath seams (2026-10-21 KST)
- **Cause**: the "vertical lines" in the French Guiana close-up (~13.5–15 s, "known as French Guiana") and the Guiana ending (68–72.5 s) were Sentinel-2 cloudless **swath/mosaic seams on land**: long straight bands with different brightness/colour. The pass-8/9 sea destreak couldn't touch them, and the old high-pass streak score barely moved (1.61 → 1.68).
- **Pass 11 result**: gap2 0.296 (p9 0.295, no per-second regressions >0.01); layout 0 flags; land-seam max 6.9 (orig 5.6), residual flags 13.5/15.0/70.5/72.5 s are natural coast/forest edges.
- **Fix (mapr3 preclean v5)**: on layers that have the seams (`sam6`, `guy8`), land pixels (Natural Earth polygon land mask, 1.2 px feathered coast) are replaced by **NASA Blue Marble Next Generation** (GIBS WMTS, z8 ≈ 500 m, public domain; `maps3/bmng.py`). Its mean is shifted to the S2 land mean (`land_match=1.0`) so the fitted ggt3 LUT stays valid. Sea, coast and sediment still come from the destreaked S2. Europe/world layers keep S2: no seams there, and BMNG raised their colour gap.
  - pass 10 (BMNG on every layer, `land_match` 0.5): seams gone, but gap2 went from 0.295 to 0.311. The colour/tone regression was in Europe, 0–11 s.
  - pass 11 is the selected version.
- **QC**: `streak_qc.land_steps` v2 shears by ±24°, takes 61-row land-only block means of luma/chroma and the signed ±3 px step. It keeps columns where ≥6 blocks agree (≥70% projection) and scores the 3 strongest peaks above 5. Lflag fires when the score is >4 and > ref + 2.
  - On the screenshot frame (13.9 s): original 0.0, pass 7 27.3, pass 9 18.2, pass 10 2.5.
  - The residual pass-10/11 peaks of 4–6.5 are single straight coast/forest–savanna edges (checked with an overlay). The original reaches 5.6 on similar frames.
- **Evidence**: `qc/landseam_FG_before_after.jpg` (original | pass 9 | pass 10/11 at 13.9 and 14.2 s, with autocontrast land crops). `qc/streak_p10_v2.json`, `qc/streak_p9_v2.json`, `qc/streak_p11.json`.
