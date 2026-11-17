# Gaps — why Gibraltar is British

Reference: `ref_oGrW_SVy-UI.mp4`, 100.82 s. Shot list: `SHOTS.md`.
Compare sheet: `compare.jpg` (12 pairs, full timeline). Each left frame is `ffmpeg -ss` from that file. The video is not in git. Ours is about 43 s, silent.

`FRAMING_MATCH` on this episode: mean land-bbox overlap 0.90, worst pair `g02b_photo` at 0.72. Floor is 0.22.

## What lines up

- Spain is an orange hatch with the name in the clear middle of the country. The camera dives toward the coast.
- A white dashed circle sits on the rock, with “British Overseas Territories” on it and a British flag beside it.
- The close-up of the rock is a satellite fill (`fills[].photo: "gib_rock"`), tinted, not a flat red mask.
- Spain’s flag and Britain’s flag are on opposite sides of the strait.
- A drawn sailing ship sits in the water, off the land. A later beat adds a second ship and the year `1700`.
- Spanish flags ring a British flag, under “Great Siege of Gibraltar”.
- `1713` counts up on a sepia plate.
- A hand drops onto a ballot: UK checked, Spain empty, `99%` underneath (`ballot.hand`).
- The last beat pulls back to both flags and two chips.

## Still off

- The photo fill is a nadir satellite clipped to a hand polygon. The reference at 12 s is an oblique aerial of the Rock, the town and the runway, with a `426 M` tag. Our polygon still only covers the tip.
- The circle’s caption is a straight line on the lower arc, not letters bent around the circle. There is no white arrow from the label.
- The ships are one drawn side view, repeated. The reference at 62 s is a galleon entering from the right. There is no galleon bake.
- The siege ring has no dashed red-white halo and no `(1779–1783)`.
- The hand is a shaded drawing that settles beside the card. It is not a 3D hand letting go of a paper.
- No Charles II interior, no cartoon eyes, no empire map. Those need paintings we do not have.
- No voice mix, so the audio QC gates are not run.
