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

## Grammar tables (design / motion / audio / narrative)

`learned_grammar.json` is the single source of truth for how a copy should look, move, sound, be
told, and where it must stay clear of the mobile UI. 74 rules in six families:

| family | rules |
|---|---|
| `visual` | plate ink (ocean/land hex+HSV, saturation cap, vignette, focus dim, neon p90, grade temp), country shaping (diagonal hatch, border hairline, glow rim, chokepoint ring, fill/mute/glow shares, fill appear), typography grammar (no box behind type, accent ink, stroke, caption band, place/number caps, leader line, compact chip, min dwell, our measured px), six plate presets + swap, prop scale/heading/badge |
| `motion` | exp_out easing+k, camera hold window, ident zoom, ident hold + speed cap, asset cruise cap, settle tau, overlay stack stride + pop-in fade |
| `audio` | narration WPM + pause bands, SFX density per 10 s, silence/speech/music split, cue offset (unmeasured), mix duck + true peak, caption emphasis contrast |
| `narrative` | 0-3 s hook, shot length, transition census, per-screen density cap, episode length band, Coggnize title grammar, ending shape |
| `continuity` | min shot, cut cue, transition kinds, edge smear (12/20 px), caption crossfade overlap, zoom-through <=0.5 s, plate seam luma |
| `safe_zone` | top 14 % header, bottom 30 % UI/caption band, 54 px side margin, right action rail |

Every rule is pulled from a committed measurement file at build time (the build stops if that path
is gone) and carries `provenance` (measured / measured_partial / derived / proposal / unmeasured),
a `gate` (FAIL / WARN / SKIP - a proposal never fails a render) and a `consumer` (`module.symbol`).

```
make coggnize-catalog                 # -> coggnize_catalog.json (10 videos: 4 measured, 6 metadata-only)
make grammar                          # -> learned_grammar.json
make check-grammar                    # byte-exact + declared consumers + 57/10 coverage
make grammar-checklist                # -> GRAMMAR_CHECKLIST.md (21 items, 6 domains)
make qc-grammar SUBJECT=subject.json  # G-GRAMMAR over one episode subject
```

Linkage is tested, not asserted: `tests/test_grammar_render_link.py` writes a modified copy of the
learned JSON, renders through the renderer's own draw functions (`episode_render.op_dot`,
`text_styles.TextStyles.draw`, `episode_render._narr_ramp`) and fails unless the pixels move.

## One command on the Grok bot PC (`run_bot_learning.py`)

The six catalogued Coggnize ids have no pixels yet on the dev box (bot-gated player, see
`flipcut/research/grok_bot_learning_request.md`). On a host that can fetch them, one command does
everything:

```
python -m flipcut.timelapse.ggt_learning.run_bot_learning --cookies-from-browser chrome
python -m flipcut.timelapse.ggt_learning.run_bot_learning --dry-run      # plan only, writes nothing
python -m flipcut.timelapse.ggt_learning.run_bot_learning --skip-download # rebuild + verify, no network
```

| stage | what it does | where it lands |
|---|---|---|
| S0 preflight | python/deps, real `ffmpeg`+`ffprobe` (csv output), `yt-dlp`, fonts, every SSOT source file | console + report |
| S1 download | catalogued ids without a `per_video` record + `--ids`/`--ids-file`/`--channel`; skips measured ids and existing MP4s; tries several `player_client`s, honours cookies, verifies duration with ffprobe | `bot_learning_out/mp4/<id>.mp4` |
| S2 extract | `audit_coverage.audit_video` (pixels, colour, motion, audio, type/cuts, mobile safe zone) then `six_domain.summarise` against all 74 rules (41 are readable from one video; the rest are style choices or need native res / a transcript / event alignment, each with a written reason) | `…/coverage_audit/per_video/<id>.json`, `…/six_domain/<id>.json` |
| S3 merge | `inputs/coggnize_measured_extra.json` + the exactly-addable fields of `learned_coverage.json` (`n_cog_audited`, `transitions.coggnize`, `region.red_fill_video_share_cog`); pooled 57-video statistics are kept untouched (`--full-corpus` recomputes them when the GGT MP4s are present) | those two files (+ `.bak`) |
| S4 rebuild | catalog → grammar → checklist `--check` → byte-exact `--check` ×2 → `pytest tests/test_grammar_ssot.py tests/test_grammar_render_link.py` | the committed tables |
| S5 report | preflight, targets, per-video six-domain table, merge diff, gate results, next commands | `bot_learning_out/SUMMARY.md`, `summary.json` |

Exit codes: `0` ok · `2` missing tool/precondition · `3` gate or test failure · `4` download failure.
Re-running is safe: fetched MP4s and existing `per_video` records are skipped, and a merged id is
never counted twice. `make bot-learning`, `make bot-learning-dry`, `make bot-learning-existing`
wrap the three modes.

## Tests
`make test` / `python3 -m pytest -q tests` — dark-box detector (incl. the outline-less plate), caption
baseline/width, glide bound, border stroke / LOD crossfade, presets reproducibility, env/font
portability, rules sync, territory spline (area/shared border/clamp), thin linework policy and
stroke measurement, checklist sync, and a 2-case batch smoke run.

