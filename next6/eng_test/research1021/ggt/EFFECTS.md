# GeoGlobeTales Shorts technique catalog (for the FlipCut geo_template)
Corpus: 20 Shorts in this folder, the top 18 by views plus the benchmarks xAiHu447QUg and OOlrZEXV_rk. All are 360×640 (the highest format offered), 60–103 s.
Each video has `sheets/<id>.jpg` (1.5 s grid with timestamps), `hook/<id>.jpg` (0–3 s at 4 fps), `tx/<id>.txt` (auto-caption transcript) and `frames/<id>/NNNN.jpg` (2 fps, frame = t*2+1). Example strips are `fx_<name>.jpg` (4 frames each, captioned id @time).
"Freq" counts videos out of 20 that use the technique at least once. Timestamps are m:ss.
Short IDs: mtXD=mtXDt-TJht4, ulmK=ulmKClgP85g, f3Dn=f3DnZlduEoE, p5Df=p5DfhG_DKSk, kBR3=kBR3Wi-fmns, mB1U=mB1U5W8nwTg, vLJ=v-LJaB8y438, yCNS=yCNSI_EUDow, tnpj=tnpjwJ3hcfY, t1DE=t1DECN9zS_8, o4Z=o4-ZkUMD0eQ, XpYf=XpYfmHoPEAs, O96M=O96MiXxXz6k, TIP=TIP_4hrzLTk, yMpl=yMplWGXdA3Q, b2l=b-2lOYwi9q8, 9bu4=9bu4pyTeNxM, c1q6=c1q6jnTsxn8, xAi=xAiHu447QUg, OOl=OOlrZEXV_rk.

