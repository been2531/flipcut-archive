# GlobeFlip fixed content types (user t859u + t867u, 2026-11-04 KST)

`episode.json` must carry `"type"`: one of `size | people | borders | why | route` (ggt_build.py validate blocks anything else).
All types share: hook = title question on frame 0 (cover ≈ 1.15 s after fly-in), 60–80 s, captions y=1400, a new beat every
~1.5–2 s on word onsets (beat scheduler), map always drifting, number or question ending, commercial-safe imagery only
(Blue Marble / NE / GEBCO / EOX s2cloudless 2016), our own props, PD-only portraits with source+licence in FACTCHECK.

## 1. size — real-size comparison (pilot: Egypt)
Evidence: GGT mB1U5W8nwTg (Chile laid over Europe), greenland-real-size history.
1. Hook (0–5 s): the surprising ratio as a question + count-up of the key number.
2. Show the subject at true scale: `FillWipe` + `OutlineDraw`, area `CountUp`.
3. "Drop it on X" beat (the money shot, ~45–60 % of runtime): shape falls onto the familiar place (`Shape(drop=)`) or a
   flag-textured true-size shape (`FlagFill(km=True)`); fraction label ("= 1/3 OF MANHATTAN").
4. Second comparison or the "why" (1–2 beats).
5. Number ending: the ratio again, hero framing.
Primitives: FillWipe, OutlineDraw, CountUp, Shape(drop), FlagFill(km), Flash between 2–3 big scenes.

## 2. people — people-led story, Coggnize-style (pilot: Alaska)
Evidence: ref3 Coggnize Fbc6mTjcDqg (PD-style sticker portraits), ref2 sBbMTPhw91U (flag fills).
1. Hook: the protagonists as stickers on their countries (facing pair), title question; cover shows faces.
2. Each act = one person + one place: `Person` pops on the country (flag badge, name), breathes, exits by sliding down.
3. Deals/flows: `Connector(label='$7.2M')`, `DoubleArrow` between the two sides, `FlipLabel` for title→name.
4. People on screen ≈ 50 % of runtime; groups as `Inset`s (circle → hexagon on the turn).
5. Ending: insets of the main people + the number or the question.
Rules: portraits PD only (pre-1929, LoC/NARA/Commons PD), no living people; `episode.json.people[]` + `FACTCHECK.portraits`.

## 3. borders — a country's border history (conquest / occupation)
Evidence: ref3 year pill + red fills; GGT history beats. Not built yet.
1. Hook: "Why is X's border shaped like this?" / "X used to be N times bigger".
2. `YearTicker` at the top drives the story; each year = one territory `FillWipe` (gain: colour sweeps in; loss: fill wipes out
   toward the taker) + `InvasionArrow` from the taker.
3. Running `CountUp` of area lost/gained (km² and %).
4. Before/after: old outline (`OutlineDraw`) over the present border.
5. Number ending (e.g. "72 % gone").
Geometry: present borders from Natural Earth (PD); historical borders traced by us from PD (pre-1929 / US-gov) maps or built
from NE admin-1 units; CShapes (CC BY-NC-SA) and other NC data are not allowed.

