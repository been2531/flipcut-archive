# Korea civil-defense shelters: STORYBOARD (map-zoom, mapr3 satellite renderer)

- **Format:** full-bleed 9:16 map-zoom, built with mapr3: Sentinel-2 plus hillshade satellite base, glowing borders, labels on the terrain.
- **Narration:** English, Supertonic M1 at 0.90x (takes_nolock.py).
- **Target length:** 34 s.
- **On-screen text:** captions only (one small white line of 3–5 words in the safe area). Map labels and numbers sit on the terrain.
- **No mascot.** The episode-count badge appears in the top-left corner of the last scene.
- **Loop:** the last line ("Now… think fast:") flows into the first line.

## Hook (0–2 s)
**"Where would you run if a siren went off right now?"** This is a question hook. It does not open with "In Korea…".

## Script (≈84 words, ~2.5 words/s at 0.90x)
| # | Line | Target (s) |
|---|------|-----------|
| 1 | Where would you run if a siren went off right now? | 0.0–2.4 |
| 2 | South Korea has an answer on almost every street: | 2.5–5.0 |
| 3 | about 17,000 civil-defense shelters. | 5.0–7.4 |
| 4 | Not bunkers in the woods. | 7.5–8.9 |
| 5 | Apartment basements, subway stations, underground shopping malls. | 9.0–12.6 |
| 6 | Places people walk through every day. | 12.7–14.6 |
| 7 | For years, you could only look them up on government sites and apps. | 14.7–18.3 |
| 8 | Then, on June 30th, 2023, | 18.4–20.2 |
| 9 | they went live on Naver, Kakao Map and T map. | 20.3–23.2 |
| 10 | Now you just search for a shelter, | 23.3–25.2 |
| 11 | and the nearest one pops up: name and address. | 25.3–28.3 |
| 12 | So if the alert ever comes, you have seconds, not minutes… | 28.4–31.9 |
| 13 | Now… think fast: | 32.0–34.0, loops to line 1 |

## Second-by-second beats (a new visual every ~1–1.5 s; the camera is never still)
| t (s) | Visual | Camera | SFX |
|---|---|---|---|
| 0.0 | Night satellite of Seoul (city-lights tint) at street-block zoom. A red pulsing siren ring expands from the centre. | Slow push 2%/s | low siren swell (synth), bed starts |
| 1.2 | Ring hits the screen edge. Tiny white "you are here" dot. | Push continues, slight pan | tick |
| 2.5 | Whoosh: fast pull-out from Seoul to the whole peninsula, with motion blur | Log zoom-out 0.9 s | whoosh |
| 3.5 | South Korea border draws on with a gold glow. Taegukgi flag-fill flashes inside the territory for 0.6 s, then fades to a dark tint. | Slow push | border zap, pop |
| 5.0 | Thousands of small green shelter dots pop in nationwide, densest in Seoul, Busan and Daegu. **17,000** counter label sits on the East Sea. | Slow drift north | rapid ticks, then pop at 17,000 |
| 7.5 | Forest hillside close-up. A grey "bunker" icon appears and is crossed out with a slide-wipe. | Quick dolly | boop |
| 9.0 | Zoom into a Seoul apartment block: satellite roofs, then a cutaway slab drops away to show a basement (isometric 3D layer) with a green shelter glyph. | Zoom 1.0 s plus tilt-down illusion | whoosh, thud |
| 10.3 | Cut-along: a subway line glows under the streets. A station circle lights up green. | Pan along the line | swoosh, pop |
| 11.5 | Underground mall corridor glyph lights up under a commercial street. | Pan continues | pop |
| 12.7 | Pull back to the district. Footstep dots stream across the streets, passing over shelters. | Slow pull-back | soft steps |
| 14.7 | Grey screen-frame overlay with an old government app glyph (generic, no logo). Dots dim. | Push 3%/s | click |
| 16.3 | A lock icon on the frame jiggles. | Drift | boop |
| 18.4 | Calendar flip label **JUNE 30, 2023** on terrain over Sejong (Ministry of the Interior and Safety). | Fast zoom to Sejong 0.8 s | whoosh, stamp |
| 20.3 | Three generic map-pin app icons (coloured pins, no brand logos) rise from Seoul and fly along arcs to the dots. | Pan back to Seoul | three pops |
| 21.8 | All 17,000 dots flash brighter in a wave from Seoul outward. | Slow pull-out | sweep |
| 23.3 | Search-bar glyph (magnifier only; the caption carries the words) drops onto a street. | Zoom in 1.0 s | click |
| 24.6 | Route line draws from the "you are here" dot to the nearest green shelter, 2 blocks away. | Follow along the route | whoosh (light) |
| 25.8 | Shelter pin pops with a ring. Label "SHELTER" on the street. | Push | pop, ring |
| 27.2 | Second route from another random dot. Pins pop around it. | Pan | pop, pop |
| 28.4 | Siren ring returns; red pulse with a countdown glow. | Faster push 5%/s | siren swell |
| 30.0 | Dots pulse once, bright. | Push | bass hit |
| 31.2 | Pull back to the night Seoul view that matches frame 0. | Zoom-out 0.8 s | whoosh |
| 32.0 | Badge pops top-left. Siren ring restarts as in frame 0. | Slow push, matching frame 0 | pop, then loop |

## Sources (description only)
- Ministry of the Interior and Safety via Korea.kr policy briefing, 2023-06-29. It covers ~17,000 shelters ("1만 7000여 개") in apartment basements, subway stations and underground malls; search in Naver, Naver Map, Kakao Map, Kakao search and T map from 2023-06-30 11:00; earlier only the national disaster portal and the Safety Didimdol app; name and address provided. https://www.korea.kr/news/policyNewsView.do?newsId=148917037
- Shelter location data: public data portal, dataset 15044951 (https://www.data.go.kr/data/15044951/fileData.do). **Not verified from the box (timeout); verify before using real dot positions. Otherwise the dots are illustrative.**
- Map credits: Sentinel-2 cloudless (EOX, CC BY 4.0), Terrain Tiles (Mapzen/AWS: SRTM, GMTED, ETOPO1), NASA Blue Marble, Natural Earth.

## Notes
- The night-lights tint is a grade on the S2 base. If real night imagery is wanted, use NASA Black Marble (public domain) and add it to the credits.
- Brand logos are never drawn; app names appear only in the narration and captions.
