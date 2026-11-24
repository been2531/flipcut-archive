#!/usr/bin/env python3
"""One loader for the three playlist banks. No side effects, no network.

    from geo_bank import bank
    p = bank.bible_place("jerusalem")        # {'coords': [lon, lat], ...}
    r = bank.bible_route("paul_1")           # {'stops': [...], 'bounds': [...]}
    feats = bank.borders(1939)               # GeoJSON features, Cliopatria (CC BY 4.0)
    c = bank.chokepoint("hormuz")            # coords, bbox, EIA flows
    b = bank.bed("his_drum_78")              # absolute path to the wav
    preset = bank.preset("historical_war")   # the whole playlist spec

CLI:
    python3 geo_bank/bank.py list
    python3 geo_bank/bank.py place jerusalem
    python3 geo_bank/bank.py route paul_1
    python3 geo_bank/bank.py borders 1939 [cliopatria|cshapes]
    python3 geo_bank/bank.py chokepoints
    python3 geo_bank/bank.py audio biblical
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                      # work/timelapse
PRESETS_PATH = ROOT / "playlist_presets.json"

_cache: dict = {}


def _json(path: Path):
    key = str(path)
    if key not in _cache:
        _cache[key] = json.loads(path.read_text(encoding="utf-8"))
    return _cache[key]


# ------------------------------------------------------------------ presets
def presets() -> dict:
    return _json(PRESETS_PATH)


def preset(playlist: str) -> dict:
    return presets()["playlists"][playlist]


def attribution(playlist: str) -> str:
    return preset(playlist)["attribution"]


# ------------------------------------------------------------------ bible
def bible_doc(name: str) -> dict:
    return _json(HERE / "bible" / name)


def bible_places(min_confidence: int = 0) -> list:
    return [p for p in bible_doc("places.json")["places"] if p["confidence"] >= min_confidence]


def bible_place(key: str) -> dict:
    for p in bible_doc("places.json")["places"]:
        if p["key"] == key:
            return p
    raise KeyError(key)


def bible_route(route_id: str) -> dict:
    for r in bible_doc("routes.json")["routes"]:
        if r["id"] == route_id:
            return r
    raise KeyError(route_id)


def bible_tribe(name: str) -> dict:
    for t in bible_doc("tribes.json")["tribes"]:
        if t["tribe"].lower() == name.lower():
            return t
    raise KeyError(name)


# ------------------------------------------------------------------ borders
CLIOPATRIA_SRC = ROOT / "data" / "cliopatria" / "cliopatria_polities_only_v021.geojson"
FEAT_RE = re.compile(r'"type": "Feature"')


def _cliopatria_year(year: int) -> list:
    """Filter the source file by year (one feature per line, ~172 MB)."""
    out = []
    with open(CLIOPATRIA_SRC, encoding="utf-8") as f:
        for line in f:
            if not FEAT_RE.search(line):
                continue
            feat = json.loads(line.strip().rstrip(","))
            p = feat["properties"]
            if p.get("Type") != "POLITY":
                continue
            fy, ty = p.get("FromYear"), p.get("ToYear")
            if fy is None or ty is None or not (fy <= year <= ty):
                continue
            out.append(feat)
    return out


def borders(year: int, source: str = "auto") -> list:
    """GeoJSON features in force in `year`. Cliopatria (CC BY 4.0) is the default."""
    snap = HERE / "historical_war" / "cliopatria_snapshots" / f"{year}.geojson"
    if source in ("auto", "cliopatria"):
        if snap.exists():
            return _json(snap)["features"]
        if source == "cliopatria" or CLIOPATRIA_SRC.exists():
            return _cliopatria_year(year)
    if source in ("auto", "cshapes"):
        cs = HERE / "historical_war" / "cshapes_snapshots" / f"{year}.geojson"
        if cs.exists():
            print("WARNING: CShapes is CC BY-NC-SA 4.0 — NOT for monetised renders.",
                  file=sys.stderr)
            return _json(cs)["features"]
    raise FileNotFoundError(f"no border snapshot for {year} ({source})")


def border_years() -> dict:
    return {
        "cliopatria": sorted(int(p.stem) for p in
                             (HERE / "historical_war" / "cliopatria_snapshots").glob("*.geojson")),
        "cshapes": sorted(int(p.stem) for p in
                          (HERE / "historical_war" / "cshapes_snapshots").glob("*.geojson")),
    }


# ------------------------------------------------------------------ modern
def chokepoints() -> list:
    return _json(HERE / "modern_geo" / "chokepoints.json")["chokepoints"]


def chokepoint(cid: str) -> dict:
    for c in chokepoints():
        if c["id"] == cid:
            return c
    raise KeyError(cid)


def shipping_routes() -> list:
    return _json(HERE / "modern_geo" / "shipping_routes.json")["routes"]


def shipping_route(rid: str) -> dict:
    for r in shipping_routes():
        if r["id"] == rid:
            return r
    raise KeyError(rid)


def hotspots() -> list:
    return _json(HERE / "modern_geo" / "hotspots.json")["hotspots"]


# ------------------------------------------------------------------ audio
AUDIO = ROOT / "audio_bank"


def audio_manifest() -> dict:
    return _json(AUDIO / "manifest.json")


def bed(bed_id: str) -> Path:
    for b in audio_manifest()["beds"]:
        if b["id"] == bed_id:
            return ROOT / b["file"]
    raise KeyError(bed_id)


def sfx(sfx_id: str) -> Path:
    for s in audio_manifest()["sfx"]:
        if s["id"] == sfx_id:
            return ROOT / s["file"]
    raise KeyError(sfx_id)


def beds_for(playlist: str) -> list:
    return [b for b in audio_manifest()["beds"] if b["playlist"] == playlist]


def sfx_for(playlist: str) -> list:
    return [s for s in audio_manifest()["sfx"] if s["playlist"] == playlist]


# ------------------------------------------------------------------ cli
def _main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    cmd = argv[1]
    if cmd == "list":
        print("playlists:", ", ".join(presets()["playlists"]))
        print("bible places:", bible_doc("places.json")["count"],
              "| routes:", len(bible_doc("routes.json")["routes"]),
              "| tribes:", len(bible_doc("tribes.json")["tribes"]))
        print("border years:", border_years())
        print("chokepoints:", [c["id"] for c in chokepoints()])
        print("routes:", [r["id"] for r in shipping_routes()])
        print("beds:", [b["id"] for b in audio_manifest()["beds"]])
        return 0
    if cmd == "place":
        print(json.dumps(bible_place(argv[2]), ensure_ascii=False, indent=1))
        return 0
    if cmd == "route":
        r = bible_route(argv[2])
        print(f"{r['id']}: {r['n_stops']} stops, bounds {r['bounds']}")
        for s in r["stops"]:
            print(f"  {s['scripture']:<12} {s['label']:<22} {s['coords']}")
        return 0
    if cmd == "borders":
        src = argv[3] if len(argv) > 3 else "auto"
        feats = borders(int(argv[2]), src)
        names = [f["properties"].get("name") for f in feats]
        print(f"{len(feats)} features ({src}) e.g. {', '.join(str(n) for n in names[:12])}")
        return 0
    if cmd == "chokepoints":
        for c in chokepoints():
            print(f"{c['id']:<18} {c['ko']:<12} {c['coords']}  width_km={c['width_km']}")
        return 0
    if cmd == "audio":
        pl = argv[2] if len(argv) > 2 else None
        for b in audio_manifest()["beds"]:
            if pl and b["playlist"] != pl:
                continue
            print(f"{b['playlist']:<15} bed {b['id']:<22} {b['loop_seconds']:>6}s {b['lufs']} LUFS")
        for s in audio_manifest()["sfx"]:
            if pl and s["playlist"] != pl:
                continue
            print(f"{s['playlist']:<15} sfx {s['id']:<22} {s['seconds']:>6}s peak {s['true_peak_dbfs']}")
        return 0
    print(f"unknown command {cmd}")
    return 1


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv))