## Episodes from a spec (one script -> one mp4) and the plate ladder

```
make episode SPEC=episodes/red_sea.yaml          # Red Sea / Bab el-Mandeb, 86 s
make episode SPEC=episodes/panama_canal.yaml     # Panama Canal, 43 s (same code, new spec)
make check-episode SPEC=episodes/red_sea.yaml    # schema/op validation only
python3 episode_render.py --spec episodes/<id>.yaml --out-mp4 out/<id>.mp4 \
    --plates-dir batch_out/plates --work-dir out/work/<id>
```

* `episodes/<id>.yaml` holds the whole piece: narration lines, beats, region, geo points/routes/
  zones, objects and the ordered staging ops of each beat (`dot ring label number measure route
  ship strikes unit fx wash`). The runner knows nothing about the Red Sea; `render_full_episode.py`
  is now a thin wrapper over `episodes/red_sea.yaml`.
* Which module may run on a beat is decided by `selector.select()` over
  `learned_usage_rules.json` (from `learn_usage_rules.py`), not by the spec. IdentZoom is
  size-driven (target on-screen px), and no generic English type tag is ever drawn
  (`qc_generic_tags`).
* Narration timing ships with the spec (`episodes/<id>.timing.json` + `episodes/tts/<id>/*.mp3`);
  a render never calls TTS and the same spec produces the same frames.
  Regenerate with `python3 make_episode_timing.py --spec episodes/<id>.yaml` (real edge-tts; it refuses
  silent audio, and a test checks every committed mp3 is speech).
* QC sidecars per render: `.episode_qc.json` (camera/border/banding/generic tags/occlusion/
  audio/label gates), `.camera_qc.json`, `.border_qc.json`, `.ident_zoom.json`, `.label_traces.json`,
  `.region_frames.json`, `.label_qc.json`, `.spec_echo.json`, `.motion_traces.json`, plus
  `qc_audio_pace.py` and `qc_motion_strip.py` on the mp4.

### Label / territory gates (`qc_labels_region.py`)

The runner calls these itself and a FAIL fails the render; every gate has a real denominator
(`tracks {}` or `n_frames: 0` is a FAIL, not a pass).

| gate | rule | threshold source |
|---|---|---|
| G-LBL-DWELL | every visible run of a label | `typography.min_dwell_s` 1.0 s (presets `caption_and_labels`) |
| G-LBL-FLICKER | same text back inside `flicker_gap_s` | 0.6 s (rules `label_visibility`) |
| G-LBL-CLIP | whole bbox inside the frame for >=95% of visible frames | `label_visibility` |
| G-LBL-OCC | <=1% of visible frames with >=8% bbox on an asset/route; 0 caption-band frames | request §6 |
| G-LBL-SPEED | >=85% of label frames under the pan p90 | `max_speed_px_s` 406 px/s (presets camera bounds x 1080) |
| G-LBL-ANCHOR | dodge <= `anchor_drift_max_px` (60), <= `drift_px_per_frame` (4) | rules `label_visibility` |
| G-LBL-COUNT | <= `max_labels` 4 at once | presets `max_labels_on_screen` |
| G-REGION | every spec `wash` beat appears <= 0.8 s, holds >= 1.0 s, has a glow frame | `region.appear_s` 0.55 s + settle |
| G-IDENT-HOLD | ident hold inside `ident_hold_s_bounds` | 0.8-1.2 s (style tokens) |
| G-STAGING | every asset an op draws is staged | spec ops vs scene assets |
| G-QC-LIVE | the gates evaluated something | tracks/frames/events/labels > 0 |

Tokens live in `style_system.py` (`typography.*`, `route.*`), sourced from `rules.yaml`
`label_visibility` / `route_policy` and `geoglobetales_presets.json` - no value is hardcoded in the
renderer.

### QC audit without encoding

On a small box the 1080x1920 encode dominates a full render; the same frame loop can be walked
without writing video and the gates judged from the traces:

```
python3 episode_render.py --spec episodes/red_sea.yaml --audit-fps 10 --to-s 30 \
    --dump outq/red_sea_a.json --plates-dir batch_out/plates
python3 episode_render.py --spec episodes/red_sea.yaml --audit-fps 10 --from-s 29.2 --to-s 57.2 \
    --dump outq/red_sea_b.json --plates-dir batch_out/plates     # 2 s warm-up replays the state
python3 qc_labels_region.py --merge outq/red_sea_a.json outq/red_sea_b.json --out outq/red_sea.label_qc.json
```

A chunk after the first replays 2 s before its start (not recorded) so label/zoom/wake state matches
a single continuous pass; `--merge` lets a later chunk supersede the earlier one's overlap.

Plates come from `region_plates.py`, the same ladder the batch QC measures: one z6 plate over the
region, one z7 plate over region + mid-view margin, and z8 tiles over the tight views a case or an
episode actually visits (tile spacing smaller than the tight view, pixel budget 9.5 Mpx per plate).
Every plate is cached by a hash of its box, so changing a margin or the budget never reuses a stale
plate for a new box.
