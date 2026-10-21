# Missing / substituted icons (netherlands-maeslant ggt-nl-t1)
- Maeslant gate / ball joint: no library icon -> drawn Gates actor + yellow OpenRings on joints.
- Dike breach: none -> red "X" badges (schematic positions).
- Delta Works structures: none -> brick image badges.
- Storm surge barrier: none -> OpenRings at the six barrier locations + shield prop.
- Removed for icon share: desktop_computer (L15 "automatically"), hourglass_not_done (L17 "two hours").

## t3 additions (2026-10-22)
- **ship (top-down container ship, satellite-view style)**: no premium asset exists, so it is drawn procedurally for now (geo_template/ggt_fx.py ShipFX: hull, container bays, bridge, contact shadow, wake).
  Higgsfield prompt (4K, transparent PNG): "Top-down orthographic satellite-view photo of a large modern container ship, 300 m long, viewed straight from above, colourful stacked containers (rust red, blue, white, green, yellow), white bridge superstructure near the stern, dark grey hull with subtle red waterline, soft natural sunlight from the north-west, realistic soft contact shadow, isolated on a transparent background, no water, no text, ultra sharp, 4096 px."
- **giant gate / door (hook "two giant doors")**: the fluent door is flat (luminance std 10.7), so it was dropped.
  Higgsfield prompt: "Premium 3D render of a giant white steel storm-surge barrier gate (curved wall with lattice truss arms), isometric 3/4 view, soft studio lighting from the top-left, soft contact shadow, glossy clay-like material, transparent background, 4096 px, no text."
- **1st_place_medal**: replaced by fluent/trophy (medal 195×222 is too small for 260 px and too flat).
