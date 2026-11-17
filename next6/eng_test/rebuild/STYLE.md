# Shared art + build rules for the e1–e5 rebuild (A1 recipe)

## How A1 actually works (copy this)
- A few Grok hero scenes (A1 used 3: balcony at night, the wall characters, washer + boxes) in one consistent look.
- The *explanations* (CONCRETE vs GYPSUM BOARD cross-section, the law card, the YOU/NEIGHBOR floor plan) were drawn natively in Python/Remotion in the same palette. They are full scenes, not cards pasted over unrelated art.
- Every beat answers one question visually: arrows, ✓/✗ stamps, labelled callouts, counters.
- Characters are objects with faces (wall, washer). The bear (반창곰) appears only in one short reaction cut.

## Grok style block (paste at the end of every prompt)
> Soft matte clay / vinyl-toy 3D render, chunky rounded shapes, simple cute face with big glossy eyes on the object character, pastel palette (cream, mint, mustard yellow, soft sky blue, coral accents), soft diffuse studio light with gentle shadows, clean uncluttered background, shallow depth of field. Vertical 9:16 full-bleed composition. Keep the main subject in the middle third, keep the top 15% simple (sky / wall / plain background), keep the band from 55% to 72% height visually calm (for captions). Absolutely no text, letters, numbers, logos or Hangul anywhere in the image; any labels must be blank.

Note: A1's art is soft clay 3D, not flat vector. The rule above matches A1 as it is. If you want true flat illustration, swap the first sentence for "Flat vector illustration, thick rounded shapes, subtle grain".

## Native graphics (no Grok)
These are drawn with ig.py-style PIL plates plus Remotion widgets in the same palette: stat counters, donut/bar charts, ✓/✗ comparison cards, calendars, thermometers, flow arrows, switch ON/OFF, and labelled callouts (leader line + chip).

## Fixed specs
- 1080×1920 full-bleed. No burned title, no source line.
- Captions are Black Han Sans 64 inside 55–72% height. Nothing in the top 12%.
- 25–35 s. Loudness −17 LUFS, true peak ≤ −1.8 dBTP.
- No end card. The video loops: the last shot returns to frame 0 and the last line flows into the first line.
- The band-aid badge sits top-left (x .155, y .165) in the final scene.
- English narration (Supertonic M1, speed 0.90), AI flag false, 20 localizations, description with the official source plus "Narration: AI voice".
