# Märket remake — remaining gaps

This is the remake that was carried through the stage merge. Compare sheet: `compare.jpg` (reference on the left, ours on the right, same timestamps).

Stage gates in `qc_stage.py` (`OCCLUSION`, `PROP_REASON`, `PROP_CAP`, `STATIC_ON_ROUTE`, `INFRA_BUILD`, `EMPTY_FRAME`, `VO_MATCH`, `SEA_MASK`, `TRAVEL_HEADING`) and the border gates pass on the current story. `OCCLUSION` is the stage gate, not a second one.

## Still open

- The close-up is an Esri daylight aerial of the rock. The white zigzag we draw is not the surveyed 1985 line, and on the aerial it sits beside the border that is already painted on the ground.
- There is no 3D lighthouse in `props3d`. The wide shots use a drawn beacon. The flat thumbs-up was removed.
- Sweden and Finland leaders aim at the facing coast. On the wide shot Finland can sit against the top edge.
- Several beats hold an extra on-screen label so `EMPTY_FRAME` does not fire. Those labels are not in the reference.
- The narration is a paraphrase on a silent timeline. Supertonic was not available here.
