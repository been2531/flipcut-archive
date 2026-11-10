# HARVEST_SPEC — techniques to plant in factory modules

For the worker on `box/ggt-factory-modules`. **Do not treat this file as a licence to edit during a conflicting checkout**; it is the implementation brief.
All pixel values are for **1080×1920**. Easing: factory `ease` = smootherstep (`u³(u(6u−15)+10)`), `ease_out` = `1-(1-u)³`, `spring` = 0→1.10→1.0 (already in `modules/core.py`).

Sources
- **REF4** full 73 s (`REF4_BREAKDOWN.md`) — Coggnize `OwwIxhPXheI`. Published `refs_metrics.json` `coggnize_japan1945` numbers cover only the first 27.1 s and were not recomputed.
- **Master sheets / docs:** `GGT_PIPELINE_MASTER_SHEET.jpg`, `NEXT3_V12_MASTER_SHEET.jpg`, `NEXT3_V13_8_MASTER_SHEET.jpg`, `BATCH5_V13_MASTER_SHEET.jpg`, `GGT_MASTER_50VID_BIBLE.md`, `GGT_MASTER_ANALYSIS_AND_EXPANSION_PIPELINE.md`, `MOTION.md`, `COMPARE.md`, `GGT_UNIFIED_SPEC.md`, `LAYOUT.md`, `TYPES.md`.
- **Factory now:** Camera/`plan_glides` (GLIDE ≥ 0.55 s, pan ≤ 0.35 H/s, zoom ≤ 40 %/s, HOLD_DRIFT pan 0.021 H/s + rot 0.082 °/s, CAM_REACT 0.35 s), Network, Flow (sea-route + volume + one ship + year keys), Heatmap (land-clipped), Timeline (year pill ≈ 9 % H + cam_reacts), Label (≤ 3 words, 1 figure, ≤ 3 labels, safe clamp), Story (`hook→build→twist→close`, currently emits Timeline + one Flow), Boundary via existing `CountryFill` / `FlagFill` / `OutlineDraw` / `FillWipe` (not a new factory file).

Status tags: **NEW** = not in factory modules today. **EXTEND** = a stub or cousin exists but misses the ref behaviour. **EXISTS** = already specified in `FACTORY.md` / `QC_RULES.md` — keep, do not regress. **TEMPLATE-ONLY** = already in `ggt_template/anim.py` (see `REF_GAPS.md`) but **not** wired into factory modules — port the behaviour, do not reinvent the drawing.

Do **not** harvest (USER / licence / factory caps win):
- Esri tiles (ref4 attribution). Stay on EOX S2-2016 / Blue Marble / Natural Earth.
- Raising `ZOOM_CAP` above 40 %/s or `PAN_CAP` above 0.35 H/s (`CAM_SMOOTH`). Copy dive *shape*, stretch duration.
- Hold-zoom > 1.22 (lesson ah / `HOLD_ZOOM`).
- Tilted country ribbons / along-the-line slanted labels (USER `ROT`, t881u) even though GGT sheets use 4–6° ribbons.
- Leader lines / anchor dots (t892u).
- Coggnize watermark, whip-blur (none on ref4), 3D people counts (counts stay flat silhouettes).

---

## Top 20 (priority order)

### 1. CAM_TILT_ROLL — Camera / Director  ·  NEW (hold rot is EXISTS-but-too-weak)
**Why:** The single most copied camera trait on ref4. Hook segment 0.17–7.83 s rolls at median **+4.09 °/s**; the city segment 8.50–14.33 s rolls at **−6.94 °/s**; the 40–46 s explanation hold still rolls at **≈ −1.8 °/s**. Factory `HOLD_ROT_DEG_S = 0.082` is ~20× quieter (legal band 0.05–0.80). Glides have no roll parameter at all.
**Do:**
- Glide roll: signed `roll_deg_s` of **2.5–8.0 °/s**, opposite sign on the next glide, returning to ~0 on land (ease). Peak `|roll|` during a glide ≤ 12 °/s.
- Hold roll: raise `HOLD_ROT_DEG_S` to **0.45–0.70 °/s** (still inside 0.05–0.80). Do not add hold zoom.
- `CamTilt` already exists in the template as a mid-glide lateral nudge — factory Director should expose `roll` on every `plan_glides` key.
**QC (`CAM_ROLL`, blocking):** every glide ≥ 0.55 s reports `|rot|_median ≥ 1.5 °/s` unless the beat sets `roll=0` (wide multi-hub frames that would clip — `WIDE_CLIP` wins). Holds report `|rot|` in 0.05–0.80 °/s and `HOLD_ZOOM` unchanged (ratio ≤ 1.22, target ≤ 1.06).

