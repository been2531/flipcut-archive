# Gaps — Louisiana remake vs BmNSUb8HxCA

Compare sheet: `ggt_template/episodes/v2/louisiana_remake/compare.jpg`
(12 pairs, left side is an ffmpeg frame of the reference).

Shot list: `SHOTS.md`. Our cut is 65.6 s against their 100.9 s, so pairs are
matched by beat, not by the clock.

## Close

- 20 s four-colour map (Britain red, USA cyan, Louisiana blue, Spain orange) and the labels.
- France blue with two portrait medallions.
- The symbolic Louisiana shape set down beside France.
- A ship that actually moves, and stays in the water.
- The Mississippi drawn on, with St. Louis lit and a ship in the gulf.
- `$15,000,000` counting up, and `4¢` at the end.

## Still open

- Their characters are flat cartoons that emote (shock, a pointing stick, a map
  board). We use medallions and 3D bakes. The warship bake is a modern gunboat,
  not an 1803 sailer. There is no period hull in `assets/props3d`.
- 40–44 s and 54–56 s leave the map for illustrated people. We stay on the map.
- 66–72 s is a lightning stroke down the river, then a New Orleans label. Our
  route is a thick gold highway with chevrons. `route` cannot be thinner than
  the 22 px hero minimum, so it cannot be their hairline bolt.
- They keep Louisiana blue and plant a “sold” card (94 s). We wipe it to the
  US cyan. The wipe is the generic transfer; the card does not exist as a device.
- 96 s is a full-frame white flash. We have no flash on that beat.
- `world_z4` is about 11 px per degree, so Hispaniola is soft. Their 34–38 s
  is a sharp satellite.
- No narration audio. `python3 episodes/v2/build_remakes.py` writes the silent
  timeline. Supertonic was not available, so WPM / mix / SFX gates were not run.
