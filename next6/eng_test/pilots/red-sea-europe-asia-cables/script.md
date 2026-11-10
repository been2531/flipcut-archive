# Pilot — Hidden Networks
**Slug:** `red-sea-europe-asia-cables`
**Working title:** Why Over 90% of Europe–Asia Internet Still Rides the Red Sea
**Target length:** 40–45 s (~108 spoken words)
**Playlist:** Hidden Networks
**Engine group:** E04 Global Infrastructure
**Reuse:** undersea-cables route art + Connector/CurvedArrow; no new Network Engine required for v1

## Narration (English)

**HOOK (0–7s)**
Your message to Asia does not fly through space.
It swims.
Over ninety percent of Europe–Asia capacity still rides cables under the Red Sea.

**BUILD (7–24s)**
Fiber lines climb out of the Indian Ocean, hug Yemen’s coast, then cross Egyptian land to the Mediterranean.
TeleGeography maps them as the main digital highway between the two continents—
not a backup path. The highway.

**TWIST (24–36s)**
In February twenty twenty-four, several of those cables failed at once.
Operators rushed traffic onto longer detours.
You cannot instantly move a six-lane ocean of data onto a two-lane bypass.

**CLOSE (36–45s)**
Satellites look modern.
But the modern internet still depends on glass tubes on a single narrow sea floor.
One map. One choke. Global lag.

## Beat list (modules + props)

| # | t (s) | Beat | Modules | ggt calls / graphics | models3d props (MANIFEST stems) |
|---|---|---|---|---|---|
| 1 | 0–3 | Globe → Red Sea dive | World Map, Camera | `hook_flyin` / `DiveZoom` / `Focus` on Red Sea | — |
| 2 | 3–7 | Hook text + cable glow | Label, Story | `TypeLabel` “90% EUROPE–ASIA CAPACITY”; soft `KineticTrail` | `pp_submarine` (enter with wake) |
| 3 | 7–14 | Full cable corridor draw | Route (partial), Network (simulated) | `CurvedArrow` / `Connector` chain Aden→Red Sea→Suez→Med; `GraphicChain` | `pp_cargo_ship` (threat context, small) |
| 4 | 14–20 | Yemen coast pinch | Camera, Boundary | `Focus` southern Red Sea; `OutlineDraw` coast | `nasa_dish_70m` (shore station cue) |
| 5 | 20–24 | Egypt land bridge | Route, Label | terrestrial dashed `Connector` across Egypt; `FlagPin` EG | `pp_pyramid` (tiny geographic cue) |
| 6 | 24–30 | Cut / flash fail | Story, Label | `FlashBurn` or red `ProhibitionStamp` on 2–3 cable segments; dim other links | — |
| 7 | 30–36 | Reroute around Africa / via Pacific | Route, Camera | longer `CurvedArrow` Cape / eastward alternate; slower glide | `ship_ocean_liner` (slow alternate metaphor) |
| 8 | 36–42 | Satellite vs cable contrast | Label | `LibraryProp` satellite small vs thick seafloor line; `RoadSign` TOP=CABLES BOTTOM=SATELLITES optional | `pp_satellite` or `nasa_satellite_acrim` |
| 9 | 42–45 | Close hold + title | Camera, Story | HOLD_DRIFT on Red Sea; endcard title | — |

## Fact locks (must match sources.json)
- “Over 90% of all Europe–Asia capacity … Red Sea” — TeleGeography (Mauldin, 2024-01-17).
- Feb 2024 multi-cable faults / ~25% traffic impact estimate — BBC citing HGC; TeleGeography fault notes.
- Reroute analogy / cannot fully shift instantly — TeleGeography Red Sea article.
- Do **not** claim “99% of all internet” in this cut; that is a separate intercontinental-capacity claim (other backlog item).

## QC reminders
- No badge discs; props house-look / library.
- Icon motion must mean something (submarine transit, cable draw-on, fail flash).
- HOLD_DRIFT on final hold; CAM_REACT on each entrance.
