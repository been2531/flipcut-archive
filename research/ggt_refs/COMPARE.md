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

## GlobeFlip content types (3-4 fixed formats)
Each type keeps a fixed beat order, so the AI only fills lines and choreography.

### A. "Why Is It Like That?" (geography oddity explainer)
- **Evidence:**
  - GGT "Why" titles: median 5.50M (n=70).
  - Chile 34M, Shelterbelt wall 34M, No bridge Europe-Africa 28M.
  - RealLifeLore "Why 80% of New Zealand is Empty" 11.0M.
  - Chris Torres "¿Por qué existen dos Californias?" 19.2M.
- **Structure:**
  - Hook (0-4 s): spoken title question over a fly-in to the subject, with the series tag.
  - Middle: 3-4 cause beats (history → geography → consequence). Each beat gets one fill, arrow or route plus one number, with a new visual every ≤3 s.
  - Ending: one sourced answer number that loops into the question.
- **Pilot:** spain-africa-cities (Part 2).
- **Next topics:** Why Russia has a piece of land inside the EU (Kaliningrad); Why the US-Canada border is a straight line; Why Africa's borders are so straight.
- **Judge by:** D+3 engaged/views (swipe-through). Target ≥ 40 %, against our visual-episode median of ~37 %.

### B. "Real Size" (true-scale comparison)
- **Evidence:**
  - GGT size/bigger titles: median 10.39M (n=5, highest bucket). "Hawaii Bigger Than You Think" 14.2M; "True Size of Hawaii" 2.3M.
  - World Ji Ke "Big Countries and Their TINY Neighbours" 1.59M; "Almost EXACTLY the Same Size" 842k.
- **Structure:**
  - Hook: "X is way smaller/bigger than you think" with the shape on the map.
  - Middle: drag the true-scale outline onto 2-3 familiar places (city → state → country), each with a km² number.
  - Ending: the one ratio ("less than 4 %", "a third of Manhattan").
- **Pilot:** egypt-nile-ribbon (Belgium + number ending). Spain's Manhattan overlay is a B-beat inside an A.
- **Next topics:** Real size of Greenland vs Africa; Texas dropped on Europe; Sahara on the USA.
- **Judge by:** average view % / rewatch (loop). Target AVP ≥ 90 % (FlipCut best so far: 69 % channel average).

### C. "History Deal" (map that changes hands)
- **Evidence:**
  - GGT: "How America Bought Louisiana" 18.2M; "13 Colonies to 50 States" 6.07M; "Why Virginia Split Into Two States" 3.7M.
  - History on Maps "Korean War in 1 minute" 5.28M.
  - Coggnize "Why is Japan Spending BILLIONS…" 6.48M.
- **Structure:**
  - Hook: "Why did A buy/lose B for just $N?" over the before-map.
  - Middle: timeline beats (date label + fill changing hands + one prop per beat: treaty, cannon, gold).
  - Ending: what it is worth now (one sourced number).
- **Pilot:** alaska-purchase (Part 1, number ending).
- **Next topics:** How the US bought the Virgin Islands from Denmark ($25M, 1917); the Gadsden Purchase; Why Britain gave back Hong Kong.
- **Judge by:** relative retention at 10 % (Analytics). Target ≥ 0.8, against our 0.62-0.73.

### D. "Almost / Borders" countdown (list)
- **Evidence:**
  - World Ji Ke "Countries that almost touch" 8.98M; "Most Useless Coastlines" 15.37M.
  - GGT "Spain's Strangest Borders" 47.05M; Diomede 36.70M; Darien Gap 48.23M.
- **Structure:**
  - Hook: "#5 …" item on screen at 0 s.
  - Middle: 4-5 items, 10-14 s each, using fixed grammar (flag fills → distance line → big number).
  - Ending: #1 has the most extreme number and cuts back to #5 for the loop.
- **Pilot:** none of the 3. The closest is the earlier almost-touch v7 episode.
- **Next topics:** 5 places you can walk between countries; narrowest gaps between continents; 5 exclaves you didn't know.
- **Judge by:** 24 h views (Data API) plus engaged/views.

All types: the primary metric stays the 24 h public views, secondary D+3 engaged/views and relativeRetention@10 % (season5/PLAN.md).

## Not changed, and why
- Fill opacity/style: the approved v9 look; only visual evidence. Candidate for an A/B.
- Insert or diagram cards: new element type plus per-episode assets. Next template slot (`InsertCard`).
- Voice, wpm: conflicting evidence or a different voice source needed.
- Zoom intensity: still lower than refs (1.5-2.1 vs 12 %/s median). Raising it further conflicts with the user's rule against meaningless zoom. More "flight" beats should come from the story (more locations), not from zoom.

## Imagery licensing check
`s2mosaic.py` fetches EOX layer `s2cloudless_3857`. EOX's own WMTSCapabilities (fetched 2026-11-04) titles it "Sentinel-2 cloudless layer for 2016", licence CC BY 4.0. Every 2018+ layer is CC BY-NC-SA 4.0. All Spain/Egypt layer JSONs say `s2y16`. Credit is in both descriptions. Alaska uses only NASA Blue Marble + Natural Earth. No Esri/Google. Kept.
