#!/usr/bin/env python3
"""Measure a non-GGT reference group (e.g. biblical map Shorts from other channels) with the SAME
video/audio extractors as extract_ggt_presets.py, so ranges are directly comparable.
Writes per-video stats + aggregate (median/p10/p90)."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import extract_ggt_presets as E  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mp4-dir", type=Path, required=True)
    ap.add_argument("--group", required=True)
    ap.add_argument("--sources", type=Path, default=None, help="optional JSON {id: {title, channel, views, url}}")
    ap.add_argument("--tmp-dir", type=Path, default=Path("/workspace/flipcut-work/tmp_audio_ref"))
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    args.tmp_dir.mkdir(parents=True, exist_ok=True)
    src = json.loads(args.sources.read_text()) if args.sources else {}
    rows = []
    for m in sorted(args.mp4_dir.glob("*.mp4")):
        vid = m.stem.split("_", 1)[1].replace(".trunc", "") if "_" in m.stem else m.stem
        print(f"[measure] {args.group} {vid}", flush=True)
        v = E.extract_video_stats(m)
        a = E.extract_audio_stats(m, args.tmp_dir)
        if v:
            rows.append({"id": vid, **src.get(vid, {}), "truncated": ".trunc" in m.name, "video": v, "audio": a})
    shutil.rmtree(args.tmp_dir, ignore_errors=True)
    out = {"schema": "flipcut.reference_group/1.0", "group": args.group, "n": len(rows),
           "aggregate": E.aggregate_video_group(rows), "per_video": rows}
    args.out.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote {args.out} ({len(rows)} videos)")


if __name__ == "__main__":
    main()
