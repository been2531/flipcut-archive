#!/usr/bin/env python3
"""Bank loaders and ref resolution for the flipcut-hybrid/2.0 pilots.

The hybrid schema drives two kinds of cut from one JSON:
  map       — basemap + pins + units + a computed 9:16 camera window
  vignette  — a documentary backdrop + docu sprites + story_fx layers

Everything a cut *points at* is resolved here, never copied by hand:
  places      geo_bank/{bible,historical_war,modern_geo}/places.json
  chokepoints geo_bank/modern_geo/chokepoints.json
  hotspots    geo_bank/modern_geo/hotspots.json
  routes      geo_bank/modern_geo/shipping_routes.json
  assets      assets_docu/manifest.json
  backdrops   assets_docu/backdrops_manifest.json
  story fx    story_fx.py  (names read from `def fx_...`, not imported — no PIL in a
                          pure-JSON validator run)
  audio       audio_bank/manifest.json   (12 beds + 18 hits + 8 story fx)
  facts       fact_bank/{biblical,historical_wars,modern_geo}_facts.json
  presets     playlist_presets.json

The camera-window maths is imported from `scenarios/scenario_core.py` so the hybrid
queue and the older 12-episode queue cannot drift apart on framing rules.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # work/timelapse
SCEN = ROOT / "scenarios"
HERE = Path(__file__).resolve().parent

if str(SCEN) not in sys.path:
    sys.path.insert(0, str(SCEN))
import scenario_core as C                            # noqa: E402

ASSETS = ROOT / "assets_docu" / "manifest.json"
BACKDROPS = ROOT / "assets_docu" / "backdrops_manifest.json"
STORY_FX = ROOT / "story_fx.py"
AUDIO = ROOT / "audio_bank" / "manifest.json"
PRESETS = ROOT / "playlist_presets.json"
PLACES = {
    "biblical": ROOT / "geo_bank" / "bible" / "places.json",
    "historical_war": ROOT / "geo_bank" / "historical_war" / "places.json",
    "modern_geo": ROOT / "geo_bank" / "modern_geo" / "places.json",
}
FACTS = {
    "biblical": ROOT / "fact_bank" / "biblical_facts.json",
    "historical_war": ROOT / "fact_bank" / "historical_wars_facts.json",
    "modern_geo": ROOT / "fact_bank" / "modern_geo_facts.json",
}

_cache: dict = {}


def j(path: Path):
    key = str(path)
    if key not in _cache:
        _cache[key] = json.loads(path.read_text(encoding="utf-8"))
    return _cache[key]


# ------------------------------------------------------------------ banks
def assets() -> dict:
    return {a["id"]: a for a in j(ASSETS)["assets"]}


def backdrops() -> dict:
    return {b["id"]: b for b in j(BACKDROPS)["assets"]}


def story_fx_names() -> set:
    src = STORY_FX.read_text(encoding="utf-8")
    return set(re.findall(r"^def (fx_[a-z0-9_]+)\(", src, re.M))


def audio() -> dict:
    return j(AUDIO)


def audio_ids() -> set:
    doc = j(AUDIO)
    return {e["id"] for e in doc["beds"] + doc["sfx"]}


def beds_for(playlist: str) -> set:
    return {b["id"] for b in j(AUDIO)["beds"] if b["playlist"] == playlist}


def presets() -> dict:
    return j(PRESETS)


def places(playlist: str) -> dict:
    return {p["key"]: p for p in j(PLACES[playlist])["places"]}


def chokepoints() -> dict:
    return {c["id"]: c for c in j(ROOT / "geo_bank" / "modern_geo" / "chokepoints.json")["chokepoints"]}


def hotspots() -> dict:
    return {h["id"]: h for h in j(ROOT / "geo_bank" / "modern_geo" / "hotspots.json")["hotspots"]}


def routes() -> dict:
    return {r["id"]: r for r in j(ROOT / "geo_bank" / "modern_geo" / "shipping_routes.json")["routes"]}


def facts(playlist: str) -> dict:
    doc = j(FACTS[playlist])
    return {f["id"]: f for ep in doc["episodes"] for f in ep["facts"]}


def fact_sources(playlist: str) -> dict:
    return j(FACTS[playlist])["sources"]


# ------------------------------------------------------------------ refs
def resolve(ref: str, playlist: str) -> dict:
    """ref -> {kind, id, coords, name_en, name_ko}. Coordinates are [lon, lat]."""
    kind, _, rest = ref.partition(":")
    if not rest:
        raise KeyError(f"malformed ref {ref!r} (need kind:id)")

    if kind == "place":
        p = places(playlist).get(rest)
        if p is None:
            raise KeyError(f"unknown place {rest!r} in {playlist} places.json")
        return {"kind": "place", "id": rest, "coords": p["coords"],
                "name_en": p.get("name") or p.get("name_en"),
                "name_ko": p.get("ko") or p.get("name_ko")}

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
merc = C.merc
window_for = C.window_for
inside = C.inside
ASPECT = C.ASPECT


# ------------------------------------------------------------------ metadata
def pinned_sources_comment(playlist: str, fact_ids, extra_lines=()) -> str:
    src = fact_sources(playlist)
    used = []
    for fid in fact_ids:
        f = facts(playlist)[fid]
        for sid in f["sources"]:
            if sid not in used:
                used.append(sid)
    lines = [f"• {src[sid]['publisher']} — {src[sid]['title']} — {src[sid]['url']}" for sid in used]
    attr = presets()["playlists"][playlist]["attribution"]
    body = ["Sources (fact bank read 2026-11-23):"] + lines + list(extra_lines) + [attr]
    return "\n".join(body)


def youtube_title(title_en: str, hook_en: str) -> str:
    t = f"{title_en} — {hook_en}"
    if len(t) <= 100:
        return t
    if len(title_en) <= 100:
        return title_en
    return title_en[:97].rstrip() + "…"
