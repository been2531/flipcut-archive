# geo_template: GeoGlobeTales-style map Shorts, data-driven

An episode is **a script (lines.json → TTS) plus a beat list** (camera keys and actors) in one small Python file.
Everything else comes from the template: base map styles, territory cut-outs, prop library, labels/stamps/counters, captions, music + SFX mix, loop, badge, render and QC.

Reference implementations:
- `country/korea-shelters/ep_gt.py`
- `country/tokyo-gcans/ep_gt.py`
- `country/netherlands-maeslant/ep_gt.py`

## Files

| file | what |
|---|---|
| `gt.py` | template core: geometry, time anchors, base styles, `Cam`, actors, `Episode`, `run` |
| `props.py` | prop library: crisp, shaded 2D-3D-ish icons (`PROPS` dict) |
| `data/adm1.pkl` | Natural Earth 10m admin-1 rings for KOR, PRK, JPN, CHN, NLD, BEL, DEU (lon/lat arrays). Add countries with the snippet below |
| `qc_gt.py` | QC: motion/static %, change interval, loudness, Hangul OCR, loop seam, per-second sharpness vs references, contact sheet, side-by-side vs benchmark + B1v3 |
| `stills.py` | lists the static moments (same metric as QC), to find where motion is missing |
| `montage.py` | `montage.py <dir> t1,t2,… [cols]`: a sheet of `s_<t>.jpg` stills, written under a unique name |
| `../maps3/seamfix.py` | tone-matches aerial map-sheet seams (e.g. GSI 36.000°N) in a mosaic → `<name>_sf.jpg` |

Underneath, it uses `remake/b1v3/mapr3.py` (Mercator mosaic renderer, captions, labels) and `remake/geo3d/epkit.py` (timeline from TTS word timings, parallel render, audio mix via mixkit, mux).
Render with `/workspace/venv-map/bin/python`. Mix and QC run with system `python3`.

## Episode workflow

1. **Write the script.** Put `lines.json` in the episode dir: `{"L01": "...", ...}`. Make the hook line first and the loop bridge line last.
2. **Record TTS.** Run `takes_nolock.py` (Supertonic M1 at 0.90x). It writes `tts/*.wav` and `tts/words.json` (word timings).
3. **Write `ep_gt.py`.** Fill in `CAM`, `A` (the actors) and `Episode(...)` (see the spec below).
4. **Check stills.**
   ```
   /workspace/venv-map/bin/python ep_gt.py still 0.0,1.5,... _scratch/x/s_%.jpg
   python3 montage.py _scratch/x 0.0,1.5,...
   ```
5. **Render.**
   ```
   EPJ=5 /workspace/venv-map/bin/python ep_gt.py all
   ```
   - This writes `<ep>/<slug>.mp4`: 1080x1920, 30 fps, x264 CRF 15, about 12–15 Mbps.
   - Intermediates go to `<ep>/build_gt/`.
   - `EPK_RESUME=1` keeps finished parts when EPJ is unchanged.
   - Each worker holds the mosaics, about 2.5–3 GB, so keep EPJ×3 GB under the box RAM.
6. **Run QC.**
   ```
   python3 qc_gt.py <ep>/<slug>.mp4 <ep>
   ```
   It writes `measure.json`, `sharpness.json`, `contact.jpg` and `compare_vs_refs.jpg`.
7. **Write metadata.** Run `remake/geo3d/mkmeta.py`. It writes the title, description (sources, credits, "Narration: AI voice"), 20 localizations and `meta.json` with `doNotUpload: true`.

## Beat-list spec

### Time anchors
Any time can be a number in seconds or an anchor resolved against the TTS timeline:

| anchor | resolves to |
|---|---|
| `at("L03", d)` | line start + d |
| `end("L03", d)` | line end + d |
| `word("L03", i, d)` | start of word i + d |
| `tot(d)` | episode end + d |

- Anchors support `+` and `-`.
- `Dyn(lambda t, tl: value)` makes any prop keyword time-varying. Example: a phone screen whose route draws on.

