"""Regional high-resolution base-map plates (the layer under `crop_basemap`).

The factory used to ship one 4096 px *world* mercator. At a city-scale camera
(hd ≤ 3°) that plate is upsampled 65–135×, so the coast became 30 px stair
blocks and the sea/land boundary stopped agreeing with the Natural Earth
coastline the overlays draw. This module is the region stack: a handful of
plates baked by `tools/prep_region_plates.py` from public-domain NASA imagery,
each georeferenced in the same mercator space as `core.wx/wy`.

How a frame is served
---------------------
1. `pick(cam)` returns the **finest plate that fully covers the camera rect**
   (plus `PAD`), so a plate edge is never visible inside a frame. No blending:
   a covering plate is always at least as sharp as a coarser one, the plates are
   graded with the same recipe, and a hard "switch" only happens while the
   camera is changing scale anyway.
2. `maybe_region_crop(cam)` returns a ready W×H RGB plate for the camera, using
   the same projection (`axis_k`, rotation, `legacy_a` vs `wrap_b`) as
   `core.crop_basemap`, which calls it first.
3. `plate_for_view(lon, lat, hd)` answers the QC gate: which plate would serve
   this camera and what world-plate width it is equivalent to, so
   `qc.check_basemap_res` reports the real upsampling instead of the 4096 px
   assumption.

Set `GGT_NO_REGION=1` to restore the single world plate (frozen proofs).
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

from PIL import Image

from .core import W, H, MERC_SIZE, axis_k

ROOT = Path(__file__).resolve().parents[1]
REG_DIR = ROOT / 'data' / 'basemap_cache' / 'regions'
INDEX = REG_DIR / 'index.json'
PAD_PX = 8                  # the camera rect must sit this many plate px inside
MAX_PLATE_PX = 1600        # meta only: how wide a cached plate may be


def enabled():
    return os.environ.get('GGT_NO_REGION', '') not in ('1', 'true', 'True')


_INDEX = None
_IMAGES = {}


def plates():
    """Plate metadata list (from `data/basemap_cache/regions/index.json`)."""
    global _INDEX
    if _INDEX is None:
        if not INDEX.is_file():
            _INDEX = []
            return _INDEX
        try:
            doc = json.loads(INDEX.read_text(encoding='utf-8'))
        except Exception:                                        # noqa: BLE001
            _INDEX = []
            return _INDEX
        out = []
        for p in doc.get('plates') or []:
            f = Path(p['file'])
            if not f.is_absolute():
                f = ROOT / f
            if not f.is_file():
                continue
            q = dict(p)
            q['path'] = f
            # world-plate width this plate is equivalent to (px per 360° of lon)
            q['world_px'] = float(p['w']) / max(1e-9, float(p['x1']) - float(p['x0']))
            out.append(q)
        out.sort(key=lambda r: -float(r['ppd_lat']))
        _INDEX = out
    return _INDEX


def _plate_image(p):
    im = _IMAGES.get(p['name'])
    if im is None:
        Image.MAX_IMAGE_PIXELS = None
        im = Image.open(p['path']).convert('RGB')
        im.load()
        if len(_IMAGES) >= 3:                      # keep two big plates at most
            _IMAGES.pop(next(iter(_IMAGES)))
        _IMAGES[p['name']] = im
    return im


def _cam_bbox(cam, aspect=None):
    """lon/lat bbox the frame sees (ignores rotation: conservative)."""
    hd = float(getattr(cam, 'hd', 0) or 0)
    if hd <= 0:
        return None
    lon, lat = float(cam.lon), float(cam.lat)
    # Mercator: one degree of latitude is stretched by 1/cos(lat) while a degree
    # of longitude keeps the equatorial scale, so a frame of `hd` degrees of
    # latitude is `hd * (W/H) / cos(lat)` degrees of longitude wide. Without the
    # /cos term the coverage test accepted plates that the crop then ran off
    # (measured at 65.7°N: the Bering plate was said to cover a 1.9° camera that
    # is really 4.7° wide, and the wrapped edge pasted Siberia into Alaska).
    wd = hd * (float(aspect or (W / float(H)))) / max(0.20, math.cos(math.radians(lat)))
    rot = abs(float(getattr(cam, 'rot', 0) or 0))
    if rot > 0.05:
        a = math.radians(min(45.0, rot))
        wd2 = wd * math.cos(a) + hd * math.sin(a)
        hd2 = wd * math.sin(a) + hd * math.cos(a)
        wd, hd = wd2, hd2
    return (lon - wd / 2.0, lat - hd / 2.0, lon + wd / 2.0, lat + hd / 2.0)


def _plate_span(p, merc):
    """Longitude span of a plate in mercator px (dates cross the dateline)."""
    return max(1.0, (float(p['x1']) - float(p['x0'])) * merc)


def _off_deg(lon, p):
    """Degrees east of the plate's left edge (wrapped into one turn)."""
    return float((float(lon) - float(p['lon0'])) % 360.0)


