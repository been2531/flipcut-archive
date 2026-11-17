# Gaps — Dingo Fence remake

Chile stays paused. This episode is the one being matched to the reference.

Captions are the reference's own lines, small and white, lower middle. The camera is the reference's framing: south-up at 0 s, the wide north-up view from 3 s, the glass at 8 s, the count and the three states, the silhouette, the blueprint, the parchment coast, the zoom-blur, and the dingoes-west / sheep-east close.

`FRAME_MATCH` downscales each pair to 64×114. Map pairs are scored on land-mask IoU (threshold 0.70) and edge-map correlation. The loupe, blueprint, parchment and blur pairs are edge-only. The numbers are printed on `compare.jpg`.

The satellite plate is a flat mercator. Land-mask IoU on the rendered pairs: 0 s 0.65, 3 s 0.67, 14 s 0.53, 16 s 0.29, 22 s 0.52, 60 s 0.57. The wide frames put the continents in the same place; the miss that keeps them under 0.70 is the coastline at 64×114, plus the reference's fence, count and silhouette, which the plate does not have. Edge correlation on the non-map pairs is 0.05–0.22. Those frames were judged by eye against the stills.

## What the pairs are

- 0 s south-up, Antarctica white at the top, Australia, Southeast Asia below. No caption.
- 3 s the same view turned upright. Australia in the lower half, Asia above, no country label. Caption "that's better".
- 8 s a magnifying glass with a black handle and a hand, red dirt and a fence stroke inside, a white arrow. Caption "That's a fence".
- 14 s wide, live count "2,927 km (1,819 mi)", blue fence. Caption "five and a half".
- 16 s "5,614 km (3,488 mi)", the three states washed white. Caption "three Australian states".
- 22 s a black dingo silhouette on the wide map. Caption "this guy".
- 28 s blueprint grid, standing dingo above a treadmill. Caption "speeds of up to".
- 32 s the same grid, a reaching dingo and a kangaroo with both eyes. Caption "were kangaroos".
- 41 s parchment east coast, sheep, two settlers, a ship. Caption "And that".
- 46 s the same coast with the settlers and traps. Caption "with traps".
- 52 s a radial zoom-blur into the desert. Caption "In some places".
- 60 s wide Australia, dingoes on the dry side, sheep on the green side. Caption "of Australia's".

## Still short of the reference picture

- The dingo, kangaroo, hand, settlers and sheep are lit Cycles bakes (tan coat, long snout, pointed ears, bushy tail; the kangaroo faces the camera with two eyes). They are not the channel's photo cutouts.
- The glass interior is the satellite pushed toward red dirt. It is not the reference's sharp scrub texture.
- The fence stroke is the hero line (thick, with a glow) rather than the reference's hairline.
- Narration is silent. Supertonic was not available.
