# GGT QC rules (all blocking)

> Source of truth: `GGT_UNIFIED_SPEC.md` (precedence user rulings > measured refs > old analysis). Thresholds are read from `ggt_template/refs_metrics.json`, measured **separately for glides and holds**.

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
| HOLD_EMPTY | a hold (not a glide) with no real graphic entrance (scene elements + speech bubbles; scheduler BEATS excluded) | > `hold_no_entrance_max_s` per type, capped at GGT **2.665 s** (borders 2.5, route 1.5) | replaces round-1 STATIC (spec C4/C9). Video twin HOLD_EMPTY_VIDEO at refgate |
| HOLD_ZOOM | camera scale range inside one hold | max/min > **1.22** | USER lesson ah (spec C2); video twin HOLD_ZOOM_VIDEO on hold_ratio_p90 |
| GLIDE | a camera move shorter than the minimum (a snap) | < **0.55 s** | lesson ak / GGT glide grammar (spec C5) |
| WIDE_CLIP | a visible geo anchor leaves the wide framing at any camera state | outside x 85–995, y 180–1360 | lesson ai (spec C7) |
| SPEED | median glide zoom or pan speed below 0.6 × the type's ref glide median (glides only; holds are never sped up) | e.g. size ≥ 8.21 %/s zoom or ≥ 0.083 H/s pan; per type in refs_metrics.json | parent round 2 + spec C6; video twin SPEED at refgate |
| LIVING | a still-on-screen element is frozen (mean abs diff between t0+0.45, mid, t1−0.2, drawn alone at the mid camera) | MAD < **0.05** at 270×480 | lesson al (spec L1–L6) |
| HOLD_DRIFT | hold fully frozen or pan/rot outside GGT band; zoom must stay constant | pan 0.004–0.030 H/s, rot 0.05–0.80 deg/s | t924u |
| ICON_MOTION_MEANING | system icon lacks a semantic motion preset, or uses generic-idle-only (bob/breathe/wiggle with no meaning) | every icon_disc-v1 icon maps to a preset (sail/fly/sun_rays/board/…) | t932u (refs act out meaning) |
| CAM_REACT | an entrance has no camera pan/bearing response within 0.35 s after pop | response ≤ 0.35 s (ref sync ~210–240 ms) | t932u |
| CAM_SMOOTH | camera segment jerk: pan > 0.35 H/s, zoom > 40 %/s, or pan accel > 1.2 H/s² | caps from GGT glide medians × headroom | t932u |
| ICON_QUALITY | not icon_disc-v1: wrong set/container/palette/size-grid, fluent/emoji silhouette, primitive, retired/known-fail (egypt raw_sun), or frozen (with LIVING) | set=lucide, container=circle_disc, grid 65/86/108, palette WHITE/CHAR/RED/ACC | t932u (refs: standardized discs) |
| *(info)* STATIC cam / moving_frac / all-frame medians | reported, never blocking (a still hold is correct) | – | USER lesson ah supersedes round-1 STATIC (spec 4a) |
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
| LEADER | any element asks for a leader line (`leader=True`); `anim.lead` draws none | – | t892u ("글자 밑에 점에서부터 선그어지는거 조잡해") |
| LDOT | a marker dot (`Dot`) within 140 px of visible non-subtitle text (cities are marked with a `Loop` ring, not a dot) | < 140 px | t892u |
| LLINE | an arrow / double-arrow end (tail or head) within 30 px of visible text = a leader in disguise | < 30 px | t892u |
| LDIST | a label's box is more than 60 px from its anchor: the geo point, the `Loop` ring drawn on that point, or the `on()` element box. Labels sit against their graphic or are moved / dropped, never connected | > 60 px | t892u |
| DWELL | a non-subtitle text unit (label, big number, name tag, type label, each year-ticker / flip value, connector tag, route counter) is fully visible for less than max(1.2 s, 0.25 s × words + 0.6 s); pop / grow (0.35 s) / count-up (0.7 × dur) / typing time is excluded | – | t893u ("흐름이 갑자기 너무 빠른 경우 글자 표출했다가 바로 사라지는점") |
| CHURN | in one beat cluster (narration line of the element's start), an exit or ticker change lands < 0.8 s from another text change (changes within 0.15 s count as one swap) | < 0.8 s | t893u |
| META_URL | `http://` or `https://` in meta.json title / description, any localization (validate stage + check.json) | – | uploader gate 2026-11-04 (credits are URL-free; ASSET_LICENSES.json attribution) |
| REGION_MARK | a narrated place/region (episode `places` or auto toponym geo-label) has no geo marker (Loop / CountryFill / FlagFill / OutlineDraw / FillWipe / geo Badge / Person) visible while spoken | missing | t899u ("지역 표시해주는게 없는 경우"); refs mark named places (MOTION.md) |
| BEAT_SYNC | graphic entrance rate below the type median, or keyword-tied entrance sync share within ±80 ms of word onset below 0.70 | rate < per-type `entrances_per_10s` median (refs_metrics.json; scheduler at check, frame-diff at refgate = BEAT_SYNC_VIDEO); sync share < 0.70 | t900u/t901u; spec 3/4 |

## Amateur-look rubric (`check.json.quality.beats`, one row per narration line, 0–5)
- **motion_continuity**: 5 × (0.5 × share of the beat's labels that grow out of a geo point or an `on()` element + 0.5 × camera-move factor). The camera factor is 1.0 if the camera moves during the beat, else 0.6. Origin: t885u ("애니메이션에서 흘러나오지 않고 그냥 뜨는 글자").
- **anchored_text**: 5 × share of labels anchored to a graphic (geo point or `on()` element). Origin: t885u.
- **icon_style**: 5 × share of the beat's props whose `style_family` in ASSET_LICENSES.json is the house style `glossy3d-v1`. Origin: t884u ("아이콘 아마추어 같음"; retired the sun-on-tile prop, regenerated the pyramid and the fence).
- **natural_highlights**: 5 when every static map fill keeps the real terrain (`reveal`, flag texture, outline, glow on country polygons); 1 when a mask is painted over the terrain (the old Nile band). Origin: t884u ("나일 리본 가짜 같음").

## Implementation map
- `anim.rot_check`, `anim.layout_check` (CAPGAP / ZONES / SPACING / EDGE), `anim.size_check`, `anim.declutter_check` (+NAMEDUP), `anim.anchor_check`, `anim.rubric`
- `ggt_build.v_check` (blocking, licence, quality)
- The label anchor API is `on(txt, at)`. Labels grow out of their anchor over 0.35 s and then sit against it (≤ 60 px). Since t892u no leader line and no dot is ever drawn (`anim.lead` draws nothing; `OutlineDraw` has no pen-head dot; `Connector` has no node dots and its label is a tag on the line's midpoint). Route lines / arrows stay (they are graphics), but their ends must not touch text (LLINE).
- `anim.leader_check`, `anim.dwell_check` (= `anim.text_rules_check`, called from `engine.check` and the Alaska checker), `ggt_build.meta_url_audit`.
- `engine.apply_drift` / `ensure_cam_motion` (MOTION.md copy: hold zoom ~10 %/s + micro pan; break stills > threshold (refs_metrics.json)); STATIC uses OF thresholds.
- `anim.snap_to_words`, `anim.region_mark_check`, `anim.beat_sync_check` (t899u/t900u/t901u).
- Scheduler (t893u): `anim.auto_declutter` evicts already-read labels first, then `anim.enforce_dwell` holds a short text longer (up to the STALE limit, never into a CLUTTER / NUMBERS / duplicate slot or a frame where it would be cut — host sets `anim.VIEW[0]`), drops a plain label it still can't make readable, and merges a too-early exit into the cluster's next change. Text is never sped up. `scenes.py declutter` prints the hold / drop / merge-exit log.

- `ggt_template/refmeasure.py`: measures refs (`ref`), recomputes medians and thresholds (`medians`), and gates our built mp4 (`ours`, run by the ggt_build `refgate` stage, blocking). Judgment-only review: `ggt_template/REF_REVIEW_CHECKLIST.md`.
