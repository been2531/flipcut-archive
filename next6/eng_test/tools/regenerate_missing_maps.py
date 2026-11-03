#!/usr/bin/env python3
"""Regenerate missing maps3 mosaic JPGs from *.json bounds using commercial-OK tile sources.

Outputs stay under maps3/ (or FC_MAP_CACHE if set). Large tiles are not committed — run locally before release.

  python3 tools/regenerate_missing_maps.py [--dry-run] [--slug SLUG] [--limit N] [--src usgs+s2y16]

Scans country/*/ggt/episode.json layers plus any *.json in maps3 missing a matching .jpg."""
import argparse
import glob
import json
import os
import sys

ROOT = "/workspace/next6/eng_test"
sys.path.insert(0, f"{ROOT}/geo_template")
import fc_mapfetch as MF

M3 = f"{ROOT}/maps3"


def mosaic_names_from_repo():
    names = set(MF.list_episode_mosaics())
    for jp in glob.glob(f"{M3}/*.json"):
        base = os.path.splitext(os.path.basename(jp))[0]
        if base.startswith("_"):
            continue
        names.add(base)
    return sorted(names)


def missing_jpg(names):
    out = []
    for n in names:
        jp = f"{M3}/{n}.jpg"
        if not os.path.exists(jp) or os.path.getsize(jp) < 5000:
            meta = f"{M3}/{n}.json"
            if os.path.exists(meta):
                out.append(n)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--slug", help="only mosaics used by this episode slug")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--src", default=None, help="override tile source (default: release commercial stack)")
    args = ap.parse_args()
    names = mosaic_names_from_repo()
    if args.slug:
        epj = f"{ROOT}/country/{args.slug}/ggt/episode.json"
        if os.path.exists(epj):
            S = json.load(open(epj))
            names = [L[0] for L in S.get("layers", []) if L]
        else:
            print("no episode.json for", args.slug)
            return 1
    miss = missing_jpg(names)
    print(f"missing high-res mosaics: {len(miss)}")
    if args.limit:
        miss = miss[: args.limit]
    for i, n in enumerate(miss, 1):
        print(f"[{i}/{len(miss)}] {n}")
        if args.dry_run:
            continue
        try:
            MF.regenerate_mosaic(n, src=args.src, for_release=True)
        except Exception as e:
            print("  FAIL", e)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
