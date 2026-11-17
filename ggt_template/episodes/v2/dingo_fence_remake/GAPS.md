# Gaps — Dingo Fence remake

This is the finished remake. Chile is paused.

Reference frames are ffmpeg stills from `ref_iZS0b9U9UPs.mp4` (720×1280, 62.1 s).
Compare: `compare.jpg`, 12 pairs at the same timestamps. Land-bbox overlap of each pair is gated by `LAND_FRAME` (`story.framing`).

## Shot match

0 s Australia, north-up, Asia along the top, New Zealand in the corner. 2 s the same plate, tighter. 8 s a loupe over the east coast with a ruled white fence stroke across the glass. 14 s the line drawing across the continent under a yellow kilometre count. 16 s the finished length, 5,614 km and 3,488 mi, with Queensland, New South Wales and South Australia named. 22 s the dingo bake standing on the finished line. 28–32 s the blueprint beat, dingo and kangaroo large on the grid, 60 km/h. 40–52 s the sepia and heat beats on the same fence. 60 s the line still up with the closing count.

## Closed in the modules

- The fence is a `pipeline` (`id: dingo_fence`) drawn once and continued. Stations, end names, flow and the truck ride come from `stage.py`, not a second line engine. Gates: `INFRA_BUILD`, `TRAVEL_HEADING`, `OCCLUSION`.
- `loupe` magnifies a tighter plate and draws a high-contrast stroke (`LOUPE_GLASS`). The close plate is `australia_fence`.
- `split` is the London–New York comparison (`TWIN_SCREEN`).
- `dingo`, `sheep`, `kangaroo` and the galleon are Cycles bakes from `build_fauna.py` through `bake_pbr.py` (AgX, upper-left key, contact shadow). They pass `PROP_QUALITY`.
- Labels, the yellow count and the caption band clear the stroke (`OCCLUSION`, 0 pairs on this episode).
- `LAND_FRAME` holds the land-bbox overlap of the 12 matched stills.

## Not a copied sticker

The loupe is a drawn glass, not a photograph of a hand. The animals are the lit bakes, not the channel's cartoon cutouts. Narration is silent: Supertonic was not available, and the timeline is authored.
