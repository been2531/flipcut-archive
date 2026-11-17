# FlipCut GGT — modules & pipeline (refactor 2026-10-29)

One command builds an episode end-to-end, incrementally:

```
python3 geo_template/flipcut.py build <slug> [--release] [--sync] [--force tts:L03,render,...] [--only STAGE,..] [--from STAGE]
python3 geo_template/flipcut.py status <slug>          # per-stage state / last timings
python3 geo_template/flipcut.py clean  <slug> [--purge-cache]
```
(`python3` auto re-execs into `/workspace/venv-map`; mixkit / TTS still run in their own interpreters.)
State + timings: `country/<slug>/ggt/qc/flipcut_stages.json`. **Nothing is ever uploaded or scheduled.**

## Stage graph

```
episode.json ─► spec ─► tts ─► maps ─► assets ─► build ─► thumb ─► preflight ─► render ─► mix ─► qc ─► meta ─► package ─► cleanup ─► (sync)
                 │       │       │        │                 │          │            │        │
                 │       │       │        │                 │          │            │        └ .fc_cache/<slug>/mix_<hash>.wav
                 │       │       │        │                 │          │            └ .fc_cache/<slug>/chunks/*.mp4 + manifest.json
                 │       │       │        │                 │          └ key = code_sig + src/spec/lines/meta/thumb/words/takes/L*_c.wav
                 │       │       │        └ fc_assets.check/warm (shared sprite cache, fork-inherited)
                 │       │       └ mapr3 graded+feathered layer .npy cache (maps3/_grade/_lcache, LRU 4 GB)
                 │       └ text-hash check; NEVER re-voices existing takes unless --force tts / tts:Lxx
                 └ fc_spec.load (declarative → actors/camera/captions)
```

| # | stage | cache key / skip rule | notes |
|---|---|---|---|
| 1 | spec | episode.json + code | fc_spec.load; gate text synthesized for preflight |
| 2 | tts | lines.json + L*_c.wav sigs | missing lines → synthesize; text drift → **warn only**; `--force tts:L03` re-voices one line (old takes backed up to `tts/_prev_<ts>/`) |
| 3 | maps | LAYERS + mosaic sigs + GRADE | `mapr3._layer` npy cache, ~0.3 s/process instead of 2.6 s |
| 4 | assets | spec asset list | missing sprites fail the stage |
| 5 | build | TOT | actors, timeline, frame count |
| 6 | thumb | thumb file | keeps existing `thumb/thumb_<slug>.jpg`; else still + `thumbs/compose.py` |
| 7 | preflight | code_sig + all inputs | full `preflight.py [--release]`; FAIL stops the chain |
| 8 | render | per-chunk signature (120 frames) | fork pool, `EPJ` workers (default 3); only changed chunks re-encode |
| 9 | mix | timeline + sfx + takes | mixkit2, −17 LUFS, verifies audio stream and 41–43.5 s |
| 10 | qc | — | vehicle close-ups from `qc_anchor` (spec `qc_closeups`) + 12-up sheet |
| 11 | meta | meta.json | validates; drafts with `doNotUpload: true` if missing. Prepared only |
| 12 | package | — | copies `ggt/<slug>.mp4` + qc sheet to the episode root |
| 13 | cleanup | — | deletes `build_ggt/parts`, `video.mp4`, `mix.wav`; prunes render cache to `FC_CACHE_GB=3` |
| 14 | sync | only with `--sync` | `bash /workspace/next6/flipcut_sync.sh` |

### Render chunk signature (fc_render.chunk_sigs)
code hash of every loaded eng_test module except NON_PIXEL (flipcut, fc_post, fc_assets, fc_render, preflight, qc_kit, qc_gt, compose, opening_sig) · layer files, LAYER_SPEC, grade, TOT, encoder, vignette · per-frame camera view/postfx/shake/blur/tilt/globe/roll · captions overlapping the chunk · signatures of actors alive within ±1.5 s · thumbnail (chunk 0).
Encoder unchanged: libx264 medium, crf 15, yuv420p; thumbnail baked into frames 0–1.

