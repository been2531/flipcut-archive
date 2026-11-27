# Illustrated assets — Hundred Years' War remake

Drop finished PNGs in `assets/illustrated/` (or tell me they are in
`/cursor/stores/bot/ggt_assets/hyw/` and I will copy them there).

Until a file is present, the story uses the current bake named in the last column.
Characters need a transparent background. Scene plates are full-frame and opaque.

## Characters

| filename | size | pose | background | fallback bake |
|---|---|---|---|---|
| `king_england.png` | 1024×1280 | front, standing, crowned, red cape, about a third of the frame is the figure | transparent | `props3d/king_map.png` |
| `king_france.png` | 1024×1280 | front, standing, crowned, blue cape | transparent | `props3d/crown_blue.png` |
| `knight_banner.png` | 1400×1600 | front, helmet, banner on the left, shield on the right, cape | transparent | `props3d/knight_map.png` |
| `joan_peasant.png` | 1024×1280 | front, peasant dress, soft glow can be in the pixels | transparent | `props3d/joan_map.png` |
| `joan_armor.png` | 1024×1280 | front, armor, short hair, no banner | transparent | `props3d/knight_map.png` |
| `joan_mounted.png` | 1400×1200 | three-quarter, armored, on a horse, facing right | transparent | `props3d/joan_mounted.png` |
| `archer.png` | 1024×1280 | front, longbow, on a meadow stance | transparent | `props3d/knight_map.png` |
| `judge.png` | 1024×1280 | front, hooded, dark robe | transparent | `props3d/king_map.png` |

## Scene plates

These replace the map for the whole frame. Paint them at the short's aspect.

| filename | size | what is in the frame | background | fallback bake |
|---|---|---|---|---|
| `scene_charge.png` | 1080×1920 | chibi knights charging on a meadow, misty trees behind | opaque | `graphics/period/diorama_charge.jpg` |
| `scene_archers.png` | 1080×1920 | chibi archers in a line on a meadow, misty forest | opaque | `graphics/period/diorama_bows.jpg` |
| `scene_village.png` | 1080×1920 | a village street, chibi Joan in the lane, houses both sides | opaque | `graphics/period/diorama_village.jpg` |
| `scene_forest.png` | 1080×1920 | a dark forest road, Joan on an armored horse | opaque | `graphics/period/diorama_forest.jpg` |
| `scene_stake.png` | 1080×1920 | a town square, Joan bound at a stake, a hooded judge beside her | opaque | `graphics/period/diorama_stake.jpg` |

The story already names these files. A missing PNG falls through to the bake.