### Camera
```python
Cam([(t, lon, lat, scale[, style]), ...], drift=0.025, float_px=55, float_cycles=4)
```
- **scale** is pixels per Mercator radian. Rough guide:
  - 2 500: Japan or Europe
  - 9 000: Korea
  - 20 000: Kanto or the Netherlands
  - 700 000: about 7 km wide
  - 4–9 M: a site, 1–0.6 m/px
- **Easing** is eased in and out with log-scale zoom. Equal consecutive keys form a hold that keeps zooming by `drift`.
- **Float.** A constant-speed circular float (`float_px`, a whole number of cycles per episode) means no frame is ever static, and the loop seam still matches.
- **style** is `sat`, `flat` (vintage GeoGlobeTales colours over the relief) or `parch` (parchment and ink, for history beats). It is inherited until changed, and a change crossfades over 0.35 s.
- **Loop.** Make the last key equal the first (`(tot(0), *V0)`).

### Layers
```python
layers=[(mosaic_name, s_from, s_to, feather), ...]
```
- These are mapr3 mosaics in `maps3/` (`name.jpg` plus `name.json`, built with `fetch2.py` and `stitch.py`).
- Each layer fades in between `s_from` and `s_to`.
- **Rule:** a layer must cover the whole screen at every scale where it is opaque. Coverage needs `s ≥ max(1080/Δx, 1920/Δy)`; `stitch` prints the size. Otherwise its edge shows as a seam.

### Actors
Common keyword arguments:
- `z`: draw order.
- `layer`: `"map"` (drawn with the map; geo-anchored) or `"screen"` (overlay).

Positions take one of these forms:
- `(lon, lat)`
- `("scr", xf, yf)` (fractions of the screen)
- a keyframe list `[(t, lon, lat), ...]` or `[(t, "scr", x, y), ...]`
- a callable

| actor | use |
|---|---|
| `Cutout(t0, t1, shape, tex=flag_img \| col=(r,g,b), thick, lift, popin, label, …anims)` | Territory cut-out. Flag- or colour-textured top, extruded side, drop shadow, white edge. `shape`: `"KOR"` (Natural Earth country), `("JPN","Tokyo")` (admin-1), or a list of lon/lat rings (any polygon: a tank footprint, a field). Anims are keyframe lists `[(t, v)]` or callables: `lift` (float height px), `slide` (dx,dy), `scale`, `rot`, `split={angle,gap}` (push the halves apart), `fill` (0..1 colour wipe, `fill_col`, `fill_from`), `lid` (the top lifts to reveal a glowing underground, `lid_glow`). `minarea` drops tiny islands (default 0.004 deg²; use 0 for small polygons). |
| `Prop(t0, t1, name, pos, size, sound, flip, **prop_kw)` | Icon from the prop library. Bounces in, bobs or animates, and plays its pop sound. |
| `Label(t0, t1, txt, pos, size, serif)` | Map label. `serif=True` gives an ink serif for parchment. |
| `Tag(t0, t1, txt, pos, off)` | Callout pill with a leader line. |
| `Stamp(t0, t1, txt, pos, size, col, rot, box)` | Rubber stamp slam with automatic flash, shake and stamp SFX. |
| `Counter(t0, t1, txt, pos, size, sub, glow)` | **Single-value pop.** It never counts through odd intermediate numbers. |
| `Arrow(t0, t1, p0, p1, dur, col, w, bend, dash)` | Curved arrow that draws on. |
| `Pulse(t0, t1, pos, col, maxr)` | Alert rings. |
| `Border(t0, t1, shape)` | Glowing outline that draws on. |
| `Inset(t0, t1, img, crop, box, aspect, rot, pan, tag)` | Framed picture with Ken Burns. Only for a brief interior beat, and shown at or below source resolution. |
| `Custom(t0, t1, fn(cv, view, t, actor), sounds=[(t, name, dB)])` | Escape hatch. Examples: the Maeslant gates class, pillars, the tunnel, dimension bars. Use `gt.scr(view, lon, lat)` for screen positions. |

