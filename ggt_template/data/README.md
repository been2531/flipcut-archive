# Factory data

No invented numbers. Every coordinate and volume below is copied from a named open source.

| File | What | Licence | Notes |
|---|---|---|---|
| `landing_cities.json` | Landing-region cities (lon/lat, POP_MAX) | Public domain — Natural Earth 10m populated places | Not surveyed cable stations |
| `cities_all_used.json` | All NE cities referenced by routes | Public domain — Natural Earth | Includes NAMEASCII variants (Ad Damman, El Giza, Bur Said) |
| `corridors.json` | Great-circle links between landing cities | Public domain coordinates; geometry is geodesic | **Not** surveyed cable routes. TeleGeography `cable-geo.json` is CC BY-NC-SA 3.0 and is **not** used |
| `marine_places.json` | Named straits / capes | Public domain — Natural Earth 10m marine polygons and region points | Hormuz is the meeting vertex of the Persian Gulf and Gulf of Oman polygons (NE has no Hormuz polygon). Panama Canal marker is the midpoint of Colon and Panama City |
| `eia_chokepoints.json` | Oil transit volumes, million b/d, 2020–1H25 | Public domain — U.S. government work | EIA World Oil Transit Chokepoints Table 1, retrieved 2026-11-10. Source URL recorded in the file |
| `flow_routes.json` | Ordered NE-city waypoints + EIA volume keys | Public domain sources above | Paths are great-circle segments between those cities, not TSS lanes |
| `heatmap_points.json` | Egypt populated places + world megacities, POP_MAX | Public domain — Natural Earth | Heatmap engine also accepts GHSL (CC BY 4.0) or WorldPop (CC BY 4.0) grids; none are bundled (too large) |
| `timeline_events.json` | Canal opening years, Suez Crisis, EIA 2023/2024 | Historical record + EIA Table 1 | |
| `story_suez_cape.json` | hook→build→twist→close beat file | Uses the files above | Compiled by `modules.story.compile_story` |

Natural Earth terms: https://www.naturalearthdata.com/about/terms-of-use/
EIA page: https://www.eia.gov/international/content/analysis/special_topics/world_oil_transit_chokepoints/
