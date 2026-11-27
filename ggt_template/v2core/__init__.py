"""v2 engine core — AUDIO_FIRST + burst camera + plate/compositor + qc_v2.

This package *is* the v2 engine moved inside the archive's codebase, so the two
pipelines stop being two trees:

    ggt_template/                  v1 factory (modules/, engine.py, make_episode.py)
      modules/                     basemap styles, qc gates, refdevices, story graph
      assets/                      icons/extrude, icons/props, models3d, blasts,
                                   emblems, flags, portraits, basemaps/ (v2 plates)
      v2core/                      v2 engine (this package)
      episodes/v2/<name>/          v2 episodes (story_v2.json, ref, audio, out)
      assets_bridge.py             the only place v-efficacy code touches v1 assets
      ggt.py                       one CLI for both engines

Imports are still short (`import comp`, `import render_v2`) because every module
in this directory is put on `sys.path` by the import below — that keeps the v2
sources byte-comparable with the README's measured numbers. The archive root is
also on the path, which is how `modules.core` and `paths` are reached.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARCH = HERE.parent
for _p in (str(HERE), str(ARCH)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