## 4. why — "Why Is It Like That?" geography oddity (pilot: Spain; series tag "Why Is It Like That? · Part N")
Evidence: GGT core format (O96MiXxXz6k Wallace line, f3DnZlduEoE Spain borders 47M), ref2 Pakistan.
1. Hook: the oddity, pointed at on the map (loops/arrows) + question.
2. 2–3 cause beats, each with a date (`YearTicker`) or a flag fill (`FlagFill`) of who owns what.
3. The "crazy part" beat with a flash: tiny/huge/strange shown concretely (fill wipe, count-up, size drop).
4. Today/tension beat (both sides' claims as flag fills).
5. Question ending ("Africa or Europe?") → comments.

## 5. route — distance and route ("How far from X to Y?")
Evidence: GGT mtXDt-TJht4 "27 Years to Walk Around the World" (61.1M views, 103 s, 2025-09-06; research/mcs/data_GeoGlobeTales.json).
1. Hook: two points (`Dot` + labels) and the question; camera frames both.
2. Route draws on along the map with a travelling icon (`PathProp(icon='walker'|'ship'|'plane', counter=dict(v0,v1,fmt))`) —
   distance or day counter tied to progress; camera follows the head.
3. 2–3 waypoint beats (pop labels, obstacles, `Flash` on ocean crossings).
4. Comparison: same distance laid on a familiar place or a time conversion (`CountUp` in days/years).
5. Number ending: total km / days.

## Fill emphasis (user t873u + t874u, 2026-11-04 KST)
The country/region fill follows what each beat emphasises. `episode.json` may carry `"emphasis": {"L03": "flag", ..., "default": "glow"}`
(keys = line ids of lines.json, or `default`); anything not listed uses the type default. `ggt_build.py validate` rejects unknown values/keys.
Code: `anim.CountryFill(rings, a, b, line=, flag=, col=, odd=)` (animated, screen space) and `engine.fill_spec(key, rings, line=, flag=, col=, odd=)`
(static map layers) both call `anim.resolve_emphasis`.

| emphasis | look | use for |
|---|---|---|
| `flag` | full flag-texture fill on the map surface (`anim.flag_texture`): own PD flag, relief shading from the map under it, thin light outline, faint shadow | country identity / story beats: people, borders, intros, who-vs-who |
| `glow` | solid glow fill (`anim.glow_fill`), shape reads clearly | size / area beats, area comparisons |
| `mute` | country desaturated + dimmed, thin grey outline (`anim.mute_fill`) | route beats: the line and icon stand out |
| `oddity` | only the oddity region (`odd=True`) gets a glow fill; other countries get a thin outline only, satellite stays visible | why beats |

Defaults by type: `people` = flag, `borders` = flag, `size` = glow, `route` = mute, `why` = oddity.
Flags: Wikimedia Commons official flags (public domain, insignia restriction = no implied endorsement), sha1 in `ggt_template/ASSET_LICENSES.json`.
Pilots: Alaska (people) all flag (Alaska = Russian flag until "signed", then US; Britain/Canada = UK flag); Egypt (size) Egypt + Belgium = glow, Nile ribbon glow;
Spain (why) default oddity (Ceuta + Melilla glow, Spain/Morocco unfilled), overrides L01/L02 intro, L04 Ceuta under Portugal, L11/L12 claims = flag, L08/L09 Ceuta vs Manhattan = glow.

## Declutter rules (user t875u, 2026-11-04 KST) — all types
Place names, person names, distances and sizes on screen are good; cluttered screens are not.
- At most **3 text labels** on screen at once (labels, count-ups, year ticker, typed labels, flip labels, person name tags, connector labels, route counters; subtitles and the series tag are not counted).
- At most **1 big number** per beat (a count-up / ticker / counter, or a label with a digit at size ≥ 56).
- Labels are **1–3 words** (tokens with a letter or digit; `/ + = < ~` don't count). One font (Archivo Black), one style (`text_sprite`: white/yellow fill, dark stroke, slight tilt).
- A label appears while the narration mentions it and is gone by the end of the next narration line at the latest (`STALE`); the hook (L01+L02) and the ending (last two lines) count as one beat each.
- No duplicate badges (same flag twice on screen) and no duplicate labels.
- Template default: `anim.auto_declutter(EL, TL, TOTAL)` (engine.main runs it; Alaska scenes.py calls it) trims stale labels and pops the oldest label out when a new one would break a rule (people and year tickers go last); things that pop in together keep the earlier-defined ones. `python3 scenes.py declutter` prints what it changed.
- Checker (`scenes.py check`, blocking in ggt_build): CLUTTER, NUMBERS, WORDS, STALE, DUPBADGE, DUPLABEL, CHROME (series tag "… · PART N" only in the first 4 s). UNMENTIONED (label words not in the narration) is a warning.
