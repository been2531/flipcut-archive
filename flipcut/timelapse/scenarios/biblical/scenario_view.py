#!/usr/bin/env python3
"""Resolve one biblical scenario into the numbers a renderer needs.

The scenario JSON deliberately stores *references* (place_key, route id, asset id,
district key) and never raw coordinates for pins, so nothing can drift from the
banks. This module is the single place that turns those references into drawing
numbers, using the same camera maths as `bible_empires.Cam`:

    x_span = lon1 - lon0
    y_span = x_span * h / w          # Mercator degrees
    y_top  = merc(top_lat)

  python3 scenario_view.py 02                    # human summary
  python3 scenario_view.py 02 --json             # render-ready dict
  python3 scenario_view.py --all --json > view.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TL = HERE.parent.parent
W, H = 1080, 1920

PLATES = {}
for _p in ("bible_s1_z8", "bible_s2_z7", "bible_med_z8", "bible_mid_z8", "bible_west_z8"):
    _f = TL / "data" / f"{_p}.json"
    if _f.is_file():
        PLATES[_p] = json.loads(_f.read_text())

PLACES: dict = {}
for _p in json.loads((TL / "geo_bank/bible/places.json").read_text())["places"]:
    _k = _p["key"]
    if _k in PLACES and PLACES[_k].get("category") == "city" and _p.get("category") != "city":
        continue
    PLACES[_k] = _p
ROUTES = {r["id"]: r for r in json.loads((TL / "geo_bank/bible/routes.json").read_text())["routes"]}
MANIFEST = {a["id"]: a for a in json.loads((TL / "assets_docu/manifest.json").read_text())["assets"]}
AUDIO = json.loads((TL / "audio_bank/manifest.json").read_text())
AUDIO_FILES = {a["id"]: a["file"] for a in AUDIO["beds"] + AUDIO["sfx"]}


def merc(lat: float) -> float:
    r = math.radians(max(-85.0, min(85.0, lat)))
    return math.degrees(math.log(math.tan(math.pi / 4 + r / 2)))


def imerc(y: float) -> float:
    return math.degrees(2 * math.atan(math.exp(math.radians(y))) - math.pi / 2)


def cam(lon0: float, lon1: float, top_lat: float) -> dict:
    x_span = lon1 - lon0
    y_top = merc(top_lat)
    y_span = x_span * H / W
    return {
        "lon0": lon0, "lon1": lon1, "top_lat": top_lat, "w": W, "h": H,
        "x_span": round(x_span, 4), "y_span": round(y_span, 4),
        "lat_bottom": round(imerc(y_top - y_span), 4),
        "px_per_lon_deg": round(W / x_span, 3),
    }


def polyline(cut) -> list[list[float]] | None:
    """Route segment when the cut's places are ordered stops; otherwise a plain chain."""
    eor = cut["empire_or_route"]
    kind, keys = eor.get("kind"), eor.get("places") or []
    if kind == "route" and eor.get("id") in ROUTES:
        stops = [s["key"] for s in ROUTES[eor["id"]]["stops"]]
        idx = [stops.index(k) for k in keys if k in stops]
        if len(idx) >= 2 and idx == sorted(idx):
            return [ROUTES[eor["id"]]["stops"][i]["coords"] for i in range(idx[0], idx[-1] + 1)]
    if len(keys) >= 2:
        return [PLACES[k]["coords"] for k in keys if k in PLACES]
    return None


