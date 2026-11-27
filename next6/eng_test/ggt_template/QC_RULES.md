# QC_RULES

## REF_DIFF (blocking) — t945u / t947u
Before any comparison sheet (ICON_SYSTEM_sheet / prop QC) is committed or emailed, run `ref_diff.ref_diff_check` on each REF|OURS row.

Measured (fractions of frame W/H):
- **anchor** `cx`,`cy` and `offset_from_country_*` vs country centroid
- **size_w** of the prop frame
- **face/bust framing** `face_top` / `face_bot` / `face_cy` (head near top, shoulders cut by frame bottom)
- **border_w** (thin grey vs thick coloured ring)
- **label stack** `pill_dy`, `label_dy` relative to frame centre (name pill overlaps frame bottom; country label below)
- **screen_center_dist** — if ref is off-centre, ours must not sit at screen centre
- warship: `side_shade`, `aspect` (extrusion proxy)
- wtc: `shadow_soft`, `shadow_len`

Tolerances live in `ref_diff.TOL`. Any breach → blocking `REF_DIFF` line; do not send the sheet.

t947u note: hand-built warship/WTC geometry is frozen pending the free CC0 3D model library. REF_DIFF still measures those rows; medallion placement/crop is the active fix target.

## Factory module QC (blocking) — factory modules pass

Run `python3 -c "from modules.qc import run_demos; import json; print(json.dumps({k:v['blocking'] for k,v in run_demos().items()}, indent=2))"` from the factory root (or `modules.qc.check_clip` on a planned clip). Any finding that is not `INFO`/`WARN` is blocking.

| Rule | What it catches |
|---|---|
| `CAM_SMOOTH` | Hook 1.7× and every glide: peak pan ≤ 0.35 H/s, peak log-zoom ≤ 40 %/s, pan accel ≤ 1.2 H/s². `plan_glides` sizes hook duration from `log(hook_k)` so the ease peak stays in cap. |
| `PLAN_GLIDES` | Glide-start keys (`g0`) are **not** holds — `interpolate_cam` must ease the move (linear-hold was painting real pans as HOLD_ZOOM). |
| `GLIDE` | Non-hold segments ≥ 0.55 s. |
| `CAM_REACT` | Network cut and Timeline year change emit `cam_reacts`; camera pan/bearing must move within 0.35 s. |
| `HOLD_DRIFT` | Configured pan in 0.004–0.030 H/s (0.021, above the 0.02 moving floor) and rot in 0.05–0.80 °/s. True holds keep zoom constant (`HOLD_ZOOM`). |
| `DWELL` | Cut labels stay visible ≥ `max(1.2, 0.25·words+0.6)` s. |
| `WORDS` / `NUMBERS` / `CLUTTER` | ≤ 3 words, ≤ 1 geo figure (year chrome excluded), ≤ 3 labels. Enforced by `modules.labels` (`squeeze`, flush caps) so drawers cannot exceed them. |
| `SAFE_AREA` / `EDGE` / `CUT` / `UI` | Labels clamped to (54,192)–(1026,1480); nothing into y>1500 UI or frame edge. |
| `OVERLAP` | Flush spatial-dedupes (80 px) and nudges; Cairo/Giza-style pairs cannot both paint. |
| `SEA_ROUTE` | Flow paths come from `searoute.sea_chain` (ocean A* + Suez/Panama hops), not raw great-circles. `land_frac` ≤ 0.15. |
| `ROUTE_JAG` | After Chaikin smoothing + coast-buffer despike, max turn angle per km ≤ 6 °/km. |
| `ROUTE_OFFFRAME` | At t=4.0 / 6.8 / 9.2, more than 2 % of a live route (or more than 2 points) outside the safe frame is a fail. |
| `LABEL_OVERLAP` | The caliper figure (`39 km`) must not overlap any other visible label (Hormuz name, node caption). |
| `FLOW_REDRAW` | One persistent `FlowRoutes` per story; year/highlight are keyed (`year_at` / `highlight_at`). Restarting a drawer at a year flip is a fail. |
| `ICON_MOTION_MEANING` | A library cargo-ship prop (natural colour) rides the highlighted flow route. |
| `HEATMAP_SEA` | Heat is clipped with `screen_ocean_mask`; mean ocean alpha must stay ~0. Ribbon kernel is land-only. |
| `PILL_HEIGHT` | Timeline year pill ≈ 9 % of frame height and is geo-anchored (then safe-clamped). |
| `STORY_MODULES` | `compile_story` instantiates `beat['modules']` into elements via `call_module` (Timeline + Flow + optional Network/Heatmap/Boundary/Label). |
| `CAM_ROLL` | Every glide ≥ 0.55 s has median \|rot\| ≥ 1.5 °/s (glide bank 4.5 °/s, peak ≤ 12 °/s). Holds stay in 0.05–0.80 °/s (0.55). |
| `CAM_REACT_DIVE` | Network cuts request `zoom_log`/`dive` (peak 8–16 %/s, never above 40 %/s). |
| `NODE_WEIGHT` / `CUT_HOLD` | Node diameter 90–130 px (min 80). Cut links stay red-dashed ≥ 1.2 s; camera dives at `cut.t`. |
| `CLOSE_PULLOUT` | Story `close` hd ≥ 1.8× the previous beat. |
| `DATE_FLIP` | Timeline accepts a year or `YYYY-MM-DD` → “August 9, 1945”; pill height 7–11 % H. |
| `DIVE_THROUGH` | A beat with `dive_through: true` becomes one legal glide (≥ 0.75 s when scale > 4×). |

