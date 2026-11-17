# Why GGT and @geoevum look clean (깔끔) and korea-shelters doesn't, plus a measurable style spec
Inputs: `clean_metrics.json` (per-frame stats on 2 fps frames, all normalised to 360 px wide), `sidebyside.jpg` (geoevum | GGT | ours, 6 beat types), `mock/mock_before_after.jpg` (ours now vs re-styled per this spec), `sheets/ours_korea.jpg` (our 1 s contact sheet).

## 1. What the numbers say (and what they don't)
| metric (median over videos) | geoevum | GGT | ours | reading |
|---|---|---|---|---|
| mean lightness L* | 35.9 | 40.7 | 35.9 | we are as dark as geoevum, ~5 L* darker than GGT |
| sea colour (median of sea pixels) | #0B222A (hue 195°, V 16%) | **#194A58 (hue 193°, S 72%, V 35%)** | **#1F4B76 (hue 210°, V 46%)** | our sea is **royal blue**; both references are **teal** |
| land colour | #738454 | #5C6238 | #656B56 | land is fine |
| background chroma C* | 15.0 | 19.4 | 18.5 | fine |
| saturated-accent pixels (C*>45) | 9.4% | 1.0% | 2.2% | geoevum uses big flat flag areas; GGT uses accents sparingly |
| accent hue families per video | 3–6 | 3–8 | 6 | **palette size is NOT the problem** |
| accent hue families per frame (max) | 4–5 | 3–6 | 4 | not the problem either |
| edge density (Canny, 360 px) | 0.094 | 0.041 | 0.061 | mixed; geoevum's big flags are high-contrast but still read clean |
| held-still fraction (30 fps) | 0.12–0.29 | xAi 0.21 / OOl 0.04 | **0.00** | **we never settle** (drift plus pulsing on every frame) |
| visual change events / s | 0.41–0.63 | 0.20–0.42 | **0.75** | **we change things ~2× as often as GGT** |
| distinct render styles in one video | **1** (satellite + flat fills + flags) | 2–3 per 60–90 s | **≈8 in 33 s** (see §2) | **the main difference** |
| font families on screen | 1 (Helvetica-Bold + its italic) | 1–2 (bold sans + caption sans) | 3+ (Poppins, IM Fell serif, UI fonts in phones/cards) | |
| text treatment | white bold sans, soft shadow, no outline | white bold sans + one accent colour (lime ≈#B5D725–#C8F03A), soft shadow | dark stroke + 0.06 tracking, serif titles, pills, stamps | **outlines and tracking read as cheap** |
| vignette / corner-to-centre lightness | light | **corner/centre 0.84** | **0.55** (gt.py postfx vign=0.42) | **our frame edges are muddy** |
| watermark / caption band | — | captions at 0.70H; watermark y≈0.77–0.85H | captions at 0.675H with a 5 px stroke | |

## 2. Why ours looks crude (조잡) (⟲)
1. **Too many styles in 33 s (≈8):** satellite, night slab, illustrated forest, Grok illustration insets, parchment/sepia history mode, a 3D calendar, premium phone UIs, rubber stamps. GGT and geoevum keep **one world** per video.
2. **Never still:** Cam drift=0.025 plus float_px=55, pulsing pins and waving flags mean 0% held frames.
3. **Pile-ups:** at 0:07 there are five layers at once (night slab, dots, pin rain, BigNum and a keyword pill).
4. **Stretched flag texture:** the flag is fitted to the bbox, so the taegeuk is cut off and the north is plain white.
5. **Text:** a clipped curved "SOUTH KOREA" label, a stroke on every text, three font families.
6. **Colour:** a royal-blue sea, a heavy vignette, and Jeju rendered as a blob under the caption line.

## 3. "FlipCut Clean v1" spec (⟲ rewritten; the numbers are the original ones)
**Map grading:** shift the sea hue toward 193°, land saturation ×0.88, value ×1.08+0.02, vignette ≤0.18 (corner/centre ≥0.75).
**Palette:** white, lime #F4FF38, red #E8323C, blue #2F7DF6. At most 2 accents at once and at most 4 per video.
**Layout:**
- A fixed upper-centre title/number slot: white bold sans line 1, lime line 2, soft shadow, no outline, no tracking.
- Captions in Inter 500 at 52 px, y=0.70H, soft shadow, no stroke, 2–5 words.
- At most 3 element types per frame, and only one element animated during holds.

**Shapes:** a flat colour or emblem fill (no stretched flag textures), with a **5 px white outline** and a drop shadow (offset 12 px, blur 14 px, 45% black).
- No inner glows, no hazes, no bevels.
- Points: 2.2 px dots in one colour with a 5 px soft halo at 35%; they never have pins on top.
- Drop or merge small islands that would render as blobs (`minarea`), or fill them consistently.

**Motion:**
- Each beat = **enter (0.2–0.35 s, easeOutCubic/Back ≤6% overshoot) → hold ≥0.8 s still → next**. Aim for **15–25% held-still frames** (geoevum 12–29%, xAi 21%).
- Camera moves 0.6–1.0 s easeInOutCubic with log-zoom and **no idle drift during holds** (drift only between beats, ≤1%/s).
- Visual change events about **0.4–0.5/s** (now 0.75).

**Measurable QC gates** (could be added to qc_gt.py later; nothing changed now):
- sea hue 188–198°
- mean L* 37–44
- vignette ≤0.18
- held-still fraction ≥0.15
- change events/s ≤0.5
- ≤3 element types per frame
- 1 title font family
- 0 outlined text
- 0 clipped labels (OCR the label text; it must match its source string)

## 4. Mock frames (made with read-only imports of mapr3/gt; template and episode untouched)
- `mock/mockA_country.jpg`: the country beat per spec (graded base, Korea flag cut-out with a white outline and a lift shadow, "South Korea" in Nimbus Sans Bold above the shape, "North Korea" secondary, Inter caption without stroke, no props).
- `mock/mockB_number.jpg`: the number beat per spec (focus-dim outside Korea, the 17,103 real shelter points from `data/shelters_2017.npy` as one-colour dots, "17,000" plus lime italic "civil-defense shelters" in the title slot, no pins, no haze, no pill).
- `mock/mock_before_after.jpg`: ours now (0:03, 0:07) next to mock A and mock B.
- Mock A's flag is still fitted to the bbox, so the northern part is plain white. With **emblem fill** (EFFECTS N3, the taegeuk centred on the polylabel point over a flat field), the circle would stay whole. That is the next refinement.
> Note: the box restart at ~14:58 KST lost this file. It was rebuilt at 15:4x KST: the start and end are recovered verbatim from the log, and the middle section (marked ⟲) was rewritten from the same measurements, so its wording may differ from the original.
