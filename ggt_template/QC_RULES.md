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

## ASSET_REUSE (blocking) — existing library first (2026-11-14)

Every clip plan must be built from the frozen library. This rule exists because
the Inchon / Red Sea passes hand-built props, medallions and explosions outside
`ggt_template`, so `assets/icons/extrude`, `assets/models3d`, `assets/blasts`
and `assets/portraits` never reached a render and the shots read as diagrams.

Run with the rest of QC (`check_clip` calls it automatically):

```
from modules.asset_registry import inventory, check_asset_reuse
print(json.dumps({k: v['count'] for k, v in inventory().items()}, indent=2))
print(check_asset_reuse(elements, plan=plan, total=10.0, story_type='military'))
```

| Check | Blocks when | Fix |
|---|---|---|
| `referenced asset not in the library` | an element/plan points at a file under `assets/` or `data/` that is not in `inventory()` | use a library id, or add the file to `assets/<family>/` and register it in `FAMILIES` |
| `medallion … not the octagon spec` / `d=… outside 0.22-0.32 W` | a medallion is `circle` or off-size | `Medallion(shape='octagon', style='v10', d≈0.24W)` |
| `explosion has no plate from assets/blasts` | an explosion element with no `assets/blasts/*.png` plate (flat dot / drawn disc) | `ExplosionGlow(look='photo')` over a Kenney plate, or `photo_blast_sprite` |
| `medallion … has no portrait from assets/portraits` | medallion without a licensed portrait (placeholder bust) | add the portrait + licence row, or drop the medallion |
| `WARN required family unused for story type` | a family in `REQUIRED_BY_STORY[type]` is never referenced (e.g. `extrude` on a military story) | use it, or record why in `story.json` `reference.not_applicable` |

Library inventory by family (counts from disk, `models3d` from `CATEGORY_COUNTS.json`):
`extrude` 28 · `models3d` 92 · `silhouette` 51 · `fluent_color` 73 · `system` 60 ·
`props` 3 · `blasts` 14 · `clouds` 4 · `emblems` 1 · `flags` 3 · `portraits` 4 ·
`graphics` 1 · `qa_refs` 17 · `qa_proof` 59 · `street` 2 · `basemap` 3.

Code-review rule that goes with the gate: new episode work does not live in
`work/incheon/` or `globe_flip/`; stages 1-5 are upgraded **inside**
`ggt_template` (module + asset + proof still), never as a parallel script.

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
| `NO_ESRI_TILES` / `NO_LEADER_LINES` / `NO_COGGNIZE_WM` / `NO_WHIP_BLUR` / `NO_TILTED_LABELS` / `NO_3D_PEOPLE` / `NO_HAMMER_SICKLE` | Observed-but-forbidden treatments stay unimplemented. 2026-11-15: `NO_LEADER_LINES` now allows an `IconBubble` stand, and `NO_TILTED_LABELS` allows `MapLabel(angle_deg)` — both bounded by `ICON_BUBBLE` / `TILT_LABEL` below. Ribbons, 3D people, whip entrances, watermarks stay blocked. |
| `HOLD_ZOOM` | Hold zoom ratio ≤ 1.22. |

See `HARVEST_TRACE.md` for the observation → function → QC → demo-frame lock.


REF_DIFF / ICON_QUALITY stay N/A for these line / fill / pin / pill modules.

## Group 3 · Tactical Lines & Arrows (blocking, 2026-11-14 stage 2)

Measured on the element the renderer actually used; enforced in
`modules/qc.check_harvest_extras`.

| rule | gate | why |
|---|---|---|
| `HERO_STROKE` | hero arrow stroke **26–30 px** (default 28) | ref4 f_0121 / BATTLEFIELD §B3 hero arrow is 28 px; 22 px read as a hairline |
| `HERO_STROKE` colour | hero arrow colour = saturated yellow **(251,215,2)** | measured on the ref arrow; GOLD (202,167,54) disappeared over the crimson fill |
| `HERO_STROKE` shadow | cast shadow present, **alpha ≥180** (6 px offset) | the yellow has to hold on both teal sea and crimson fill |
| `FORCE_AREA` | arrow glyph area **≥10,000 px²** (stroke × length + head triangle) | a short arrow is a diagram tick, not a tactical mark |
| arrow head | head = **2.2×** stroke | ref proportion |
| draw-on | ease-out spring **≥0.6 s** | `HERO_DRAW_S = 0.65` |
| `PIN_SIZE` | front-line emblem disc **40–70 px**, **2 rows** | SHOT_GRAMMAR 02 (two-row emblem line) |
| steamroll | advance **≥2 s** | `FrontSteamroll` forces `t1 ≥ t0 + 2.0` |
| leading edge | glow **8–14 px** at the contact, drawn while advancing | BATTLEFIELD §B3 |

