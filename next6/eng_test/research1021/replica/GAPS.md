# Replica gaps (orig vs ours)
Metric per second: 0.5·min(1, MAD/60) + 0.5·(1 − edge_corr) on blurred 90x160 frames. 0 = identical. The ~0.45 floor comes from satellite texture, film grain and prop art.

## Mean gap by pass
| segment | p1 | p2 | p3 | p4 (final) |
|---|---|---|---|---|
| 0–20 s sat Europe→Guiana | 0.673 | 0.685 | 0.668 | 0.666 |
| 20–35 s parchment 1493/Columbus/Tordesillas | 0.464 | 0.473 | 0.473 | 0.476 |
| 35–49 s SA colonial | 0.490 | 0.483 | 0.483 | 0.482 |
| 49–63 s Guiana wars | 0.453 | 0.460 | 0.460 | 0.462 |
| 63–73 s sat Guiana/EU | 0.488 | 0.492 | 0.495 | 0.495 |
| **all** | 0.527 | 0.533 | 0.529 | 0.529 |

The metric hardly moved between passes (texture dominates it). The visual fixes are clear on the sheets, e.g. the flag fill (France looked white in p1), camera keys, prop sizes and the timing of 1493/Columbus.
- Worst seconds in p4: 17, 16, 7, 11, 10, 9, 15, 8, 0 (all wide satellite).
- Best seconds in p4: 59, 56, 33, 50, 68.

## Fixed across passes
- **p1→p2:** France flag stretch (`tex_fit`); bad camera keys removed (7.0 s, 45.5 s); manual keys for Iberia, Atlantic and Guiana; Brazil/Suriname cutouts hide at 13.3 s.
- **p2→p3:** props 1.5–3x larger (Columbus, galleon, caravels with flags, jungle, mosquitoes, sad England, battle flags, passport, euro, baguette); RESERVED stamps at 39.3/39.5 s.
- **p3→p4:** serif labels now zoom with the map (`scale_ref`); bold 1493 at 330→290→1000 px; Columbus earlier (20.8 s); Brazil pan at 11.45–12.0 s; Atlantic view (−27, 6, 460).

## Remaining gaps (largest first)
1. **Wide satellite shots (0 s, 6–11 s, 15–19.8 s):** GGT renders a globe at low zoom; our mercator can't bend the edges. Fix: an orthographic/globe camera mode.
2. **Satellite imagery:** GGT's mosaic is greener and higher-contrast than s2cloudless. Our "ggt" grade only gets partway.
3. **Prop art:** GGT uses illustrated raster assets; ours are vector icons. They match in size and placement but not in detail.
4. **1493 / serif type:** the weight and texture are close, but GGT's font is not IM Fell.
5. **Labels:** a few labels are off by 20–60 px in shots C and D.
6. **Captions:** chunks are timed from detected caption changes, with ±0.1–0.2 s on undetected splits.
7. **SFX:** generic CC0 sounds per actor (whoosh, pop, stamp) rather than matched to GGT's exact sounds, though onsets are mostly aligned. Music is curious-kitten at 92 bpm vs GGT's ~88 bpm.
8. **Voice:** Supertonic M1 is speed-fitted to each original line, but the timbre and emphasis differ.
