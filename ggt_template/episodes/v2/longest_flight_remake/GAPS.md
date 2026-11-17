# Longest flight vs shortest hop

Reference: `ref_FmWxPKSGdms.mp4`. Compare sheet: `compare.jpg` (reference on the left). Each label is the `FRAME_MATCH` score: land/sea IoU and edge correlation after both frames are scaled to 64×114. A map pair has to clear 0.70.

The opening is the blue-and-white oblique airliner, wing running up to the right, then smaller over clouds with a green stem to 19H, then NONSTOP on the fuselage in the warm blur. The route shots are wide globes (Europe and Africa, then Asia with the Singapore pin, Antarctica along the bottom). The space beat is a dim Earth with the sun on its right. The cabin is a front-facing illustrated cut. Orkney is the beige cluster above the mainland. The channel caliper, the prohibition mark, and the curved hop follow.

Map-pair IoU is still under 0.70 (world about 0.30, Orkney 0.50, the channel 0.24–0.27, the hop 0.02). `qc_stage` passes, including OCCLUSION. `FRAME_MATCH` does not.
