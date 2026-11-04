# Animation technique catalogue — refs vs GlobeFlip (2026-11-04 KST)

Sources analysed (frame strips 10 fps around local-change peaks, `strips_*.jpg`; 1 fps sheets `../sheet_*.jpg`; `events.json`):
- GeoGlobeTales (5): O96MiXxXz6k, b-2lOYwi9q8, mB1U5W8nwTg, v-LJaB8y438, yMplWGXdA3Q
- ref2 Coggnize "Why Does Pakistan Have Horrible Geography?" (sBbMTPhw91U, 16.2M views, 36 s)
- ref3 Coggnize "Why The US Created The TALIBAN & Fought Them Later?" (Fbc6mTjcDqg, 188.7K views, 79 s)
- ours v2: Alaska / Spain / Egypt

Rule (user t869u/t870u): copy each technique faithfully; add an upgrade only where it is clearly better. Our own assets only
(no frames, art, sounds or footage from these videos). Primitive names refer to `ggt_template/anim.py` (+ engine.py).

## Beat density
| video | local events / 10 s | median gap | p90 gap | max gap |
|---|---|---|---|---|
| GGT O96 | 3.2 | 0.95 s | 5.8 s | 21.4 s |
| GGT b-2l | 2.5 | 1.2 s | 9.9 s | 13.0 s |
| GGT mB1U | 3.5 | 1.7 s | 6.4 s | 15.8 s |
| GGT v-LJ | 1.4 | 6.5 s | 13.8 s | 29.3 s |
| GGT yMpl | 2.2 | 4.65 s | 8.75 s | 12.8 s |
| ref2 Pakistan | 1.7 (+13 hard changes) | 3.8 s | 6.3 s | 7.7 s |
| ref3 Taliban | 1.1 (+18 hard changes) | 2.05 s | 21.5 s | 28.4 s |
| ours v2 Alaska | 3.5 (1 hard change) | 0.9 s | 6.5 s | 11.6 s |
| ours v2 Spain | 5.0 (10) | 1.15 s | 5.1 s | 8.8 s |

Reading: the detector counts *small* pops well (ours score high) but the refs' events are bigger: full-country fills, flag
textures, people stickers, flash/whip transitions, a new hard change every 3–6 s. Our v2 was "busy but small": many little
label pops on a map that otherwise sat still. Long gaps in ours (6–12 s) were exactly the holds the user called static.

## Catalogue (ref timestamp → what happens → our primitive: COPY / UPGRADE or KEPT)
1. **Pop-in with overshoot** — all refs; ref3 0.4–0.6 s person sticker 0→~110→100 % in ~6 frames. → `anim.env` / `back_spring`
   (default for every label, prop, badge, sticker). COPY 0→110→100 % in 0.25 s. UPGRADE: zero velocity at the peak (no kink) +
   3-tap motion blur on the fast frames. Pop-out mirrors it (100→108→0 in 0.18 s) instead of a fade.
2. **Idle breathing / bob** — ref3 people stickers breathe a few % while held; GGT props bob. → `anim.breathe` on all sprites
   (1.2 %), people 2 % bottom-anchored. COPY. UPGRADE: bottom anchor, so shoulders stay planted and the head rises.
3. **Flag-textured country fill** — ref2 4.3 s (India), 19.9 s (Afghanistan), 23.7 s (Iran), 26.0–26.8 s (Pakistan grows), with a
   glowing border. → `FlagFill`. KEPT as the ref does it (grow from centre + glow); only fix: flag fitted to the on-screen part.
4. **Fill wipe / outline draw** — GGT mB1U 77.7 s (Bolivia fill), O96 57.2 s colour sweep; ref3 country fills turn red. →
   `FillWipe`, `OutlineDraw`. COPY. UPGRADE: soft 40 px front with a bright leading edge that settles into the outline.
5. **Dashed route / boundary draw** — O96 22.8–24.0 s and 30.3–31.2 s (Wallace line dashes draw on), ref2 31–34 s (sea lanes),
   ref3 33.8 s (dotted arc). → `PathProp(trail='dash'|'solid')`. COPY. UPGRADE: eased progress (route head matches camera ease).
6. **Object travelling a path** — GGT mB1U 21.0–21.5 s ships popping/sailing across the Atlantic. → `PathProp(icon)` with our
   vector ship/plane/walker/tank icons; heading-aligned + banks into turns. Counter tied to progress (`counter=`) for type 5.
7. **Number count-up / big number pop** — ref2 31–34 s giant glowing "60%"; GGT size beats. → `CountUp`. COPY. UPGRADE: ease-out-expo
   so it lands on the spoken value + landing punch + ding SFX (our synthesized SFX, mixkit.py).
