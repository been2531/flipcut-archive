"""Episode scoping for the shared v2 modules.

Until 2026-11-17 every driver (`render_v2`, `render_frames`, `qc_v2`,
`dwell_audit`, `make_sheet`, `make_strip`) read `work/ggt_v2/story_v2.json` and
`work/ggt_v2/out/` directly, because the UK test was the only episode. The
Darien Gap pass runs the same modules from a sub-folder, so the episode root
becomes one variable:

    GGT_EP=/workspace/work/ggt_v2/episodes/darien_gap python3 qc_v2.py

With `GGT_EP` unset the root is `work/ggt_v2` itself, which keeps every earlier
command and every number in the README reproducible unchanged.

An episode folder holds:

    story_v2.json        the authored story (beats, camera keys, overlays)
    ref_stills/          reference frames named t<seconds>.jpg (or .png)
    ref/                 measured reference data (transcript, word times)
    audio/<take_dir>/    TTS takes + takes.json
    out/                 master timeline, mix, segments, QC reports
"""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def ep_dir() -> Path:
    p = os.environ.get("GGT_EP")
    return Path(p).resolve() if p else ROOT


def story_path()           -> Path: return ep_dir() / "story_v2.json"
def out_dir()              -> Path:
    d = ep_dir() / "out"
    d.mkdir(parents=True, exist_ok=True)
    return d
def ref_dir()              -> Path: return ep_dir() / "ref"
def stills_dir()           -> Path: return ep_dir() / "ref_stills"
def seg_dir()              -> Path:
    d = out_dir() / "seg_v2"
    d.mkdir(parents=True, exist_ok=True)
    return d


def load():
    """(story, master timeline) for the current episode."""
    story = json.loads(story_path().read_text())
    tl = json.loads((out_dir() / "master_timeline.json").read_text())
    return story, tl
