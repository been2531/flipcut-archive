# Gaps — Chile long-and-thin remake

Reference frames are ffmpeg stills from `ref_mB1U5W8nwTg.mp4` (360×640, 80.6 s).
Compare: `compare.jpg`, 12 pairs at the same timestamps.

## Shot list (1 fps)

0–1 tilted world card. 2–5 Chile in red, named. 6 the word LOOOONG bent along the country. 7–8 pull toward the Atlantic. 9–13 Chile's outline laid from London to Baghdad, labelled 4,105 km / 2,551 mi. 14–15 the narrow waist. 16 "15th century". 17–19 parchment. 20–21 smileys. 22–32 the beach illustration. 33–35 back to the map. 36–42 Spain red / Portugal green. 43 magnifier on the flag. 44–53 the Andes and the squeeze. 54–61 the country grows south. 62–80 the northern war and Bolivia inland.

## Closed in the modules

- `pathtext` sets LOOOONG along the west-coast polyline (`craft.draw_pathtext`, gate `PATH_TYPE`).
- Chile's mainland exterior is transplanted whole (`transplant_rings` on the simplified exterior, not a 160-point sample). The 9 s pair shows that red shape from London toward Baghdad with 4,105 km.
- The waist is served by `chile_waist` (EOX Sentinel-2 z8), not `world_z4`.
- `archive` insert cards carry a parchment map and a beach scene (`graphics/chile_parchment.png`, `graphics/chile_beach.png`). Gate `INSERT_CARD`.
- The crossing uses `galleon`, a period hull in the same upper-left light as the tank bakes (`tools/bake_story_props.py`).

## Still short of the reference

- The open is a flat mercator, not their tilted world card.
- LOOOONG follows the coast, but a few glyphs flip when the path turns back on itself, and the kilometre measure still shares that coast.
- The parchment and the beach are our own cards, not their illustrated plates. The beach galleon sits above the sand.
- No flag magnifier at 43 s (the loupe device is used on the Dingo episode).
- The Andes are still a drawn line, not a terrain mesh.
- Narration is silent (`build_shape_remakes.py`).