## Group 4 · 3D Props & ImpactFX (blocking, 2026-11-14 stage 2)

| rule | gate | why |
|---|---|---|
| `PROP_SIZE` | hero prop width **18–22 %W** including shadow | `CutoutProp w=520` was 48 %W |
| `PROP_SOURCE` | prop resolves through `asset_registry.resolve_prop()` to `models3d/props`, `icons/extrude` or `icons/props` | a beat may not hand-build a prop |
| prop angle | `yaw` ∈ {0, 45, 90} when the library has the variant (`_y045` / `_y090`) | the 3-angle library is the rotation cue |
| `FORCE_BLAST` | impact core diameter **≥15 %W**, **≥8 plates** from `assets/blasts` | a flat dot / still sprite is not a strike (ASSET_REUSE also blocks it) |
| impact timing | flash frame + shock ring at `t0` (the verb) | BATTLEFIELD §B9 "play with the verb, not after it" |
| `TIDE_GAUGE` | inset disc **420–520 px**, ring **8–12 px** | reuses one InsetDisc instead of a full-screen gauge |
| `PROP_TERRAIN` | a **sea** prop sits on water, a **land** prop on land: 5 footprint samples (centre + four quarter points) on the Natural Earth 0.25° ocean grid, ≥80 % on its own terrain | `asset_registry.PROP_DOMAINS` + `layout.prop_terrain_frac`; the layout solver snaps to the nearest valid spot and geo-anchors the prop, so the camera glides under it instead of sliding it across the coast |
| `PROP_MATERIAL` | models3d renders are tinted by category with their luminance kept (navy slate / armour olive / cargo rust / air titanium / fire crimson / industrial steel) | `core.tint_prop`; a white clay miniature is the defect ("모형은 하얀색 그대로 쓸 수 없다") |
| `PROHIBITION_STAMP` | diameter **180–220 px**, ring **18 px** | ref4 stamp |
| `ROAD_SIGN` | width **200–360 px** | unchanged |

## Reference devices (blocking, 2026-11-15) — `modules/refdevices.py`

The last eight GeoGlobeTales uploads (2026-10-17 … 11-12) added eight devices
outside the 51-row harvest sheet. They are allowed now, but each one is measured,
because the reason our frames read flatter than the reference is that our rules
were *stricter* than the reference — not that our renders were worse.

| Rule | Gate |
|---|---|
| `WORDMARK_SERIF` | The hook wordmark names a face that exists in `assets/fonts` (OFL set) and it is a **serif** face (`playfair_*`, `cinzel_*`, `cormorant_*`, `notoserif_*`). A sans hook fails. |
| `WORDMARK_SIZE` | The widest line reaches **≥42 % of frame width** at some point in the element's window (the UK hook is 62 %; the incheon pilot measures 51 %). |
| `WORDMARK_WORDS` | ≤ 12 words in the whole wordmark. A paragraph is not a hook. |
| `WORDMARK_CAPTION` / `WORDMARK_EDGE` | Letters clear the caption band (y 1210–1370) and do not run past ±25 % of the frame. |
| `TILT_LABEL` | A rotated label: \|angle\| 8–42°, `style='text'` (a tilted *pill* is not the reference), place names only (no figures), ≤ 1 tilted label per clip. |
| `ICON_BUBBLE` | Badge d 90–150 px, ring 7.5 % of d, stand stroke 2–5 px, stand length 40–420 px, ≤ 3 badges, icon resolved from `assets/icons/{fluent_color,system,props}`. The badge's *box* is the disc **plus** its caption (`refdevices.bubble_extent`), and badge + caption must finish above `caption_band_top()` — `layout.keep_chrome_above_band()` lifts it, the renderer repeats the solve and cuts the leader at the band line (fundy_tide 11.00 s printed `EVERY 12 H` / `TIDE` through `two high tides a day`). |
| `FLAG_CARD` | w 108–195 px, and a fill (`CountryFill` / `FlagFill` / `FactionTint`) of the same country must be on screen for ≥ 0.4 s at the same time — a card alone is the old `NO_FLAG_CARD` defect. The match is geometric when the fill came from `story.json` (subject rings, no country name). |
| `ARCHIVE_CARD` | Frame width 28–58 % W, \|tilt\| ≤ 16°, image resolves inside `assets/` (no outside file), and the card travels ≥ 30 px while it enters (a card that pops in is a sticker). Its border caption is *printed* type: ≤ 34 % ink and ≥ 0.55 glyph runs per letter (`ARCHIVE_LABEL_TYPO`, `refdevices._card_caption`). The old caption was `text_sprite`'s house `stroke=7` on 30 px — 55 % ink in **one** run, the letters merged into a bar. |
| `BLOOM` | Measured by drawing the frame twice: bright-band (luma > threshold) lift **1.5–30 %**, dark-half lift **≤ 6 %** (a bloom that lifts the darks is haze, not glow), and the pass may touch **≤ 70 % of the frame** (a threshold that lifts everything is a global grade, not a bloom). |
| `PLATE_STYLE` | The plate changed the frame by **mean \|Δ\| ≥ 8** and is one of `sand` / `sepia` / `blueprint`; `WARN` below hd 6°, where the 50 m coast becomes an illustration. |
| `FONT_LICENSE` | Every `font_path` an element renders must be named in `ASSET_LICENSES.json` font rows or `assets/fonts/index.json` (sha256 + OFL text). |