| `BANK_CAP` | Mid-dive `\|rot\|` ≤ `GLIDE_ROLL_MAX_DEG` (8°) + 1.5° slack so `crop_basemap` never shows fillcolor corners. |
| `SEA_GRID` | `searoute.STEP` ≤ 0.25°. |
| `NETWORK_MUTE` | Network default mute stays on (surround desat/dim, including ocean). |
| `NE_RINGS` | Boundary/heatmap/shape-drop rings have ≥ 20 vertices (real NE polygons, not kite hulls). |
| `STORY_EXTRAS` | Story JSON stages TargetRings, Stamp, and Medallion. |
| `POST_LAND` | Rings / stamp / medallion start ≥ land + 0.20 s. |
| `CHOICE_FORK` | A Flow has ≥ 2 routes visible together. |
| `SEQ_LIGHTUP` | `flow._SEQ_REGIONS` exists; crossed regions can FactionTint (Egypt NE fill on Red Sea cross). |
| `ORTHOGONAL_NET` | Network keeps E–W / N–S two-colour grouping (0.80 s stagger). |
| `MEDALLION_OCTAGON` / `MEDALLION_SIZE` | Medallions are octagons; diameter 0.22–0.32 W. |
| `TARGET_RINGS` | Outer 240–420 px, stroke ≥ 6 (demo default 360 / 8, gold `#CAA736`). |
| `PIN_SIZE` / `FLAG_PIN` | FrontLine / FlagPin markers 40–70 px (demo 50). |
| `EXPLOSION_GLOW` | Explosion radius 80–240 px. |
| `ROAD_SIGN` | Choice-sign width 200–360 px. |
| `HATCH_ZONE` | Diagonal hatch spacing 12–36 px, clipped to NE rings. |
| `SHAPE_DROP` | Detached silhouette uses a high-vertex ring. |
| `INSET_CARD` | ≤ 2 name/figure rows. |
| `STAT_PILLS` | ≤ 3 chrome pills. |
| `HARVEST_API` | Every constructor named in `HARVEST_TRACE.md` exists. |
| `NO_ESRI_TILES` / `NO_LEADER_LINES` / `NO_COGGNIZE_WM` / `NO_WHIP_BLUR` / `NO_TILTED_LABELS` / `NO_3D_PEOPLE` / `NO_HAMMER_SICKLE` | Observed-but-forbidden treatments stay unimplemented. |
| `HOLD_ZOOM` | Hold zoom ratio ≤ 1.22. |

See `HARVEST_TRACE.md` for the observation → function → QC → demo-frame lock.


REF_DIFF / ICON_QUALITY stay N/A for these line / fill / pin / pill modules.