def _covers(p, bbox, pad_px=PAD_PX):
    """Is the camera rect inside the plate, with a few pixels of margin?

    The margin is in *plate pixels* (a camera border pixel resamples from a
    couple of source pixels); a percentage margin grew to 0.26° on the wide
    plate and pushed the hook fly-in off it for no reason.

    2026-11-15: the longitude test is measured **from the plate's own left
    edge**, wrapped into one turn, so a plate that straddles the dateline
    (Bering Strait: lon0 171°E .. lon1 189°E) covers a camera at −179° as well
    as one at +179°. The old absolute comparison could never cover such a
    camera, so the strait fell back to the 4096 px world plate at ~190×.
    """
    if bbox is None:
        return False
    lon0, lat0, lon1, lat1 = bbox
    mx = pad_px / max(1e-6, float(p.get('ppd_lon') or 1.0))
    my = pad_px / max(1e-6, float(p.get('ppd_lat') or 1.0))
    o0, o1 = _off_deg(lon0, p), _off_deg(lon1, p)
    if o1 < o0:                     # the camera's own box wraps the dateline
        o1 += 360.0
    span = float(p['lon1']) - float(p['lon0'])
    ok_lon = (o0 >= -mx and o1 <= span + mx)
    return (ok_lon and p['lat0'] + my <= lat0 and lat1 <= p['lat1'] - my)


def pick(cam):
    """Finest plate that fully covers this camera, or None."""
    if not enabled():
        return None
    bbox = _cam_bbox(cam)
    for p in plates():
        if _covers(p, bbox):
            return p
    return None


def plate_for_view(lon, lat, hd, aspect=None):
    """(name, ppd_lat, world_px) of the plate that would serve this camera."""
    class _C:                                                  # noqa: D401
        pass
    c = _C()
    c.lon, c.lat, c.hd, c.rot = float(lon), float(lat), float(hd), 0.0
    p = pick(c)
    if p is None:
        return None
    return (p['name'], float(p['ppd_lat']), float(p['world_px']))


