# SHOT GRAMMAR LIBRARY: Strategic Battlefield and GeoGlobe shorts

Built 2026-11-11 22:10 KST. This step is planning only: no renders and no module edits.
The storyboard engine reads `refs/shot_grammar.json`: one entry per shot type, with ref examples, duration, style numbers, camera/entrance, implementing module and status.
Use it for visual grammar only. Never reuse their footage, characters or watermarks.

- **Per-type sheets:** `/workspace/review/shot_grammar/NN_<id>.jpg`. Each shows 3 ref frames, then OURS today, then the status. Overview: `/workspace/review/shot_grammar/INDEX.jpg`.
- **Frames and captions:** `/workspace/research/shot_grammar/v/<ch>_<id>/` (`f2/` holds 2 fps frames at 540 px; `v.en.json3`; `contact.jpg` is a 1 fps strip). The mp4s were deleted after sampling.

## Sample (17 new shorts plus the main ref OwwIxhPXheI)

| ch | id | views | s | title |
|---|---|---|---|---|
| cog | WrGEtN6Szm0 | 17.7M | 48 | How India Can CHECKMATE China? #shorts |
| cog | dVH_1ke1D1g | 5.7M | 48 | What If China Attacks Taiwan #shorts |
| cog | mzgh3y1UpKE | 8.8M | 56 | Russia's Main WEAKNESS in Its Geography #shorts |
| cog | UO02hTOkhnk | 8.5M | 52 | Why RUSSIA Used to be Really SCARED of This Place? #shorts |
| cog | zWrGloNe7LI | 1.3M | 58 | Why Japan ATTACKED Pearl Harbor #shorts |
| cog | 8fhTMC5ORcI | 6.5M | 63 | Why is Japan Spending BILLIONS To Protect This Small Rock #shorts |
| cog | ANnG00fU4Io | 2.3M | 47 | BRITAIN Invaded 95% of the World! #shorts |
| cog | C6tsba9x3uw | 3.2M | 58 | China ILLEGALLY Occupied Indian Territory #shorts |
| cog | TrKA0443-Cc | 0.3M | 42 | Why Did Hitler Refused To Invaded This Tiny Country? #shorts |
| cog | wKEVolwFSI0 | 0.1M | 47 | Why This Strait Can Start WW3? #shorts |
| ggt | b-2lOYwi9q8 | 27.2M | 88 | Why North and South Korea Are Still at War 🇰🇷 Enemies After 70 Years 😱 |
| ggt | RFJhzBwVFSs | 1.8M | 60 | How Did the U.S. Defeat Japan 🇺🇸🇯🇵 WWII Battle for Pacific 🌊💥 |
| ggt | -VWk5IDn3CA | 16.3M | 98 | 🇫🇷 France vs England 🇬🇧 🤯 The Hundred Years’ War ⚔️ Joan of Arc 🔥 |
| ggt | xTbZNJCLHQw | 8.4M | 107 | How Switzerland Avoided Invasion in WWII🇨🇭Surrounded by War 🏔️ |
| ggt | DOYcuJz1DJ4 | 6.2M | 98 | How the USA Failed to Invade Canada 🇺🇸🇨🇦 USA vs Canada 🤯 |
| ggt | 50Hvy-PZMaM | 4.8M | 34 | The New Hotspot: Yemen📍 The Red Sea is under attack🗺 #geography #map # |
| ggt | yMplWGXdA3Q | 28.3M | 60 | Why NO Bridge Between Europe and Africa  🌉 The Strait of Gibraltar 🌊 |

Picked from `yt-dlp --flat-playlist`: Coggnize has 342 shorts and GeoGlobeTales 167.
- Coggnize: the war/strategy titles among the top viewed.
- GeoGlobeTales: war/strait titles not already covered by the 12 shorts in GEOGLOBETABLE_BREAKDOWN.md.

## Channel signatures

