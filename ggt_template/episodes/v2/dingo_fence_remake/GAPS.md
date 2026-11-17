# Gaps — Dingo Fence remake

Reference frames are ffmpeg stills from `ref_iZS0b9U9UPs.mp4` (720×1280, 62.1 s).
Compare: `compare.jpg`, 12 pairs at the same timestamps.

## Shot list (1 fps)

0–3 Australia. 4–7 a hand-held loupe, dingo and sheep inside the lens. 8–10 the lens finds the fence. 11–13 pull back. 14 the line is about half drawn, pill at 2,927 km. 15–17 the line finishes at 5,614 km (3,488 mi) with the three states named. 18–21 a split: fence on the left, a 5,585 km London–New York line on the right. 22 a dingo on the finished fence. 23–33 blueprint animals and 60 km/h. 34–49 sepia crews, ships, sheep. 50–54 a red heat. 55–61 the finished line and the two sides.

## Closed in the modules

- `loupe` magnifies a tighter plate and can draw a line inside the glass (`craft.draw_loupe`, gate `LOUPE_GLASS`). The close view is `australia_fence` (EOX z9); the continent is `australia_z6`.
- `split` puts a second camera on one side of a divider (`craft.draw_split`, gate `TWIN_SCREEN`). At 19 s the left pane is still Australia and the right pane carries the 5,585 km line.
- The fence is the OSM ODbL trace (`data/dingo_fence.json`, 839 points from the named barrier ways), drawn west to east. The count is linear, so 14 s is about 2,800 km and 16 s is 5,614 km. A truck rides the head.
- `dingo`, `sheep` and `kangaroo` are low-poly props in the tank's upper-left light (`tools/bake_story_props.py`, catalogued in `props3d/CATALOG.json`). They stand on the blueprint beat.

## Still short of the reference

- The loupe has a handle, not a photographed hand, and the glass shows satellite dirt more than a single ruled fence.
- The split's right pane is the North Atlantic at the London–New York scale, not their exact crop, and the left pane's station labels still crowd.
- The animals read as dingo, sheep and kangaroo, but they are original low-poly drawings, not a downloaded CC0 mesh.
- No state names (Queensland, South Australia, New South Wales) and no yellow km/mi pill.
- The sepia half is crews on the line, not their sheep-and-ship illustration.
- Narration is silent (`build_shape_remakes.py`).
