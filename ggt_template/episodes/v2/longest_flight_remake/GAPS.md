# Gaps — longest flight vs shortest hop

Reference: `ref_FmWxPKSGdms.mp4`, 73.26 s. Shot list: `SHOTS.md`.
Compare sheet: `compare.jpg` (12 pairs, full timeline). Each left frame is `ffmpeg -ss` from that file. The video is not in git. Ours is about 43 s, silent.

`FRAMING_MATCH` on this episode: mean land-bbox overlap 0.88, worst pair `f06_ban` at 0.58. Floor is 0.22.

## What lines up

- The opening is a top-down plane over a blurred map, with a `19H` chip, then a `NONSTOP` card (`card` look `plane`).
- A red/white dashed route crosses Europe with an airliner riding it (`route.style: barber`).
- A pin drops on Singapore.
- One orthographic globe holds New York and Singapore together, with `9,537 mi` over `15,349 km` (`plate.proj: "globe"`).
- A later beat is a small Earth in space, with a sun off the limb.
- A cabin card cuts in (`card` look `cabin`): two seats, two figures, windows.
- Westray and Papa Westray are hatched, with a `53 sec` chip.
- The channel carries a caliper reading `1.16 mi` over `1.87 km`.
- The next beat puts a bridge under a red circle-slash.
- A small plane then rides a dashed hop between two pins.

## Still off

- The opening plane is a drawing, not a lit 3D bake. The tail is a blue rear section, not the reference's photographed wing filling the frame. `NONSTOP` is a caption, not type laid on the fuselage.
- The globe is round and smaller than the reference's near-full-frame Earth. The airliner on it is the side-view sprite, and the New York label sits close to the limb.
- The cabin is our own two-figure card. It is not their aisle, their pilot, or their tourist.
- The island hatches are hand polygons. They do not follow the photographic coasts. The wide Orkney frame now keeps the mainland along the bottom (overlap 0.89).
- The caliper is a short bracket. It is not the tall white caliper that dominates the 45 s frame.
- The slash covers a 3D bridge bake. The reference slash covers a drawn suspension bridge, larger in the frame.
- No rain, no mail, school or hospital badges.
- No voice mix, so the audio QC gates are not run.
