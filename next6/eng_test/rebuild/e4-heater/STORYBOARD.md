# E4 — "42% of these fires happen in two months" (cartoon)
Format: cartoon narration (appliance safety plus a seasonal statistic).
To stay distinct from E1, E4 drops the octopus/strip angle completely and focuses on timing (Dec–Jan) and carelessness.
Source: Ministry of the Interior and Safety, 2023‑12‑01, using National Fire Agency fire data (2018–2022). Figures: 2,390 fires from electric heating appliances (heaters 1,211, heating pads 1,179), 42% in December–January, carelessness 45%, electrical 31%, mechanical 19%. Re-check every figure against the MOIS release before rendering.
Target ≈ 28 s. Band-aids ×1 (the bear).

## Script (loop)
- N1: [[Forty-two percent]] of these fires happen in just two months.
- N2: Korea counted [[2,390]] fires from electric heaters and heating pads in five years.
- N3: December and [[January]] are the peak.
- N4: The top cause wasn't a broken heater. It was [[carelessness]], forty-five percent.
- N5: Like leaving it on and [[walking away]].
- N6: Electrical faults came [[second]].
- N7: So switch it [[off]] when you leave and when you're done, because
- (loop → N1)

## Beats
| t | Visual | Explains |
|---|---|---|
| 0–3 | **G1** winter room, glowing heater, heating pad on the bed. Native "42%" giant counter. A 12-month ring calendar (native) with DEC+JAN segments filling red. | hook stat |
| 3–8 | Native stacked bar 2,390 = HEATERS 1,211 + HEATING PADS 1,179, each drawn as a clay-style icon. | scale |
| 8–11 | Native 12-month bar chart, DEC and JAN bars rise and glow; "42%" bracket. | seasonality |
| 11–16 | **G2** empty room, heater left on, door ajar, slippers gone. Native cause bars: CARELESSNESS 45 / ELECTRICAL 31 / MECHANICAL 19, with the first bar stamped. | cause |
| 16–18 | Short bear reaction cut (existing 반창곰 asset, P10 + band-aid). | emotion |
| 18–20 | Native cause chart, ELECTRICAL 31 highlighted. | second cause |
| 20–25 | **G3** paw switches the heater off; native "OFF" chip, a ✓ stamp and two condition chips "LEAVING" / "DONE". | the habit |
| 25–28 | Loop to the **G1** frame-0 framing; band-aid badge ×1. | loop |

## Grok prompts (3) — add the STYLE block
- **E4-G1 (hero)**: A cozy winter bedroom at night with frost on the window. A cute electric fan heater character glows warm orange next to the bed, and an electric heating pad with a sleepy face lies on the mattress. The room is softly lit by the heater only.
- **E4-G2 (walked away)**: The same cozy room but empty. The heater is still glowing and its face looks worried. The door is half open with light from the hallway, a coat is missing from its hook, and slippers are gone from the floor.
- **E4-G3 (switch off)**: A close-up of the heater's top panel with a large round power button and no symbols. A soft round bear paw presses it, and the heater's face is relieved and smiling.
