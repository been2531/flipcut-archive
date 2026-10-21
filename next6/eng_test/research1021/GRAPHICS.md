# Graphics analysis: three user-picked references, all from **GeoGlobeTales** (@GeoGlobeTales)
Research only; never upload. Streams were 360×640, so on-screen sizes below are measured at 360w and converted ×3 to 1080w (±15 %).

| ref | title | len | views | folder |
|---|---|---|---|---|
| T2muEW1Jn3M | Why Broadway Splits Manhattan | 78 s | 3.9M | `ref_T2muEW1Jn3M/` (+ZOOM.md) |
| b-2lOYwi9q8 | Why North and South Korea Are Still at War | 88 s | 27.1M | `ref_b-2lOYwi9q8/` |
| 9fDvCtga7fA | The City of the Dead: Colma, California | 60 s | 1.05M | `ref_9fDvCtga7fA/` |
Each folder has `contact_0p5s.jpg` and keyframe grids (`key_*.jpg`).

## b-2lOYwi9q8 (Korea at war): the "modern GGT" look, and the most premium of the three
- **Map style:** bright, saturated physical satellite (Bing/Google-like): deep-blue bathymetry seas, green/brown relief. It isn't darkened except on focus beats. Camera continuously pushes in or out from Asia (0 s) to the peninsula (2 s) to a close peninsula (6 s); no hard cuts.
- **Territories:** solid red (N) / blue (S) fills at about 85 % opacity, with a thin white coastline edge. On the hook (4.5–7 s) they become **extruded 3D slabs** with a side wall, a drop shadow and a **diagonal hatch texture**, lifted off the map. Colour changes for history beats: orange Empire of Japan, purple Korean Empire, dark red USSR/China flooding over (69–75 s).
- **Flags:** (a) rectangular flags with a white 3–4 px border and drop shadow, ~150–200 px wide; (b) **round flag badges** with a white rim, ~110–150 px; on the "superpowers" beat they get **pulsing concentric glow rings** (red/blue, ~400 px), 43–49 s.
- **Icons/props:** **3D-rendered realistic props**: the DMZ barbed-wire concrete wall at 6 s (~500 px wide), a white surrender flag (21–26 s), a UN badge. Soft shadows; no outlines.
- **Labels:** white bold sans (Montserrat/Poppins-like, ~40–55 px) with a dark shadow; country name pills (orange pill "Empire of Japan", navy pill "USA"); "38th parallel" in yellow on a dark pill.
  - **Big place-name labels (measured 2026-10-22, see GGT_PLAYBOOK.md K):** heavy rounded white caps (Fredoka-Bold-like), country cap 3.4–5.2 %H (default 4.0 %H), city 2.8 %H Mixed Case, tilt −3…−16°, soft dark shadow (0,+6) σ7 a0.55; outside a flag-filled country with a curved 6 px white hand-drawn arrow, inside plain areas; letter-pop entrance (0.05 s/letter) and letter-shrink exit. Template: ggt_motion.CountryLabel.
- **Numbers:** huge white heavy-sans years ("1910", ~150 px) with a shadow, slammed in; a timeline "1910 ······ 1945" in yellow with a dotted white line.
- **Motion FX:** glow pulse rings, a **laser line** (38th parallel drawn as a bright beam, 38–40 s), a **fire/burning line** between superpowers (43 s), a hand-drawn white ellipse (33 s), a "ENEMIES" red-glow word with stroke at 2–4 s.
- **Captions:** small white sans (~34 px) at y ≈ 0.70H, 2–4 words, no box.

## 9fDvCtga7fA (Colma): mixed map, props and stock footage
- **Map:** satellite (0–20 s) → oblique **3D Google-Earth tilt** with a prop sign (21 s) → parchment "old map" for history (24–48 s) → real stock video of cemeteries (50–56 s) → back to satellite with green highlighted parcels (57 s).
- **Props:** **painted 3D-ish mini houses** clustering into a town (32–48 s, ~70–100 px each, dozens), a skull cloud of emoji-like skulls (5 s), a clapperboard with "GeoGlobeTales Horror" (7.5 s, ~350 px), a wooden sign "It's great to be alive in Colma!" (21 s, ~250 px), a compass rose on the old map (~150 px), red X circles stamped over houses (40–42 s).
- **Numbers:** person icon + "47" → "1,507" counter, grave icon + "1,500,000" (15–17 s, white bold ~70 px); a giant "1 500" filling the bottom third (20 s).
- **Pin:** red map pin with a red pulsing ring (10 s).
- **Weakest of the three** for us: the stock footage and old-map sections break the single-map feel.

