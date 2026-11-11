# STRATEGIC BATTLEFIELD — episode concept (planning only)

Written 2026-11-11 21:40 KST. This is a plan. Nothing in this step is rendered and no module is edited.
Playlist promise: *How does terrain rewrite a war? Geography, movement and chokepoints that decide a fight before the first shot.*

- **Main ref:** `OwwIxhPXheI` (Coggnize, "Why Japan really surrendered", 73 s, 60 fps).
  Full breakdown: `research/ggt_refs/REF4_BREAKDOWN.md`.
- **Visual sheet:** `/workspace/review/battlefield_concept/sheet.jpg`. Ref frame on the left, our module or prop for the same shot on the right, and its state.
- **Red Sea pilot:** PAUSED. Owner verdict: graphics look cheap and the directing is wrong.
  Earlier uploaded builds (alaska, spain, egypt, undersea-cables) are only a **regression floor**. They are never the target.

---

## 1. Ref shot grammar (watched at 2 fps contact plus 6 fps frames, measured on 1080×1920 stills)

| # | t (s) | Shot | Camera | Entrance / cut | Graphic grammar |
|---|---|---|---|---|---|
| S01 | 0–2 | Hook dive onto Japan | Fast dive in, roll ~5°/s | Fill is **already lit** at t=0; no fade-in | Saturated crimson country fill with a painted texture, a 4–6 px white outline with soft glow, and a white 60 px label |
| S02 | 2–5 | Bomb sites | Slow push | Map **desaturates to grey** (mean S 0.03) and the subject outline glows white | Starburst marker, then a photoreal fire core inside a white smoke ring (~200 px diameter); city label 56 px |
| S03 | 5–8 | Kinetic sentence | Glide | Yellow arcing text draws on | Yellow (251,215,2) sentence on an arc, black shadow |
| S04 | 8–10 | **Hard cut** into a street satellite | Dive through, then cut | The one real hard cut | Yellow target rings; the date grows out of the rings (64–80 px) |
| S05 | 11–13 | Pull back to the fill | Violent pull-out | Cut on a word | The whole Kyushu fill pulses |
| S06 | 13–16 | Carrier | Pan | Prop slides in | **3D grey carrier** with a US flag, ~18–22 % of frame width, cast shadow |
| S07 | 16–23 | Army size | Hold, ~1.8°/s drift | Icons pop in row by row | Octagon **medallion** (greyscale bust, red disc, yellow name pill, ~220 px); yellow soldier **CountGrid** ~40 icons at 40–56 px |
| S08 | 20–23 | Handshake | Slide | Connector draws | Thick white connector between medallion and carrier |
| S09 | 27–31 | **Front line** | Follow pan | Discs pop one by one with SFX ticks | Two rows of emblem discs (~50 px): hammer-sickle vs Rising Sun. The front is an **inner glow edge** of the red fill. Date banner "August 9, 1945" at 80 px |
| S10 | 35–39 | **Steamroll** | Follow pan tracking the front | Wash advances | A yellow-olive wash eats the red fill; the label slides with the pan |
| S11 | 40–46 | Explanation hold (~6 s) | Near-static, slight roll | **Graphics stage one by one** | Medallion, then a red prohibition stamp (~200 px), then **thick yellow curved pincer arrows (measured 26–30 px stroke, ~10k px² each, dark drop shadow)**, then a blue glowing pistol icon |
| S12 | 47–49 | React-dive to the hero | Snap dive | Pop | Large medallion (~300 px), green GOOD/BAD road signs |
| S13 | 50–56 | Choice fork | Pan | White arrows draw | White fork arrows (~14 px) plus the carrier again |
| S14 | 57–59 | Date flip | Hold | Date flips Aug 9 → Aug 15 | Date sits on a white flag pin above the medallion |
| S15 | 60–62 | Blast callback | Push | Cut | Map desaturates, blasts return |
| S16 | 63–70 | Recap arrows | Drift | Arrow redraw | Yellow arc again |
| S17 | 71–73 | Closer | Big pull-out to Asia | Kinetic line | Yellow kinetic sentence, 0.6 s tail |

