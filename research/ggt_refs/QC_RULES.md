# GGT QC rules (all blocking)

`scenes.py check` prints one line per issue. `ggt_build.py` writes them to `ggt/check.json`.
**Every line is blocking.** The only exception: an OVERLAP between two elements listed together in `episode.json check_ignore`.
The licence audit runs at validate time and again inside the check stage (LICENCE lines).
`check.json.quality` holds the per-beat amateur-look rubric.
This file is the single list. To add a rule: implement it in `ggt_template/anim.py` (shared) and add one row here with its origin.

| rule | fails when | threshold | origin |
|---|---|---|---|
| CUT | a box touches the frame edge | < 8 px | v1 template |
| OVERLAP | two labels/props/subtitles overlap | > 4 % of the smaller box | v1 template |
| UI | a label/prop sits under the YouTube UI | y > 1500, or x > 990 & y > 880 | v1 template (Shorts UI) |
| STATIC | no camera move and no new element | > 3.0 s | refs: new visual every 2–3 s (ANIMATION.md) |
| CLUTTER | text labels on screen | > 3 | t875u |
| NUMBERS | big numbers on screen | > 1 | t875u |
| WORDS | words in one label | > 3 | t875u |
| STALE | a label outlives the end of the next narration line | – | t875u |
| DUPBADGE / DUPLABEL | the same flag/label twice on screen | – | t875u |
| CHROME | series title still visible | b > 2.5 s | t875u, tightened by t885u ("title badge only briefly at the start") |
| ROT | any non-subtitle text drawn with a rotation | ≠ 0° | t881u ("자막 이외의 글자들도 괜히 다 기울이지 말고") |
| CAPGAP | any element close to the subtitle box | < 77 px (4 % H) | t881u ("자막과 거리가 너무 가까우면 답답") |
| SPACING | people too close; other objects too close | people < 120 px, others < 48 px | t880u ("너무 붙여서 하면 답답"); ref3 measured gap ≈ 240 px (LAYOUT.md) |
| EDGE | a person/prop/inset too close to the frame edge | < 40 px | t880u; refs keep content inside 5–95 % W |
| SIZE | an element outside its size range | props 9–21 % W, badges 6–11 %, icons 6–12 %, people 14–26 %, hero 30–40 % | t880u ("아이콘…크기 조절"); ref measurements (LAYOUT.md) |
| NAMEDUP | a label repeats the name on an on-screen person tag; auto_declutter also skips such labels | – | t883 (follow-up: duplicate 'W. SEWARD') |
| ANCHOR | a non-subtitle label with a fixed screen anchor (floating), or an `on()` target that is not on screen | – | t885u ("모든 라벨은 그래픽에서 나와야") |
| ZONES | non-subtitle text in all 3 vertical zones of the content area (192–1500 px split in 3) at once | ≥ 3 zones | t885u ("상단/중간/하단에 흩어진 글자"); ref OCR measurement (LAYOUT.md §Text clusters) |
| LICENCE | an asset missing from ASSET_LICENSES.json, a changed sha1, a non-commercial asset, or a missing credit | – | t868u licence audit |
| AMATEUR | any rubric score below the minimum | < 3 / 5 | t884u/t885u (rubric below) |

## Amateur-look rubric (`check.json.quality.beats`, one row per narration line, 0–5)
- **motion_continuity**: 5 × (0.5 × share of the beat's labels that grow out of a geo point or an `on()` element + 0.5 × camera-move factor). The camera factor is 1.0 if the camera moves during the beat, else 0.6. Origin: t885u ("애니메이션에서 흘러나오지 않고 그냥 뜨는 글자").
- **anchored_text**: 5 × share of labels anchored to a graphic (geo point or `on()` element). Origin: t885u.
- **icon_style**: 5 × share of the beat's props whose `style_family` in ASSET_LICENSES.json is the house style `glossy3d-v1`. Origin: t884u ("아이콘 아마추어 같음"; retired the sun-on-tile prop, regenerated the pyramid and the fence).
- **natural_highlights**: 5 when every static map fill keeps the real terrain (`reveal`, flag texture, outline, glow on country polygons); 1 when a mask is painted over the terrain (the old Nile band). Origin: t884u ("나일 리본 가짜 같음").

## Implementation map
- `anim.rot_check`, `anim.layout_check` (CAPGAP / ZONES / SPACING / EDGE), `anim.size_check`, `anim.declutter_check` (+NAMEDUP), `anim.anchor_check`, `anim.rubric`
- `ggt_build.v_check` (blocking, licence, quality)
- The label anchor API is `on(txt, at)`. Labels grow out of their anchor over 0.35 s, and a thin leader line is drawn when the label sits more than 90 px away (`anim.lead`).
