# REPORT — netherlands-maeslant ggt-nl-t1 (2026-10-22 KST)
Built on the Tokyo t6b GGT template; preflight (geo_template/preflight.py) passed before a single full render (EPJ=2; EPJ=6 would OOM at ~4.6 GB/process).
Final: netherlands-maeslant.mp4 (61.7 s). Preview: ggt/qc/netherlands-maeslant_preview720.mp4. doNotUpload=true; not in READY_v2.
Backups: netherlands-maeslant_v2_backup.mp4, meta_v2_backup.json, result_v2_backup.json.
## Sources / licences
- Aerials: PDOK Luchtfoto Actueel Ortho25, CC BY 4.0 (real gates digitally removed; gates drawn from measured geometry).
- Satellite: EOX Sentinel-2 cloudless 2016 (s2maps.eu), CC BY 4.0, contains modified Copernicus Sentinel data 2016.
- Natural Earth admin-0/1 (public domain); NASA Blue Marble (public domain).
- Icons: Microsoft Fluent Emoji 3D, MIT. Font: Fredoka, SIL OFL 1.1. Captions: Roboto.
- Music: "The Curious Kitten" – Aaron Kenny, YouTube Audio Library (no attribution required; re-download from YouTube Studio before any upload).
- Narration: AI voice (Supertonic TTS). Category 27, not made for kids.
- Facts: Rijkswaterstaat storm Pia (all six storm surge barriers closed 21 Dec 2023): https://www.rijkswaterstaat.nl/nieuws/archief/2023/12/storm-pia
## Schematic elements (stated in description)
Dike-breach X marks, new 80 km coastline line, dock outlines, ship, gate/ball-joint drawings.
## Icon choices
door (L01 doors), 1st_place_medal (bigger), cloud_with_lightning_and_rain + full_moon (storm + spring tide), busts_in_silhouette (people), water_wave + NoSign (not in water), ship (ships pass), water_wave (+3 m), droplet badge (fill), spiral_calendar + check_mark_button (September test), cloud_with_lightning (Dec 2023), shield (barriers), busts (2 million).

## t3 (2026-10-22): graphics upgrade
- **Phenomena drawn as graphics, not icons:**
  - L06/L20 storm: cyclone cloud deck + rain + flash (StormFX).
  - L06–L08 1953 flood: water fill spreading over Zeeland (schematic extent).
  - L14–L17 surge: up the real channel (water mask from the PDOK aerial), stopping at the closed gates.
- **Hero focus:** a trace of the gates on every beat that narrates the barrier (ring + darkening on L02/L11/L15), the "Maeslant gates" callout, and the swing ghost trail.
- **Delta Works:** traces of the real dams from OSM (ODbL) replace the brick badges.
- **Ship:** a procedural top-down container ship at true scale, with contact shadow and wake, moving along the real channel (ShipFX).
- **Icons:** door dropped (flat); medal → trophy; people/wave/lightning/droplet/computer/hourglass removed; "2 hours" is a BigNum.
- Backups: *_t1_backup.*, ggt/netherlands-maeslant_t1.mp4, ggt/build_ggt/parts_t1, ep_ggt.py.bak_t1/.bak_t2.

## t4 (2026-10-22, upload build) — installed as netherlands-maeslant.mp4
- Removed the full_moon orb badge (storm beat) and the calendar icon; dates are now premium BigNums: "1953", "Feb 1, 1953", "September", "Dec 2023".
- "Two giant doors": HeroFocus ring/dim on the real gate geometry at the coast (no door icon). Delta Works dams: thicker glow traces (core 5, glow 18, draw-on 0.5 s, staggered) from OSM (ODbL).
- Close-up layers ms14_ng_v2 / ms16c_ng_v2 (saturation x1.32, contrast x1.04): preflight still saturation median ~0.47.
- Music: self-made synth BGM (/workspace/next6/bgm/loop75-a.wav, make_bgm.py, no samples). The "Curious Kitten" mp3 was a third-party re-upload copy, so it is no longer used anywhere.
- preflight: ambiguous-icon ban (calendar, moon/orb/disc/sphere/coin/plain circles) + unlabeled badges fail; still threshold tightened to |zv|<0.08 / pv<0.04 after this render (optical 1.8 s still at 12.5-14.2 s, storm-intro drift ease-in, which 0.06 missed).
- QC: I -17.0 LUFS, TP -2.9 dBFS; optical camera moving 80.5 %, longest still 1.8 s (12.5-14.2 s), gate close-ups <= 1.6 s. 0.5 s review: no orb or calendar, dates readable, no clipped text.
- Renders for this episode: t1, t3, t4 full + 1 gate-segment preview.