**Measured rhythm (refs_metrics):**
- 4.43 camera moves per 10 s; moving fraction 0.87.
- Median glide 1.67 s; settle 0.5 s.
- Roll 4–8°/s in glides, ~1.8°/s on holds.
- Captions at y≈1288, 72–88 px, Montserrat ExtraBold, white with a black soft shadow.

**Premium vs ours (measured this step):**

| Property | Ref | Ours (proof frames and the Red Sea 1536 build) |
|---|---|---|
| Hero arrow stroke | **26–30 px**, opaque saturated yellow, drop shadow | **10–14 px** (`QA/harvest_proof/extras_curvedarrow_ours.jpg`); arrow area ~1.6k px² vs ~10k px² |
| Lines / routes | Few, thick, glowing, meaningful | Many 6–12 px cyan cable lines over the whole map |
| Front markers | ~50 px emblem discs in two rows, popped with ticks | ~20 px dots (`boundary_ours_t6.8.jpg`) |
| Country fill | Opaque crimson with texture and inner edge glow | Flat 40–60 % alpha pink |
| Outside the subject | Desaturated / dark | Full-colour satellite competes with the subject |
| Frame saturation (mean HSV S) | **0.72–0.81** on fill shots | **0.43–0.58** |
| Props | 3D carrier (18–22 % W), medallions ~220–300 px, soldier grid 40–56 px icons | CountGrid icons ~18 px and faint; road sign ~70 px; no 3D props in renders |
| Explosion | Photoreal fire core plus smoke ring, sized to the event | Small flat red dot or a static sprite sitting while the caption says "cut" |
| Shot change | Pull-outs, dives, 1 real hard cut, graphics staged every 0.5–1 s | Static map with pills appearing; camera barely moves |

---

## 2. Three Strategic Battlefield topics

| # | Topic | One-line hook | Fact sources | Ref-grammar fit |
|---|---|---|---|---|
| **A (recommended)** | **Inchon 1950: the tide that turned the Korean War** | "Inchon's tide swings 32 feet, so the invasion that saved South Korea had only a few days a month to land." | NHHC *Assault from the Sea* / Operation Chromite (75,000 troops, 261 ships, 32-ft tidal range, 15 Sep 1950); US Army CMH Pub 19-6 *The Outbreak* and Pub 20-2 *South to the Naktong* (25 Jun invasion; Pusan Perimeter 4 Aug, ~100 mi × 50 mi, Naktong as a moat); CMH *The UN Offensive* brochure (Seoul retaken late Sep) | Very high: the red wash steamrolls the peninsula, front discs along the Naktong, a carrier fleet, pincer arrows, the date flip 15 → 28 Sep, and a hard-cut satellite dive on Wolmido. Korean audience. Real modern satellite still works (note the reclaimed coast) |
| B | Ardennes 1940: the forest France called impassable | "France built the most expensive wall in Europe, and Germany drove around it through a forest." | US Army CMH WWII campaign brochures; Britannica "Battle of France"; IWM (10 May attack, Sedan crossing 13 May, Channel reached at Abbeville 20 May) | High: a sickle-cut arrow, a front advancing to the coast, the Maginot line as a thick wall stroke |
| C | Thermopylae 480 BC: a pass one wagon wide | "Persia's army was stopped by a road one wagon wide, until a goat path went around it." | Herodotus *Histories* 7.176 and 7.213–218 (Loeb / Perseus); USGS / ancient coastline studies (the coast has moved km since) | Medium: needs an ancient-coastline basemap (MISSING) and the troop numbers are disputed |

**Recommendation: A, Inchon.** It has the best-sourced numbers (US government primary histories) and it matches the ref grammar shot for shot. Terrain is literally the plot: the mountains funnel the advance, the Naktong is a moat, and the tide sets the date. It reuses existing props (warship, carrier, soldier, tank).
Do the extra fact-check before scripting:
- the Seoul date (CMH says it was retaken 27–28 Sep and returned on 29 Sep);
- the medallion portrait licences (the MacArthur US Army photo is public domain; for Kim Il-sung use an emblem disc unless a public-domain photo is confirmed).

---

## 3. Beat outline for A (about 56 s)

