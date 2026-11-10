# Pilot — Global Flows
**Slug:** `black-sea-wheat-flow`
**Working title:** Why Nearly a Third of the World’s Wheat Once Left Through One Sea
**Target length:** 40–45 s (~110 spoken words)
**Playlist:** Global Flows
**Engine group:** E04 Global Infrastructure
**Reuse:** Route arrows + cargo-ship library props; chokepoint camera grammar from hormuz/panama

## Narration (English)

**HOOK (0–8s)**
Bread far from Europe once started on one cold sea.
In twenty twenty-one, Russia and Ukraine together supplied about thirty percent of all wheat exports on Earth.

**BUILD (8–24s)**
Grain rolls from inland silos to Black Sea ports,
then out through the Turkish Straits to countries that cannot grow enough at home.
FAO called it what it is: a food-security artery, not a niche lane.

**TWIST (24–36s)**
When war scrambled those ports, prices jumped far beyond the shoreline.
A local battlefield became a global grocery shock—
because the dependence was already drawn on the map.

**CLOSE (36–45s)**
Follow the ships, not the speeches.
If the wheat lane shakes, dinner tables shake.
That is a global flow.

## Beat list (modules + props)

| # | t (s) | Beat | Modules | ggt calls / graphics | models3d props |
|---|---|---|---|---|---|
| 1 | 0–4 | World → Black Sea | World Map, Camera | `DiveZoom` Black Sea | — |
| 2 | 4–8 | Hook big number | Label, Story | `TypeLabel` “~30% WORLD WHEAT EXPORTS (2021)”; `CountUp`-style manual label if CountUp missing | — |
| 3 | 8–14 | Russia + Ukraine fills | Boundary, Label | `CountryFill`/`FlagFill` RU+UA; `FlagPin` both | — |
| 4 | 14–20 | Inland → port trucks/trains | Route | short `Connector` inland nodes → Odessa/Novorossiysk-class ports (schematic) | `pp_truck`, `train_container` |
| 5 | 20–24 | Ship exit via Turkish Straits | Route, Camera | `CurvedArrow` through Bosphorus; `Focus` Istanbul strait | `pp_cargo_ship` or `ship_cargo_a` with wake |
| 6 | 24–30 | Destination fan-out | Route, Label | arrows to N. Africa / Middle East / Asia sinks (schematic, not fake tonnage labels) | `ship_cargo_b` |
| 7 | 30–36 | Shock / disruption | Story | `ExplosionGlow` or red `TerritoryTint` on sea lane; price-shock `KineticTrail` “FOOD PRICES” | — |
| 8 | 36–42 | Dependence moral | Label | `RoadSign` TOP=LOCAL WAR BOTTOM=GLOBAL GROCERIES | — |
| 9 | 42–45 | Hold on ship lane | Camera | HOLD_DRIFT; title endcard | `pp_cargo_ship` |

## Fact locks
- Russia ~18% + Ukraine ~10% ≈ ~30% of global wheat exports in 2021 — FAO Information Note.
- Do not invent 2022–2024 export shares in this cut unless a fresh USDA/FAO table is added to sources.json.
- Optional later beat: USDA ~54 Mt Russian exports in 2023/24 (record) — separate Short, not mixed without on-screen year labels.

## QC reminders
- No invented country-by-country tonnage callouts on screen unless sourced.
- Ship motion must read as export flow (wake toward exit), not decoration.
