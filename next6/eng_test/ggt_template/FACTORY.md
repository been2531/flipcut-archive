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

- Camera keys come from `core.plan_glides` (GLIDE ≥ 0.55s, pan ≤ 0.35 H/s, log-zoom ≤ 40%/s including the 1.7× hook ease-peak; glide-start keys are not holds). `CAM_REACT` / `CAM_REACT_DIVE` on network cuts (zoom_log) and year flips (pan/rot).
- Holds keep zoom fixed and pick up HOLD_DRIFT (pan 0.021 H/s, rotation 0.55°/s). Glides bank at 4.5 °/s (`CAM_TILT_ROLL`).
- Labels go through `modules.labels` (≤ 3 words, 1 figure, ≤ 3 labels, safe-area clamp). No leader lines, no dots under type.
- Flow paths are sea-routed (`modules.searoute`); a library cargo ship rides the highlighted route. Heatmaps use a land-clipped Nile-shaped fill + mute-outside + target rings (not faint splats). Network pins are 90–130 px red rings with a travelling library plane.
- `compile_story` reads `beat['modules']` and emits `plan['elements']` via `call_module` (Timeline, Flow, Network, Heatmap, Boundary, Label extras). Close beats auto-pull-out to ≥ 1.8× previous hd; `dive_through` marks a legal dive glide.
- Blocking checks live in `modules.qc` (QC_RULES.md factory section).
- Counts stay as flat figures (not used here); props stay matte library models when an episode asks for them.
- No TeleGeography geometries (CC BY-NC-SA, non-commercial).

## Playlist → module

- Hidden Networks / World on Edge → Network (draw, then cut a node)
- Global Flows / Global Chokepoints → Flow (EIA volumes, Hormuz / Suez / Cape)
- Human Map → Heatmap (NE POP_MAX now; GHSL/WorldPop grids later)
- Then-vs-now stories → Timeline + Story beat file


Blocking module QC: `modules.qc` (see QC_RULES.md factory section). `compile_story` emits `plan['elements']` from `beat['modules']`. Flow paths use `modules.searoute`.


## Episode API

Episodes (Hidden Networks, Global Flows, Earth's Glitches, later spain-africa-cities / egypt-nile-ribbon) should call factory modules directly — either from a beat JSON or from `scenes.py`. Do not hand-tune per demo.

```python
from modules import (call_module, compile_story, plan_glides,
                     Network, FlowRoutes, Heatmap, Timeline,
                     FactionTint, MuteOutside, FrontLine, Steamroll,
                     TargetRings, Stamp, CountGrid, Medallion,
                     KineticTrail, Caliper, CurvedArrow)
from modules.core import plan_glides, pose_at

# A) story JSON — beat['modules']
# {"engine": "boundary", "action": "mute", "rings": "nile"}
# {"engine": "boundary", "action": "tint", "faction": "japan"}
# {"engine": "boundary", "action": "steamroll"}
# {"engine": "heatmap",  "action": "show"}
# {"engine": "network",  "action": "show", "cut_id": "alexandria", "cut_t": 6.6}
# {"engine": "flow",     "action": "show", "routes": ["gulf_to_suez","gulf_to_cape"], "highlight": "hormuz"}
# {"engine": "timeline", "action": "set_year", "year": 2024}
# {"engine": "timeline", "action": "set_year", "date": "1945-08-09"}
# {"engine": "label",    "action": "rings"}          # uses beat focus lon/lat
# {"engine": "label",    "action": "stamp"}
# {"engine": "label",    "action": "kinetic", "text": "History is never what they taught you"}
# {"engine": "label",    "action": "medallion", "name": "Hirohito", "faction": "japan"}
# Camera: set beat.focus {lon,lat,hd} and optional dive_through: true
plan = compile_story('episode.json')   # plan['cam_keys'], plan['holds'], plan['elements']

# B) scenes.py constructors (same objects the JSON path emits)
el = []
call_module('boundary', 'mute', 0.4, 10, host=el, rings='nile')
call_module('network', 'show', 0.15, 10, host=el, cut_id='alexandria', cut_t=6.6)
```

`install()` wraps live `anim._draw` so these kinds render inside the existing engine.
