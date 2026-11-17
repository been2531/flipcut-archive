# Gaps — longest flight vs shortest hop

Reference: GeoGlobeTales `FmWxPKSGdms` (about 73 s). Ours is a 30 s silent remake.
Compare sheet: `compare.jpg`. The reference half is an `ffmpeg -ss` frame from `ref_FmWxPKSGdms.mp4` (the file stays out of git). The timed list is `SHOTS.md`.

## What now matches

- A 3D airliner rides the route instead of sitting in one place. On a globe-scale line the rider stays on the part of the path that is actually in frame (`stage.visible_span`), and its nose follows the local screen tangent.
- The long-haul line draws on (ease-out reveal), with endpoint discs and city stations that light as the head arrives. A later beat reuses `persist: longhaul` and does not redraw it.
- The distance and the airborne time count up (`number.count`) instead of popping.
- The Orkney hop is its own short route with a plane on it, then a cased pipe with marching chevrons, stations and a gap mark for the missing bridge.
- Scotland eases in as a fill on the pull-back, and the hop mark is still there.

## Still wrong

- No cabin sequence. The reference spends roughly 17–40 s inside a cartoon cabin. We have no licensed interior or character rigs, and copying those drawings is not allowed. That whole act is missing.
- The opening is a side-view airliner on a sharp map. The reference (0.5–3.5 s) is a top-down plane over a blurred map, with a green stem that grows from `1H` to `19H`, then a red `NONSTOP` across the fuselage.
- The reference route is a red/white dash across Europe and Asia, with red pins and the labels Singapore and New York, then yellow `9,537 mi` over `15,349 km` (frame at 11.00 s). Ours draws a northern arc and never lands both pins in one frame.
- The UK airport web at the end (several dashed city-to-city routes, small badges) is one arc plus two words. The grammar exists (`stations`, `dash`, `rider`); this episode does not stage that many links.
- The gap on the reference caliper (45.00 s) is `1.16 mi` / `1.87 km`. Ours says `2.7 km`. “No bridge” (56.00 s) is a bridge drawing under a red prohibition slash, not a pipe and the words “No bridge”.
- Orkney at this zoom is the new `orkney_hop` plate (Sentinel-2, sea filled from `uk_close`). It reads as islands, not as the reference’s crisp satellite.
- Narration is timed by hand. There is no Supertonic voice and no mixed SFX, so the full `qc_v2` audio gates are not run.