- **Coggnize** is satellite-based:
  - **neon flat fills** (lime, cyan, orange, crimson; alpha ~1.0) on a dimmed satellite;
  - thick glowing lines;
  - big white heavy-sans captions at mid-frame;
  - flag discs and medallions;
  - giant year numerals;
  - cartoon 3D props (drones, missiles, barrels, warship silhouettes);
  - strike rings;
  - a short parchment flash as a transition.
  - Holds are 2–4 s and something new lands every 0.5–1 s.
- **GeoGlobeTales** alternates satellite and parchment / illustrated maps:
  - flag cards and **3D figurines / dioramas** (soldiers, kings, ships with explosions);
  - red/blue territory **seesaw** fills;
  - aura discs;
  - hatched occupation zones;
  - serif date cards;
  - longer (60–110 s), with a steady 1 s beat.
  - b-2lOYwi9q8 (Korea, 27M) covers the same war as our Inchon plan, as fill seesaws. Our angle (tide / terrain) has to stay distinct.

## Shot types

Status: exists / upgrade / build. Numbers are for 1080×1920. Ref4 arrow stroke and saturation were measured; the rest are read off the 2 fps frames.

| # | Shot type | New? | Dur (s) | Style numbers | Module | Status |
|---|---|---|---|---|---|---|
| 01 | **Country light-up + greyed surroundings** |  | 1.5–3.5 | outline_px 4-6 (white) + 10-16 px soft glow; fill opaque neon/crimson, alpha>=0.9, textured; sat_contrast subject S / outside S >= 3 (grey-out S<=0.1); text_px label 52-64 | boundary.CountryPack + MUTE_OUTSIDE | upgrade |
| 02 | **Front advance / steamroll / seesaw** |  | 2.0–5.0 | edge glow edge 8-14 px, or emblem discs 45-55 px riding the edge; fill opaque faction colour; sat_contrast >=3; text_px date 64-80 | FrontSteamroll (new) + FrontLine (template-only) | build |
| 03 | **Invasion / pincer arrows** |  | 1.5–4.0 | stroke_px 26-30 hero (measured ref4); 12-16 secondary; glow dark drop shadow 4-6 px, no thin neon; color saturated yellow (251,215,2) or red; head 2-2.5x stroke | extras.CurvedArrow -> PincerArrow | upgrade |
| 04 | **Unit / fleet / prop moves** |  | 2.0–5.0 | prop_scale hero 18-22% W; swarm icons 4-6% W each; shadow soft cast shadow; motion slide 1-2 s along path, slight bob | LibraryProp (models3d pp_warship/pp_battleship/pp_jet/pp_tank, staging woe_carrier) | upgrade |
| 05 | **Army / resource count grid** |  | 2.0–4.0 | icon_px 40-56; color single saturated colour; layout rows, pop row by row 0.08 s/icon | extras.CountGrid | upgrade |
| 06 | **Leader medallion / faction badge** |  | 2.0–4.0 | size_px 220-300 hero, 70-90 pins; ring 3-6 px coloured ring; pill yellow name pill 32-40 px text | FactionMedallion (template-only) + flag disc | upgrade |
| 07 | **Date banner / year flip / year counter** |  | 1.0–2.5 | text_px 64-80 banner; 140-200 giant year; font heavy sans white + shadow (cog) / serif (ggt WWII); motion flip or count 0.4-0.8 s | DateBanner + YearTicker (template-only) | build |
| 08 | **Satellite dive + hard cut** |  | 1.5–3.0 | rings 2-3 rings 4-6 px yellow; text_px date 64-80 | SatDive (new) + heatmap TARGET_RINGS | build |
| 09 | **Terrain reveal (plain / mountains / strait slab)** |  | 2.0–5.0 | fill flat neon landform fill (not hillshade) alpha 0.85-1.0; relief illustrated relief card or tilted slab; sat_contrast >=3 | Terrain (new): landform polygon fill + relief card + slab lift | build |
| 10 | **Chokepoint hold** |  | 3.0–6.5 | path_px 14-20 cyan/lime with 10 px glow; fill neon flat country fills; props 1-3 props 8-15% W | flow.Chokepoint + CHOKE_CALIPER + LibraryProp | upgrade |
| 11 | **Closer pull-out** |  | 2.0–3.5 | text_px kinetic 64-80 yellow arc; tail_s 0.6 | camera pull-out + KineticTrail (template-only) | upgrade |
| 12 | **Blockade / defence-line arc** | NEW | 2.0–4.0 | stroke_px 10-16 white + 12 px glow; length >=40% frame H | Boundary line (new: DefenceLine) | build |
| 13 | **Sphere-of-influence aura discs** | NEW | 2.0–4.0 | size_px 160-260 aura, emblem 60-80; glow radial 40-80 px; motion pulse 1 Hz | AuraDisc (new) | build |
| 14 | **Country filled with its flag** | NEW | 1.0–2.5 | fill flag texture clipped, drop shadow, slight lift | extras.FlagPin -> FlagFill (upgrade) | upgrade |
| 15 | **3D battle diorama / figurine cutaway** | NEW | 2.0–4.0 | prop_scale figures 10-20% H; light soft key + shadow | Diorama (new; three.js/Blender scene from models3d raw GLB) | build |
| 16 | **Sea-lane flow converging on a gate** | NEW | 2.0–4.0 | stroke_px 6-10 each, 8-14 streaks, additive glow; motion streak particles 1-2 s loop | flow.Flow (upgrade: multi-streak glow) | upgrade |
| 17 | **Hatched occupation / danger zone** | NEW | 1.5–3.0 | hatch diagonal 8-12 px stripes, 45 deg; alpha 0.7-0.9 | boundary hatch fill (exists in template boundary demo) | upgrade |
| 18 | **Magnifier bubble / inset zoom disc** | NEW | 1.5–3.0 | size_px 380-520 disc; ring 8-12 px | InsetDisc (new) | build |
| 19 | **Map style flip (parchment / archival)** | NEW | 0.5–1.5 | transition flash white 2-4 frames | basemap_style presets (parchment exists) | upgrade |
| 20 | **Impact / strike burst** |  | 0.8–2.0 | scale >=15% W; layers flash + fire core + smoke ring; timing on the verb +-3 frames | ImpactFX (upgrade of ExplosionGlow / blasts) | upgrade |

