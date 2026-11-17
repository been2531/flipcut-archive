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
        self.roll = 0.0
        self.k = 8.0
        self.kx = 8.0
        self.rot = 0.0

    def __call__(self, lon, lat):
        import comp
        x, y, front = _fwd(float(lon), float(lat), self.lon, self.lat, self.span)
        if not front:
            return -8000.0, -8000.0
        x, y = _roll(x, y, self.roll)
        r = _radius(self.disk, comp.W, comp.H)
        cy = comp.H / 2 + self.shift * comp.H
        return comp.W / 2 + x * r, cy - y * r


def _roll(x, y, deg):
    if not deg:
        return x, y
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return c * x - s * y, s * x + c * y


def _radius(disk, W, H):
    half = math.hypot(W / 2, H / 2)
    return max(40.0, float(disk) * half)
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
    span, shift, roll = 90.0, 0.0, 0.0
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
            roll = float(pl.get("roll", 0.0) or 0)
            oblique = pl.get("oblique")
            clouds = float(pl.get("clouds", 0) or 0)
            xs = pl.get("xs")
            tint = pl.get("tint")
            warm = float(pl.get("warm", 0) or 0)
            break
    if proj == "globe":
        g = Ortho(base.lon, base.lat, base.hd, disk, blur, span, shift)
        g.roll = roll
        try:
            g.warm = warm
        except Exception:
            pass
        return g
    try:
        base.blur = blur
        base.oblique = oblique
        base.clouds = clouds
        base.tint = tint
        base.warm = warm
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
    if getattr(cam, "roll", 0):
        a = math.radians(cam.roll)
        c, s = math.cos(a), math.sin(a)
        x, y = c * x + s * y, -s * x + c * y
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
    lat_s = np.clip(lat, -78, 78)
    rlat = np.radians(lat_s)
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
    # Longitude collapses at the poles and the mercator edge paints a star.
    # Cap those pixels with arctic water and antarctic ice.
    samp[lat > 76] = (18, 52, 96)
    samp[lat < -78] = (232, 236, 240)
    # limb darkening so the disk reads as a sphere
    shade = np.clip(cos_c, 0, 1) ** 0.55
    samp *= (0.78 + 0.22 * shade)[..., None]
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
        sx, sy = int(W / 2 + r * 2.15), int(cy - r * 0.05)
        yy2 = (yy - sy) ** 2 + (xx - sx) ** 2
        flare = np.clip(1.0 - np.sqrt(yy2) / (r * 7.5), 0, 1) ** 1.4
        core = np.clip(1.0 - np.sqrt(yy2) / (r * 0.85), 0, 1) ** 2
        out = out + flare[..., None] * np.array([190, 220, 210]) * 0.85
        out = out + core[..., None] * np.array([255, 255, 245]) * 0.95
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


FRAME_W, FRAME_H = 64, 114


def _down64(im):
    """Both frames of a pair, at the size FRAME_MATCH compares."""
    return np.asarray(im.convert("RGB").resize((FRAME_W, FRAME_H), Image.BOX))


def classify64(im):
    """Land and sea at 64x114, plus an edge map.

    Overlays (red route, yellow type, the caption band) are neither, so a
    label cannot pose as a continent. Ice and pale land count as land. Dark
    blue water counts as sea. Anything else is ignored.
    """
    rgb = im if isinstance(im, np.ndarray) else _down64(im)
    if rgb.shape[1] != FRAME_W or rgb.shape[0] != FRAME_H:
        rgb = _down64(Image.fromarray(rgb))
    r = rgb[:, :, 0].astype(np.int16)
    g = rgb[:, :, 1].astype(np.int16)
    b = rgb[:, :, 2].astype(np.int16)
    red = (r > 145) & (r > g + 35) & (r > b + 35)
    yellow = (r > 175) & (g > 145) & (b < 130) & (r + g > b + 180)
    band = np.zeros(r.shape, bool)
    band[int(FRAME_H * 0.78):int(FRAME_H * 0.90), :] = True
    ignore = red | yellow | band
    sea = (((b > r + 8) & (b + 4 >= g) & (b > 30))
           | ((r < 28) & (g < 42) & (b > 24) & (b >= g)))
    ice = (r > 168) & (g > 168) & (b > 160) & (np.abs(r - b) < 40)
    # anything that is not water, not an overlay and not near-black is land,
    # including dark olive, beige and ice
    lit = (r.astype(np.int16) + g + b) > 68
    land = (ice | (lit & ~sea)) & ~ignore
    sea = sea & ~ignore & ~land
    # dashed route paint and caption flecks are white and only a pixel wide;
    # an ice cap is a solid white region, so it stays land
    white = (r > 210) & (g > 210) & (b > 205)
    near = (
        np.pad(land, 1)[0:-2, 1:-1].astype(np.uint8)
        + np.pad(land, 1)[2:, 1:-1]
        + np.pad(land, 1)[1:-1, 0:-2]
        + np.pad(land, 1)[1:-1, 2:]
    )
    speck = white & land & (near < 2)
    land = land & ~speck
    gy = rgb.astype(np.float32).mean(2)
    gx = np.zeros_like(gy)
    gyv = np.zeros_like(gy)
    gx[:, 1:-1] = gy[:, 2:] - gy[:, :-2]
    gyv[1:-1, :] = gy[2:, :] - gy[:-2, :]
    edge = np.hypot(gx, gyv)
    edge[band] = 0
    return land, sea, edge


def mask_iou(a, b):
    inter = int(np.logical_and(a, b).sum())
    union = int(np.logical_or(a, b).sum())
    if union < 8:
        return 0.0
    return inter / union


def edge_corr(a, b):
    x = a.astype(np.float64).ravel()
    y = b.astype(np.float64).ravel()
    x = x - x.mean()
    y = y - y.mean()
    d = math.sqrt(float((x * x).sum() * (y * y).sum()))
    if d < 1e-6:
        return 0.0
    return float((x * y).sum() / d)


def frame_scores(ref_im, our_im):
    """Land/sea IoU and edge-map correlation of one pair, both at 64x114."""
    rl, _, re = classify64(ref_im)
    ol, _, oe = classify64(our_im)
    return {"iou": round(mask_iou(rl, ol), 3), "edge": round(edge_corr(re, oe), 3)}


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
