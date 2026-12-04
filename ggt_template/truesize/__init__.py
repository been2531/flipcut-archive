"""True Size Comparison — the ③ viral format, built on the archive's map parts.

Format: two countries are drawn to scale on one map, the way a Mercator web map
lies about them, and then the same two shapes are re-drawn in an *equal-area*
projection so the eye can compare area without the latitude stretch. The hero
beat is a transplant: country A keeps its size in pixels and slides across the
map onto country B, which is the only honest way to answer "how many of A fit
inside B".

Everything here reuses what the archive already ships:

* geometry — `flipcut/legacy/geoglobe/assets/ne_10m_countries.geojson`
  (Natural Earth 10m admin-0, public domain), simplified once into
  `truesize/cache/countries_ne10.json`;
* imagery — `data/basemap_cache/merc_NE2_LR_LC_SR_W_4096.jpg` (Natural Earth II,
  public domain), re-projected once into `data/basemap_cache/truesize/`;
* voice / bed / SFX — `modules.narrate` (Supertonic M1, the archive's own
  synthesised SFX bank, the CC0 docu bed) and `modules.narrate.mix_voice`;
* fonts — `assets/fonts` (Montserrat family).

Modules
-------
projection : Equal Earth (equal-area) and Mercator forward/inverse, in km.
geodata    : country geometry, composites (Africa, Lower 48, Alaska …), areas.
basemap    : Mercator plate → Equal Earth plate, plus the grade.
render     : the episode renderer (camera, layers, scenes) and its CLI.
audio      : narration lines → voice + bed + SFX mix.
qc         : dense strip sheets, label/geometry gates, area audit.
"""
