# GGT factory modules

GlobeFlip is one map factory. Playlists differ by data and story, not by a new engine.

Strategy doc modules vs this template:

| Doc module | Status | Where |
|---|---|---|
| World Map | existed | `engine.py` basemap + Natural Earth / EOX S2-2016 |
| Camera Engine | existed | `director.py` + `engine.apply_drift` / `hook_flyin` (HOLD_DRIFT, CAM_REACT, CAM_SMOOTH, GLIDE ≥ 0.55s) |
| Boundary Engine | existed | `CountryFill`, `FlagFill`, `OutlineDraw`, `FillWipe` |
| Label Engine | existed | `TypeLabel`, declutter, no leader lines |
| Route Engine | **extended** | old `PathProp` = one icon on one path. New `modules.flow.FlowRoutes` = many volume-weighted routes, chokepoint highlight, alternate route |
| Network Engine | **new** | `modules.network.Network` — nodes, animated links, node-removal cut |
| Heatmap Engine | **new** | `modules.heatmap.Heatmap` — point or grid density |
| Timeline Engine | **new** | `modules.timeline.Timeline` — year pill that other modules can follow (`timeline.active`) |
| 3D Terrain | not in this pass | still the existing basemap / future GEBCO |
| Story Engine | **new** | `modules.story.compile_story` — hook→build→twist→close beat file → camera keys + module plan |

A new episode is a data file + a beat file:

```python
from modules import network_from_data, flow_from_data, heatmap_from_ne_egypt
from modules import timeline_from_events, compile_story, install
install()   # wraps anim._draw so factory kinds render inside the live engine
plan = compile_story('data/story_suez_cape.json')
```

## Honour existing QC

- Camera keys come from `core.plan_glides` (GLIDE ≥ 0.55s, pan ≤ 0.35 H/s, zoom ≤ 40%/s, hook fly-in 1.7×).
- Holds keep zoom fixed and pick up HOLD_DRIFT (pan 0.0084 H/s, rotation 0.082°/s).
- Labels sit on the node / chokepoint / city — no leader lines, no dots under text.
- Counts stay as flat figures (not used here); props stay matte library models when an episode asks for them.
- No TeleGeography geometries (CC BY-NC-SA, non-commercial).

## Playlist → module

- Hidden Networks / World on Edge → Network (draw, then cut a node)
- Global Flows / Global Chokepoints → Flow (EIA volumes, Hormuz / Suez / Cape)
- Human Map → Heatmap (NE POP_MAX now; GHSL/WorldPop grids later)
- Then-vs-now stories → Timeline + Story beat file
