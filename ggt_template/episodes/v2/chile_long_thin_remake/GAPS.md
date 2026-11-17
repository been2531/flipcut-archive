# Gaps — Chile long-and-thin remake

Reference: GeoGlobeTales `mB1U5W8nwTg` ("Why Chile Is So Long & So Thin", 80.6 s).
YouTube download was blocked, so the shot list comes from the 1.5 s contact sheet
in `next6/eng_test/research1021/ggt/sheets/mB1U5W8nwTg.jpg`, the transcript in
`next6/eng_test/research1021/ggt/tx/mB1U5W8nwTg.txt`, and `research/ggt_refs/measure.json`.
Comparison: `compare.jpg` (12 pairs). Narration is a silent authored timeline
(`python3 episodes/v2/build_shape_remakes.py`); Supertonic was not on this machine.

## Shot list (ffmpeg, 1 fps, `ref_mB1U5W8nwTg.mp4`, 80.6 s, 360×640)

0–1 tilted world card. 2–5 Chile in red, named. 6 the word LOOOONG bent along the country. 7–8 pull toward the Atlantic. 9–13 Chile's own outline laid from London to Baghdad, with a measure reading 4,105 km / 2,551 mi. 14–15 back on Chile, the narrow waist. 16 "15th century". 17–19 parchment. 20–21 smileys, "Europeans arrived". 22–32 the beach illustration (ships, soldiers, "we live here"). 33–35 back to the map. 36–42 Spain red / Portugal green. 43 magnifier on the flag. 44–47 flags on terrain. 48–53 the Andes, Pacific labelled, Chile squeezed. 54–61 the country grows south along the range. 62–70 the northern war, Peru and Bolivia. 71–80 Bolivia's face, Chile keeps the coast.

## What matches

- The country is filled and named, then a length is counted up beside an
  offshore measure instead of popping a finished number.
- London to Baghdad carries the reference's own on-screen figure, 4,105 km / 2,551 mi, and Chile's outline is transplanted so its north sits on London and its south on Baghdad.
- The narrow waist is its own shot with a counted 90 km.
- People enter on the land, hold, and leave; they are not pinned to the frame
  edge when the camera flies away.
- A warship rides a sea route that stays in the water and arrives off Chile.
- Spain (red, the west) and Portugal (green, Brazil) ease in.
- The Andes are a line drawn on, with ends, and Chile then lengthens south
  through stations.
- Bolivia is left inland, with the eyes device, while Chile keeps the coast.

## What is still wrong

- The open is a flat mercator already over the Atlantic. Theirs is a tilted
  world card that then flies into South America.
- They bend the word "LOOOONG" along the red country. We have no type-on-a-path,
  so the length is a numeral plus a straight offshore arrow.
- The transplanted outline is a simplified mainland ring in equirectangular
  space, so the southern archipelago and the exact taper are softer than theirs.
  The measure still cuts across the shape.
- The beach scene (galleons, cartoon soldiers, the "we live here" joke) is an
  illustrated plate. `assets/props3d` has no galleon, so the crossing is the
  warship bake on the map. There is no parchment map and no magnifying glass.
- The "first shape" of Chile is a hand-drawn ring of the central valley, not
  the real 16th-century boundary.
- The Andes are a stroke, not terrain. The close waist shot is soft because the
  only plate that covers Chile is `world_z4`.
- The Bolivia face is the stock eyes device, not their crying cartoon.
