# Gaps — Canada invasion remake (`DOYcuJz1DJ4`)

Paraphrased from the public transcript (1775, 1812 and the three columns,
Washington, the later raids, War Plan Red, then allies). Shot-grammar stamps:
archival flash t=12, flag cards t=17. Our sepia 1775 beat starts at 8.6 s and
the Quebec flag cards at 22.7 s. The episode is 90 s against a reference of
about 98 s, so 1812 lands near 34 s rather than the chapter mark near 43 s.
The order of beats matches. Compare sheet:
`ggt_template/episodes/v2/canada_invasion_remake/compare.jpg` (12 rows).

## What the sheet can and cannot show

`yt-dlp` was refused (YouTube bot check). Row 1's left cell is the public
poster. The other left cells are transcript beats, not frames.

## Still wrong against that poster and the transcript

- The poster is a flat illustrated continent, Canada red and the United States
  blue, with a cluster of small flag pins and a cartoon burst on the border.
  Our hook is a graded plate. At hd 28 the frame falls through to `world_z4`
  (about 11 px/deg), so the continent is soft. `na_east` / `na_east_wide` cover
  the battle close-ups, not that opener.
- There is no film-strip archival still in the asset tree, so 1775 is a sepia
  plate rather than a cut to a photograph.
- Admin-0 paints the Great Lakes as land. The grade now keeps pixels that are
  actually blue, but `snap_to_sea` still reads the mask, so a `sea: true` ship
  cannot sit on Erie. The British fleet rides the Atlantic approach to the
  Chesapeake, which is real water on the mask, and does not enter the city.
- Soldiers are the modern `armed_figure` bake. The poster uses flat flag pins
  and a sticker explosion. We use flag cards, a drawn front, and a fire blast.
- War Plan Red is a route that draws on, with stations, and no rider. It is not
  a scanned planning map.
- No spoken track. Times are an authored silent timeline.
