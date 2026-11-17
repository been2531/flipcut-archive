"""fc_mapfetch — commercial-OK basemap fetch defaults + mosaic metadata helpers."""
import json, math, os, sys

TPL = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TPL)
M3 = os.path.join(ROOT, "maps3")
MAN = os.path.join(TPL, "assets", "MAP_SOURCES.json")


def release_src():
    j = json.load(open(MAN))
    return j.get("release_default_src", "usgs+s2y16")


def allow_non_commercial(spec):
    return bool((spec or {}).get("allow_non_commercial_map"))


def resolve_src(requested=None, spec=None, for_release=True):
    """Pick tile source string for mosaic_hr / fetch2."""
    if requested and allow_non_commercial(spec) and not for_release:
        return requested
    if for_release or not requested:
        return release_src()
    req = requested or release_src()
    # block esri-only on release path
    sources = json.load(open(MAN)).get("sources", {})
    bad = [s for s in _split_src(req) if not sources.get(s, {}).get("commercial_ok", False)]
    if bad and for_release:
        return release_src()
    return req


def _split_src(src):
    for part in str(src).replace(",", "+").split("+"):
        p = part.strip()
        if p:
            yield p


def meta_bounds_lonlat(meta):
    """mosaic *.json x0/x1/ytop/ybot (radians) -> lon0, lat0, lon1, lat1."""
    x0, x1 = float(meta["x0"]), float(meta["x1"])
    ytop, ybot = float(meta["ytop"]), float(meta["ybot"])

    def lat(y):
        return math.degrees(2 * math.atan(math.exp(y)) - math.pi / 2)

    lon0, lon1 = math.degrees(x0), math.degrees(x1)
    lat0, lat1 = lat(ybot), lat(ytop)
    return lon0, lat0, lon1, lat1


def regenerate_mosaic(name, src=None, for_release=True):
    sys.path.insert(0, M3)
    import mosaic_hr

    meta_p = os.path.join(M3, f"{name}.json")
    if not os.path.exists(meta_p):
        raise FileNotFoundError(f"no bounds metadata for mosaic {name} ({meta_p})")
    meta = json.load(open(meta_p))
    z = int(meta.get("z", 10))
    lon0, lat0, lon1, lat1 = meta_bounds_lonlat(meta)
    src = resolve_src(src or meta.get("src"), for_release=for_release)
    os.chdir(M3)
    meta = mosaic_hr.build_hr(z, name, lon0, lat0, lon1, lat1, src=src)
    ensure_deseam(name)
    return meta


def ensure_deseam(name):
    """default land-seam step for every (re)built mosaic (2026-11-03): seam-free BMNG land reference on the exact grid
    (maps3/deseam.py); without it mapr3.preclean's land_src=bmng fix is silently skipped."""
    sys.path.insert(0, M3)
    import deseam
    return deseam.ensure_bmng(name)


def list_episode_mosaics():
    country = os.path.join(ROOT, "country")
    names = set()
    for epj in glob_episode_json(country):
        try:
            S = json.load(open(epj))
            for layer in S.get("layers", []):
                if layer:
                    names.add(layer[0])
        except Exception:
            pass
    for ep in glob_legacy_ep(country):
        try:
            txt = open(ep).read()
            import re
            for m in re.finditer(r'\("([^"]+)"\s*,', txt):
                if "_hr" in m.group(1) or m.group(1)[0].islower():
                    names.add(m.group(1))
        except Exception:
            pass
    return sorted(names)


def glob_episode_json(country):
    import glob
    return glob.glob(f"{country}/*/ggt/episode.json")


def glob_legacy_ep(country):
    import glob
    return glob.glob(f"{country}/*/ggt/ep_ggt.py")
