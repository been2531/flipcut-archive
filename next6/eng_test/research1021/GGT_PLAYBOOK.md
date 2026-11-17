# GeoGlobeTales (GGT) playbook: repeated patterns across the top 15 shorts by views
Research only; never upload or reuse their footage, scripts or props. Data: `ggt_top/` (15 videos, 21M–61M views each, + 3 user refs).
Per video: `ref.mp4`, `ref.en.json3` (auto captions, word timing), `contact_0p5s.jpg`, `sheet_1s.jpg`. Stats: `ggt_top/stats.json`.
Timestamps are `video_id @ seconds`. Sizes are px at 1080w (measured at 360w ×3, ±15 %).

## A. Structure (measured)
| metric | value across 15 |
|---|---|
| length | 8/15 are **exactly 60.0–60.1 s**; the rest are 73–103 s |
| first spoken word | **0.00–0.20 s** in all 15 (no intro, no logo, no silence) |
| VO speed | **176–211 wpm**, median ~190 |
| VO ends before video end | 0.6–5.5 s (median 2.6 s): a short visual tail on the payoff frame |
| hard cuts (scene detector >0.3) | **0–6 per video** (median 2). Almost everything is a continuous camera move |
| loudness | −14.4 to −20.6 LUFS integrated (median ≈ −18.7) |

**R1. Hook = a question/claim on a map that is already moving, in the first 3 s.** Opening lines, all 15: "Did you know…" (ulmK, f3Dn), "Why do all the airplanes…" (yCNSI), "Why do 80 % of Americans…" (p5Df), "Have you ever wondered…" (XpYf, yMpl), "This man has been walking for 27 years…" (mtXDt), "This is Sweden and this is Finland" (o4-Z). The first visual is a wide satellite view that is already zooming toward the subject by 0.5–1 s (ulmK @0–2, yCNSI @0–2, p5Df @0–1, b-2l @0–2).
**R2. Show the "weird thing" on the map by ~2–3 s**, usually with a glowing highlight or a red X: ulmK @3–5 (red X over the gap), yCNSI @2 (red no-fly zone), f3Dn @2–3 ("NOT as simple as it looks" red glow), v-LJ @2 (glowing red line, "Wait").
**R3. Beats every ~2–4 s, with one new visual element per caption line**: a highlight, pin group, counter, prop or label. Never a static map for >2 s (all sheet_1s.jpg).
**R4. Middle = 3–5 reasons/steps, each with its own icon cluster** (ulmK: jungle, rain clouds, swamp, wildlife badges, no-government badge, gangs; yCNSI: altitude, weather, turbulence, no airports).
**R5. Ending = the single payoff fact on a held, slowly drifting frame. No CTA, no outro card, no "subscribe".** f3Dn @91–96 ("85 m" label on the shortest border), mtXDt @94–102 (globe with "25 countries · 47,000 km" counter), yCNSI @57–60 ("only five airports" pins). The VO stops 1–5 s before the end, so the tail loops cleanly into the first frame.

## B. Map and camera
**R6. One base map for the whole video.** Saturated physical satellite with deep-blue bathymetry seas (all 15). Detours are rare and topic-driven: a dark night map with plane dots (yCNSI @9–13), Google-Earth 3D oblique (yCNSI @18–40), parchment old map for history (T2mu, 9fDv), stock footage ≤3 s (ulmK @22–24).
**R7. Continuous camera**: zoom-throughs between beats, slow drift on holds, occasional rotation/tilt (f3Dn @28–40, oblique tilted map). Cuts happen only at topic changes (median 2 per video).
**R8. Focus = dim the rest.** The non-subject map is darkened 25–45 % (ulmK @17–18, T2mu @1–3, yCNSI @9–13).
**R9. Close-zoom cap ≈ 2.5–3 km frame width, held only with vector overlays** (T2mu @66–72). See ref_T2muEW1Jn3M/ZOOM.md.

