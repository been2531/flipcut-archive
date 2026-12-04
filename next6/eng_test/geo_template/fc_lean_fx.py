"""Apply lean2d FX opt-out list (C6): skip heavy photoreal actors unless episode.json \"fx\" opts in."""
from fc_constants import LEAN2D_FX_OFF

_TYPE_TAGS = {
    "SeaSurfaceFX": "photo_sea",
    "PhotoSeaIceFX": "sea_ice",
    "DaylightClarityFX": "photo_sea",
    "HeroShipFX": "hero_photoreal",
    "ShipVoyageFX": "hero_photoreal",
    "TrueFleetFX": "hero_photoreal",
    "TyphoonSpiralFX": "weather_fx",
    "StormDeckFX": "weather_fx",
    "CartoonCountryFaceFX": "cartoon_faces",
}

_HERO_PREFIX = ("Hero", "ShipVoyage", "TrueFleet")


def fx_policy(spec):
    fx_on = set(spec.get("fx") or [])
    fx_off = set(spec.get("_lean2d_fx_off") or LEAN2D_FX_OFF)
    return fx_on, fx_off


def actor_allowed(entry, spec):
    if spec.get("style") != "lean2d":
        return True
    fx_on, fx_off = fx_policy(spec)
    typ = entry.get("type", "")
    short = typ.split(".")[-1]
    tag = _TYPE_TAGS.get(short)
    if not tag and any(short.startswith(p) for p in _HERO_PREFIX):
        tag = "hero_photoreal"
    if tag and tag in fx_off and tag not in fx_on:
        return False
    return True


def sanitize_actor_kw(entry, spec):
    """Disable coupled photoreal wakes on ships kept in lean2d unless opted in."""
    if spec.get("style") != "lean2d":
        return entry
    fx_on, fx_off = fx_policy(spec)
    if "coupled_wake" in fx_on or "coupled_wake" not in fx_off:
        return entry
    e = dict(entry)
    kw = dict(e.get("kw") or {})
    wp = dict(kw.get("wake_photo") or {}) if isinstance(kw.get("wake_photo"), dict) else {}
    if wp:
        wp = dict(wp)
        wp["coupled"] = False
        kw["wake_photo"] = wp
    elif kw.get("wake_photo"):
        kw["wake_photo"] = None
    e["kw"] = kw
    return e
