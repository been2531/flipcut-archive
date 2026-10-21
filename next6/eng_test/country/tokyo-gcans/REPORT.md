# Tokyo G-Cans — t5b (user review of t4), 2026-10-22 KST
**Status: doNotUpload=true, not in READY_v2.** Final: `tokyo-gcans.mp4` (33.37 s, 1080x1920). Previous builds: `tokyo-gcans_t4_backup.mp4`, `tokyo-gcans_v2_gt_backup.mp4`.
Build `ggt/ep_ggt.py` (t4 kept as `ggt/ep_ggt_t4.py`), restart log `ggt/PROGRESS.md`, QC `ggt/qc/QC_SUMMARY.md`, missing assets `MISSING_ICONS.md`.

## What changed in t5 (and went into the shared template + GGT_PLAYBOOK.md §J)
1. **Captions = GGT size.** Measured GGT: Roboto Medium ≈50 px @1080 (implied 50.7/52.0/49.7 from three known lines), cap-height 1.85 %H, x-height 1.37 %H, centre 0.713H, off-white, no stroke, shadow barely visible. Ours t4 was 38 px (0.74×). t5b measures x-height FWHM 7.88 px @360 vs GGT 7.72–7.87. Template `ggt_kit.CAP` default → 50 px / 0.713 / (236,236,236).
2. **Edge.** From the user's GGT Sweden/Finland frame: white outline ≈2.3 px, no outer glow, soft drop shadow below (≈(0,+8) px, blur 8, α 0.45; 0.62–0.75× ambient over ~20 px), no slab, map not dimmed; cloth white p5/p50/p95 = 142/180/236. Ours t5b: 2.3 px edge, shadow (0,8,8,0.45), no slab, cloth folds (white 124/157/252). Template: `gt.Cutout(shadow=…, thick=0)`, `ggt_kit2.GGT_CUTOUT`.
   Area highlights (GGT green area, ulmK 8 s): fill ≈0.42 of a bright tint, thin light outline, soft inner glow, no dim → `ggt_kit2.NeonTerr` default `style="ggt"` (old thick neon = `style="neon"`). Neon dim removed everywhere.
3. **Opening.** Frame 0 = the whole of Japan (Kyushu…Hokkaido, ≈11 % side margins, Ryukyu hint) under the waving flag, slow push, then one continuous dive Japan → Kanto (Tokyo Tower, Kasukabe area fill) → tank. The ending pulls out to the same frame (loop seam 1.12).
4. **Grade / camera / share.** Aerial layers re-graded vivid (`maps3/vivid.py`, chroma ×2.1, olive→green; `*_v` layers), close-view dim ≤0.12. Measured camera still 1.5 s (GGT tool). Icon share 0.529.
5. **Icon choice** (table below): generic stand-ins removed (bunker, map pin, gears, temple, person glyph); GGT effects used where no literal 3D icon exists.

## QC (details + word timing in ggt/qc/QC_SUMMARY.md)
cuts 0 · pixel-static 0.07 s · camera still 1.5 s (GGT tool) · layout/overlap/placement/timing flags 0/0/0/0 · icon share 0.529 · −17.0 LUFS / −2.8 dBTP · loop seam 1.12 · seam detector hits all natural edges (reviewed) · closest 1.35 km.

## Self-review iterations (0.5 s sheets)
- t5a: Hokkaido tip under the Shorts UI column (6.5 % margin) → wider/east-shifted J0; flag fill lingered over the close map at 1.5 s → fades by 1.6 s; a detector "cut" at 12.7 s (fast acceleration out of a zoom reversal) and measured stills 2.2 s / 1.9 s → no reversal before the pull-out, faster drifts with pan; Tokyo Tower/pill raised out of the caption band; layer ramps raised so the portrait frame never leaves a layer's extent.
- t5b: no awkward moments found; all QC numbers in target.