Device demos: `run_demos(only=['wordmark'])` and `run_demos(only=['devices'])`.
They are opt-in so the eight frozen demo clips keep their QC history. Proof
sheet: `QA/hook_proof/_sheet.jpg` (`python3 QA/hook_upgrade_proof.py`).

A device may also carry `dur` (or `t1`) in `story.json`: it ends early inside its
beat, so the hook wordmark does not grow out of frame while the camera leaves for
the next beat (incheon pilot: `dur: 3.6` on a 5.2 s hook).


## Tier-1 devices (blocking, 2026-11-15) — `modules/refdevices.py` (ten-million-view set)

The eight top hits of the channel (bible §3) add ten devices on top of the 2026-11-15
hook set above. Every one is drawn by a factory handler, so demos, QC sampling and the
episode renderer share the same code, and each is measured — a device that is present
but flat is the defect these gates exist for.

| Rule | Gate |
|---|---|
| `HATCH_FILL` | Diagonal hatch fill: \|angle\| **18–72°** (0/90 reads as a stripe), spacing **10–40 px**, line **2–7 px**, fill alpha **0.30–0.85**, outline **3–8 px**, the polygon covers **≥0.4 %** of the frame, and two hatched countries in one clip differ by **ΔRGB ≥ 60** (bible §4-3: never the same colour twice). |
| `COUNTUP_PICTO` | Row of **8–12** figures (the reference uses ten) from `assets/icons/silhouette`, figure font **110–220 px**, row **≥24 %W**, the value must actually change across its window (a static figure is a label), and at least one figure fills. One row per clip. |
| `STRIKE_LABEL` | Correction stroke in the role red (**ΔRGB ≤ 55** from `#C11C12`), stroke **5–18 px**, label **48–140 px**, `strike_word` must be a substring of the label text (the stroke crosses the word the caption names), and it crosses **≥20 %** of the line. |
| `MEASURE_ARROW` | Line **60–900 px** on screen, both endpoints project inside the frame, stroke **3–10 px**, and a numeric label must match the great-circle distance of its own coordinates within **8 %** (`text='auto'` writes the figure from the geometry, so it cannot drift). Cap 2 per clip. |
| `RANK_BADGE` | Rank **1–100**, font **40–96 px**, leader **30–240 px**, swaps at least **0.2 s** apart and inside the element window. Cap 2 per clip. |
| `EMPHASIS` | Emphasis word **≥140 px**, colour must equal the role colour (red = prohibition/correction, yellow = rank/route, cyan = data), width **≤94 %W**, must clear the caption band (y 1210–1370), ≤2 blocks per clip. |
| `HEX_INSET` | `ArchivePhotoCard(shape='hex')`: width **26–58 %W**, white border **10–36 px**, \|tilt\| **≤8°**, image resolves inside `assets/`. A still inset does **not** owe the `ARCHIVE_CARD` slide. |
| `LEADER_LABEL` | Leader **40–260 px**, dot **4–12 px**, label **60–130 px**, label box inside the frame and clear of the caption band. |
| `PLATE_STYLE dark` | `dark` is a registered plate now; a night plate must also measure **mean V ≤ 0.38** (a plate that claims dark but stays mid-grey fails). Consecutive plate windows must overlap for a crossfade (no gap). |
| `FONT_LICENSE` | unchanged — every face still has to be in the manifest. |