### Examples, camera and entrance per type

- **01 Country light-up + greyed surroundings**
  - Examples: ref4 `OwwIxhPXheI` t=3.5 (grey map, white glow outline, subject lit); cog `dVH_1ke1D1g` t=0 (neon-lime Taiwan on dark sat); cog `mzgh3y1UpKE` t=29 (cyan glowing coastline only).
  - Camera: slow push or dive in; settle 0.5 s. Entrance: pre-lit at t=0 or flash-on <=4 frames.
  - Gap: ours is 40-60% alpha flat fill, outline 2-3 px, no glow, outside not muted. Sheet: `/workspace/review/shot_grammar/01_country_lightup_greyout.jpg`.
- **02 Front advance / steamroll / seesaw**
  - Examples: ref4 `OwwIxhPXheI` t=36.0 (olive wash eats red, follow pan); ggt `b-2lOYwi9q8` t=61 (NK red pours south over peninsula); ggt `b-2lOYwi9q8` t=72 (China red floods back south (seesaw)).
  - Camera: follow pan tracking the leading edge, roll 2-4 deg/s. Entrance: wash grows 1.5-3 s ease-in-out; discs pop with ticks.
  - Gap: factory has no animated territory wash; template FrontLine is 20 px dots. Sheet: `/workspace/review/shot_grammar/02_front_advance.jpg`.
- **03 Invasion / pincer arrows**
  - Examples: ref4 `OwwIxhPXheI` t=42.5 (yellow pincer 26-30 px measured); cog `zWrGloNe7LI` t=45 (red thick sea arc to Malaya/Indies); cog `mzgh3y1UpKE` t=15 (dark-red historical invasion lines across plain).
  - Camera: hold or slow pull-out while arrows draw. Entrance: draw-on 0.6-1.0 s, ease-out, staggered 0.3 s.
  - Gap: ours 10-14 px, 1/6 the area. Sheet: `/workspace/review/shot_grammar/03_invasion_arrows.jpg`.
