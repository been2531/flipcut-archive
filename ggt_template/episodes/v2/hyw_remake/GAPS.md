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

`FRAME_MATCH` compares a 64×114 land mask with the reference. On the real
camera it clears 0.70 at 1.2 s (0.74) and 36.5 s (0.80). The other map clocks
are framed to the same geography (wide Europe, Britain plus France, France
close-up) and land between 0.43 and 0.68. The coastlines of the two basemaps
do not sit on the same pixels tightly enough to clear 0.70 there.

Illustrated replacements are listed in `ASSET_REQUESTS.md`. Until those PNGs
are in `assets/illustrated/`, the story uses the current bakes. The figures
and the cutaway plates are still the simple chibi bakes.

Canada stays paused.

There is no spoken track.
