#!/usr/bin/env python3
"""Generate the raw generation plates for the docu bank (one `images` call each).

  python3 docu_gen.py                 # only missing raws
  python3 docu_gen.py --id unit_x     # one piece (overwrites)
  python3 docu_gen.py --era modern    # one era
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from docu_assets import RAW, SPECS, prompt_for  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", default="")
    ap.add_argument("--era", default="")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    todo = [s for s in SPECS
            if (not a.id or s[0] == a.id) and (not a.era or s[1] == a.era)]
    for spec in todo:
        aid = spec[0]
        out = RAW / f"{aid}.png"
        if out.exists() and not (a.force or a.id):
            print(f"  skip {aid} (raw exists)")
            continue
        r = subprocess.run(["images", prompt_for(aid), "--out", str(out)],
                           capture_output=True, text=True)
        ok = out.exists() and out.stat().st_size > 20000
        print(f"  {aid:26s} {'ok' if ok else 'FAIL'} {r.stdout.strip()[:120]}")
        if not ok:
            print(r.stderr[:400])


if __name__ == "__main__":
    main()
