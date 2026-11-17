# Longest flight vs shortest hop

`FRAME_MATCH` compares both frames at 64×114 after masking the same overlay colours out of each: red pins and the dashed route, yellow mileage and the My label, the green 19H, and small white marks (the plane and type). A white ice sheet stays, because its neighbourhood is white. `qc_stage` passes, including OCCLUSION.

The 6, 8 and 11 s camera is anchored on the reference pins, not searched. New York (-74, 40.7) is placed at x 0.20 and Singapore (103.8, 1.4) at x 0.83. Vertical scale 0.75 keeps lat about ±75 inside the world plate, so Greenland is at the top and the Antarctic edge is at the bottom. Full-frame IoU after the overlay mask: 6 s 0.17 (edge 0.08), 8 s 0.21 (edge 0.01), 11 s 0.18 (edge -0.03). The reference coast is still not the same pixels as this Mercator plate.

45 s and 56 s are the north end of the Westray channel, zoomed so the island occupies most of the frame. IoU 0.43 (edge 0.00) and 0.37 (edge 0.06). 70 s is two low arcs between a bottom-left pin, a left-middle pin and a right pin, with the islands along the bottom. IoU 0.06 (edge 0.04). The reference is a dark stylized map and its coast does not match the satellite plate.

Illustrated files are listed in `ASSET_REQUESTS.md`. None were in `/cursor/stores/bot/ggt_assets/flight/` when this sheet was built, so the cabin and the plane still use the fallback bakes.
