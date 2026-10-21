# korea-shelters — GGT-style rebuild (2026-10-21 KST)

`doNotUpload: true` (unchanged). The title in meta.json is unchanged. The description was updated: the Grok/AI illustration line is gone, the music credit and SFX credit were fixed, and the reason note was updated.

## Files
| file | what |
|---|---|
| `korea-shelters.mp4` | **new GGT build**, 44.4 s, 1080x1920 |
| `korea-shelters_clean2.mp4` | previous Clean v2 (31.3 s), kept |
| `korea-shelters_preview_720.mp4` | compact preview (6.1 MB) |
| `ggt/ep_ggt.py` | episode script; `ggt/qc_k.py` layout QC; `ggt/sheets.py` sheets; `ggt/sharp_seam.py` |
| `ggt/qc/QC_SUMMARY.md` | all QC numbers |
| `ggt/qc/beats_new_vs_clean2.jpg` | 1 s beat sheet: clean v2 vs new |
| `ggt/qc/parity_orig_replica_new.jpg` | 1 s style-parity sheet: GGT original, our replica, new Korea |
| `ggt/qc/destreak_korea_before_after.jpg` (+ `_full`) | same frames with the map pre-clean off vs on, normal and 4× contrast |
| `meta_clean2.json` | previous meta.json backup |

## Story and length (44.4 s)
Hook: "Where would you run…" → about 17,000 shelters (count-up to the real 17,103) → not bunkers → apartment basements, subway stations, underground malls (category highlight in Seoul) → government sites only, then on 30 June 2023 Naver / Kakao Map / T map → search → the nearest real shelter, 610 m / 8 min walk on OSM streets → national pull-back → "Now… think fast" back to the opening view (seamless loop).
It runs a bit past the 35–45 s target band's midpoint because the walk-route beat (FlipCut's own data: the route, the 610 m pill and the 8-minute clock) needs about 6 s to read.

## GGT look (from the replica framework)
- Hard-cut KeyCam shots and roll on the wide satellite shots (−10° → −4°; streets are flat).
- ggt2 fitted LUT grade, plus the new destreak pre-clean.
- Floating flag cut-out (lift 55 px, muted tint, thin edge) that drops onto the map on "under your feet".
- A flag wipe-fill reveal on the parchment ("ggt" style) beat.
- Map lettering:
  - Playfair Display SC on the parchment beat;
  - Roboto 800 white labels on the satellite (as in the GGT satellite shots).
- Big serif numbers (17,103 count-up; 8 MIN).
- Illustrated vector props at replica sizes:
  - siren, shelter sign, bunker + tree with X, tower, train, bag;
  - browser window, calendar JUN 30 2023, phone with N/K/T tiles;
  - magnifier, shelter pin, clock.
- GGT captions (Roboto, 46 px, 2–4 word chunks timed to words).
- Kenney CC0 SFX with stereo/level variation (39 events).

Interpretation: map labels, the counted number, dates on the calendar and the route pill are treated as GGT map elements. There is no burned title, no source line and no end card; captions are the only running text.

## Voice
- Supertonic M1, one continuous read at 0.97x. Two takes were made; take 1 was picked (its pause structure is clean; the first take's alignment was weaker).
- The take is split at mid-pauses into per-line files with no inserted gaps, so the read stays continuous.
- Word times come from per-pause-segment Whisper (medium.en) matched to the script. The words of L01/L02 are interpolated within each segment.

## Data (official / open)
- safekorea civil-defence shelter registry, Oct 2017 snapshot: 17,103 points, categories.
- Ministry of the Interior and Safety briefing (29 Jun 2023) for "about 17,000" and the 30 Jun 2023 map-app launch.
- OSM streets (ODbL); route = shortest OSM path from the street corner to the nearest registry shelter: 610 m, 8 min at 80 m/min.
- Natural Earth borders; EOX Sentinel-2 cloudless (CC BY 4.0); public-domain flag.
- No AI images and no Grok.

## Vertical streaks (user feedback) — cause and fix
- **Cause:** the GGT LUT grade amplified the source mosaics' JPEG chroma blocks (column-aligned) and seabed ridges in the sea, plus Sentinel-2 swath stripes on land. It was not tile seams, mip-mapping, roll resampling or grain.
- **Fix:** in the shared renderer (`remake/b1v3/mapr3.py`, opt-in `set_preclean`, `PRECLEAN_VER` v4) the mosaic is pre-cleaned before the grade:
  - edge-aware chroma deblock;
  - sea-only smoothing (coasts, light shelf water and ice excluded);
  - bounded land destripe;
  - dither.
- An earlier version left pink stripes on ice; v4 fixed that.
- Both the replica (pass 9) and Korea use it. Episodes that don't opt in are unchanged.
- **Detector:** `geo_template/streak_qc.py` measures vertically coherent high-pass energy on open sea (and on land).
  - Replica: sea median 0.706 → 0.240 (original 0.489), flags 18 → 0, gap2 not worse anywhere.
  - Korea: 0.212 vs clean v2 0.754.

## QC (details in `ggt/qc/QC_SUMMARY.md`)
- Layout QC at 10 fps: 0 flags. The only items are 2 allowed margin spans while labels move during a zoom.
- −17.1 LUFS / −2.5 dBTP.
- Loop seam smaller than a normal frame step.

## Known gaps / to confirm
- Music "Curious Kitten" (ncalib no-copyright library, believed Aaron Kenny / YouTube Audio Library). The licence is **not verified**; confirm before any upload.
- The registry is a 2017 snapshot, so individual sites may have changed since; the narration says "about 17,000".
- Props are vector, not GGT's hand-painted art. The voice timbre differs from GGT.
- Sharpness metric is lower than clean v2 (smoothed sea, parchment beat, fewer big title texts). The street close-up is crisp.
