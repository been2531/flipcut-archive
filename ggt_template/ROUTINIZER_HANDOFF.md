# Routinizer handoff — GlobeFlip episode builder

No bot / no AI after `script.md`, `story.json` and `sources.json` are written.

## Command

From the factory-ready repo root (`wt-ggt-factory-ready`):

```
python3 /home/box/routinizer/rz_loadgate.py run --timeout 7200 -- \
  python -m ggt_template.make_episode ggt_template/pilots/<slug> --review
```

After the owner approves `out/caption_sheet.jpg`, `out/shot_list.md` and `out/reference_applied_sheet.jpg` (REFERENCE_APPLIED must read `applied == applicable`):

```
python3 /home/box/routinizer/rz_loadgate.py run --timeout 7200 -- \
  python -m ggt_template.make_episode ggt_template/pilots/<slug>
```

Wrapper: `python3 scripts/make_episode.py <episode_dir> [--review]`.

## Inputs (episode folder)

- `script.md` — narration under `## Narration` (one idea per line)
- `story.json` — shots (`beats` with `focus`, `caption`, `narration`, `modules`, `techniques`, `shot_type`), `basemap`, `cut.on_word`, `reference.not_applicable`
- `sources.json` — locked claims

## Outputs

- `--review`: `out/caption_sheet.jpg`, `out/shot_list.md`, `out/reference_applied.json`, `out/reference_applied_sheet.jpg`, `out/result.json`, `out/tts/`
- full run: plus `out/<slug>.mp4` (AAC), loudness around −14 LUFS

On failure: non-zero exit and a short Korean ❌ to Telegram (`GlobeFlip`), no technical detail.

Yield to interactive bots via `rz_loadgate`. The process sets `RZ_GATED=1` after the gate opens (or inherits it from `rz_loadgate.py run`).
