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
