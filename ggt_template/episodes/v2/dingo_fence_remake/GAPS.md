# Gaps — Dingo Fence remake

Reference: GeoGlobeTales `iZS0b9U9UPs` ("The World's Longest Fence: Australia's Dingo Fence", 62.1 s).
YouTube download was blocked. The shot list is the 2 s contact sheet
`next6/eng_test/research1021/new_refs/analysis/contact_iZS0b9U9UPs.jpg`
plus the half-second sheet and the channel-study notes. Comparison: `compare.jpg`
(12 pairs). Narration is a silent authored timeline
(`python3 episodes/v2/build_shape_remakes.py`).

## Shot list (ffmpeg, 1 fps, `ref_iZS0b9U9UPs.mp4`, 62.1 s, 720×1280)

0–3 Australia, "Look at Australia". 4–7 a hand-held magnifying glass over the outback, a dingo and a sheep inside the lens. 8–10 the lens finds a straight fence, arrow, the word Fence. 11–13 pull back to the continent. 14 the line is about half drawn and the pill reads 2,927 km (1,819 mi). 15–17 the line finishes, 5,614 km (3,488 mi), Queensland / South Australia / New South Wales labelled. 18–21 a split screen: the fence on the left, a London-to-New York line labelled 5,585 km on the right. 22 the fence held, a dingo silhouette ("this guy"). 23–33 blueprint: dingo, puppies, a treadmill, the count passing 58 km/h and landing on 60 km/h, then a kangaroo. 34–49 sepia Australia with ships, sheep, settlers and a fence being built. 50–54 a red heat bloom on the centre. 55–61 the finished blue line, sheep on the stock side, "dingo population" on the other.

## What matches

- Australia is filled and named, then the camera moves in until a white stroke
  starts drawing and is labelled FENCE.
- The fence is not a pipeline mesh. It draws on, chevrons flow along it,
  Charleville and Cameron Corner light up as the head arrives, and the Bight
  cap appears only when the line gets there.
- A truck rides the drawn head and stays on the land.
- The length counts linearly, so 14 s is about 2,800 km and 16 s is 5,614 km, and the truck stays on the head instead of jumping back to the start.
- A later beat holds the finished line (negative `a`, same birth) so it does
  not redraw from zero.
- The blueprint plate carries the 60 km/h count. Crews enter and hold on the line.

## What is still wrong

- No magnifying-glass loupe. The find-the-fence shot is a zoom on `world_z4`,
  which is soft that close.
- Their line is the real wiggly fence, with Queensland, South Australia and
  New South Wales labelled, inside a yellow "5,614 km / 3,488 mi" box. Ours is
  an 11-point simplification and a serif numeral. State names are not on the map.
- No split screen. The scale beat flies to a London–New York measure instead of
  holding the fence next to another line.
- No dingo, kangaroo, sheep, treadmill or settler illustrations. `props3d` has
  no animals, so the speed beat is type on the blueprint plate and the crews
  are person bakes.
- The red "north of the wire" beat is a danger bloom, not a range heatmap.
- The truck is a modern bake. Their fence line also reads thinner and more
  geographic; ours is the hero stroke (at least 22 px), so it is heavier than
  theirs.