### v2 features (from benchmark 2: GeoGlobeTales "This Happens Every Second on Earth", OOlrZEXV_rk)
| feature | API |
|---|---|
| **Prop swarm.** Dozens to hundreds of copies of one icon rain onto an area or pop across it to embody a number. | `Swarm(t0, t1, name, n, area, size, mode="rain"\|"pop", dur, seed, prop_kw)`. `area` is a shape spec, `("box", lon0, lat0, lon1, lat1)` or `("scrbox", x0, y0, x1, y1)`. Copies are cached sprites, so 300 of them are cheap. Spawn order runs north → south. Positions are random: say so in the description if the icons could be read as real locations. |
| **Tilted map plane.** The map is a card in 3D perspective on the blue backdrop, with thickness, a shadow and an oblique sweep. | `Episode(tilt=[(t, pitch_deg, yaw_deg, zoom)])`, eased between keys. It tilts the map and the map-layer actors; screen-layer overlays stay flat. Keep pitch ≤ 36 and zoom 1.05–1.25 so the card fills the frame below the top 12%. |
| **Page flip / fold transitions.** The old scene turns away like a page (about the left edge), or folds toward the viewer (halves about the middle), revealing the new scene. | `Episode(transitions=[(t, "flip"\|"fold", dur)])`. The old frame is frozen at t, and a sweep SFX is added. |
| **Planted big numbers.** An extruded, glowing number sits on the map plane, so it takes the perspective. | `BigNum(t0, t1, txt, (lon, lat), size, glow, sub)` (map layer) |
| **Globe with orbit arcs and multiplier tags.** | `Globe(t0, t1, pos, r, lon0, lat0, spin, pin=(lon, lat), orbits=[dict(rx, ry, rot, speed, tag="x5", tag_t, col)])`. Orthographic shaded globe from the world mosaic, with an orbit arc (back and front halves), a moving dot with a trail, and a pop-in tag. |

### v3: GeoGlobeTales technique set (`research1021/ggt/EFFECTS.md`)
The template follows the measured GGT baseline: one continuous camera over one map, few hard cuts, narration from frame 1, a new element every ~1–1.5 s.

| EFFECTS # | How to use it |
|---|---|
| #1 / #24 continuous camera | `Cam` keys ease (cubic) between targets with log zoom, drift and float. Use camera moves as transitions; keep `transitions=` to at most one page flip per episode (the history/mode change). |
| #2 hook world-zoom + #23 loop | `Cam(..., hook=dict(ll=(lon,lat), s=450, land=1.15, back=1.25))`: frame 0 is this wide world/continent view, the camera dives to the first key by `land` s (easeOutExpo), and from `tot-back` it pulls back out to the same wide view, so the last frame matches frame 0. Make the subject highlight pop at ~0.5–1.0 s, and end actors at `tot(-0.6)` so nothing remains on the final wide shot except the badge. |
| narration on frame 1 | `Episode(head=0.0)` is now the default. |
| #21 captions | `ggt_caption` replaces `M.caption`: plain white Poppins SemiBold 62 px, no box and no outline, faint soft shadow, centred at 70% H, hard switch. `cap_chunks` splits any display chunk to ≤5 words; write the `caps=` dicts as 2–5-word chunks by hand for the nicest breaks. |
| #3 territory slab | `Cutout(..., col=..., hatch=True)`: solid colour, 45° white hatch (`hatch_pitch`), white outline, drop shadow and lift. |
| #5 neon glow | `Glow(t0,t1, shape=admin_spec | line=[pts], col, rim, fill, width, draw, vignette)`: three additive blurred copies plus a crisp core. An area gets a tinted fill with a neon rim; a line draws itself on over `draw` s. |
| #9 labels | `CurveLabel(t0,t1,txt,pts,size,glow=None)` lays a white bold name along a curve, one glyph at a time with tangent rotation. It extends straight past the ends when the text is longer than the curve. `KeyWord(t0,t1,txt,pos,size,col,pill=True)` is the glowing red (or any colour) punch word on a pill. |
| #10 measurements | `Measure(t0,t1,p0,p1,"177 m",sub="(581 ft)",side=±1)`: a white double-headed arrow grows from its midpoint, with a parallel label in both units. `side` picks the side of the line the label sits on. |
| #11 routes | `Route(t0,t1,pts,dur | [(t,progress)], col=yellow, width=18, head="dot" | prop name, dash=False)`: a self-drawing route line with soft glow and a head marker. |