## Modules (geo_template/)

| module | what | main API |
|---|---|---|
| `fc_geo.py` | geo helpers previously copy-pasted per episode | `catmull(pts,n_seg)`, `dest(p,brg,d)`, `hav(p,q)`, `km(k,lat)`, `V(lon,lat,k)`, `sc(view,p)`, `screen_path(view,pts)`, `iso_rings(iso)` |
| `fc_actors.py` | parameterized reusable actors (no banned 2D primitives) | `FCActor` (envelope, bob, label pill, `screen_px`), `draw_label`, `named(name, base, **class_attrs)`, `REGISTRY` |
| `fc_spec.py` | declarative episode loader | `load(ep_file)`, `run(ns)`, `spec_text_for_gates(S)`; time language `a:L02+0.7`, `b:L01-0.15`, `w:L08:12+0.25`, `on:L03:6`, `TOT-0.08`; geometry refs `@NAME` |
| `fc_render.py` | fork-pool chunked incremental renderer | `render_video(ep, B, P, chunk, force)`, `warm(ep)`, `prune_cache()` |
| `fc_assets.py` | shared sprite resolution/cache | `resolve(name)`, `check(spec)`, `warm(ep)` |
| `fc_post.py` | post stages | `thumb(ns)`, `closeups(ns)`, `meta(ns)`, `package(ns)` |
| `fc_hero.py` | hero 3D sprites + hero camera (lesson L012) | `sprite(cv,file,x,y,len_px,ang,al,shadow)` (full-res hero_lib/icons_hf, offset shadow, no halo), `size_for(view,size)`, `geo_along(pts,u)`, `HeroTrackCam(base, shots)`, `hero_windows(cam)`, `lib()`, `lib_item(id)` |
| `flipcut.py` | pipeline orchestrator | see top; also `lessons`, `add-lesson`, `lib list|promote` |
| `LESSONS.json` / `LESSONS.md` | lessons ledger (L019) | every correction -> rule + enforcement (`preflight:<gate>` / `actor:<module>` / `review:<item>`) |
| `assets/hero_lib/HERO_LIB.json` | reusable hero 3D asset / FX registry (L018) | items: id, type, actor/fn, params, files, min_px, status candidate->approved, episodes, preview |

