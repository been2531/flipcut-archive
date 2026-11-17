# Longest flight vs shortest hop

`FRAME_MATCH` scores every pair at 64×114. Map pairs are required to clear 0.70. `qc_stage` passes, including OCCLUSION. `FRAME_MATCH` does not.

The wide shots are Web Mercator again. A frame tall enough to hold lat 80 to -78 was being painted from a regional plate that only covered part of the rectangle, so the picture looked zoomed in. The plate picker now keeps the plate that covers more of the frame, and the zoom search includes that full height plus a vertical scale `ys` from 0.6 to 1.4. The seed is lon 30, lat 15, hd 250, xs 1.39. Greenland is in the top corner, Africa is in the middle, and the Antarctic edge is at the bottom.

Full-frame IoU on that window is 0.26 at 6 s, 0.39 at 8 s, and 0.26 at 11 s. The reference coast is still not the same pixels as this Mercator plate, so the score stays under 0.70.

45 s and 56 s are re-aimed at the north end of the Westray–Papa Westray channel, with the inlet toward the top of the frame. IoU is 0.17 and 0.12. The satellite crop and the land mask do not share the same inlet pixels at 64×114.

70 s is seeded by hand. The arc runs from a bottom-left pin, up through the mid-right where the plane sits, to a pin on the right. The islands sit along the bottom. IoU is 0.14. The reference is a dark stylized map, and its coastline does not match the satellite plate.

Illustrated drawings are requested in `ASSET_REQUESTS.md`. They load from `assets/illustrated/` when the files are there, and the current bakes stay until then.
