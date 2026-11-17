# PRE-RENDER CHECKLIST (GGT playbook A–K + all user corrections, 2026-10-22)
Run `python geo_template/preflight.py <ep_dir>/ggt/ep_ggt.py` (venv-map). It must print `PREFLIGHT PASS` before the ONE full render.
Plan → preflight (plan + camera + layout at 10 fps + ~8 key stills) → fix on stills only → render once (nohup) → automated QC → 0.5 s self-review of the final only.
No GGT comparison sheets / side-by-sides unless the user asks. Re-render only for a real, serious QC flag.

## 1. Structure / script (A, R1–R5)
- [ ] 1st word at 0.0–0.2 s; hook question/claim on an already-moving map; the "weird thing" is on screen by ~3 s.
- [ ] ~60 s (GGT 8/15 exactly 60 s); VO ~175–210 wpm; a 1.5–3 s visual tail after the last word.
- [ ] One new visual element every 2–4 s; payoff = a single fact, no CTA, no end card.
- [ ] Facts: official sources only (in meta description); schematic elements are labelled as schematic.

## 2. Camera (B, H, J; preflight: camera)
- [ ] One continuous EaseCam: **0 hard cuts**; zoom-throughs between beats, drift on holds.
- [ ] Longest still **≤ 1.6 s** (GGT 0.93–1.63; still = |dln zoom| < 0.03/s and pan < 0.015 W/s); moving share 0.81–0.92.
- [ ] Closest hold **≥ 1 km** frame width (target 1.3–3 km); every frame covered by a map layer (no layer-extent gaps).
- [ ] Fast zooms get motion blur (BLURS); max zoom speed ≲ 8 e-folds/s.
- [ ] **Loop: last frame = first frame** (same view, same overlays incl. flag fill and country label).

## 3. Map look (B, J)
- [ ] One saturated satellite base; vivid grade (maps3/vivid.py → `*_v` layers); rendered map saturation median **~0.47** (GGT 0.34–0.67).
- [ ] Seam-free (no tile seams / colour steps; streak_qc 0 real seams; check at layer handovers).
- [ ] **No surround dimming** (SatDim ≤ 0.12, 0 on the wide country frames); no thick neon.

## 4. Highlights / edges (C, J)
- [ ] Territory/flag cut-out: `ggt_kit2.GGT_CUTOUT` = flat, thin **~2.3 px white edge + soft drop shadow (0,8) blur 8 α 0.45**, cloth folds on the flag.
- [ ] Area fills: NeonTerr style "ggt" (fill α ~0.42, thin light outline, soft inner glow). Neon glow only where GGT uses it (routes).
- [ ] Routes: GlowRoute 10–14 px with glowing head / avatar disc.

## 5. Opening / labels (J, K)
- [ ] Frame 0 = the **whole country** inside safe margins under the **waving flag fill**, then one continuous zoom in.
- [ ] Country label: **ALL CAPS** `GM.CountryLabel` (Fredoka Bold, cap 4.0 %H, tilt −3…−16°, soft shadow) **outside** the flag-filled shape over sea/neighbour with a curved 6 px white arrow to the coast; letter-pop entrance (0.05 s/letter), letter-shrink exit.
- [ ] City / place labels **Mixed Case**, cap 2.8 %H, no arrow, inside/at the place; only on intro beats (word onset +0…0.2 s).
- [ ] Same JAPAN-style label state at t=0 and TOT (open copy t0 < 0, payoff copy held to TOT+1).

## 6. Icons / props (D, H, I)
- [ ] **Apt, literal, recognisable** objects in one consistent 3D style (Fluent 3D / 3dicons / icon_lib); no generic stand-ins (gears for pumps, random pins). Missing → MISSING_ICONS.md + best available.
- [ ] Word-timed: entrance = key word onset −0.08 s (|d_on| ≤ 0.3 s); exit ≤ 0.3 s after the beat ends; ≥ 0.6 s on screen.
- [ ] Eased GGT envelopes (pop 0→1.12 in 0.13 s, settle 0.28 s; exits shrink/fade/fly 0.3–0.35 s); no linear pops.
- [ ] **≤ 2 props** on screen (+1 number); icon on-screen share **0.42–0.63**; 0–5 icon groups per 10 s.
- [ ] Sizes @1080: props 220–360 px, badges 110–160 px, flag badge 110–150 px, big numbers 120–200 px.
- [ ] Placement: prop centre x 0.2–0.8 W, y 0.15–0.55 H; badge y 0.10–0.65 H; icons/numbers bottom ≤ 0.655 H (caption band).

