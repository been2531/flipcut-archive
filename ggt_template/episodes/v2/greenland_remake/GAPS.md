# Gaps — Greenland remake vs oTTBp0g4eXw

Compare sheet: `ggt_template/episodes/v2/greenland_remake/compare.jpg`
(12 pairs, left side is an ffmpeg frame of the reference).

Shot list: `SHOTS.md`. The reference is 80.8 s. Ours is 37.4 s and follows the
same order: wide opener, Denmark, the red island, 985, 1261, the three
kingdoms, 1814, Greenland kept, 2009, the wide hold.

## Close

- 2 s: Denmark filled and labelled on a tight map.
- 4 s: Greenland red, with a Denmark callout while Iceland sits between them.
- 36 s: a large 1261 with Norway in blue.
- 42 s: Norway blue, Sweden yellow, Denmark red, each named.
- 78 s: a red Greenland cutout with a white rim, Europe and Africa in the same frame, Denmark small at the edge.

## Still open

- Their island has a face, arms and a mood that changes (worried, happy, left
  behind). We do not draw that character.
- 8–22 s and 24–32 s are Viking and Inuit scenes, including a snow insert and
  orange settlement dots. We keep one ship on the southwest coast for 985 and
  skip the rest.
- 54–62 s is a titled “Napoleonic Wars” card, then the three colours cracking,
  with fire and crowns. We show the year 1814 and a short colour wipe.
- 66–68 s gives Iceland a flag and “1944 — Independent”, and names the Faroes.
  We do not.
- 36 s writes “1261” so large it runs off the left edge on purpose. Our numeral
  is fitted inside the frame.
- The 78 s cutout is their cartoon, scaled by eye. Ours is a `compare` with
  `fit`, so the silhouette is the real coast (fjords and all) rather than a
  simplified shape.
- The opening wide shot (0.4 s) still has Greenland in the upper left. At 2 s
  ours is already tighter on Europe and Africa, so that corner is out of frame.
- No narration audio. The silent timeline comes from
  `python3 episodes/v2/build_remakes.py`.
