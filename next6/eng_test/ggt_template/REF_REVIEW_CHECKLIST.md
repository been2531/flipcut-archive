# Reference review checklist (judgment-only; t902u/t904u)

Measured items (camera rate, static stretches, entrance rate, keyword sync, region-mark share, transition counts) are automated:
`refmeasure.py ref …` → `refs_metrics.json` → thresholds read by `engine.py` and the `refgate` stage of `ggt_build.py` (blocking).
The items below cannot be measured reliably by script. A bot reviews them **in a batch whenever new references are added**
(after running `refmeasure.py ref` for each new reference) and records the result in `research/ggt_refs/MOTION.md` §Catalogue.

For each new reference, check from a 1 fps sheet + 10 fps strips around the event peaks:
1. **Transition feel**: which types does it use between scenes (hard cut, whip blur, zoom-through/dive, push-in, pull-out, follow-pan, flash)? Does our `CAM` + `Flash`/`Whip` set cover each one? Add the missing type to `anim.py` (COPY first).
2. **Icon quality**: detail, shading, stroke, depth. GGT 2026-11 bar: photoreal or glossy cut-out sticker, **white die-cut outline ≈2 % W**, soft drop shadow, no flat clip-art. Our props: `style_family` glossy3d-v1 + white die-cut stroke (`prop_sprite`). Anything below the bar → redraw (own generation, PD/CC0) and re-register in `ASSET_LICENSES.json`.
3. **Handoff / flow**: does one graphic hand into the next (line draws → icon travels → label grows from its end)? Note where our episodes break the chain.
4. **Region marks**: what marks a named place (fill, outline, pin, ring, sticker)? Does our emphasis rule (flag / glow / mute / oddity) still map onto it?
5. **Type coverage**: tag the reference with `--types` (size, people, borders, why, route). `refs_metrics.json.types_under_2` lists types with < 2 references. Ask the owner for more references of those types; do not download any yourself.
6. **New feedback**: any owner comment that is not yet a row in `research/ggt_refs/QC_RULES.md` → add a blocking rule (measured if possible, else a row here).
