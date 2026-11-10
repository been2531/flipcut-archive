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
| timeline | `6038728` (code as of B tip `7e3b17b`) | BM + NE stand-in (PD). Wikimedia Commons `File:Hammer_and_sickle.svg` (PD) at `assets/emblems/hammer_sickle.svg`. Kenney explosion/fire plates CC0 (`assets/blasts/LICENSES.md`). Montserrat SIL OFL 1.1 year flare. | `timeline_copy_t4.0.jpg`, `timeline_copy_t6.8.jpg` |
| boundary | `6f108ba` (code as of B tip `7e3b17b`) | Natural Earth 10m admin-0 and admin-1 (PD) for USSR / 1945 Manchukuo (Liaoning+Jilin+Heilongjiang + Xing'an/Hulunbuir + Rehe). Same PD hammer-and-sickle disc pins. | `boundary_copy_t4.0.jpg`, `boundary_copy_t6.8.jpg` |
| story | `7e3b17b` | GSI seamlessphoto PDL 1.0 for t4 (Nagasaki/Urakami). NE 10m admin-0/1 (PD) + BM stand-in for the t6.8 Manchukuo fill (`ref4_chartreuse` grade). Kenney CC0 blasts. Montserrat SIL OFL 1.1. | `story_copy_t4.0.jpg`, `story_copy_t6.8.jpg` |

See `ASSET_LICENSES.md`, `HARVEST_TRACE.md`, `assets/gsi/LICENSES.md`, `assets/clouds/LICENSES.md`, `assets/emblems/LICENSES.md`, and `data/street/LICENSES.md` for quoted terms. No Esri tiles. No Coggnize watermark in factory output.

## Post-merge harvest check (2026-11-10 19:20 KST / Asia/Seoul)

Re-rendered via `copy_register.render_overlays`. Compared to approved stills saved from `aa69229` (A) and `7e3b17b` (B).

Pixel-identical to the approved still:

- `camera_copy_t9.2.jpg`
- `label_copy_t4.0.jpg`
- `heatmap_copy_t6.8.jpg`
- `timeline_copy_t9.2.jpg` (not in current `VS_PAIRS`; leftover file hash-matched B and was not regenerated)

Not pixel-identical — report, not hidden:

| Still | vs approved still | vs prior SSIM | Notes |
|---|---|---|---|
| flow t4.0 / t6.8 | md5 differs; mean abs ~0.9 / ~0.5 over ~30% of pixels | printed 0.875 / 0.839 vs stored 0.873 / 0.840 | Shared `crop_basemap` now uses B’s dateline wrap + `round()` resample. Look is unchanged. |
| camera t4.0 | mean abs 0.56, max 43, 35% pixels | 0.6842 vs 0.6842 (Δ 0.0000) | Same cause. Chrome/cam unchanged (`[135.2, 35.2, 31.4]`). |
| label t6.8 | mean abs 2.95, max 255, 51% pixels | 0.6006 vs 0.6022 (Δ −0.0017); capIoU 0.823 unchanged | Visual 50/50 is the same framing, soldiers, and medallions; residual is Japan-coast resample / NE loader. |
| heatmap t4.0 | mean abs 0.85, max 103, 40% pixels | 0.6670 vs 0.6671 (Δ −0.0001) | Coast style and grey land preserved; cam still `[130.94, 33.56, 11.3]`. |
| network t4.0 / t6.8 | large pixel delta (ocean/land grade) | Δ SSIM −0.0139 / +0.0039 vs B `b_work/metrics.json` | Layout (corridor, pins, “without touching land?”) matches; basemap grade shifted. |
| timeline t4.0 / t6.8 | visible pixel delta | Δ SSIM −0.0706 / +0.0390 vs B metrics | Largest metric move. Year-flare / white-title paths kept; gold street dates still use A’s Montserrat 900 + `(235,214,42)`. |
| boundary t4.0 / t6.8 | large pixel delta | Δ SSIM +0.0087 / +0.0088 vs B metrics | Geography/pins present; grade/resample differ. |
| story t4.0 | not pixel-identical; new frame is more zoomed-in than B’s stored proof | Δ SSIM −0.0063 vs B metrics (0.0602 vs 0.0665) | Rings, “August 9th, 1945”, and “9th,” are present. Render used plan pose at hd=0.0175 with hold-drift rot≈0.83° (`cam` is unlocked in `copy_register.json`). |
| story t6.8 | pixel delta | Δ SSIM −0.0026 vs B metrics | Within previous SSIM. |

Integration notes (behaviour preserved, not hidden):

- `KineticTrail` accepts both A’s `dy=` (`_bold_cap`) and B’s `dxy=` / `opacity`.
- `FactionTint` / `fill_rings` / `_glow_outline` accept A styles (`thin` / `thick` / `dashed` / `grey_hill` texture) and B styles (`white` / `white_thin` / `dark`, `blend='multiply'|'color'`).
- Timeline gold titles default to A’s approved street colour/font; story t4 passes `col=(211,203,51)` and `gold_plain=True`.
- Target ring outer clamp stays 480 px so A plans that pass `outer_px=520` still render as approved; B’s per-ring `strokes` / `col_inner` / `core_px` are honoured (stroke clamp 80).
