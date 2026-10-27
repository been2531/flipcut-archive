# `@GeoGlobeTales` Master Skill Catalog & Evolved Engine Spec (2026-10-26)

 Synthesized from forensic frame-by-frame & audio analysis of **29 `@GeoGlobeTales` Shorts** (15 all-time top hits in `research1021/ggt_top/` + 14 diverse thematic Shorts in `research1021/new_refs/`):
- `iZS0b9U9UPs` (*The World's Longest Fence — Australia's Dingo Fence*): Magnifying glass loupe (`@5s`), split-screen scale comparison (`@18s`), blueprint grid technical mode (`@24–32s`), parchment historical mode (`@34–50s`), red heatmap (`@52s`).
- `_t8ujQL3xnY` (*How Brazil Got Its Borders — Spain vs Portugal*): 3D globe zoom-out (`@9.5s`), parchment map dissolve + parallax drifting clouds (`@14–68s`), vertical treaty line split-screen (`@42–44s`), animated ship routes (`@19.5s`).
- `zsh8aoGtOr0` (*How GPS Actually Works*): Seamless city-to-globe transition (`@10s`), space/blueprint dark grid (`@16–38s`), intersecting translucent triangulation spheres shrinking to one exact location (`@44–54s`), circular hardware cutout loupes (`@66–70s`).
- `15-CJpriMYg` (*Escape from Alcatraz*): Circular photo portrait medallions (`@14–18s`), blueprint prison cutaway + hand-drawn arrows + red `"IMPOSSIBLE"` rubber stamp slam (`@20–28s`), aged newspaper headlines (`San Francisco Chronicle`, `@30–34s`), glowing snake escape route (`@40–48s`).
- `-gSX7VYD9oA` (*Area 51 & Roswell*): Detective corkboard with pinned Polaroid photos, yellow sticky notes, red detective yarn string, and red `"FAKE"` stamp (`@30–54s`).
- `NCkQ9WDCftM` (*Why Google is Releasing Millions of Mosquitoes*): Corporate logo on satellite map (`@0–4s`), blue technical grid mode for biological/engineering diagrams (`@8–12s`, `@28–38s`), trend chart (`@56s`).
- `BmNSUb8HxCA` (*How America Bought Louisiana — Napoleon's $15M Deal*): Classical portrait cutout + circular thought-bubble map loupe (`@25s`, `@62.5s`), neon lightning territory border (`@67.5s`), wooden trade crates moving along river (`@70s`).
- `b4LUewGSPJQ` (*Why People Live in Bermuda — Rich Island*): Stacked Polaroid photo cutouts (`@55s`), tactical green ring (`@77.5s`), **3D isometric extruded skyscrapers connected by glowing green network beams** (`@85–87.5s`).
- `uZiBwwJvEzs` (*The Bermuda Triangle*): Glowing neon-blue tactical perimeter triangle (`@12.5s`), red `"FAKE"` rubber stamp (`@32.5s`), global red-dot density heatmap (`@50–57.5s`).
- `D_vFH6eKcsw` (*Town That Lives in One Building — Whittier, Alaska*): Vivid territory fill (`@5s`), terrain-following yellow snake route with live distance diamond badge (`@12.5–15s`), neon building footprint rim (`@20–22.5s`), noir military intelligence Polaroid (`@42.5s`).

---

## 1. Audio & Pacing Rules (Measured via Whisper Word Timestamps)
1. **Natural Narration Speed (`1.00x–1.10x`, ZERO Rushed `atempo` Distortion)**:
   - Never compress TTS by `1.20x–1.43x` to fit an artificial 44s cap. Keep Supertonic M1 at natural `1.02x–1.12x` (`145–165 WPM` overall, `~220 WPM` active speaking rate).
2. **Inter-Sentence Breathing Pauses (`default_gap = 0.34s`, transition gaps `0.42s`)**:
   - `@GeoGlobeTales` leaves **15–22% of total video duration** (`9–14 seconds` across a `60s` Short, 19–32 pauses `>= 150ms`) as clean breathing pauses between sentences so the viewer's eyes can follow the map glide and read the graphic before the next sentence begins.
3. **Target Episode Length (`50–60 seconds`)**:
   - Matches the standard `@GeoGlobeTales` `60.0s` Shorts format.

---

## 2. Camera & Cross-Region Transition Engine (`mapr3.py` + `ggt_kit.py` + `maps3/`)
1. **Continuous S-Curve Cross-Region Pan (`mapr3.lerpview`)**:
   - Replaces pure `1/s` perspective weighting on cross-region moves (`dist > 250 km`) with a smooth S-curve pan (`0.75 * smoothstep(t) + 0.25 * t`) so the camera glides continuously from origin to destination without freezing for 80% of the zoom-out and whip-panning in `0.5s`.
2. **Mid-Zoom Bridge Satellite Layers (`z8–z9`, `s = 22,000 -> 32,000`)**:
   - Bridges continental `z5` layers (`nam6`, `europe6`, `asia6`, `s = 2,400`) and city `z11–z15` layers (`s >= 145,000`) with dedicated `z8/z9` regional plates (`chi8_hr`, `mt8_hr`, `west8_hr`, `nh8_hr`, `uk8_hr`, `tx8_hr`, `tw9_hr`, `kor9`), eliminating the `55x` muddy upscale blur.
3. **3D Orthographic Globe Curvature (`GlobeEpisode(..., globe=[(t, g), ...])`)**:
   - On wide continental/oceanic views (`w >= 1,400 km`), `g` ramps smoothly to `0.45–0.62`, curving the Earth with atmospheric limb scattering and unrolling seamlessly back to `g = 0.0` as the camera dives into a city.
4. **Parallax Atmospheric Cloud Deck (`CloudLayerFX`)**:
   - Semi-transparent multi-octave atmospheric cloud puffs drift at `1.35x` parallax across wide/medium views (`w >= 350 km`), adding 3D depth and softening zoom transitions.

---

## 3. Reusable Visual Skills in `geo_template/ggt_cinema_skills.py`
| Skill Class / Helper | Reference Source | When to Use |
|---|---|---|
| `CloudLayerFX` | `_t8ujQL3xnY` @14s, `b4LUewGSPJQ` @20s | Wide & medium satellite views (`w >= 350 km`) for 3D atmospheric depth |
| `MagnifierLoupeFX` | `iZS0b9U9UPs` @5s, `15-CJpriMYg` @15s | Spotlight a specific building/booth/cabin with a 3D optical magnifying lens + high-res interior |
| `SplitScreenCompareFX` | `iZS0b9U9UPs` @18s, `_t8ujQL3xnY` @44s | Side-by-side or top-bottom comparison (`CPU vs GPU`, `Manifesto vs Letter`) with glowing divider |
| `TactileEvidenceFX` | `15-CJpriMYg` @32s, `-gSX7VYD9oA` @48s | Pinned Polaroid frames, textured newsprint clippings, red catenary yarn, rubber stamp slam |
| `BlueprintGridFX` | `iZS0b9U9UPs` @24s, `NCkQ9WDCftM` @10s | Technical/engineering beats (300mm EUV wafer, DeepMind neural net, AI supercluster) |
| `Isometric3DPillarsFX` | `b4LUewGSPJQ` @85s | 3D extruded isometric skyscrapers/valuation pillars with glowing network beams on the map |
| `TerrainSnakeRouteFX` | `iZS0b9U9UPs` @10s, `D_vFH6eKcsw` @12.5s | Progressive neon route with moving head vehicle/plane & live counting distance badge |
| `TriangulationSpheresFX` | `zsh8aoGtOr0` @46–54s | Intersecting translucent radar spheres + shrinking target perimeter locking onto one spot |

---

## 4. Mandatory Pre-Render Visual Checklist (Updated 2026-10-26)
- [x] **Real Official Logos, Crests & Archival Photos on Every Beat**: Whenever a company, lab, university, product, government agency, or historical figure is mentioned (e.g., Dartmouth, IBM, MIT, U of Toronto, Stanford, Google DeepMind, AlphaGo, OpenAI/ChatGPT, Instagram, Netflix, NVIDIA, TSMC, Sony, Sega, FBI, UC Berkeley, etc.), NEVER rely solely on abstract dots/lines/shapes. Always anchor the motion graphic with the recognizable **official logo / institutional emblem / real archival photo medallion** so the viewer recognizes it in 0.2 seconds.
- [x] **Progressive Line, Route, Arrow & Perimeter Drawing (`0% -> 100%`)**: Never show pre-drawn static lines, routes, borders, or arrows. Every curved callout arrow (`draw_progressive_callout`), perimeter border (`ProgressivePerimeterFX`), and inter-city route (`draw_progressive_path` / `FlightArcFX`) must actively trace from `0% -> 100%` with a glowing leading head.
- [x] **3-Phase Sequential Arrival Choreography**: (1) Camera flight with route arc only -> (2) Landing perimeter trace + curved arrow + bold standalone Location Name (`56–64 px`) -> (3) Hero visual/logo/photo enters `+0.40s` later in a non-overlapping zone.
- [x] **Zero Small-Text Rectangular Boxes**: Ban cramped multi-line rectangular text pins (`draw_ggt_pin` boxes) and dark PowerPoint dashboard containers.

---

## 5. Proven Viral & Visual Formula (Naro Space Center `5MFuUmnYgIQ` Breakout + `ai-story` v6 Benchmark — 2026-10-26)
Recorded from Day-1 YouTube performance (`5MFuUmnYgIQ`: **7,862 views, 402 likes [5.1% like rate], 15 comments** — 4x–7x higher than sibling uploads) and user review (`t531u–t548u`):

1. **Geographic Dilemma / Spatial Constraint Visible at a Glance on the Map**:
   - *Why Naro-ho popped*: The map visually proved *why* Korea had no other choice — blocked by China to the west, Japan to the east, and North Korea to the north, leaving only a narrow `15°` southern ocean launch corridor from Oenarodo Island.
   - *Rule for every episode*: Turn the core hook into an unmistakable **spatial/geographic constraint, corridor, or contrast** on the map (e.g., narrow launch wedge, 10,000 km ocean bridge, 3-hub triangulation cone, continental lab spread vs freeze).
2. **Comment-Sparking Curiosity Gap & Pinned Question**:
   - *Why Naro-ho drove 15 comments & 5.1% likes*: Viewers naturally debated the map geometry (*"I wonder why they didn't opt for North... 🤧"* [17 likes], *"I thought rockets went straight up"*), amplified by a crisp pinned question (*"Only 15 degrees of open sky to aim at. Which country has the trickiest launch site? 👇"*).
   - *Rule*: Leave one intuitive visual counter-question on the map + pair with a sharp, specific `firstComment` question in `meta.json`.
3. **Official Logos, Institutional Crests & Real Archival Cutouts on Every Beat**:
   - Never use abstract dots or generic shapes alone when an institution, company, university, app, agency, or historical figure is named.
   - Always anchor the beat with the recognizable **official logo / institutional crest** (`Dartmouth 1769`, `MIT`, `U of Toronto`, `Stanford`, `Google DeepMind`, `OpenAI / ChatGPT`, `Oracle`, `Netflix`, `Instagram`, `NVIDIA`, `TSMC`, `FBI`) and **real archival photo medallions** (`John McCarthy`, `Claude Shannon`, `IBM 704`, `Demis Hassabis`, `Lee Sedol`).
4. **Progressive Line, Border & Route Drawing (`@GeoGlobeTales` Choreography — Zero Pre-Drawn Static Lines)**:
   - Never show static pre-drawn lines, borders, or arrows.
   - Trace building/site perimeters progressively (`0% -> 100%`, `ProgressivePerimeterFX`), grow curved callout arrows from the map point out to the label (`draw_progressive_callout`), and draw multi-hub route arcs sequentially (`MIT -> Toronto -> Stanford`, `draw_progressive_path`).
5. **3-Phase Sequential Landing Breath (Zero Cluttered Simultaneous Pop-Ups)**:
   - Phase 1 (Flight): Only the satellite map and the progressively drawing flight arc (`FlightArcFX`) are visible.
   - Phase 2 (Landing `0.0..0.40s`): Perimeter trace + curved white arrow + bold standalone Location Name (`54–64 px`, zero rectangular text boxes).
   - Phase 3 (`+0.40s` onward): Hero visual + official logos/photos pop in cleanly in a separate, non-overlapping zone.