- **04 Unit / fleet / prop moves**
  - Examples: ref4 `OwwIxhPXheI` t=16.0 (3D carrier 18-22% W); cog `WrGEtN6Szm0` t=22 (white warship flotilla (~15 silhouettes) in a strait); ggt `RFJhzBwVFSs` t=27 (ships + blasts diorama (Midway)).
  - Camera: pan with the prop. Entrance: slide-in or pop+settle.
  - Gap: props exist on disk, never wired into factory renders. Sheet: `/workspace/review/shot_grammar/04_unit_prop_moves.jpg`.
- **05 Army / resource count grid**
  - Examples: ref4 `OwwIxhPXheI` t=17.5 (~40 yellow soldiers 40-56 px); cog `wKEVolwFSI0` t=13 (row of oil barrels); cog `WrGEtN6Szm0` t=23 (warship grid as fleet size).
  - Camera: hold with 1.8 deg/s drift. Entrance: row-by-row pop.
  - Gap: ours ~18 px, faint. Sheet: `/workspace/review/shot_grammar/05_army_count_grid.jpg`.
- **06 Leader medallion / faction badge**
  - Examples: ref4 `OwwIxhPXheI` t=17.5 (octagon greyscale bust + red disc + name pill); cog `dVH_1ke1D1g` t=1 (flag disc with gold ring 'CHINA'); ggt `-VWk5IDn3CA` t=11 (3D figurine leader on map).
  - Camera: react-dive on reveal. Entrance: pop with overshoot spring.
  - Gap: not ported to factory call_module. Sheet: `/workspace/review/shot_grammar/06_leader_medallion.jpg`.
- **07 Date banner / year flip / year counter**
  - Examples: ref4 `OwwIxhPXheI` t=28.5 ('August 9, 1945' 80 px top); cog `zWrGloNe7LI` t=11 (giant '1931' fill-in); ggt `RFJhzBwVFSs` t=58 (serif 'September 2, 1945').
  - Camera: hold. Entrance: pop / fill-in / digit flip.
  - Gap: factory has only a year badge. Sheet: `/workspace/review/shot_grammar/07_date_banner_flip.jpg`.
- **08 Satellite dive + hard cut**
  - Examples: ref4 `OwwIxhPXheI` t=9.0 (street satellite, yellow rings, date grows); cog `WrGEtN6Szm0` t=6 (dive to strait satellite, green glow line); cog `8fhTMC5ORcI` t=43 (cut to close satellite of the rock).
  - Camera: dive-through then 1 hard cut, slow push after. Entrance: rings expand 0.5 s.
  - Gap: rings exist; street-sat hard cut missing. Sheet: `/workspace/review/shot_grammar/08_satellite_dive_hardcut.jpg`.
- **09 Terrain reveal (plain / mountains / strait slab)**
  - Examples: cog `mzgh3y1UpKE` t=7 (North European Plain as neon-green flat fill); ggt `xTbZNJCLHQw` t=17 (illustrated 3D Alps relief); cog `wKEVolwFSI0` t=5 (strait lifted as cyan 3D slab).
  - Camera: tilt or pull-out to show the whole landform. Entrance: fill sweeps 1 s.
  - Gap: no terrain module; key for this playlist. Sheet: `/workspace/review/shot_grammar/09_terrain_reveal.jpg`.
- **10 Chokepoint hold**
  - Examples: cog `wKEVolwFSI0` t=25 (cyan strait + neon country fills + drone/missile props); cog `mzgh3y1UpKE` t=43 (glowing cyan path through Bosporus + controller flag); cog `WrGEtN6Szm0` t=17 (glowing island chain = gate).
  - Camera: near-static hold, slight roll, graphics staged every 0.5-1.2 s. Entrance: sequential light-up.
  - Gap: ours: thin lines + pills on static map. Sheet: `/workspace/review/shot_grammar/10_chokepoint_hold.jpg`.
