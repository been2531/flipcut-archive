# Gaps — longest flight vs shortest hop

Reference: GeoGlobeTales `FmWxPKSGdms` (about 73 s). Ours is a 30 s silent remake.
Compare sheet: `compare.jpg` (7 pairs; reference cells are the 160×284 contact-sheet frames, because the YouTube download was blocked).

## What now matches

- A 3D airliner rides the route instead of sitting in one place. On a globe-scale line the rider stays on the part of the path that is actually in frame (`stage.visible_span`), and its nose follows the local screen tangent.
- The long-haul line draws on (ease-out reveal), with endpoint discs and city stations that light as the head arrives. A later beat reuses `persist: longhaul` and does not redraw it.
- The distance and the airborne time count up (`number.count`) instead of popping.
- The Orkney hop is its own short route with a plane on it, then a cased pipe with marching chevrons, stations and a gap mark for the missing bridge.
- Scotland eases in as a fill on the pull-back, and the hop mark is still there.

## Still wrong

- No cabin sequence. The reference spends roughly 17–40 s inside a cartoon cabin. We have no licensed interior or character rigs, and copying those drawings is not allowed. That whole act is missing.
- The opening is a map with a side-view airliner, not the reference’s top-down plane, green `12H` and contrail over cloud.
- No airline mark on the arc, and New York is not labelled on the wide shot (a geo label whose city is off-screen was being clamped onto Europe, so it was removed).
- The UK airport web at the end (several dashed city-to-city routes, small badges) is one arc plus two words. The grammar exists (`stations`, `dash`, `rider`); this episode does not stage that many links.
- “No bridge” is type plus a pipe and a gap, not a photograph of a bridge with a red slash.
- Orkney at this zoom is the new `orkney_hop` plate (Sentinel-2, sea filled from `uk_close`). It reads as islands, not as the reference’s crisp satellite.
- Narration is timed by hand. There is no Supertonic voice and no mixed SFX, so the full `qc_v2` audio gates are not run.
