# REF_GAPS — systematic ref vs ours (t938u / 2026-11-05 KST)

Method: ref4_OwwIxhPXheI (Coggnize Japan surrender) measured via refmeasure on H264 remux + frame/caption beat audit; plus prior refs (iconref/, USER_MIN_BAR). Released eps not rebuilt.

## ref4 measure (coggnize_japan1945)
- cam_moves_per_10s=4.43 · moving_frac=0.87 · zoom_pct_s_med=3.69 · pan_h_s_med=0.079
- glide_zoom_med=4.3 · glide_pan_med=0.085 · glide_dur_med=1.67 · settle_delay_ms≈500
- pan_follow_per_min=15.5 · hold_ratio_max=1.061 · hold_no_entrance_s=2.83 · longest_no_camera_s=0.67
- transitions: zoom_push_in=1, zoom_pull_out=1, pan_follow=7, dive_zoom_through=1, hard_cut=2, whip_blur=0
- entrance_styles: snap_pop=4, flash_or_whip=4, draw_or_wipe=1

## Technique ledger (one line each)

### Graphics / props
- extrude_warship — **implemented** — `Warship()` / extrude_v1 ship + wake dashes; ICON_QUALITY + REF4_KIT (wake=True)
- count_grid (yellow soldier rows) — **implemented** — `CountGrid()` / `count_grid_sprite`; REF4_KIT n≥6; silhouette_v1 yellow tone
- faction_medallion_octagon — **implemented** — `FactionMedallion(shape='octagon')`; premium_medallion; faction colours
- faction_medallion_circle — **implemented** — `FactionMedallion(shape='circle')`
- flag_pin — **implemented** — `FlagPin()` + wave_flag preset
- road_sign_choice — **implemented** — `RoadSign()` GOOD/BAD CHOICE prop
- prohibition_stamp — **implemented** — `ProhibitionStamp()` + overlay helper; stamp entrance
- curved_arrow — **implemented** — `CurvedArrow()` bezier + head; REF4_KIT bulge≥0.15
- explosion_glow — **implemented** — `ExplosionGlow()` city blast; flash_or_whip entrance
- handshake_prop — **implemented** — `Handshake()`
- front_line_markers — **implemented** — `FrontLine()` marching dots along geo path
- conflict_splatter — **implemented** — `ConflictSplatter()` blotchy tint inside rings
- date_banner — **implemented** — `DateBanner()` tilted date plate
- territory_tint (red empire / yellow Manchuria/USSR) — **implemented** — `TerritoryTint(faction=...)` → FillWipe
- kinetic_caption_trail — **implemented** — `KineticTrail()` yellow trailing words
- brand watermark corner — **rule / not ours** — Coggnize chrome; we keep series title CHROME≤2.5s only

### Camera / transitions
- dive_zoom — **implemented** — `DiveZoom(line,anchor,km)` + director push-in; measured dive_zoom_through
- cam_tilt_rotate — **implemented** — `CamTilt(line)` → `_apply_tilt` mid-glide lateral nudge
- pan_follow — **implemented** — director follow + CAM_REACT; ref 15.5/min → keep SPEED/GLIDE bars
- zoom_push_pull — **implemented** — planner mid_zoom + DiveZoom; CAM_SMOOTH zoom≤40%/s
- hard_cut rarity — **rule** — whip_blur=0 on ref4; Flash/Whip reserved; no new hard-cut helper
- high_moving_frac (≥0.70) — **rule** — HOLD_DRIFT + mid-glides; camera_grammar HOLD_EMPTY; CAM_REF4.moving_frac_min documented
- settle_delay ≈0.5s — **implemented** — director CFG.settle=0.50; `GraphicChain()` enforces gaps
- graphic_chain — **implemented** — `GraphicChain(steps)` orders entrances after settle
- flash_burn (nuclear/film leak) — **implemented** — `FlashBurn(side=...)`
- CAM_REACT ≤0.35s — **implemented** — already; matches ref entrance-in-fast share
- CAM_SMOOTH pan≤0.35 H/s — **implemented** — already
- HOLD_DRIFT pan+bearing, no hold zoom — **implemented** — already; ref hold_ratio_max≈1.06
- HOLD_ZOOM ≤1.22 — **implemented** — already (headroom over ref 1.06)
- GLIDE min 0.55s — **implemented** — already; glide_max raised to 2.10 for ref 1.67 med

### Icon house style (prior + ref4)
- extrude_v1 landmarks (WTC/Pentagon/ship/rocket/pyramid) — **implemented** — ICON_QUALITY systems allowlist
- silhouette_v1 movers (plane/person/ban/…) — **implemented** — no container; white/red/yellow
- hero_prop_v1 document — **implemented**
- icon_disc-v1 / Fluent Color — **rejected** — retired; ICON_QUALITY fails retired systems
- ICON_MOTION_MEANING semantic presets — **implemented** — sail/fly/walk/wave_flag/…
- icon size grid / SIZE check — **implemented** — already

### Colour / map treatment
- desaturated map + saturated faction tints — **implemented** — TerritoryTint + CountryFill emphases
- Manchuria yellow regional tint — **implemented** — faction=`manchuria`/`ussr`
- explosion over desaturated city close-up — **implemented** — ExplosionGlow + DiveZoom pair
- ocean bathymetry look — **rule / basemap** — Esri/satellite basemap choice; no LUT invent; document only

### Timing / QC bars
- entrances_per_10s ≈3.3 — **rule** — BEAT_SYNC + auto_beats; floor already
- entr_in_fast_share high — **rule** — CAM_REACT + snap_to_words; measured alignment
- REF4_KIT field checks — **implemented** — `ref4_kit_check` wired in engine.check

### Deferred (reason)
- type-path wake polish on released alaska/spain/egypt — no rebuild (Routinizer)
- photoreal raw_* story props — keep freeform cutouts for story objects only
- SFX whoosh pack per icon pop — needs asset pack; snap_to_words exists
- graded LUT warmer ocean — basemap licence risk; document only
- octagon medallion as default person_style — **rule** — Person() stays circle (ref3); war/history beats call FactionMedallion explicitly

## t938u-fix prop QC (2026-11-05)
- warship extrude rebuilt (bow/island/turret/funnel/shadow/V-wake) — **implemented**
- FactionMedallion default **circle** + red ring + PD Hirohito (`assets/portraits/hirohito_emperor_showa_1928.jpg`, Commons PD) — **implemented** (octagon optional)
- WTC/Pentagon on satellite tile with long cast shadow, rings, labels, 2 planes — **implemented** (`wtc_pentagon_on_map.jpg`)

## t944u prop QC (user: angular medallion + 3D + S2)
- FactionMedallion: **octagon** + thin neutral grey border (no thick red / no red glow); head-biased large face; soft drop shadow; name pill — **implemented**
- warship / WTC / Pentagon / planes: extruded side faces + soft gradient contact/cast shadows — **implemented**
- test basemap: EOX S2 cloudless 2016 (`prop_japan_sea`, `prop_neus`) natural sea — **implemented** (credit required)

## t945u / t947u REF_DIFF + medallion
- REF_DIFF blocking rule — **implemented** (`ref_diff.py`, `QC_RULES.md`); run on every comparison sheet before send
- FactionMedallion off-centre over country, bust crop, thin grey octagon, name pill overlap — **implemented**
- warship/WTC hand geometry — **deferred** to free CC0 3D model library (t947u); do not hand-build further