## C. Highlights, lines and markers
**R10. Neon territory highlight**: a fill plus a thick glowing edge (green Darien ulmK @7–9 and mtXDt @24–37; red/orange Tibet yCNSI @2–8 and @43–56; blue ocean areas). Edge core ~4–6 px with a 25–40 px glow. Fill 50–85 % opacity.
**R11. Flat badge markers**: a white disc (~110–160 px) with a coloured glyph and a short pin tail, drop shadow, spring pop, staggered in clusters of 3–12 (ulmK @50–51, mtXDt @32–35, p5Df @52–59). A red "prohibited" circle-slash at 250–400 px for negations (ulmK @52–54, yCNSI @54–56, v-LJ @5).
**R12. Thick route lines**: yellow (mtXDt, Darien highway) or red neon, 10–14 px with glow, drawn progressively, with an avatar disc riding the head (mtXDt @13–90, ulmK @12–16, tnpj).
**R13. Measures**: a white double-arrow or dashed line with the distance label rotated along it ("120 km" ulmK @20–21, "80 km" mtXDt @55–56, "85 m" f3Dn @94).
**R14. Hero warning glyphs**: a giant glowing skull / alert ring / warning triangle at 400–600 px for a "danger" beat (ulmK @10–11, v-LJ @74–76, yCNSI @33–35).

## D. Props / icons
**R15. Two families only:**
  - (a) **realistic-stylised 3D renders**: plane (yCNSI @29–40, ~580 px), passport/visa (mtXDt @58–59, ~470 px), cage (mtXDt @37, ~290 px), concrete DMZ wall (b-2l @6, ~500 px), tree (v-LJ @74, ~300 px), clouds (ulmK @29–30). Soft top-left studio light, contact/drop shadow, **no outline**, slight saturation.
  - (b) **flat badges** (R11) and white line icons (cage bars, people rows p5Df @1–3).
  - Painted cartoon characters appear only in history/parchment segments (T2mu, 9fDv). Emoji faces are used as reaction stickers (ulmK @58–59, v-LJ @11).
**R16. Sizes at 1080w:** markers 110–160 px · standard props 250–350 px · hero props 450–600 px · round flag badges 110–150 px · rectangular flags 150–240 px wide with a 3–4 px white border.
**R17. Pop-in = scale spring (overshoot ~1.15) over 0.25–0.35 s, often with a white flash/ring.** Exit = quick scale-down or fade over 0.2 s. Props bob or rotate slightly while held.

## E. Text
**R18. Captions**: small white sans (~32–38 px), 2–4 words per line, centred at y ≈ 0.70H, faint shadow, no box, synced to words. They're secondary; the map carries the story.
**R19. Map labels**: white bold sans 40–60 px with a soft dark shadow. Important names sit on **coloured pills** that match the territory colour ("Empire of Japan" b-2l @22, "33,000 ft" cyan pill yCNSI @34).
**R20. Big numbers**: heavy white sans, 120–200 px, with a shadow, slammed with scale overshoot ("1910" b-2l @14, "2 years" mtXDt @20–23). Counters tick up (v-LJ @68–70 ≈10,000→77,545; mtXDt @37–39 "0 days"→"16 days"; 9fDv @15–17 47→1,507).
**R21. Emphasis words** in red with a glow and stroke for the hook ("ENEMIES" b-2l @3, "NOT as simple as it looks" f3Dn @2).

## F. Transitions and FX
**R22. Transitions are camera moves** (zoom-through, whip-pan, tilt), sometimes a **colour flood** where a territory colour spreads across the map (b-2l @69–75, mB1U). There are almost no wipes or fades; dark fades only before a footage insert.
**R23. FX library in use**: pulse rings, laser line (b-2l @38–40), fire line (b-2l @43), cloud puffs (ulmK @29–30), cross-section cutaway (v-LJ @26–31 soil layers), percentage split bars with people icons (p5Df @1–3).

