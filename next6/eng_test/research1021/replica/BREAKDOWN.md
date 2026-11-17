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
| t (s) | base | camera centre lon,lat / scale px·rad⁻¹ | camera motion (next 0.5 s) | elements entering | caption chunk(s) appearing | spoken words (onset in slot) | hi-band onsets (likely SFX/consonants), VIS=frame-diff spikes | RMS dBFS |
|---|---|---|---|---|---|---|---|---|
|   0.0 | sat |  -20.00, 33.00 s=  520 | pan 194px + zoom x1.83 |  | This | This is | 0.16 | -16.6 |
|   0.5 | sat |   -4.00, 44.00 s=  950 | pan 176px + zoom x1.86 |  | is France | France. | 0.60 | -20.0 |
|   1.0 | sat |    4.21, 48.62 s= 1763 | push-in x1.13 | flag cutout France |  |  |  | -25.9 |
|   1.5 | sat |    3.54, 48.17 s= 1997 | pan 42px + zoom x1.18 |  | It shares land borders | It | 1.67 | -17.5 |
|   2.0 | sat |    2.81, 48.80 s= 2356 | pan 60px + zoom x0.93 |  |  | land borders | 2.34 **VIS 2.00** | -15.7 |
|   2.5 | sat |    1.87, 48.06 s= 2186 | pan 56px + zoom x0.86 | flag cutout Spain | with Spain | with Spain, | 2.65 | -18.9 |
|   3.0 | sat |    1.14, 47.19 s= 1873 | pan 46px + zoom x0.99 |  | Belgium |  | 3.49 | -19.6 |
|   3.5 | sat |    1.49, 48.12 s= 1847 | pan 185px + zoom x1.08 | flag cutout Belgium |  | Belgium, | 3.67 **VIS 3.60** | -15.8 |
|   4.0 | sat |    4.20, 51.38 s= 1987 | pan 169px | flag cutout Germany | Germany | Germany, | 4.12 | -17.1 |
|   4.5 | sat |    9.07, 51.65 s= 1987 | pan 94px + zoom x0.92 | flag cutout Switzerland | Switzerland | Switzerland, | 4.72 4.96 | -21.8 |
|   5.0 | sat |   10.15, 50.09 s= 1835 | pan 115px + zoom x0.91 |  | and Italy |  | 5.28 | -18.6 |
|   5.5 | sat |   11.00, 47.80 s= 1677 | pan 65px + zoom x0.94 | flag cutout Italy |  | and |  | -19.9 |
|   6.0 | sat |   11.38, 46.31 s= 1579 | pan 94px + zoom x1.13 |  | And don't forget | don't forget | 6.18 | -15.2 |
|   6.5 | sat |    8.13, 45.56 s= 1780 | pan 63px + zoom x1.13 | pulse; label 'Andorra' | Andorra | Andorra, | 6.67 6.82 | -13.9 |
|   7.0 | sat |    6.16, 45.84 s= 2004 | pan 43px + zoom x1.09 | pulse; label 'Luxembourg' | Luxembourg | Luxembourg, | 7.27 | -17.5 |
|   7.5 | sat |    5.04, 46.19 s= 2185 | push-in x1.02 | pulse; label 'Monaco' | Monaco | Monaco, | 7.51 7.80 7.95 | -14.8 |
|   8.0 | sat |    5.12, 46.20 s= 2230 | pan 7px |  |  |  |  | -17.2 |
|   8.5 | sat |    5.30, 46.20 s= 2250 | hold | label 'Suriname' | Suriname | Suriname, | 8.60 | -15.2 |
|   9.0 | sat |    5.33, 46.20 s= 2264 | hold | label 'Brazil' | and Brazil | and | 9.45 | -16.0 |
|   9.5 | sat |    5.36, 46.20 s= 2276 | hold |  |  | yeah |  | -17.8 |
|  10.0 | sat |    5.38, 46.20 s= 2286 | hold |  |  |  |  | -46.7 |
|  10.5 | sat |    5.39, 46.20 s= 2294 | hold |  |  |  | 10.98 **VIS 10.73** | -43.4 |
|  11.0 | sat |    5.40, 46.20 s= 2299 | pan 74px + zoom x0.98 |  | Yeah | that |  | -18.6 |
|  11.5 | sat |    4.12, 45.29 s= 2260 | pan 3050px + zoom x0.48 | flag cutout Brazil | that Brazil | Brazil |  | -17.1 |
|  12.0 | sat |  -49.80, -4.50 s= 1085 | pan 12px | flag cutout Suriname; flag cutout | So | so |  | -29.8 |
|  12.5 | sat |  -49.98, -5.12 s= 1091 | pan 135px + zoom x1.91 |  | how did part of France | how | 12.58 | -16.4 |
|  13.0 | sat |  -54.27,  0.53 s= 2079 | pan 159px + zoom x2.94 |  |  | did part of France, |  | -16.0 |
|  13.5 | sat |  -53.69,  4.87 s= 6107 | pan 47px + zoom x1.04 | label 'French Guiana' | known as French Guiana |  | 13.72 | -17.7 |
|  14.0 | sat |  -53.83,  5.29 s= 6356 | pan 42px + zoom x1.05 | openring |  | known French Guiana, | 14.36 | -18.6 |
|  14.5 | sat |  -54.00,  5.63 s= 6649 | pan 891px + zoom x0.50 |  |  |  |  | -17.4 |
|  15.0 | sat |  -60.65,  9.42 s= 3292 | pan 1799px + zoom x0.16 |  | end up / on another continent | end on |  | -15.2 |
|  15.5 | sat |  -29.49,  6.29 s=  518 | pull-out x0.89 | dashmeasure |  | another continent? | 15.73 | -16.0 |
|  16.0 | sat |  -27.00,  5.86 s=  460 | hold |  |  |  | 16.02 16.27 | -24.5 |
|  16.5 | sat |  -27.00,  5.78 s=  461 | hold |  | Well / the answer | while |  | -19.0 |
|  17.0 | sat |  -27.00,  5.75 s=  463 | hold |  | as usual | answer, | 17.11 **VIS 17.40** | -17.7 |
|  17.5 | sat |  -27.00,  5.70 s=  467 | push-in x1.01 |  |  | as |  | -16.4 |
|  18.0 | sat |  -27.00,  5.60 s=  472 | pan 52px + zoom x1.21 | stamp 'COLONIALISM' | colonialism |  | 18.42 **VIS 18.33** | -23.2 |
|  18.5 | sat |  -32.70,  2.99 s=  569 | pan 185px + zoom x1.69 |  |  | Colonialism. | 18.91 | -13.9 |
|  19.0 | sat |  -50.00, -4.00 s=  960 | push-in x1.03 |  |  |  |  | -33.3 |
|  19.5 | sat |  -51.41, -4.00 s=  988 | CUT→pan 468px + zoom x0.39 | year '1493' | 1493 | 1493. | 19.85 **VIS 19.80,19.87** | -17.0 |
|  20.0 | ggt |  -39.95, 20.14 s=  381 | hold |  |  |  |  | -17.5 |
|  20.5 | ggt |  -39.86, 20.37 s=  383 | hold | prop:columbus | Christopher Columbus | Christopher | 20.78 | -18.7 |
|  21.0 | ggt |  -39.78, 20.61 s=  385 | hold |  | has just returned | Columbus has | 21.37 | -16.2 |
|  21.5 | ggt |  -39.62, 21.03 s=  388 | push-in x1.04 |  |  | just returned |  | -16.4 |
|  22.0 | ggt |  -38.15, 22.62 s=  401 | pan 170px + zoom x1.39 |  | from his voyage | from his | 22.04 | -17.1 |
|  22.5 | ggt |  -19.39, 35.99 s=  556 | pan 99px + zoom x1.13 |  | and tells Europe | voyage and |  | -21.8 |
|  23.0 | ggt |  -11.99, 41.50 s=  630 | pan 25px | prop:galleon; fill #09517D |  | tells Europe | 23.09 23.29 **VIS 23.47** | -15.2 |
|  23.5 | ggt |  -10.97, 43.01 s=  627 | pan 81px + zoom x1.35 |  | about a route | about a | 23.63 | -15.2 |
|  24.0 | ggt |   -4.95, 46.11 s=  846 | pan 58px + zoom x1.48 |  | to the New World | route to the new | 24.21 | -16.8 |
|  24.5 | ggt |   -1.00, 46.00 s= 1250 | hold |  |  | world and | 24.97 | -16.6 |
|  25.0 | ggt |   -1.00, 46.00 s= 1250 | pan 103px + zoom x0.69 |  | And then it begins |  | 25.19 | -22.5 |
|  25.5 | ggt |   -5.50, 47.01 s=  866 | pan 72px + zoom x0.69 | face |  | then it begins. | 25.57 | -15.8 |
|  26.0 | ggt |  -10.00, 48.00 s=  601 | push-in x1.01 |  |  |  | 26.29 | -19.8 |
|  26.5 | ggt |  -10.00, 48.00 s=  608 | pan 82px + zoom x1.82 | fill #257005 | Portugal and Spain | Portugal | 26.96 | -17.9 |
|  27.0 | ggt |   -3.70, 44.94 s= 1108 | pan 54px + zoom x1.23 | fill #C47622 |  | and Spain | 27.25 | -15.5 |
|  27.5 | ggt |   -1.51, 43.74 s= 1363 | hold | prop:caravel; prop:caravel | were the first | were the first |  | -16.2 |
|  28.0 | ggt |   -1.54, 43.71 s= 1363 | hold |  | to actively colonize | to actively | 28.39 | -18.7 |
|  28.5 | ggt |   -1.64, 43.68 s= 1363 | hold |  |  | colonize | 28.61 | -17.2 |
|  29.0 | ggt |   -1.80, 43.60 s= 1363 | pan 760px + zoom x2.30 |  | South America | South America, | 29.02 | -17.7 |
|  29.5 | ggt |  -19.48, 21.44 s= 3131 | pan 1752px + zoom x0.24 |  | and under | and under |  | -20.1 |
|  30.0 | ggt |  -43.63,  0.88 s=  766 | pan 306px + zoom x0.80 |  | the Treaty of Tordesillas | the Treaty | 30.26 | -15.4 |
|  30.5 | ggt |  -58.55,-16.28 s=  612 | pull-out x0.96 |  |  | of Tordesillas, | 30.70 | -17.9 |
|  31.0 | ggt |  -59.91,-18.94 s=  585 | push-in x1.02 |  |  |  | 31.22 | -18.4 |
|  31.5 | ggt |  -59.17,-18.94 s=  594 | push-in x1.04 |  | they basically split | they | 31.58 | -15.0 |
|  32.0 | ggt |  -58.44,-18.94 s=  618 | push-in x1.09 | fill #C47622; fill #257005; flag-char; prop:galleon; prop:galleon | almost the entire continent | split almost |  | -16.4 |
|  32.5 | ggt |  -59.05,-18.77 s=  673 | push-in x1.09 | flag-char |  | the entire | 32.87 | -18.6 |
|  33.0 | ggt |  -59.67,-19.07 s=  736 | push-in x1.10 |  |  | continent | 33.41 | -16.2 |
|  33.5 | ggt |  -59.67,-19.06 s=  809 | push-in x1.07 |  | between themselves | between themselves. | 33.74 33.96 | -17.6 |
|  34.0 | ggt |  -59.97,-19.06 s=  864 | hold |  |  |  |  | -25.0 |
|  34.5 | ggt |  -59.97,-19.06 s=  864 | CUT→pan 1474px + zoom x1.91 | fill #1C3A6E; fill #C47622; fill #257005; flag-char(eyes) | *Hey | Hey, |  **VIS 34.60** | -17.4 |
|  35.0 | ggt |    2.40, 48.71 s= 1652 | pan 59px |  | *I want in too | I want | 35.17 | -13.5 |
|  35.5 | ggt |    1.58, 49.92 s= 1655 | pan 61px |  |  | in too! | 35.70 | -17.9 |
|  36.0 | ggt |    0.68, 51.13 s= 1657 | pan 68px | fill #9E0003; flag-char(eyes) | *What about me | What |  **VIS 36.10** | -17.8 |
|  36.5 | ggt |   -0.52, 52.39 s= 1657 | pan 75px |  |  | about me? |  | -13.8 |
|  37.0 | ggt |    1.51, 51.40 s= 1654 | pan 75px | flag-char(eyes) | *Am I a joke to you | Am | 37.47 **VIS 37.30** | -20.3 |
|  37.5 | ggt |    3.54, 50.39 s= 1652 | hold |  |  | a joke | 37.81 | -13.3 |
|  38.0 | ggt |    3.53, 50.39 s= 1651 | hold |  |  | to you? | 38.04 | -16.1 |
|  38.5 | ggt |    3.52, 50.40 s= 1651 | pan 382px + zoom x0.91 |  |  | But |  | -41.1 |
|  39.0 | ggt |   -4.07, 42.96 s= 1498 | pan 1873px + zoom x0.59 | fill #C47622; fill #257005; prop:reserved; flag-char; flag-char | But if you show up | if you show |  | -14.1 |
|  39.5 | ggt |  -45.11,-11.00 s=  891 | hold | prop:reserved; flag-char(eyes) | late to the party | up late the | 39.84 | -15.6 |
|  40.0 | ggt |  -45.29,-11.00 s=  898 | push-in x1.01 | flag-char(eyes); flag-char(eyes) |  | the |  | -17.7 |
|  40.5 | ggt |  -45.38,-11.00 s=  910 | push-in x1.01 |  | you get the leftover | leftover | 40.78 40.91 | -14.3 |
|  41.0 | ggt |  -45.44,-11.00 s=  923 | CUT→pan 312px + zoom x4.80 | fill #C47622; fill #257005; prop:reserved; flag-char | pieces of cake | pieces |  **VIS 41.30** | -16.0 |
|  41.5 | ggt |  -55.50,  5.50 s= 4436 | hold |  |  | of cake. | 41.87 | -19.3 |
|  42.0 | ggt |  -55.51,  5.50 s= 4436 | pull-out x0.89 | seriftext 'PORTUGAL' | The northern coast | The | 42.09 42.35 | -16.9 |
|  42.5 | ggt |  -55.66,  5.05 s= 3961 | pan 137px + zoom x0.63 | seriftext 'SPAIN' |  | coast of | 42.73 42.88 | -14.7 |
|  43.0 | ggt |  -56.95,  3.55 s= 2475 | pan 199px + zoom x0.41 |  | of South America | South America |  | -16.7 |
|  43.5 | ggt |  -58.72, -0.70 s= 1006 | pan 45px + zoom x0.71 |  | didn't look very attractive | didn't look | 43.51 43.71 | -17.2 |
|  44.0 | ggt |  -59.35, -3.19 s=  714 | pull-out x0.95 |  |  | very attractive. | 44.07 44.41 | -17.7 |
|  44.5 | ggt |  -57.48, -2.51 s=  676 | push-in x1.02 |  | no rich empires |  | 44.67 | -21.7 |
|  45.0 | ggt |  -57.82, -4.11 s=  690 | push-in x1.13 | prop:temple_x |  | No empires, | 45.34 | -14.8 |
|  45.5 | ggt |  -58.11, -6.53 s=  782 | push-in x1.18 |  | no gold |  | 45.83 | -17.2 |
|  46.0 | ggt |  -58.43, -8.07 s=  922 | push-in x1.07 | prop:gold_x |  | no gold, |  | -14.4 |
|  46.5 | ggt |  -59.06, -7.82 s=  988 | push-in x1.11 |  | just jungle | just | 46.59 46.87 | -19.2 |
|  47.0 | ggt |  -59.50, -7.00 s= 1100 | pan 203px + zoom x4.73 | seriftext 'PORTUGAL'; prop:jungle | heat | jungle, | 47.14 | -16.1 |
|  47.5 | ggt |  -54.30,  2.20 s= 5204 | pan 73px + zoom x1.08 |  |  | heat, | 47.91 | -18.9 |
|  48.0 | ggt |  -53.85,  2.87 s= 5600 | pan 54px + zoom x1.02 | prop:mosquito; prop:mosquito; prop:mosquito | and malaria | and |  | -19.3 |
|  48.5 | ggt |  -53.50,  3.30 s= 5723 | pan 150px + zoom x0.88 |  |  |  |  | -20.9 |
|  49.0 | ggt |  -52.25,  4.12 s= 5011 | CUT→pan 630px + zoom x2.78 | flag-char(sad) | *Still better | Still |  **VIS 49.17** | -31.3 |
|  49.5 | ggt |  -49.00, 10.50 s=13928 | hold |  |  | better | 49.81 | -17.1 |
|  50.0 | ggt |  -49.00, 10.50 s=13853 | hold |  | *than nothing | than nothing. | 50.01 | -14.0 |
|  50.5 | ggt |  -49.00, 10.50 s=13739 | pull-out x0.98 |  |  |  |  | -26.7 |
|  51.0 | ggt |  -49.00, 10.50 s=13500 | pan 1796px + zoom x0.14 | fill #C47622; fill #257005; seriftext 'PORTUGAL'; seriftext 'SPAIN' | So / England | So, | 51.07 | -15.3 |
|  51.5 | ggt |  -50.00,  3.00 s= 1900 | pan 160px + zoom x0.82 | flag-char(eyes) | the Netherlands | England, | 51.95 | -16.5 |
|  52.0 | ggt |  -54.14,  0.51 s= 1551 | hold | flag-char(eyes) | and France | the | 52.41 | -15.0 |
|  52.5 | ggt |  -54.25,  0.59 s= 1559 | push-in x1.02 | flag-char |  | and France | 52.97 **VIS 52.63** | -18.9 |
|  53.0 | ggt |  -54.37,  0.84 s= 1584 | pan 204px + zoom x2.20 |  | battled over the region | battled | 53.25 | -16.2 |
|  53.5 | ggt |  -57.15,  7.65 s= 3488 | pan 73px + zoom x1.13 | prop:dust |  | over the region, | 53.79 | -17.7 |
|  54.0 | ggt |  -56.64,  6.56 s= 3933 | pan 67px + zoom x0.90 |  | and it was eventually |  | 54.05 **VIS 54.10,54.17,54.23,54.30,54.37,54.43** | -21.6 |
|  54.5 | ggt |  -56.14,  5.73 s= 3559 | pull-out x0.84 |  |  | and was |  **VIS 54.60,54.67,54.73,54.80,54.87,54.93** | -15.5 |
|  55.0 | ggt |  -55.80,  5.30 s= 3000 | pull-out x0.85 | fill #A00002; fill #D1B12A | divided | divided | 55.23 **VIS 55.10,55.17,55.23,55.30,55.37** | -15.6 |
|  55.5 | ggt |  -55.72,  5.64 s= 2562 | pull-out x0.87 | fill #01456B; seriftext 'BRITISH GUIANA' | into three territories | into three | 55.59 **VIS 55.60** | -19.4 |
|  56.0 | ggt |  -55.63,  5.99 s= 2229 | pull-out x0.92 | seriftext 'DUTCH GUIANA'; seriftext 'FRENCH GUIANA' |  | territories. | 56.21 56.49 | -17.8 |
|  56.5 | ggt |  -55.31,  5.99 s= 2047 | pull-out x0.99 |  |  |  | 56.75 | -28.2 |
|  57.0 | ggt |  -55.12,  5.78 s= 2027 | pan 21px |  |  | In 19th | 57.18 57.46 | -14.9 |
|  57.5 | ggt |  -54.69,  5.36 s= 2007 | pan 181px + zoom x0.74 |  | In the 19th century | century, | 57.61 57.81 | -18.0 |
|  58.0 | ggt |  -55.58,  0.27 s= 1495 | pan 243px + zoom x0.58 |  | after the wars | after the |  | -17.3 |
|  58.5 | ggt |  -59.75, -8.04 s=  871 | pan 60px + zoom x0.80 |  | of independence | wars independence, |  | -16.7 |
|  59.0 | ggt |  -61.20,-11.67 s=  693 | pull-out x0.96 |  |  |  | 59.29 | -19.3 |
|  59.5 | ggt |  -60.59,-12.25 s=  663 | push-in x1.13 | fill #18C297; seriftext 'GRAN COLOMBIA'; fill #56C336; fill #A00002; fill #D1B12A | new countries | new | 59.95 | -15.9 |
|  60.0 | ggt |  -59.95,-12.23 s=  747 | push-in x1.33 | seriftext 'EMPIRE OF BRAZIL'; fill #E28C28; seriftext 'PERU'; fill #CAA20D; seriftext 'BOLIVIA'; fill #2D5F91; seriftext 'CHILE'; fill #BE000C; seriftext 'UNITED PROVINCES'; fill #5A0578 | began to form | began to | 60.43 | -18.9 |
|  60.5 | ggt |  -60.68,-14.86 s=  995 | push-in x1.08 |  | But French Guiana | form, | 60.82 | -19.9 |
|  61.0 | ggt |  -61.54,-15.69 s= 1078 | pull-out x0.99 |  |  | but French Guiana | 61.05 | -16.5 |
|  61.5 | ggt |  -61.42,-15.94 s= 1062 | pan 49px + zoom x0.95 |  | took a different path | took a | 61.75 | -16.8 |
|  62.0 | ggt |  -58.81,-15.58 s= 1010 | pull-out x0.99 |  |  | different path. | 62.03 62.29 | -20.0 |
|  62.5 | ggt |  -57.87,-14.65 s= 1000 | push-in x1.05 |  | instead of becoming | Instead | 62.82 62.98 | -21.3 |
|  63.0 | ggt |  -58.43,-14.14 s= 1046 | CUT→pan 365px + zoom x3.51 | fill #1C3A6E; prop:hand | independent | of becoming |  **VIS 63.30** | -14.1 |
|  63.5 | ggt |  -53.20,  5.00 s= 3672 | pull-out x0.98 | openring |  | independent, | 63.92 | -17.3 |
|  64.0 | ggt |  -53.20,  5.00 s= 3616 | pull-out x0.97 | fill #1C3A6E | France | France | 64.06 64.30 | -19.9 |
|  64.5 | ggt |  -53.20,  5.00 s= 3500 | pan 534px + zoom x0.51 |  | gradually made it | gradually | 64.55 | -15.5 |
|  65.0 | ggt |  -45.00,  8.00 s= 1800 | pan 375px + zoom x0.58 | glow | part of the country | made it |  | -15.5 |
|  65.5 | ggt |  -33.40, 10.82 s= 1052 | pan 200px + zoom x0.66 |  |  | of the | 65.83 | -18.9 |
|  66.0 | ggt |  -22.78, 13.20 s=  696 | pull-out x0.88 |  | and later | and later |  | -16.0 |
|  66.5 | ggt |  -20.99, 14.24 s=  615 | pan 43px + zoom x1.07 |  | it became | it became | 66.80 | -15.9 |
|  67.0 | sat |  -24.98, 13.94 s=  656 | CUT→pan 213px + zoom x1.44 | flag cutout | an overseas region | an overseas | 67.17 **VIS 67.00,67.10** | -16.2 |
|  67.5 | sat |  -43.40, 11.56 s=  946 | pan 145px + zoom x1.26 | bigtag 'Region of France' |  | region of | 67.70 | -17.2 |
|  68.0 | sat |  -51.68,  8.76 s= 1191 | push-in x1.04 |  | of France / where residents | France, where | 68.29 | -20.7 |
|  68.5 | sat |  -52.93,  8.40 s= 1233 | push-in x1.39 |  |  | residents |  | -15.1 |
|  69.0 | sat |  -52.42,  6.74 s= 1716 | pan 54px + zoom x1.88 |  | hold French citizenship | hold French | 69.10 69.33 | -18.4 |
|  69.5 | sat |  -53.49,  5.29 s= 3227 | push-in x1.22 | prop:passport |  | citizenship, | 69.56 69.95 | -17.7 |
|  70.0 | sat |  -53.62,  4.83 s= 3933 | push-in x1.17 |  | use the euro | use | 70.43 | -19.2 |
|  70.5 | sat |  -53.20,  5.00 s= 4600 | push-in x1.18 | prop:euro |  | the euro, |  | -14.9 |
|  71.0 | sat |  -53.14,  4.79 s= 5419 | push-in x1.20 |  | and live | and | 71.35 | -15.7 |
|  71.5 | sat |  -53.10,  4.40 s= 6500 | pan 56px + zoom x1.32 | prop:baguette | under French law | under French | 71.63 | -18.5 |
|  72.0 | sat |  -53.04,  3.91 s= 8589 | pan 48px + zoom x1.21 |  |  | law. | 72.04 | -16.2 |
|  72.5 | sat |  -53.00,  3.60 s=10400 | push-in x1.01 |  |  |  |  | -35.0 |
|  73.0 | sat |  -53.00,  3.60 s=10552 | hold |  |  |  |  | -39.0 |
