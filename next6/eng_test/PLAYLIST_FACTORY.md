# GlobeFlip Playlist Factory

Channel: @globeflipx (`UCnHLNv3MZ3WuPRThbD5q8gA`)
Source strategy doc: map-shorts infinite playlist portfolio (2026-11-10)
Live template: `ggt_template/` (`engine.py`, `anim.py`, `director.py`)
Goal: one map-content factory → 15+ extensible playlists sharing one engine.

## Design rules
- Do not invent a new renderer per series. Swap data + story; reuse World Map, Camera, Label, and graphic kits.
- Phase-1 (validate first): World on Edge, Global Chokepoints, Earth's Glitches, Map Paradox, Hidden Networks, Global Flows, Strategic Battlefield, Human Map.
- Top priority pilots: **Hidden Networks**, **Global Flows**, **Earth's Glitches**.
- Existing channel playlist today: only `PLPieavUuLBEo` ("World Map Stories 🌍"). New series playlists are not created yet (API can create; do not create until operator says go).

## Engine groups (from strategy doc)
| Engine | Playlists |
|---|---|
| E01 Geopolitical | World on Edge, Border Wars, Global Chokepoints |
| E02 Military | Strategic Battlefield, Military Footprint, Weapon Systems |
| E03 Geography | Earth's Glitches, Lost Places, Map Paradox, City Anatomy |
| E04 Global Infrastructure | Hidden Networks, Global Flows, Power Map |
| E05 Human & Planet | Human Map, Planet Under Pressure |

## Common modules vs ggt_template today

| Module | Needed for | Status in `ggt_template` | Notes |
|---|---|---|---|
| World Map | all | **EXISTS** | Sentinel-2 mosaic / NE country rings, `build_layer`, `CountryFill`, `FlagFill`, `GeoPoly`, `FillWipe`, `OutlineDraw`, `TerritoryTint` |
| Camera | all | **EXISTS** | `Director`, `Focus`, `DiveZoom`, `CamTilt`, HOLD_DRIFT, CAM_REACT/SMOOTH |
| Route | Chokepoints, Flows, Networks, Battlefield, Paradox | **PARTIAL** | `Connector`, `Arrow`, `CurvedArrow`, `DoubleArrow`, `FrontLine`, ship/plane props. `PathProp` / `InvasionArrow` imported by `engine.py` but **missing** from `anim.py` today |
| Boundary | Border Wars, Glitches, Paradox, On Edge | **EXISTS** | rings/outlines, `TerritoryTint`, `ConflictSplatter`, `OutlineDraw` |
| Network | Hidden Networks, Power Map | **MISSING** | No node/edge graph engine (cable webs drawn ad-hoc as paths/connectors) |
| Heatmap | Human Map, Planet Under Pressure, Power Map | **MISSING** | No density/heatmap renderer |
| Terrain | Strategic Battlefield, Lost Places, City Anatomy | **MISSING / thin** | Flat basemap only; cliff/rock props exist in models3d, no 3D DEM terrain |
| Timeline | On Edge, Border Wars, Battlefield, Human Map | **PARTIAL** | `DateBanner`, `YearTicker` referenced but **YearTicker missing**; beat timing via `setup`/`TL` only |
| Label | all | **EXISTS** | `Label`, `TypeLabel`, `FlipLabel`, `FlagPin`, `KineticTrail`, captions |
| Story | all | **PARTIAL** | Hook/fly-in + director grammar; no named Story Engine object (beat pattern lives in episode scripts) |

### Extra kit already usable (ref4 / library)
`Warship`, `LibraryProp` (92 CC0/NASA/Quaternius/Poly Pizza props), `CountGrid`, `FactionMedallion`, `RoadSign`, `ProhibitionStamp`, `ExplosionGlow`, `Handshake`, `FlashBurn`, `GraphicChain`, person silhouettes.

