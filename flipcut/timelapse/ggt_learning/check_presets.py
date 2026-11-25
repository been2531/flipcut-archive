#!/usr/bin/env python3
"""Reproducibility gate: re-aggregate geoglobetales_presets.json from its own committed
per_video_measurements, re-apply best_reference_examples.json, and require a byte-exact match.

  python3 check_presets.py            # exit 0 = reproducible, 1 = drift (prints first diff)
  make -C flipcut/timelapse/ggt_learning check-presets
"""
from __future__ import annotations

import difflib
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRESETS = HERE / "geoglobetales_presets.json"
CATALOG = HERE / "best_reference_examples.json"


def regenerate(src: Path, out: Path) -> None:
    raw = Path(out).with_name("regen_raw.json")
    subprocess.run([sys.executable, str(HERE / "extract_ggt_presets.py"), "--from-measurements", str(src), "--out", str(raw)],
                   check=True, stdout=subprocess.DEVNULL)
    merge_cmd = [sys.executable, str(HERE / "merge_presets.py"), "--base", str(raw), "--out", str(out)]
    if CATALOG.is_file():
        merge_cmd.extend(["--catalog", str(CATALOG)])
    subprocess.run(merge_cmd, check=True, stdout=subprocess.DEVNULL)


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "regen.json"
        regenerate(PRESETS, out)
        a, b = PRESETS.read_bytes(), out.read_bytes()
        if a == b:
            print(f"OK: {PRESETS.name} regenerates byte-exact ({len(a)} bytes)")
            return 0
        diff = difflib.unified_diff(a.decode().splitlines(), b.decode().splitlines(), "committed", "regenerated", lineterm="", n=1)
        print("DRIFT:\n" + "\n".join(list(diff)[:40]))
        return 1


if __name__ == "__main__":
    sys.exit(main())
