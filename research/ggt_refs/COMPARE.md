# GlobeFlip GGT pilots vs GeoGlobeTales references, 2026-11-04 KST

Same method for all 8 videos: `tools/measure.py`. It takes frames at 1 fps (`frames/<tag>/`, sheets `sheet_<tag>.jpg`), runs ffmpeg scene detect (threshold 0.30) and measures camera motion. Motion is a global similarity fit of optical flow 1/6 s apart. `moving` means zoom >1 %/s or pan >2 % of frame height/s. Loudness is ffmpeg ebur128. Refs' wpm comes from YouTube auto-captions (json3). Ours comes from lines.json word counts and TTS durations. All numbers are in `measure.json`.
Refs (yt-dlp flat list views, rounded):
- v-LJaB8y438 "Why USA Built a Giant Wall from Canada to Texas" ≈34M
- mB1U5W8nwTg "Why Chile Is So Long & So Thin" ≈34M
- O96MiXxXz6k "Why Animals Don't Cross This Invisible Border" ≈30M
- yMplWGXdA3Q "Why NO Bridge Between Europe and Africa" ≈28M
- b-2lOYwi9q8 "Why North and South Korea Are Still at War" ≈27M

Ours: `ours_<slug>_v1.mp4` is before. `ours_<slug>_v2.mp4` is after. Before/after sheets are `before_after_<slug>.jpg`.
Earlier research folded in:
- map_success_factors.md (11/03, 79 Shorts)
- map_channels_success_2026-11-04.md (9 channels)
- thumb_frame_check/notes.md (cover = video frame)
- format_test_plan_2026-11-03.md
- next6/growth_log.md (our FlipCut channel analytics)
`[agrees]` means the earlier research points the same way. Those gaps are ranked higher.

## Gaps ranked by likely retention impact
1. **Frame barely moves [agrees].** Measured as the share of time the frame is moving, plus median zoom speed.
   - Refs: moving 70-99 % of the time (median 88 %), median zoom 4-18 %/s.
   - Ours v1: moving 14-20 %, zoom 0.0-0.1 %/s. Long frozen holds while the voice talks: Spain 0-9 s, 24-33 s and 57-69 s are all the same frame.
   - 11/03 research found the same: our motion was 6.2 vs 11.9 for hits.
   - **Fixed in engine:** every camera hold is now a slow linear pull-back (4.5 %/s, max 14 % per hold). This stays under the user's 22 % "meaningless zoom" gate.
   - New checker issue STATIC: blocks if more than 3 s pass with no camera change and no new element.
   - v2 moving share: 72 % / 82 % / 77 % (Alaska / Spain / Egypt). Median zoom is still 1.5-2.1 %/s vs refs' 12 %/s (see 6).
2. **First 3 s don't ask the title's question [agrees].**
   - Refs: 5/5 speak from 0.0-0.16 s. 4/5 say the title's question within ~4 s: "Why did the US build a giant wall…", "Have you ever wondered why there is no bridge…", "Do you know why North and South Korea are enemies?", "Ever wondered why it's so ridiculously long".
   - Refs open with a moving shot (world → zoom to subject).
   - Ours v1: Alaska opened "In 1867, Russia sold all of this…" while the title says "Why the USA Bought…". All three opened on a still frame with every label already up.
   - FlipCut analytics agree: the opening drop is our weak point (relative retention @1 % was 0.62-0.73; engaged/views 22-42 %).
   - **Fixed:** L01 of all 3 now speaks the title question:
     - "Why did the USA buy Alaska from Russia, for just $7.2M?"
     - "Why does Spain still own two cities in Africa…?"
     - "Why do 95 % of Egyptians live on less than 4 % of the land?"
   - New `engine.hook_flyin()`: frame 0 starts 1.5-1.7× wider and lands on the hero view at 1.0 s. Hero labels pop on landing.
   - `cover_t` = 1.15 s, written to `scene_info.json` / `package.json`. This matches thumb_frame_check: GGT covers are frames at 2-11 s, not frame 0.
