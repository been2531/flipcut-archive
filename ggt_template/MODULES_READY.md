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
