# Gaps — why Gibraltar is British

Reference: GeoGlobeTales `oGrW_SVy-UI` (about 101 s). Ours is a 36 s silent remake.
Compare sheet: `compare.jpg`. The reference half is an `ffmpeg -ss` frame from `ref_oGrW_SVy-UI.mp4` (the file stays out of git). The timed list is `SHOTS.md`.

## What now matches

- Spain eases in orange on the opening dive, with the name in the clear part of the country.
- The rock gets a dashed ring, a red fill and a 3D British flag that enters beside it and is carried through later beats (`persist`) without bouncing again.
- A Spanish flag and a white arrow enter on the next beat, in the sea, not on top of the type.
- 1704 and 1713 count up. The plate steps to sepia for the treaty beat.
- A cased lane with chevrons draws through the strait. A warship rides it and is pushed off the land (`sea` + `shove_sprite`). A caliper marks 14 km.
- The siege beat draws a second arc in the bay and rides another ship along it. The rock fill is still up.

## Still wrong

- No portrait cutaways, no palace interior, no cartoon eyes, no “last will”. Those are the reference’s middle act and we do not have licensed paintings for them.
- The ship is the 3D warship bake, not a fleet of sailing ships with flags. There is no galleon in `assets/props3d`.
- The rock fill is a hand outline. Natural Earth’s Gibraltar ring is five points and drew as a wedge; the hand outline still sits a little off the photographic peninsula, and the close plate’s land mask cuts the coast into straight edges.
- No curved “British overseas territory” label, no 99% / 300-years figure, no row of siege flags.
- The 14 km label collides with the lane. `measure` offsets the words, and on this framing that is not enough.
- Close shots of the rock use `gib_rock` (Sentinel-2 z12) only when the frame fits inside it. The approach shot is `gib_strait` (Blue Marble z8) and is soft next to the reference.
- Narration is timed by hand. No voice track, so the mix gates are not run.
