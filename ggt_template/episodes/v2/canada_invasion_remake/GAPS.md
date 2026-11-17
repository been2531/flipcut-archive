# Gaps — Canada invasion remake (`DOYcuJz1DJ4`)

Retimed against `ref_DOYcuJz1DJ4.mp4` (98.1 s). Compare sheet is 16 real pairs:
`ggt_template/episodes/v2/canada_invasion_remake/compare.jpg`.

`1812` is on screen at 43.2 s. Parchment `1775` is at 13.2 s. The three arrows are at 52.8 s. Washington is at 64.5 s. `1930` is at 84.5 s. The allies plate is at 96 s.

## Still not the same picture

- Country fills and the big names match the red-Canada / blue-USA read. The names are not as huge, and on the widest frame `CANADA` can sit near Hudson Bay rather than the middle of the land.
- Army moves are fine dotted routes with flag pins. Their dots are rounder and the flags are smaller stickers. Ours are `flag_card`s.
- The 1775 flag is a drawn red ensign, not their cartoon flag with eyes.
- There is no cutaway of a living person. The "fourteenth colony" line is type on the map. The European turn uses an easel and a chair, not a likeness.
- Great Lakes now count as water for `snap_to_sea` (`data/lakes_major.json`). The grade still paints some lake pixels from the satellite, so a lake can look darker than their flat blue fill.
- The continental frames use `world_z4` once the camera outgrows `na_east_wide`, so the coastline is softer than the reference.
- War Plan Red is a drawn route with stations the text planner labels. It is not a speckled texture fill of the two countries.
- No spoken track. Times are an authored silent timeline.