def _crop_plate(p, cam, out_w=W, out_h=H, mode=None):
    im = _plate_image(p)
    mw, mh = im.size
    world_px = p['world_px']
    merc = float(MERC_SIZE.get())
    ratio = world_px / merc                  # plate px per camera merc px
    if mode == 'legacy_a':
        kx = ky = float(cam.k)
    else:
        kx, ky = axis_k(cam)
    Kx, Ky = kx * ratio, ky * ratio
    # distance from the plate's left edge, wrapped into one turn so a plate that
    # straddles the dateline serves a camera on either side of 180°
    Xc = ((float(cam.Xc) - float(p['x0']) * merc) % merc) * ratio
    Yc = (float(cam.Yc) - float(p['y0']) * merc) * ratio
    rot = float(getattr(cam, 'rot', 0) or 0)
    theta = math.radians(abs(rot)) if abs(rot) > 0.05 else 0.0
    extra_w = (W * math.cos(theta) + H * math.sin(theta) - W) if theta else 0.0
    extra_h = (W * math.sin(theta) + H * math.cos(theta) - H) if theta else 0.0
    Wp = int(math.ceil(W + extra_w + 4)) if theta else W
    Hp = int(math.ceil(H + extra_h + 4)) if theta else H
    x0 = Xc - Wp / 2.0 * Kx
    y0 = Yc - Hp / 2.0 * Ky
    sx0, sy0 = int(math.floor(x0)), int(math.floor(y0))
    sx1 = int(math.ceil(x0 + Wp * Kx))
    sy1 = int(math.ceil(y0 + Hp * Ky))
    px0, py0 = max(0, sx0), max(0, sy0)
    px1, py1 = min(mw, sx1), min(mh, sy1)
    if px1 - px0 < 2 or py1 - py0 < 2:
        return None
    piece = im.crop((px0, py0, px1, py1))
    dx0 = (px0 - x0) / Kx
    dy0 = (py0 - y0) / Ky
    dx1 = (px1 - x0) / Kx
    dy1 = (py1 - y0) / Ky
    tw, th = max(1, int(round(dx1 - dx0))), max(1, int(round(dy1 - dy0)))
    # downsampling a 1536 px/deg plate to a 738 px/deg frame with BILINEAR
    # moires on field edges; LANCZOS keeps the fields crisp.
    resample = Image.LANCZOS if (tw * th) < (px1 - px0) * (py1 - py0) * 0.72 else Image.BILINEAR
    piece = piece.resize((tw, th), resample)
    canvas = Image.new('RGB', (Wp, Hp), (8, 28, 48))
    canvas.paste(piece, (int(round(dx0)), int(round(dy0))))
    span_deg = float(p['x1']) - float(p['x0'])
    if sx1 > mw and span_deg >= 359.0:
        # the frame runs off the right end of a plate that spans the whole world:
        # its far side is the plate's left end (the two edges meet at the
        # dateline). A regional plate does NOT wrap — its edges are 360° − span
        # apart — so running off it must leave the ocean fill, never paste the
        # far side of the continent.
        wx1 = min(mw, sx1 - mw)
        if wx1 >= 2:
            off = (mw - x0) / Kx
            extra = im.crop((0, py0, wx1, py1))
            etw = max(1, int(round(wx1 / Kx)))
            eth = max(1, int(round((py1 - py0) / Ky)))
            extra = extra.resize((etw, eth), resample)
            canvas.paste(extra, (int(round(off)), int(round(dy0))))
    if theta:
        canvas = canvas.rotate(-rot, resample=Image.BILINEAR, expand=False,
                               fillcolor=(8, 28, 48))
        left = max(0, (Wp - W) // 2)
        top = max(0, (Hp - H) // 2)
        canvas = canvas.crop((left, top, left + W, top + H))
    if (out_w, out_h) != (W, H):
        canvas = canvas.resize((out_w, out_h), Image.BILINEAR)
    return canvas


def maybe_region_crop(cam, mode=None):
    """W×H RGB plate from the region stack, or None when no plate covers."""
    p = pick(cam)
    if p is None:
        return None
    try:
        return _crop_plate(p, cam, mode=mode)
    except Exception:                                            # noqa: BLE001
        return None


def plate_at(cam, name):
    """Crop a *named* plate for the camera (demos/QC); no coverage test."""
    for p in plates():
        if p['name'] == name:
            return _crop_plate(p, cam)
    raise KeyError(name)


def summary():
    out = []
    for p in plates():
        out.append(dict(name=p['name'], size=[p['w'], p['h']],
                        ppd_lat=round(float(p['ppd_lat']), 1),
                        bbox=[p['lon0'], p['lat0'], p['lon1'], p['lat1']],
                        licence=p['licence'], bytes=p.get('bytes')))
    return out
