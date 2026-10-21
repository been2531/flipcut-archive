# korea-shelters — GGT rebuild v2 (2026-10-21, 22:40 KST)
`korea-shelters.mp4` (44.4 s). Earlier builds are kept as `korea-shelters_ggt1.mp4` (v1, 20:47) and `korea-shelters_clean2.mp4`. Preview: `korea-shelters_preview_720.mp4` (6.1 MB). `doNotUpload=true`. No Grok images were used.

## Fixes this round
1. **Land swath seams.** The Sentinel-2 mosaic had straight brightness/colour bands on land. Land is now NASA Blue Marble NG (public domain) for the low-frequency colour. On top of it goes the S2 high-pass detail (σ 1.5 px, clipped ±10), with the mean matched to S2 (`land_match 1.0`, `land_detail 1.0`). The result is seam-free and stays crisp, and the Seoul high-zoom layer box no longer shows.
   - Seam score (`land_steps` v2) at 1.0 s: v1 14.7 → 1.3.
   - City frames 13–17 s: v1 up to 15 → ≤5.3.
   - Evidence: `ggt/qc/land_before_after.jpg`.
2. **Flag readability.** I built a custom Taegukgi texture (`ggt/kflag.py`) laid out on the land mass:
   - the taegeuk is 0.46 × the mainland width, centred on its area centroid;
   - the four trigrams sit on the mainland diagonals, inside the coast;
   - the field is pure white, with no `tex_tint`.
   - The cut-out is not dimmed by the grade. Evidence: `ggt/qc/flag_before_after.jpg`.
3. **Coastline fit.** The top face now sits exactly on the Natural Earth 1:10m coastline: lift 55 → 0, with the extrusion and shadow kept below it. Small islets under 0.05 deg² are dropped; Jeju is kept. It uses the same camera, projection and roll as the satellite.
   - Mask edge vs satellite coastline, 0.6–6.6 s: median 1–2 px, p90 ≤ 4.2 px.
   - Before: median 10–18 px, p90 35–46 px.
   - Evidence: `ggt/qc/align_before_after.jpg` and `align_*.json`.
4. **Waving cloth, measured from the original France fill (1.4–4.4 s).**
   - Original: fold shading std/mean 0.153, temporal std 0.091, about 0.33 Hz, fold wavelength about 0.5 of the band height.
   - New `Cutout(cloth=…)`: the texture is drawn in 36 strips displaced by a travelling sine (still clipped to the coastline), plus diagonal fold shading at 0.33 Hz.
   - Measured on Korea: 0.133 / 0.086 / 0.36 Hz.
   - Evidence: `ggt/qc/wave_strip.jpg`, `wave_orig.json`, `wave_korea.json`.
5. **Replica parity.**
   - Opening push-in: Korea now fills about 40% of the width by 1 s (it was a dot at s=1900).
   - Bigger count-up: 200 → 250–268 px.
   - Big "2023" reveal at 330 px.
   - GStamp "NOPE".
   - Flag character with googly eyes and arms next to the siren.
   - Open ring on the nearest shelter.
   - Page-flip cut into the parchment beat.
   - Shorter 1–3-word caption chunks.
   - The leader line moved off the taegeuk.
   - Labels were re-placed (China/Japan; South Korea label clears the Seoul pulse).
   - The calendar → 2023 handover no longer overlaps.
   - Evidence: `ggt/qc/parity_korea_vs_replica_beats.jpg`.

## Beat → reference technique
| Beat (time) | Technique |
|---|---|
| L01–L02 hook (0–7 s) | Rolled sat map (−10°→−4°), replica-style push-in, floating flag cut-out (extrusion, edge, shadow, waving cloth), flag character with eyes, siren prop, red pulse, label with leader, timed pop SFX |
| L03 (7–10 s) | Hard cut. Big count-up 17,103 (250–268 px). 17,103 real shelter dots revealed radially. |
| L04 (10–13 s) | Dim plus props (bunker, tree, X). GStamp "NOPE" with stamp SFX. |
| L05–L06 city (13–18 s) | Hard cut, zoom to Seoul. Category props (tower/train/bag) over the dots. |
| L07–L08 history/app launch (18–28 s) | Page flip → parchment map, serif labels SOUTH KOREA/JAPAN, grey territory → flag wipe on "30 June". Calendar prop → big "2023" reveal. Phone prop with three app tiles. |
| L09–L10 street (28–38 s) | Hard cut to OSM vector streets. Magnifier prop, rings/pulse on "you", pin plus open ring on the nearest real shelter, animated route with a 610 m label, clock plus "8 MIN". |
| L11 (38–41.5 s) | National pull-back, every shelter glows, pulse |
| L12 loop (41.5–44.4 s) | Back to the opening view, siren, seamless loop (first-vs-last diff 1.52) |

Not used, and why:
- **Globe:** the replica also drops it for wide shots.
- **1970s civil-defence parchment beat:** it needs new narration plus source verification (Civil Defence Act 1975), so it was not added without approval.
- **DashMeasure:** a straight-line vs route distance comparison would confuse the 610 m walk message.

## QC (final)
- **Layout:** 0 flags at 10 fps, with no allowed spans either (`ggt/qc/final_*`).
  - The QC is stricter as of 22:40. Any element still cut by the frame edge after 0.3 s on screen is now a `clip` error, moving or not.
  - Unknown actor classes are boxed instead of skipped, and the route label is boxed too.
  - On the 22:29 build, the new rule caught China/Japan being pushed off-screen at 3.55–3.75 s. Fixed: those labels now end before the push-in.
- **Flag character:** enlarged 210 → 260 px and placed at (0.27 W, 0.205 H), beside the siren and fully inside the safe margins.
- **flag_before_after.jpg:** now shows full frames. The old sheet's crop window was hiding the top and left edges.
- **Loudness:** −17.1 LUFS, −2.9 dBTP.
- **Sea streak:** 0.212.
- **Land-seam:**
  - Flagged at 13.5 and 17.0 s (scores 5.3 and 4.3). Overlay check: these are the urban dot-cluster edge and mountain ridges, not seams.
  - Flagged at 18.0 s: this is the page-flip edge, by design.
- **Sharpness:** median 16.1 (v1 16.7).

## Licences
- Natural Earth (public domain).
- NASA Blue Marble NG via GIBS (public domain; attribution added to `meta.json`).
- EOX s2cloudless 2016 layer (CC BY 4.0).
- OSM (ODbL).
- Kenney SFX (CC0).
- Music "Curious Kitten": licence still unverified.