### fc_actors catalog
| actor | key params | used by kourou-rocket as |
|---|---|---|
| `ShipVoyageFX` | `route, dur, ph0, span, ribbon, card, count, ship_scale`; `qc_anchor` | TransatlanticShipFX (L01) |
| `BlockedTrajectoriesFX` | `tracks, stagger, grow, x_at, x_r, col, width, dash, speed` | EuropeBlockedLaunchFX (L02) |
| `CorridorFan` | `apex, az, half, r_km, open_dur, a_fill, col, grad, edge, edge_dark` | WindowFan (L03) |
| `GlowSplineFX` | `spline, col, core_w, glow_w, head, grow, halo` | EquatorialSpinFX (L04, `class_attrs: {phenomenon: true}`), EquatorialSafeZoneFX (L07) |
| `LaunchSequenceFX` | `track, dur, trail, rocket_scale, booster`; `qc_anchor` | ArianeLaunchFX (L05) |
| `PhotoCalloutFX` | `photo, sats` | JWSTOrbitFX (L06) |
| `PayoffRoutesFX` | `routes, riders=[{spline,file,px,dur,delay,glow,plume,loop}], nodes=[{at,col,r}]` | KourouPayoffFX (L08) |
| `CorridorFan` + | `rays={n,dash,speed,w,a}` flowing azimuth dashes, `sweep={period,width,a}` radar beam | WindowFan (L03) |
| `GlowSplineFX` + | `sweep={period,len,n,col,w,a}` travelling comets; entry `"globe": true` = drawn after the globe re-projection | EquatorialSpinFX (L04) |
| `HeroShipFX` | `route, prog=[(t_rel,u)] (PCHIP), size={close_px,wide_px,k_close,k_wide}, wake_k, count`; `hero_kind="ship"`, `hero_min=300`, `geo_at`, `hero_px` | TransatlanticShipFX (L01, hero_lib `ship_container_3d`) |
| `HeroLaunchFX` | `track, dur, accel, size, boosters={at,fall,drift_km,splash_px}, fairing={at}, payload={file,at,px}, smoke, trail, ground`; `hero_kind="rocket"`, `hero_min=250` | ArianeLaunchFX (L05-L06, hero_lib `ariane_rocket_boosters`) |
| `SpeedPinsFX` | `pins=[{at,name,value,fmt,col,off,delay}], stagger, count` (3D pin drop + count-up, no bars); globe-aware | EquatorSpeedPins (L04) |
| `HurricaneBeltFX` | `storms=[{track,r_km,seed,t0,t1}], belt={lat,lon,col,a}, safe={...}` (weather_fx FBM cyclones) | EquatorialSafeZoneFX (L07, hero_lib `hurricane_spiral`) |
| `SeaSurfaceFX` | `tile_km, a, k_full, k_max, drift_kmps` geo-anchored FFT swell, overlay-blended, BMNG land-masked, fades with zoom | sea_ship (L01), sea_launch (L05-L06) |
| `CrossSectionFX` | `profile, water_depth_m, map_line, depth_labels, slide_dur` (screen panel + map tie line) | Baikal / depth shorts |
| `BeforeAfterFX` | `frames[{file,year}], mode=split\|wipe, cycle` | Landsat-style timelapse |
| `SameScaleCompareFX` | `regions[{name,side_km,at}], anchor, drag_dur` | equal-area km compare |
| `DotDensityFX` | `data` CSV/GeoJSON, `dot_scale_px`, `legend` | population / density |
| `ElectionMapFX` | `results` CSV, `as_of`, `flips`, `states_geojson` | 2026 midterms template |
| `CartoonCountryFaceFX` | `at, expression, size_px, party_icon?` + spec `cartoon_faces: true` | country reaction faces |

Common kwargs (FCActor): `fi, fo, bob=(amp,hz), label={text,x,y,size,fg,bg,border,delay,dur,anim,gate,until,bob_k}, screen_px`.

### Writing a new episode
```
country/<slug>/ggt/episode.json   # declarative spec (copy kourou-rocket's as template)
country/<slug>/ggt/ep_ggt.py      # 3-line shim:
    import sys; sys.path.insert(0, "/workspace/next6/eng_test/geo_template")
    import fc_spec; globals().update(fc_spec.load(__file__))
    if __name__ == "__main__": fc_spec.run(globals())
```
Actor entry: `{"beat":"L03","type":"CorridorFan","as":"WindowFan","t0":"on:L03:6","t1":"b:L03","args":[...],"kw":{...},"class_attrs":{...}}`.
`type` is a REGISTRY name or `GS.`/`GM.`/`FX.`/`CS.` + class from ggt_sprites / ggt_motion / ggt_fx / ggt_cinema_skills.

### Hero camera: close-up then pull-back (lesson L012, t679u)
`camera.track = [{"tag": <actor tag>, "t0", "t1", "k": km | [[t, km], ...], "rin": 0.6, "rout": 0.9, "off": [dx, dy]}]` wraps the EaseCam in
`fc_hero.HeroTrackCam`: weight = smoothstep ramp in over `rin` s / out over `rout` s, target = the actor's `geo_at(t)` at width `k`
(log-interpolated keys allowed), `off` places the hero off-centre (lead room).  Outside the ramps the base EaseCam is untouched, so the
pull-back is simply the base path.  Any `hero_kind` actor without a shot gets an automatic 3 s close-up at its `size.k_close`
(`camera.auto_hero: false` to opt out).  Keep `rin` long enough that `max_zoom_v` <= 8.5/s (dive 7,500 -> 60 km needs ~0.95 s).

