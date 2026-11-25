#!/usr/bin/env python3
"""FlipCut · docu asset bank — shared manifest merge (id-keyed, foreign-safe).

`assets_docu/manifest.json` is written by several pack builders (docu_assets,
docu_war, docu_story_assets, docu_modern_war_pack, docu_horizon_pack …).  Each
of them re-reads the file just before writing and merges by id so a pack never
drops an id another pack added.  This module is that one merge step, so the
5-pack (fx · smoke · markers · arrows · cut-outs) does not re-implement it.

    from docu_bank import merge_entries, read_manifest
    merge_entries([entry, entry, ...])      # writes assets_docu/manifest.json
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPR = HERE / "assets_docu"
MANIFEST = SPR / "manifest.json"

CANVAS = 512
ANCHOR = [256, 488]


def read_manifest(path: Path | None = None) -> dict:
    p = path or MANIFEST
    if not p.exists():
        return {"assets": []}
    m = json.loads(p.read_text(encoding="utf-8"))
    m.setdefault("assets", [])
    return m


def _flat_legacy(m: dict) -> dict:
    """Legacy manifests were a flat id -> entry map; expose those ids too."""
    out = {}
    for k, v in m.items():
        if isinstance(v, dict) and v.get("id"):
            out.setdefault(v["id"], v)
    return out


def merge_entries(entries: list[dict], path: Path | None = None,
                  top: dict | None = None) -> dict:
    """Merge `entries` into the bank manifest by id and write it back.

    * ids already present are replaced in place (order kept);
    * new ids are appended in the order given;
    * ids belonging to other packs are never dropped;
    * `count`, `eras`, `categories` are recomputed from the merged set.

    Returns a small report dict (counts) — raising if the write would shrink
    the bank, so a bad call cannot silently destroy 80 existing entries.
    """
    p = path or MANIFEST
    m = read_manifest(p)
    old_list = list(m.get("assets") or [])
    old = {e["id"]: e for e in old_list if "id" in e}
    old.update({k: v for k, v in _flat_legacy(m).items() if k not in old})

    added, replaced = [], []
    for e in entries:
        if e["id"] in old:
            replaced.append(e["id"])
        else:
            added.append(e["id"])
        old[e["id"]] = e

    new_ids = [e["id"] for e in entries]
    order = [e["id"] for e in old_list if e["id"] not in set(new_ids)] + new_ids
    assets = [old[i] for i in order]

    if len(assets) < len(old_list):
        raise RuntimeError(f"merge would shrink manifest {len(old_list)} → {len(assets)}")

    out = dict(m)
    for k in list(out.keys()):
        if k not in ("name", "version", "canvas", "anchor", "convention", "lighting",
                     "generator", "halo_budget", "eras", "categories", "assets",
                     "scale_ref", "packs"):
            out.pop(k, None)
    if top:
        out.update(top)
    out["canvas"] = out.get("canvas", [CANVAS, CANVAS])
    out["anchor"] = out.get("anchor", ANCHOR)
    out["halo_budget"] = 0.0
    out["count"] = len(assets)
    out["eras"] = sorted({e.get("era", "any") for e in assets})
    out["categories"] = sorted({e.get("category", "") for e in assets if e.get("category")})
    out["assets"] = assets
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"total": len(assets), "added": added, "replaced": replaced}


def category_report(path: Path | None = None) -> str:
    m = read_manifest(path)
    from collections import Counter
    c = Counter(e.get("category", "?") for e in m["assets"])
    return ", ".join(f"{k}:{v}" for k, v in sorted(c.items()))