- **11 Closer pull-out**
  - Examples: ref4 `OwwIxhPXheI` t=72.0 (pull-out to Asia + yellow kinetic line); ggt `b-2lOYwi9q8` t=86 (peninsula split final); ggt `-VWk5IDn3CA` t=96 (flag-pin summary + title).
  - Camera: big pull-out. Entrance: kinetic draw-on.
  - Gap: kinetic line not in factory. Sheet: `/workspace/review/shot_grammar/11_closer_pullout.jpg`.
- **12 Blockade / defence-line arc**
  - Examples: cog `dVH_1ke1D1g` t=30 (white glowing arc in front of island chain); cog `WrGEtN6Szm0` t=18 (lime glowing island chain); ggt `b-2lOYwi9q8` t=35 (38th parallel drawn as glowing line).
  - Camera: hold / slow push. Entrance: draw-on 0.8 s.
  - Gap: lines exist only as routes/borders, no glow arc preset. Sheet: `/workspace/review/shot_grammar/12_blockade_arc.jpg`.
- **13 Sphere-of-influence aura discs**
  - Examples: ggt `b-2lOYwi9q8` t=43 (red hammer-sickle aura vs blue US aura); ggt `b-2lOYwi9q8` t=48 (pulsing aura over north); cog `zWrGloNe7LI` t=28 (red rings strike/pulse on target).
  - Camera: hold. Entrance: bloom 0.4 s.
  - Gap: missing. Sheet: `/workspace/review/shot_grammar/13_influence_aura.jpg`.
- **14 Country filled with its flag**
  - Examples: cog `zWrGloNe7LI` t=30 (US silhouette in flag texture); cog `mzgh3y1UpKE` t=44 (Turkey filled with flag); ggt `DOYcuJz1DJ4` t=17 (flag cards on map).
  - Camera: react pop. Entrance: pop+lift.
  - Gap: flag_fill gate exists; no lifted flag-texture shape. Sheet: `/workspace/review/shot_grammar/14_flag_texture_fill.jpg`.
- **15 3D battle diorama / figurine cutaway**
  - Examples: ggt `-VWk5IDn3CA` t=25 (3D soldiers charge on a field); ggt `-VWk5IDn3CA` t=51 (figurine scene); ggt `RFJhzBwVFSs` t=26 (ships + explosions on sea diorama).
  - Camera: hard cut in and out. Entrance: cut.
  - Gap: needs real 3D; best Remotion/three.js candidate. Sheet: `/workspace/review/shot_grammar/15_diorama_cutaway.jpg`.
- **16 Sea-lane flow converging on a gate**
  - Examples: cog `WrGEtN6Szm0` t=10 (many glowing streaks funnel into Malacca); cog `wKEVolwFSI0` t=9 (yellow glowing pipeline/lanes); ggt `50Hvy-PZMaM` t=25 (reroute arc around Africa).
  - Camera: slow push to the gate. Entrance: streaks flow in.
  - Gap: ours single dotted line. Sheet: `/workspace/review/shot_grammar/16_sea_lane_flow.jpg`.
- **17 Hatched occupation / danger zone**
  - Examples: ggt `xTbZNJCLHQw` t=41 (red hatched occupied area); ggt `50Hvy-PZMaM` t=10 (red cross-hatch danger zone on white map); ggt `RFJhzBwVFSs` t=21 (pale occupied extent).
  - Camera: hold. Entrance: wipe 0.6 s.
  - Gap: hatch exists, too faint. Sheet: `/workspace/review/shot_grammar/17_hatched_zone.jpg`.
- **18 Magnifier bubble / inset zoom disc**
  - Examples: cog `8fhTMC5ORcI` t=21 (orange disc magnifier with object); cog `8fhTMC5ORcI` t=36 (red disc icons radiating); cog `C6tsba9x3uw` t=12 (portrait circle inset).
  - Camera: hold. Entrance: pop spring.
  - Gap: missing. Sheet: `/workspace/review/shot_grammar/18_magnifier_bubble.jpg`.