Human-readable colour rule (`role_color()` / caption markup `{num:80%}`): red is
prohibition/correction, yellow is rank/route, cyan is data, everything else is body
white. `story.json` captions may carry the markup; the renderer strips it and paints the
marked token in its role colour.

Device demo: `run_demos(only=['tier1'])` (the 82 s spec story, below).
Proof sheet: `python3 QA/tier1_devices_proof.py` →
`downloads/ggt_tier1_devices_sheet.png` (18 panels, measurements read off the elements).

## Channel format — the 80-second cut (2026-11-15) — blocking / WARN by format

`work/ggt_deep_channel_bible.md` §2-2: in 2025-10 the channel went from "exactly 60 s"
(87 films) to a **73–114 s** format — of the 56 films since, none is 60 s and the median
is 82 s. 100–119 s films average 16.15 M views against 9.92 M for 60–79 s. The template
therefore targets **75–95 s (ideal 82 s)**, with 60 s and 114 s as hard ends, and keeps
the 60 s-era episodes legal as legacy.

```
FORMAT_80S = band 75–95, ideal 82, min 60, max 114, plates 2, hook 2–4 moves in 3 s
FORMAT_60S = band 40–62, ideal 60, min 30, max 70, plates 1   (legacy episodes)
```

| Rule | Gate |
|---|---|
| `DURATION` | `total > 114` blocks. Above 95 s (still ≤114) is `WARN long`. Below 75 s is `WARN short` when the cut declares the 80 s format; a plain 60 s-era cut reports `WARN legacy`. A declared `"format": "80s"` story also gets the living-hold camera preset by default. |
| `PLATE_SWAPS` | A 60 s+ cut changes plate at least **twice** (bible §4-2: the plate swap is the chapter signal). Fewer blocks in a declared 80 s cut, warns otherwise. |
| `LOOP_RETURN` | The last 10 s either returns to the opening frame (pan ≤0.55 H, zoom ≤1.75×) or lands a punchline device. Otherwise `WARN` (bible §4-4: the last 10 s re-arranges what was seen, it does not add new information). |
| `TRANSITION` | Per-beat grammar `glide` (default) / `snap` / `cut`. A `snap`/`cut` whose move needs more than 0.55 s gets a `WARN` and `plan_glides` keeps the rate caps instead of breaking them. A `twist` beat with a ≥0.06 H / ≥1.18× move on a smooth glide warns — a turn reads as a turn on `transition='snap'`. `cut` also stages the factory flash-burn on its own instant. |
| `HOOK_3S` | 0–3 s must have (1) a caption on screen at **0.0 s**, (2) **2–4** camera moves, (3) at least **one off-map visual** (hex inset, rank badge, count-up row, strike, flag card, wordmark, emphasis, leader label…). WARN for legacy cuts, blocking in a declared 80 s cut. |

## Camera — continuous motion, living holds, transitions (2026-11-15)

The reference's opening is *one* movement over four camera keys, not four hops that stop
dead. `modules/core.py` carries three changes and each has its own measured bound:

| Rule | Gate |
|---|---|
| `HOOK_CHAIN` (`chain_ease`) | Inside the 0–3 s window a key **between two moves** keeps **62 %** of its linear velocity (`CHAIN_KEEP`), applied on **both** sides of the junction — a one-sided chain stepped 0 → 0.38 of peak and measured 1.7–11 H/s² (over `CAM_SMOOTH`'s 1.2). Outside 3.05 s the house ease is unchanged, which is why the frozen episodes still measure the same. |
| `HOLD_DRIFT` (living hold) | `camera.preset: "living"` (the 80 s default): pan 0.012 H/s, rot 0.34 °/s, roll 3.2, **breath 0.013** log-zoom/s. The hold push is **monotone** (a breathing in-and-out would count as a `CAM_JITTER` reversal) and the total drift is clamped to **2 % of a frame**; a hold whose next move is shorter than 0.8 s stays frozen, because releasing that offset inside a snap cost 1.8–17.9 H/s². |
| `TRANSITION` | see above: glide for a regional move, snap/cut for a contrast beat, plate windows overlapped for a crossfade (`draw_plate` cross-fades with `env`). |
| `CAM_SMOOTH` / `CAM_JITTER` / `BANK_CAP` | unchanged and still blocking: peak pan ≤0.35 H/s, zoom ≤40 %/s, pan accel ≤1.2 H/s², 0 velocity/rot spikes, bank ≤±8°. The opening preset therefore spans ~1.4× of zoom over three moves instead of the reference's hard ~8× pull-out — the cap is the house limit, recorded as a known gap. |

The proof sheet prints the measured 0.2 / 0.9 / 1.7 / 2.7 s camera centre and `hd`
with the per-hop pan (H) and zoom (×), so the rhythm can be checked without a render.

## Layer stack, subtitle band, plate tone (blocking, 2026-11-15 — Inchon pass)

Three defects that the earlier gates could not see because each was a *draw order* or a
*tone* property rather than a missing element. Each one now has a measurement:

| Rule | Gate | What it measures |
|---|---|---|
| `WORDMARK_OCCLUDED` | blocking | The frame is drawn twice (with and without the wordmark) over the same other elements; the share of the wordmark's own box whose pixels change by >18 counts as **ink**. Below `WORDMARK_VIS_MIN` (30 %) the type is being painted over — the Inchon loop read 53 % with the wordmark on the old `under` layer and 58 % with `layer: "top"`. `check_wordmark` also names the later-layer elements that cover the box. |
| `MEASURE_BAND` | blocking | `MeasureArrow` resolves `refdevices.caption_band_top()` (y 1288 − a fs-80 line − clearance; `compile_story` tightens it from the captions it staged), cuts the ink at that line, flips the label to the other side and clamps it above the band, and records the cut. The gate blocks when any ink ends inside the band, when the whole arrow is inside it, or when more than `MEASURE_TRIM_MAX` (35 %) of the line had to be cut — that means the camera should move, not the ink. A decimal label ("3.8 km") is parsed as one number; it used to be read as "38 km". |
| `SEPIA_TONE` | blocking (sepia only) | Warmth `mean R − mean B ≥ 40`, printable contrast `p95 − p5 ≥ 80`, paper tooth `high-pass mean |Δ| ≥ 2.0`. Measured on the Inchon close: the old plate read **25 / 60 / 3.3** and the duotone plate **69 / 134 / 3.7**; the 4.8° Diomede close reads 57 / 92 / 2.9, so warmth and range are the separating numbers and the tooth only catches a flat fill. The old sepia passed `PLATE_DELTA` (it did change the frame) while reading as a fog over the satellite: it mixed the land tone into a barely desaturated photo. `paint_sepia` is now a duotone ramp (ink → paper) over smoothed relief, with a printed double coast (dark ink + paper halo). At `hd ≤ 3` the relief is read from the **regional** plate (NE2 at that zoom is a 4096-px world raster upsampled ~40×, i.e. the camouflage the paper was meant to replace): measured 4.7 → 4.9 tooth, range 95 → 109, warmth 68 at hd 2.5. |
| `CAPTION_CLEAR` | blocking | `layout.check_collisions`: a badge or a posted road sign may not reach into the subtitle band (verified at every beat midpoint from `collect_chrome`, which now reports `bubble` / `sign` / `gauge` / `rings` boxes). The band top is `min(caption boxes, refdevices.caption_band_top())`. fundy_tide 11.00 s (`bubble …y=1237, 1323`, band top 1209) is the recorded case. |
| `ROAD_SIGN_CLEAR` | blocking | A `RoadSign` standing on the map may not sit on the `TideGauge` / `TargetRings` that marks the place it comments on (≥ 8 px gap). `layout.resolve_chrome_collisions` separates them by the smallest displacement on a 16-px grid, which slid the fundy sign 352 px up off the ring's edge instead of 495 px (`CHROME_REACH` still bounds it). fundy_tide 43.00 s is the recorded case. |

Two structural fixes came with them:

* **`plate` layer.** A `PlateStyle` element used to sit on the `grade` layer with the base
  `ColorGrade`, and because the grade element is appended later it was painted **after** the
  plate: `ref4_natural` re-greened the sepia plate (measured on the Inchon close). `LAYER_Z`
  now has `plate: 0.5` between `grade` and `under`, and `sample_labels` skips it like `grade`.
* **`CROP_MODE`/`basemap_region` coverage.** `_cam_bbox` now divides the frame width by
  `cos(lat)`: Mercator stretches latitude, so a 3.4° frame at 65.7°N is 4.7° of longitude
  wide, not 1.9°. With the old number `pick()` accepted plates the crop then ran off, and the
  wrapped edge pasted Siberia into Alaska. The wrap paste itself now only runs for a plate
  that spans ~360°; a regional plate running off its edge leaves the ocean fill.