| Beat | t (s) | Shot type (ref) | Module | Props / assets | Camera | SFX |
|---|---|---|---|---|---|---|
| B1 | 0.0–3.5 | S01 hook dive, pre-lit fill | Boundary `CountryPack` (upgraded fill) + MUTE_OUTSIDE | North Korea crimson fill at t=0; peninsula outline 6 px with glow | Dive in, roll 5°/s, settle 0.5 s | Low boom plus whoosh |
| B2 | 3.5–8.0 | S09 front markers + date | **FrontLine (new)** + **DateBanner (new)** | Two rows of ~50 px emblem discs (NK star vs ROK taegeuk) along the 38th parallel; "June 25, 1950" at 80 px | Push in on the parallel | One tick per disc, then an impact |
| B3 | 8.0–12.0 | S10 steamroll | **FrontSteamroll (new)** | The red wash rolls south with a glowing leading edge; Seoul pin flips | Follow pan south, roll 4°/s | Rumble bed |
| B4 | 12.0–16.0 | S07 medallion + CountGrid | **Medallion (upgrade)** + CountGrid (upgrade) | MacArthur medallion ~240 px; NK emblem medallion; soldier grid 40×48 px icons | Hold, 1.8°/s drift | Pop per row |
| B5 | 16.0–21.0 | S11 hold, staged | **Terrain (new)**: relief shading + river moat | Naktong drawn as a 22 px glowing blue moat; mountain relief lit; label "100 mi × 50 mi" | Pull-out to the perimeter, settle | Water swell, stamp hit |
| B6 | 21.0–26.0 | S06 carrier + S13 arrow | **LibraryProp (upgrade)** + **ArmyArrow (new)** | pp_warship / woe_carrier at 18–22 % W with shadows; a fleet of 5; "261 ships" counter | Pan from Japan round the west coast | Ship horn plus whoosh |
| B7 | 26.0–31.0 | S04 **hard-cut satellite dive** | **SatDive (new)** + TARGET_RINGS | Street satellite of Wolmido; yellow rings; "Sept 15, 1950" grows from the rings | Dive through, then **hard cut**, then a slow push | Cut hit plus riser |
| B8 | 31.0–37.0 | S11 explanation hold | **TideGauge (new)** + ProhibitionStamp (upgrade) | Water level rises over a mudflat tint; "32 ft" in 120 px; stamp over the beaches; a clock for the "~3 hr window" | Near-static, slight roll | Water fill, then a stamp thud |
| B9 | 37.0–43.0 | S02 impact + S11 pincer | **ImpactFX (upgrade)** + **PincerArrow (upgrade of CurvedArrow)** | Photoreal blast on Wolmido shelling; two yellow 28 px arrows: Inchon → Seoul and the Pusan breakout north; the red wash gets cut | Pull-out to the peninsula | Blast, then two whooshes |
| B10 | 43.0–48.0 | S10 steamroll reverse | FrontSteamroll (reverse) | The red wash retreats north; a blue/white wash advances | Follow pan north | Rumble |
| B11 | 48.0–52.0 | S14 date flip | **DateFlip / YearTicker (port)** | "Sept 15" → "Sept 28, 1950" on a Seoul flag pin | Hold, then a react-dive on Seoul | Flip ticks plus a hit |
| B12 | 52.0–56.0 | S17 closer | Camera pull-out + KINETIC_SENTENCE | Yellow arcing line: "The tide picked the date. MacArthur just read it." | Big pull-out to the Yellow Sea | Riser, then 0.6 s tail |

Banned: jitter or shake. Allowed: intentional dives, pull-outs, roll and hard cuts (≥1, ≤3).

---

## 4. Module verdicts