## T2muEW1Jn3M (Broadway): see ref_T2muEW1Jn3M/ZOOM.md
Darkened satellite + crisp vector overlays (white street grid, neon red route with glow, yellow rings), painted characters on parchment (Lenape, Dutch settlers, 25–60 s), a ruler/pencil prop drawing the grid (57 s), and photo callout cards (74–77 s).

## Which style to steer our icons to
**b-2lOYwi9q8 + the top-15 set (see GGT_PLAYBOOK.md)**: realistic-stylised **3D-rendered props with soft studio light and a drop shadow, no outline**, plus a second family of **flat badge markers** (white disc, coloured glyph). The painted parchment characters (Broadway/Colma) are a history-only sub-style. Our Higgsfield/AI icon set (`geo_template/assets/icons_hf/`) follows the 3D-render family; badges should stay vector (sharp, recolourable).

## Comparison: what our template has vs these refs (CAPABILITIES.md)
| technique | GGT top-15 | T2mu | b-2l | 9fDv | ours now |
|---|---|---|---|---|---|
| continuous zoom/pan camera, ≤6 hard cuts/video | ✔ (0–6 cuts) | ✔ | ✔ | mixed | KeyCam (hard-cut shots) + GlobeEpisode; continuous is possible |
| territory fill + **neon glow edge** / inner glow | ✔✔ (Darien, Tibet, Atlantic) | ✔ (route) | ✔ | ✔ | Terr fill only, **no neon edge glow** |
| **extruded 3D slab** territory + hatch | some | – | ✔ | – | **missing** |
| round flag badge + **pulse rings** | ✔ | – | ✔✔ | ✔ (pin ring) | **missing** (OpenRing is static) |
| badge pin markers (white disc + glyph), "prohibited" slash | ✔✔ | – | – | – | **missing** |
| thick animated route with glowing head + avatar | ✔✔ (walk, jet stream, Darien) | ✔ | – | – | DashMeasure only |
| big counters/years | ✔ | ✔ | ✔ | ✔ | YearText / counting number ✔ |
| labels on coloured pills | ✔ | ✔ | ✔ | – | BigTag ≈ ✔ |
| realistic 3D hero props (plane, passport, wall, tree) | ✔✔ | – | ✔ | ✔ | vector props; **PNG props now via icons_hf (opt-in)** |
| darkened sat + crisp vector street overlay at close zoom | ✔ | ✔✔ | – | – | **missing** (osm_render exists for the white map) |
| photo/footage inserts, Google-Earth 3D oblique | ✔ (Tibet, Darien) | ✔ | – | ✔ | missing (and licence-heavy; skip) |
| emoji faces | ✔ | – | – | ✔ | Face ✔ |
| laser / fire line | some | – | ✔ | – | **missing** |

## Top 5 techniques to add to the template (in priority order)
1. **Neon territory highlight**: fill + 2-layer glow edge (core 4 px, blur 25–40 px) + optional slow pulse; dims the rest of the map 30 %. **[Corrected 2026-10-22, GGT_PLAYBOOK §J3: measured GGT = translucent fill ≈0.42 + thin light outline ~2.5–3 px + soft inner glow, outer glow faint, surroundings NOT dimmed. Flag cut-outs: 2.3 px white edge + soft drop shadow (0,8,8,0.45), no slab (§J2). Captions: Roboto Medium 50 px @1080 (§J1).]** It's in nearly every top video (ulmK 7–12 s, yCNSI 2–5 s, mtXDt 24–37 s).
2. **Badge markers**: white-disc pins with a coloured glyph, drop shadow, spring pop and 80–120 ms stagger in groups; plus a red "prohibited" circle-slash (ulmK 50–54 s, mtXDt 32–35 s, yCNSI 54–56 s).
3. **Round flag badges with pulse rings** for "A vs B" beats (b-2l 43–49 s).
4. **Animated thick route** (yellow/red, 10–14 px, glowing head, avatar disc riding the head, km label) (mtXDt 13–90 s, tnpj, ulmK 12–16 s).
5. **Close-zoom recipe**: darkened Sentinel-2 + crisp OSM white street lines + neon route + PNG props (T2mu 66–77 s). Plus **3D slab extrusion** for the hook frame (b-2l 4.5–7 s), as a close 6th.
