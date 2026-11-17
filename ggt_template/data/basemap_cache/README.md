Pinned parchment inputs used to reproduce the approved flow stills (6783e9a).

- `land_50m_s0.000_4096.png` — NE 50m land with lakes punched out, simplify=0, mercator 4096.
- `merc_NE2_LR_LC_SR_W_4096.jpg` — Natural Earth II LR (no drainage) reprojected to mercator 4096, JPEG quality 92.

Sources: Natural Earth, public domain (naciscdn.org). Raw shapefiles and the 394 MB GeoTIFF are not committed (`*.shp` is gitignored).
Built 2026-11-10 19:50 KST / Asia/Seoul from official NE 4.1.0 land and NE2_LR_LC_SR_W.

## Regional plates — `regions/` (2026-11-15, public domain NASA GIBS)

The world plates above are 4096 px wide (11.4 px per degree). A city camera
(`hd` 1.25–4°) upsampled them 65–135×, so the coast read as stair blocks and the
sea/land boundary disagreed with the Natural Earth coastline the overlays draw.
`modules/basemap_region.py` now puts a regional stack under `crop_basemap`:
the finest plate that fully covers the camera is cropped instead of the world
plate (`GGT_NO_REGION=1` restores the old behaviour for frozen proofs).

| Plate | Pixels | px/deg lat | Source | Serves |
|---|---|---|---|---|
| `korea_bm8.jpg` | 1538×3605 | 228 | NASA `BlueMarble_NextGeneration` z8 | hd ≥ ~3.8° (hook fly-in, 38th parallel, front, Pusan) |
| `incheon_ls12.jpg` | 3412×4548 | 1536 | NASA/USGS `Landsat_WELD_..._TrueColor_Global_Annual` 1999 z12 | hd ≤ ~2.6° (ships, Wolmido, tide, landing, supply, Seoul) |

- Both are public domain (NASA EOSDIS GIBS WMTS, EPSG:3857). No credit is
  required; the courtesy line is in `ASSET_LICENSES.md`.
- The coastline is **not** taken from the photograph: the sea/land split is
  rasterised from Natural Earth 10m admin-0 (PD), then the plate is graded with
  the factory look (photographic land, `SEA_BASE` teal sea with local detail) so
  a plate switch is a sharpness step, not a tone jump. `korea_bm8` is tone
  matched to `incheon_ls12` (per-channel land/sea gains, recorded in
  `regions/index.json`).
- Rebuild with `python3 tools/prep_region_plates.py` (tiles cached outside the
  repo under `research/gibs/tiles`; `--check` shows the geometry). `index.json`
  carries bbox, mercator fractions, source layer/date, licence and sha256.
- Landsat WELD notes: use the **1999-12-01** annual composite. 2000-12-01 has
  scan-gap dashes over Korea (7.95 % of pixels measured on a 0.5×0.5° test box);
  2002+ has no tiles. A Landsat z10 wide plate was tried and rejected — the WELD
  annual mosaic leaves dark rectangular scene rims over open water, which read
  as a glass grid at hd 4–8°; the wide plate stays on Blue Marble z8.
  Imagery is 1999, so Incheon's modern reclamation and the airport appear — a
  1950 shoreline would need a NARA/historical source.