## G. Audio (partly measured)
**R24.** One continuous music bed under fast VO, mixed to ≈ −18.7 LUFS integrated (range −14.4 to −20.6). The VO is a single energetic narrator at about 190 wpm. A pop SFX on each element appearance is consistent with the visuals but **not measured here** (I didn't run an onset/SFX analysis).

## Gap list vs our template (CAPABILITIES.md) → what to build
| # | GGT rule | have? | build |
|---|---|---|---|
| 1 | R10 neon territory glow | partial (Terr fill) | `Terr(glow=…, edge_px, pulse)` |
| 2 | R11 badge markers + prohibited slash | no | `Badge(glyph, col)` vector + `NoSign` |
| 3 | R12 animated thick route + avatar head | no (DashMeasure only) | `Route(path, w, glow, head_icon)` |
| 4 | R1/R7 continuous zoom-through camera with ≤2 cuts | partly (KeyCam uses hard cuts by design) | KeyCam option `cut=False` between shots |
| 5 | R15a realistic 3D props | **now opt-in**: `icons_hf.enable()` → `Icon(...,"hf:siren")` | grow the PNG library per episode |
| 6 | pulse rings on flag badges | no | `FlagBadge(iso, pulse=True)` |
| 7 | R9 close zoom with vector street overlay | no (osm_render is the white map only) | OSM lines over darkened Sentinel-2 |
| 8 | 3D slab extrusion + hatch | no | `Terr(extrude=px, hatch=…)` |
| 9 | R20 counters | ✔ (YearText / counting number) | – |
| 10 | R18 captions | ✔ (`set_captions("ggt")`, but at 0.713H: OK) | size 32–38 px check |
| 11 | R5 no-CTA payoff ending with a 1–5 s visual tail | check our endings | end the VO 2–3 s before the cut |
| 12 | R23 laser/fire line, colour flood, cross-section | no | later |

## H. Motion (measured 2026-10-22, research1021/motion2)
Method: 30 fps frame grids (grid_*.jpg, 360 px wide; ±1 frame = ±0.033 s, sizes ±15 %) for icon entrances/exits; faster-whisper word times
(words_<vid>.json) for lead/lag; ORB similarity tracking at 30 fps (camprof.py → cam_<vid>.json, camstats.py → camstats.json, camplot_<vid>.png)
for camera speed/acceleration. Videos: ulmKClgP85g, yCNSI_EUDow, mtXDt-TJht4, v-LJaB8y438, p5DfhG_DKSk, b-2lOYwi9q8.

**Icon entrances** (time from first visible frame)
| kind | example | curve | duration | overshoot |
|---|---|---|---|---|
| badge pop | ulmK wildlife badges, gov badge cluster | scale from dot, ease-out | full size in 4–5 frames (0.13–0.17 s), settled ~0.28 s | small, ~1.05–1.12 |
| warning / prohibition pop | yCNSI warning triangle, NoSign | ease-out | full in ~0.10 s, settled ~0.30 s | 1.15–1.4 |
| hero slam | ulmK gov badge 51.4 s | enters >1.2 W, shrinks to ~345 px, ease-out | ~0.7 s | none (from big) |
| flash pop | ulmK skull | 1-frame white flash, appears at full size | 0.03 s | none |
| grow in place | ulmK 3D clouds 29 s | 0 → 1 scale, ease-out | ~0.5 s | none |
| slide along path | yCNSI plane | slides in along its route | ~0.5 s | none |
Staggered clusters: 0.10–0.20 s between badges (5 badges in ~0.65 s).

**Exits**: NoSign shrinks 1 → 0.5 then gone over ~0.4 s (ease-in); fly-to-camera = scale up + out over 0.3–0.5 s; labels shrink + fade ~0.37 s.
Nothing pops out in one frame except at a scene cut.

**Idle**: near zero. NoSign holds ~1.2 s with no visible bob/rotation; props ride the map (camera drift) instead of bobbing.

**Lead/lag** (pop time − key-word onset): skull +0.70 ("dangerous"), gov badge −1.0 ("government"), warning −0.15 ("dangerous"),
airports −0.07 ("airports"), clouds +0.25 ("climate"), wildlife badges −1.0 ("wildlife", landing on "terrain"). Median ≈ −0.1 s, range −1.0…+0.7.
→ our rule: entrance starts −0.35…+0.15 s around the key word (default −0.08 s), QC flags |Δ| > 0.3 s.

**Camera** (ORB, 30 fps)
| video | moving | longest still s | zoom p50 moving /s | zoom p95 /s | pan p50 W/s | zoom-seg dur med s | rise med | peak med /s | zoom acc p95 |
|---|---|---|---|---|---|---|---|---|---|
| ulmK | 0.918 | 0.93 | 0.382 | 2.357 | 0.054 | 2.37 | 0.43 | 1.4 | 6.2 |
| yCNSI | 0.813 | 1.63 | 0.148 | 1.023 | 0.077 | 1.4 | 0.37 | 0.44 | 3.0 |
| p5Df | 0.607 | 4.6 | 0.082 | 0.347 | — | 2.13 | — | — | 0.72 |
| mtXDt | 0.907 | 1.43 | 0.318 | 1.78 | 0.188 | 1.77 | — | — | 5.0 |
| v-LJ | 0.71 | 6.67 | — | — | — | 1.36 | — | — | 3.27 |
| b-2l | 0.694 | 2.57 | — | — | — | 1.77 | — | — | 2.13 |
Big zoom-throughs: 3–5 e-folds over 1.7–3.5 s, peak 3–6.4 /s. Peak velocity slightly before mid-move (rise 0.37–0.44).
Jerk spikes (>30 /s³) occur inside big moves in GGT too (ulmK 110 spike frames), so jerk is judged by discontinuities at move boundaries.
→ implemented in geo_template/ggt_motion.py (enter/exit envelopes, EaseCam with a 280·u³(1−u)⁴ velocity bump, peak at 0.43).

## I. Icon placement and count (measured 2026-10-22, motion2/place: 1 fps gridded sheets, ulmK + yCNSI, 60 s each)
"Icon" = 3D prop, badge, glyph, marker pin, NoSign/warning (not text labels, routes, regions).
| measure | ulmK | yCNSI | rule for our episodes |
|---|---|---|---|
| seconds with ≥ 1 icon | 25/60 = 42 % (52 % incl. people-dot swarm) | 38/60 = 63 % | 40–65 % (QC reports it) |
| icon events (new icon or staggered cluster) | 14 / 60 s = 2.3 per 10 s; per-10-s windows 1,3,1,1,3,5 | 13 / 60 s = 2.2 per 10 s | 0–5 per 10 s window |
| 3D props at once | max 1 (+ badges) | max 2 (two planes / plane + warning) | ≤ 2 (QC) |
| icons at once incl. markers | max 5 (4 badges + hero) | max 3 | ≤ 6 incl. a staggered cluster |
| per beat | 0–1 hero, or one cluster of 2–5 badges/markers | same | 1 hero, or 1 cluster per beat |
| hero centre | x 0.44–0.55, y 0.20–0.47 | x 0.45–0.55, y 0.20 (sky planes) / 0.45–0.50 (on territory) | prop centre x 0.2–0.8, y 0.15–0.55 (QC) |
| caption relation | no icon centre below 0.62 H; nothing in 0.66–0.74 band | same | icon/number bbox bottom ≤ 0.655 H while holding (QC) |
| hero size | 0.30–0.50 W (skull ~0.35 W, NoSign 354–372 px, gov 342–351 px, cloud ~0.45 W) | NoSign ~290 px (530 with glow) | props 220–360 px longest side, hero ≤ 600 |
| badge size | ~160 px wide (180 px with pin) | pins 0.03–0.06 W | 110–160 px |
| spacing | badges 0.1–0.2 W apart, never overlapping | pins 0.05–0.15 W | 0 icon-icon overlap (QC) |
| relation to map | heroes on the focus territory (0–0.15 H above its centroid); every badge/marker pinned on a real place | planes on their route; warning on territory centroid; pins on airports | heroes map-anchored on the focus with a fixed screen offset; badges pinned on real points; only the flag badge and count-ups screen-locked |
| safe margins | icons inside x 0.1–0.9 except while slamming in | same | qc_kit SAFE box, clip = error |
Heat map (centres, 10×10 cells): both videos concentrate in rows 0.2–0.6 H, columns 0.3–0.7 W; nothing in rows ≥ 0.65 H.

### H/I applied — Tokyo G-Cans t4 (2026-10-22)
Measured with the same camprof/camstats tool: moving 0.796, longest still 1.9 s, zoom p95 1.27/s, acc p95 7.0 (GGT top: 0.81–0.92, 0.93–1.63 s, 1.0–2.4, 3–6.2). Icons: d_on median −0.08 s, 12 groups (5/3/4/0 per 10 s), share 0.68, max 2 props. Enforced by country/tokyo-gcans/ggt/ggtqc.py (0 flags). Lesson: drifts below ~0.04 ln-scale/s or 0.015 W/s read as "still" in the GGT metric — keep end/hold drifts at ≥0.05/s.

## J. Corrections from the t4 user review (2026-10-22, measured; supersede R8/R18 numbers above)
**J1 Captions (R18 corrected).** Measured on 5 GGT top Shorts by fitting known caption lines to Roboto Medium widths (`research1021/captions/capmeas.py`, `xh.py`): font size ≈ **50 px @1080** (implied 50.7 / 52.0 / 49.7), cap-height ≈ 35.5 px = **1.85 % H**, x-height ≈ 26 px = **1.37 % H**, line centre **0.713 H**, colour off-white (~#ECECEC; glyph luma 204–214 at the 360 proxy vs pure-white 228), **no stroke**, shadow barely measurable (2–4 px ring 1.01–1.11× background → keep ≤0.30 α, blur 3). The earlier "32–38 px" was wrong (our t4 captions were 0.74× GGT). Template: `ggt_kit.CAP` default now size 50, yc 0.713, col (236,236,236).
**J2 Highlight edge / flag cut-out (R8 corrected).** From the user's GGT frame (Sweden/Finland flags, 1179 px wide, ×0.916 to 1080): white outline **~2.3 px**, peak 1.3× the cloth, **no outer glow**; soft **drop shadow below the piece** (0.62–0.75× ambient over ~20 px → offset ≈ (0, +8 px), blur ≈ 8, α ≈ 0.45); sides only 0.83× over 4–6 px; **no extruded slab**; map around the flags **not dimmed**. Cloth shading: white field luma p5/p50/p95 = 142/180/236 (≈ ±25 %), folds. Template: `ggt_kit2.GGT_CUTOUT` (thick 0, lift 0, edge 2.3, shadow (0,8,8,0.45), cloth shade 0.28) + `gt.Cutout(shadow=...)`; tint white to ~0.8 so the field sits ~180 not 230.
**J3 Area highlights (neon).** GGT green area (ulmK 8.0 s): translucent fill ≈ 0.42 of a bright tint (inside (62,148,67) vs land (47,70,50)), thin light outline, soft inner glow, **no surroundings dim** (land outside unchanged before/after). Neon thick glow + 25–45 % dim is NOT GGT. Template: `ggt_kit2.NeonTerr` default `style="ggt"` (GGT_AREA: fill 0.42, core 2.6, glow 10 @0.30, inner 34, dim 0); old look = `style="neon"`.
**J4 Opening.** Start on the whole country (all main islands inside safe margins) under the waving flag fill, then one continuous dive; end on the same wide frame (payoff pull-out = loop).
**J5 Map grade.** GGT map saturation 0.34–0.67 (median ≈0.47), value 0.38–0.68; our t4 close views were 0.19 (grey-brown). Aerial layers get `maps3/vivid.py` (chroma ×2.1, olive→green push, mild contrast) and the close-view dim drops to ≤0.12.
**J6 Camera still (GGT tool).** Drifts slower than ~0.04 ln-scale/s or 0.015 W/s read as still; keep measured longest still ≤1.6 s.
**J7 Icon share.** Keep seconds-with-icon in 0.42–0.63: drop props that do not add meaning (generic bunker, pins), end badges on their beat.
**J8 Icon choice.** Literal, instantly readable objects; one 3D family (Fluent 3D) + white-disc badges; no generic stand-ins (gears for pumps, random pins, temples for pillars). Prefer a GGT effect (area fill, count-up + dot grid, flag badge) over a weak icon; log gaps in the episode's MISSING_ICONS.md.

## K. Big place-name labels (user-approved exception to "captions only", 2026-10-22)
Measured on research1021/user_refs/ggt_sweden_finland_border.png (SWEDEN / FINLAND) and GGT top Shorts frames
(TIP_4hrzLTk 6.8-8.3 s "Country" + arrow, 2.5 s "UAE", 44.5 s "Abu Dhabi"; f3DnZlduEoE SPAIN / FRANCE / PORTUGAL; kBR3 "Diomede").
Template: `ggt_motion.CountryLabel(t0, t1, txt, pos, cap=, tilt=, arc=, arrow=dict(to=, off=, bend=, w=, head=), off=, word=, beat_end=)`.

| property | GGT measured | template default |
|---|---|---|
| font | heavy rounded sans, white, slightly hand-lettered; stroke ~0.23 cap; letter widths W 1.29 / E 0.73 / D 0.88 / N 0.87 cap | Fredoka 700 (W 1.31 / E 0.79 / D 0.88 / N 0.88) + per-letter jitter ±2°, ±2.5 % cap |
| case | countries ALL CAPS (SWEDEN, SPAIN); places / cities Mixed Case (Abu Dhabi, Diomede, Country) | JAPAN; Tokyo, Kasukabe |
| size | country cap height 3.4–3.7 %H (ref) up to 5.2 %H (TIP "Country"); place labels smaller | country 4.0 %H (77 px @1920); city 2.8 %H (54 px) |
| tilt / arc | SWEDEN −2.6°, FINLAND −16° following the coast; "Country" ~ −5° | −4…−7°; arc optional |
| shadow | soft dark, darker below: 0.69× background at 1–6 px, gone by ~20 px | offset (0,+6), blur σ 7, alpha 0.55 |
| arrow | white ~6 px @1080, round caps, gentle curve, ~8 %H (160 px), open chevron head; tail ~20 px below the label, tip at the country edge | w 6, head 24, bend 0.28, tail 20 px below label |
| placement | flag-filled country: label OUTSIDE over sea / neighbour + arrow; plain or tinted area: label INSIDE, no arrow | must stay inside SAFE (0.05–0.95 W, 0.065–0.80 H), clear of the Shorts right column (x > 0.86 W, 0.42–0.80 H) and the caption band (bottom ≤ 0.655 H) |
| entrance | letters pop left→right: 0 → ~1.15 → 1.0, ~0.05 s/letter stagger; 7 letters 6.80 → 7.17 s; arrow draws on with the first letters | letter pop 0.12 s up + 0.10 s settle, stagger 0.05 (country) / 0.025–0.03 (short city beats); arrow draw-on 0.35 s |
| exit | letters shrink to points left→right while the tracking opens ~30 %, 7.90 → 8.22 s (~0.32 s); arrow retracts | shrink 0.16 s/letter, stagger 0.035, tracking +30 %; arrow retract 0.25 s |
| hold | 1.2–4 s (labfind runs) | ≥ 0.6 s total on screen (ggtqc "flash") |
| when | country / place intro beats (first mention or the establishing country shot), not every shot; entrance ≈ word onset (0…+0.2 s) | word=(line, i) for spoken names (timing QC ±0.3 s); unspoken establishing labels carry no word |

QC: qc_kit treats CountryLabel as text (overlap vs captions / icons / lines, safe margins, clip), splits the arrow as a leader line,
and flags "ui" when a label enters the Shorts right column; ggtqc adds CountryLabel to the caption-band check and lists labels
(on / off / hold / cap %H / tilt / arrow). Loop rule: a label visible at t=0 must be in the identical state at TOT (enter it before the
end, keep it to TOT+1, and start the opening copy at t0 < 0).

## L. Icon vs graphic decision rules + hero focus (2026-10-22, from ggt_top sheets: tnpjwJ3hcfY jet stream, v-LJaB8y438 shelterbelt, yMplWGXdA3Q Gibraltar, ulmKClgP85g Darién; user review of NL t1)
What GGT does (observed):
- Flow or movement (the jet stream, a route, a highway, a tunnel) is drawn as a **glowing line or a band of white chevrons along the real path**. The label sits inside the band. Vehicles are tiny silhouettes or dots moving on that path, never a large 3D prop.
- Water, currents and dust are **area effects**: a tinted region spreading over the real geometry (the dust "black blizzard" mass grows across the map), plus swirling or streaming white streaks for currents. No wave emoji.
- Weather is shown either as a cloud deck over the region (realistic 3D clouds sitting on the map; dust as a textured mass) or as a full-screen overlay. A lightning icon never appears on its own.
- People: crowds are dense clusters of small avatars or dots placed on the map, and migrants are moving dots on the route. A lone "busts" icon is never used for a number of deaths; the number is big text.
- Numbers are big white text: "≈10,000", "-50%", "120 km" written along a measure arrow.
- 3D props are reserved for concrete, countable objects with no map feature (a skull for danger, a speedometer, a tractor, the ? symbols). Each prop goes centre-screen and sits for 1–3 s.
- White-disc badges mark many small POIs at once (barrier pins, causes: a chain of badges along a line).
- Concept stand-ins (an alert "!" ring, a no-sign) are pulsing red rings or discs over the area, not floating emoji.

Decision rules (enforced by preflight `semantics`):
- L1 **Banned generic icons**, allowed only with `allow='rule …'` in DECL: person/people/busts/silhouette, lightning, water_wave or wave, gear, pin/pushpin, generic building/house/office/factory/cityscape.
- L2 **Phenomena are graphics**. Water, flood, surge or tide gets a WaterSurge (tinted fill clipped to real water plus a moving front and flow streaks/chevrons). Storm or wind gets StormFX (cloud deck, rain, flash) or wind streaks. Movement or flow gets a GlowRoute or arrows along real geometry. A prop whose name or narrated word is a phenomenon fails unless one of these graphics is on screen within ±0.5 s.
- L3 Numbers are BigNum text. A place name is a label (K). A countable, literal object with no map feature is a prop (max 2). Many sites at once are badges (93–165 px). A named region is NeonTerr or a tint.
- L4 Every word-timed element declares `(match, kind ∈ prop|badge|graphic|label|number, why ≥ 8 chars[, allow])` in the episode `DECL` list.

Hero focus rules (observed: Darién region glow + label, spotlight dimming at 0:17–0:18, white ellipse around the Atlantic tracks, red pulsing rings, Gibraltar strait cyan trace):
- H1 Whenever the hero is narrated (the `HERO['words']` regex, from the hero word to the line end, coverage ≥ 50 %), the hero gets a HeroFocus. That means a thin white trace, about 2.6 px with a soft cyan glow, of the **real outline** (from imagery, OSM or measured geometry), drawn on over 0.6 s.
- H2 The first or naming beat and the action beat also get a pulsing ring (period 1.1 s, radius 1.05→1.5× the hero extent) and subtle surround darkening: a feathered radial hole, dim ≤ 0.32, **only during that beat**. All other beats keep dim 0.
- H3 The hero gets a callout label in Mixed Case with an arrow (CountryLabel) on its first close-up beat. That is one label, outside the trace, clear of the caption band and the UI column.
- H4 A moving hero is animated **itself**: the trace follows the moving geometry, and the swing leaves a faint ghost trail of 3 steps. The phenomenon interacts with it: the surge front stops at the closed walls and forms a foam line.
- H5 Exactly one focus target per beat (the `FOCUS` dict, one actor per line). A beat never has a hero ring and a prop competing; at most one prop sits beside a graphic.
- Thresholds: trace 2–3 px core plus 6–9 px glow; dim 0.25–0.32; at most 3 hero-dim beats per minute; ring alpha ≤ 0.8; the hero is at least 80 px across on screen, or the camera zooms until it is.
