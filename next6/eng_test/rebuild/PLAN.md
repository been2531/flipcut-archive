# Rebuild plan: e1–e5 (from scratch, A1/B1 recipe) — 2026‑10‑21 KST

The e1–e5 v2s are dropped: their cards were pasted over old Korean art. Do not upload them. Their dirs stay on READY_v2.hold.
Shared rules: ./STYLE.md. Per-episode script, beats and Grok prompts: ./<ep>/STORYBOARD.md.

| Ep | Format | Why | Grok images | Hook (not "In Korea.") | Loop line → first line |
|---|---|---|---|---|---|
| e3-humid | Cartoon | home-safety habit; the 2011 history is told with a native date card, with no geography to map | 3 | "Never pour this into your humidifier." | "And whatever you do," → N1 |
| e5-oyster | Cartoon | food safety, a label on a pack; map of south-coast farms rejected (no official source, story isn't the place) | 4 | "These oysters are raw, but you're not supposed to eat them raw." | "…and check the pack, because" → N1 |
| e2-flu | Cartoon | a health rule; no place/history story | 3 (+1 optional) | "Some people in Korea can get flu medicine covered without a test." | "…see one early. Because" → N1 |
| e1-octopus | Cartoon | object and safety habit; Korea twist is the nickname "octopus" | 4 | "The most dangerous octopus is in your house." | "…Because remember," → N1 |
| e4-heater | Cartoon | appliance safety and a seasonal statistic; refocused on Dec–Jan timing and carelessness so it doesn't repeat e1 | 3 | "Forty-two percent of these fires happen in just two months." | "…when you're done, because" → N1 |

- No map episodes in this batch, so nothing new was built or added to queue.py's Q. Map-zoom stays B1's format; the next map candidates belong to new topics such as voltage, time zones or place names.
- Grok total: 17 required, plus 1 optional (E2-G4). I have not run Grok; the prompts are in each STORYBOARD.md and in GROK_PROMPTS.md.
- All explanations (stats, comparisons, calendars, thermometers, flows) are native Remotion/PIL scenes in the same palette. The Grok images are the hero and scene shots the diagrams are built on.

## Slot proposal (KST, max one per slot, 12:00 / 18:00)
Already queued:
- 10/23 18:00 A1 (loop version)
- 10/24 18:00 B1 (loop version)

The old 10/21–10/23 12:00 slots are dropped; the user already unscheduled them.

The rebuilds need the Grok images first. Once images arrive, each build takes about 1–1.5 h, plus QC.

Rule: earliest-ready episode takes the next free slot, with the queue cutoff at slot − 15 min. Default order if all arrive together:
1. 10/25 12:00 e3-humid (strongest hook, history angle)
2. 10/25 18:00 e5-oyster (seasonal now, Nov–Feb)
3. 10/26 12:00 e2-flu (season already declared; timely)
4. 10/26 18:00 e1-octopus
5. 10/27 18:00 e4-heater (kept a day apart from e1 because both are electrical fire topics)

If images arrive by 10/21 evening, e3/e5 could take 10/22 18:00 and 10/23 12:00 instead.
Still blocked: uploadLimitExceeded on the channel (queue retries every 3 h).

## Before each rebuild renders
- Re-read the official source and confirm every number and age range (flagged in the e2/e4 storyboards).
- QC per ../IMPROVEMENT_LADDER.md checklist.
