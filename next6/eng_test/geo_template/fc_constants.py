"""fc_constants — frame size + helpers without importing gt/mapr3 (safe for unit tests)."""
W, H = 1080, 1920

LEAN2D_DEFAULTS = {
    "style": "lean2d",
    "cartoon_faces": False,
    "captions_style": "ggt",
    "label_float": 4.0,
    "camera": {"auto_hero": False, "arc_hops": True},
}
LEAN2D_FX_OFF = (
    "hero_photoreal", "coupled_wake", "photo_sea", "sea_ice", "weather_fx", "cinema_fx", "clouds", "cartoon_faces",
)
_EPISODE_LABEL_STYLE = "ggt3d"


def set_episode_label_style(style):
    global _EPISODE_LABEL_STYLE
    _EPISODE_LABEL_STYLE = style or "ggt3d"


def episode_label_style():
    return _EPISODE_LABEL_STYLE


def lean_map_labels():
    return _EPISODE_LABEL_STYLE == "lean_map"


def clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


def apply_style_defaults(spec):
    """Merge lean2d preset into episode.json dict (ggt3d episodes unchanged)."""
    spec = dict(spec)
    style = spec.get("style", "ggt3d")
    if style != "lean2d":
        return spec
    for k, v in LEAN2D_DEFAULTS.items():
        if k == "camera":
            cam = dict(spec.get("camera") or {})
            for ck, cv in v.items():
                cam.setdefault(ck, cv)
            spec["camera"] = cam
        else:
            spec.setdefault(k, v)
    ep = dict(spec.get("episode") or {})
    ep.setdefault("tts_speed", 1.10)
    spec["episode"] = ep
    spec.setdefault("label_style", "lean_map")
    set_episode_label_style(spec["label_style"])
    fx = set(spec.get("fx") or [])
    if not fx.intersection(LEAN2D_FX_OFF):
        spec.setdefault("_lean2d_fx_off", list(LEAN2D_FX_OFF))
    return spec