| Verdict | Module | Why / fix |
|---|---|---|
| Reuse as-is | Camera glide / settle / roll (`register_cam.py`, `tilt_map.py`), captions (`labels.py`, `caption_review.py`), `narrate.py`, basemap (`basemap_style.py`, `s2mosaic.py`), geo checks (`geo_verify.py`, `render_gates.py`) | They already match the ref rhythm numbers |
| Upgrade | Boundary `CountryPack` | Opaque textured fill plus a 4–6 px outline with a 12 px glow; mute outside the subject to S ≤ 0.1 |
| Upgrade | CurvedArrow → PincerArrow | 10–14 px → **26–30 px** stroke, saturated (251,215,2), 6 px dark shadow, draw-on with an ease-out spring, arrowhead 2.2× the stroke |
| Upgrade | CountGrid | Icons 18 → 40–56 px, opaque, row-by-row pop |
| Upgrade | Medallion (octagon) | Port to factory; 220–300 px; greyscale bust, coloured disc, name pill |
| Upgrade | ProhibitionStamp, RoadSign | ~2–3× size (stamp ~200 px); thick 18 px ring |
| Upgrade | Explosion → ImpactFX | Replace the static sprite with an animated photoreal fire core, smoke ring and flash (Kenney blasts as a fallback only). Must play **with** the verb, not sit after it |
| Upgrade | LibraryProp | Wire the colored 3D prop set into factory `call_module` (warship, carrier, tank, soldier, jet; y045/y090 plus shadow), 18–22 % W hero scale |
| Build new | FrontLine (two-row emblem discs), FrontSteamroll (advancing wash with glow edge and follow-pan), ArmyArrow / unit movement, DateBanner, DateFlip / YearTicker port, SatDive (dive-through hard cut to a street satellite), Terrain (relief shading, river moat, mountain funnel), TideGauge |  |

**Why the Red Sea graphics looked cheap, and the fix for each:**

1. **Line weight.** 6–12 px cyan lines all over the map read as a diagram, not a story.
   Fix: show only the beat's 1–2 lines, at 22–30 px with glow, and draw them on while the camera moves.
2. **Explosion asset.** A small static blast or dot sat on screen while the caption said "cut".
   Fix: ImpactFX timed to the word, with a flash frame, smoke ring and camera punch-in, at a scale of ≥ 15 % W.
3. **Static map with pills.** The camera barely moved and pills popped onto a flat satellite.
   Fix: ref shot grammar (dive / hold / pull-out every ~1.7 s), mute outside the subject, staged graphics, and 1–3 hard cuts.
4. **No 3D props or medallions.** Nothing had scale or weight.
   Fix: put a hero prop or medallion at 18–30 % W in at least every third beat.
5. **Low saturation contrast.** Mean S was 0.5 vs 0.75 in the ref.
   Fix: desaturate the surroundings and saturate the subject.

---

## 5. QC change: "looks like the ref" per shot (replaces "element exists")

Each beat is paired with its ref shot (the table in §3). At the beat's settle frame and its mid-glide frame, measure:

| Metric | How | Pass band (from ref) |
|---|---|---|
| Hero stroke px | EDT width of the main arrow/line mask | 22–32 px (hero), ≥ 12 px (secondary) |
| Glow | Mean luminance falloff 0–12 px outside the stroke | Measurable halo ≥ 15 % of stroke luminance at 6 px |
| Prop presence + scale | Largest prop / medallion bbox width ÷ frame W | ≥ 0.18 on prop beats; ≥ 1 prop or medallion every 3 beats |
| Saturation contrast | Mean S inside the subject mask ÷ mean S outside | ≥ 3.0 on mute beats; frame mean S 0.65–0.85 on fill beats |
| Text scale | Caption cap-height, label px | Captions 72–88 px; labels 52–64; dates 64–80 |
| Shot length | Beat duration | 3.5–6 s; hold ≤ 6.5 s |
| Cut rhythm | Cam moves per 10 s; hard cuts | 3.5–5.5 moves per 10 s; 1–3 hard cuts; no jitter (roll jerk below the threshold) |
| Graphic staging | New element onsets per hold | One new element every 0.5–1.2 s during holds |

- **Output:** a side-by-side strip, ref still | ours, with the metric deltas. A beat FAILS if two or more metrics are out of band. These checks are blocking, not advisory.
- **Regression floor:** the metric also has to be ≥ the uploaded egypt/spain builds. It is never "≥ ours last time" as the target.

---

## 6. Pipeline map (owner's 11 stages)

