#!/usr/bin/env python3
"""Shared core for the historical_war / modern_geo scenario queue.

Everything that must be *true* is resolved here from the existing banks — nothing is
copied by hand into the JSON:

  assets      work/timelapse/assets_docu/manifest.json          (54 sprites)
  places      work/timelapse/geo_bank/{historical_war,modern_geo}/places.json
  chokepoints work/timelapse/geo_bank/modern_geo/chokepoints.json   (15)
  routes      work/timelapse/geo_bank/modern_geo/shipping_routes.json (8, with ports)
  hotspots    work/timelapse/geo_bank/modern_geo/hotspots.json      (12 watch boxes)
  polities    work/timelapse/geo_bank/historical_war/cliopatria_index.json
  borders     work/timelapse/geo_bank/historical_war/cliopatria_snapshots/<year>.geojson
  facts       work/timelapse/fact_bank/{historical_wars,modern_geo}_facts.json
  presets     work/timelapse/playlist_presets.json
  audio       work/timelapse/audio_bank/manifest.json

A pin carries a *ref* string, never a bare coordinate:

    place:cannae                 → geo_bank/historical_war/places.json
    place:odesa                  → geo_bank/modern_geo/places.json
    chokepoint:hormuz            → chokepoints.json
    hotspot:ukraine_front        → hotspots.json
    port:gulf_to_suez/jeddah     → a port on that route in shipping_routes.json

The builder writes each pin's resolved coords next to its ref so the renderer needs no
lookup; the validator re-resolves every ref and fails if a coordinate drifted.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]      # work/timelapse
SCEN = ROOT / "scenarios"

MANIFEST = ROOT / "assets_docu" / "manifest.json"
PRESETS = ROOT / "playlist_presets.json"
AUDIO = ROOT / "audio_bank" / "manifest.json"
CLIOPATRIA = ROOT / "geo_bank" / "historical_war" / "cliopatria_index.json"
SNAPSHOTS = ROOT / "geo_bank" / "historical_war" / "cliopatria_snapshots"
PLACES = {
    "historical_war": ROOT / "geo_bank" / "historical_war" / "places.json",
    "modern_geo": ROOT / "geo_bank" / "modern_geo" / "places.json",
}
CHOKEPOINTS = ROOT / "geo_bank" / "modern_geo" / "chokepoints.json"
ROUTES = ROOT / "geo_bank" / "modern_geo" / "shipping_routes.json"
HOTSPOTS = ROOT / "geo_bank" / "modern_geo" / "hotspots.json"
FACTS = {
    "historical_war": ROOT / "fact_bank" / "historical_wars_facts.json",
    "modern_geo": ROOT / "fact_bank" / "modern_geo_facts.json",
}

_cache: dict = {}


def j(path: Path):
    key = str(path)
    if key not in _cache:
        _cache[key] = json.loads(path.read_text(encoding="utf-8"))
    return _cache[key]


# ------------------------------------------------------------------ bank views
def assets() -> dict:
    """id -> manifest entry."""
    return {a["id"]: a for a in j(MANIFEST)["assets"]}


def places(playlist: str) -> dict:
    return {p["key"]: p for p in j(PLACES[playlist])["places"]}


def chokepoints() -> dict:
    return {c["id"]: c for c in j(CHOKEPOINTS)["chokepoints"]}


def routes() -> dict:
    return {r["id"]: r for r in j(ROUTES)["routes"]}


def hotspots() -> dict:
    return {h["id"]: h for h in j(HOTSPOTS)["hotspots"]}


def polities() -> list:
    return j(CLIOPATRIA)["polities"]


def snapshot_years() -> list:
    return sorted(int(p.stem) for p in SNAPSHOTS.glob("*.geojson"))


def facts(playlist: str) -> dict:
    doc = j(FACTS[playlist])
    return {f["id"]: f for ep in doc["episodes"] for f in ep["facts"]}


def fact_sources(playlist: str) -> dict:
    return j(FACTS[playlist])["sources"]


def presets() -> dict:
    return j(PRESETS)


def audio() -> dict:
    return j(AUDIO)


# ------------------------------------------------------------------ refs
def resolve(ref: str, playlist: str) -> dict:
    """ref string -> {'coords': [lon,lat], 'kind': ..., 'label': ...}."""
    kind, _, rest = ref.partition(":")
    if not rest:
        raise KeyError(f"malformed ref {ref!r} (need kind:id)")

    if kind == "place":
        p = places(playlist).get(rest)
        if p is None:
            raise KeyError(f"unknown place {rest!r} in {playlist} places.json")
        return {"kind": "place", "id": rest,
                "coords": p["coords"], "name_en": p.get("name_en"), "name_ko": p["name_ko"]}

    if kind == "chokepoint":
        c = chokepoints().get(rest)
        if c is None:
            raise KeyError(f"unknown chokepoint {rest!r}")
        return {"kind": "chokepoint", "id": rest, "coords": c["coords"],
                "name_en": c["name"], "name_ko": c["ko"]}

    if kind == "hotspot":
        h = hotspots().get(rest)
        if h is None:
            raise KeyError(f"unknown hotspot {rest!r}")
        return {"kind": "hotspot", "id": rest, "coords": h["anchor"],
                "name_en": rest, "name_ko": h["ko"]}

    if kind == "port":
        route_id, _, port_id = rest.partition("/")
        r = routes().get(route_id)
        if r is None:
            raise KeyError(f"unknown shipping route {route_id!r}")
        for p in r["path"]:
            if p["kind"] == "port" and p["id"] == port_id:
                return {"kind": "port", "id": rest, "coords": p["coords"],
                        "name_en": p["name"], "name_ko": p["name"]}
        raise KeyError(f"port {port_id!r} not on route {route_id!r}")

    raise KeyError(f"unknown ref kind {kind!r}")


# ------------------------------------------------------------------ camera
def merc(lat: float) -> float:
    """Mercator y in degree units, so 1 unit of y ≈ 1 unit of longitude at the equator."""
    lat = max(min(lat, 85.0), -85.0)
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


def inv_merc(y: float) -> float:
    return math.degrees(2 * math.atan(math.exp(math.radians(y))) - math.pi / 2)


ASPECT = 1920 / 1080          # 9:16 frame: height = 1.7778 × width in mercator units
ZOOM_MIN_LON = {"close": 3.4, "mid": 6.0, "wide": 13.0}   # mid: 사건 클로즈업(도시+주변)
ZOOM_PAD = {"close": 1.35, "mid": 1.25, "wide": 1.15}
PIN_MARGIN = 1.28             # pins must sit inside 1/1.28 of the half-frame


def window_for(points: list, zoom: str) -> dict:
    """Frame that holds every pin with margin, 9:16, mercator."""
    if not points:
        raise ValueError("window_for needs at least one pin")
    xs = [p[0] for p in points]
    ys = [merc(p[1]) for p in points]
    cx = (min(xs) + max(xs)) / 2
    cy = (min(ys) + max(ys)) / 2

    raw = max(xs) - min(xs)
    if raw > 340:
        raise ValueError(f"pins span {raw:.1f}° of longitude — split this cut")
    span = max(ZOOM_MIN_LON[zoom], raw * ZOOM_PAD[zoom])
    for _ in range(6):        # grow until every pin sits inside with margin
        half_w = span / 2
        half_h = half_w * ASPECT
        need_w = max(abs(x - cx) for x in xs) * PIN_MARGIN
        need_h = max(abs(y - cy) for y in ys) * PIN_MARGIN
        span = max(span, need_w * 2, need_h * 2 / ASPECT)
    if span > 340:
        raise ValueError(f"frame span {span:.1f}° too wide — pins {points}")
    half_w, half_h = span / 2, span / 2 * ASPECT
    lon0, lon1 = cx - half_w, cx + half_w
    if lon0 < -180:                      # keep the frame inside the world rectangle
        lon0, lon1 = -180.0, lon1 + (-180.0 - lon0)
    elif lon1 > 180:
        lon0, lon1 = lon0 - (lon1 - 180.0), 180.0
    return {
        "lon0": round(lon0, 3),
        "lon1": round(lon1, 3),
        "top_lat": round(inv_merc(cy + half_h), 3),
        "bottom_lat": round(inv_merc(cy - half_h), 3),
        "aspect": "9:16",
    }


def inside(window: dict, coords) -> bool:
    lon, lat = coords
    return (window["lon0"] - 1e-6 <= lon <= window["lon1"] + 1e-6
            and window["bottom_lat"] - 1e-6 <= lat <= window["top_lat"] + 1e-6)


def cut(n, title, title_ko, year_label, year_num, year_status, narr, narr_ko,
        sub, sub_ko, zoom, pins, facts=(), units=(), motion="hold",
        datas=(), note="", seconds=5.0, kind="territory", label_en=None,
        label_ko=None, polities=(), route_ids=(), year_rail="land"):
    return dict(n=n, title=title, title_ko=title_ko, year_label=year_label,
                year_num=year_num, year_status=year_status, narr=narr, narr_ko=narr_ko,
                sub=sub, sub_ko=sub_ko, zoom=zoom, pins=pins, facts=list(facts),
                units=list(units), motion=motion, datas=list(datas), note=note,
                seconds=seconds, kind=kind, label_en=label_en, label_ko=label_ko,
                polities=list(polities), route_ids=list(route_ids), year_rail=year_rail)


# ------------------------------------------------------------------ metadata
def pinned_sources_comment(playlist: str, fact_ids: list, extra_source_ids=(), extra_lines=()) -> str:
    src = fact_sources(playlist)
    used = []
    for fid in fact_ids:
        f = facts(playlist)[fid]
        for sid in f["sources"]:
            if sid not in used:
                used.append(sid)
    for sid in extra_source_ids:
        if sid not in used:
            used.append(sid)
    lines = []
    for sid in used:
        s = src.get(sid)
        if not s:
            raise KeyError(f"unknown source id {sid}")
        lines.append(f"• {s['publisher']} — {s['title']} — {s['url']}")
    attr = presets()["playlists"][playlist]["attribution"]
    body = [f"Sources (fact bank read 2026-11-23):"] + lines
    body += list(extra_lines)
    body.append(attr)
    return "\n".join(body)


def youtube_title(title_en: str, hook_en: str) -> str:
    """YouTube caps titles at 100 characters; the hook sentence is the second half."""
    t = f"{title_en} — {hook_en}"
    if len(t) <= 100:
        return t
    if len(title_en) <= 100:
        return title_en
    return title_en[:97].rstrip() + "…"