3. **Subtitles and bottom labels sit under the Shorts overlay (new, high confidence).**
   - Refs: phrase captions are white, about 48-56 px, centred at y≈1360 (71 % of the height).
   - Ours v1: captions at y=1610 (84 %), with $7.2M / props / labels at y=1330-1470. The title, channel row and buttons cover roughly the bottom 22 % and the right ~90 px.
   - **Fixed in engine:** `CAP_Y=1400`, size 56. New checker issue UI: blocks if a label or prop bbox goes below y=1500, or sits in the right button column (x>990, y>880).
   - All three episodes were re-laid out to pass.
4. **Static tail kills the loop [agrees].**
   - Refs: last word starts 0.9-1.2 s before the end, so the video ends almost on the last word.
   - 11/03 research found the same: loopable endings.
   - Ours v1: 1.1-1.6 s of frozen frame after the voice.
   - **Fixed:** default `tail` is 0.6 s. Alaska's renderer got the same change.
   - Egypt now loops naturally: the ending "95 % of the people, on less than 4 % of the land" is followed by the opening "Why do 95 % of Egyptians…".
5. **Too many labels at once, all white.**
   - Refs: 1-3 labels per frame. Country names are in coloured type inside opaque pastel fills (~85-95 % opacity, e.g. orange UK / light-blue France, Spain / Morocco).
   - Ours: 4-8 sprites in hero frames (names, badges, dots, loops, prop, headline, series tag). Fills are translucent (0.38-0.62) with a glow halo.
   - **Partly fixed:** hero labels now pop in after the fly-in instead of all sitting there at 0 s. Fill style is **left as is**: it's part of the approved v9 thumbnail look and the evidence is visual only (no A/B).
6. **No insert or explainer visuals (medium).**
   - Refs spend about 20-40 % of runtime off the map: cross-section diagrams (Gibraltar depth 900 m vs Channel Tunnel 75 m), illustrated ship scenes (Chile), magnifier inserts. Hard cuts stay rare (0-3/min), so the change rate comes from flights plus inserts.
   - Ours: 100 % map.
   - **Left as is** this round. It needs a new "insert card" element and new assets per episode. Proposed below as a template slot.
7. **Speaking rate (conflicting evidence).**
   - GGT refs: 171-191 wpm (median 182).
   - Ours: 140-163 wpm.
   - But 11/03 found other hits at 138-155 wpm and flops at a median of 193.
   - **Left as is.**
8. **Voice.**
   - Refs: a casual human voice ("Um, not this Chile, this Chile").
   - Ours: Supertonic AI TTS.
   - **Left as is.** It needs a different voice source. Flagged as a known gap.
9. **Loudness: not a gap.** Refs -14.6 to -20.6 LUFS (median -19.2), LRA 2.3-4.3. Ours -17.0 LUFS, LRA 1.6-2.1. Kept.

## Where we can beat them
- **Sourced numbers.** Refs show bare claims. We put a sourced number on screen and in the description (`FACTCHECK.json`). One example: our Egypt rainfall line uses FAO's 51 mm and flags the 2022 WDI 18 mm.
- **True-scale overlays.** Our comparisons (Ceuta on Manhattan, Nile valley vs Belgium) are drawn in km projection at true scale. Refs mostly eyeball sizes.
- **Built-in loop.** Ending number = opening question (Egypt). Refs end on a sentence, not on the hook.
- **Numbered series.** "Why Is It Like That? · Part N" in the first seconds and in the title. GGT has no visible series. World Ji Ke and Maptheon show that series parts repeat a winner.
- **Safe-zone discipline.** Refs' captions and labels sometimes fall under the UI. Ours are now checker-enforced.
- **Speed.** About 1 minute per build with the same checker every time, so we can iterate per episode.

