# E2 — "Flu medicine, no test needed" (cartoon)
Format: cartoon narration (health rule; no geography).
Source: KDCA influenza epidemic advisory, 2026‑09‑11.
- Flu season was declared on 2026‑09‑11.
- During the season, high-risk patients get flu antivirals covered by national health insurance based on suspected symptoms, without a test result.
- Suspected flu = fever ≥ 38 °C plus cough or sore throat.
- The doctor decides.
- Before rendering, copy the exact high-risk age ranges from the advisory (e.g. children's age band, 65+) into card N4.

Target ≈ 29 s. Band-aids ×0.

## Script (loop)
- N1: Some people in Korea can get flu medicine covered [[without a test]].
- N2: The rule switches on when flu season is declared. This year: [[September eleventh]].
- N3: If you're high-risk, health insurance covers flu [[antivirals]] based on suspected symptoms.
- N4: High-risk means kids, pregnant women, people [[sixty-five and older]], and people with chronic illness.
- N5: Suspected flu means a fever of [[thirty-eight degrees]] or more, plus a cough or sore throat.
- N6: The doctor still decides, so see one [[early]]. Because
- (loop → N1)

## Beats
| t | Visual | Explains |
|---|---|---|
| 0–3.5 | **G1** feverish thermometer character in bed. Native split card "TEST ✗ → SYMPTOMS ✓" builds over it with stamps. | hook |
| 3.5–7.5 | Native big wall switch flips ON. A calendar page (native) flips to SEP 11 with a ripple. | trigger + date |
| 7.5–12 | **G2** clinic counter with a pill-box character. Native flow arrows: HIGH-RISK → SYMPTOMS → ANTIVIRALS → COVERED ✓. | the rule |
| 12–17.5 | **G3** four clay figures (child, pregnant woman, grandparent, person with inhaler); a native chip pops on each as it is named. | who |
| 17.5–22.5 | Native thermometer rises to 38 °C, then "+" and two icons "COUGH" / "SORE THROAT" joined by an OR bracket. | definition |
| 22.5–26 | **G2** doctor desk; native "DOCTOR DECIDES" callout plus a clock "EARLY". | caveat |
| 26–29 | Loop to **G1** frame 0; badge ×0. | loop |

## Grok prompts (4) — add the STYLE block
- **E2-G1 (hero)**: A cute glass thermometer character lying in a small bed under a pastel quilt, red-cheeked and feverish, with a hot-water bottle and a box of tissues on the nightstand. Cozy bedroom in early autumn.
- **E2-G2 (clinic)**: A friendly small clinic counter. A cute pill-box character with two capsules peeking out stands on the counter next to a stethoscope, and a doctor's white coat hangs on a hook. Bright, clean, reassuring.
- **E2-G3 (high-risk group)**: A line-up of four cute clay figures on a plain mint background, evenly spaced left to right: a small child with a scarf, a pregnant woman, a grandparent with a cane, and an adult holding an inhaler. All are friendly, with space above each head for labels.
- **E2-G4 (optional)**: A doctor's desk from the patient's view, with a stethoscope, a blank clipboard and a wall clock. Use it only if the G2 reuse feels repetitive.