## 7. Text / layout (E, K)
- [ ] Captions: `K.set_captions("ggt")` = **Roboto Medium 50 px, centre 0.713 H, off-white (236), faint shadow, no box**, 2–5 words.
- [ ] Nothing overlaps captions/text; everything inside SAFE (0.05–0.95 W, 0.065–0.80 H) and clear of the **Shorts right column (x > 0.86 W, 0.42–0.80 H)**.
- [ ] Big numbers: heavy white, shadow, count-ups for quantities.

## 8. Audio
- [ ] Supertonic narration (AI voice); one music bed; **−17 LUFS integrated, ≤ −1.8 dBTP** (render mixer target).
- [ ] SFX: whoosh on big zooms, pop on entrances (quiet).

## 9. Release
- [ ] meta: doNotUpload=true, category 27, not made for kids, "Narration: AI voice" in descriptions; nothing into READY_v2; no GGT footage in release assets.
- [ ] REPORT.md: exact licences (EOX s2cloudless 2016 CC BY 4.0 credit line; PDOK/GSI/OSM/Natural Earth/NASA; icon packs; Fredoka OFL; music "The Curious Kitten" YouTube Audio Library, re-download from Studio before upload), icon choice table, MISSING_ICONS.md.
- [ ] Sync once at the end (`bash /workspace/next6/flipcut_sync.sh`); PROGRESS.md checkpoints; renders via nohup.

## 10. Semantics / focus (playbook L; preflight: semantics, focus, hero)
- [ ] `DECL` in the episode: every word-timed element is declared as (match, kind, why[, allow]); the kind is one of prop/badge/graphic/label/number.
- [ ] No banned generic icons (person/busts, lightning, wave, gear, pin, generic building) unless DECL says `allow='rule …'`.
- [ ] Phenomena are graphics: WaterSurge for water/flood/surge, StormFX for storm/wind, GlowRoute/arrows for movement/flow. They are never a prop.
- [ ] `FOCUS` = exactly one focus target per line, and it is on screen during that line.
- [ ] `HERO` regex: every line that narrates the hero has a HeroFocus covering ≥ 50 % from the hero word. It is a thin glow trace of the REAL outline; ring + dim ≤ 0.32 go on the naming and action beats only; one Mixed Case callout.
- [ ] A moving hero animates itself (trace follows it, ghost trail), and the phenomenon reacts to it (e.g. the surge stops at the closed gates).
- [ ] Share = icons + phenomenon graphics, 0.42–0.63.

## 11. Icon quality / vehicles (user note 2026-10-22; preflight: quality)
- [ ] Premium icons only: high-quality 3D with soft shading and shadow and consistent lighting. Prefer Higgsfield 4K renders (assets/icons_hf_web), else the best icon_lib pick. Never flat or cheap.
- [ ] Source max side ≥ 0.9 × display px (no upscaling). Shaded: luminance std inside alpha ≥ 18. Soft alpha edge.
- [ ] One icon family per episode (no fluent + 3dicons mix).
- [ ] Vehicles (ship, boat, car, plane, train) are never sticker props. Use a vehicle graphic (ShipFX) at true scale and top-down to match the satellite view, with a contact shadow, moving with ease along REAL geometry (channel, route) and leaving a wake or trail.
- [ ] Every beat is checked on a still (preflight stills + one still per changed beat) before the single render.