Episodes using v3: korea-shelters (world hook → flag slab, CurveLabel SOUTH KOREA, KeyWord UNDER YOUR FEET, hatched province slabs, yellow Route to a shelter, neon green Glow outline, loop back to the world view), tokyo-gcans (world → field dive, hatched Tokyo/Saitama slabs, CurveLabel SAITAMA, two Measure arrows 177 m / 78 m, cyan neon tunnel Glow, yellow Route with a drop head, KeyWord EVERY SECOND), netherlands-maeslant 60 s (all of the above plus parchment 1953 history mode, a red Zeeland glow, 150+ breach X swarm, a Delta Works CurveLabel and pins, red neon old coastline vs a yellow self-drawing new coastline, dock Glows, #1 globe orbit tag).

### Episode
```python
Episode(slug, ep_dir, layers, cam, actors,
        caps={line: [display chunks]}, music=dict(file, start, db, duck), badge=time,
        gaps={line: s}, default_gap, head, tail,
        extra_sfx=[(t, name, dB)], flashes, shakes, blurs=[(t0, t1, n)])
```
- **Captions** are small, single-line, white, at 67.5% height (inside the 55–72% band). `caps` sets the display chunks per line; by default the line text is used.
- **SFX** are collected automatically from actors, then thinned: the same sound within 0.16 s, or any sound within 0.07 s, is dropped. Names come from mixkit: bell boop clank click ding gong popb rumble siren spk splash stamp sweep thud tick tock whoosh whooshL zap zoom.
- **Mix** targets −17 LUFS and ≤ −1.8 dBTP.

## Props (`props.PROPS`)
Signature: `fn(cv, x, y, size, t, alpha, **kw)`.

`ship(hull, flag, sail)`, `train(col, stripe, cars)`, `siren(on)`, `shelter(post)`, `phone(screen=fn(cv,w,h), rot)`, `lock(open_)`, `cloud(rain, dark)`, `drop`, `wave(h)`, `pump(on)`, `gate(swing, sink, flip)`, `football(spin)`, `coin`, `calendar(month, day, year, col)`, `clock(turns)`, `xmark`, `check`, `tree(col)`, `bunker`, `tower(floors, col, lit)`, `window(grey, seed)`, `mappin(col, icon)`, `magnifier`, `pool`, `weight(txt)`, `pitch(rot)`.

Helpers for new props:
- `body()`: top-lit gradient, side thickness, ink outline and highlight.
- `contact()`: contact shadow.
- `rrect`, `circ`, `poly`, `shade`, `vgrad`, `stamp`, `arrow`.

To preview the props, run `_scratch/propsheet.py`.

## Rules baked in, from the FlipCut ladder
- **Layout.** Nothing in the top 12%. Captions sit inside 55–72%. Nothing under the right button column (x > .85, y .45–.90). The badge goes in the last scene, top-left. There is no mascot and no end card.
- **Loop.** The last frame equals frame 0, and the bridge line reads into line 1.
- **Pacing.** A new visual element about every 1.2 s, and a pattern interrupt (stamp or whip) at 7–10 s.
- **Numbers.** Use single sourced numbers only. Never fake exact data positions: draw schematic, and say so in the description.

## Adding admin-1 shapes
```python
import shapefile, pickle
r = shapefile.Reader("/workspace/next6/eng_test/b1/data/ne10_adm1/ne_10m_admin_1_states_provinces.shp")
# for rec, shp in zip(r.records(), r.shapes()):
#     if rec["adm0_a3"] == "FRA":
#         collect shp.points split by shp.parts into lon/lat arrays under rec["name"]
# then add them to data/adm1.pkl
```

## Licence gate, maps, BGM, routes, word sync (2026-11)

| piece | module / tool |
|---|---|
| **[licence] preflight gate** | `fc_licence.gate()` — archival `assets/archival/LICENSES.json`, icons in `icon_lib/catalog.json`, mosaic tile `src` in `assets/MAP_SOURCES.json`, BGM in `bgm/MANIFEST.json`. Release FAILs on missing entries, `commercial_ok=false`, NC/ND, or unverified archival. CC BY credits → `ggt/qc/licence_credits.txt` merged into `meta.json` description. |
| **Commercial basemaps** | Default `maps3/mosaic_hr.py` / `fetch2.py` stack `usgs+s2y16`. Esri / EOX 2018+ remain in manifests as `commercial_ok=false`; `episode.json` `allow_non_commercial_map` is draft-only (release still FAILs). Regenerate missing JPGs: `python3 tools/regenerate_missing_maps.py [--dry-run]`. |
| **BGM** | `bgm/make_bgm.py` (numpy synthesis, no samples) writes `loop75-{a,b,c}.wav`. `fc_bgm.ensure()` runs at mix time; clear `[bgm]` error if missing. |
| **Sea routes** | `episode.json` → `"sea_routes": {"id": {"from": [lon,lat], "to": [lon,lat], "as": "named_spline"}}` via `searoute-py` (`fc_searoute`). |
| **Word timings** | `fc_wordalign.align_episode()` after TTS (faster-whisper on CPU; WhisperX skipped as too heavy for CPU-only agents). `epkit.Timeline` falls back to proportional word splits if `words.json` is absent. |
| **Episode length** | `episode.json` `"length": {"min": 10, "max": 180}` drives `[naro-pacing]` (no fixed 41–43.5 s default). |

Dev tests: `pip install -r geo_template/requirements-dev.txt && pytest geo_template/tests/`

## Direction modules (Discover-the-Planet style) + 2026 election + cartoon faces

| Actor | Module | Spec highlights |
|---|---|---|
| `CrossSectionFX` | `fc_cross_section.py` | `profile` (dist km, elev m from DEM or spec), `water_depth_m`, `map_line`, `depth_labels` → panel slides in; labels registered in `fc_keepout.extra_labels`. |
| `BeforeAfterFX` | `fc_before_after.py` | `frames[{file,year}]`, `mode`: `split` or `wipe` timelapse. |
| `SameScaleCompareFX` | `fc_same_scale_compare.py` | `regions[{name,side_km,at}]`, `anchor` — equal km scale overlay, drag-in. |
| `DotDensityFX` | `fc_dot_density.py` | `data` CSV/GeoJSON (`lon,lat,value`), animated reveal + legend. |
| `ElectionMapFX` | `fc_election.py` | `results` CSV, `as_of`, `flips`; neutral party fills; only `called` rows colored. Dummy CSVs under `assets/election/`. |
| `CartoonCountryFaceFX` | `fc_cartoon_faces.py` | Requires `"cartoon_faces": true`; expressions `neutral|shocked|smug|sad|happy`; optional neutral `party_icon` donkey/elephant. |

Preflight gates: `[election-cross-check]` (dual CSV via `election.cross_check`), `[football-safe]` when `"tags"` includes `football`, `[cartoon-faces]` blocks face actors without the spec flag.

Proxy stills (540×960): `python3 geo_template/tools/render_module_proxies.py` → `geo_template/demos/proxy/*_proxy.png`. Demo specs: `geo_template/demos/demo_*.json`.

Licence notes: election test boundaries are simplified placeholders — swap in US Census cartographic boundary / Natural Earth admin-1 (public domain) for production. Elevation numbers should cite Copernicus GLO-30 or SRTM PD when sourced from DEM; Landsat-style frames need USGS/NASA licence per `fc_licence` / `MAP_SOURCES.json`.

## v4: completeness pass (Korea first)
| feature | where | notes |
|---|---|---|
| `DotField(t0,t1,pts,col,r,reveal,order,glow,flash)` | gt.py | real point datasets as glowing dots, staged reveal (north to south, radial or random); `embedded=True` plus Cutout `lid_fn` draws them inside the lifted lid |
| `HistTitle` / `PaperFX` | gt.py | GGT history mode: cream serif title with kicker, paper grain, burnt vignette and flicker over the map |
| Swarm `area=("pts", lonlat)` | gt.py | props drop onto real positions |
| Cutout `quiet=True` | gt.py | mutes the per-piece pop sound in staggered groups |
| Cam `hook["ease"]="io"` | gt.py | slower ease-in-out dive, so frame 0 context reads (default stays expo) |
| `phone2`, `document`, `pine`, `bunker2`, `map_screen(osm=…)` | props_premium.py | premium props; phone screens render a real OSM basemap with real points |
| `osm_render.py` | geo_template | OSM extract to a label-free map-app style PNG (© OpenStreetMap contributors, ODbL) |