## Icon choice (t5)
| beat | narration words | chosen asset / graphic | why it fits | alternative rejected |
|---|---|---|---|---|
| B0 open | (wide Japan, loop frame) | waving Hinomaru cut-out of the whole archipelago (`GGT_CUTOUT`: 2.3 px white edge, soft drop shadow, cloth folds) | GGT's country intro; tells "Japan" before a word is said | neon cyan coastline + slab (t4): read as cheap glow, not GGT |
| L01 | "football field?" | Fluent `soccer_ball` on "football" + red "?" white-disc badge on "field?" | literal object + question = hook | `american_football` / `rugby_football` (wrong sport for "football" in Japan) |
| L02 | "Just north of Tokyo" | flag badge with rings (country) + Fluent `tokyo_tower` on "Tokyo" + TOKYO pill | instantly recognisable Tokyo landmark | red pulse dot only (t4), `japanese_castle` (not Tokyo) |
| L02 | "in Kasukabe" | Kasukabe city boundary (OSM admin_level 7) as GGT green area fill + yellow pill | shows the actual place, GGT area-fill effect | `map_pin` (t4): generic pin, ambiguous |
| L03 | "concrete tank, twenty-two meters underground" | tank footprint area fill (cyan, GGT fill) + −22 m count-up | precise location + depth number | `bunker` web icon (t4): reads "military bunker", not a water tank; 3D tank cutaway missing → MISSING_ICONS |
| L04 | "177 meters long" | white measure line along the long axis + 177 m count-up | literal measurement | ruler prop (redundant with the line) |
| L05 | "Fifty-nine pillars" | 59-dot pillar grid popping inside the footprint with the 0→59 count-up | the number becomes visible, schematic but literal | `classical_building` (t4): reads "bank/temple" |
| L05 | "about 500 tons each" | 500 t count-up | GGT big number | `balance_scale` (abstract) |
| L05 | "keep it from floating up" | Fluent `up_arrow` + red prohibited slash | GGT prohibited stamp = "not allowed to float up" | balloon (playful, wrong tone) |
| L07 | "flood tunnel, fifty meters below" | glowing blue tunnel route through the 5 real shafts + rings + −50 m | literal route on the map | dashed travel route (reads as a journey, not a tunnel) |
| L08 | "rivers overflow" | glowing river lines + Fluent `cloud_with_rain` (grow) | rain → rivers rise | `cloud_with_lightning_and_rain` (storm, overstated); literal flood water missing → MISSING_ICONS |
| L08 | "water drops down giant shafts" | Fluent `droplet` in white-disc badges on the 5 shaft positions, staggered | water + exact shaft locations | down-arrow glyph badges (t4): abstract |
| L09 | "races through the tunnel, and lands here" | water route with droplet avatar + ring on the tank | literal travel of water | — |
| L10 | "Four pumps" | 4 blue white-disc badges with a centrifugal-pump glyph | standard pump symbol, count = 4 | `gear` (t4): ambiguous "settings"; `fuel_pump` = petrol; 3D pump missing → MISSING_ICONS |
| L10 | "into the Edogawa River" | outflow route + Edogawa highlight + EDOGAWA pill | names the real river | — |
| L11 | "two hundred cubic meters a second" | 200 m³/s count-up + Fluent `water_wave` | big number + water mass | `droplet` (too small for 200 m³) |
| L12 | "a school pool, every single second" | Fluent `person_swimming` + `stopwatch` | pool + per-second | `pool_8_ball` (billiards); 25 m pool icon missing → MISSING_ICONS |
| L13 | "up on the roof? People just play football" | green field fill + Fluent `goal_net` on "play" + `soccer_ball` on "football" | literal football on the roof | person glyph badge (t4): generic |
| payoff | (pull-out, loop) | flag cut-out fades back in on the whole of Japan | closes the loop on frame 0 | end card (forbidden) |

## Licences (exact)
- **Sentinel-2 imagery (kanto11, jp9 wide layers):** EOX `s2cloudless_3857` (2016) — "EOxCloudless https://cloudless.eox.at by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016) released under Creative Commons Attribution 4.0 International License" (EOX WMTS capabilities, saved `ggt/licence/eox_WMTSCapabilities_2026-10-21.xml`). 2017 layer also CC BY 4.0 (empty over this area). 2018+ layers are CC BY-NC-SA 4.0 → not used.
- **"The Curious Kitten" — Aaron Kenny:** YouTube Audio Library, `license_type: 1` = no attribution required (library dump record vid 54ce61d2935c1898, saved `ggt/licence/youtube_audio_library_dump_curious_kitten.json`). Licence covers use in YouTube videos; use outside YouTube not verified. Caveat: our mp3 came from a third-party re-upload — re-download from YouTube Studio → Audio Library before upload. A CC0 claim on tosound is not reliable and was not relied on. Credit line kept anyway.
- GSI aerial: 出典：国土地理院 (commercial use permitted with credit; processed + colour-graded). OSM roads and Kasukabe admin boundary (Overpass, 2026-10-22): ODbL, © OpenStreetMap contributors. Natural Earth: public domain. NASA Blue Marble: public domain. Fluent Emoji 3D: MIT. No Higgsfield/web icons are used in t5b (map_pin and bunker removed).
- Facts: MLIT Kanto Regional Development Bureau, Edogawa River Office pages (in description).

## Remaining gaps
- Missing literal 3D assets (G-Cans pillar hall, water pump, flood water, shaft, 25 m pool, football pitch) → `MISSING_ICONS.md`; stand-ins are GGT effects / Fluent icons.
- Jerk spikes inside the fast zooms (Japan↔Kanto dive and the payoff pull-out, max zoom speed 7.35/s, blurred) — GGT's big zooms show the same.
- Close views at 1.35–1.75 km upscale the z16 GSI source ~1.4×: slightly soft but sharpness median is higher than t4 (19.4 vs 17.2).
- Flag cloth white sits a bit darker than GGT (p50 157 vs 180).
- Template defaults changed (captions 50 px, NeonTerr style "ggt"): older episode scripts that relied on the old defaults render differently if re-run (backups in research1021/replica/cmp/*_before_t5.py).
- Music: re-download "The Curious Kitten" from YouTube Studio before any upload (current file is a third-party copy).