## Module gap list (short)
1. **Network Engine** — nodes + multi-edge cable/power graphs with fail/reroute.
2. **Heatmap Engine** — population / risk / density fields.
3. **3D Terrain** — elevation / bathymetry beyond flat mosaic + rock props.
4. **Timeline Engine** — first-class year scrub / morph (restore `YearTicker`).
5. **Route Engine harden** — restore `PathProp` / `InvasionArrow`; convoy + flow particles.
6. **Story Engine** — shared Hook → Build → Twist → Close beat schema (pilots below start this).

## The 15 playlists

### 01. World on Edge
- **English title:** World on Edge
- **One-liner:** What if a critical world connection snapped?
- **Engine:** E01 Geopolitical
- **Beat pattern:** current map → hotspot emphasize → hypothetical break → impact ripple → close
- **Modules:** World Map, Camera, Boundary, Route, Network (gap), Label, Story, Timeline (partial)

### 02. Border Wars
- **English title:** Border Wars
- **One-liner:** Why was this border drawn like that?
- **Engine:** E01
- **Beat pattern:** world → border zoom → boundary morph → historical cause
- **Modules:** World Map, Camera, Boundary, Timeline, Label, Story

### 03. Global Chokepoints
- **English title:** Global Chokepoints
- **One-liner:** Where can the world economy be choked?
- **Engine:** E01
- **Beat pattern:** full route → bottleneck → throughput volume → alternate path → spillover
- **Modules:** World Map, Camera, Route, Label, Story (+ ship props)

### 04. Strategic Battlefield
- **English title:** Strategic Battlefield
- **One-liner:** How does terrain rewrite a war?
- **Engine:** E02 Military
- **Beat pattern:** terrain → strategic site → movement path → tactical constraint
- **Modules:** World Map, Camera, Terrain (gap), Route, Boundary, Label, Story (+ Warship/CountGrid)

### 05. Military Footprint
- **English title:** Military Footprint
- **One-liner:** Where is hard power actually parked?
- **Engine:** E02
- **Beat pattern:** country pick → basing data → map pins → range rings
- **Modules:** World Map, Camera, Network (gap), Label, Story, Dot/FlagPin

### 06. Weapon Systems
- **English title:** Weapon Systems
- **One-liner:** How one weapon redraws the map of a fight.
- **Engine:** E02
- **Beat pattern:** weapon prop → range/detection → terrain/ops context
- **Modules:** Camera, Label, Story, LibraryProp (cannon/tank/sub/jet), Route (range arcs)

### 07. Earth's Glitches
- **English title:** Earth's Glitches
- **One-liner:** Why does this impossible place exist?
- **Engine:** E03 Geography
- **Beat pattern:** weird place → zoom → geographic structure → historical cause
- **Modules:** World Map, Camera, Boundary, Label, Story

### 08. Lost Places
- **English title:** Lost Places
- **One-liner:** The hardest-to-reach spots on Earth.
- **Engine:** E03
- **Beat pattern:** globe → distance measure → surroundings → isolation reason
- **Modules:** World Map, Camera, Route (distance), Label, Story, Terrain (gap)

### 09. Map Paradox
- **English title:** Map Paradox
- **One-liner:** Places that look close on a map but aren't.
- **Engine:** E03
- **Beat pattern:** naive map → distance/time compare → path animation → twist
- **Modules:** World Map, Camera, Route, Label, Story

### 10. Hidden Networks
- **English title:** Hidden Networks
- **One-liner:** The invisible links that keep the modern world online.
- **Engine:** E04 Infrastructure
- **Beat pattern:** full network → key nodes → links → remove a node → impact
- **Modules:** World Map, Camera, Network (gap→use Connector/paths), Route, Label, Story

### 11. Global Flows
- **English title:** Global Flows
- **One-liner:** How money, food, fuel, and chips actually move.
- **Engine:** E04
- **Beat pattern:** origin → route → hub → sink → dependence
- **Modules:** World Map, Camera, Route, Label, Story (+ cargo ships / oil / grain props)

