# GGT layout and composition study (t882u)

Method: every reference was sampled at 2 fps (every 0.5 s) at 540×960, in `layout/frames/<ref>/f_%04d.jpg`. Frame counts: ref2 71, ref3 158, O96 120, b-2l 176, mB1U 161, v-LJ 189, yMpl 120.
Overview contact sheets: `layout/ov_<ref>.jpg` (made by tools/ovsheet.py).
Key frames were re-extracted at full resolution with a 5 % grid (54 px × 96 px) in `layout/mark/<ref>_<t>.jpg` (made by tools/gridmark.py).
Measurement overlays are in `layout/annot/*.jpg` (made by tools/annot.py). Each overlay shows the safe-area box, the subtitle centre line, measured circles, boxes and gaps, plus a notes panel.
Pixel values are for 1080×1920.

## Measured: references
| item | ref3 (Coggnize) | GGT refs (O96/b-2l/mB1U/v-LJ/yMpl) | ref2 |
|---|---|---|---|
| portrait frame | circle or octagon medallion, greyscale photo, flag behind (Reagan + US flag) | emblem medallion with a big coloured glow halo (≈2× D) and a thin dark ring | photo card |
| portrait D | **21 % W** (225–229 px) at t=34.5; 14.5–20 % elsewhere; hero polygon 39 % W × 23 % H | 12–16 % W | – |
| ring | charcoal, ≈3–4 % of D (12–14 px at 420 px) | dark, ≈1 % W | – |
| name tag | charcoal rounded bar (r≈10), **yellow Title Case**, ≈42 px, tilt ≈ −4°, overlaps the lower ring | Title Case ribbon | – |
| people on screen | ≤ 2 | 1 | 1 |
| person gap (edge-to-edge) | **≈240 px (22 % W)**, with an arrow in the gap | – | – |
| person placement | on or over their own country/side, upper-middle (y 43–47 % H) | over own country | – |
| icon discs | 4–6 % W (45–60 px), gap ≈30 px, shadow offset 4 px / blur 6 | white disc + red ring, 13–16 % W; clusters 6 % W, gap 20–30 px | – |
| props | Pentagon 13 % W, WTC 8 % W, planes 5 % W | ships 9 % W, emoji 7 % W, flags 9–14 % W | – |
| country label | ≈60 px Title Case, 0° tilt, ~49 % H | Title Case ribbon tilted 4–6°, or italic along the country axis (−25…−35°) | – |
| emphasis / number | – | ≈90 px UPPERCASE with glow; big year ≈9 % H | – |
| subtitle | bold white, black stroke, ≈85 px, centre **67 % H**, 1–2 words karaoke | sentence case, ≈46 px, soft shadow, centre **70.5 % H** | – |
| safe area | watermark top-right 7.5 % H, year top-centre 10 % H | content within x 5–95 %, y 8–82 % | – |
| timing | pop-in 0.4–0.6 s with overshoot | pop 0.3–0.5 s | – |
| camera | hero country ≈39 % W × 23 % H, centred (52 %, 50 %) | one country fills 60–80 % W per beat | – |

## Measured: ours, before (v3, commit 234ed82) and after (t880u)
| item | before | after | ref target |
|---|---|---|---|
| portrait frame | cut-out sticker, 8 px black stroke, corner flag badge | **circle medallion**: flag disc behind a greyscale portrait, charcoal ring max(8, 4.5 % D), accent ring max(2, 1.4 % D), soft drop shadow, yellow-on-charcoal Title Case tag at −3° overlapping the ring by 35 % | ref3 medallion |
| portrait size | 230–300 px tall (12–16 % H) | D = **216 px = 20 % W** (range 14–26 %; hero 30–40 %) | 14.5–21 % W |
| person gap | ≈250 px centre-to-centre, the hero pair overlapped | Alexander II ↔ Seward edge gap **644 px**; Stoeckl ↔ Seward **≈424 px**; checker minimum 120 px | ≈240 px |
| placement | bottom-left cluster | Alexander II and Stoeckl over/left of Russia, Seward toward the USA (lower right) | own country |
| edge margin | touched the edge | ≥ 40 px (checker EDGE rule) | 5 % W |
| props | 250–360 px (23–33 % W), free px | tokens S/M/L = **11/15/19 % W** (allowed 9–21 %), 12 px grid, inside the margins (54 px sides, top 192, bottom 1500) | 5–16 % W |
| badges / icons | 80–96 px | badges 6–11 % W, path icons 6–12 % W | 4–9 % W |
| pop-in | 0.25 s, slide-off exit | **0.40 s** pop in, pop out | 0.4–0.6 s |
| subtitle | 72.9 % H | unchanged (between the ref values 67 and 70.5 %; labels are kept out of the caption zone by the checker) | 67–70.5 % |

## Rules derived (implemented in ggt_template/anim.py `LAY`)
1. People = circle medallion (copied from ref3 with our own PD portraits and PD flags). D = 0.20 W; hero 0.30–0.40 W. At most 2 on screen per beat.
2. Each person sits over or adjacent to their own country, within the safe area. The edge-to-edge gap between people is ≥ 120 px (target ≥ 240 px, as in ref3). Frames are ≥ 40 px from the frame edges.
3. Props use only the S/M/L tokens (11/15/19 % W) and snap to a 12 px grid inside margins: 54 px on the sides, 192 px at the top, 1500 px at the bottom. Badges are 6–11 % W; icons are 6–12 % W.
4. Gaps: person↔person ≥ 120 px; any other pair ≥ 48 px. Badge↔badge pairs are exempt (stacked flags).
5. Labels stay out of the caption zone. The country-name flag stays only when no person medallion already shows that flag (pbadge dedupe).
6. Entrance: 0.40 s pop with overshoot; exit is a pop, not a slide.

## Checker (scenes.py / engine check → blocking lines)
- `SPACING a b`: a gap below the minimum in rule 4.
- `EDGE a`: a non-badge object closer than 40 px to the frame edge.
- `SIZE a`: a prop, badge, icon, or medallion size outside its range.
- These rules come on top of the existing OVERLAP / UI / declutter rules.

## Overlays
- `layout/annot/ref3_34.5.jpg`
- `layout/annot/ours_before_1.3.jpg`, `ours_after_1.3.jpg`
- `layout/annot/ours_before_40.5.jpg`, `ours_after_40.5.jpg`
- Side by side (before | after | ref3): `layout/annot/SIDE_people_framing.jpg`, `layout/annot/SIDE_people_placement.jpg`
