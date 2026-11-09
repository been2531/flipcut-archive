# GGT template (GlobeFlip map Shorts)
Build: `python3 ggt_build.py build <slug>`. Exit 0 = every stage ok. Stages: validate → tts → check → render → mix → mux → sheet → layout → package → cleanup. It writes `country/<slug>/ggt/build_summary.json`.
AI-written inputs in `country/<slug>/`: `ggt/episode.json` (variant, props, check_ignore), `ggt/lines.json`, `ggt/FACTCHECK.json` (lines_sha must match), `ggt/scenes.py` (choreography using engine.py), `meta.json` (24 localizations, no thumbnail_file).
Engine defaults (v2, 2026-11-04, from research/ggt_refs/COMPARE.md):
- `apply_drift()`: every camera hold becomes a slow pull-back (4.5 %/s, max 14 % per hold), so the frame never freezes.
- `hook_flyin(HV)`: fly in from 1.7× wider during 0-1 s. `cover_t` is the landing frame (+0.15 s).
- Captions sit at `CAP_Y=1400` (out of the Shorts title/button overlay).
- `tail=0.6` s after the last word (loop).
- Checker (`scenes.py check`) blocks on CUT, OVERLAP, UI (bbox below y=1500 or in the right button column), and STATIC (>3 s with no camera change or new element).
Imagery: NASA Blue Marble + Natural Earth (public domain), or EOX s2cloudless **2016** (CC BY 4.0, credit in the description). Never Esri, Google, or EOX 2018+.

## v3 anim kit (2026-11-04) — `anim.py`, on by default
Shared by engine.py and the Alaska equirect renderer. Catalogue + ref timestamps: research/ggt_refs/anim/ANIMATION.md;
per-type structure: research/ggt_refs/TYPES.md. `episode.json` now needs `"type"` (size|people|borders|why|route) and may
carry `"anim": {...}` overrides of `anim.CFG` (e.g. `"beats": 0` disables the beat scheduler, `"motion_blur": false`).
- Defaults for every sprite: spring pop 0→110→100 % in 0.25 s (+motion blur), pop-out 0.18 s, breathing 1.2 %, beat bumps.
- People: `Person(src|'cartoon:kind', anchor, a, b, h, flag=, name=, bubble=(text,t0,t1), exit='slide'|'pop')`, `Hero`, `Inset(hex_at=, crop=)`,
  `FlipLabel([(t,text)...])`, `Connector(p0,p1,a,b,label='$7.2M')`, `DoubleArrow`, `FacingPair`. PD portraits only:
  `episode.json.people[]` + `FACTCHECK.portraits{name:{license,page,...}}` (validator blocks otherwise).
- Fills/lines: `FillWipe(rings,a,b,col,angle=)`, `OutlineDraw`, `FlagFill(rings,flag,a,b[,km=True,anchor=])`, `Shape(...); EL[-1]['drop']=0.55`.
- Numbers/text: `CountUp(v0,v1,fmt,anchor,a,b,dur)`, `YearTicker([(t,year)...],anchor,a,b)`, `TypeLabel`.
- Routes (type 5): `PathProp('ship'|'plane'|'walker'|'tank'|PIL image, [(lon,lat)...], a, b, td, counter=dict(v0,v1,fmt,anchor,size,step))`.
- Borders (type 3): `InvasionArrow([(lon,lat)...],a,b)`, `YearTicker`, `FillWipe` per year, `CountUp` for km²/%.
- Transitions: `Flash(t)`, `Whip(t)`, `Carry(sprite|text, anc0, anc1, a, b, t0)`.
- Layers: 'under' (fills, below labels) / 'over' (stickers) / 'top' (flash, whip). Checker includes people, counters, insets.

## Licences
Every asset must be listed in `ASSET_LICENSES.json` (sha1, source URL, licence, attribution; human copy in `ASSET_LICENSES.md`). `validate` fails on any unlisted/changed/non-commercial asset, any maps3 layer from an unlisted source, or a missing required credit (EOX CC BY 4.0, "AI voice") in meta.json descriptions.

## Fill emphasis
Country fills follow the beat: `flag` (identity/story/intro/who-vs-who), `glow` (size/area), `mute` (route), `oddity` (why: only the odd region glows). Defaults by `type`; per-beat overrides in `episode.json` `"emphasis"`. Use `CountryFill` / `fill_spec`. See research/ggt_refs/TYPES.md.

## Declutter (t875u)
`anim.auto_declutter` runs before check/render: a label lives at most to the end of the next narration line; a new label pops the oldest one out when there would be >3 labels, >1 big number, or a duplicate label/badge. The checker (`scenes.py check`) fails CLUTTER / NUMBERS / WORDS (>3 words) / STALE / DUPBADGE / DUPLABEL / CHROME. One font (Archivo Black) and one style (`text_sprite`). See research/ggt_refs/TYPES.md.

## Layout system (t880u, from research/ggt_refs/LAYOUT.md)
- People are circle medallions (`anim.medallion_sprite`). Each has a flag disc behind a greyscale PD portrait, a charcoal ring, an accent ring, a soft shadow and a yellow-on-charcoal Title Case name tag.
  - D = 0.20 W (`LAY['person_d']`); hero 0.30–0.40 W.
  - `CFG['person_style']='sticker'` restores the old look.
- Place each person over or next to their own country, at most 2 per beat.
- Prop sizes: `w='S'|'M'|'L'` gives 11/15/19 % W. Legacy pixel values are mapped to a token.
  - Screen anchors snap to a 12 px grid inside the margins: 54 px on the sides, top 192, bottom 1500.
- `check` adds blocking rules:
  - `SPACING`: person↔person ≥ 120 px, other pairs ≥ 48 px.
  - `EDGE`: ≥ 40 px from the frame edges.
  - `SIZE`: props 9–21 % W, badges 6–11 %, icons 6–12 %, people 14–26 % (hero 30–40 %).

## Text anchoring, QC (t881u–t885u)
- All non-subtitle text is upright (0°). Name tags and every `rot=` default are 0. Any rotated text sprite fails the ROT check.
- Labels hang on a graphic: `geo(...)` or `on('<element txt>', at)`. They grow out of it (0.35 s) and sit against it: box ≤ 60 px from the point, its `Loop` ring or the `on()` element (LDIST).
  - t892u: no leader lines, no dot under/near text (LEADER / LDOT), no arrow end touching text (LLINE). Mark cities with `Loop`, not `Dot`.
  - t893u: every non-subtitle text stays fully visible ≥ max(1.2 s, 0.25 s/word + 0.6 s) (DWELL) and a beat cluster changes text at most once per 0.8 s (CHURN). `auto_declutter` → `enforce_dwell` holds, drops or merges automatically; check `scenes.py declutter`.
  - meta.json titles/descriptions are URL-free (META_URL, blocking); paste the attribution text from ASSET_LICENSES.json.
  - One text cluster per beat (ZONES).
  - Series title only at the start (≤ 2.5 s; 2.4 s so its 7 words pass DWELL).
- Natural river highlight: fill colour `'reveal'` (`engine.river_reveal`), with no painted band.
- All rules are blocking, and `check.json.quality` holds the per-beat amateur-look rubric. Full list with origins: `research/ggt_refs/QC_RULES.md`.

## Factory modules
One map factory, many playlists: see `FACTORY.md` and `modules/`. A new episode is a data file plus a hook→build→twist→close beat file.
