# ggt_learning — reproducibility & portability

## Setup
```
python3 -m pip install -r requirements.txt     # numpy, opencv-python-headless, Pillow, PyYAML, pyshp, shapely, edge-tts, pytest
# ffmpeg/ffprobe on PATH, or FLIPCUT_FFMPEG / FLIPCUT_FFPROBE
```
Fonts are vendored in `fonts/` (Anton, Inter; SIL OFL 1.1, licences alongside). Override with `FLIPCUT_FONTS_DIR`.
Other env vars (all optional): `FLIPCUT_GGT_REF_DIR` (reference MP4s, only to re-measure), `FLIPCUT_OUT_DIR`,
`FLIPCUT_WORK_DIR`. See `ggt_env.py`.

## Presets
* `make presets-measure` — stage 1+2: measure local GGT MP4s (slow; MP4s are not committed) and aggregate.
* `make presets` — stage 2 only: re-aggregate `geoglobetales_presets.json` from its committed `per_video_measurements`.
* `make check-presets` (or `python3 check_presets.py && python3 build_rules_ranges.py --check`) — byte-exact
  regeneration gate + rules.yaml generated block in sync.
Aggregation inputs are all in-repo: `flipcut/research/ggt_recent_analysis/meta_all168_full.json`,
`flipcut/research/ggt_precision/raw/`, `inputs/playlist_presets.json` (snapshot), `inputs/refs_metrics_summary.json`.

Re-downloading reference shorts (YouTube bot-checks plain yt-dlp): yt-dlp with the `tv_embedded` client, a bgutil
PO-token provider and `--remote-components ejs:github`, `-f "bv*[height<=640]+ba/b"`.

## Linework, checklist, batch QC
* `make linework` — regenerate `linework_policy.json` (measurement-line widths). With reference
  MP4s (`FLIPCUT_GGT_REF_DIR`) it measures real 1080p frames and flips
  `provenance.measured_1080p` to true; without them it regenerates the documented derivation.
  `make check-linework` is the byte-exact gate (tests call it).
* `make checklist` — writes `QC_CHECKLIST.md` + `qc_checklist.json` (38 items: script binding,
  terrain/spline/DEM, assets/linework, captions, camera/motion, audio, zoom, asset motion,
  script flow, pacing) with the threshold and the measured source of every item.
* `make batch` — the 30-case battery (6 regions x 5 scene/composition variants). Writes
  `batch_out/BATCH_QC_REPORT.md`, `batch_qc.json` and a contact sheet. `--skip-prep` reuses
  prepared plates (~95 s). The committed run is `BATCH_QC_REPORT.md` + `batch_qc_result.json` +
  `BATCH_QC_SHEET.png` in this directory.

## Tests
`make test` / `python3 -m pytest -q tests` — dark-box detector (incl. the outline-less plate), caption
baseline/width, glide bound, border stroke / LOD crossfade, presets reproducibility, env/font
portability, rules sync, territory spline (area/shared border/clamp), thin linework policy and
stroke measurement, checklist sync, and a 2-case batch smoke run.