## GlobeFlip content types — FIXED by the user (t859u, t867u); replaces the old A–D proposal
Full per-type beat structure: **TYPES.md**. `episode.json.type` is required and validated.
1. `size` — real-size comparison. Pilot **Egypt** (Nile valley = Belgium, flag-textured true-size Belgium, count-ups).
2. `people` — people-led story, Coggnize-style PD portrait stickers. Pilot **Alaska** (Alexander II, Seward, Stoeckl; ~48 % of runtime).
3. `borders` — a country's border history through conquest/occupation (YearTicker, territory FillWipe per year, InvasionArrow,
   area CountUp). Not built yet — first topics below.
4. `why` — "Why Is It Like That?" geography oddity. Pilot **Spain** (leans into Ceuta vs Manhattan: flash, Ceuta wipe, 18.5 km²
   count-up, Manhattan drop; flag fills for both claims).
5. `route` — distance and route ("How far from X to Y?"): route draw-on + travelling icon + distance/day counter + number ending
   (evidence: GGT mtXDt-TJht4, 61.1M views).

### First topics for type 3 (`borders`), sourced, commercial-safe data plan
1. **Mexico 1836–1853: how Mexico lost 55 % of its land.** Texas 1836 → Treaty of Guadalupe Hidalgo 1848 (≈525,000 sq mi,
   55 % of pre-war territory, $15M) → Gadsden Purchase 1853/54 (29,670 sq mi, $10M). Sources: history.state.gov
   (milestones/1830-1860/texas-annexation, …/gadsden-purchase), archives.gov (milestone-documents/treaty-of-guadalupe-hidalgo).
   Geometry: Natural Earth admin-0/admin-1 (PD) — cession built from US state polygons (CA, NV, UT, AZ, NM, CO parts) + Gadsden strip.
2. **Hungary 1920 (Trianon): 72 % gone overnight.** 325,411 km² → 93,073 km² (28 % kept), population 20.9M → 7.6M; Slovakia,
   Transylvania, Croatia-Slavonia, Burgenland, Banat go to 5 neighbours. Sources: Britannica (Treaty of Trianon), Wikipedia
   "Treaty of Trianon" (figures cited there). Geometry: NE present borders (PD) + 1914 Kingdom border traced by us from a PD
   pre-1929 map (Commons PD tag recorded).
3. **Poland 1772–1945: erased, reborn, moved west.** Partitions 1772 (211,200 km²), 1793 (307,300 km²), 1795 (rest, 215,000 km²)
   → gone 123 years → 1918 rebirth → 1945 shift: ≈179,000 km² lost in the east, ≈101,000–104,000 km² gained in the west
   (386,418 → 312,679 km²). Sources: Wikipedia "Partitions of Poland" (table), "1945 territorial changes of Poland"; World Bank
   1948 survey PDF (389,800 → 312,700 km²); Leibniz GWZO. Geometry: NE present + borders traced by us from PD maps.
Fallback 4th: Ottoman Empire 1683 → 1923 shrinkage (bigger tracing job).

## Not changed, and why
- Fill opacity/style: the approved v9 look; only visual evidence. Candidate for an A/B.
- Insert or diagram cards: new element type plus per-episode assets. Next template slot (`InsertCard`).
- Voice, wpm: conflicting evidence or a different voice source needed.
- Zoom intensity: still lower than refs (1.5-2.1 vs 12 %/s median). Raising it further conflicts with the user's rule against meaningless zoom. More "flight" beats should come from the story (more locations), not from zoom.

## Imagery licensing check
`s2mosaic.py` fetches EOX layer `s2cloudless_3857`. EOX's own WMTSCapabilities (fetched 2026-11-04) titles it "Sentinel-2 cloudless layer for 2016", licence CC BY 4.0. Every 2018+ layer is CC BY-NC-SA 4.0. All Spain/Egypt layer JSONs say `s2y16`. Credit is in both descriptions. Alaska uses only NASA Blue Marble + Natural Earth. No Esri/Google. Kept.
