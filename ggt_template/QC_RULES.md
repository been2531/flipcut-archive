# QC_RULES

## REF_DIFF (blocking) — t945u / t947u
Before any comparison sheet (ICON_SYSTEM_sheet / prop QC) is committed or emailed, run `ref_diff.ref_diff_check` on each REF|OURS row.

Measured (fractions of frame W/H):
- **anchor** `cx`,`cy` and `offset_from_country_*` vs country centroid
- **size_w** of the prop frame
- **face/bust framing** `face_top` / `face_bot` / `face_cy` (head near top, shoulders cut by frame bottom)
- **border_w** (thin grey vs thick coloured ring)
- **label stack** `pill_dy`, `label_dy` relative to frame centre (name pill overlaps frame bottom; country label below)
- **screen_center_dist** — if ref is off-centre, ours must not sit at screen centre
- warship: `side_shade`, `aspect` (extrusion proxy)
- wtc: `shadow_soft`, `shadow_len`

Tolerances live in `ref_diff.TOL`. Any breach → blocking `REF_DIFF` line; do not send the sheet.

t947u note: hand-built warship/WTC geometry is frozen pending the free CC0 3D model library. REF_DIFF still measures those rows; medallion placement/crop is the active fix target.