| # | Stage | State | Files today |
|---|---|---|---|
| 01 | Trigger | Exists | Routines plus `ROUTINIZER_HANDOFF.md`, `make_episode.py` CLI, `UPLOAD_QUEUE.json` release dates |
| 02 | Topic discovery | Exists (manual-ish) | `PLAYLIST_BACKLOG.json`, `PLAYLISTS_GLOBEFLIP.json`, `TITLE_PATTERNS.md`, `GROWTH_DIRECTION_1020.md` |
| 03 | Research | Exists | Episode `sources.json`, `geo_verify.py`, backlog `needs_extra_factcheck` flags |
| **04** | **Storyboard & map data** | **WEAK**: beats don't follow ref shot grammar | `story.json`, `modules/story.py`, `director.py`, `layout.py` |
| **05** | **Asset engine** | **WEAK**: colored 3D props (models3d `MANIFEST.json`, 104 prop stems / 150 raw GLB etc.; staging 44) never wired into renders; no quality bar for lines or explosions | `modules/extras.py`, `assets/models3d/`, `assets/blasts/`, `/workspace/ggt_props_staging/` |
| 06 | Voice / subtitle | Exists | `modules/narrate.py`, `caption_review.py`, `labels.py` |
| 07 | Render | Exists (Python / PIL + FFmpeg) | `make_episode.py`, `engine.py`, `anim.py`, `modules/*` |
| **08** | **QA** | **WEAK**: presence-only, no "looks like ref" check | `frame_qc.py`, `render_gates.py`, `fingerprint.py`, `ledger.py`, `qc.py`, `ref_diff.py` |
| 09 | Publishing | Exists (gated on owner OK) | `upload_ab.py`, `YTUPLOAD_GLOBEFLIP.md`, `UPLOAD_QUEUE.json` |
| 10 | Performance | Exists (pulled, not fed back) | `analytics*.json`, `batch4_uploaded_ids.json` |
| 11 | Feedback loop | Weak | `ledger.py` ratchet; analytics never reach the topic or storyboard stage |

### Plan for 04 / 05 / 08

- **04 Storyboard = shot-grammar compiler.**
  - Add `refs/shot_grammar.json`: S01–S17 above as typed shots with camera, entrances, staged graphics, scale bands and SFX.
  - `story.json` beats must name a `ref_shot` id.
  - `story.py` expands each beat into a camera move, graphic schedule and SFX cues from the grammar, so beats can no longer be "map plus pills".
  - Validation: every beat has a ref_shot, ≥ 1 hard cut, and ≤ 6.5 s holds.
- **05 Asset engine = one prop registry plus a quality bar.**
  - `assets/REGISTRY.json` unifies models3d, ggt_props_staging and hero_lib: name, category, hero scale, y-angles, shadow, licence.
  - `extras.LibraryProp` resolves by name in factory `call_module`.
  - Line and FX presets (`style.py`): HERO_STROKE 28 px, GLOW 12 px, SHADOW 6 px; ImpactFX sequence.
  - The asset gate rejects any hero line < 22 px and any static explosion.
- **08 QA = per-shot ref match** (§5), run in `frame_qc.py` as blocking rules with ref | ours strips.
  - `fingerprint.py` metrics are reused for rhythm. The new stroke / glow / prop / saturation metrics go in a `refmatch.py`.

---

## 7. Renderer: Remotion (+ FFmpeg) vs our Python renderer

- **Quality gap diagnosis.** Most of today's cheapness is **parameters and missing assets**: stroke widths, opacity, prop scale and the static explosion. It is not the rasteriser, and PIL can draw a 28 px glowing arrow.
- **What Python / PIL can't easily do:**
  - real-time 3D (lit GLB props turning with the camera);
  - spring physics;
  - GPU-style blur and glow at 60 fps without slow per-frame Gaussian filters.
  - Remotion (React + `@remotion/three` / three.js, CSS/SVG filters, `spring()`) handles these natively.
- **Licence (Remotion LICENSE.md and pricing page, read 2026-11-11):** **free for individuals and for-profit companies with up to 3 employees, including commercial use.** That covers a solo creator, FlipCut / 중현.
  - The Company License (needed only above 3 people) is "Remotion for Creators" at $25/mo per seat, or "Automators" at $0.01 per render with a $100/mo minimum.
  - Not allowed: reselling a Remotion derivative.
  - **Cost for us: $0.**
- **Box load.** The box has 8 CPU, 15 GB RAM, no GPU, and is already at load ~9.
  - Remotion renders through headless Chrome (installed at `/usr/bin/google-chrome`; Node 24 is present). three.js falls back to software GL (SwiftShader), so 3D frames are CPU-heavy.
  - Estimate for 56 s × 30 fps 1080×1920: ~15–40 min at concurrency 4 for 2D plus SVG glow, and longer with 3D. That is comparable to or heavier than today's Python render.
  - It must run under the existing loadgate, one render at a time, never polled.
  - Disk: ~1 GB for node_modules plus Chrome headless shell (36 GB free).
