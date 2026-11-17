"""Orthographic globe plate.

A mercator frame cannot show New York and Singapore together: the vertical
phone only covers about sixty degrees of longitude at the widest legal `hd`.
The reference holds both by looking at a globe. `plate.proj: "globe"` does
that here.

`disk` is the limb radius as a share of the frame's half-diagonal.

* `disk` 1.2 — the limb is outside the frame, so the picture is a window onto
  the globe (the wide route shot).
* `disk` 0.32 — a small Earth with space around it.

The same object projects lon/lat for routes, pins and riders, so they sit on
the disk they were drawn against. Sampling is the world plate (`world_z4`).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageFilter


class Ortho:
    proj = "globe"

    def __init__(self, lon, lat, hd=40.0, disk=1.15, blur=0.0, span=90.0, shift=0.0):
        self.lon = float(lon)
        self.lat = float(lat)
        self.hd = float(hd)
        self.disk = float(disk)
        self.blur = float(blur or 0)
        # degrees from the look point to the limb. 90 is a hemisphere
        # (orthographic). Wider than that is azimuthal equidistant, so a city
        # near the limb and Australia can share a disk that fills the phone.
        self.span = float(span)
        self.shift = float(shift)
        self.k = 8.0
        self.kx = 8.0
        self.rot = 0.0

    def __call__(self, lon, lat):
        import comp
        x, y, front = _fwd(float(lon), float(lat), self.lon, self.lat, self.span)
        if not front:
            return -8000.0, -8000.0
        r = _radius(self.disk, comp.W, comp.H)
        cy = comp.H / 2 + self.shift * comp.H
        return comp.W / 2 + x * r, cy - y * r


def _radius(disk, W, H):
    half = math.hypot(W / 2, H / 2)
    return max(40.0, float(disk) * half)


def _fwd(lon, lat, lon0, lat0, span=90.0):
    """Azimuthal forward. `span` 90 is the front hemisphere; wider is equidistant."""
    la, lo = math.radians(lat), math.radians(lon)
    la0, lo0 = math.radians(lat0), math.radians(lon0)
    cos_c = (math.sin(la0) * math.sin(la)
             + math.cos(la0) * math.cos(la) * math.cos(lo - lo0))
    cos_c = max(-1.0, min(1.0, cos_c))
    c = math.acos(cos_c)
    if math.degrees(c) > span - 0.4:
        return 0.0, 0.0, False
    x = math.cos(la) * math.sin(lo - lo0)
    y = (math.cos(la0) * math.sin(la)
         - math.sin(la0) * math.cos(la) * math.cos(lo - lo0))
    if span <= 92.0:
        return x, y, True
    s = math.sin(max(c, 1e-6))
    k = (c / math.radians(span)) / s
    return x * k, y * k, True


def resolve(story, tl, base, t):
    """The camera overlays should use at t: an Ortho during a globe beat."""
    disk, blur, proj = 1.15, 0.0, None
    span, shift = 90.0, 0.0
    oblique = None
    beats = list(zip(story.get("beats") or [], tl.get("beats") or []))
    for i, (b, tb) in enumerate(beats):
        end = beats[i + 1][1]["t0"] if i + 1 < len(beats) else tb["t1"] + 2.0
        if tb["t0"] - 1e-6 <= t <= end:
            pl = b.get("plate") or {}
            proj = pl.get("proj")
            disk = float(pl.get("disk", 1.15))
            blur = float(pl.get("blur", 0) or 0)
            span = float(pl.get("span", 90.0))
            shift = float(pl.get("shift", 0.0))
            oblique = pl.get("oblique")
            clouds = float(pl.get("clouds", 0) or 0)
            xs = pl.get("xs")
            tint = pl.get("tint")
            break
    if proj == "globe":
        return Ortho(base.lon, base.lat, base.hd, disk, blur, span, shift)
    try:
        base.blur = blur
        base.oblique = oblique
        base.clouds = clouds
        base.tint = tint
        if xs:
            base.kx = float(base.k) * float(xs)
    except Exception:
        pass
    return base


def render(cam: Ortho):
    """RGB globe, limb-darkened, space outside the disk."""
    import comp
    import plate as plate_mod
    W, H = comp.W, comp.H
    r = _radius(cam.disk, W, H)
    cy = H / 2 + cam.shift * H
    yy, xx = np.mgrid[0:H, 0:W]
    x = (xx - W / 2) / r
    y = -((yy - cy) / r)
    rho2 = x * x + y * y
    span = float(getattr(cam, "span", 90.0))
    if span <= 92.0:
        front = rho2 <= 0.992
        cos_c = np.sqrt(np.clip(1.0 - rho2, 0, 1))
        la0 = math.radians(cam.lat)
        lo0 = math.radians(cam.lon)
        lat = np.arcsin(np.clip(cos_c * math.sin(la0) + y * math.cos(la0), -1, 1))
        lon = lo0 + np.arctan2(x, cos_c * math.cos(la0) - y * math.sin(la0))
    else:
        rho = np.sqrt(np.maximum(rho2, 0))
        front = rho <= 0.998
        c = rho * math.radians(span)
        saz = np.divide(x, np.maximum(rho, 1e-6))
        caz = np.divide(y, np.maximum(rho, 1e-6))
        la0 = math.radians(cam.lat)
        lo0 = math.radians(cam.lon)
        sin_c, cos_c = np.sin(c), np.cos(c)
        lat = np.arcsin(np.clip(cos_c * math.sin(la0) + sin_c * math.cos(la0) * caz, -1, 1))
        lon = lo0 + np.arctan2(sin_c * saz, cos_c * math.cos(la0) - sin_c * math.sin(la0) * caz)
        cos_c = np.clip(np.cos(c), 0, 1)
    lon = (np.degrees(lon) + 180) % 360 - 180
    lat = np.degrees(lat)
    p = plate_mod.world()
    im = np.asarray(plate_mod._img(p))
    px = (lon + 180.0) / 360.0 * p["wp"] - p["ox"]
    rlat = np.radians(np.clip(lat, -85, 85))
    fy = (1 - np.log(np.tan(rlat) + 1 / np.cos(rlat)) / np.pi) / 2
    py = fy * p["wp"] - p["oy"]
    # bilinear sample
    x0 = np.clip(np.floor(px).astype(np.int32), 0, im.shape[1] - 2)
    y0 = np.clip(np.floor(py).astype(np.int32), 0, im.shape[0] - 2)
    fx = np.clip(px - x0, 0, 1)[..., None]
    fy = np.clip(py - y0, 0, 1)[..., None]
    c00 = im[y0, x0].astype(np.float32)
    c10 = im[y0, x0 + 1].astype(np.float32)
    c01 = im[y0 + 1, x0].astype(np.float32)
    c11 = im[y0 + 1, x0 + 1].astype(np.float32)
    samp = c00 * (1 - fx) * (1 - fy) + c10 * fx * (1 - fy) + c01 * (1 - fx) * fy + c11 * fx * fy
    # limb darkening so the disk reads as a sphere
    shade = np.clip(cos_c, 0, 1) ** 0.45
    samp *= (0.45 + 0.55 * shade)[..., None]
    space = np.zeros((H, W, 3), np.float32)
    space[:] = (6, 10, 22)
    # a few stars, stable
    rng = np.random.RandomState(3)
    for _ in range(80):
        sx, sy = int(rng.randint(0, W)), int(rng.randint(0, H))
        space[sy, sx] = 180
    out = np.where(front[..., None], samp, space)
    # a thin atmosphere so the limb reads as a sphere
    limb = (rho2 > 0.90) & front
    out[limb] = out[limb] * 0.65 + np.array([140, 180, 210]) * 0.35
    if cam.disk < 0.22:
        dim = np.zeros_like(out)
        yy_n = np.linspace(0, 1, H)[:, None]
        col = np.array([10, 36, 28]) * (0.45 + yy_n)
        dim[:] = col[:, None, :]
        out = np.where(front[..., None], out * 0.5, dim)
        sx, sy = int(W / 2 + r * 1.45), int(cy - r * 0.1)
        yy2 = (yy - sy) ** 2 + (xx - sx) ** 2
        flare = np.clip(1.0 - np.sqrt(yy2) / (r * 4.0), 0, 1) ** 2
        out = out + flare[..., None] * np.array([200, 220, 190]) * 0.4
    fr = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")
    if cam.blur:
        fr = fr.filter(ImageFilter.GaussianBlur(cam.blur))
    return fr


def land_bbox(im):
    """(x0, y0, x1, y1) of pixels that read as land, or None.

    Sea is the blue plate. Captions and chips sit in a band we ignore so the
    box is the map, not the type.
    """
    a = np.asarray(im.convert("RGB"))
    h, w = a.shape[:2]
    r, g, b = a[:, :, 0].astype(np.int16), a[:, :, 1].astype(np.int16), a[:, :, 2].astype(np.int16)
    sea = (b > r + 18) & (b > g + 5) & (b > 55)
    dark = (r + g + b) < 90
    land = (~sea) & (~dark)
    land[:int(h * 0.06), :] = False
    land[int(h * 0.84):, :] = False
    ys, xs = np.nonzero(land)
    if xs.size < 80:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def bbox_iou(a, b):
    if not a or not b:
        return 0.0
    ix0, iy0 = max(a[0], b[0]), max(a[1], b[1])
    ix1, iy1 = min(a[2], b[2]), min(a[3], b[3])
    iw, ih = max(0, ix1 - ix0), max(0, iy1 - iy0)
    inter = iw * ih
    aa = max(1, (a[2] - a[0]) * (a[3] - a[1]))
    bb = max(1, (b[2] - b[0]) * (b[3] - b[1]))
    return inter / (aa + bb - inter)