## 12. Added 2026-10-22 (upload builds)
- Ambiguous icons are banned: calendar, moon/orb/disc/sphere/coin/plain circles. Every badge must be instantly recognisable (glyph or image, never an empty disc). Dates and counts go in BigNum text ('Feb 1, 1953', 'Dec 2023').
- K.Icon (Higgsfield hw:/hf:) props count as icons for share, DECL and the quality gate, just like GM.Prop.
- Camera still (≤ 1.5 s since the lessons log) is measured at |zv|<0.08 and pv<0.04 (calibrated: optical camprof saw 1.8 s where 0.06 saw 1.15 s).
- Layer coverage: a frame outside a layer extent fails unless the episode declares COVER_OK={layer: reason}. Use it only for feathered layers over the same source, and check the seam on the stills.
- VO pace must be 176-211 wpm. Slow TTS may be time-stretched (atempo, pitch kept); keep the originals.

## 13. Graphic placement / premium props / thumbnail (user note 2026-10-22; preflight: place, quality, thumb)
- [ ] Graphics sit in **safe, intentional** positions measured against GGT placement: props centre 0.2–0.8 W, 0.15–0.55 H; any icon ≤ 0.35 W (378 px); never covering captions, labels, BigNums or Pills (preflight `covers_label`).
- [ ] Every prop is **anchored to the real map location** (lon/lat pos, offset ≤ GGT 250 px above it). Screen-fixed stickers `("scr",x,y)` fail unless DECL allow says `screen: <reason>`.
- [ ] **Premium 3D only**: props with flat vector/cartoon content fail (> 15 flat-fill patches; e.g. the Korea `phone_pin` with its cartoon map screen). Use a shaded 3D render or show the idea as an on-map graphic.
- [ ] **Thumbnail** planned before render: `THUMB` dict (1–2 English lines, ≤ 3 words each, sharing the title's key words; hero = the title's promise, e.g. NL gates closing the channel); built from a caption-free hero still with `geo_template/thumbs/` (vivid map, thin white outline + soft shadow, Fredoka place label + curved arrow); 1080×1920 JPEG < 2 MB at `thumb/thumb_<slug>.jpg`; applied right after upload with `country/upload/set_thumb.py` and verified via videos.list.


