#!/usr/bin/env python3
"""Merge channel preset files and an item-level visual catalog.

Quantitative camera/audio/palette ranges stay with the base (usually GGT)
unless --prefer-other is passed for a named key path. Qualitative items
(flags, wakes, fast_object_identification, asset_motion) are copied from
best_reference_examples.json — each with source id, timestamp, and reason.

  python3 merge_presets.py \
      --base geoglobetales_presets.json \
      --other channel_presets/other.json \
      --catalog best_reference_examples.json \
      --out geoglobetales_presets.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ITEMS = ("flags", "wakes", "fast_object_identification", "asset_motion")


def _load(path: Path | None) -> dict | None:
    if path is None:
        return None
    return json.loads(path.read_text())


def merge(base: dict, other: dict | None, catalog: dict | None) -> dict:
    out = json.loads(json.dumps(base))  # deep copy
    comparison = []
    if other:
        comparison.append({
            "channel": (other.get("sources") or {}).get("channel")
            or other.get("channel")
            or other.get("generator"),
            "n_measured": (other.get("sources") or {}).get("local_ref_mp4s_measured")
            or len(other.get("per_video_measurements") or []),
            "note": "Qualitative items are not auto-picked from channel medians; see best_reference_examples.",
        })
        out.setdefault("channel_presets_considered", [])
        if comparison[-1] not in out["channel_presets_considered"]:
            out["channel_presets_considered"].append(comparison[-1])
    if catalog:
        out["best_reference_examples"] = {
            "schema": catalog.get("schema"),
            "method": catalog.get("method"),
            "corpus": catalog.get("corpus"),
            "items": catalog.get("items") or {},
            "v6_policy": catalog.get("v6_policy"),
            "kept_ours": catalog.get("kept_ours"),
        }
        out["item_picks"] = {
            k: {
                "source_id": (catalog.get("items") or {}).get(k, {}).get("source_id"),
                "source_title": (catalog.get("items") or {}).get(k, {}).get("source_title"),
                "t_s": (catalog.get("items") or {}).get(k, {}).get("t_s"),
                "reason": (catalog.get("items") or {}).get(k, {}).get("reason"),
            }
            for k in ITEMS
            if k in (catalog.get("items") or {})
        }
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", type=Path, required=True)
    ap.add_argument("--other", type=Path, default=None, help="Optional second channel preset JSON")
    ap.add_argument("--catalog", type=Path, default=Path(__file__).resolve().parent / "best_reference_examples.json")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    merged = merge(_load(args.base), _load(args.other), _load(args.catalog) if args.catalog and args.catalog.is_file() else None)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n")
    picks = merged.get("item_picks") or {}
    print(f"Wrote {args.out}  items={list(picks)}")
    for k, v in picks.items():
        print(f"  {k}: {v.get('source_id')} t={v.get('t_s')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
