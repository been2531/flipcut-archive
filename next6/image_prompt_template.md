# FlipCut talking-object scene — Seedream prompt template

## Standard prompt (fill the {…})
Vertical 9:16, 3D Pixar-style render. The SAME cartoon smartphone character as the attached reference
(black glossy phone body, big round cartoon eyes and mouth on the screen, white gloved hands, white sneakers{, red siren on head}),
{ACTION matching the line, e.g. "holding a plain kraft envelope"}, expression: {EMOTION matching the line: scared / suspicious / alarmed / relieved}.
Setting: dark night room, desk or bedside, warm orange lamp + cool blue rim light, shallow depth of field.
Character centered in the upper-middle of the frame; the bottom 15% is a dark, plain, non-red surface (desk/floor).
No text, no letters, no numbers, no logos, no brand marks, no currency symbols, no real banknotes, no readable screen UI.


## RULE A — Scene 0 (opening) must be a VISUAL TWIST (from 2026-10-17)
- S0 is not a character intro. It shows "what it looks like" vs "what it really is" in one frame, readable in 0.5 s with no text.
  Examples: an octopus whose tentacles are power cords (multitap); an oyster pearl that is really a glowing virus sphere; clean white humidifier mist with glowing germs inside; a glowing warm shot glass while the hand holding it frosts over.
- Prompt S0 with "VISUAL TWIST:" + the reveal, strong single focal point, high contrast, centered upper-middle, nothing busy behind it.
- Generate S0 first; attach S0 as reference for S1–S8 to lock the character.
- The first spoken line over S0 is a short question (≤ 1.6 s), never "나 ○○인데".

## Checklist before use
- Expression matches the narration line.
- Same character + dark night palette; attach the previous scene as image reference.
- Money = plain envelope / generic gold coin; never real banknotes, ₿/$ marks or logos.
- Nothing red behind the bottom 15% (caption keywords are red).
- Zoom monitors/screens: UI must be blurred gibberish, not readable.
- Add 'AI 재현 이미지' label (renderer does this).

## Regeneration log (lessons)
- new-s0: coin came with a ₿ mark -> painted out. Add "no currency symbols" explicitly.
- new-s5: banknotes looked like real US dollars -> blurred; regenerated as s5b with a plain envelope (good).
- s2/s5/s6 first takes: expression didn't match the line -> regenerated (s2b suspicious + magnifier, s5b scared, s6b alarmed).
- Different phone styles between scenes (s6) -> attach a previous scene as reference to lock the character.
- Reference images carry over props (the red siren from s3 appeared on s5b/s6b) — fine when intended; say "no siren" if not.
- Higgsfield web: the Unlimited toggle resets after each generation — re-enable it every time to avoid spending credits. Location (2026-10-17): bottom prompt bar, far right of the settings row after '– 1/4 +', just left of 생성하기; click the switch itself (not the label). ON = button reads 'UNLIMITED'; OFF = '생성하기 ✦ 1'. Works at 4K. Generate only when the button reads UNLIMITED.
- parcel P1/P4/P5: "bottom 15% dark non-red surface" still gave red/red-tinted desks -> graded in Python. Say "bottom area: dark navy desk" and never mention percentages.
- momphone MP0-MP8 (10/16): all usable as-is. MP0 got alarm-clock bells on the phone head and MP3 swapped the hook for a magnifier (prop drift from ref new-s2b). Not blocking; name the props you do NOT want ("no bells, no magnifier") when it matters.
- mask/tentstove (10/16): all 18 usable. KM0 bathtub foam made the bottom bright -> build applies a navy gradient to the bottom 30% of every plate (grade() in build_mask/tentstove_tall.sh). KM8 needed cy 0.45 so the head is not cut. KT6 "switched off" stove: window only half-dark; OK. Box note: never run two Supertonic jobs at once (thread thrash, 30+ min vs 66 s).
- hotpack HO0-HO8 (10/17, Higgsfield Seedream 4.5 Unlimited 4K): all usable. HO1 drew literal flames (not "heat waves") — say "heat shimmer, no fire". HO5 "arms crossed in front of a bare forearm" gave a fist hovering over its head (reads like a punch). HO6 pillow got a cartoon face (prop personification) — say "plain pillow, no face". HO7 glowing heating pad sat right behind the caption -> per-plate stronger navy grade in build (GR={7:(0.68,0.80,0.14)}); prompt glowing props into the upper half, never the bottom third.
- multitap MU0-MU8 (10/17, **Grok Imagine** with MU0 as reference, 1008x1792): Grok keeps the reference composition almost fixed — MU0/1/4/6 were the same shot (octopus centred, heater left, empty navy rug filling the lower half). Fixed in edit with per-plate zoom/centre crops (BOX in build_multitap_heater_tall.sh) + varied Ken Burns. For Grok, write every scene prompt with an explicit different camera distance/angle AND a setting change (e.g. "extreme close-up on the face", "low angle from the floor", "wide shot by the front door"). The character read more "octopus" than "power strip" — ask for "visible socket holes on its body" next time.
- (Grok via the agent GenerateImage tool, 10/17): ignored aspect_ratio 9:16 (always 1024x576) and the files were not reachable from Shell — unusable for FlipCut; use grok.com Imagine directly or Higgsfield.
