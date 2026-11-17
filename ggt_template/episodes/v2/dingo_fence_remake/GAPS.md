# Gaps — Dingo Fence remake

Chile stays paused. This episode uses the illustrated cutouts in `assets/illustrated/`, not the lit-mesh bakes.

Captions are the reference lines, including "added a lot more variety" at 41 s.

## FRAME_MATCH

Land-mask IoU at 64×114, and the coast-outline overlay in `frame_match/` (red = reference coast, cyan = ours, white = both).

| t | IoU | coast median | note |
|---|---|---|---|
| 0 | 0.65 | 1.0 px | rim-only |
| 3 | 0.67 | 1.0 px | rim-only |
| 14 | 0.53 | 1.0 px | rim-only. The reference count and fence punch holes the mask treats as not-land. |
| 16 | 0.27 | 3.0 px | The white state wash is pale blue-grey, so the mask drops those states. The overlay's extra cyan is that missing wash, not a second continent. |
| 22 | 0.54 | 3.0 px | Same class of hole: the blue fence and the silhouette. The continent outline otherwise sits on the reference. |
| 60 | 0.57 | 1.4 px | rim-only |

A zoomed-in wrong frame scores about 0.20, so these are not that miss. None of the map pairs clear 0.70. The coasts that both masks still draw are a pixel or two apart.

## What the pairs show

- 8 s: `hand_magnifier.png`, hand at the lower right, real satellite in the lens (red dirt), a thin track, a white arrow.
- 16 s: Queensland, New South Wales and the fence line washed white, with the 5,614 km count. South Australia's polygon is in the story; on this framing it sits under the count.
- 22 s: `dingo_silhouette.png`, about a tenth of the frame width, on the satellite.
- 28 s: `dingo_standing.png` large over `treadmill.png` on the blueprint grid.
- 32 s: `dingo_reaching.png` and `kangaroo.png`, large, on the same grid.
- 41 s and 46 s: parchment coast, a flock of `sheep.png`, `settler_a`, `settler_b`, `ship.png`, and `trap.png`, with soft shadows.
- 52 s: a strong radial zoom-blur into the desert.
- 60 s: small `dingo_standing` on the dry side, `sheep.png` on the green side.

## Still short of the reference picture

- The lens satellite is the z9 fence plate. It is red dirt, and it is softer than the reference's sharp tracks.
- The map fence is still the thick hero stroke. The line inside the lens is thin.
- Narration is silent.