- **19 Map style flip (parchment / archival)**
  - Examples: cog `WrGEtN6Szm0` t=24 (flash to parchment map); ggt `xTbZNJCLHQw` t=17 (old map card); ggt `DOYcuJz1DJ4` t=12 (film-strip archival flash).
  - Camera: cut. Entrance: flash.
  - Gap: preset exists; no in-episode flip transition. Sheet: `/workspace/review/shot_grammar/19_map_style_flip.jpg`.
- **20 Impact / strike burst**
  - Examples: ref4 `OwwIxhPXheI` t=3.5 (photoreal fire core + white smoke ring); ggt `RFJhzBwVFSs` t=55 (atomic glow bloom); cog `zWrGloNe7LI` t=28 (red concentric strike rings).
  - Camera: punch-in 3-5% on hit. Entrance: flash 2 frames.
  - Gap: static sprite = Red Sea cheap look. Sheet: `/workspace/review/shot_grammar/20_impact_strike.jpg`.

## How the storyboard uses it

- Every `story.json` beat names a `ref_shot` id from this file.
- `story.py` then pulls duration bands, camera, entrance and style numbers from the entry. Each entry's style numbers become the per-shot pass band for the ref-match QA (BATTLEFIELD_CONCEPT.md §5).
- If a beat's shot type has status `build` and the module does not exist yet, the storyboard stage refuses it. A cheaper substitute is not allowed.

## Measured saturation (frame mean HSV S)

| Type | Ref frames S | Note |
|---|---|---|
| country_lightup_greyout | 0.01, 0.67, 0.64 | p90/p50 0.0, 1.2, 1.4 |
| front_advance | 0.72, 0.78, 0.81 | p90/p50 1.3, 1.2, 1.1 |
| invasion_arrows | 0.73, 0.61, 0.61 | p90/p50 1.1, 1.5, 1.6 |
| unit_prop_moves | 0.72, 0.67, 0.22 | p90/p50 1.2, 1.4, 1.3 |
| army_count_grid | 0.76, 0.47, 0.67 | p90/p50 1.2, 1.6, 1.4 |
| leader_medallion | 0.76, 0.66, 0.69 | p90/p50 1.2, 1.3, 1.6 |
| date_banner_flip | 0.7, 0.53, 0.27 | p90/p50 1.2, 1.9, 2.3 |
| satellite_dive_hardcut | 0.15, 0.6, 0.19 | p90/p50 3.8, 1.5, 1.2 |
| terrain_reveal | 0.59, 0.1, 0.47 | p90/p50 1.6, 4.4, 2.2 |
| chokepoint_hold | 0.62, 0.57, 0.64 | p90/p50 1.4, 1.3, 1.3 |
| closer_pullout | 0.7, 0.78, 0.55 | p90/p50 1.2, 1.1, 1.4 |
| blockade_arc | 0.73, 0.66, 0.79 | p90/p50 1.1, 1.3, 1.1 |
| influence_aura | 0.76, 0.76, 0.5 | p90/p50 1.2, 1.2, 1.7 |
| flag_texture_fill | 0.56, 0.6, 0.51 | p90/p50 1.5, 1.6, 1.1 |
| diorama_cutaway | 0.32, 0.43, 0.22 | p90/p50 3.7, 1.4, 1.3 |
| sea_lane_flow | 0.73, 0.49, 0.58 | p90/p50 1.4, 1.6, 1.5 |
| hatched_zone | 0.48, 0.05, 0.32 | p90/p50 1.4, 9.0, 2.2 |
| magnifier_bubble | 0.68, 0.88, 0.8 | p90/p50 1.5, 1.1, 1.0 |
| map_style_flip | 0.44, 0.1, 0.33 | p90/p50 1.7, 4.4, 3.9 |
| impact_strike | 0.01, 0.26, 0.5 | p90/p50 0.0, 2.2, 1.7 |

Our Red Sea / undersea-cables frames measured 0.43–0.58.