## LESSONS LOG (2026-10-22, from the NL/KR/Tokyo/Saemangeum uploads; preflight tag in brackets)
- (a) Place names: every Korean/foreign name is STT round-trip tested BEFORE the build. Respellings are kept in `geo_template/pronunciations.json` (Saemangeum = Seh-mahn-gum). The episode lists `PLACES=[...]`, and the TTS text uses the respelling while captions keep the real spelling. [plan: PLACES / pronunciations]
- (b) Imagery anachronism: a beat set before the imagery year (S2 2016) must not show structures that did not exist yet. Paint them out (WallErase-style inpaint) and declare `HISTORY={line: "how it is handled"}`. [plan: history]
- (c, g) Small, pale or flat props fail (Saemangeum rock, Korea phone). Prefer a drawn graphic anchored to the real location; props ≥ 200 px, shaded, not pale. [quality: prop_size / pale]
- (d) Old vs new routes never show together as a closed loop. Sequence them: the old one fades before the new one draws. [layout: route_loop]
- (e) Labels exit before any pan and never leave the screen. [layout: label_pan]
- (f) No flag-fill flash (a cut-out on screen < 1 s mid-video, Korea 22.6 s). Camera still ≤ 1.5 s. [plan: flash / camera]
- (h) Title-fit thumbnail is required (THUMB plan + thumb file). [thumb]
- (i) Target length 35–45 s; plan the script to that. Longer only with `LENGTH_WHY="..."`. [plan: length]
- (j) Upload checklist: 24 localizations incl. ko (+ en), defaultLanguage/defaultAudioLanguage en, containsSyntheticMedia true, category 27, not for kids, title-fit thumbnail set, playlist, EN captions, first comment queued in pending_comments.json, UPLOAD_QUEUE updated, verify via videos.list. [--release: meta]
- (k) On-screen distances/geometry must match the narrated numbers: drawn tracks use the official geometry (e.g. launch azimuth); every drawn distance carries `.geo` and is measured; if the official figure disagrees with the real geometry, change the narration ("less than 100 km") so voice = screen. preflight `[geom]`.
- (l) No empty beat > 0.5 s: the next graphic arrives on its word; nothing-on-screen gaps fail. preflight `[timing] empty beat`.
- (m) Payoff highlight lands on its word (`PAYOFF=dict(line,word,tag)`, start −0.2…+0.05 s) with the camera settled (|zoom| ≤ 0.25/s, pan ≤ 0.06 W/s). preflight `[timing]/[camera]`.
- (n) Research: check every official number against the real geometry (measure on OSM / Natural Earth) before writing the script; if they disagree, word the narration so it is true on screen ("less than 100 km"). Note the measurement in the plan.
- (o) YouTube token must work before rendering: `preflight --release` refreshes it and calls channels.list; a failed token stops the job before the render (no half uploads).
- (p) Deep-ocean stretches need visible motion cues: frames with < 6 % land, slow camera and no moving graphic must stay ≤ 1.0 s (preflight `deep-ocean still`).
- (q) Same-country episodes must not open identically: vary camera path/direction, zoom path, first focus spot and flag reveal while still showing the whole country early. Declare `COUNTRY` + `OPENING_STYLE`; preflight compares the 0–2 s path with `geo_template/openings.json` (register with `REG=1 opening_sig.py` after upload).
- (r) No cloud patches over land in wide shots (Kansai: S2 cloud remnants read as white smears at phone size). z≤12 layers must have ≤ 1.5 % cloud-like blobs (`geo_template/cloud_qc.py`); fix with `decloud.py <layer>` or pick another source/date; real snow/glacier needs a `CLOUD_OK={layer: reason}` note. preflight `[map]`.
- (s) Key objects must read on a phone (Kansai: the tanker was a speck). Every vehicle or `key=True` actor declares `screen_px(view,t)`; its median drawn size must be ≥ 6 % of frame width (≥ 65 px at 1080). Draw ships/planes/trucks at a minimum screen size (glyph scaled up, with a halo), not true scale. preflight `[quality]`.
- (t) Korea shelters t8 (user phone screenshot): captions over a white flag fill are unreadable. While a flag cut-out is on screen its bottom (incl. islands such as Jeju) stays above the caption band (≤ 0.655 H): fade the fill before the zoom-in, or keep the frame wide. Check on the stills.
- (u) Premium flag fill: smoothed outline (mainland + main islands only, inlets closed with a ±0.03° buffer, light simplify), the same edge/shadow for every island, calm cloth (amp ≤ 0.005, fold shade ≤ 0.12). The old strip cloth (amp 0.010, shade 0.28) read as crumpled paper on a phone. `RadialCut` (flag spreading from a city as a circular front) is a registered cut-out class in preflight/qc_kit.
- (v) City-scale pull-backs must stay inside the detailed layer's extent (9:16 frame height = 1.78 × width): Seoul S2 (70 km tall) holds frames ≤ 32 km; beyond that the z9 base is upscaled and blurry (t7 L07 at 44 km).
- (w) State changes on dots must contrast with the base: light-grey dots vanish on a city, so use a dark slate (72,82,104) for "greyed out". Check on a still.
- (x) YouTube app overlays (phone screenshot): the chips row covers 0.13-0.19 H and the right action column x > 0.86 W, 0.42-0.80 H. Big numbers sit at ≥ 0.25 H and labels have their top edge below 0.19 H.

