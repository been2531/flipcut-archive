# FlipCut improvement ladder (English originals)

Each new episode should be a little better than the previous best (A1 = cartoon, B1 = map), one step at a time, until the format is fully built.
One concrete upgrade per episode, cheap first. Nothing below needs Grok unless it says so.

## Done
- ✅ **Loop ending, no end card** (2026‑10‑21). The 2 s Subscribe/Like/Bell card is gone. The last shot returns to frame 0, and a bridge line leads into line 1:
  - A1: "…keep it clear. Now you know why…" → "In Korea, this wall is made to be kicked."
  - B1: "…what's in your wall? If it's round, that's because…" → "This country rewired 17 million homes."
  - The band-aid count is a small badge at top-left (x .155, y .165). The built-in loopWhip is off, because the matched shot makes the whip a jolt.
- ✅ Full-bleed 9:16, no burned title or source line, captions inside 55–72% height (A1/B1).
- ✅ A1-style native explanation scenes (comparison card, law card, floor plan) as the model for every beat.

## Ranked upgrades (expected retention impact ÷ effort)
| # | Upgrade | Retention impact | Effort | Grok? | First episode to carry it |
|---|---|---|---|---|---|
| 1 | **Hook-first line.** Drop "In Korea," as the opener; lead with the surprising claim or object, and move "Korea" to line 2. | High (first 1–2 s decide swipe-away) | Very low (script) | No | e3 rebuild ("Never pour this into your humidifier.") |
| 2 | **Pattern interrupt at 8–10 s.** A hard visual change at the retention dip: a stamp, a whip to a native diagram, or a 0.4 s freeze with a ding. | High | Low (one cue + SFX) | No | e5 rebuild (cut to the norovirus germs at ~7 s) |
| 3 | **Korea-vs-world comparison card.** One native split card per episode (e.g. KOREA 220 V vs US/JAPAN 100–127 V). Use only with an official source for every country. | High (the channel's differentiator) | Low–medium (sourcing) | No | e2 or a new topic, wherever an official multi-country source exists |
| 4 | **SFX accents on every visual beat.** Stamp, tick, whoosh and click are already in mix.py. Make them consistent (one accent per beat, none over key words) and add 2–3 bespoke sounds (ice crack, steam, switch). | Medium | Very low | No | e1 rebuild |
| 5 | **More motion.** A slow camera push on every plate (min 4% zoom per beat), parallax by splitting a Grok scene into 2 depth layers (fg cut-out + bg), and arrows that draw on with the narration. | Medium | Low–medium | No (layers cut from existing art) | e4 rebuild |
| 6 | **One consistent art style.** Retire the old 3D mascots and Korean-text art. All new hero art uses the A1 clay-toy style block (rebuild/STYLE.md), with the bear only in short reaction cuts. | Medium (channel recognisability) | Medium | **Yes**: 3–4 images per cartoon episode | all e1–e5 rebuilds |
| 7 | **Map episodes: smoother zooms + 3D globe.** Ease every zoom (no linear), cross-dissolve shots with matching map centres, and add a slow globe spin (mapr globe_at with rotation) at the open/close. | Medium (map episodes only) | Medium | No (NASA/Natural Earth) | next map episode after B1 |
| 8 | **Loop ending** | Medium–high (replays count) | Low | No | ✅ done (A1/B1) |

Order to apply:
1. e3 = #1
2. e5 = #1 + #2
3. e2 = + #3 if sourced
4. e1 = + #4
5. e4 = + #5
6. next map episode = #7

From then on, every episode carries all prior upgrades.

## QC checklist: compare each new episode with the previous best
Pull up the new contact sheet next to the previous best: A1 `remake/a1fb/a1_loop_contact.jpg` for cartoon, B1 `remake/b1fb/b1_loop_contact.jpg` for map.

1. **Hook**: line 1 is not "In Korea…", states a surprise within 2 s, and frame 0 is readable as a thumbnail.
2. **Graphic density**: every beat (each ~2–4 s) has an explanation element (✓/✗, arrow, labelled callout, stat, comparison). No beat is "character + captions" only. Count elements per 10 s and aim ≥ A1's count.
3. **Art is the explanation**: no cards pasted over unrelated art, and no Hangul or Korean text anywhere. Run the OCR scan: `remake/hscan/scan.py <mp4> <tag>` must report 0.
4. **Pattern interrupt** present between 7–10 s.
5. **Korea twist** stated clearly. If there is a comparison, every country's figure is officially sourced.
6. **Layout**: full-bleed 1080×1920, nothing in the top 12%, captions inside 55–72%, nothing under the right-side button column (x > .85, y .45–.90).
7. **Motion**: no static plate longer than 2 s, and zooms are eased.
8. **Sound**: one accent per beat, no SFX on top of a key word, BGM ducked under speech.
9. **Loop**: last frame ≈ frame 0 (same plate/framing), the bridge line reads naturally into line 1, and the band-aid badge is visible in the final scene. No end card.
10. **Specs**: 25–35 s, −17 LUFS (±0.5), ≤ −1.8 dBTP, AI flag false, 20 localizations, description has the official source plus "Narration: AI voice".
11. **Better than last**: name the one ladder upgrade this episode adds, and check it is visible in the contact sheet. If it isn't, don't ship.
