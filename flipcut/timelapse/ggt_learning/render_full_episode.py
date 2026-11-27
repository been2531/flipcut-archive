#!/usr/bin/env python3
"""Red Sea / Bab el-Mandeb episode — kept as a CLI, nothing else.

The staging that used to live here (ships, wakes, strikes, camera events, per-beat typography)
now lives in `episodes/red_sea.yaml` and is rendered by `episode_render.py` through the shared
ops in that file + `episode_kit.py` + `selector.yaml` / `learned_usage_rules.json`.

    python3 render_full_episode.py [--plates-dir DIR] [--out-mp4 PATH] [--dry-run]

Same output as `python3 episode_render.py --spec episodes/red_sea.yaml`; `make episode
SPEC=episodes/red_sea.yaml` is the entry point for any episode, this file only for the Red Sea.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import episode_render as EP  # noqa: E402
import ggt_env as GE  # noqa: E402

SPEC = HERE / "episodes" / "red_sea.yaml"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Render the Red Sea episode from its spec.")
    ap.add_argument("--spec", type=Path, default=SPEC, help="defaults to episodes/red_sea.yaml")
    ap.add_argument("--plates-dir", type=Path, default=HERE / "batch_out" / "plates")
    ap.add_argument("--out-mp4", type=Path, default=None)
    ap.add_argument("--work-dir", type=Path, default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    spec = EP.load_spec(args.spec)
    out = args.out_mp4 or (GE.out_dir() / f"{spec['id']}_v8c.mp4")
    work = args.work_dir or (GE.work_dir("flipcut_full_ep") / spec["id"])
    EP.render(args.spec, out, args.plates_dir, work, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
