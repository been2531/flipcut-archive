# Gaps — Hundred Years' War remake (`-VWk5IDn3CA`)

The story was retimed from a half-second scan of the reference. The 16 clocks in
`ggt_template/episodes/v2/hyw_remake/compare.jpg` are the same scenes as the
reference, with the reference caption in the lower middle:

| t | scene |
|---|---|
| 1.2 | Wide Europe, Britain red, France blue, caption "two countries" |
| 6.2 | Same wide map, yellow "116 years", knights and flags at the Channel |
| 11.0 | Close red/blue split, chibi knight with banner and shield |
| 15.5 | Muted map, chibi English king inside red England, "wakes up" |
| 19.2 | Both chibi kings inside their countries, caption "Ummm" under France |
| 24.0 | Chibi knights on a meadow, "heroically charge forward" |
| 28.0 | Chibi archers on a meadow with trees, "is no joke" |
| 36.5 | Strategy frame: resource bar, chat, notices, minimap, tabs; England red, France blue, neighbours coloured |
| 41.2 | Glowing chibi peasant girl on satellite France, "A simple peasant girl" |
| 53.0 | Village street with chibi Joan, "And in her armor" |
| 57.2 | Dark forest road, Joan on an armored horse, "inspiring the army" |
| 62.0 | Red north / blue south, "Siege of Orleans", knights |
| 67.5 | Same split, Loire labels, green +1, "in the Loire Campaign" |
| 75.5 | King in England and Joan on horseback, red and blue fills |
| 86.5 | Stake in a town square, Joan and a hooded judge, "And the judge" |
| 93.0 | Wide Europe, flags on France, "a symbol of resistance" |

English-held France at 62, 67.5 and 75.5 s is a Natural Earth 10m admin-1 union
(`English France 1429`: Normandy, Picardy, the Paris basin, Maine, Poitou and
Guyenne). The rest of metropolitan France is `French France 1429`. Burgundy is
the four Burgundian departments. There is no hand-drawn ring.

Captions are small white type with a one-pixel glyph edge and no dark box.

Framing for 15.5, 62, 75.5 and 93 s was set from the reference picture
(England's size, France in the lower half, Africa and Scandinavia on the wide
shot), not from chasing land IoU.

`FRAME_MATCH` is the plate coast against the reference land mask at 64×114.
Edge score is the 1-pixel coast overlap. Green in `rim_overlays.jpg` is where
the coasts agree, red is reference-only, blue is ours-only.

| t | IoU | edge | |
|---|---:|---:|---|
| 1.2 | 0.76 | 0.14 | rim-only |
| 6.2 | 0.62 | 0.09 | rim-only; the yellow "116" is masked |
| 11.0 | 0.58 | 0.04 | close crop of the Channel; rim plus the banner |
| 15.5 | 0.46 | 0.05 | wider, as the reference; rim-only |
| 19.2 | 0.56 | 0.04 | rim-only |
| 36.5 | 0.50 | 0.02 | strategy zoom with England and France; rim-only |
| 41.2 | 0.69 | 0.02 | plain satellite, zoomed out; rim-only |
| 62.0 | 0.42 | 0.07 | tighter, England above France; rim-only |
| 67.5 | 0.65 | 0.06 | rim-only |
| 75.5 | 0.48 | 0.05 | tighter, as the reference; rim-only |
| 93.0 | 0.57 | 0.09 | wide Europe with Africa and Scandinavia; rim-only |

The overlays show the same landmass with a fringe of coastline, not a missing
country. Those pairs are left as rim-only.

Illustrated replacements are listed in `ASSET_REQUESTS.md`. Until those PNGs
are in `assets/illustrated/`, the story uses the current bakes. The figures
and the cutaway plates are still the simple chibi bakes.

Canada stays paused.

There is no spoken track.
