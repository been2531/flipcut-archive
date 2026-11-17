# Longest flight vs shortest hop

`FRAME_MATCH` still misses 0.70 on the map pairs. `qc_stage` passes, including OCCLUSION.

The 6 s mask debug is `mask6.jpg` (reference, reference land, our frame, our land). Near-white ice is land on both sides. A blue channel a few points above red used to mark the whole Antarctic sheet as sea, which is why the earlier IoU sat near 0.17. Red pins, the dashed route, yellow type, the green 19H, and isolated white marks are masked out of both frames.

Mercator, Miller, and equirectangular were fit by least squares to the same five landmarks on the 11 s frame (New York, Singapore, Greenland's south tip, the Cape of Good Hope, Cape Horn). All three land within about 0.02 of the frame. The renderer stays on Mercator. The old zoom was a vertical squeeze that moved those landmarks off their pixels.

Each wide shot now has its own camera, because the three reference frames are not the same crop. Full-frame scores: 6 s IoU 0.59 (edge 0.16), 8 s 0.51 (edge 0.06), 11 s 0.68 (edge 0.33). 11 s is the pair the landmarks were measured on. 6 s and 8 s do not reach 0.70: shifting the mask in x and y does not either, so the remaining gap is the plate coast against the reference coast, not a missed pan.

The cabin card uses `assets/illustrated/cabin_plate.png` with the pilot on the left seat and the tourist on the right. The seat-front pixels are painted back over their folded legs. The hop at 70 s uses `airliner_oblique.png`, turned so the nose follows the path. The 38 s, 45 s, and 56 s frames have no plane in the reference.
