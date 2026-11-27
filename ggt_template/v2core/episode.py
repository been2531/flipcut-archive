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

def _ensure_ffmpeg_on_path():
    """v1 code shells out to bare `ffmpeg`; this box ships it via imageio.

    imageio's binary is named `ffmpeg-linux-x86_64-v9.0.2`, so putting its folder
    on PATH is not enough — a `ffmpeg` shim is linked once into v2core/bin and
    that folder goes first, which is also where `episode.ffmpeg()` looks.
    """
    import os
    import shutil
    if shutil.which("ffmpeg"):
        return
    try:
        import imageio_ffmpeg
        exe = Path(imageio_ffmpeg.get_ffmpeg_exe())
        bindir = Path(__file__).resolve().parent / "bin"
        bindir.mkdir(parents=True, exist_ok=True)
        shim = bindir / "ffmpeg"
        if not shim.exists():
            shim.symlink_to(exe)
        os.environ["PATH"] = str(bindir) + os.pathsep + os.environ.get("PATH", "")
    except Exception:                                             # noqa: BLE001
        pass


_ensure_ffmpeg_on_path()

ROOT = Path(__file__).resolve().parent          # v2core/
EPISODES = ROOT.parent / "episodes" / "v2"


def ep_dir() -> Path:
    """Episode root: GGT_EP, else episodes/v2/<GGT_EPISODE>, else episodes/v2/uk."""
    p = os.environ.get("GGT_EP")
    if p:
        return Path(p).resolve()
    return EPISODES / (os.environ.get("GGT_EPISODE") or "uk")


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


def timeline_path() -> Path:
    """Authored timeline beside the story, else the generated out/ copy."""
    side = ep_dir() / "timeline.json"
    return side if side.is_file() else out_dir() / "master_timeline.json"


def load():
    """(story, master timeline) for the current episode."""
    story = json.loads(story_path().read_text())
    tl = json.loads(timeline_path().read_text())
    # the story compiler (subject cover, gap carry, number context) runs on the
    # timed story, so render, mix, QC and the sheet all see the same devices
    import autodirect
    return autodirect.compile_story(story, tl), tl


def load_raw():
    """(authored story, master timeline) with no compiler pass."""
    story = json.loads(story_path().read_text())
    tl = json.loads(timeline_path().read_text())
    return story, tl


def out_root() -> Path:
    """Where rendered deliverables go (sheets, test mp4). Default: /workspace/downloads."""
    d = Path(os.environ.get("GGT_OUT") or "/workspace/downloads")
    d.mkdir(parents=True, exist_ok=True)
    return d


def ffmpeg() -> str:
    """The ffmpeg binary: v2core/bin (if present), imageio's build, then PATH."""
    local = ROOT / "bin" / "ffmpeg"
    if local.exists():
        return str(local)
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:                                             # noqa: BLE001
        return "ffmpeg"
