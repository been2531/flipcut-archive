# Gaps — Louisiana remake

Stopped mid-pass. The cut is 37 beats, 100.92 s (`SHOTS.md`). `compare.jpg`
is the earlier 15-pair sheet (reference on the left). It was not rebuilt after
the cruise glides, the Cycles ship bake, or the merge of `stage.py`.

## In the tree

- `card`: insert, map-board, title, sold placard, compass. Louisiana stays blue.
- `route.look: "bolt"`: a branching stroke with a glow and a draw-on.
- Hispaniola plates `hispaniola` (z8) and `hispaniola_s2`, shown with `plate.state: "photo"`.
- `sailing_ship` is a Cycles bake of Kenney's CC0 `ship-large.glb` with `bake_pbr.py` (same key light and shadow catcher as the tank). `ride` is folded into `stage.py` `path`.
- Long geography jumps use camera ease `cruise` (one smootherstep, widen then settle).
- `1261`-style bleed type, framing footprints (`story.framing`, gate `FRAMING_MATCH`), and `v2core/stage.py` / `qc_stage.py` are merged in. Occlusion is the `qc_stage` gate, not a second one.

## Still open

- `EMPTY_FRAME` still fails. Blank stretches measured on the compiled story: 19.75–20.25, 25.75–29.00, 37.00–37.50, 59.00–59.50, 84.25–84.75, 86.75–87.25, 92.75–93.50, 95.50–98.00. Geo labels leave the frame during cruises.
- The other eight `qc_stage` gates were passing on the last run (occlusion, prop reason, prop cap, static-on-route, infra, vo match, sea mask, travel heading). The full `qc_v2` set, including mix and sfx, was not re-run after the merge.
- `compare.jpg` does not match the current frames. Framing Jaccard was about 0.67 median, with several beats under 0.45 (`b06_arrows`, `b12_push`, `b29_ten`, `b30_world`).
- Inserts are drawn figures, not the reference's illustrated people. The sugar beat uses a palm and barrels, not coffee-bean marks.
- The New Orleans ship was removed because its hull sat in the caption band. The fleet ships remain.
- Captions are our short lines. The timeline is silent. Narration is not mixed.