def resolve(doc: dict) -> dict:
    out = {
        "episode_id": doc["episode_id"],
        "title_en": doc["title_en"],
        "title_ko": doc["title_ko"],
        "era_span": doc["era_span"],
        "channel": doc["channel"],
        "attribution": doc["attribution"],
        "audio": {
            "bed": {"id": doc["audio_bed"], "file": AUDIO_FILES[doc["audio_bed"]]},
            "sfx": [{"id": s, "file": AUDIO_FILES[s]} for s in doc.get("sfx_palette", [])],
            "lufs_final": -14.5,
            "bed_rel_db": -22.0,
        },
        "preset": doc["preset"],
        "cuts": [],
    }
    for cut in doc["cuts"]:
        cm = cut["camera_mode"]
        plate = PLATES.get(cm["plate"])
        pins = []
        for p in cut["pins"]:
            pl = PLACES[p["place_key"]]
            pins.append({
                "place_key": p["place_key"],
                "ko": pl["ko"],
                "label": p.get("label_en"),
                "role": p["role"],
                "lon": pl["coords"][0],
                "lat": pl["coords"][1],
                "label_lon": (pl.get("label_point") or pl["coords"])[0],
                "label_lat": (pl.get("label_point") or pl["coords"])[1],
                "confidence": pl["confidence"],
                "dashed": bool(p.get("candidate")),
            })
        units = []
        for u in cut["units"]:
            if "place_key" in u:
                base = PLACES[u["place_key"]]["coords"]
                off = u.get("offset") or [0, 0]
                lon, lat = base[0] + off[0], base[1] + off[1]
            else:
                lon, lat = u["lon"], u["lat"]
            units.append({
                "asset_id": u["asset_id"],
                "file": MANIFEST[u["asset_id"]]["file"],
                "anchor": MANIFEST[u["asset_id"]]["anchor"],
                "h_px": round(138.0 * float(u.get("h", 1.0)), 2),   # bible3_civ UNIT_H
                "lon": round(lon, 5), "lat": round(lat, 5),
            })
        sub = cut.get("v31", {}).get("sub") or [[w, 0] for w in cut["subtitle_1line"].split()]
        out["cuts"].append({
            "n": cut["n"],
            "title": cut["title"],
            "title_ko": cut["title_ko"],
            "year_label": cut["year_label"],
            "year_num": cut["year_num"],
            "year_status": cut["year_status"],
            "narration_1line": cut["narration_1line"],
            "narration_1line_ko": cut["narration_1line_ko"],
            "subtitle_1line": cut["subtitle_1line"],
            "subtitle_1line_ko": cut["subtitle_1line_ko"],
            "sub_tokens": sub,
            "plate": {"name": cm["plate"],
                      "file": (plate or {}).get("file"),
                      "bbox": (plate or {}).get("bbox"),
                      "z": (plate or {}).get("z"),
                      "status": cm.get("plate_status", "present")},
            "cam": cam(cm["window"]["lon0"], cm["window"]["lon1"], cm["window"]["top_lat"]),
            "motion": cm["motion"],
            "pins": pins,
            "polyline": polyline(cut),
            "units": units,
            "fact_refs": cut["fact_refs"],
            "scripture_refs": cut["scripture_refs"],
            "note_ko": cm.get("note_ko", ""),
        })
    return out


def summary(view: dict) -> str:
    lines = [f"{view['episode_id']}  {view['title_en']}", f"  {view['era_span']['label_en']} · "
             f"{len(view['cuts'])} cuts · bed {view['audio']['bed']['id']}"]
    for c in view["cuts"]:
        cm = c["cam"]
        pins = ", ".join(f"{p['label']}{'(?)' if p['dashed'] else ''}" for p in c["pins"])
        units = ", ".join(u["asset_id"].replace("unit_", "").replace("_docu", "") for u in c["units"])
        lines.append(f"  {c['n']:>2}. {c['year_label']:<14} {c['title'][:26]:<26} "
                     f"{cm['lon0']:6.2f}–{cm['lon1']:6.2f}E top {cm['top_lat']:5.2f}N "
                     f"({cm['px_per_lon_deg']:.0f}px/deg)")
        lines.append(f"      pins: {pins or '—'}")
        lines.append(f"      units: {units or '—'}   line: "
                     f"{'yes' if c['polyline'] else 'no'} ({len(c['polyline'] or [])} pts)")
    return "\n".join(lines)


def load(name: str) -> dict:
    """Accept '02', '02_exodus_wilderness', or a full path."""
    p = Path(name)
    if p.is_file():
        return json.loads(p.read_text())
    cand = HERE / (name if name.endswith(".json") else f"{name}.json")
    if cand.is_file():
        return json.loads(cand.read_text())
    hits = sorted(HERE.glob(f"{name}*.json"))
    hits = [h for h in hits if h.name[0].isdigit()]
    if len(hits) == 1:
        return json.loads(hits[0].read_text())
    raise SystemExit(f"no single scenario matches '{name}' — candidates: {[h.name for h in hits]}")


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    as_json = "--json" in sys.argv
    if "--all" in sys.argv:
        views = [resolve(load(f.name)) for f in sorted(HERE.glob("[0-9][0-9]_*.json"))]
        print(json.dumps(views, ensure_ascii=False, indent=1) if as_json
              else "\n\n".join(summary(v) for v in views))
        return 0
    if not args:
        print(__doc__)
        return 2
    view = resolve(load(args[0]))
    print(json.dumps(view, ensure_ascii=False, indent=1) if as_json else summary(view))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