8. **Year badge** — ref3 5.1 s "1979" pill at the top, later "2001". → `YearTicker`. COPY. UPGRADE: odometer roll per digit.
9. **Label typed / label pop** — O96 31.6–32.0 s "Biological Boundary" typed letter by letter. → `TypeLabel` (KEPT, ~22 cps + tick SFX).
10. **People stickers** (ref3, see below) → `Person`, `Inset`, `FlipLabel`, `Connector`, `DoubleArrow`, `FacingPair`, `Hero`.
11. **White flash / colour flash transition** — ref3 66.8–67.2 s white-hot flash into the next scene; ref2 4.0–4.2 s full-frame tint;
    GGT mB1U 0.6–0.9 s white sweep on the opening globe. → `Flash`. COPY. UPGRADE: diagonal band peaking on the cut + whoosh SFX.
12. **Radial whip / zoom-blur cut** — ref2 12.0–12.2 s and 16.1–16.3 s. → `Whip` (KEPT as is).
13. **Real-size drop** — GGT mB1U 11.6–12.8 s Chile's length laid over Europe. → engine `Shape(...)` + `drop=` (falls in, lands with a
    squash) and `FlagFill(km=True)` for flag-textured true-size shapes.
14. **Carry-over between scenes** — GGT keep the country/label while the camera flies (mB1U 5.4–6.6 s "Chile" label morphs into the
    coast-length text). → `Carry` (arc + motion blur + micro-bounce). Use sparingly.
15. **Map always moving** — every ref; GGT holds still drift. → engine `apply_drift` (v2) kept; v3 adds 6 % parallax for stickers.
16. **Beat every ~1.5–2 s on words** — refs' median gap 1–2 s. → beat scheduler (`schedule_beats` → `anim.auto_beats`): fills any
    gap > 1.8 s with a word-onset emphasis bump on what's on screen (+ quiet tick). Not in the refs; added because ours had holds.
17. Not copied: page-curl old-map transition (mB1U 20.3–20.8 s) and illustrated AI scene inserts (mB1U 32.7–33.9 s) — need new art
    per episode; cartoon country characters (mB1U 77.7 s) — possible later with `cartoon_sprite`.

## ref3 characters (Coggnize)
- **Look:** desaturated head-and-shoulders photo cut-outs with a thick black outline and soft drop shadow (sticker); round flag badge
  at bottom right; size ~1/6–1/5 of frame height; placed *on* the country they belong to. Groups appear as circular insets with a
  thick ring (40–55 s: three portraits in circles over Afghanistan; at 54.6–55.0 s the circles change shape — hexagon-ish).
- **When:** whenever a person/group is named; ~50 % of the runtime has at least one face. Intro (0–2 s): big desaturated figures
  (~1/3 height) over a red country with the flag behind, slow zoom.
- **What they do:** pop in (0.25 s overshoot), breathe while held, exit by sliding off the bottom or popping out; name labels flip to
  the next name; a yellow line connects a person to the map/badge and a money label travels along it; two people face each other
  with a double arrow; speech bubbles are rare.
- **Map link:** sticker anchored to the country (moves with the map), connectors to places, insets parked over the region.
- **Ours:** `Person` (PD photo or our `cartoon:` figure, B/W, distance-field stroke, 2-layer shadow, flag badge, bubble, slide-out),
  `Inset(hex_at=)`, `FlipLabel`, `Connector(label=)`, `DoubleArrow`/`FacingPair`, `Hero(flag wave)`. Only verifiably PD portraits
  (pre-1929; LoC/NARA/Commons PD), source + licence in FACTCHECK.json `portraits`; validator blocks a build without it.

## Where ours were static (v2) → v3 fix
- Alaska: 11.6 s max gap; L07–L08 (signing → folly) held one map with 3 labels → now Stoeckl + Seward facing pair, double arrow,
  $7.2M money connector, flip label; hook has Alexander II + Seward stickers; L13 portrait insets morph to hexagons.
- Spain: L03–L05 dates were static labels → YearTicker roll 1497→1415→1580; L08–L09 → flash, Ceuta fill wipe + outline, 18.5 km²
  count-up, Manhattan drops in; L11–L12 → Morocco/Spain flag fills (ref2 style); whip into Melilla.
- Egypt: numbers were static labels → count-ups (95 %, 100M, 51 mm, 33,000 km², 1,000,000 km²); Nile route now has a ship with a
  0→1,500 km counter; Egypt fill wipes + outline draws; Belgium shows as a flag-textured true-size shape; 2 flashes.
