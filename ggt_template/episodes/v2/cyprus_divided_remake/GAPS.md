# Gaps after the second pass

Compare sheet: `compare.jpg` (reference frame on the left, ours on the right, same timestamps).

## Closed in the modules

- Cyprus comes from geoBoundaries (`data/hi_rings.json`), not Natural Earth 10m, which stopped at 35.19 N. A blade at 35.14 N leaves 33.5% of the island to the north (`SPLIT_SHARE`). The Karpas peninsula is on the map.
- `ENOSIS` and `TAKSIM` are measure arrows at 44 s, one from Greece and one from Turkey.
- `emblem` with `mark: "crescent"` is seated at Turkey's interior (`EMBLEM_IN`), not on the coast.
- Numbers with a `region` go through `seat_number`: inside the polygon, and the glyph center stays above the caption band (`NUMBER_SEAT`).

## Still open

- The four digits are still faint on the hatched fill, and the caption still crosses the south coast of the island.
- The Enosis and Taksim arrows share the frame with the 36% type, so they collide at 44 s.
- The green line is a single blade, not the real buffer's bends.
- No troop photography. The invasion is tanks riding a line.
