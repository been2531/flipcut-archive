# ASSET_LICENSES — GlobeFlip GGT template + pilots

Audit date: 2026-11-04 KST. Scope: ggt_template (engine.py, anim.py, s2mosaic.py, ggt_build.py) and pilots alaska-purchase (people), egypt-nile-ribbon (size), spain-africa-cities (why).

Machine-readable manifest: `ASSET_LICENSES.json` (sha1 per file). `ggt_build.py build <slug>` fails at **validate** when any asset file used by the episode (everything in `ggt/props/`, `ggt/portraits/`, people files, absolute asset paths in the episode's `*.py` and in engine.py/anim.py, and every `maps3` layer named in scenes.py) is missing from the manifest, has a different sha1, or is not commercial_ok — and when a required credit (`credit_token`) is missing from meta.json `description` or any localized description.

Rules: commercial-safe only. Allowed imagery: NASA Blue Marble, Natural Earth, GEBCO (with attribution), EOX s2cloudless **2016** (CC BY 4.0). Never Esri, Google, or EOX 2018+ (CC BY-NC-SA). Props are our own generated/drawn assets. Reference channels: technique only, never their assets. Portraits: public domain only (pre-1929), source recorded. New asset = add it to ASSET_LICENSES.json first (sha1, source URL, licence, attribution).

## Required attribution text (in every meta.json description)

- EOX layers (src `s2y16`, `usgs+s2y16`; Egypt, Spain): `Satellite imagery: Sentinel-2 cloudless by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016), licensed CC BY 4.0` (no URL: titles/descriptions must stay URL-free, blocking META_URL)
- TTS (all episodes, OpenRAIL-M use restriction: disclose machine-generated content): `AI voice` (plus `containsSyntheticMedia: true`)
- Courtesy (not required): NASA Blue Marble, Natural Earth, U.S. Census Bureau, Wikimedia Commons flags, PD portrait photographers.
- GEBCO: not used (oceans are Natural Earth bathymetry), so no GEBCO credit.

## Basemap sources (maps3 layers, by `src`)

- **gibs_bmng8** — Public domain. Source: NASA EOSDIS GIBS WMTS EPSG:3857, layer `BlueMarble_NextGeneration`, GoogleMapsCompatible_Level8 (https://gibs.earthdata.nasa.gov). Attribution: Courtesy NASA. Regional plate `data/basemap_cache/regions/korea_bm8.jpg`; coastline from Natural Earth 10m admin-0 (PD). Built by `tools/prep_region_plates.py`.
- **gibs_landsat_weld** — Public domain (NASA/USGS Landsat). Source: NASA EOSDIS GIBS WMTS EPSG:3857, layer `Landsat_WELD_CorrectedReflectance_TrueColor_Global_Annual`, time 1999-12-01, GoogleMapsCompatible_Level12. Regional plate `data/basemap_cache/regions/incheon_ls12.jpg`. The 2000-12-01 annual composite carries scan-gap dashes over Korea (measured 7.95 % of pixels) — do not switch the date without re-measuring. 2002+ has no tiles (the WELD annual Time range ends 2000-12-01).
- **bm** — Public domain. Source: https://commons.wikimedia.org/wiki/File:Whole_world_-_land_and_oceans_12000.jpg + https://naciscdn.org/naturalearth/10m/physical/ne_10m_bathymetry_all.zip. Attribution: Courtesy: NASA Blue Marble, Natural Earth.
- **s2y16** — CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Source: https://s2maps.eu (EOX s2cloudless 2016, WMTS layer s2cloudless_3857, https://tiles.maps.eox.at). Attribution: Satellite imagery: Sentinel-2 cloudless by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016), licensed CC BY 4.0 (REQUIRED; no URL in descriptions). 2016 vintage only; EOX 2018+ is CC BY-NC-SA (forbidden)
- **usgs+s2y16** — CC BY 4.0 (EOX s2cloudless 2016); USGS part public domain (skipped outside US). Source: https://s2maps.eu. Attribution: Satellite imagery: Sentinel-2 cloudless by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016), licensed CC BY 4.0 (REQUIRED; no URL in descriptions).

Layers used: Egypt `ggt_bm_egypt` (bm), `egy9_s2`, `nile11_s2` (s2y16). Spain `ggt_bm_spain` (bm), `mel10_s2`, `mel13_s2` (s2y16), `gib10_hr`, `gib13_hr` (usgs+s2y16; USGS skipped outside US). Alaska: no maps3 layer; canvas.py paints bm12000.jpg + ne_bathy_8192.png.

## Engines / generated media

- **tts_supertonic** — Narration TTS: Supertonic 1.3.1, voice M1 (lang en, 12 steps). code_url: https://github.com/supertone-inc/supertonic. code_license: MIT. model_url: https://huggingface.co/Supertone/supertonic-3. model_license: OpenRAIL-M (BigScience OpenRAIL-M style); outputs: licensor claims no rights (§6). attribution: Narration: AI voice (Supertonic TTS). notes: Use restriction (e): content must expressly disclose it is machine-generated -> 'AI voice' in every description + containsSyntheticMedia=true. Commercial OK: yes.
- **asr_whisper** — Whisper medium.en, used only to check TTS takes (WER); nothing from it is in the video. license: MIT (https://github.com/openai/whisper). Commercial OK: yes.
- **sfx_mixkit** — All SFX synthesised in code by remake/geo3d/mixkit.py (thud, whoosh, pop, ding, tick, stamp...) - no samples loaded. license: Own work. Commercial OK: yes.
- **icons_anim** — ship, plane, walker, tank, cartoon busts, arrows, labels drawn procedurally in ggt_template/anim.py + engine.py. license: Own work. Commercial OK: yes.
- **gebco** — GEBCO bathymetry. license: not used by ggt_template or the 3 pilots (ocean = Natural Earth bathymetry). Commercial OK: yes.

## Files (sha1-pinned)

- **/workspace/research/basemap/bm12000.jpg** (basemap) — sha1 `42ff3d85110a` — Source: https://commons.wikimedia.org/wiki/File:Whole_world_-_land_and_oceans_12000.jpg — Licence: Public domain (NASA Visible Earth / Blue Marble, NASA Goddard Space Flight Center) — Attribution: Courtesy: NASA Blue Marble — Commercial OK: yes
- **/workspace/research/basemap/ne_bathy_8192.png** (basemap) — sha1 `04bbab290962` — Source: https://naciscdn.org/naturalearth/10m/physical/ne_10m_bathymetry_all.zip — Licence: Public domain (Natural Earth, https://www.naturalearthdata.com/about/terms-of-use/) — Attribution: Courtesy: Natural Earth — Commercial OK: yes — rasterised by us from ne_10m_bathymetry_all
- **/tmp/ne/ne_10m_admin_0_countries.shp** (vector) — sha1 `086c9cccd795` — Source: https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip — Licence: Public domain (Natural Earth) — Attribution: Courtesy: Natural Earth — Commercial OK: yes
- **/tmp/cb_county/cb_2023_us_county_500k.shp** (vector) — sha1 `e079052fa424` — Source: https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_us_county_500k.zip — Licence: Public domain (U.S. Government work, U.S. Census Bureau cartographic boundary files) — Attribution: Courtesy: U.S. Census Bureau — Commercial OK: yes
- **/usr/share/fonts/truetype/sand-box/google/Archivo Black/ArchivoBlack-Regular.ttf** (font) — sha1 `5b6c44432da2` — Source: https://fonts.google.com/specimen/Archivo+Black — Licence: SIL Open Font License 1.1 (https://github.com/Omnibus-Type/ArchivoBlack, https://openfontlicense.org) — Attribution: none required for rendered text in video — Commercial OK: yes
- **/workspace/next6/bgm/loop75-a.wav** (music) — sha1 `b92748a87103` — Source: in-house: /workspace/next6/bgm/make_bgm.py preset a (see bgm/MANIFEST.json) — Licence: Own work (FlipCut original synthesis, no third-party samples) — Attribution: none — Commercial OK: yes
- **country/alaska-purchase/ggt/props/raw_bag.jpg** (prop) — sha1 `65e1a3d4c9e1` — Source: in-house: generated 2026-11-04 KST with Grok Bot GenerateImage on green screen (no reference assets), chroma-keyed by engine.py — Licence: Own generated asset (GlobeFlip) — Attribution: none — Commercial OK: yes
- **country/alaska-purchase/ggt/props/raw_cannon.jpg** (prop) — sha1 `78a59d304825` — Source: in-house: generated 2026-11-04 KST with Grok Bot GenerateImage on green screen (no reference assets), chroma-keyed by engine.py — Licence: Own generated asset (GlobeFlip) — Attribution: none — Commercial OK: yes
- **country/alaska-purchase/ggt/props/raw_goldpan.jpg** (prop) — sha1 `48957631b2be` — Source: in-house: generated 2026-11-04 KST with Grok Bot GenerateImage on green screen (no reference assets), chroma-keyed by engine.py — Licence: Own generated asset (GlobeFlip) — Attribution: none — Commercial OK: yes
- **country/alaska-purchase/ggt/props/raw_icebox.jpg** (prop) — sha1 `8a5814a4df7a` — Source: in-house: generated 2026-11-04 KST with Grok Bot GenerateImage on green screen (no reference assets), chroma-keyed by engine.py — Licence: Own generated asset (GlobeFlip) — Attribution: none — Commercial OK: yes
- **country/alaska-purchase/ggt/props/raw_oil.jpg** (prop) — sha1 `0ad617327a51` — Source: in-house: generated 2026-11-04 KST with Grok Bot GenerateImage on green screen (no reference assets), chroma-keyed by engine.py — Licence: Own generated asset (GlobeFlip) — Attribution: none — Commercial OK: yes
- **country/alaska-purchase/ggt/props/raw_scroll.jpg** (prop) — sha1 `cc8f458efed5` — Source: in-house: generated 2026-11-04 KST with Grok Bot GenerateImage on green screen (no reference assets), chroma-keyed by engine.py — Licence: Own generated asset (GlobeFlip) — Attribution: none — Commercial OK: yes
- **country/alaska-purchase/ggt/props/russia_flag.png** (flag) — sha1 `c66582ba3d3a` — Source: https://commons.wikimedia.org/wiki/File:Flag_of_Russia.svg — Licence: Public domain (Wikimedia Commons; restrictions: insignia|rusmilitarism) — Attribution: Courtesy: flags from Wikimedia Commons (public domain) — Commercial OK: yes — official insignia: no implied endorsement by the state/organisation; replaced 2026-11-04 (old archival flags had unverified licence)
- **country/alaska-purchase/ggt/props/uk_flag.png** (flag) — sha1 `41ef473070a1` — Source: https://commons.wikimedia.org/wiki/File:Flag_of_the_United_Kingdom_(3-5).svg — Licence: Public domain (Wikimedia Commons; restrictions: insignia) — Attribution: Courtesy: flags from Wikimedia Commons (public domain) — Commercial OK: yes — official insignia: no implied endorsement by the state/organisation; replaced 2026-11-04 (old archival flags had unverified licence)
- **country/alaska-purchase/ggt/props/usa_flag.png** (flag) — sha1 `4b4b1d4e6426` — Source: https://commons.wikimedia.org/wiki/File:Flag_of_the_United_States.svg — Licence: Public domain (Wikimedia Commons; restrictions: insignia) — Attribution: Courtesy: flags from Wikimedia Commons (public domain) — Commercial OK: yes — official insignia: no implied endorsement by the state/organisation; replaced 2026-11-04 (old archival flags had unverified licence)
- **country/egypt-nile-ribbon/ggt/props/belgium_flag.png** (flag) — sha1 `4b1a86e4410c` — Source: https://commons.wikimedia.org/wiki/File:Flag_of_Belgium.svg — Licence: Public domain (Wikimedia Commons; restrictions: insignia) — Attribution: Courtesy: flags from Wikimedia Commons (public domain) — Commercial OK: yes — official insignia: no implied endorsement by the state/organisation; replaced 2026-11-04 (old archival flags had unverified licence)
- **country/egypt-nile-ribbon/ggt/props/egypt_flag.png** (flag) — sha1 `659cd3fe4556` — Source: https://commons.wikimedia.org/wiki/File:Flag_of_Egypt.svg — Licence: Public domain (Wikimedia Commons; restrictions: insignia) — Attribution: Courtesy: flags from Wikimedia Commons (public domain) — Commercial OK: yes — official insignia: no implied endorsement by the state/organisation; replaced 2026-11-04 (old archival flags had unverified licence)
- **country/egypt-nile-ribbon/ggt/props/raw_ship.jpg** (prop) — sha1 `5347dc3e1f6f` — Source: in-house: generated 2026-11-05 KST with Grok Bot GenerateImage on green screen (no reference assets), chroma-keyed by engine.py; replaces the primitive ship icon (t911u) — Licence: Own generated asset (GlobeFlip) — Attribution: none — Commercial OK: yes
- **country/egypt-nile-ribbon/ggt/props/raw_pyr.jpg** (prop) — sha1 `7f0539ef6b47` — Source: in-house: regenerated 2026-11-04 KST (t884u icon audit) with Grok Bot GenerateImage on green screen, style refs = our own props only, chroma-keyed by engine.py — Licence: Own generated asset (GlobeFlip) — Attribution: none — Commercial OK: yes
- **country/egypt-nile-ribbon/ggt/props/raw_sun.jpg** (prop, RETIRED t884u — not used) — sha1 `8e9d448e3e8a` — Source: in-house: generated 2026-11-04 KST with Grok Bot GenerateImage on green screen (no reference assets), chroma-keyed by engine.py — Licence: Own generated asset (GlobeFlip) — Attribution: none — Commercial OK: yes
- **country/egypt-nile-ribbon/ggt/props/raw_wheat.jpg** (prop) — sha1 `a8bcf25ab30c` — Source: in-house: generated 2026-11-04 KST with Grok Bot GenerateImage on green screen (no reference assets), chroma-keyed by engine.py — Licence: Own generated asset (GlobeFlip) — Attribution: none — Commercial OK: yes
- **country/spain-africa-cities/ggt/props/eu_flag.png** (flag) — sha1 `b00ddd2b4e0d` — Source: https://commons.wikimedia.org/wiki/File:Flag_of_Europe.svg — Licence: Public domain (Wikimedia Commons; restrictions: insignia) — Attribution: Courtesy: flags from Wikimedia Commons (public domain) — Commercial OK: yes — official insignia: no implied endorsement by the state/organisation; replaced 2026-11-04 (old archival flags had unverified licence)
- **country/spain-africa-cities/ggt/props/morocco_flag.png** (flag) — sha1 `1798a3fe70b1` — Source: https://commons.wikimedia.org/wiki/File:Flag_of_Morocco.svg — Licence: Public domain (Wikimedia Commons; restrictions: insignia) — Attribution: Courtesy: flags from Wikimedia Commons (public domain) — Commercial OK: yes — official insignia: no implied endorsement by the state/organisation; replaced 2026-11-04 (old archival flags had unverified licence)
- **country/spain-africa-cities/ggt/props/portugal_flag.png** (flag) — sha1 `076aab500f8f` — Source: https://commons.wikimedia.org/wiki/File:Flag_of_Portugal.svg — Licence: Public domain (Wikimedia Commons; restrictions: insignia) — Attribution: Courtesy: flags from Wikimedia Commons (public domain) — Commercial OK: yes — official insignia: no implied endorsement by the state/organisation; replaced 2026-11-04 (old archival flags had unverified licence)
- **country/spain-africa-cities/ggt/props/raw_castle.jpg** (prop) — sha1 `262e18e46e9e` — Source: in-house: generated 2026-11-04 KST with Grok Bot GenerateImage on green screen (no reference assets), chroma-keyed by engine.py — Licence: Own generated asset (GlobeFlip) — Attribution: none — Commercial OK: yes
- **country/spain-africa-cities/ggt/props/raw_fence.jpg** (prop) — sha1 `83e6a0b0b204` — Source: in-house: regenerated 2026-11-04 KST (t884u icon audit) with Grok Bot GenerateImage on green screen, style refs = our own props only, chroma-keyed by engine.py — Licence: Own generated asset (GlobeFlip) — Attribution: none — Commercial OK: yes
- **country/spain-africa-cities/ggt/props/raw_taxi.jpg** (prop) — sha1 `4eedd861094c` — Source: in-house: generated 2026-11-04 KST with Grok Bot GenerateImage on green screen (no reference assets), chroma-keyed by engine.py — Licence: Own generated asset (GlobeFlip) — Attribution: none — Commercial OK: yes
- **country/spain-africa-cities/ggt/props/spain_flag.png** (flag) — sha1 `181b0c95d5c8` — Source: https://commons.wikimedia.org/wiki/File:Flag_of_Spain.svg — Licence: Public domain (Wikimedia Commons; restrictions: insignia) — Attribution: Courtesy: flags from Wikimedia Commons (public domain) — Commercial OK: yes — official insignia: no implied endorsement by the state/organisation; replaced 2026-11-04 (old archival flags had unverified licence)
- **country/alaska-purchase/ggt/portraits/seward_src.jpg** (portrait_source) — sha1 `8c7668accb5d` — Source: https://commons.wikimedia.org/wiki/File:Hon._William_H._Seward,_N.Y._Secretary_of_State_-_NARA_-_528448.jpg — Licence: Public domain (pre-1929 photograph; artist Mathew Benjamin Brady) — Attribution: Portrait of William H. Seward: Mathew Benjamin Brady (public domain, via Wikimedia Commons) — Commercial OK: yes — unmodified Commons download
- **country/alaska-purchase/ggt/portraits/seward_cut.png** (portrait) — sha1 `2119ccf9a7d3` — Source: https://commons.wikimedia.org/wiki/File:Hon._William_H._Seward,_N.Y._Secretary_of_State_-_NARA_-_528448.jpg — Licence: Public domain (pre-1929 photograph; artist Mathew Benjamin Brady) — Attribution: Portrait of William H. Seward: Mathew Benjamin Brady (public domain, via Wikimedia Commons) — Commercial OK: yes — greyscale cut-out made by us (portraits/cutout.py)
- **country/alaska-purchase/ggt/portraits/alexander2_src.jpg** (portrait_source) — sha1 `7f75e90a1cdf` — Source: https://commons.wikimedia.org/wiki/File:Alexander_II_of_Russia_photo.jpg — Licence: Public domain (pre-1929 photograph; artist Attributed to W. & D. Downey) — Attribution: Portrait of Alexander II: W. & D. Downey (public domain, via Wikimedia Commons) — Commercial OK: yes — unmodified Commons download
- **country/alaska-purchase/ggt/portraits/alexander2_cut.png** (portrait) — sha1 `a7d5d7412a81` — Source: https://commons.wikimedia.org/wiki/File:Alexander_II_of_Russia_photo.jpg — Licence: Public domain (pre-1929 photograph; artist Attributed to W. & D. Downey) — Attribution: Portrait of Alexander II: W. & D. Downey (public domain, via Wikimedia Commons) — Commercial OK: yes — greyscale cut-out made by us (portraits/cutout.py)
- **country/alaska-purchase/ggt/portraits/stoeckl_src.jpg** (portrait_source) — sha1 `1d56416d38d0` — Source: https://commons.wikimedia.org/wiki/File:Eduard_de_Stoeckl.jpg — Licence: Public domain (pre-1929 photograph; artist Mathew Benjamin Brady) — Attribution: Portrait of Eduard de Stoeckl: Mathew Benjamin Brady (public domain, via Wikimedia Commons) — Commercial OK: yes — unmodified Commons download
- **country/alaska-purchase/ggt/portraits/stoeckl_cut.png** (portrait) — sha1 `9c513ea7d21e` — Source: https://commons.wikimedia.org/wiki/File:Eduard_de_Stoeckl.jpg — Licence: Public domain (pre-1929 photograph; artist Mathew Benjamin Brady) — Attribution: Portrait of Eduard de Stoeckl: Mathew Benjamin Brady (public domain, via Wikimedia Commons) — Commercial OK: yes — greyscale cut-out made by us (portraits/cutout.py)

## Changes made in this audit

- Replaced all 9 flag PNGs (alaska: russia/uk/usa; egypt: belgium/egypt; spain: eu/morocco/portugal/spain). Old ones came from geo_template/assets/archival with licence 'unverified' or no record. New ones: Wikimedia Commons 1280px renders of the official Flag_of_*.svg files, licence Public domain (insignia restriction: no implied endorsement). Old files kept in `_bak_flags_1104/`.
- meta.json descriptions (+ all 24 localizations): added Credits block with EOX CC BY 4.0 text and AI-voice disclosure.
- ggt_build.py validate: new licence gate (asset_audit).
- Flags are also used as map fill textures (emphasis `flag`, TYPES.md): Alaska russia/usa/uk (Canada 1867 = British North America), Spain spain/morocco/portugal. Same PD Commons files, same sha1 as above.


Props carry `style_family` in ASSET_LICENSES.json (house style `glossy3d-v1`: glossy stylised 3D game-icon render, soft upper-left light, on green screen); the QC rubric icon_style score uses it (QC_RULES.md).

## ICON_QUALITY (t911u, 2026-11-05 KST)

Only premium assets may appear as icons. `ASSET_LICENSES.json` field `icon_quality`:
- `premium`: the 13 `raw_*` props, which are layered and 3D-shaded with a soft contact shadow, subtle gloss and a top-left key light, plus a white die-cut keyline from `prop_sprite`.
- `premium_medallion`: the 9 flag sources. They are flat by nature (licence-clean) and are only ever drawn through `anim.premium_medallion` (bevelled rim, cloth folds, edge vignette, inner shadow, gloss, 2-layer drop shadow).

Blocking `ICON_QUALITY` (engine/Alaska check) rejects:
- any sprite not on this whitelist
- any `anim.icon_sprite` primitive
- any string route icon (`PathProp('ship', ...)`)
- any emoji

The spec is at /workspace/research/ggt_refs/GGT_UNIFIED_SPEC.md, section 6.

## Icons (icon_disc-v1 — Lucide ISC)

- House system (t932u): **one** glyph set (Lucide, ISC), **one** container (white circle disc + red accent ring + soft shadow), template palette only (WHITE / CHAR / RED / ACC), size grid S/M/L = 65/86/108 px.
- Measured from LAYOUT.md: GGT "white disc + red ring"; ref3 discs 4–6 % W, shadow offset ≈4 / blur ≈6; pop 0.4–0.6 s with overshoot; idle bob/breathe (MOTION.md / LIVING).
- Credit token (no URL): `Icons: Lucide (ISC)`.
- Network t12 end badge: large red disc with the white Lucide map-pin glyph from `assets/icons/system/map_pin.png` (ISC). Credit token: `Icons: Lucide (ISC)`.

- Fluent Color assets kept on disk but `icon_quality: retired` — not the house style.
- Known FAIL: egypt `raw_sun.jpg` (busy non-system prop).

## models3d library (t947u, 2026-11-05 KST)

In-house rendered prop library at `assets/models3d/props/` (92 usable PNGs + soft `_shadow` layers + yaw variants). Contact sheet: `assets/models3d/LIBRARY_sheet.jpg`. Side-by-side vs USER_MIN_BAR: `LIBRARY_vs_REF.jpg`. Machine index: `MANIFEST.json`.

**House look:** matte white/light-grey solid, upper-left key light, soft cast shadow, 3/4 top-down ortho, transparent PNG. Renderer: Blender 4.2 Cycles (`scripts/render_prop.py`).

**Sources (commercial OK only):**
- Kenney kits (CC0 1.0) — watercraft, car, city suburban/commercial, nature, train, pirate, tower-defense, castle, modular, space, characters — https://kenney.nl / OpenGameArt mirrors
- NASA 3D Resources (public domain U.S. Government work) — https://github.com/nasa/NASA-3D-Resources
- Poly Pizza models (CC0 or CC-BY 3.0) — authors recorded per-file in MANIFEST.json (Quaternius, Poly by Google, and others). CC-BY requires attribution in credits when used.

**Not committed:** raw meshes (`assets/models3d/raw/` gitignored). Re-fetch: `bash assets/models3d/scripts/download_models.sh` then `batch_render.sh`.

**Wiring:** `anim.library_sprite` / `anim.LibraryProp` / `Warship` / `icon_sprite(..., style='extrude')` prefer the library. Plane/people *counts* stay flat silhouettes.

**QC drop:** empty renders `pp_soldier`, `pp_tank_alt`; overly dark `td_tower_square`. Pentagon has no library match yet — keeps prior extrude/pentagon.png.


## Factory modules (2026-11-10 KST)

Data-driven Network / Flow / Heatmap / Timeline / Story engines. Commercial-safe sources only.

- Natural Earth 10m populated places and marine polygons — Public domain. Attribution: Courtesy: Natural Earth.
- EIA World Oil Transit Chokepoints Table 1 — Public domain (U.S. government work). Attribution: Courtesy: U.S. Energy Information Administration. Retrieved 2026-11-10 from the EIA chokepoints analysis page (URL recorded in `data/eia_chokepoints.json` and ASSET_LICENSES.json; do not paste the URL into YouTube titles or descriptions — META_URL).
- **Not used:** TeleGeography submarine cable map geometries (`cable-geo.json` / `landing-point-geo.json`). Those files are CC BY-NC-SA 3.0 (non-commercial). Network corridors are great-circles between Natural Earth landing cities, labelled as such.
- Heatmap demo uses Natural Earth POP_MAX points. The engine accepts GHSL (CC BY 4.0, European Commission) or WorldPop (CC BY 4.0) grids; none are bundled in this commit.
- **Clouds** — original procedural billow (`modules/extras.py` `draw_clouds`); see `assets/clouds/LICENSES.md`. Not sampled from reference videos.
- Basemap for module demos: `/workspace/research/basemap/bm_land_ne_bathy_8192.jpg` (NASA Blue Marble + Natural Earth bathymetry; already listed above).

- **Natural Earth II** (Brazil parchment Stage A) — Public domain (Natural Earth / Tom Patterson). Source: https://naciscdn.org/naturalearth/10m/raster/NE2_LR_LC_SR_W.zip (and the HR `_DR` already stored at `/workspace/research/basemap/NE2_HR_LC_SR_W_DR.tif`). Attribution: Courtesy: Natural Earth. Commercial OK: yes. Used as the graded parchment basemap (`modules/basemap_style.py`); we do not redistribute a cropped ref frame.
- **Natural Earth 50m / 110m land + lakes** — Public domain. `/tmp/ne/ne_50m_land.shp`, `ne_50m_lakes.shp`, `ne_110m_land.shp`, `ne_110m_lakes.shp` from https://naciscdn.org/naturalearth/. Used for coastline masks and edge-IoU (dilation documented as 6 full-res px ≈ 0.56 % of 1080).
- **Roboto** (copy-mode captions) — SIL Open Font License 1.1. `/usr/share/fonts/truetype/sand-box/google/Roboto/Roboto-VariableFont_wdth,wght.ttf`. Attribution not required for rendered text. Identified by glyph matching against the Brazil captions (weight 500).

## Japan GSI 地理院タイル (added 2026-11-10 JST)

- **gsi_seamlessphoto** — 全国最新写真（シームレス）, category 2 photo tiles.
  Commercial OK under 国土地理院コンテンツ利用規約 / PDL 1.0 with 出典明示
  and a processing credit. No Survey Act 申請. Full quotes:
  `assets/gsi/LICENSES.md`. Attribution: 出典：国土地理院（地理院タイル
  全国最新写真（シームレス） https://maps.gsi.go.jp/development/ichiran.html ）を加工して作成.

- **Montserrat** (timeline year flare, boundary/network titles) — SIL Open Font License 1.1. `/usr/share/fonts/truetype/sand-box/google/Montserrat/Montserrat-VariableFont_wght.ttf`. Attribution not required for rendered text. Used at weight 700 for the ref3 "1979" counter and the ref4 f_0169 white date title.
- **Natural Earth 10m admin-0 countries** — Public domain. `/tmp/ne/ne_10m_admin_0_countries.shp`. Used to union the 1979 Soviet Union (15 republics, exact ADMIN match) and to build the f_0169 Manchuria+Korea fill (China ∩ bbox ∪ North Korea ∪ South Korea) plus Japan. Attribution: Courtesy: Natural Earth.
- Network t12 Pacific-centred crop wraps the mercator at the antimeridian; the raster itself is the already-licensed BM + NE bathymetry plate. No new imagery was downloaded.

- **Natural Earth 10m admin-1 states/provinces** — Public domain. `/workspace/next6/eng_test/b1/data/ne10_adm1/ne_10m_admin_1_states_provinces.shp`. Used to build a 1945 Manchukuo polygon (Liaoning + Jilin + Heilongjiang, plus eastern Inner Mongolia clipped to the Xing'an / Hulunbuir arm and northern Hebei clipped to Rehe). We do not redistribute the full shapefile. Attribution: Courtesy: Natural Earth.
- **1945 Manchukuo extent** — derived by us from the NE 10m admin-1 provinces above (public domain). Not a third-party historical GIS file. Recorded 2026-11-10.


- **Hammer and sickle emblem** — Public domain official symbol, file from Wikimedia Commons (`File:Hammer and sickle.svg`). Vendored at `assets/emblems/hammer_sickle.svg`. Used (recolored gold, plus a constructed five-point star and glow) on the 1979 timeline t4 still, placed on western Russia. Attribution not required. Commercial OK: yes. Recorded 2026-11-10.
- **1945 Manchukuo western extent** — checked against Wikimedia Commons `File:Manchukuo_map.png` (CC0, WikiEditor2004), a 1933–1945 outline that includes the Rehe (Chengde / Jehol) lobe and the Hulunbuir / Xing'an arm. We still derive the fill from Natural Earth 10m admin-1 (public domain); the CC0 map is a visual check only and is not bundled. Recorded 2026-11-10.

- **Japan GSI 地理院タイル 全国最新写真（シームレス）** (`seamlessphoto` z18, Urakami / Nagasaki).
  国土地理院コンテンツ利用規約 = 公共データ利用規約 PDL 1.0. Category 2 photo tiles:
  出典の記載のみ、申請不要, commercial OK. On-frame credit:
  出典：国土地理院（地理院タイル 全国最新写真（シームレス）を加工して作成）.
  Full quoted terms in `assets/gsi/LICENSES.md`. Cached at
  `data/street/gsi_urakami_z18.jpg`. Nagasaki is outside the GRUS / Axelspace
  box, so no extra Axelspace credit. Primary street plate for story t4
  (module A's camera t9.2). EOX Sentinel-2 2016 + OSM remain the fallback.
  Recorded 2026-11-10.
- **Kenney explosion / fire plates** (CC0 1.0) — already vendored at
  `assets/blasts/` (`explosion03.png`, `fire_01.png`, and siblings; see
  `assets/blasts/LICENSES.md`). Used as photographed yellow-white glow /
  pinkish-halo sprites on timeline t8 in place of procedural spike stars.
  Recorded 2026-11-10.

## Pilot 1 — Red Sea Europe–Asia cables (Hidden Networks), 2026-11-10 KST / Asia/Seoul

Built on `box/ggt-factory-modules-ready` factory modules via `pilots/red-sea-europe-asia-cables/scenes.py`. No new raster, vector, portrait, or prop files were downloaded.

- **Basemap preset:** `satellite` (`BasemapStyle('satellite')`). Hidden Networks is modern infrastructure, so parchment is not used (parchment is reserved for history / exploration). Raster is the already-licensed NASA Blue Marble land + Natural Earth 10m bathymetry mercator (`/workspace/research/basemap/bm_land_ne_bathy_8192.jpg` / `bm12000.jpg` + `ne_bathy_8192.png`).
- **Network geometry:** Natural Earth 10m populated places already recorded in `data/landing_cities.json` (Mumbai, Aden, Djibouti, Jeddah, Suez, Alexandria, Marseille, London, Cape Town, Lisbon). Links are great-circles generated by `modules/network.py`, not surveyed submarine-cable routes.
- **Mute rings:** Natural Earth admin-0 country polygons (Egypt, Saudi Arabia, Yemen, Djibouti, Eritrea, Sudan) via `boundary.country_rings` — already licensed above.
- **Not used:** TeleGeography `cable-geo.json` / `landing-point-geo.json` (CC BY-NC-SA 3.0, non-commercial). Those sources are cited only as fact claims in `pilots/red-sea-europe-asia-cables/sources.json`.
- **Fact claims (not assets):** TeleGeography, Alan Mauldin, “The Red Sea: A Key Subsea Cable Crossroads Under Siege” (2024-01-17); TeleGeography, “What We Know (And Don't) About Multiple Cable Faults in the Red Sea”; BBC News (2024-02-26) citing HGC Global Communications. URLs live in `sources.json` only (do not paste into YouTube titles or descriptions — META_URL).
- **Chrome / FX:** factory `KineticTrail`, `Stamp`, `ExplosionGlow` (Kenney CC0 plates already vendored at `assets/blasts/`), `CurvedArrow`. No new icons.
- **Sea routes (2026-11-10 evening fix):** cables are routed with `modules.searoute` through water, using Natural Earth landing cities, Natural Earth marine places (`bab_el_mandeb`, `gulf_of_suez`, `gibraltar`, `cape_of_good_hope`, `port_said`; already licensed above), and open-ocean via-points verified wet on the factory ocean grid (Atlantic/Mediterranean mid-sea coordinates, not a third-party cable survey). Still not using TeleGeography shapefiles.
- **Cable pulse:** procedural `soft_disc` glow (own work). No plane icon on this episode. No new sprite files.
- Commercial OK: yes (all geometries and the basemap are public domain / already-cleared factory assets; third-party articles are cited, not copied).

## Type & flag additions (2026-11-15) — serif/script family, KR/KP flags

The 2026-11-12 GeoGlobeTales hook (`X4xOSvcREyI`) is an oversized **serif** country
wordmark; the factory only carried sans faces (Archivo Black, Montserrat, Roboto,
Noto Sans KR). Seven static instances were built from the Google Fonts
repositories (SIL OFL 1.1) by `tools/prep_fonts.py` and are pinned in
`assets/fonts/index.json` (sha256, source URL, axes, licence text path).

| file | family | use |
|---|---|---|
| `PlayfairDisplay-Black.ttf` | Playfair Display Black | the wordmark face (didone-style high-contrast serif) |
| `PlayfairDisplay-Bold.ttf` | Playfair Display Bold | serif map labels |
| `PlayfairDisplay-Italic-Black.ttf` | Playfair Display Italic Black | slanted wordmark |
| `Cinzel-Bold.ttf` | Cinzel Bold | roman-capital country names |
| `CormorantGaramond-SemiBold.ttf` | Cormorant Garamond SemiBold | small-caps historical labels |
| `NotoSerif-Bold.ttf` | Noto Serif Bold | wide-coverage serif fallback |
| `Caveat-Bold.ttf` | Caveat Bold | handwriting / marker annotations |

OFL 1.1: commercial video use allowed, no attribution required for rendered text,
the font files themselves may not be resold. Full licence text per family is in
`assets/fonts/licenses/`. Raw variable fonts are kept in `assets/fonts/src/`
(not used at render time).

`assets/flags/KR.png` and `assets/flags/KP.png` — national flags of the Republic
of Korea and the DPRK from Wikimedia Commons (public domain), added so a Korean
episode can show the small flag card beside the filled country (UK t≈16 grammar).
`modules/qc.check_font_license` blocks a render that names a font file the
manifest does not cover.

## Incheon 1950 — MacArthur portrait (2026-11-15)

Added for the `HexInset` device on `episodes/incheon_1950` (27 Years 0.2 s grammar).
Both files are registered in `ASSET_LICENSES.json` (`portrait_macarthur_nara_6233761`,
`portrait_macarthur_cut`).

| file | kind | source | licence | commercial |
|---|---|---|---|---|
| `assets/portraits/macarthur_nara_6233761.jpg` | portrait_source | Wikimedia Commons `File:General_of_the_Army_Douglas_MacArthur.jpg` (1280 px thumb), NARA 6233761 | Public domain (U.S. federal government work, NARA) | yes |
| `assets/portraits/cut/macarthur_nara_6233761_cut.png` | portrait (greyscale bust cut-out, made by us) | same | same | yes |

Attribution (credit not required — PD federal work, but kept for the record):
General of the Army Douglas MacArthur, Commander in Chief, Far East, ca. 1945 —
U.S. National Archives and Records Administration (public domain, via Wikimedia Commons).
Cut-out recipe: `tools/cutout_portrait.py`, bust/head box and wall clip in
`data/medallion_crops.json` (`box`, `wall`, `wall_sd`, `wall_grow_sd`, `trim`).

`assets/portraits/vitus_bering_engraving.jpg` — mid-18th-century portrait of Vitus Bering
(Wikimedia Commons `File:Vitus_Bering.jpg`, public domain by age). Registered as
`portrait_vitus_bering_engraving`; used full-frame as the `HexInset` painting on
`episodes/diomede_gap` (a period portrait is already its own plate, so it is not cut out).

## 2026-11-15 · `assets/graphics/fundy_minas_nasa.jpg`

Public domain (no credit required). Crop of `data/basemap_cache/regions/fundy_bm8.jpg`,
which `tools/prep_region_plates.py` builds from NASA GIBS `BlueMarble_NextGeneration`
(EPSG:3857, GoogleMapsCompatible_Level8, default time) with the coastline from Natural
Earth 10m admin-0 (PD). Used as the `ArchivePhotoCard` plate in `episodes/fundy_tide`.


## Incheon 1950 — MacArthur at Inchon (2026-11-17)

| file | kind | source | licence | commercial |
|---|---|---|---|---|
| `assets/portraits/macarthur_inchon_mtmckinley_1950_nara531373.jpg` | archive photo | Wikimedia Commons `File:IncheonLandingMcArthur.jpg` (1920 px thumb), NARA NAID 531373, photographer Nutter (U.S. Army) | Public domain (U.S. federal government work) | yes |

Brig. Gen. Courtney Whitney, Gen. Douglas MacArthur and Maj. Gen. Edward Almond observe the shelling of
Inchon from USS Mount McKinley (AGC-7), 15 September 1950. Registered in `ASSET_LICENSES.json`
(`photo_macarthur_inchon_nara531373`).

## Incheon 1950 — Korea base-map plates (2026-11-17)

`assets/basemaps/korea_wide`, `korea_mid` (NASA GIBS Blue Marble Shaded Relief + Bathymetry, public domain) and
`korea_naktong_s2`, `korea_seoul_s2`, `korea_wolmido_s2` ("Sentinel-2 cloudless – https://s2maps.eu by EOX IT Services GmbH
(Contains modified Copernicus Sentinel data 2020)", CC BY 4.0, credit required; sea filled from `korea_mid`).
Baked with `tools/bake_plates.py episodes/v2/inchon_1950/plates.json`; the S2 plates' land colour is matched to
`korea_mid` with `tools/match_plates.py` so zoom handoffs read as one map. Coastlines: Natural Earth (public domain).

## BrandMap — brand logos + regional plates (added 2026-12-04 KST)

Format: `brandmap/README.md`. Three shipped specs — `japan_brands`, `germany_brands`, `usa_brands` — each 8 brands on the admin-1 unit (prefecture / Land / state) their company is headquartered in.

**Trademark.** Each logo is the trademark of its owner and is shown here to identify the company behind a location; they are not affiliated with or endorsing this video. Nominative editorial use: a mark names the company whose headquarters the map is pointing at, at deck size, unaltered (one crop to the emblem where the file stacks emblem over wordmark). No logo is used as a channel identity, thumbnail badge, or endorsement. A brand whose mark Commons does not host as free text-logo is not used.

**Description lines (every upload).**

```
Map: NASA Blue Marble Next Generation via NASA GIBS (public domain). Borders: Natural Earth (public domain).
Each logo is the trademark of its owner and is shown here to identify the company behind a location; they are not affiliated with or endorsing this video.
```

Per-episode descriptions are generated from the spec (HQ address + source URL per brand) by `python3 brandmap/build.py brandmap/spec/<slug>.json --description brandmap/descriptions/<slug>.txt`; the three current files are in `brandmap/descriptions/`.

| brand | owner | episode | Commons file | licence |
|---|---|---|---|---|
| adidas | adidas AG | germany_brands | [File:Adidas Logo.svg](https://commons.wikimedia.org/wiki/File:Adidas_Logo.svg) | Public domain |
| apple | Apple Inc. | usa_brands | [File:Apple logo black.svg](https://commons.wikimedia.org/wiki/File:Apple_logo_black.svg) | Public domain |
| basf | BASF SE | germany_brands | [File:BASF-Logo.svg](https://commons.wikimedia.org/wiki/File:BASF-Logo.svg) | Public domain |
| bmw | Bayerische Motoren Werke AG | germany_brands | [File:BMW.svg](https://commons.wikimedia.org/wiki/File:BMW.svg) | Public domain |
| cocacola | The Coca-Cola Company | usa_brands | [File:Coca-Cola logo.svg](https://commons.wikimedia.org/wiki/File:Coca-Cola_logo.svg) | Public domain |
| exxonmobil | Exxon Mobil Corporation | usa_brands | [File:ExxonMobil Logo.svg](https://commons.wikimedia.org/wiki/File:ExxonMobil_Logo.svg) | Public domain |
| ford | Ford Motor Company | usa_brands | [File:Ford Motor Company Logo.svg](https://commons.wikimedia.org/wiki/File:Ford_Motor_Company_Logo.svg) | Public domain |
| honda | Honda Motor Co., Ltd. | japan_brands | [File:Honda.svg](https://commons.wikimedia.org/wiki/File:Honda.svg) | Public domain |
| ibm | International Business Machines Corporation | usa_brands | [File:IBM logo.svg](https://commons.wikimedia.org/wiki/File:IBM_logo.svg) | Public domain |
| mazda | Mazda Motor Corporation | japan_brands | [File:Mazda logo.svg](https://commons.wikimedia.org/wiki/File:Mazda_logo.svg) | Public domain |
| mercedes | Mercedes-Benz Group AG | germany_brands | [File:Mercedes-Benz Logo 2010.svg](https://commons.wikimedia.org/wiki/File:Mercedes-Benz_Logo_2010.svg) | Public domain |
| microsoft | Microsoft Corporation | usa_brands | [File:Microsoft logo (2012).svg](https://commons.wikimedia.org/wiki/File:Microsoft_logo_(2012).svg) | Public domain |
| nintendo | Nintendo Co., Ltd. | japan_brands | [File:Nintendo logo.svg](https://commons.wikimedia.org/wiki/File:Nintendo_logo.svg) | Public domain |
| nissan | Nissan Motor Co., Ltd. | japan_brands | [File:Nissan 2020 logo.svg](https://commons.wikimedia.org/wiki/File:Nissan_2020_logo.svg) | Public domain |
| nivea | Beiersdorf AG | germany_brands | [File:NIVEA logo 2021.svg](https://commons.wikimedia.org/wiki/File:NIVEA_logo_2021.svg) | Public domain |
| panasonic | Panasonic Holdings Corporation | japan_brands | [File:Panasonic logo.svg](https://commons.wikimedia.org/wiki/File:Panasonic_logo.svg) | Public domain |
| pg | The Procter & Gamble Company | usa_brands | [File:Procter & Gamble logo.svg](https://commons.wikimedia.org/wiki/File:Procter_%26_Gamble_logo.svg) | Public domain |
| sap | SAP SE | germany_brands | [File:SAP 2011 logo.svg](https://commons.wikimedia.org/wiki/File:SAP_2011_logo.svg) | Public domain |
| suzuki | Suzuki Motor Corporation | japan_brands | [File:Suzuki logo.svg](https://commons.wikimedia.org/wiki/File:Suzuki_logo.svg) | Public domain |
| thyssenkrupp | thyssenkrupp AG | germany_brands | [File:Thyssenkrupp AG Logo 2015.svg](https://commons.wikimedia.org/wiki/File:Thyssenkrupp_AG_Logo_2015.svg) | Public domain |
| toto | TOTO Ltd. | japan_brands | [File:TOTO logo.svg](https://commons.wikimedia.org/wiki/File:TOTO_logo.svg) | Public domain |
| toyota | Toyota Motor Corporation | japan_brands | [File:Toyota carlogo.svg](https://commons.wikimedia.org/wiki/File:Toyota_carlogo.svg) | Public domain |
| volkswagen | Volkswagen AG | germany_brands | [File:Volkswagen logo 2019.svg](https://commons.wikimedia.org/wiki/File:Volkswagen_logo_2019.svg) | Public domain |
| walmart | Walmart Inc. | usa_brands | [File:Walmart logo (2025).svg](https://commons.wikimedia.org/wiki/File:Walmart_logo_(2025).svg) | Public domain |

Regional plates (all NASA Blue Marble Next Generation via NASA GIBS, public domain; coastline and admin-1/lakes/state borders from Natural Earth 10m, public domain):

| plate | px | sha256 | note |
|---|---|---|---|
| `germany_bm8.jpg` | 2335×4363 | `3564d8fc4779cee5` | Germany (16 Länder) for the BrandMap template — state-scale beats at hd 3-5° and the wide hook at hd 12° |
| `japan_bm8.jpg` | 4428×4910 | `6b325d18ca7c8e69` | Japan (Kyushu..Hokkaido) for the BrandMap template — prefecture-scale beats at hd 3-8° and the wide hook at hd 20° |
| `usa_bm8.jpg` | 7091×3894 | `f99de80bc13afc39` | contiguous United States for the BrandMap template — state beats at hd 7-9° |
| `usa_wide_bm8.jpg` | 2638×1628 | `667b46b307a2da6f` | North America wide plate for the BrandMap US hook (hd ~78°) |

Machine-readable rows: `ASSET_LICENSES.json` → `brandmap` (regenerated by `tools/sync_brandmap_licenses.py`; `--check` fails when it drifts from the logo manifest or a spec).
