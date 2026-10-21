# GeoGlobeTales — "Why France is in South America" (xAiHu447QUg) — shot-for-shot breakdown
Internal copyright study only. Source: 360x640, 30 fps, 73.2 s. All times are seconds into the video.
Method: 4 fps frames (`orig_frames/`), 2 fps and 4 fps contact strips (`strips/`), land-mask camera fitting
(`viewfit.py`, `viewtrack.py`, `reseed.py` → `fit/views.json`), whisper word timings (`orig_words_all.json`),
burned-in caption change detection (`capdet.py` → `capstarts.json`, read off `strips/caps.png`), frame-diff events
(`vis_an.json`), band-split audio onsets + RMS (`audio_an.json`). Colours were sampled from the frames at fitted geo positions.
Strips: `strips/orig_2fps_0..3.jpg`, `key_0..2.jpg`, `detail_0..2.jpg`, `parch_full.jpg`, `cuts.jpg`, `gaps4fps.jpg`, `caps.png`.

## 1. Global grammar
| item | finding |
|---|---|
| Structure | 8 shots, separated by **hard cuts**: 0 (sat) · 19.8 (to the history map) · 34.6 · 41.3 · 49.17 · 63.3 · 67.0 (back to sat). Inside a shot the camera never stops. It does slow push-ins and drifts (≈1–3 %/s), plus a fast pan or zoom on each new topic (0.3–0.8 s, ease-in-out). |
| Hook | 0–1.0 s: dive from the world/Atlantic view (s≈520) to France (s≈1760) with an expo ease-out. The France flag cutout pops at 1.0. |
| Base looks | **sat**: Mapbox-like satellite imagery with teal shallow seas (#3B767A / #205964), desaturated deserts (#D4C5A9), dark navy deep ocean (#144452) and white sea-ice. **history map**: flat grey-teal sea #6D8280 with fine paper grain and faint light scratch lines, flat tan land #AD9682 (no borders, no relief, no graticule). Coloured territories are flat fills with a thin dark outline (~2 px at 1080). |
| Territory colours | Spain/Spanish SA #C4761E (it reads #B86A18–#EC8E26 under the grain) · Portugal/Brazil #257005 · Europe #09517D · France navy #1C3A6E · England #9E0003 · British Guiana #A00002 · Dutch Guiana #D1B12A · French Guiana #01456B · Gran Colombia #18C297 · Empire of Brazil #56C336 · Peru #E28C28 · Bolivia #CAA20D · Chile #2D5F91 · United Provinces #A1000B · Paraguay #5A0578 · FG on sat (end) #265ECD with a white edge. |
| Flag cutouts (sat) | The flag image is **stretched to the territory's bounding box**, so every band shows. The texture waves like cloth, with a dark extruded side (~8 px), a soft drop shadow, a thin light rim and a white bold sans label above (Roboto/Arial Bold ~50 px at 1080, no tracking, dark soft shadow). The label pops with the cutout. Micro-states get a glowing orange spot plus a small label, and some get leader lines. |
| Characters | Flag "characters": a waving flag rectangle with a white rim and a shadow, googly eyes (white oval, black ring, pupil), optional string arms and a sad mouth. Sizes run from 0.07W (pins) to 0.28W (hero, 49–51 s). Europe gets a googly face with a pink open mouth (25.5 s). |
| Props | Columbus portrait, galleon/caravel with a flag on top, RESERVED sign on a pole, red crossed-out circle icons (temple, gold bars), a jungle tree cluster (~0.45W), mosquitoes, a dust cloud with flags (battle), a grabbing hand plus white ring, an EU passport, a spinning gold euro coin and a baguette. Everything is big (0.1–0.5W) and pops with a spring overshoot (~0.25 s). |
| Text | Big serif year "1493" (dark #1C1A18, ~0.4W wide, centred at 0.50H). It shrinks slowly (19.8–21.8), then flies off left while growing hugely (21.85–22.15). Map names on the history map are black old-style serif caps (IM Fell-like), 35–100 px, slightly rotated, with leader lines for the small Guianas. "COLONIALISM" is a red grunge rectangle stamp rotated −11°, slammed from ~4× to 1× in 0.28 s over a darkened frame. "Region of France" is a big white bold condensed sans, rotated −4°, with a thin white curved arrow; it grows 1.0→1.25 over 1.5 s. The distance label "4,225 mi / 6,800 km" runs along a white dashed line. |
| Captions | 1–4 word chunks that hard-switch with the voice (105 detected changes), white Roboto Medium ~40 px at 1080, x-height centred at **0.713 H**, faint shadow, no box. Character speech is in *italics* ("I want in too", "What about me", "Am I a joke to you", "Still better / than nothing"). The caption often lands ~0.1–0.3 s before the word. |
| Grade/post | Light vignette. The darken-hold during the stamp goes to ~35 % brightness. No film grain on sat. The history map has its own grain. |
| Voice | One male narrator, 163 wpm, 22 sentences, median inter-sentence pause 0.32 s (min 0.05, max 0.85). Punchlines get a short pause before them ("Yeah, that Brazil." after 0.85 s; "colonialism" after "as usual"). |
| Music | Light, plucky background bed, ≈88 BPM, steady level (RMS median −17.3 dBFS for the full mix), near-mono (side/mid −22.2 dB). It runs under the voice throughout, with no drops at the cuts. |
| SFX | A soft pop/boop on every element entry. Whooshes on the pans and zooms (11.0, 15.2, 29.3, 39.0, 64.8, 67.0). A stamp thud at 18.4. A "thud" on 1493. Ticks on the flag pins and mosquitoes. A dust/battle rumble at 53.6. A spin "ding" on the coin. The high-band onsets in the table are the candidates, and many coincide with the entry times listed. |

## 2. Shot list
| shot | time | base | camera (fitted/estimated) | content |
|---|---|---|---|---|
| A | 0–19.8 | sat | world dive → France (s≈1760–2350) → follows each named neighbour (Belgium 4.0, Germany 4.5, Switzerland/Italy 5.5–6.0) → static W-Europe 7.5–11 → fast pan SW 11.0–11.9 → Brazil (s≈1090) → FG zoom (s≈6100–6650) 13.5–14.5 → pull-out to Atlantic (s≈550) 15.2–15.6 → push to SA (s≈1000) 18.4–19.8 | France and its neighbours as flag cutouts; micro-states with glow spots; "Suriname / and Brazil" labels; Brazil, Suriname and FG cutouts; yellow open ring on FG; dashed distance line; darken + COLONIALISM stamp |
| B | 19.8–34.6 | history | Atlantic (s≈390) → push to Europe (s≈850–1250) → pull-out (s≈610) for the face → Iberia (s≈1360) → pan to SA (s≈600–860) | 1493 · Columbus + galleon · Europe blue · googly face · Portugal green / Spain orange · 2 caravels with flags crossing · Tordesillas split (radial wipe) with flag pins |
| C | 34.6–41.3 | history | W-Europe (s≈1650), with small drifts → pan to SA (s≈900) at 39.0 | France navy with French flag character ("Hey, I want in too") · England red at 36.1 plus England flag character · Netherlands flag character with arms at 37.3 · SA Spain/Portugal with RESERVED signs and flags · England, NL and France flag characters arrive late |
| D | 41.3–49.17 | history | northern coast (s≈4400) → pull-out to SA (s≈690) 42.5–44 → hold → zoom to the Guiana coast (s≈5200) 47.0–47.5 | RESERVED sign + Portugal flag · serif PORTUGAL / SPAIN · crossed temple (45.1) and gold (46.2) · jungle (47.1) · mosquitoes (48.0) |
| E | 49.17–51.5 | history | empty sea close-up (s≈14000) → pull-out to the coast 51.0–51.5 | big sad England flag character with string arms ("Still better than nothing") |
| F | 51.5–63.3 | history | coast (s≈1550–3900) with push-ins → pull-out to the whole SA (s≈700) 57.5–59 → hold | England, NL and France flags fly in · dust-cloud battle · three Guianas (red, yellow, blue) with serif labels and leaders · the independence map pops country by country with serif labels (59.7–60.6) |
| G | 63.3–67.0 | history | FG close-up (s≈3500) → pull-out to the Atlantic (s≈620) 64.8–65.6 | hand grabbing FG + white ring · France and FG navy · glowing blue arc FG→France |
| H | 67.0–73.2 | sat | Atlantic → push down to FG (s≈1230 → 4600 → 10400) | FG blue cutout with a white edge · "Region of France" + arrow · passport · euro coin · baguette |

## 3. Timed table (every 0.5 s)
Camera = centre of our fitted/corrected view (screen point x=0.5W, y=0.458H), scale in px per radian at 1080 px width.
"Elements entering" = the replica's element list, which was placed from the original's frames.
