# GGT template (GlobeFlip map Shorts)
Build: `python3 ggt_build.py build <slug>`. Exit 0 = every stage ok. Stages: validate → tts → check → render → mix → mux → sheet → layout → package → cleanup. It writes `country/<slug>/ggt/build_summary.json`.
AI-written inputs in `country/<slug>/`: `ggt/episode.json` (variant, props, check_ignore), `ggt/lines.json`, `ggt/FACTCHECK.json` (lines_sha must match), `ggt/scenes.py` (choreography using engine.py), `meta.json` (24 localizations, no thumbnail_file).
Engine defaults (v2, 2026-11-04, from research/ggt_refs/COMPARE.md):
- `apply_drift()`: every camera hold becomes a slow pull-back (4.5 %/s, max 14 % per hold), so the frame never freezes.
- `hook_flyin(HV)`: fly in from 1.7× wider during 0-1 s. `cover_t` is the landing frame (+0.15 s).
- Captions sit at `CAP_Y=1400` (out of the Shorts title/button overlay).
- `tail=0.6` s after the last word (loop).
- Checker (`scenes.py check`) blocks on CUT, OVERLAP, UI (bbox below y=1500 or in the right button column), and STATIC (>3 s with no camera change or new element).
Imagery: NASA Blue Marble + Natural Earth (public domain), or EOX s2cloudless **2016** (CC BY 4.0, credit in the description). Never Esri, Google, or EOX 2018+.
