# MODULES_READY

Integrated on `box/ggt-factory-modules-ready` from A `aa69229` (`box/ggt-factory-modules`) and B `7e3b17b` (`box/ggt-factory-modules-b`).
All 8 Stage A copy modules are frozen at their approved commits. Telegram was not sent.

Proof frames: `ggt_template/QA/harvest_proof/<module>_copy_t<t>.jpg` (mirrored under `next6/eng_test/ggt_template/` when present).

| Module | Approved commit | Sources and licences | Proof frames |
|---|---|---|---|
| flow | `6783e9a` (hole/tone frozen; carried through `aa69229`) | Pexels clip 38883211 cloud plate (commercial-OK; `assets/clouds/LICENSES.md`). C1-smooth SDF hole in `extras.draw_clouds`. | `flow_copy_t4.0.jpg`, `flow_copy_t6.8.jpg` |
| camera | `92d1e52` | NASA BM + NE bathymetry stand-in (PD); GSI 全国最新写真（シームレス） PDL 1.0 for the t9.2 street plate (`assets/gsi/LICENSES.md`); Montserrat SIL OFL 1.1 captions. Street rings `RING_ORANGE=(210,168,48)`, gapped, outer 520/stroke 36 (clamped 480). | `camera_copy_t4.0.jpg`, `camera_copy_t9.2.jpg` |
| label | `aa69229` | Same GSI street plate (t4.0). Japan fill from Natural Earth 10m admin-0 (PD). CC0 Openclipart/FreeSVG rifle silhouette `assets/icons/props/soldier_rifle_oc.png`. USS Reagan cutout. Montserrat Black 900 + COPY_SHADOW. | `label_copy_t4.0.jpg`, `label_copy_t6.8.jpg` |
| heatmap | `aa69229` | BM + NE hillshade, `ColorGrade('grey_hill')` with land chroma≈0. Coast from buffered NE Japan (`japan_buffered_coast` 35 km / −12 km inset). Soft ~9 px grey-white `outline_style='thick'`. | `heatmap_copy_t4.0.jpg`, `heatmap_copy_t6.8.jpg` |
| network | `17e2c50` (code as of B tip `7e3b17b`) | BM + NE bathymetry stand-in (PD). Pacific-centred mercator wrap in `core.crop_basemap`. Montserrat SIL OFL 1.1 titles. | `network_copy_t4.0.jpg`, `network_copy_t6.8.jpg` |
| timeline | `6038728` (code as of B tip `7e3b17b`) | BM + NE stand-in (PD). Wikimedia Commons `File:Hammer_and_sickle.svg` (PD) at `assets/emblems/hammer_sickle.svg`. Kenney explosion/fire plates CC0 (`assets/blasts/LICENSES.md`). Montserrat SIL OFL 1.1 year flare. | `timeline_copy_t4.0.jpg`, `timeline_copy_t6.8.jpg`, `timeline_copy_t9.2.jpg` |
| boundary | `6f108ba` (code as of B tip `7e3b17b`) | Natural Earth 10m admin-0 and admin-1 (PD) for USSR / 1945 Manchukuo (Liaoning+Jilin+Heilongjiang + Xing'an/Hulunbuir + Rehe). Same PD hammer-and-sickle disc pins. | `boundary_copy_t4.0.jpg`, `boundary_copy_t6.8.jpg` |
| story | `7e3b17b` | GSI seamlessphoto PDL 1.0 for t4 (Nagasaki/Urakami). NE 10m admin-0/1 (PD) + BM stand-in for the t6.8 Manchukuo fill (`ref4_chartreuse` grade). Kenney CC0 blasts. Montserrat SIL OFL 1.1. | `story_copy_t4.0.jpg`, `story_copy_t6.8.jpg` |

See `ASSET_LICENSES.md`, `HARVEST_TRACE.md`, `assets/gsi/LICENSES.md`, `assets/clouds/LICENSES.md`, `assets/emblems/LICENSES.md`, and `data/street/LICENSES.md` for quoted terms. No Esri tiles. No Coggnize watermark in factory output.

## Drift check (2026-11-10 19:51 KST / Asia/Seoul)

`crop_basemap` is now per-module: `legacy_a` (no wrap, truncating `int()`) for flow/camera/label/heatmap; `wrap_b` (dateline wrap + `round()`, plus tilt) for network/timeline/boundary/story. `FactionTint` defaults follow the same split (`soft` vs `white`). A-mode `soft` outlines use the 6783e9a width/blur so flow tints do not pick up the later heatmap clamp.

B stills are compared to `QA/b_work/*_copy_t*.jpg` (the freeze-commit proofs). The older `QA/harvest_proof` copies on B from 16:51 KST do not match those freeze stills. A stills are compared to `aa69229` `QA/harvest_proof`. Story t4 uses a locked `copy_register` cam `[129.86245, 32.77295, 0.0175]` with zero hold-drift. Network t6.8 stores tilt=48, fov=28, north_clip_lat=72.

Bar: pixel-identical, or mean abs < 1 and |ΔSSIM vs that side's stored vs-ref SSIM| < 0.002.

Second pass (19:51 KST / Asia/Seoul): flow's parchment inputs were rebuilt and pinned. After cleanup the land-mask cache was gone and `/tmp/ne/ne_50m_land.shp` was missing, so `paint_parchment` silently used the chroma-ocean fallback; it then graded `NE2_HR_LC_SR_W_DR` because the preferred no-drainage raster at `/tmp/ne_rasters/NE2_LR_LC_SR_W.tif` was also gone. Official NE 50m land+lakes and NE2_LR (no drainage) were restored. A clean 6783e9a checkout with those inputs is pixel-identical to ready for both flow times. Flow t6.8 also matches the approved JPEG exactly. Flow t4 still differs from its own 6783e9a JPEG (mean 0.414, 15.8% pixels, max 104) even from that checkout — the original 4096 cache bytes are gone; this is what 6783e9a now produces from official NE sources. `crop_land_mask` is gated (`legacy_a` clip / isotropic `k` vs `wrap_b` dateline wrap + `axis_k`). The rebuilt `land_50m_s0.000_4096.png` and `merc_NE2_LR_LC_SR_W_4096.jpg` are pinned in `data/basemap_cache/`.

Label t6.8's 5.2% (mean 1.16) was the Hirohito circle and Truman octagon medallions, not the caption or the soldier grid (those were already identical). `draw_medallion` bobbed them with `hash(name) % 9`, which changes every process under PYTHONHASHSEED; Truman sat ~9 px lower than the approved still. Seeds are now pinned (Hirohito=8, Truman=0) so the JPEG is byte-identical to the aa69229 approved file. A pre-fix crop is in `QA/drift/label_copy_t6.8_pre_fix_portraits.jpg`. Three-panel sheets (approved / now / diff ×4) are in `QA/drift/`.

| Still | vs approved still | vs-ref SSIM now / stored | |ΔSSIM| | Verdict |
|---|---|---|---|---|
| flow t4.0 | mean 0.414, max 104, 15.8% | 0.8711 / 0.8727 | 0.0015 | WITHIN. Ready is pixel-identical to a clean 6783e9a checkout with the rebuilt NE2_LR + NE 50m land caches. The remaining residual vs the 17:15 JPEG is also present on that checkout (original 4096 cache bytes are gone). |
| flow t6.8 | identical | 0.8401 / 0.8401 | 0.000 | IDENTICAL to the 6783e9a approved JPEG after restoring NE2_LR + the land-mask cache. |
| camera t4.0 | identical | 0.6842 / 0.6842 | 0.000 | IDENTICAL |
| camera t9.2 | identical | 0.0683 / 0.0683 | 0.000 | IDENTICAL |
| label t4.0 | identical | 0.0661 / 0.0661 | 0.000 | IDENTICAL |
| label t6.8 | identical | 0.6010 / 0.602 | 0.001 | IDENTICAL. The 5.2% was PYTHONHASHSEED bob on the Hirohito/Truman medallions (seeds now pinned). Caption and soldiers were already unchanged. The 0.001 vs-ref delta is the stored rounding vs a fresh compare of the same approved JPEG. |
| heatmap t4.0 | identical | 0.6671 / 0.6671 | 0.000 | IDENTICAL |
| heatmap t6.8 | identical | 0.0658 / 0.0658 | 0.000 | IDENTICAL |
| network t4.0 | identical | 0.5221 / 0.5221 | 0.000 | IDENTICAL (locked cam `[-32, 12, 260]`) |
| network t6.8 | identical | 0.5872 / 0.5872 | 0.000 | IDENTICAL (locked cam `[164, -8, 210]` + tilt 48) |
| timeline t4.0 | identical | 0.5324 / 0.5324 | 0.000 | IDENTICAL (locked cam `[56.3, 33.1, 180]`; previous Δ −0.07 is gone) |
| timeline t6.8 | identical | 0.3604 / 0.3604 | 0.000 | IDENTICAL (locked cam `[66.3, 35.0, 20]`) |
| timeline t9.2 | n/a — no b_work approved file; pixel-identical to new t6.8 (same hold cam) | 0.3604 / (new pair) | — | Added to `VS_PAIRS` against `ref3_year_t8.jpg`. |
| boundary t4.0 | mean 0.684, max 254, 2.5% | 0.6087 / 0.609 | 0.0003 | WITHIN mean and ΔSSIM. B's own 7e3b17b code has the same ~1 px residual vs `b_work`. |
| boundary t6.8 | mean 0.899, max 255, 2.5% | 0.6085 / 0.6089 | 0.0004 | WITHIN |
| story t4.0 | identical | 0.0665 / 0.0665 | 0.000 | IDENTICAL (locked cam, rot=0) |
| story t6.8 | mean 0.899, max 255, 2.5% | 0.6085 / 0.6089 | 0.0004 | WITHIN (same residual as boundary t6.8; `b_work` files were byte-identical) |

Approved snapshot copies also live under `ggt_template/QA/approved_snapshots/` (`from_harvest_proof/{A,B}`, `B_bwork`, `freeze_timeline_6038728`).

## Pilot pre-render (permanent)

Caption and marker wording is settled before the full encode. The factory step is documented in `pilots/CHECKLIST.md` and implemented by `modules.caption_review`:

1. Review every Kinetic caption as a complete phrase, inside locked `sources.json` / `script.md` claims, matching its shot and narration line.
2. Write `out/caption_sheet.jpg` (caption + shot frame + narration) and `out/caption_review.json`.
3. Only then render the mp4 once.

A percentage must name the locked measure (this pilot: *Over 90% of / Europe–Asia capacity*, from TeleGeography’s Europe–Asia **capacity** claim — not “90% of data”). Unverified figures (for example a kilometre detour that is not in the sources) are rejected. Pilot `render.py` aborts the encode if the review fails.

## Headless episode CLI (Routinizer)

Episodes are data only. The folder contains `script.md`, `story.json` and `sources.json`. There is no per-episode camera/element Python. `story.json` lists shots (focus, caption, narration, modules) and, **per shot**, the HARVEST_TRACE techniques that fit that shot. Rows that do not fit are listed under `reference.not_applicable` with a one-line content reason.

The only AI step is writing those three files (batched). After that, Routinizer (or any host) runs the builder with no model:

```
cd /path/to/wt-ggt-factory-ready
python3 /home/box/routinizer/rz_loadgate.py run --timeout 7200 -- \
  python -m ggt_template.make_episode ggt_template/pilots/<slug>
```

Equivalent wrapper: `python3 scripts/make_episode.py ggt_template/pilots/<slug>`.

`--review` stops after the approval pack (no mp4 encode):

```
python3 /home/box/routinizer/rz_loadgate.py run --timeout 7200 -- \
  python -m ggt_template.make_episode ggt_template/pilots/<slug> --review
```

### Pipeline (in order)

| Step | Module | Output |
|---|---|---|
| Load-gate | `rz_loadgate` (yields to interactive bots; skip if `RZ_GATED=1`) | — |
| Narrate | `modules.narrate` — Supertonic 3 **M1 at 0.90x**, word timings | `out/tts/voice.wav`, `out/tts/timings.json` |
| Bind timings | `make_episode.bind_timings` — one story beat per narration line; cut on `cut.on_word` | retimed `story` beats |
| Compile | `modules.story.compile_story` — `plan_glides` + approved modules (`Network` subset/`sea_only`, `BasemapStyle`, captions, stamp, explosion, …) | in-memory plan |
| Caption review | `modules.caption_review` — complete phrases, locked claims, shot match; auto-attaches narration, otherwise aborts | `out/caption_sheet.jpg`, `out/caption_review.json` |
| REFERENCE_APPLIED | `modules.reference_applied` — 100% of **declared** HARVEST_TRACE rows must measure in the plan and stills; every other harvestable row is `not_applicable` with a reason | `out/reference_applied.json`, `out/reference_applied_sheet.jpg` |
| Shot list | `make_episode` | `out/shot_list.md`, `out/shot_list.json` |
| *(full run only)* Mix | `modules.narrate.mix_voice` / `loudness_to` — BGM about −19 dB under voice, SFX, −14 LUFS | `out/tts/mixed.wav` |
| *(full run only)* QC | `modules.qc.check_clip` | blocking findings abort |
| *(full run only)* Render + mux | ffmpeg + `modules.narrate.mux` | `out/<slug>.mp4` |
| Result | `make_episode` | `out/result.json` |

The builder is deterministic and idempotent (TTS sentences are reused when the line text is unchanged). Failures exit non-zero and send a short Korean ❌ via `/home/box/routinizer/notify_telegram.py` (no file paths or technical detail). Do not encode an mp4 to iterate captions or technique choices — use `--review`.

Network subset (links + `sea_only` searoute vias, mute countries, cut callout size/contrast, pulse traveler) lives in `modules.network.from_landing_data`, not in the episode folder. `compile_story` passes those kwargs through.

### story.json technique declaration

Each beat lists `techniques` (HARVEST_TRACE row ids that fit that shot). `reference.not_applicable` maps every unused harvestable row to a one-line reason tied to the content (for example, `16`: “No historical figure, so no medallion.”). The gate fails if a harvestable row is left undeclared, if a declared row does not measure within the module’s proof tolerance, or if the applied count is not 100% of the declared set.

## Regional base-map stack + front emblem + CountGrid clearance (2026-11-15)

Local worktree only (`box/ggt-factory-modules-ready`); no commit, no push, no MP4.

| Item | Before | After | Evidence |
|---|---|---|---|
| City-scale basemap | one 4096 px world mercator; `BASEMAP_RES` measured 20× (hd 8.4°) to **135×** (hd 1.25°) | `modules/basemap_region.py` regional stack: `korea_bm8` (NASA BlueMarble NextGeneration z8, PD) and `incheon_ls12` (NASA/USGS Landsat WELD 1999 z12, PD), built by `tools/prep_region_plates.py` | `BASEMAP_RES` now: 12 beats, worst `troops` hd 3.80° → **3×**, no WARN. Coastline from NE 10m admin-0 so it agrees with the overlays; `screen_ocean_mask` samples the plate (Wolmido is land, was sea) |
| `FrontLine.emblem` | accepted and ignored — `draw_front` always drew the ref4 rising sun (S09) | `emblem=rising_sun\|hammer_sickle\|star\|disc\|custom:<png>` (+`def_emblem`, `att_col`, `def_col`); a static front now shows the attacker mark on row 1, the defender on row 2 | `QA/front_emblem_proof.jpg` (8 renders), new `FRONT_EMBLEM` gate measures the drawn pixels against a plain disc |
| `CountGrid` vs stat card | the `261` landed on the ship grid's right column (grid was not an obstacle anywhere) | `layout.countgrid_box` + grid entries in `collect_chrome` / `card_obstacles` (48 px solver margin, 32 px `CHROME_OVERLAP`) | `downloads/incheon_stills/still_25.80.png`; `CHROME_OVERLAP … hits grid:` would fire on a regression |
| `FactionTint` border pins | always rising sun | `pin_emblem=` passthrough (same fix as the front line) | `story.call_module` → `boundary.FactionTint` |

Re-run:

```
python3 tools/prep_region_plates.py --check          # plate geometry
python3 make_episode.py episodes/incheon_1950 --stills-only --no-notify \
  --stills-at 2.7,6.4,11.2,15.0,19.8,25.8,30.0,34.0,38.0,42.4,46.8,54.5 \
  --stills-out /workspace/downloads/incheon_stills
python3 tools/stills_sheet.py episodes/incheon_1950 \
  --out /workspace/downloads/incheon_pipeline_stills_sheet.png
python3 QA/front_emblem_proof.py
python3 QA/demos_v10.py --json QA/run_demos_v10.json    # 8 clips, blocking 0
```

## Recent-Shorts hook / stage devices (2026-11-15)

Local worktree only. No commit, no push, no MP4 (`--stills-only` + module stills).

New module `modules/refdevices.py` — the eight devices the last month of
GeoGlobeTales uploads added outside the harvest sheet
(`work/ggt_recent_shorts_analysis.md`, rows R1–R8 in `HARVEST_TRACE.md`):

| device | constructor | wired action (`story.call_module`) | gate |
|---|---|---|---|
| oversized serif wordmark hook | `WordmarkHook` | `engine: "wordmark"` (`dur`/`t1` optional) | `WORDMARK_*`, `FONT_LICENSE` |
| tilted serif place name | `extras.MapLabel(angle_deg=, style='text', font=)` | `engine: "maplabel"` + `angle_deg` | `TILT_LABEL` |
| hand-drawn marker ellipse | `MarkerOval` | `engine: "marker"` | (box recorded) |
| icon badge + leader stand | `IconBubble` | `engine: "icon_bubble"` | `ICON_BUBBLE` |
| small flag card | `FlagCard` | `engine: "flag_card"` | `FLAG_CARD` |
| archive photo card | `ArchivePhotoCard` | `engine: "archive"` | `ARCHIVE_CARD` |
| bloom post pass / neon line | `Bloom`, `NeonLine` | `engine: "bloom"` / `"neon"` | `BLOOM` |
| plate presets (sand / sepia / blueprint) | `PlateStyle` + `basemap_style.paint_sand/paint_sepia/paint_blueprint` | `engine: "plate"` | `PLATE_STYLE` |

Type: `tools/prep_fonts.py` instances seven SIL OFL faces (Playfair Display
Black/Bold/Italic-Black, Cinzel Bold, Cormorant Garamond SemiBold, Noto Serif
Bold, Caveat Bold) from the Google Fonts variable fonts into `assets/fonts/`
(`index.json`: sha256, source URL, axes, OFL text). `tools/register_fonts.py`
writes their licence rows (plus the pre-existing Montserrat / Roboto /
Noto Sans KR / Archivo Black faces and the KR/KP flags) into
`ASSET_LICENSES.json` and the `## Type & flag additions` section of
`ASSET_LICENSES.md`.

Fixes that came with it:

- `basemap_style` built `Path(None)` when imported as `modules.basemap_style`
  (`make_episode.py`'s sys.path style), so **no plate preset was reachable** from
  an episode; the scratch-dir resolver now falls back to `data/basemap_cache`.
- Flat plates sampled the 4096-px land raster point-wise and rendered 15-px stair
  steps at a 6° camera. `crop_land_mask_smooth` samples a blurred field with a
  camera-dependent radius; `paint_sand` / `paint_blueprint` / `paint_sepia` use it.
  `paint_sepia` is its own painter (parchment stays frozen for the flow proofs).
- `MapLabel` keeps its previous pixels by default (no shadow unless asked,
  `pill` style unchanged) and only gains `angle_deg` / `font` / `style='text'`.
- `story.instantiate_modules` routes the new engines (`under` for the wordmark and
  the plate, `over` for the rest) and honours a per-module `dur` / `t1`.

Verification (2026-11-15, this worktree):

```
python3 -c "from modules.qc import run_demos; import json; print({k:v['n_block'] for k,v in run_demos().items()})"
# {'network': 0, 'flow': 0, 'heatmap': 0, 'timeline': 0, 'story': 0,
#  'boundary': 0, 'label': 0, 'camera': 0}          # the eight frozen clips
python3 -c "from modules.qc import run_demos; print({k:v['n_block'] for k,v in run_demos(only=['wordmark','devices']).items()})"
# {'wordmark': 0, 'devices': 0}
python3 make_episode.py episodes/incheon_1950 --stills-only --no-notify \
  --stills-at 1.2,2.6,3.4,7.0,15.0,25.8,30.4,47.6,52.0 \
  --stills-out /workspace/downloads/incheon_hook_stills
# ok true, blocking 0 (INFO WORDMARK 51 % W, INFO BLOOM bright lift 5.4 %)
python3 QA/hook_upgrade_proof.py     # downloads/ggt_hook_upgrade_sheet.png + QA/hook_proof/
```

Incheon pilot (`episodes/incheon_1950/story.json`) now uses the devices where
they are natural: `WordmarkHook("Korea / Divided")` + `Bloom` + `FlagCard(North
Korea)` on the hook (labels moved to the `parallel` beat), and the tilted serif
`Wolmido` name on the island beat (UK t≈49 "Ireland" grammar). Nothing else in
the story changed.

Limits (recorded, not hidden):

- `ArchivePhotoCard` can only card what `assets/portraits` holds (Hirohito,
  Truman). A Korean War photograph needs its own PD/LOC row first, so the
  incheon pilot does not use it — the module is proven in `QA/hook_proof/`.
- Plates are illustrations by design: usable from hd ≈ 6° out, QC warns below.
- `FlagCard` needs a flag PNG in `assets/flags`; KR/KP were added (Wikimedia PD),
  other countries need a row + file.

## Inchon defects + the first 80 s story built with the tier-1 devices (2026-11-15)

Local worktree only (`box/ggt-factory-modules-ready`); no commit, no push, no MP4.

| Item | Before | After | Evidence |
|---|---|---|---|
| `WordmarkHook` layer | always `under`; a hatch / country tint / coastline drawn later painted over the letters | `layer='top'` is the default, `"layer"` is honoured from `story.json`, and `compile_story` has a `top` host | Inchon `hook_split` + `loop_close`; `WORDMARK_OCCLUDED` measures the ink share of the letters' box (39.9 / 58.0 % on top, 38.7 / 53.3 % under) |
| `PlateStyle('sepia')` | mixed land tone into a barely desaturated photo → a fog over the satellite (measured warmth 25, range 60, tooth 3.3) | duotone ramp (ink → paper) over smoothed relief, printed double coast (ink line + paper halo), paper mottle + fibres, aged edge | `SEPIA_TONE` now reads warmth 57–69, range 92–134, tooth 2.7–3.7 (gate: 40 / 80 / 2.0); `downloads/incheon_80s_fixed_sheet.png` panel 3 |
| `MeasureArrow` vs subtitle | the Inchon flank arrow's Pusan head + dot sat on the `y=1288` caption | the ink is cut at the band line, the label flips/clamps, the cut is recorded and gated; the story camera also moved (lat 36.5 → 36.08) | `MEASURE_BAND … cut 41 px (5 %) at the band line 1209` |
| `PlateStyle` draw order | plate on the `grade` layer, so `ColorGrade` repainted it (sepia came back green) | `LAYER_Z['plate'] = 0.5`; `sample_labels` skips it | Inchon close before/after |
| MacArthur portrait | none (`reference.not_applicable` said so) | NARA 6233761 (PD) 1280 px + house cut-out, registered in `ASSET_LICENSES.json/.md`, placed as `HexInset` on the hook | `assets/portraits/cut/macarthur_nara_6233761_cut.png`; hook still |
| `tools/cutout_portrait.py` | head-derived crop only; studio-wall clip with fixed tolerances | `box` (explicit bust box), `trim` (straighten a busy backdrop edge), `wall_sd` / `wall_grow_sd` / `wall_depth` per portrait | `data/medallion_crops.json` entry for the NARA print |
| `asset_registry` portraits | non-recursive glob, so a `HexInset` cut-out counted as "portraits unused" | inventories `cut/` too | the `WARN ASSET_REUSE … portraits` line is gone from the Inchon run |
| Regional plate over the date line | a plate could not cross ±180°, so the Bering Strait fell back to the 4096 px world plate at 35–50× | `tools/prep_region_plates.py` takes a **continuous** bbox (`168.5..196`), wraps tile columns, shifts NE rings one turn, and blends the 180° tile seam; `basemap_region` measures coverage from the plate's own left edge | `bering_bm8` 4290×4286, 423 px/deg; all 11 Diomede beats served by it (`BASEMAP_RES … worst gap_measure 17×`) |
| `basemap_region` coverage | `wd = hd·(W/H)` ignored the Mercator stretch | `wd = hd·(W/H)/cos(lat)`; wrap-paste only for a ~360° plate | the Siberia-into-Alaska seam is gone from `two_flags` |
| `QC` camera dive | the float wobble at an ease landing (±1e-5/s) counted as a zoom reversal | rates below `DIVE_RATE_EPS` (0.2 %/s) have no direction | `CAM_DIVE` no longer fires on a clean 0.75→3.6° zoom-out |
| `QC` rank badge | `rank=0` → `#1` (`x or default`); a count badge could not be 0 | `prefix: ""` is a count badge and may read 0; rank badges keep 1–100 | Diomede `0 residents` badge |
| `refdevices.opening_hook` | the leader device always sat on the beat's focus | `label_lon` / `label_lat` / `label_fs` / `label_dy` | Diomede hook labels the strait while the camera holds the islands |

`episodes/diomede_gap` is the first story written to exercise the whole tier-1 set in one
80 s cut: `opening_hook` (question_zoomout, 4 shots), `WordmarkHook`, `HatchedFill` (Russia),
`countryfill`, `NeonLine` (date line), `MeasureArrow` (3.8 km), `CountUpPictogram` (77
residents), `RankBadge` (0), `KineticEmphasis` (CLOSED), `StrikethroughLabel` (ice bridge),
`HexInset` (Vitus Bering), `PlateStyle` blueprint → dark → sepia, a `models3d` prop
(`cargo_ship`), `LOOP_RETURN` to the hook frame. `--stills-only` → `ok true`, `blocking 0`;
`run_demos()` 8/8 and the three device demos `blocking 0`.

## Residual detail pass (2026-11-16) — IconBubble/RoadSign staging, sand & sepia ground, photo coast ink, card caption

Local worktree only; no commit, no push, no MP4. Verified: `incheon_1950`, `diomede_gap`,
`fundy_tide`, `hormuz_chokepoint` `--stills-only` → `ok true`, `blocking 0`, ASSET_REUSE 0;
`run_demos()` 8/8 `blocking 0`; `tier1` / `devices` / `wordmark` `blocking 0`.
Sheets: `downloads/detail_polish_compare_sheet.png`, `downloads/fundy_tide_polished_sheet.png`.

| Item | Before | After | Evidence |
|---|---|---|---|
| `IconBubble` vs subtitle band | badge placed on its map point; the caption under the disc and the leader dot printed through the caption (fundy 11.00 s: `EVERY 12 H` / `TIDE` over `two high tides a day`) | `refdevices.bubble_extent` is the badge's real box (disc + caption); `layout.keep_chrome_above_band()` lifts it, the renderer repeats the solve and cuts the leader at `caption_band_top()`; the boxes feed `collect_chrome` so two adjacent badges also separate | `CAPTION_CLEAR` fires on the old staging (`y=1237`, `y=1323` vs band top 1209) and is clean now; still 11.00 s |
| `RoadSign` vs ring/gauge | the solver only knew props/stamps/gauges, and `_move_off` stepped a whole box per axis, so the sign either stayed on the ring or flew 495 px up | `factory_rings` registered as chrome (static, priority 60), `_move_off` searches a 16-px grid nearest-first and also refuses to park under the caption band; overlap avoidance now ignores pieces that are not on screen with the mover | `ROAD_SIGN_CLEAR` clean; the sign moved 352 px up, 11 px clear of the ring; still 43.00 s |
| `paint_sand` ground | two flat fills + grain + a 6-px-blurred NE2 wash: at 1–3° the land was one khaki sheet with a cloudy patch | hillshade from the **regional** plate (fixed upper-left light, ±4–8 %; blur 5–30 px tied to the zoom, because a hillshade of a *photo* prints the forest mosaic as veins at close range), a 10 m-coast bank (2.5-px rim + a drop 7 px inside), fine 1–4 px paper tooth (`_paper_field` cache); `relief` / `dune` / `tooth` / `hillshade` are story-overridable | paper tooth **0.9 → 4.7** (mean \|Δ\| vs a 5-px blur), land std **8.2 → 10.6** at 43.00 s / **11.0 → 13.1** at 3.75 s; compare sheet row 3 |
| `satellite_finish` coast ink | a 1.25-px, 42 %-white stroke printed a second coastline 1–3 px off the photo's own edge | 1.7-px line, softened alpha edge, colour mixed 66 % toward the ink from a 2-px local tone (blend, not paste). A ridge-correlation registration was tried and dropped: it is degenerate on a thin edge and the offset is not constant | compare sheet row 4 (4× crop); `PLATE_STYLE`/`SATELLITE` unchanged |
| `paint_sepia` near relief | relief came from NE2, i.e. a ~40× upsampled world raster at `hd ≤ 3` → soft cloud, not hills | relief read from the regional plate when one covers the camera; `SEPIA_TONE` margins hold | hd 2.5: tooth 4.70 → 4.88, range 95 → 109, warmth 68 (measure was already ≥ 2.0, so the gate was **not** loosened) |
| `ArchivePhotoCard` caption | `text_sprite` house default `stroke=7` at 30 px: 55 % ink, glyphs merged into one run (`MINASBASIN·NASA1999`) | `_card_caption`: tracked caps (0.06 em), no outline, shrunk to the border; `ARCHIVE_LABEL_TYPO` reads ink % and glyph runs back | 55 % / 1 run → 19 % / 19 runs; `episodes/fundy_tide/out/stills/still_35.00.png` |
