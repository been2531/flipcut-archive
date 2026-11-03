# SOURCES — greenland-real-size (GlobeFlip, Mon 2026-11-09 10:00 KST)

| Claim (narration) | Value used | Primary source |
|---|---|---|
| Greenland ≈ 2.2 million km² | 2,166,086 km² (total = land) | CIA World Factbook, Greenland › Geography › Area (Factbook sunset Feb 2026; value read from the factbook.json mirror of the last edition, github.com/factbook/factbook.json north-america/gl.json, fetched 2026-11-03) |
| Africa ≈ 30.4 million km² | 30,365,000 km² (≈11,724,000 sq mi), incl. adjacent islands | Encyclopaedia Britannica, "Africa" (land area); Wikipedia infobox rounds to 30,370,000 km² |
| Africa ≈ 14× bigger | 30,365,000 / 2,166,086 = 14.02 | computed |
| Mercator stretches land toward the poles | scale factor = sec(latitude) (area × sec²) | standard property of the Mercator projection (Snyder 1987, *Map Projections — A Working Manual*, USGS Professional Paper 1395, Mercator section) |

Visual method: Greenland polygon (Natural Earth 1:50m admin-0, public domain) is rigidly rotated on the sphere so its centroid moves from (~-41°, 74°) to (21°E, 4°N), then re-projected in Mercator every frame — so the shrink is the true area, not a hand-scaled shape.
Map data: Natural Earth (public domain). No satellite imagery, no Esri, no EOX. Flag: Greenland's flag (Erfalasorput) drawn as vector inside the country shape.