- **Recommendation: a hybrid prototype, one shot only.**
  - Keep Python for geo-accurate map plates (basemap, projection, camera path, fills).
  - Render **B9 (pincer arrows + ImpactFX, 6 s)** in Remotion as a transparent overlay: arrows as SVG paths with spring draw-on and glow filters, plus one three.js lit carrier from a GLB in `models3d/raw`.
  - Composite the overlay over the Python plate with FFmpeg `overlay` (ProRes 4444 / VP9 alpha).
  - Compare the result against the same shot drawn by upgraded PIL presets, using the §5 ref-match metrics.
  - Adopt Remotion for overlays only if it wins on glow, prop and spring quality at less than 2× the render time.
  - Prototype cost: $0 licence; ~1 build session; one ~6 s render, done after this planning step is approved.

---

## 8. Sheet

`/workspace/review/battlefield_concept/sheet.jpg` has one row per beat:
- left: the matching ref frame (OwwIxhPXheI);
- right: our current proof frame or prop, or a **MISSING** tile;
- a state tag: REUSE / UPGRADE / BUILD.

---

## 9. Update after the wider sample (2026-11-11 22:10 KST; see SHOT_GRAMMAR.md)

Sampled 17 more shorts (10 Coggnize, 7 GeoGlobeTales) at 2 fps. The library now has 20 shot types; 8 are new to us: blockade arc, influence aura, flag-texture fill, diorama cutaway, sea-lane flow, hatched zone, magnifier bubble, map-style flip.

**Differentiation risk.** GeoGlobeTales `b-2lOYwi9q8` ("Why North and South Korea are still at war", 27M views) already tells the 1950 war as red/blue fill seesaws. Our episode has to lead with the **tide/terrain angle**, not the timeline. The hook stays the 32-ft tide.

**Inchon beat plan changes:**
- **B2:** the 38th parallel draws on first as a **blockade/defence arc**: a white 12 px line with a 12 px glow (Coggnize Taiwan-arc grammar). The FrontLine discs follow.
- **B3/B10:** the steamroll becomes an explicit **seesaw**. Red pours south in B3; the UN blue wash pushes back north in B10. A follow pan rides the leading edge both times.
- **B5 Terrain:** v1 is a **flat neon landform fill** (Coggnize "European Plain" grammar) for the Naktong valley and a glowing river moat, not hillshade. The illustrated relief card is an optional v2. This is a smaller build.
- **B6:** "261 ships" becomes a **white warship-silhouette swarm** (~15 icons, 4–6 % W each, as in Coggnize Malacca) plus one 3D hero carrier. This replaces a soldier CountGrid for ships.
- **B8:** the TideGauge goes inside a **magnifier bubble**: a 420–520 px inset disc over Wolmido in which water rises over the mudflat. It reuses one InsetDisc module instead of a full-screen custom gauge.
- **B9:** the Wolmido impact adds **red concentric strike rings** before the photoreal ImpactFX.
- **B11:** Seoul retaken uses a **flag-texture fill pop** (ROK flag clipped to the Seoul area, lifted with a shadow), then the date flip.
- Optional 1.5 s **diorama cutaway** (Marines' landing craft on the sea wall) between B7 and B8 if the Remotion/three.js prototype passes; otherwise skip it.

**Module list changes:**
- **Build:**
  - DefenceLine (glowing arc);
  - InsetDisc (magnifier bubble);
  - AuraDisc (optional, for faction influence).
- **Terrain v1 scope reduced to landform fill + river moat.**
- **Upgrade:**
  - FlagPin → FlagFill (lifted flag-texture shape);
  - Flow → multi-streak glowing sea lanes;
  - hatch fill made opaque (for the paused Red Sea pilot: GeoGlobeTales `50Hvy-PZMaM` shows the danger zone as a red cross-hatch on a whitened map, with a rerouted arc around Africa).
- **Remotion prototype target:** the **diorama / hero 3D prop shot**, not the arrows. Arrows, fills and lines are reachable in the Python renderer once the stroke/glow presets are fixed. Lit 3D scenes are the one thing PIL cannot do.