### 2. DIVE_THROUGH — Camera + Story  ·  EXTEND (`DiveZoom` is TEMPLATE-ONLY)
**Why:** Ref4 7.90–8.28 s is the only hard cut, and it is a world/region → Nagasaki *street* satellite. Published transitions: `dive_zoom_through=1`, `hard_cut=2`, `whip_blur=0`. Master-sheet H3 (“crash zoom into a site”) and Dimension A city close-ups (`w_km = 5.5–12.5`) are the same move.
**Do:** Story may mark a beat `dive_through: true` with a city-scale `hd`. `plan_glides` then emits one legal glide (duration from `log(scale_ratio) / (ZOOM_CAP / EASE_PEAK)` so the ease peak stays ≤ 40 %/s). Prefer this over `Flash` / hard cut. After landing, hold ≥ 0.50 s (`settle`) before the next graphic.
**Params:** destination framing fills 60–80 % W with the target; glide ≥ 0.75 s when the scale jump is > 4× (target band 0.75–1.85 s).
**QC (`DIVE_THROUGH`):** if a beat sets `dive_through`, there is exactly one glide into that focus, duration ≥ 0.55 s, peak log-zoom ≤ 40 %/s, and no `Flash`/`hard_cut` within 0.4 s of it. Story `close` pull-outs are the inverse (see #18).

### 3. MUTE_OUTSIDE — Boundary / Heatmap  ·  NEW (engine `river_reveal` is a cousin, not factory)
**Why:** Ref4 2.2–5.1 s turns the surrounding land nearly grey/B&W while Hiroshima and Nagasaki stay saturated. LAYOUT.md river treatment is the same idea (outside desat 55 %, dim 0.86; subject ×1.25). NEXT3 Tibet / forbidden-zone sheets mute the continent so the red hatch reads.
**Do:** `mute_outside(subject_rings, desat=0.55, dim=0.86)` on Boundary (and as a Heatmap backdrop). Subject keeps colour and a 3–5 px light outline. Animate with the dive (cross-fade 0.4–0.6 s), do not slam on.
**QC (`MUTE_OUTSIDE`):** on an emphasis beat, mean saturation of pixels *outside* the subject mask ≤ 0.50 × mean saturation *inside* it, sampled at mid-beat. Subject outline stroke 3–5 px.

### 4. TARGET_RINGS — Heatmap  ·  NEW
**Why:** Ref4 8.0–11.0 s: 2–3 concentric amber rings on Nagasaki ground zero; the date grows out of them. Bible Part 3 lists the same “concentric expanding shockwave rings” (`6dKcLN5i0O0` @ 28 s, 20→140 px, 2.5 px stroke) and the “tactical target reticle” (160–240 px, 4 px, 45° lock).
**Do:** `Heatmap.TargetRings(lon, lat, n=3, outer_px=280, stroke=5, col=AMBER, spin_deg_s=20, expand=(20, 160))`. Rings are geo-anchored and live ≥ 1.2 s. Optional reticle ticks; no messy red blobs.
**QC (`TARGET_RINGS`):** rings are circular within 8 % (not ellipses from a bad projection), outer diameter 240–320 px at the landing scale, stroke 4–6 px, visible ≥ `DWELL_MIN` (1.2 s), and a label/date that belongs to them starts 0.25–0.45 s *after* the rings (post-land chain, #7).

### 5. FACTION_TINT — Boundary  ·  EXTEND (`TerritoryTint` / `FillWipe` are TEMPLATE-ONLY)
**Why:** Ref4’s whole second half is a two-colour war map: crimson Japan/empire vs yellow-olive USSR, satellite grain still visible, 3–5 px white outline. Red share 9.5 % of frame at 28 s; yellow share 38–41 %. Master sheets use the same language (orange Spain, red UK, yellow Oklahoma, cyan California).
**Do:** `Boundary.FactionTint(rings, faction, alpha=0.70)` with a small named palette (`japan/red=(200,30,30)`, `ussr/yellow=(196,186,70)`, `usa/blue` used on medallions not land). Alpha 0.55–0.85 so terrain remains readable. Outline 3–5 px light. Do not paint the ocean (`HEATMAP_SEA` / land clip).
**QC (`FACTION_TINT`):** fill is clipped to the polygon (IoU with the mask ≥ 0.90); mean ocean alpha ≤ 0.05; outline present; interior variance (texture) > a flat-vector fill (reject a single-colour blob with zero satellite grain).

### 6. FRONT_STEAMROLL — Boundary + Network  ·  NEW (`FrontLine` is TEMPLATE-ONLY)
**Why:** Ref4 28–37 s is the best unused graphic in the film (it sits after the 27 s remux). Two opposing marker rows (attacker discs vs defender discs) sit on the border; the attacker’s tint then advances and the defender row compresses (“steamroll through their forces in days”). TYPES.md `borders` already describes “FillWipe toward the taker + InvasionArrow” — factory never shipped it.
**Do:**
- `FrontLine(path, attackers=[…], defenders=[…], marker_d=56–72 px, spacing=70–90 px)`.
- `Steamroll(t0, t1, advance=0.0→1.0)` moves the contact polyline along the path over **≥ 2.0 s** and wipes the attacker tint behind it (`ease`).
- Director may follow the leading contact point (`follow_heads`, k=0.45–0.65) — this is the S11 dive.
**QC (`FRONT_STEAMROLL`):** over any steamroll span ≥ 2 s, (a) attacker fill area increases by ≥ 15 % of the disputed polygon and (b) the contact polyline travels ≥ 15 % of path length. Marker rows stay on the polyline (median offset ≤ 24 px). Camera, if `follow=True`, moves within 0.35 s of the first advance (CAM_REACT).

### 7. POST_LAND_CHAIN — Story + Camera  ·  EXTEND (template `GraphicChain` + `settle=0.50`; factory Story dumps modules at beat start)
**Why:** Bible Part 5, identical across 57 GGT videos: `t_land → +0.10 s border → +0.25 s arrow+name → +0.60 s cutout`. Ref4 matches: rings land, date grows out of them ~0.5 s later (published `settle_delay_ms≈500`); Hirohito pops after the 16.3–17.8 s push, not during it; road signs appear after the 46.7 s dive settles. Unified spec C10: refs land entrances *after* the move settles (549–833 ms).
**Do:** `compile_story` schedules each beat’s modules as a chain relative to `t_land` (the glide’s end):
1. `+0.00–0.10 s` outline / faction tint
2. `+0.20–0.30 s` label or date
3. `+0.50–0.65 s` medallion / prop / stamp
Nothing in the chain may start more than 40 ms *before* `t_land`. `CAM_REACT` dives (#8) use the same settle before the hero graphic.
**QC (`POST_LAND`, blocking):** for every glide that lands on a named focus, the first *label or icon* tied to that focus has `t_start ∈ [t_land + 0.20, t_land + 0.80]`. A graphic that starts during the glide (`t < t_land − 0.05`) fails, except pre-draw outlines that the previous beat already started (ref4 26 s Manchuria dots).

### 8. CAM_REACT_DIVE — Camera  ·  EXTEND (today CAM_REACT is only pan 0.025 H + rot 0.40–0.45° over 0.30 s)
**Why:** Ref4 dives at the spoken noun, not just nudges: 16.33–17.83 s into “millions of soldiers” (z median +20); **46.67 s into “Emperor Hirohito”** (z=+249 sample); 56.67–57.67 s into “6 days / surrendered” (z=+109). Factory CAM_REACT on network cuts and year flips does not zoom, which is why the parent QC said “the camera doesn't react”.
**Do:** `cam_reacts` gain an optional `zoom_log` (target **8–16 %/s** over `dur=0.35–0.55 s`, still under `ZOOM_CAP`). Default stays a pan/rot nudge for small events (label pop). Big events (node cut, year flip, hero noun, steamroll start) request a dive. `plan_glides` must absorb the extra key without creating a glide < 0.55 s (stretch neighbours).
**QC (`CAM_REACT`):** existing rule *plus* — when a react sets `zoom_log`, peak zoom in `[t, t+0.55]` is ≥ 8 %/s and ≤ 40 %/s, and a new graphic for that event is *not* required to start until `t+0.20` (#7).

### 9. SEQUENTIAL_LIGHTUP — Flow + Boundary  ·  NEW
**Why:** Bible Rule M1 (`9Xvc6tkRSVc`, `r4BuA9MNq3E`): the route grows, and **the exact frame (±0.1 s) it crosses a state/country, that polygon lights** (40 % translucent fill + name). Camera follows the leading head at regional altitude, then pulls out only at the end. This is the #1 Flow upgrade for Global Flows / Hidden Networks / Global Chokepoints. Ref4’s steamroll is the war version of the same rule.
**Do:** `FlowRoutes` emits `head_ll(t)` and a list of crossed region ids. Boundary listens and `FactionTint`s each region at `t_cross ± 0.10 s`, alpha 0.40, 3.5–5 px rim, name centered (≤ 3 words). Camera `follow_heads` at `hd ≈ 900–1600 km` during the run, pull-out to the full path only on the last 1.0–1.5 s.
**QC (`SEQ_LIGHTUP`):** every region the route enters is unfilled before `t_cross − 0.15 s` and filled by `t_cross + 0.15 s`. `SEA_ROUTE` still holds (land_frac ≤ 0.15 on the path itself). WIDE_CLIP on the final pull-out.

### 10. NODE_WEIGHT + CUT_HOLD — Network  ·  EXTEND
**Why:** Parent QC scored Network 4/10: “thin cables, nodes hard to see, cut lasts 0.2 s, camera doesn't react.” Bible M2: hubs are **90–130 px glow rings**; links are crisp dashed lines (`dash 16 px, gap 10 px`, pulse); Orthogonal colour-coding (E–W then N–S) for grids. Ref4’s “cut” analogue is the prohibition stamp that *stays* for the whole 40–46 s hold, not a 0.2 s flicker. NEXT3 panel 12 (“4 Cables Cut”) keeps the severed cables on screen with a spark.
**Do:**
- Node disc diameter **90–130 px** at default landing scale (min 80 px), cyan or faction fill, 3 px rim, soft glow ≈ 1.4× D.
- Link stroke **6–10 px**, optional dash 16/10, travelling pulse `ph = (dt * 0.55) % 1`.
- `cut`: at `cut.t` the node pops out (0.25 s), incident links switch to **red dashed** and hold that state **≥ 1.2 s** (use `dwell_needed`). Fire a CAM_REACT_DIVE (#8).
- Optional two-phase draw for grids: group A (colour 1) then group B ≥ 0.80 s later (Bible M2).
**QC (`NODE_WEIGHT`, `CUT_HOLD`):** median on-screen node diameter ≥ 80 px at first full-opacity frame; a cut’s failed links stay red-dashed ≥ 1.2 s; `cam_reacts` contains `cut.t` and the camera moves within 0.35 s. Existing great-circle disclaimer stays (no TeleGeography).

### 11. CHOICE_FORK — Flow / Route  ·  EXTEND (alternate-route exists; not a first-class labelled fork)
**Why:** Ref4 50–54 s: a white arrow Japan → Truman/carrier (“surrender to America”) then a second white arrow Japan → Stalin (“or face Soviet occupation”). Visually identical to Suez vs Cape, which Flow already *can* draw as two sea-routes, but Story has no `fork` beat and the arrows are conceptual beziers, not TSS lanes.
**Do:** `FlowRoutes.fork(origin, branches=[{id, dest, style, label}])`. Each branch draws on in 0.45–0.70 s (`ease_out`), stroke 10–16 px (thicker = the “chosen” or higher-volume one), arrowhead visible. Conceptual forks may be quadratic beziers with `bulge ≥ 0.15` (ref4 yellow pincers at 42 s use stroke **18–28 px**). Sea forks still go through `searoute`.
**QC (`CHOICE_FORK`):** both branches visible together ≥ 1.2 s; each has a destination marker or medallion; labels ≤ 3 words; if `kind=sea`, `land_frac ≤ 0.15`. A single-branch “alternate” (Cape after Suez dies) still counts.

### 12. CURVED_THREAT — Flow / Route  ·  NEW (`CurvedArrow` is TEMPLATE-ONLY)
**Why:** Ref4 42–46 s: two thick yellow arrows from one origin (Stalin/USSR) down to Korea and Hokkaido — “occupy all of Japan” — drawn *during a camera hold*. Stroke ≈ 18–28 px, large heads, bulge clearly > 0.15. Distinct from sea-lanes (#11) because they are threat/invasion arrows (TYPES.md `InvasionArrow`).
**Do:** `CurvedArrow(a_ll, b_ll, bulge=0.22, stroke=22, col=GOLD, head=1.6*stroke, draw=0.55)`. Draw-on along the bezier; optional second arrow for a pincer sharing the origin. Living motion: a travelling pulse after draw-on (lesson al).
**QC (`CURVED_ARROW`):** bulge ≥ 0.15, stroke ≥ 14 px, head area ≥ 1.4× stroke², draw-on 0.40–0.70 s, dwell ≥ 1.2 s. Does not start before `t_land + 0.20` if the camera just arrived (#7).

### 13. COUNT_GRID — Heatmap / Story  ·  NEW (`CountGrid` is TEMPLATE-ONLY)
**Why:** Ref4 18–24 s: ~40 flat yellow soldier silhouettes in a regular grid over Japan = “millions of soldiers waiting.” Bible Part 4: repeating unit grids (`aPVyZlpE_Y0` “184 Earths”, `dIsxL4iI_1A` “9,500 pilings”) with a counter ticking at the top. Our house rule: counts stay **flat silhouettes**, never 3D people.
**Do:** `CountGrid(anchor, n, icon='person', col=GOLD, cell=48, gap=10, stagger=0.10)`. Pop row-by-row (or 6–8 at a time), 0.25–0.40 s spring each. Optional paired `CountUp` as the single allowed figure. `n ≥ 12` (ref4 kit used n≥6; aim higher so it reads as a *grid*).
**QC (`COUNT_GRID`):** n ≥ 12; cell 40–56 px; icons are flat silhouettes (fail if a library 3D person is used); row stagger 0.08–0.14 s; grid does not enter y > 1500 or x > 990 below y 880 (`SAFE_AREA` / `UI`).

### 14. PROHIBITION_STAMP — Label / Story  ·  NEW (`ProhibitionStamp` is TEMPLATE-ONLY)
**Why:** Ref4 40.3 s: a ~180 px red circle-slash over a handshake, meaning “Soviets wouldn't negotiate.” It *stays* for the whole hold. Bible Part 3: a row of 2–4 red prohibition badges (120–140 px) at 0.35 s intervals (Niʻihau “no phone / no roads”).
**Do:** `Stamp(icon, d=180, t, pop=0.40)` — red ring + diagonal slash + white inner icon. Spring 0→1.12→1.0 in 0.40 s. Optional `row=[…]` spaced 24 px apart, interval 0.35 s.
**QC (`STAMP`):** diameter 160–200 px (single) or 120–140 px (row of 2–4); pop 0.35–0.45 s with overshoot 1.08–1.14; dwell ≥ 1.2 s; does not cover the caption band (bottom of stamp < caption_y − 77 px).

### 15. DATE_FLIP — Timeline  ·  EXTEND
**Why:** Ref4 uses a full date title (`August 9, 1945` @ 8.4 / 28 s, then **`August 15, 1945` @ 58 s**), geo-near the subject, ~64–80 px. Factory Timeline is a four-digit year pill ≈ 9 % H at a default screen anchor `(W/2, 230)` — parent QC said the pill was half the ref size and that the Cape label clipped; `PILL_HEIGHT` and geo-anchor are already specified but the *flip* to a new date with other modules retargeting is the behaviour to harden. TYPES.md `YearTicker` for `borders` is the same clock.
**Do:**
- Accept `year` **or** `date` (`"1945-08-09"` → title `August 9, 1945`). Font ≥ 64 px (pill height still ≈ 0.09 H, min 0.07 H).
- Default anchor is geo (the beat focus) then safe-clamped; screen-top is allowed only as a fallback.
- On each key after the first: fire `cam_reacts` (already) **and** expose `timeline.active` so Flow / Boundary / Network retarget without restarting (`FLOW_REDRAW` already forbids a new drawer).
**QC (`DATE_FLIP`):** pill/title height ≥ 0.07 H and ≤ 0.11 H; on a year/date change, (a) camera moves within 0.35 s and (b) no second Timeline/Flow instance is spawned. Copy ≤ 4 tokens (`August 15, 1945` is 3 + a figure; the figure is the one allowed number).

### 16. MEDALLION_PAIR — Story / Label  ·  NEW (`FactionMedallion` is TEMPLATE-ONLY)
**Why:** Ref4 20 s (Hirohito red + Truman blue + handshake) and 32–54 s (Stalin yellow + Hirohito red) are the people grammar from LAYOUT.md / TYPES.md `people`. Factory playlists will need the same badge language for “who holds this node” (Hidden Networks) and “who faces whom” (World on Edge). Measured: dual D ≈ 0.18–0.22 W; hero D ≈ 0.28–0.36 W; thin ring; greyscale bust; faction disc; charcoal name pill overlapping the lower rim by ~35 %; ≤ 2 on screen; each over its own side; gap ≫ 120 px (target 240 px).
**Do:** `Story.Medallion(person, faction, shape='octagon', d, ll)` wrapping the template helper. Pop 0.40 s spring. Living bob 6 px / ±2° (lesson al). No thick red glow (t944u: thin neutral grey ring).
**QC (`MEDALLION`):** D in 0.14–0.26 W (dual) or 0.28–0.40 W (hero, at most one); ≤ 2 on screen; edge-to-edge gap ≥ 120 px; each centre projects inside or adjacent to its own polygon; name pill overlaps the lower rim; `SIZE` / `SPACING` / `EDGE` apply. (Person() stays circle by default — octagon is explicit, per `REF_GAPS`.)

### 17. KINETIC_SENTENCE — Label / Story  ·  NEW (`KineticTrail` is TEMPLATE-ONLY)
**Why:** Ref4 uses a yellow glowing arc sentence three times: hook (6 s), twist (24–26 s), closer (72 s). This is chrome, not a map label — exempt from the 3-word label cap, but bound by Story’s 8-word line cap and by `CAPGAP`.
**Do:** `KineticTrail(text, anchor, t0, t1, fs=40, col=GOLD, arc=0.12, trail=0.35)`. Draw-on left-to-right in 0.45–0.70 s with a short motion-blur trail. Place in the mid-frame cluster (not in the karaoke band). One at a time.
**QC (`KINETIC`):** 3–8 words; font ≥ 36 px; bottom of the trail < caption_y − 77 px (`CAPGAP`); only one instance on screen; dwell ≥ 1.2 s after draw-on completes. Does not count toward the 3 map-label clutter cap (it *does* count as CHROME if it lasts past 2.5 s on the hook — allowed on twist/close).

### 18. CLOSE_PULLOUT — Story + Camera  ·  EXTEND
**Why:** Ref4 70.50–73.00 s pulls out to a continental frame (Asia + Australia) with the kinetic closer “History is never what they taught you,” and ends **0.60 s** after the last word starts (COMPARE: refs end 0.9–1.2 s after the last-word onset; our default tail is already 0.6 s). Dimension A: after a route, zoom out to the full continent only at the end (`9Xvc6tkRSVc` @ 35 s, `r4BuA9MNq3E` @ 57 s).
**Do:** The `close` beat’s focus `hd` must be ≥ 1.8× the previous beat’s `hd` (a real pull-out). Glide ≥ 0.75 s. Optional `KineticTrail`. Tail after last word = 0.50–0.70 s. No new medallion pops in the last 0.8 s.
**QC (`CLOSE_PULLOUT`):** last non-hold segment has negative zoom (pull-out), duration ≥ 0.75 s, and `total − t_last_word ∈ [0.45, 0.90]`.

### 19. CHOKE_CALIPER — Flow  ·  NEW
**Why:** NEXT3_V12 / V13_8 and BATCH5 sheets are built on pinch brackets + a big distance (`14 KM GAP`, `29 km` Bab el-Mandeb, `3.8 KM ICE GAP`, `900 m DEEP ABYSS`). Lesson an: never a stiff box across a strait; use coastal pinch brackets and a laser caliper. Parent QC on Flow: paths crossing Oman inland + clipped number labels — calipers would also force the camera to frame the narrows correctly (`WIDE_CLIP`).
**Do:** `Caliper(a_ll, b_ll, text, fs=48, col=WHITE)` — two end ticks on opposite shores, a 4 px measuring line, and the number **≥ 42 px** sitting 16–20 px off the line (rotation = 0, USER `ROT`). Used on highlighted chokepoints (`hormuz`, `suez`, `mandeb`, `panama`).
**QC (`CALIPER`):** number font ≥ 42 px; both endpoints land on opposite coasts (not in open ocean and not inland > 12 px); text fully inside the safe area (no clip — this is the parent “Cape label is cut off” fail); dwell ≥ 1.2 s; at most one big number (`NUMBERS`).

### 20. LIBRARY_PROP — Flow / Story  ·  EXTEND (Flow already rides one cargo ship; generalise)
**Why:** Ref4 16–26 s parks a coloured 3D US carrier (≈ 18–22 % W) with a flag in the Pacific — a library model, natural colour, soft shadow, not a white silhouette. User t947–t949: use the in-house library, keep natural colour, add 3D shading. `ICON_MOTION_MEANING` already exists as a QC rule for the highlighted flow route.
**Do:** `library_sprite(keyword, w, yaw, with_shadow=True)` from the template, callable from Flow (any highlighted route) *and* from Story (a parked prop at a geo anchor: carrier, cable-ship, tanker, crane). Size tokens S/M/L = **11 / 15 / 19 % W** (LAYOUT); ref4’s carrier is slightly above L, so allow up to 22 % W for a single hero prop. Bob 6 px. Counts/planes/people stay flat.
**QC (`ICON_MOTION_MEANING` + `SIZE`):** highlighted Flow route has a moving library prop; parked Story props use a keyword present in `assets/models3d` `MANIFEST.json`; width 0.11–0.22 W; natural colour (mean saturation > 0.08 — reject all-white); shadow present; no 3D person/plane as a *count*.

---

## Also harvest, lower priority (not in the top 20)

| # | Technique | Module | Note |
|---|---|---|---|
| A | Orthogonal network layers (E–W colour 1, then N–S colour 2, then badges) | Network | Bible M2; implement after #10. |
| B | Shockwave / ExplosionGlow callback | Heatmap | TEMPLATE-ONLY; reuse the same geo points (ref4 62 s). |
| C | White / national FlagPin | Boundary / Story | TEMPLATE-ONLY; used at 16 s, 50 s, 58 s. |
| D | RoadSign GOOD/BAD | Story | TEMPLATE-ONLY; hero beat at 48 s. |
| E | Detached floating polygon drop (true-size overlay) | Boundary / size type | Bible M3 / TYPES.md `Shape(drop)`; later playlist work. |
| F | Cross-section insert card (Eiffel / Burj vs depth) | Story | COMPARE.md item 6, left open; new element. |
| G | Stacked glass stat pills (3 extras, left margin) | Label | Bible Part 4; only if they still pass `CLUTTER` / `NUMBERS`. |
| H | Diagonal red hatch forbidden zone | Boundary | Bible H3; World on Edge / Earth's Glitches. |
| I | Living motion (bob, pulse, ring spin) on every factory drawable | all | Lesson al / `LIVING`; factory draw paths should call `live_float` / pulse. |
| J | Caption y ≈ 1288 (67 % H), size 72–88 px | Label / engine | Ref4 median; our `CAP_Y=1400` / 56 px is lower and smaller. Not a factory-module change unless Story owns captions. |

---

## Already in factory — do not rebuild, do not regress

| Technique | Where | Keep |
|---|---|---|
| GLIDE ≥ 0.55 s, target 0.75–1.85 s | `plan_glides` / `GLIDE` | EXISTS |
| CAM_SMOOTH pan ≤ 0.35 H/s, zoom ≤ 40 %/s, accel ≤ 1.2 H/s² | `core.py` | EXISTS — do not raise for ref4 peaks |
| HOLD_DRIFT pan 0.021 H/s, no hold zoom | `HOLD_DRIFT` / `HOLD_ZOOM` | EXISTS — only raise *rotation* (#1) |
| CAM_REACT within 0.35 s on cut / year flip | Network, Timeline | EXISTS — extend to a dive (#8) |
| Sea-routed Flow, `land_frac` ≤ 0.15 | `searoute` / `SEA_ROUTE` | EXISTS |
| One persistent Flow, year/highlight keys | `FLOW_REDRAW` | EXISTS |
| Heatmap clipped to land | `HEATMAP_SEA` | EXISTS |
| Timeline `cam_reacts` + `timeline.active` | Timeline | EXISTS — extend date string / size (#15) |
| Label WORDS ≤ 3, 1 figure, ≤ 3 labels, safe clamp, no leaders | `modules.labels` | EXISTS |
| Story roles hook → build → twist → close | `compile_story` | EXISTS — must actually instantiate `beat['modules']` (`STORY_MODULES`) |
| Hook 1.7× fly-in sized so the ease peak stays in cap | Camera | EXISTS |

---

## Suggested implementation order for the other worker

1. Camera: #1 roll, #8 react-dive, #2 dive-through, #18 close pull-out (one `plan_glides` pass).
2. Story: #7 post-land chain (unlocks every graphic QC below).
3. Boundary: #3 mute, #5 faction tint, #6 steamroll.
4. Flow: #9 sequential light-up, #11 fork, #12 curved arrow, #19 caliper, #20 library prop.
5. Network: #10 node weight + cut hold.
6. Heatmap / Label / Timeline: #4 rings, #13 count-grid, #14 stamp, #15 date flip, #16 medallion, #17 kinetic.

Each item above already names its blocking QC rule. Add the new names to `QC_RULES.md` (factory section) when the code lands — do not silently skip a rule because a demo does not use that module.


---

## Identified ref sources (Stage A copy, 2026-11-10 KST)

Do not invent a hand-built parchment fill. The Brazil refs (`ggt_brazil_cape_t25/t30`) use an **existing raster** plus a colour grade and a drifting cloud overlay.

### Brazil parchment basemap
- **Source:** Natural Earth II with Shaded Relief and Water (Tom Patterson / NACIS), public domain.
- **File:** `NE2_LR_LC_SR_W.tif` (16 200 × 8 100, from https://naciscdn.org/naturalearth/10m/raster/NE2_LR_LC_SR_W.zip). We also keep the high-res `_DR` sibling already at `/workspace/research/basemap/NE2_HR_LC_SR_W_DR.tif`.
- **Why this one (not Blue Marble, not a flat vector fill):**
  - Painted idealized land-cover + shaded relief, not photographic satellite grain.
  - Flat painted ocean (no bathymetry) matching the teal sea.
  - After a saturation crush and a mix toward measured land RGB ≈ (157, 149, 115) and sea RGB ≈ (93, 125, 127), a clear-region SSIM vs the ref beat Blue Marble and sat near Gray Earth (Gray Earth failed the land/sea split because it is greyscale).
  - Edge-IoU of NE2/NE1 coasts beat Blue Marble and Gray Earth at the same camera (0.241 vs 0.216 / 0.134).
  - The `_DR` (drainages) variant draws a river network (Mississippi, Ganges…) that the Brazil frames do not show, so the **no-drainage** `NE2_*_LC_SR_W` variant is the working copy.
- **Confidence:** medium-high (~0.8). Same family as NE1 (Patterson) but NE1 keeps more satellite mottling; the refs look like idealized NE2 land-cover after a parchment grade. Not Stamen Watercolor/Toner (no blotchy wash, not monochrome). Not Esri/Google tiles (no street grain, illustrated coasts).
- **How we use it:** `BasemapStyle('parchment', ...)` (the `ParchmentBasemap` wrapper still works) crops an NE2 mercator (same camera as the factory) and grades it; it does not stamp ref pixels. Parchment is a selectable preset for history / exploration beats — not the factory default.

### Basemap style presets (situational; default is satellite)

`extras.BasemapStyle(style, a, b, host=..., **kw)` is the module API. Styles:

| Style | Look | Default for playlist / story type |
|---|---|---|
| `parchment` | NE2 no-drainage + warm tan/teal grade | history; exploration routes; age of discovery; old empires |
| `satellite` | factory mercator raster (satellite / Blue Marble grain); no parchment replacement | modern infrastructure; military; terrain |
| `clean_vector` | flat Natural Earth land/ocean vector fill | borders; (clean data maps) |
| `mute` | darkened, desaturated raster so overlays read clearly | data; people |

`CloudVignette` and `ColorGrade` stay independent toggles — they are not baked into the basemap preset. An episode picks a style per story beat (`default_basemap_for(story_type)` in `modules/basemap_style.py` holds the aliases). If a beat does not name a style, the factory default is **`satellite`**, not parchment.

Story-type aliases: `history` / `exploration` / `age_of_discovery` / `old_empires` → parchment; `infrastructure` / `military` / `terrain` → satellite; `borders` → clean_vector; `data` / `people` → mute.


### Caption typeface
- **Source:** Roboto Medium (weight 500), SIL OFL, file `Roboto-VariableFont_wdth,wght.ttf`.
- **Method:** crop the ref caption, threshold the bright ink, render the same string in 18 installed geometric sans at weights 400–700, score normalized cross-correlation of the glyph mask.
- **Scores:** t=30 “it wasn’t Asia” Roboto 500 NCC **0.828** (next: Roboto 600 0.807, Manrope 700 0.773). t=25 is noisier (cloud behind the letters) but Roboto/Outfit/Figtree cluster at the top; Roboto 500 is the shared winner.
- **Confidence:** high on t=30, medium on t=25. Montserrat (the previous copy font) did not make the top 12.

### Satellite / street refs (camera t=9.2, label, heatmap close-ups)
- Refs carry Esri attribution. Esri tiles remain forbidden.
- Closest licence-OK stack (to apply next): OpenStreetMap building/street/water polygons (ODbL, attribution required) over EOX Sentinel-2 cloudless 2016 (CC BY 4.0) or NAIP (US public domain) where coverage exists. Not yet scored.

---

## Projection test (Stage A copy, 2026-11-10 KST)

The 6 px coastline edge-IoU gate never cleared ~0.31 on web mercator, even at
land-IoU ≈ 0.73 (systematic 10–30 px red/cyan rims). The hypothesis was a
missing 3D-globe / satellite projection (GeoGlobe-style: Google Earth Studio,
Mapbox globe, Cesium, Blender sphere). We solved centre lon/lat, scale
(altitude / FOV proxy), heading, and (for tpers) tilt/azimuth against a
coast-chamfer objective, sampling NE2 (no-drainage) on a sphere.

Formulas: Snyder §23 / PROJ `PJ_nsper.c` (sphere, R = 6371 km), implemented
in `modules/globe_proj.py` (`ortho`, vertical near-side perspective `nsper`,
tilted perspective `tpers`). `pyproj` is not installed in this environment.

### Best 6 px edge-IoU per projection (full-res equivalent via 0.32 scale search + Nelder-Mead)

| frame | projection | edge-IoU @ 6 px | land-IoU | mean chamfer | notes |
|---|---|---:|---:|---:|---|
| t=25 (Old World) | orthographic | 0.196 | 0.521 | 16.72 px | lon 97.6, lat 36.5, scale 654 |
| t=25 | nsper | 0.207 | 0.524 | 16.31 px | h ≈ 50 000 km (near-ortho); lon 97.3, lat 36.6 |
| t=25 | tpers | 0.207 | 0.524 | 16.30 px | tilt collapsed to 0; same as high-h nsper |
| t=25 | web mercator | 0.301 | 0.733 | 9.18 px (true coasts) | (84.0, 36.2, 367) — still the best projector |
| t=30 (Americas) | orthographic | 0.178 | 0.215 | 21.74 px | unconstrained search drifted to lat 56 (too much Arctic) |
| t=30 | nsper | 0.191 | 0.193 | 21.60 px | h ≈ 28 500 km; tilt 0 |
| t=30 | tpers | 0.191 | 0.193 | 21.58 px | tilt collapsed to 0 |
| t=30 | regional ortho (Gulf-centred, scale 620–1550) | — | 0.266 | 21.80 px | (-102, 33, scale 840); worse than mercator |
| t=30 | regional nsper (h 3 500–20 000 km) | — | 0.363 | 25.26 px | no better than high-altitude / mercator |
| t=30 | web mercator | ~0.18 | 0.570 | 16.57 px (true coasts) | landmark lock (-97, 24, 175): Florida at y≈947 (bottom of land), Alaska on left edge, Greenland off (less Arctic) |

nsper/tpers never preferred a low-altitude satellite view: the optimiser
raised `h` until the camera was indistinguishable from orthographic, and
tpers tilt always collapsed to 0. The fitted globe cameras show a *whole
Earth disc* in the 1080×1920 frame (Africa compressed toward the limb,
Australia visible). The refs do not: Iberia-to-Japan plus the Cape sit at
comparable visual scale with no limb fade, which is a flat (web-mercator)
continental crop.

**Decision:** no globe camera is adopted. Every projection topped out well
under 0.40 edge-IoU (globe ≤ 0.207, mercator ≤ 0.31). Per the stated rule
we replace the 6 px edge-IoU ≥ 0.70 gate with a **robust coastline
chamfer**: median ≤ max(8.64 px, NE-structural-floor median) AND
p90 ≤ max(24 px, NE-structural-floor p90 + 6).
Mean chamfer is still reported (it is pulled by a long tail of islands,
lake shores and leftover overlay ink) but is no longer the gate.
The floor is the chamfer of the style-smoothed NE land mask vs the
classified ref at the locked camera. Median gets no extra slack (a copy
that beats the floor cannot fail for structure the land source itself
cannot match); p90 is allowed 6 px of paint/cloud nibble.
A rigid similarity-only refinement using a coast-edge distance-transform
objective (not land-IoU) is allowed; non-rigid warps are not.

True coasts = 1 px land/sea edges inside a 16 px erosion of the clear
(non-cloud) region, so the cloud-hole boundary is not counted as shoreline.
Overlay ink (orange dashes, green dots) is stripped before the edge is
taken, but the detector must be *hue*-orange (`sat > 0.38`, `r > g + 20`,
`r > b + 40`) rather than merely `sat > 0.32` and `r > 140`: the looser
cut also matched our compensated parchment (sat ~0.32–0.36, r−g ~12) and
erased most copy land, leaving thin inland ribbons that do not measure
the continent outline the gate is about.
Edge-IoU @ 6 px remains in the overlay report as a diagnostic. The worst
offset is circled in yellow on `QA/*_copy_overlay.jpg` (copy + abs-diff
thumbs) and on `QA/*_chamfer_offset.jpg`.

No non-rigid coast warp is applied.

### Cloud plate (find their source)

Procedural billow read as smooth fog against the Brazil refs' crisp
cumulus. Stage A now builds the cloud plate from vendored photographs
(luminance → height, tinted to the measured ref slate palette, scaled so
puff width matches the ref, then cut by the clear-hole cover):

- `assets/clouds/noaa_cumulus_pd.jpg` — NOAA fly00224, US public domain
- `assets/clouds/airplane_cc0.jpg` — Evan-Amos, CC0 1.0
- `assets/clouds/pexels_aerial_164172.jpg` — Pexels License (Pixabay origin)
- `assets/clouds/drone_ocean_cc0.jpg` — Ben Duchac via Unsplash pre-2017 CC0
  (kept as a spare; land/ocean in frame so it is not the primary tile)

Licences and source URLs are recorded in `assets/clouds/LICENSES.md`.
Reference frames are never sampled.

### Adopted cameras (registration, not hand-search)

No globe camera is used. Flow cameras are a similarity transform (scale +
translation, rotation ≈ 0) that maps the ref clear-area tan/teal land mask
into an 8192-wide NE2 web-mercator world land mask, then converted to
`centre lon/lat + hd`.

- t=25 / t=4.0: `(81.592, 36.296, 358.87)` — land-IoU 0.709, mask chamfer 13.13 px, edge-IoU 0.304.
- t=30 / t=6.8: `(-93.376, 19.680, 177.15)` — land-IoU 0.629, mask chamfer 17.53 px, edge-IoU 0.220. Florida tip projects to ≈ (677, 900).

ECC `MOTION_AFFINE` was also solved. The x/y scale ratio is **0.997–1.001**
(no 9:16 stretch of the map). Affine’s extra freedom on t=30 was a ≈ −10°
rotation plus shear 0.17 that raised land-IoU (0.63 → 0.84) but did **not**
improve chamfer (17.5 → 17.6), so it is treated as overfitting and is not
applied. A global affine is allowed; a non-rigid warp is not. We keep the
similarity cameras.

Matched clear-land RGB (eroded intersection, not a global mean):
t=25 `(158.3, 149.1, 114.3)`, t=30 `(157.3, 147.7, 112.3)`.

### Land silhouette (style, not a warp)

The painted land/sea split now follows the NE 50m polygon mask (lakes
punched out), not NE2's photographic chroma coasts. A drawn coast
stroke (`coast_w=2`) classified as extra land and inflated p90 by
~25 px; it is off. Smoothness was searched against the classified ref:

- Gaussian blur + re-threshold, morphological close, and openclose all
  raised chamfer vs the raw 50m mask (they moved the main coast more
  than they removed wiggles).
- Signed inset (NE is slightly oversized vs the illustrated ref) was
  the chamfer minimum: **t=25 d = −1 px**, **t=30 d = −3 px**.
- Fill-holes made both frames much worse (Hudson Bay / lake mismatch).

Recorded on each rec as `coast_smooth_method=offset` and
`coast_smooth_px`. Floor after that style (mask vs ref): t=25 med 5.66
/ p90 21.12; t=30 med 9.50 / p90 33.62.

### Current Flow overlay (2026-11-10 14:55 KST)

| t | SSIM | MAE | med | p90 | p90 lim | floor p90 | capIoU | fog ref/copy | cloudSSIM | gate |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| 4.0 | 0.896 | 0.042 | 5.70 | 21.18 | 27.12 | 21.12 | 0.945 | 70.7% / 66.8% (−3.9 pp) | 0.959 | PASS |
| 6.8 | 0.867 | 0.052 | 9.04 | 32.14 | 39.62 | 33.62 | 0.938 | 58.2% / 54.1% (−4.1 pp) | 0.981 | PASS |

t=30 median (9.04) is above 8.64 but below the NE-floor median (9.50),
so it passes the floor-relative median rule. p90 on both frames is
inside max(24, floor+6). Clouds are larger, softer, lower-contrast
photo tiles with random rotation/offset; the hole-edge teal ring was
removed by a longer fade, a later opacity floor, and rim darkening.