## 14. Content Tracks & High-Res / Weather Standards (user note 2026-10-26; preflight: map, quality, plan)
- [ ] **5 Content Tracks** (`TRACK` declared in `ep_ggt.py`):
  1. `company` [MAIN]: Company Story + Map (e.g. NVIDIA: San Jose Denny's -> Hsinchu TSMC -> Santa Clara HQ; Coca-Cola: Atlanta pharmacy -> global network).
  2. `ai` [MAIN]: AI Trend / AI Story + Map (e.g. Dartmouth 1956 -> DeepMind London / AlphaGo Seoul -> OpenAI SF -> global AI data center boom).
  3. `mystery`: Mystery Cases + Map (investigative, geographic, forensic pattern, advertiser-safe tone; e.g. Unabomber 18-year mail trail from Chicago to Lincoln, Montana cabin; Whitechapel geometric cluster).
  4. `history`: History Story + Map (Cretaceous dinosaurs, Goguryeo/Baekje, US Revolutionary War).
  5. `people`: People / Biography Story + Map (e.g. Abraham Lincoln's life trail).
  Every beat in non-disaster tracks must still be anchored to real coordinates, facilities, buildings, or routes on the satellite map.
- [ ] **High-Resolution Map Tiles** (`maps3/mosaic_hr.py`): z>=13 layers must be built from +1/+2 zoom tiles (Esri World Imagery / USGS / EOX S2-2020) with Lanczos resampling and subtle unsharp mask so deep zooms into buildings/streets stay razor-sharp (`lap_var_p85 >= 350`, `edge_grad_p85 >= 8.0` in `preflight.py`).
- [ ] **Realistic Weather / Typhoon Graphics** (`geo_template/weather_fx.py`): any typhoon/cyclone/storm actor must use `TyphoonSpiralFX` or `StormDeckFX` (multi-layer spiral rainbands, distinct eye/eyewall structure, soft cloud alpha gradients, and wind-field particle flow; flat arcs/ribbons fail in `preflight.py`).
- [ ] **Lessons (y)-(aa)**:
  - (y) High-res detail layers (z>=13) must pass numerical sharpness gate (`lap_var_p85 >= 350`, `edge_grad_p85 >= 8.0`). [map: sharpness]
  - (z) Weather/typhoon actors must have multi-layer spiral clouds (`n_cloud_layers >= 2`), eye structure (`has_eye=True`), and wind particles (`has_wind_particles=True`). [quality: weather_fx]
  - (aa) Declare `TRACK` in `('company','ai','mystery','history','people','geo')` and anchor every beat to real map coordinates. [plan: TRACK]
  - (ab) Calibrate high-res Esri/USGS layer chroma for the `ggt2` LUT so `sat_median` stays inside 0.34–0.67, and pass `EXCL=BigNum` to `still2.py` when extracting thumbnail backgrounds. [stills / thumb]

## 15. Step 0 Story Blueprint, Cross-Region Transitions & Mobile Grid Safe-Zone (2026-10-26)
- [ ] **Step 0 — Story & Visual Direction Blueprint BEFORE Coding/Rendering**:
  - Do not rush straight into rendering. First design: (1) Core geographic hook, (2) Beat-by-beat narrative flow where the map explains *why* each location matters, (3) Bespoke graphics/effects/icons tailored to each beat (no generic recycled rings/dots), and (4) Camera & transition choreography between locations.
- [ ] **Lesson (ac) — Cross-Region Ballistic Camera Arc & Shortest-Longitude Wrap**:
  - Moving between regions separated by `D > 60 km` must follow a ballistic zoom-out -> wide pan -> zoom-in arc (`w_apex >= min(800 km, 0.5 * D)`) so the camera never streaks across low-res base tiles at street-level zoom. Trans-Pacific moves (`-122° <-> +121°/+127°`) must wrap across `±180°` (the Pacific) rather than panning backwards across Eurasia/Atlantic. [camera: cross_region]
- [ ] **Lesson (ad) — Zero Visible Plate Edges on 9:16 Screen**:
  - Because 9:16 height is `1.78 × width`, any local plate (`z >= 11`) whose extent is smaller than the 9:16 viewport at its ramp-in scale `s0` appears as a floating rectangular patch with visible borders. Every layer in `LAYERS` must cover 100% of the screen whenever `zw(s, s0, s1) > 0.05` and the viewport intersects the layer (`partial_plate_edge == 0`). [camera: partial_plate_edge]
- [ ] **Lesson (ae) — Mobile Shorts 3-Column Grid Thumbnail Safe Box**:
  - YouTube mobile Shorts grid crops `1080×1920` thumbnails to `(52, 152, 1028, 1768)` and overlays view counts at `y = 1610..1768`. Every thumbnail headline and label bbox (recorded in `thumb_<slug>_layout.json` by `compose.save_thumb`) must sit strictly inside `SAFE_BOX = (110, 220, 970, 1540)`. [thumb: grid_safe]
- [ ] **Lesson (af) — True Wide Ballistic Altitude (`w_max >= 0.45 * min(D, 6000)`) & Zero Smear Blur**: Any cross-region move > 500 km must zoom out to a wide continental/oceanic view (`w_max >= 0.45 * min(D, 6000 km)`) with 0 smear blur so the wide map and flight arc read clearly. [camera: ballistic_fails]
- [ ] **Lesson (ag) — Offset Callout Cards (`callout_offset >= 160 px`)**: Bespoke callout cards (`DinerBoothFX`, `WaferFabFX`, `DeepMindNeuralTreeFX`, `GoBoardFX`, `ChatPromptFX`, `DataCenterFX`, `PostmarkHubFX`) must sit offset below the building footprint (`dy = +175..+230 px`) with a leader line so the real satellite building roof and `CountryLabel` arrows are never occluded. [place: callout_offset]
- [ ] **Lesson (ah) — Documentary Spotlight Map Grading & Tactile/HUD Infographics (`cinema_fx.py`)**: Never use small/flat basic shapes on raw daytime satellite maps. Use `CinemaSpotlightFX` (`mode="noir"` for mystery/investigation, `mode="tech"` for company/AI) to darken the surround outside the active spotlight, and build 740–850px wide tactile/HUD graphics (manila FBI case files, crime-scene hazard tape, 3D pushpins + sagging catenary red yarn, timeline year scrub bar, newsprint/typewriter highlighter comparison, 3D blueprint cutaways, split benchmark HUDs, 3D-stone Go boards). [cinema_fx / stills]
- [ ] **Lesson (ai) — Pure GeoGlobeTales Die-Cut Sticker Grammar (`ggt_sprites.py`, Zero Cluttered HUD Boxes)**: Keep the natural satellite map bright and unobstructed (85–90% of screen). Never draw multi-line text boxes or dark dashboard cards. Convey actors and actions through crisp die-cut 3D/vector stickers (7–8px white border + soft drop shadow: e.g. Hooded Suspect figure, FBI Detective squad, Police Cars with flashing red/blue lights, 3D Wafer, 3D Go Board) paired with a single 1–3 word `Pill` label. [ggt_sprites / stills]
- [x] **Lesson (aj) — Real Official Logos, Institutional Crests & Archival Photos on Every Beat (user directive 2026-10-26)**: Whenever a company, lab, university, product, government agency, or historical figure is mentioned (e.g., Dartmouth, IBM, MIT, U of Toronto, Stanford, Google DeepMind, AlphaGo, OpenAI/ChatGPT, Instagram, Netflix, NVIDIA, TSMC, FBI, etc.), never rely solely on abstract dots/lines/shapes. Always anchor the beat with the recognizable official logo badge, university/agency crest, or real archival portrait medallion alongside progressive line/arrow animation (`0% -> 100%`). [ggt_cinema_skills / stills]

## 16. v14.4 One-Pass Automation Pipeline Gates & US Peak Upload Schedule (2026-10-28, Lessons AQ–AV)
- [x] **Gate 1 — `[box-occlusion]` (Zero Graphic/Box Occlusion)**:
  - Every `CS.draw_pill_label` (`MapPill`, `DayPill`) and `SA.draw_img` (`FlagTag`, `logo_card_sticker`, `archival_sticker`) maps its bounding box through `cv.getTotalMatrix()` into `1080×1920` screen coordinates (`_QC_TIMED_BOXES`).
  - `preflight.py` verifies at 10 fps across the entire timeline that no two active boxes (`al >= 0.60`) overlap by `> 12 px`, and that no box covers any active `DistLine` caliper midpoint or `OpenRing` center.
- [x] **Gate 2 — `[subtitle-safe-zone]` (`y1 <= 1060 px`)**:
  - Every text, icon, pill badge, flag card, and archival photo card must keep its bottom edge strictly at `y1 <= 1060 px` (leaving a `>= 220 px` buffer above the `y = 1280..1450 px` subtitle zone centered at `yc = 1369 px`).
- [x] **Gate 3 — `[no-tofu-emoji]` (100% ASCII in Skia Strings)**:
  - AST walk over all string constants in `ep_ggt.py` (outside docstrings) + line scan for raw emojis (`✅`, `❌`, `⚠️`, `⛔`, `🚫`, `🛰`, `✈️`, `🚢`, `⚓`, `□`). Any non-ASCII character immediately fails preflight with the exact line number.
- [x] **Gate 4 — `[bar-diagram-ban]` & `[polygon-box-ban]` (Zero Procedural Boxes or Sniper Reticles)**:
  - `drawRect(`, `drawRRect(`, `BarRow`, `pill_checks`, and `draw_sniper_reticle(` are banned in `ep_ggt.py` (line numbers reported on violation). All `ProgressivePerimeterFX` and `HeroFocus` contours must have `>= 20` Catmull-Rom or Natural Earth vertices.
- [x] **Gate 5 — `[naro-pacing]` & `[no-photo-spam]` (41–43.5s Naro Format + Max 1 Archival Photo)**:
  - Total duration must be `40.0s <= TOT <= 44.0s` with `TLK = dict(gaps={}, default_gap=0.05, head=0.0, tail=2.0)` and at most **1 rectangular archival photo** per episode (`len(_rect_photos) <= 1`), keeping 85–90% pure on-map choreography.
- [x] **Daily Upload Schedule — `10:00 KST` (`01:00 UTC`) US Peak Window**:
  - YouTube Analytics confirms **73.4%–80.6%** of English Shorts views come from the **United States (US)**. Scheduling daily releases at **`10:00 KST` (`01:00 UTC`)** hits **9:00 PM EDT / 8:00 PM CDT / 6:00 PM PDT** (US evening prime time), matching the exact release window of `naro-space-center` (`5MFuUmnYgIQ`, published at `10:51 KST`).

## 17. v14.5 Zero-Blind-Spot Pre-Render Gates (2026-10-29, Lesson AV+)
- [x] **Blind Spot 1 Fixed — Dense 24-Point Spine & Island Polygon Occlusion (`_QC_TIMED_FEATURES`)**:
  - `CS.draw_progressive_path`, `CS.draw_red_x_stamp`, and `CS.draw_progressive_callout` automatically project 24 dense sample points / red-X centers / callout anchors through `cv.getTotalMatrix()` into `1080×1920` screen coordinates (`_QC_TIMED_FEATURES`), and `HeroFocus` island contours (`70 px <= size <= 0.45 H`) are projected at every 10 fps frame.
  - Any pill, flag, or photo card that covers `>= 2` visible spine points, a `red_x` stamp, a `DistLine` caliper midpoint, an `OpenRing` center, or a compact island `HeroFocus` center immediately fails `[box-occlusion]`.
- [x] **Blind Spot 2 Fixed — 3D Vehicle/Icon Sprite & `BigNum`/`CountryLabel` Occlusion (`_QC_TIMED_SPRITES`)**:
  - `CS._draw_sprite_img` records every 3D vehicle/icon bounding box (`ship.png`, `airplane.png`, `satellite.png`, `no_entry.png`, `anchor.png`) in `_QC_TIMED_SPRITES`.
  - Any pill, flag, or photo box (`w >= 120 px`) overlapping a 3D sprite (`> 12 px`) or a held `BigNum` / `CountryLabel` (`> 10 px`) immediately fails `[box-occlusion]`.
- [x] **Blind Spot 3 Fixed — Fast Camera Dive/Pan Static Box Ban (`[camera-pan-zoom-box]`)**:
  - During the middle of any inter-region camera `move` or `arc` segment (`ta + 0.25s .. tb - 0.20s`, `1.25s <= t <= TOT - 1.25s`) where `|zv| > 0.65/s` or `pv > 0.28 W/s`, any static pill/flag/photo box with `al >= 0.65` immediately fails `[camera-pan-zoom-box]`.
- [x] **Blind Spot 4 Fixed — Built-in 12-Frame High-Res Beat Contact Sheet (`<ep>/qc/<slug>_42s_sheet.jpg`)**:
  - Running `preflight.py <ep>/ggt/ep_ggt.py` automatically renders a `1080×2560` (3×4 grid of `360×640` frames with timestamps) beat-by-beat contact sheet to `<ep>/qc/<slug>_42s_sheet.jpg` alongside `preflight_stills.jpg`.