## Measured baseline (numbers the template should hit)
- **Hard cuts:** ffmpeg scene>0.25 finds only 0–8 per video (median about 2). This style is one continuous camera over one map, not a cut-based edit.
- **Static frames:** 0–1% of 0.5 s frame pairs are near-static (mean abs diff < 1.5/255) in 15 of 20 videos. The outliers are mB1U at 19% (illustrated cutscene holds), xAi at 7%, yMpl at 7%, o4Z at 6% and XpYf at 3%.
- **Visual beats:** a "big change" (diff > 25) happens 0.14–0.96 times per second (median about 0.5/s). A new element (label, prop, region or move) lands every **~1.0–2.0 s**, one per narration phrase.
- **Narration:** 2.85–3.35 words/s (median 3.07). It starts at frame 0 in 20/20 and keeps going with no pauses longer than about 0.3 s.
- **Loudness:** integrated −14 to −21 LUFS (median about −19). The quiet floor sits around −45 dBFS between words, which means a soft music bed about 20 dB under the voice (o4Z's captions even show "[music]").

---
## 1. Satellite basemap, continuous camera (Freq 20/20, impact ★★★)
- **Look:** a bright, saturated global satellite mosaic (Blue-Marble style) with teal oceans, a green and tan land relief and the white Antarctic/Greenland ice. No labels on the base; every name is drawn by the editor. Country borders are thin white lines (1–2 px at 360p, about 4–5 px at 1080p) at about 60% alpha, shown only when needed.
- **Move:** the camera never rests. It pans and zooms between targets in about 0.8–1.5 s with ease-in-out (cubic). While "holding", a slow push of +3–6% scale per second keeps the frame alive.
- **Where:** everywhere. See the 0:00 frames in `hook/_all0.jpg` and `hook/_all1.jpg`.
- **Implementation:** one big equirectangular or Web-Mercator texture (NASA Blue Marble or Natural Earth II, credited in the description). The camera state is (lon, lat, zoom) and the per-frame cam is interpolated with easeInOutCubic. For zoom use log-space lerp (`z = exp(lerp(log z0, log z1, e))`) so far→near feels constant speed. Add a 0.5% per-second idle drift. Render with skia `drawImageRect` from a cropped source rect, using a mipmapped or pre-downsampled pyramid to avoid shimmer.

## 2. Hook world-zoom (Freq 16/20, impact ★★★)
- **Look/move:** frame 0 is a wide world or continent view. Within **0.5–1.5 s** the camera dives to the subject (b2l world→Korea by 1.0 s, kBR3 globe→Bering, yMpl Atlantic→Gibraltar with a red pin drop at 0:01). The target highlight (fill, glow or flag) pops in on the first noun of the sentence.
- **Where:** `fx_hook_zoom.jpg` (b2l 0:00–0:03), plus the hooks of p5Df, yCNS, tnpj, t1DE, O96M, TIP and xAi.
- **Implementation:** a camera keyframe at t=0 at world scale and t≈1.0 s on the target bbox × 1.4 padding, with easeOutExpo (fast start, soft land). Spawn the highlight at t≈0.6 s with the pop scale curve in #4.

## 3. Territory slab fill (flat color + outline + hatch) (Freq 14/20, impact ★★★)
- **Look:** a country or region filled with a **flat saturated color** (orange #E8833A, red #D7263D, blue #3D5AFE, green #22B14C, yellow #FFD21F) at 80–95% opacity over the satellite map. It has a **white 2–3 px outline** (at 1080p about 6 px) and often fine **diagonal hatch lines** (45°, about 8 px pitch, 25% white) for texture (f3Dn Spain, b2l North Korea). A subtle **drop shadow** (offset about 0.5% of width down-right, blur about 1%, black 40%) lifts it like a paper cut-out. When "isolating" a subject, the slab rises (scale 1.0→1.06) and the shadow grows.
- **Move:** the fill wipes or pops in over 0.25–0.4 s (alpha 0→1 plus scale 0.92→1.0 with a slight overshoot). Neighbors use contrasting colors; history scenes recolor slabs in sequence (b2l empire color purple → Japan orange → USSR red → split red/blue; mB1U Spain red → independent states multicolor).
- **Where:** f3Dn 0:02, 0:10 (`fx_territory_slab.jpg`); 9bu4 0:07–0:30 (Texas orange, Spain red, USA teal); b2l 0:04–1:27; mB1U 0:40–0:46; TIP 0:44; p5Df 0:04; O96M 0:58.
- **Implementation:** Natural Earth admin-0/admin-1 polygons, projected to screen through the same camera, as `skia.Path`. Order: shadow (`ImageFilters.DropShadowOnly`) → fill → hatch (clipPath plus parallel lines) → stroke white. Animate with a per-element `t_in` and a spring (`1 - exp(-8t)*cos(12t)`) for the scale overshoot.

## 4. Flag cut-out (flag texture clipped to the territory) (Freq 8/20, impact ★★★)
- **Look:** the country polygon is filled with its **flag image**, stretched and fitted to the bbox, with a soft "cloth" shading (a vertical gradient or a gentle wave displacement in xAi France and kBR3 USA). It carries a **thick drop shadow** (offset about 1–1.5% of width down, blur about 2%, 50% black), so it reads as a thick sticker standing above the map. A white name label sits above it (see #9). Sometimes a thin white leader line runs from the label to the slab (xAi neighbors list).
- **Move:** pop in 0.3 s with scale 0.85→1.05→1.0 (overshoot). Neighbors pop in one per spoken name (xAi 0:03–0:10, one every ~1.2 s). Flags can slide apart or "fight" (xAi 0:34–0:40: France vs England, small flag props bump each other). In kBR3 the two flagged countries slide toward each other from the edges (0:01–0:03).
- **Where:** `fx_flag_cutout.jpg` (xAi 0:03, kBR3 0:01, o4Z 0:03 Sweden/Finland with flag wave and stretch, c1q6 0:04.5 Canada/USA). Also b2l 0:06 (flag on slab) and kBR3 0:39 (Diomede island flag-filled).
- **Implementation:** the flag PNG (flagcdn or Wikimedia, public domain) is affine-fit to the polygon bbox, then `canvas.clipPath(poly, antiAlias=True)` and drawImage. Shading: overlay a linear gradient (white 15% top → black 20% bottom) plus an optional sine displacement map (amplitude 1.5% h, 1 cycle, 0.5 Hz) via a numpy remap before clipping. Shadow: draw the path filled black with a MaskFilter blur, offset, before the clip.

## 5. Neon glow region / outline (Freq 12/20, impact ★★★)
- **Look:** an area or line with a **bright saturated outer glow**. Examples: green for jungle (ulmK Darien and mtXD Darien), red-orange "lava" for danger (yCNS Tibet, with a yellow 3 px rim and an orange outer glow about 3% w), cyan for population and route lines (p5Df 80% line, O96M Philippines), and yellow for "look here" (c1q6 Angle Inlet). The glow pulses gently (±10% intensity at about 1 Hz). Danger regions add a darker vignette around the frame (ulmK 0:16–0:18 goes nearly black around a red skull region).
- **Where:** `fx_glow_region.jpg` (ulmK 0:07.5, yCNS 0:04.5, vLJ 0:07.5 shelterbelt, TIP 0:43.5 Abu Dhabi cyan). Also mtXD 0:24–0:36 and tnpj 0:36 (a heatmap blob).
- **Implementation:** render the fill to an offscreen layer and stack 3 copies with Gaussian blur σ = 4, 12, 28 px at 1080p in additive (`BlendMode.kPlus`) at alpha 0.9, 0.6, 0.35. Draw the crisp core and stroke on top. Pulse by modulating the alpha with `0.9 + 0.1*sin(2πt)`. Vignette: a radial gradient from transparent to black at 70%.

## 6. Prop swarms (icon rain = the number made physical) (Freq 10/20, impact ★★★)
- **Look:** dozens of identical small **3D-ish clip-art props** with soft shadows: coffee cups, Coke cans, beer mugs and pizza (OOl), red people pins (vLJ ≈141,919 sufferers), farm barns with a "FARMS" tag (vLJ), animals (O96M elephants, kangaroos), skull/bandit pins (mtXD 0:28–0:36), planes (tnpj, yCNS) and Chile flags (mB1U). Each prop is about 4–7% of frame width, with random scale ±25% and random rotation ±15°.
- **Move:** props **drop in staggered** (every 30–60 ms), falling from above with a scale 0→1.1→1 bounce in 0.25 s. Some fly in on arcs. A big counter number (#8) counts up in the middle at the same time. Plane swarms are dot clouds that flow along paths.
- **Where:** `fx_prop_swarm.jpg` (OOl 0:23 coffee, OOl 0:29 beer, vLJ 0:58.5 people pins, O96M 0:28.5 animals). Also OOl 0:13.5–0:16 (speech bubbles and tweets as UI cards), 0:52 (red barrels), vLJ 0:24–0:30 and p5Df 0:52–0:58.
- **Implementation:** a prop sprite atlas (PNG with alpha, pre-shadowed). Use Poisson-disk positions inside the target polygon (rejection-sample `path.contains`). Spawn time `t0 + i*0.045`, y offset from -0.15H with easeOutBack, plus per-prop jitter. Cap at about 40 sprites for legibility. Render with `drawImageRect` with a shadow pre-baked into the sprite.

## 7. Tilted map card / perspective camera (Freq 10/20, impact ★★☆)
- **Look:** the whole map is a **flat card tilted in 3D** (pitch about 20–45°, sometimes yaw 10–20°). Its **edge is visible** (a white or blue band at the top or bottom, e.g. mB1U 0:00, XpYf 0:01.5, OOl 0:16.5, t1DE 0:01.5 blue edge, f3Dn 0:52 France slab tilted). Labels then lie flat on the card in perspective ("closest to SPACE" XpYf, "Great Plains Shelterbelt" vLJ 1:10–1:16, "NAT" tnpj 0:39). It gives depth on a flat map, and the camera sweeps along it diagonally.
- **Move:** the tilt animates in over about 0.6–1 s (pitch 0→35°) at a scene change, holds while panning, then untilts. A sideways yaw sweep is used for "long" things (mB1U Chile, vLJ the shelterbelt length).
- **Where:** `fx_tilted_map.jpg` (mB1U 0:00, f3Dn 0:52.5, XpYf 0:01.5, OOl 0:16.5). Also t1DE 0:01–0:03 and 0:24–0:27, vLJ 1:09–1:16, TIP 0:18.
- **Implementation:** render the flat 2D map frame (with slabs and labels) to an offscreen surface about 1.5× size, then apply a perspective matrix (`skia.Matrix.setPolyToPoly` of 4 corners, computed from pitch and yaw by projecting the card corners through a pinhole camera, f≈1.2H). Fill behind the card with a dark blue gradient or a starfield. Draw a 6 px white edge stroke on the card.

## 8. Big numbers and counters (Freq 12/20, impact ★★★)
- **Look:** heavy rounded sans (Montserrat/Poppins ExtraBold-like), **white with a dark soft shadow** or **accent yellow #F7E01A / green #3CFF6B for money**. Sizes:
  - **Giant fill-the-screen** words that overflow the frame edges (OOl "100/sec", "1,200 BBL", "1,100"; f3Dn "SPAIN" sliding across the map; tnpj "NAT" filling the width). These are 25–45% of frame width per glyph block and often laid in perspective on the tilted map.
  - **Mid counters:** "≈141,919", "≈200,000" (vLJ, gray-white with a "≈"), "$2,636" → "$15,000" counting up (OOl), "1845" and "1907" (9bu4 white bold with a soft glow), "27 years" (mtXD red pill tag), "×4 ×7" (OOl yellow next to the globe).
  - **Percent pairs** inside slabs: "80%" | "20%" with people icons (p5Df).
- **Move:** count-up over 0.6–1.2 s (easeOutCubic on the value), scale-pop 0.8→1.0. Giant words slam in with a 1–2 frame motion blur, or slide across at speed.
- **Where:** `fx_big_number.jpg` (OOl 0:51, vLJ 0:57, 9bu4 0:12, mtXD 0:13.5). Also f3Dn 0:04–0:09 (yellow count "0 → 2 → 3 → 5" for the number of neighbors), XpYf 0:12 ("8,848 meters", cyan glass), b2l and t1DE (+1 +2 zone numbers).
- **Implementation:** skia `Font` with a bundled OFL font (Montserrat ExtraBold, Poppins Bold). Draw a shadow pass (blurred black at alpha 0.6, offset 0, +4 px) then the fill. Count-up: `f"{round(v):,}"` with tabular figures to prevent jitter. Giant slam: scale 1.3→1.0 over 4 frames plus a directional blur (average 5 shifted copies).

## 9. Region and keyword labels (Freq 20/20, impact ★★★)
- **Look:**
  - **Place names:** white bold sans, about 4–6% H on a highlighted slab, with a soft dark shadow. Names **curve or rotate along the shape** (c1q6 "49th parallel" along the line, f3Dn "SPAIN" rotated, mB1U "Chili" rotated along the pepper, yMpl "Strait of Gibraltar" glowing cyan along the strait). Secondary labels are smaller (about 2.5% H).
  - **Keyword punch labels** are emotional words in red-glow boxes: "ENEMIES" (b2l, white on red with a red glow), "NOT as simple as it looks" with a hand-drawn arrow (f3Dn), "SIMPLE?" green→red (XpYf), "Wall" (vLJ), "Economically Unfeasible" (yMpl, white on red-pink pill), "No Man's Land" (9bu4, a white-on-red hatched tag).
  - **Info pills:** a person icon + "54" in a black rounded rect with a yellow border (c1q6), "COMRADE!" in a black speech-tag (kBR3).
- **Move:** pop with overshoot 0.25 s, or a typewriter-ish letter scale-in (xAi "Region of France"). Labels track the map as the camera moves.
- **Where:** `fx_region_label.jpg` (b2l 0:02.5, yMpl 0:06, tnpj 0:19.5 "Jet Stream" glow, c1q6 0:16.5 pill).
- **Implementation:** text on path with skia `TextBlob` per glyph positioned along a polyline (compute the tangent angle for each glyph). Glow label: the text path is stroked with blur in the accent color plus a white fill. A pill is an RRect with a 3 px stroke.

## 10. Measurement arrows and dimension lines (Freq 10/20, impact ★★☆)
- **Look:** a **white double-headed arrow** (shaft about 0.8% W, solid triangular heads) between two points, with a label rotated parallel to it: **imperial big, metric smaller in parentheses** ("2,4 mi (3,8 km)" kBR3, "60 mi / 96 km" yellow and white in mB1U, "120 km" ulmK, "14 km (8.7 mi)" yMpl, "4,225 mi / 6,800 km" xAi, "85 m (279 ft)" f3Dn, "+21 km" XpYf). There are also thin bracket dimension lines (mB1U 0:12 Chile length 2,651 mi across Europe).
- **Move:** the arrow grows from its midpoint out to both ends over 0.4 s (easeOutCubic). The label fades and scales in at 70% completion.
- **Where:** `fx_measure_arrow.jpg` (kBR3 0:39, mB1U 0:13.5, ulmK 0:19.5, yMpl 0:07.5). Also mtXD 0:54–0:55 (80 km) and c1q6 0:24.
- **Implementation:** project two lon/lat points, draw a line with a growing length, and use a filled triangle path for the heads. The text is rotated by the atan2 of the segment, offset perpendicular by 3% W. Always show both units (the audience is US-heavy).

## 11. Routes, paths and moving markers (Freq 7/20, impact ★★★)
- **Look:** a **thick bright yellow line** (about 1.5–2% W, round caps, slightly glowing) that draws itself along a journey (mtXD Carl's walk, the whole video). Alternatives: a **red/pink dashed** line for invisible borders (O96M Wallace Line, a white-pink dash with glow; kBR3 a red dotted walk over ice), **white chevron arrows** for flows (tnpj jet stream ">>>>>" moving), **green/red parallel track lines** (tnpj NAT tracks), and the yellow Pan-American Highway line (ulmK 0:12). A marker rides the head of the line: a circular portrait badge (mtXD), a walking stick figure (kBR3 0:46) or plane icons.
- **Move:** the line extends at narration speed (a segment per phrase). The camera follows the line head with lag (critically damped spring). Chevrons scroll along the path with a looping UV offset at about 1 chevron/0.3 s.
- **Where:** `fx_route_line.jpg` (mtXD 0:22.5, 0:36, kBR3 0:46.5, O96M 0:22.5). Also tnpj 0:18–0:24 and 0:45–0:52, ulmK 0:12–0:15, yCNS planes 0:30–0:39.
- **Implementation:** a polyline in lon/lat → screen; use skia `PathMeasure.getSegment(0, L*progress)` for the draw-on. Dashed: `PathEffect.MakeDash([24,14], phase)` with an animated phase for marching. Glow per #5. Head marker at `getPosTan`.

## 12. Icon badges, prohibition signs and markers (Freq 8/20, impact ★★☆)
- **Look:**
  - **Circular white-rimmed badges** (about 8–12% W) holding a red icon: police officer, plane, car or ship with a red "🚫" slash (ulmK 0:51 police "no government control", mtXD 0:09 no car/plane/boat, yCNS 0:55 no airport, vLJ 0:06 no concrete/steel, yMpl 0:55 cost, earthquake and engineering icons).
  - **Red pulsing location rings** (ulmK 0:55, kidnapping dots).
  - **Map pins:** a red ball pin (yMpl 0:01).
  - **Warning triangles** with a red glow (yCNS 0:33, 0:49).
  - **Portrait circles** (TIP sheikhs, mtXD Carl).
- **Move:** pop in with overshoot. The prohibition slash draws on in 0.2 s. Rings pulse outward (scale 1→2, alpha 1→0, period 1 s).
- **Where:** `fx_icon_badge.jpg` (ulmK 0:51, yCNS 0:55.5, vLJ 0:06, yMpl 0:55.5).
- **Implementation:** an SVG or PNG icon set (Twemoji or OpenMoji, CC-BY, which needs a description credit; or a custom-drawn set). A badge is a white circle with a 6 px stroke and a soft shadow, with the icon centered at 60%. The slash is a red stroke at 45°.

## 13. Size comparison overlays (Freq 5/20, impact ★★★)
- **Look:** a shape is **moved and overlaid onto a familiar area at true scale**:
  - Chile's red sliver laid diagonally across Europe from Lisbon to past the Urals (mB1U 0:09–0:15, with length and width dimension lines).
  - Andorra next to a New York City outline (f3Dn 0:51).
  - Tibet's area filled with multiple blue France silhouettes ("more than 5 times the size of France", yCNS 0:06).
  - The UAE beside Portugal and Austria (TIP 0:16–0:18).
  - The Channel Tunnel compared with China's longest bridge (yMpl 0:15–0:22).
- **Move:** the shape lifts off (shadow grows), flies on an arc to the reference location over 0.8–1.2 s, then drops (shadow shrinks). The camera zooms out to fit both.
- **Where:** `fx_size_compare.jpg` (yCNS 0:06, f3Dn 0:51, mB1U 0:13.5, yMpl 0:16.5).
- **Implementation:** to keep true scale under Mercator, re-project the polygon with an azimuthal-equal-area projection centered on the source and re-centered on the destination (or use geodesic offsets: rotate on the sphere by a quaternion from source centroid to destination centroid, then project). For the "N times" tiling, tile copies of the reference silhouette inside the target with packing.

## 14. Globe shots (Freq 4/20, +O96M's flat-projection globe flip) (impact ★★☆)
- **Look:** an orthographic Earth with the satellite texture, a **thin cyan atmosphere rim glow**, and a dark **teal-green to navy starfield background** (a green upper glow is the GeoGlobeTales signature). It holds the full frame width (XpYf 0:30) or about 45% W at mid-frame with orbit rings (OOl 0:36: a yellow ring around the globe with "×4" "×7" light-circles counters, then an Earth orbit arc around the sun with "30 km"). Countries highlight on the globe (tnpj Europe cyan, XpYf China red). XpYf distorts the globe into a geoid "potato" (heat-colored, 0:51–0:58) and draws equator/pole radius lines with "6,378 km / 6,357 km".
- **Move:** slow rotation (about 10–15°/s), a dolly-in from the stars, and a pull-out from the map to the globe for "the whole planet" beats. The **map→globe transition** happens via a zoom-out with radial blur.
- **Where:** `fx_globe.jpg` (XpYf 0:30, OOl 0:36.5, tnpj 0:16.5, mtXD 1:36 with a stacked "25 countries / 47,000 km" yellow-on-blue box summary).
- **Implementation:** numpy orthographic sampling: for each output pixel inside the disc compute (x,y,z) → lon/lat → texture lookup (vectorized, about 1080² floats/frame; precompute the unit-sphere grid once and rotate per frame). Use Lambert shading `max(0, n·l)*0.7 + 0.3` and a rim glow via a radial gradient ring with additive blend. Starfield: a static noise image plus a large soft green radial gradient at the top.

## 15. Parchment and history mode (Freq 6/20, impact ★★★)
- **Look:** when the story goes back in time, the base switches to an **old map**:
  - An antique illustrated parchment map (mB1U 0:18 "South America circa 1500 A.D.", curling paper edge, sepia).
  - A muted vintage political map in dusty colors (o4Z 0:21 "19TH CENTURY EUROPE" in a large serif Cinzel-like font, with cream text and a shadow).
  - A beige flat "paper" world (xAi 1493 with the year in large dark serif, small ship props).
  - A **crumpled-paper pencil sketch** illustration (9bu4 0:39 a settler wagon, "5 YEARS" in typewriter serif).
  - An old Pan-American Highway road map in a document style (ulmK 0:36).
  - The year appears as a **big serif number** (1493, 1809, 1885, "1900 – 1920").
- **Move:** entering history uses a **film-strip roll** (o4Z 0:19.5: the satellite image slides inside a purple-tinted film strip with sprocket holes, then dissolves into the old map) or a **paper document slide-in** (9bu4 0:37 "Homestead Act" sheet sliding up with motion blur and a slight rotation). Returning to "today" snaps back to satellite (often with "1985"/"2026" years).
- **Where:** `fx_parchment_history.jpg` (mB1U 0:19, o4Z 0:21, 9bu4 0:40.5, xAi 0:19.5). Also b2l 0:10–0:15 (purple Korean Empire on a muted map).
- **Implementation:** two base textures: satellite, and parchment (Natural Earth "gray earth" multiplied with a paper texture, sepia LUT, vignette, plus a paper grain overlay at 20%). Crossfade over 0.5 s through a film-strip frame: a black rectangle with white sprocket rounded rects scrolling vertically, a magenta tint and a 2–3 px jitter. Year label in an OFL serif (Cinzel or Playfair Display) at 10–14% W. Document slide: an RRect paper texture rotating −4°→0° with easeOutCubic over 0.5 s.

## 16. Transitions (Freq 20/20 mostly invisible, impact ★★☆)
Ranked by usage:
1. **Camera move as transition** (about 80% of scene changes): zoom out, pan, zoom in, all on one map.
2. **Basemap swap / isolation:** the satellite base fades to a **dark gray vector map** (f3Dn 0:04–0:09 with only Spain lit, tnpj 0:06 and yCNS 0:09 dark map with yellow plane dots) or a **flat cyan map** (kBR3 0:06, red Russia vs blue USA). This is used to declutter for a data beat.
3. **Iris / vignette to black:** a black radial closes then opens on the new scene (kBR3 0:04.5, o4Z 0:16–0:18).
4. **Radial zoom blur ("whoosh"):** about 0.3–0.5 s, stretching streaks out from the center (OOl 0:34.5 "Meanwhile" into a globe in space; XpYf 1:13.5).
5. **Film strip** (history, #15) and **paper slide** (document).
6. **Wide side-view pan:** cut to a horizontal side illustration (the cross-section, #17) and pan across it.
- **Where:** `fx_transitions.jpg` (kBR3 0:04.5 iris, o4Z 0:19.5 film strip, OOl 0:34.5 radial blur, 9bu4 0:37.5 paper slide). Sequences are in `hook/_seq_tr1..6.jpg`.
- **Implementation:**
  - Radial zoom blur: average N=8 scaled copies (scale 1→1.15 about the center) with alpha 1/N, ramping intensity 0→1→0 across the cut.
  - Iris: a black layer with a radial-gradient hole whose radius goes 1.2H→0→1.2H.
  - Basemap swap: lerp between textures, or desaturate plus darken to 25%.

## 17. Cross-section / side-view diagrams (Freq 3/20, impact ★★☆)
- **Look:** a flat-vector **side view**:
  - Gibraltar strait depth (yMpl 0:27–0:45): white sky with a sun, a dark navy sea, black cliffs, "EUROPE / AFRICA" orange labels, a "900 M (2952 FT)" dashed depth line, then a comparison column "945 M vs 75 M" with a yellow divider.
  - The Wallace Line deep strait (O96M 0:43–0:51) with an elephant on one side, plus "Indomalayan / Australasian ecozone" green and yellow translucent blobs.
  - Prairie grass roots (vLJ 0:31–0:37) with a tractor plowing them away.
- **Move:** a slow horizontal pan, with labels appearing and dashed lines drawing down.
- **Where:** `fx_cross_section.jpg` (yMpl 0:33, O96M 0:46.5, vLJ 0:33, yMpl 0:43.5).
- **Implementation:** build from simple vector shapes in skia (polygons with flat fills plus a subtle gradient). Drawing on a wide canvas (3×W) and panning is the cheapest path.

## 18. Stamps (Freq 4/20, impact ★★☆)
- **Look:**
  - A **rubber stamp**: a red text box with a double border, rotated −10° to −20°, with a grunge texture. Examples: "COLONIALISM" in red on a dark map (xAi 0:18), "RESERVED" white-on-red tags slapped onto Brazil and the Guianas (xAi 0:40), "FAILED" on the highway map **held by a real photographed hand with a stamp** (ulmK 0:36–0:37).
  - Passport and visa stamps (mtXD 0:58).
  - "Economically Unfeasible" red pill (yMpl 0:58).
- **Move:** slam in: scale 1.6→0.95→1.0 over about 0.2 s, a small screen shake (2–4 px, 0.15 s) and ink alpha 0.85. Usually aligned to an SFX thump.
- **Where:** `fx_stamp.jpg` (xAi 0:18, xAi 0:40.5, ulmK 0:37.5, kBR3 0:34.5 "COMRADE!" tag variant).
- **Implementation:** text inside a double RRect stroke, multiplied by a grunge alpha mask (numpy noise threshold) and rotated. Shake is a camera offset with `A*exp(-t/0.05)*sin(2π·30t)`.

## 19. Real-world inserts: magnifier, hand, photo (Freq 7/20, impact ★★☆)
- **Look:**
  - A **photographed hand holding a magnifying glass** over the map; inside the lens is a zoomed view (o4Z 0:07, XpYf 0:07–0:09, mB1U 0:48 with a dark round lens over the Andes).
  - A hand holding a real chili (mB1U 0:01, the "not this Chile" pun).
  - Real **Google Earth 3D** fly-overs of mountains (yCNS 0:18–0:39 Himalaya, credit "Google Earth" visible; XpYf 0:10–0:21 Everest).
  - High-res **satellite zoom to street level** (kBR3 0:25 Diomede village, c1q6 0:31 Point Roberts, TIP 1:06 Dubai with neon building outlines, o4Z 1:36 a real lighthouse photo).
- **Where:** `fx_real_photo_zoom.jpg` (kBR3 0:25.5, yCNS 0:22.5, c1q6 0:31.5, TIP 1:07.5).
- **Implementation for FlipCut (official and free sources only):** use Sentinel-2 or Esri World Imagery (check the license; Sentinel is free with credit), NASA imagery, or government photos. Lens: clip a circle, draw a 2× sampled map inside, add a dark rim plus a glass highlight gradient, and use a hand PNG only if licensed (or skip the hand).

## 20. Country faces and emoji characters (Freq 5/20, impact ★☆☆ for FlipCut)
- **Look:** cartoon **eyes and mouths on country slabs** (mB1U 1:18 Bolivia: "Dude, where is my ocean?", xAi 0:25 a shocked Europe face, mB1U 0:49 a Chile flag with eyes), **emoji faces** (vLJ 0:10.5 worried emoji, ulmK 0:58.5 kidnapping emoji, mB1U 0:22 smiley people), and mini-diorama characters (mB1U 0:24–0:36 conquistador figurines, an illustrated cutscene).
- **Note:** this is comic relief at the punchline only, 1–2 times per video. The user said a mascot hurts immersion, so if used at all limit it to one punchline gag; it is not a recurring character.
- **Where:** `fx_mascot_face.jpg`.

## 21. Captions (Freq 20/20, impact ★★★, a must-match)
- **Look:** **small, plain** white sans (Roboto/Inter Medium-like). The cap height is about **2.6–3.0% of frame height** (about 50–58 px at 1920). There is no box and no outline, only a faint soft shadow (black about 40%, blur 3 px). Text is centered horizontally at **about 70% of frame height** (range 69–72%; p5Df sits lower at about 80% in 2024 uploads). Each caption is **2–5 words** ("23,000 cups of coffee", "and don't forget", "Strong winds"), one line, never two, and no word highlighting or karaoke color.
- **Move:** a hard switch per phrase (about every 0.8–1.5 s), aligned to speech. No pop animation. It fades at 0.1 s at most.
- **Why it works:** the graphics carry the meaning, so captions are a quiet accessibility layer and never compete with labels.
- **Where:** `fx_caption.jpg` (p5Df 0:10.5, xAi 0:06, OOl 0:23, yCNS 0:45).
- **Implementation:** forced-align phrase chunks of 2–5 words from the TTS word timings. Draw at y=0.70H with `TextBlob` centered and a 1-pass blurred shadow. Keep it short and centered, within x ∈ [11%, 89%] (max 78% width), so it clears the right-side Shorts buttons. This matches FlipCut's existing safe-area rule.

## 22. Music and SFX (impact ★★☆, measured lightly)
- **Bed:** a soft, continuous **lo-fi or ambient corporate music bed** about 20 dB under the voice (the floor between words is ≈ −45 dBFS against a voice median of −24 dBFS). It is steady through the whole video with no drops.
- **SFX:** short **whooshes** on camera dives and radial blur, **pops/clicks** on every label and prop spawn (prop swarms imply rapid pop trains), **thumps** on stamps, and soft risers into "But…" twists. This was inferred from the visual sync points (the 360p audio does not allow reliable SFX classification). Verify by ear in `<id>.mp4` around the stamp, swarm and transition timestamps above.
- **Voice:** a single male narrator, fast (about 3.1 words/s), friendly, slightly humorous asides ("Um, not this Chile", "Let's have a drink", "Dude, where is my ocean?").
- **Implementation:** sidechain-duck the bed −6 dB more under speech. Give each spawn event a pop SFX (vary pitch ±2 semitones to avoid machine-gun repetition). Put a whoosh 0.15 s before each camera dive peak. Keep the FlipCut master at −17 LUFS / ≤ −1.8 dBTP.

## 23. Endings (Freq 20/20)
- **No end card, no subscribe ask** in 19/20. They end on the **last fact or a punchline line** ("Dude, where is my ocean?", "the most polite border adjustment in European history", "a kind of time traveler", "…by 2026"). OOl is the only one with a CTA, and it is a joke ("so don't mess up the stats and hit the like button", with a like-hand icon).
- **No deliberate visual loop:** the last-frame vs first-frame mean abs diff is 24–74, so none matches. Several 60.07 s uploads (2024) are **hard-cut at 60 s**, sometimes mid-thought (ulmK ends "…the risk of kidnapping"). The abrupt end makes YouTube's auto-loop feel like a replay.
- **Implementation for FlipCut:** keep the loop (the user's rule). End on a punchline over a wide shot that matches frame 0's world/continent framing, so that the loop seam is a GGT-style world-zoom start again.

## 24. Pacing (seconds per shot)
- It is one continuous "shot" with micro-beats. The **new-element cadence is ~1.0–2.0 s** (median about 1.4 s, matching the caption chunks). A **camera re-target** happens every 2–4 s and a **mode change** (dark map, globe, history, cross-section, photo) every 8–15 s.
- 60 s videos have about 25–45 beats. For FlipCut's 34 s, plan **~20–24 beats, 3–4 camera targets per 10 s, and 2–3 mode changes total** (one at 8–10 s as the pattern interrupt).

---
## Ranking (frequency × impact)
| Rank | Technique | Freq | Impact |
|---|---|---|---|
| 1 | Satellite basemap plus a never-still continuous camera (#1, #24) | 20 | ★★★ |
| 2 | Captions: small, plain, 2–5 words at 70% H (#21) | 20 | ★★★ |
| 3 | Region and keyword labels incl. glow punch words (#9) | 20 | ★★★ |
| 4 | Hook world-zoom in under 1.5 s (#2) | 16 | ★★★ |
| 5 | Territory slab fills with outline, hatch and shadow (#3) | 14 | ★★★ |
| 6 | Neon glow regions and lines (#5) | 12 | ★★★ |
| 7 | Big numbers, counters and giant words (#8) | 12 | ★★★ |
| 8 | Prop swarms (#6) | 10 | ★★★ |
| 9 | Tilted map card (#7) | 10 | ★★☆ |
| 10 | Measurement arrows with dual units (#10) | 10 | ★★☆ |
| 11 | Flag cut-outs with a thick shadow (#4) | 8 | ★★★ |
| 12 | Routes and marching lines with a head marker (#11) | 7 | ★★★ |
| 13 | Icon badges, prohibition signs and pulsing rings (#12) | 8 | ★★☆ |
| 14 | Parchment and history mode with film-strip entry (#15) | 6 | ★★★ |
| 15 | Size comparison overlays (#13) | 5 | ★★★ |
| 16 | Basemap swap, dark isolation and iris/whoosh transitions (#16) | ~10 | ★★☆ |
| 17 | Real inserts: magnifier, 3D terrain, street-level satellite (#19) | 7 | ★★☆ |
| 18 | Globe shots (#14) | 4 | ★★☆ |
| 19 | Stamps (#18) | 4 | ★★☆ |
| 20 | Cross-section side views (#17) | 3 | ★★☆ |
