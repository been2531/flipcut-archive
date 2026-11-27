#!/usr/bin/env python3
"""Generate the raw Civ-style miniatures on a flat magenta key.

    python3 gen_assets.py                # all missing, 4 in parallel
    python3 gen_assets.py --only unit_army_egypt,unit_ship_galley
    python3 gen_assets.py --force unit_army_egypt

Raw output: assets_civ/raw/<id>.png   (kept — they are the generation record)
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from specs import SPECS, STYLE  # noqa: E402

RAW = HERE / "raw"


def one(spec, force=False):
    aid, era, cat, fit, ko, subject = spec
    out = RAW / f"{aid}.png"
    if out.exists() and not force:
        return aid, "skip"
    prompt = f"{subject}. {STYLE}"
    r = subprocess.run(["images", prompt, "--out", str(out)],
                       capture_output=True, text=True)
    return aid, ("ok" if r.returncode == 0 and out.exists() else
                 f"FAIL {r.returncode} {r.stderr[-300:]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--force", default="")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    want = [s for s in SPECS if not a.only or s[0] in a.only.split(",")]
    force = set(x for x in a.force.split(",") if x)
    RAW.mkdir(parents=True, exist_ok=True)
    print(f"{len(want)} specs, {a.workers} workers", flush=True)
    bad = []
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(one, s, s[0] in force): s[0] for s in want}
        for i, f in enumerate(as_completed(futs), 1):
            aid, st = f.result()
            if not st.startswith(("ok", "skip")):
                bad.append((aid, st))
            print(f"[{i}/{len(want)}] {aid}: {st}", flush=True)
    if bad:
        print("FAILED:", bad)
        sys.exit(1)
    have = sum(1 for s in SPECS if (RAW / f"{s[0]}.png").exists())
    print(f"raw complete: {have}/{len(SPECS)}")


if __name__ == "__main__":
    main()
