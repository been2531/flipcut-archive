"""fc_assets — stage 4 (asset resolve): one place that knows where shared art lives, checks a spec's references before
any render, and warms every per-process sprite/texture cache so fc_render's forked workers inherit them (copy-on-write).
    resolve(name)            -> absolute path (archival/, icons_hf/, icon_lib/** searched in that order)
    check(spec)              -> dict(ok, missing[], used[])   (photos, logo cards, Blender-baked 3D vehicle sprites)
    warm(ep)                 -> prebakes FBM/plume/wake textures + vehicle sprites used by the episode's actors"""
import os, glob
from fc_paths import GEO_TEMPLATE
ASSETS = os.path.join(GEO_TEMPLATE, "assets")
# Blender/Cycles-baked PBR sprites that fc_actors / ggt_cinema_skills draw for each actor family
VEHICLE_SPRITES = {
    "ShipVoyageFX": ["icons_hf/cargo_ship_3d_topdown.png"],
    "LaunchSequenceFX": ["icons_hf/ariane_rocket_3d.png", "icons_hf/ariane_booster_3d.png"],
    "PhotoCalloutFX": ["icon_lib/fluent/tech/satellite.png"],
}
_IDX = None
def _index():
    global _IDX
    if _IDX is None:
        _IDX = {}
        for p in glob.glob(f"{ASSETS}/**/*.*", recursive=True):
            _IDX.setdefault(os.path.basename(p), p)
    return _IDX

def resolve(name):
    for sub in ("archival", "icons_hf", ""):
        p = os.path.join(ASSETS, sub, name)
        if os.path.exists(p): return p
    return _index().get(os.path.basename(name))

def check(spec):
    used, missing = [], []
    for e in spec.get("actors", []):
        kw = e.get("kw", {}); base = e.get("type")
        if e.get("hero"):                     # hero_lib reference: its sprites must exist in assets/hero_lib
            import fc_hero as _HR
            it = _HR.lib_item(e["hero"]); base = base or it.get("actor")
            for f in it.get("files", []): used.append("hero_lib/" + f)
        for key in ("photo", "card"):
            f = (kw.get(key) or {}).get("file") if isinstance(kw.get(key), dict) else None
            if f: used.append(("archival/" + f))
        for rel in VEHICLE_SPRITES.get(base, []): used.append(rel)
    for rel in sorted(set(used)):
        if not os.path.exists(os.path.join(ASSETS, rel)): missing.append(rel)
    return dict(ok=not missing, missing=missing, used=sorted(set(used)))

def warm(ep):
    import ggt_cinema_skills as CS
    names = {c.__name__ for a in ep.actors for c in type(a).__mro__}
    if "ShipVoyageFX" in names: CS._asset_sprite("cargo_ship_3d_topdown", 150.0); CS._get_kelvin_wake_frames(); CS._wake_noise()
    if "LaunchSequenceFX" in names:
        CS._asset_sprite("ariane_rocket_3d", 172.0); CS._asset_sprite("ariane_booster_3d", 82.0); CS._plasma_plume_frames(); CS._get_fx_textures()
    if "PhotoCalloutFX" in names: CS._lib_sticker("icon_lib/fluent/tech/satellite.png", target_px=76, rim_px=4); CS._get_fx_textures()