### Reuse: hero_lib (lesson L018, t681u)
`{"hero": "ship_container_3d", ...}` in an actor entry pulls `type` (= the item's `actor`) and default `params` from HERO_LIB.json; the
episode's own `kw` wins.  `flipcut.py lib list` lists approved first; `flipcut.py lib promote <id> --by "중현 님 tNNNu"` only after
중현 님 approves.  `flipcut.py build` prints the episode's hero_lib refs and any approved items it does not use yet.

### Lessons ledger (lesson L019, t680u)
`flipcut.py build` prints the active lessons; preflight prints which lessons it enforced (gate tag found in preflight.py) and which are
actor-embodied / review-only, and FAILs if a lesson claims a gate that does not exist.  New correction ->
`flipcut.py add-lesson --quote "<their words>" --rule "<rule>" --enforce preflight:<gate>|actor:<module>|review:<item> --ref tNNNu`
(regenerates LESSONS.md).  Gates added 2026-10-29: `[hero-size]`, `[land-only]`, `[static-element]`, `[ending-endpoints]`, `[icon-share]`
(0.63 cap now only on static icons; moving geo graphics count to the 0.42 floor), `[flat-vector]` tag; font floor 34 -> 36 px; pacing
40-44 -> 41-43.5 s.  fc_spec defaults: CountryLabel `float` 4 px idle drift (`label_float: 0` disables), auto hero close-up.

## Shared-core optimizations (affect every GGT episode)
- `mapr3._layer`: graded+feathered RGBA cached as raw `.npy` (`FC_LAYER_CACHE`, `FC_LAYER_CACHE_GB=4`, off: `FC_NO_LAYER_CACHE=1`).
- `mapr3.draw_base`: skips layers fully covered by an opaque upper layer (`FC_NO_CULL=1` disables; ≤1 level diff in 1 px observed).
- `mapr3.post`: vignette paint cached per strength and clipped to the non-transparent ring (bit-identical).
- `ggt_kit._tf`: typeface cache. `GlobeEpisode.main`: `all`/`video` → `fc_render` (legacy xargs path: `FC_LEGACY_RENDER=1`).
- `ggt_cinema_skills._kelvin_wake_field`: `& 255` index fix (crashed with index 256).

## preflight `[no-2d-procedural-art]` gate
Auto-discovers every geo_template module in `sys.modules`, every `fc_*.py`, plus weather_fx / ggt_sprites / ggt_fx / ggt_cinema_skills.
Strict-banned anywhere scanned: drawRect, drawRRect, drawCircle, drawOval, drawLine, drawPolygon, drawArc, drawPoints, drawDRRect.
`drawPath` additionally banned inside vehicle-named classes/functions of `fc_` modules. Legacy exemptions are listed in `_LEGACY_2D_MODULES` and reported (`R["no_2d_legacy_exempt"]`). Negative test (temp `fc_zz_negtest.py` with drawCircle) → FAIL as expected.

## Reuse map — helpers duplicated in legacy hand-written episodes (candidates to import from fc_geo)
| helper | episodes |
|---|---|
| `km` | ai-story, diomede-islands, gibraltar-bridge, kansai-airport, korea-shelters, naro-space-center, netherlands-maeslant, nvidia-story, panama-drought, saemangeum-seawall, starlink-orbit, tibet-nofly, tokyo-gcans, unabomber-mystery, undersea-cables (15) |
| `hav` | diomede-islands, gibraltar-bridge, kansai-airport, naro-space-center, nvidia-story, panama-drought, tibet-nofly, unabomber-mystery, undersea-cables (9) |
| `_catmull` | gibraltar-bridge, panama-drought, starlink-orbit, tibet-nofly, undersea-cables (5) |
| `dest` | kansai-airport, naro-space-center, starlink-orbit (3) |
Legacy episodes were **not** rewritten (they are published; rewriting risks pixel drift). New episodes must use episode.json + fc_*.

## Backups
Old `.bak_*` copies from geo_template were moved (not deleted) to `geo_template/_bak/` (preflight ×6, ggt_fx, thumbs/compose).

## Measured (kourou-rocket, EPJ=3, box shared with Character Manager; 2026-10-29 KST)
| stage | before (manual flow) | after (flipcut) |
|---|---|---|
| tts (unchanged text) | manual `takes_nolock.py` | 0.00 s cached |
| maps / layer grade | 2.6 s × 9 processes | 0.3–0.4 s once (npy cache), forked |
| preflight --release | 25.7 s | 19.0–19.9 s; 0 s when inputs unchanged |
| render video, cold | 71.6–77 s, peak PSS 3.48 GB (RSS 3.73 GB) | 51.7–57.1 s, peak PSS 2.53 GB (RSS 3.7 GB, COW-shared) |
| render, 1 caption timing edit | full re-render | 13.3 s (2/11 chunks) |
| render, nothing changed | full re-render | 0.5 s |
| audio mix + mux | 4.9 s | 4.1 s cold / 2.6 s cache hit |
| thumb / qc close-ups / meta / package / cleanup | manual | < 1.2 s total, automatic |
| **whole build** | ≈ 108 s + manual steps | **75.7 s cold · 18.1 s incremental · 4.6 s no-op** |
Per-frame CPU 0.137 s → 0.096 s (draw_base 49 → 42 ms, post 30 → ~8 ms).

## t682u additions (VO-noun sync + photoreal ship/sea)
- `fc_actors.HeroShipFX(wake_photo=dict(file,length,flow,boil), refract=0.03, deck_glow=dict(t,u0,u1,w,dur,a))`: photoreal sprite +
  photo wake plate (`photo_wake`: two flow-phase copies + boil DisplacementMap, bow copy static) + backdrop refraction of the sea
  (`refract_region`, SaveLayerRec backdrop DisplacementMap - keep the filter object referenced until restore or skia segfaults) +
  soft drop shadow; `deck_glow` highlights the cargo span on a VO word.  HERO_LIB: `ship_rocket_photoreal_3d`, `ship_wake_photoreal`.
- `SeaSurfaceFX(photo="ocean_photo_flat.jpg", glint=dict(file,x,y,r,a))`: mirror-tiled photo ocean + rotated drifting 2nd layer +
  screen-fixed sun-glint lobe, land-masked.  HERO_LIB: `ocean_photo_surface`.
- `FallingStagesFX(drops=[{at,delay,px,spin}], fall)`: spent booster sprites tumble onto map points, land with glow + FBM smoke.
- `shows`: every actor has a class-level noun set (HeroLaunchFX rocket/stage/telescope, HeroShipFX ship, HurricaneBeltFX storm,
  FallingStagesFX stage/rocket); spec entries add more with top-level `"shows": [...]`; CountryLabel text counts automatically.
- preflight `[vo-noun-match]` (L021): each key VO noun (rocket/ariane, stage/booster, ship/voyage/cargo, satellite, storm/hurricane,
  telescope/webb, europe, kourou/spaceport/pad, equator) needs an actor showing it within word-0.3..+0.4 s, else FAIL.
  Adjectives ("equatorial") are intentionally not checked.  Report in qc/preflight.json `vo_noun_match`.
- preflight `[hero-photoreal]` (L022): flat-fill share (5x5 luma std<1.5) of textured hero files (HeroShipFX sprite, wake plate)
  must be <= 0.10 (old toy ship 0.19, photoreal ship 0.02); smooth sprites (rockets) are report-only.  `ship_container_3d` deprecated.