### 12. Power Map
- **English title:** Power Map
- **One-liner:** Where energy is made, moved, and bottlenecked.
- **Engine:** E04
- **Beat pattern:** source → generation → transport → demand → bottleneck
- **Modules:** World Map, Camera, Network (gap), Route, Heatmap (gap), Label, Story (+ oil_rig, nuclear, cooling_tower)

### 13. Human Map
- **English title:** Human Map
- **One-liner:** Why humans pile into a few thin lines on the map.
- **Engine:** E05 Human & Planet
- **Beat pattern:** population puzzle → density reveal → geography constraint → close
- **Modules:** World Map, Camera, Heatmap (gap), Boundary, Label, Story

### 14. Planet Under Pressure
- **English title:** Planet Under Pressure
- **One-liner:** How climate and scarcity redraw coastlines and risk.
- **Engine:** E05
- **Beat pattern:** baseline map → hazard layer → exposed cities → consequence
- **Modules:** World Map, Camera, Heatmap (gap), Boundary, Timeline, Label, Story

### 15. City Anatomy
- **English title:** City Anatomy
- **One-liner:** Why cities grow into the shapes they have.
- **Engine:** E03 (+ E05)
- **Beat pattern:** city outline → network (roads/rail) → growth logic → close
- **Modules:** World Map/city inset, Camera, Network (gap), Route, Terrain (gap), Label, Story

## Existing episodes → playlist mapping
(Folder under `country/`; titles from `meta.json`. Duplicates `-fc` / backups collapsed to primary.)

| Folder | Title (short) | Primary playlist | Secondary |
|---|---|---|---|
| hormuz-chokepoint | 20% of oil / 39 km Hormuz | Global Chokepoints | Global Flows, World on Edge |
| panama-drought (+fc) | Panama Canal 26 m climb | Global Chokepoints | Global Flows |
| undersea-cables | Internet through one narrow sea | Hidden Networks | Global Chokepoints, World on Edge |
| diomede-islands (+fc, backup) | US–Russia 3.8 km | Earth's Glitches | Map Paradox |
| gibraltar-bridge | Zero bridges across 14 km | Map Paradox | Global Chokepoints |
| egypt-nile-ribbon | 95% of Egyptians on 4% land | Human Map | — |
| alaska-purchase | Alaska bought for $7.2M | Border Wars | World's edge history |
| spain-africa-cities | Spain's 2 African cities | Border Wars | Earth's Glitches |
| greenland-real-size | Greenland vs Africa size | Map Paradox | — |
| tibet-nofly | Airlines refuse Tibet plateau | Map Paradox | Strategic Battlefield |
| kourou-rocket | Europe launches from jungle | Lost Places | Strategic / infrastructure |
| naro-space-center | Korea launches from one island | Lost Places | — |
| starlink-orbit | 7,000 sats 65× closer | Hidden Networks | — |
| almost-touch-countdown | Neighbors that almost touch | Earth's Glitches | Map Paradox |
| brasilia-capital | Capital in the middle of nowhere | City Anatomy | Human Map |
| kansai-airport | Airport built at sea | City Anatomy | — |
| netherlands-maeslant | Giant sea doors | Planet Under Pressure | City Anatomy |
| saemangeum-seawall | 33 km seawall | Planet Under Pressure | — |
| tokyo-gcans | Underground surge tank | City Anatomy | Planet Under Pressure |
| korea-shelters | 17,000 shelters | Strategic Battlefield | Human Map |
| midterm-2022-map | 222 House seats flip | Human Map (electoral) | — |
| nvidia-story / ai-story / unabomber-mystery | non-map narrative | keep off factory playlists (or retire) | — |
| france-disconnect / grok / samples / upload | incomplete / tooling | — | — |

## Phase-1 ops note
1. Create 8 YouTube playlists (names = English titles above) when operator approves — token **can** `playlists.insert` (`youtube.force-ssl`).
2. Seed each with mapped existing videos + backlog topics.
3. Ship 3 pilots under `pilots/` before expanding render queue.
