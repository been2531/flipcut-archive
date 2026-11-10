# GEOGLOBETABLE_BREAKDOWN

Frame-sampled treatment notes for 12 GeoGlobeTales Shorts that were **not** already in `/workspace/research/ggt_refs` as `ref_*.mp4`.
(The parent note said "GeoGlobeTable"; the channel is GeoGlobeTales, https://www.youtube.com/@GeoGlobeTales.)

Downloaded with yt-dlp to `ggt_refs/ggt_new/ggt_<id>.mp4` (VP9 1080x1920) plus `.en.json3` / `.info.json`.
1 fps 360 px contact frames: `/tmp/ggt_frames/ggt_<id>/f_XXXX.jpg`.
Motion metrics were run through `refmeasure.py` and merged into `ggt_factory/refs_metrics.json` (27 refs total; these 12 are prefixed `ggt_`).

Skipped ids already on disk as earlier refs: `6yqQ2N7Yy1Q`, `DjhZuN0woDY`, `Fbc6mTjcDqg`, `FmWxPKSGdms`, `KAN9tFDLiaM`, `O96MiXxXz6k`, `OwwIxhPXheI`, `ZzJqfOPwxqQ`, `b-2lOYwi9q8`, `mB1U5W8nwTg`, `mtXDt-TJht4`, `odfKkOyob24`, `sBbMTPhw91U`, `v-LJaB8y438`, `yMplWGXdA3Q`.

Do-not-copy: Esri / Google Earth 3D tiles, live-action plates, channel watermarks. Treatments below are visual grammar (fills, outlines, routes, mute, pins, type) to be reproduced with our own basemap and data.

## Selection

Recent (Nov 2026 to late Oct 2026) and top-viewed, six each:

| id | group | uploaded | views | dur (s) | title |
|---|---|---|---|---|---|
| `ZwZo-3ZLbA4` | recent | 2026-11-05 | 2,297,774 | 114 | The Difference Between the House and Senate |
| `v2SCcxmWckI` | recent | 2026-11-01 | 2,544,119 | 67 | Why Time Zones Got So Weird — Canada vs USA |
| `fkAESEp1ZiA` | recent | 2026-10-28 | 2,252,391 | 98 | The Difference Between Asia regions |
| `iZS0b9U9UPs` | recent | 2026-10-25 | 2,955,475 | 62 | The World Longest Fence — Australia Dingo Fence |
| `_t8ujQL3xnY` | recent | 2026-10-24 | 1,029,411 | 80 | How Brazil Got Its Borders — Spain vs Portugal |
| `iaeYlPNeZio` | recent | 2026-10-22 | 856,863 | 93 | America Geographic Nightmare — New Orleans Flooding |
| `ulmKClgP85g` | top | 2024-10-05 | 48,263,802 | 60 | The Darien Gap |
| `f3DnZlduEoE` | top | 2025-09-28 | 47,070,217 | 97 | Spain Strangest Borders |
| `p5DfhG_DKSk` | top | 2024-03-02 | 38,518,043 | 60 | Population of the USA — 80 percent east of this line |
| `kBR3Wi-fmns` | top | 2024-03-02 | 36,714,125 | 60 | The Distance Between the US and Russia — Diomede Islands |
| `yCNSI_EUDow` | top | 2024-08-03 | 33,382,867 | 60 | Why Planes Do Not Fly Over Tibet |
| `o4-ZkUMD0eQ` | top | 2026-03-12 | 31,484,538 | 98 | The Strangest Border Between Sweden and Finland — Market Island |

## Motion metrics (from refs_metrics.json)

| id | types | moving_frac | zoom %/s med | pan H/s med | glide dur med | hold_ratio_max | settle_ms | dive_zoom_through | whip_blur |
|---|---|---|---|---|---|---|---|---|---|
| `ZwZo-3ZLbA4` | why | 0.588 | 0.44 | 0.032 | 0.83 | 1.007 | 1066 | 13 | 0 |
| `v2SCcxmWckI` | why | 0.906 | 6.49 | 0.07 | 1.0 | 1.018 | 900 | 5 | 0 |
| `fkAESEp1ZiA` | why,size | 0.819 | 3.21 | 0.071 | 1.33 | 1.089 | 816 | 6 | 0 |
| `iZS0b9U9UPs` | borders | 0.661 | 2.1 | 0.049 | 1.0 | 1.094 | 716 | 5 | 0 |
| `_t8ujQL3xnY` | borders | 0.791 | 7.22 | 0.078 | 1.17 | 1.024 | 766 | 13 | 0 |
| `iaeYlPNeZio` | why | 0.759 | 6.8 | 0.07 | 1.0 | 1.056 | 566 | 12 | 0 |
| `ulmKClgP85g` | why,borders | 0.916 | 24.31 | 0.138 | 1.25 | 1.03 | 299 | 3 | 0 |
| `f3DnZlduEoE` | borders | 0.957 | 21.13 | 0.163 | 4.5 | 1.008 | 833 | 3 | 0 |
| `p5DfhG_DKSk` | size,people | 0.933 | 7.94 | 0.063 | 3.83 | 1.097 | 1500 | 2 | 0 |
| `kBR3Wi-fmns` | borders | 0.925 | 19.11 | 0.159 | 2.33 | 1.008 | 583 | 2 | 0 |
| `yCNSI_EUDow` | why,route | 0.905 | 10.21 | 0.107 | 2.0 | 1.18 | 533 | 3 | 0 |
| `o4-ZkUMD0eQ` | borders | 0.789 | 3.68 | 0.062 | 1.33 | 1.674 | 383 | 4 | 0 |

Factory caps stay in force: copy dive *shape* (stretch duration) rather than raising `ZOOM_CAP` / `PAN_CAP`. Several of these clips exceed 40 percent/s median zoom or 1.22 hold-zoom — those peaks are **not** harvested (`CAM_SMOOTH`, `HOLD_ZOOM`).

## Per-video treatments

### `f3DnZlduEoE` — Spain strangest borders (top, 47.1M, borders)
- `f_0012` (~12 s): opaque terracotta / blue country fills on real admin polygons, bright white political outline, huge white Title-Case labels.
- Motion: `dive_zoom_through=3`, settle_delay_ms=833, whip_blur=0.
- Harvested as: `boundary.FactionTint` + `country_rings` / `ne_rings.json` + white `OUTLINE_WHITE` + `labels` at rotation 0 (we do not copy GGT 4-6 degree ribbon tilt).

### `p5DfhG_DKSk` — US population 80 percent line (top, 38.5M, size+people)
- `f_0008` / `f_0015`: real US outline; two-colour east/west split; repeating count silhouettes.
- Harvested as: `FactionTint` (two palette calls / opposing colours) + `extras.CountGrid` flat silhouettes. The 20/80 statistic is their datum, not ours — we do not invent a US choropleth in the Egypt demos; the treatment is what moved into the modules.

### `kBR3Wi-fmns` — Diomede / date-line (top, 36.7M, borders)
- `f_0020` (~20 s): dashed date-line + one-side mute so the two islands read apart.
- Harvested as: `extras.Meridian(..., dashed=True)` + `boundary.MuteOutside`.

### `_t8ujQL3xnY` — Brazil / Tordesillas (recent, 1.0M, borders)
- `f_0010` (~10 s): gold Tordesillas meridian.
- `f_0025` (~25 s): dashed green Cape-style sea route, travelling ship, cloud-muted world.
- Harvested as: `extras.Meridian` (solid gold), `searoute.STEP=0.25` + `FlowRoutes` + library ship (`ICON_MOTION_MEANING`), `mute_outside`.

### `o4-ZkUMD0eQ` — Market Island (top, 31.5M, borders)
- `f_0035` (~35 s): saturated red vs green political fills on a real maritime/land boundary.
- hold_ratio_max=1.674 — not copied (`HOLD_ZOOM` <= 1.22).
- Harvested as: `FactionTint` dual palette + `FrontLine` opposing pins.

### `yCNSI_EUDow` — Tibet no-fly (top, 33.4M)
- Mostly Google Earth 3D / no-fly diagrams.
- Not harvested as tiles or 3D terrain (`NO_ESRI_TILES`). Any forbidden-zone reading lands as `HatchZone` + `MuteOutside` (Bible H3), not as copied GE footage.

### `ulmKClgP85g` — Darien Gap (top, 48.3M)
- Live-action jungle plates and GE-style 3D.
- Not harvested as footage or tiles. The gap / no-crossing graphic language, if needed, is `HatchZone` + `Stamp`, not a plate copy.

### `iZS0b9U9UPs` — Dingo Fence (recent, 3.0M)
- Long fence over live Australian landscape / GE.
- Not harvested as tiles or live plates. A linear barrier on our own basemap would use `FrontLine` / a path stroke, which already exist.

### `iaeYlPNeZio` — New Orleans flooding (recent, 0.86M)
- Regional flood emphasis, muted surround.
- Harvested as: `MuteOutside` + `FactionTint` / heatmap land clip (same mute+fill grammar as ref4 Hiroshima hold).

### `fkAESEp1ZiA` — Asia regions (recent, 2.3M)
- Multi-region colour blocks on a continental frame.
- Harvested as: repeated `FactionTint` calls with the named palette, `NE_RINGS` (no kite hulls).

### `v2SCcxmWckI` — Time zones Canada vs USA (recent, 2.5M)
- Vertical time-zone strips / political outlines.
- Harvested as: `Meridian` (a longitudinal line) + `FactionTint` for jurisdiction fills. We do not copy their timezone dataset.

### `ZwZo-3ZLbA4` — House vs Senate (recent, 2.3M)
- Civic explainer; limited map grammar (often diagrams / live).
- No extra map treatment beyond labels + inset cards (`extras.InsetCard` / `StatPills`) if a future episode needs a comparison card. No GE tiles.

## What moved into factory modules

| Observed treatment | Module | QC |
|---|---|---|
| Real admin-0/admin-1 fills + white outline | `boundary.fill_rings` / `FactionTint` + `data/ne_rings.json` | `NE_RINGS`, `FACTION_TINT` |
| Surround mute (including ocean) | `boundary.mute_outside` | `NETWORK_MUTE` + heatmap clip |
| Two-colour / opposing faction | `FactionTint` palette + `FrontLine` pin colours | `FACTION_TINT`, `PIN_SIZE` |
| Smooth long sea route | `searoute.STEP=0.25` + `FlowRoutes` | `SEA_GRID`, `SEA_ROUTE` |
| Travelling ship | `flow` library prop | `ICON_MOTION_MEANING` |
| Gold meridian / dashed date-line | `extras.Meridian` | `HARVEST_API` |
| Count silhouettes | `extras.CountGrid` | `COUNT_GRID`, `NO_3D_PEOPLE` |
| Forbidden-zone hatch | `extras.HatchZone` | `HATCH_ZONE` |
| Comparison inset / stat pills | `extras.InsetCard`, `StatPills` | `INSET_CARD`, `STAT_PILLS` |
| Dive-through (shape only) | `plan_glides(dive_through=True)` | `DIVE_THROUGH`, `CAM_SMOOTH` |
| GE 3D / Esri / live plates | **NOT HARVESTED** | `NO_ESRI_TILES` |
| Hold-zoom > 1.22, whip-blur, tilted ribbons | **NOT HARVESTED** | `HOLD_ZOOM`, `NO_WHIP_BLUR`, `NO_TILTED_LABELS` |

See `HARVEST_TRACE.md` for the row-level implementation / QC / demo-frame lock.
