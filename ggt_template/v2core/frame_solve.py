"""Solve a camera so our basemap land matches a reference frame.

Flat references use Web Mercator (`lon`, `lat`, `hd`, optional `xs`). A globe
fit is only for a frame that is actually a globe. The search is a coarse grid
followed by Nelder-Mead on the land/sea mask at 64×114, the same size
`FRAME_MATCH` scores.

    python3 ggt.py frame-solve <episode> --ref video.mp4 --at 6
"""
from __future__ import annotations

import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

FW, FH = 64, 114


def down64(im):
    if isinstance(im, np.ndarray):
        if im.shape[0] == FH and im.shape[1] == FW:
            return im
        im = Image.fromarray(im)
    return np.asarray(im.convert("RGB").resize((FW, FH), Image.BOX))


def land_mask(im):
    """Boolean land at 64×114.

    Sea is teal or blue. Land is green, brown, beige, or ice. Red routes,
    yellow type, and the caption band are neither, so an overlay cannot
    pose as a continent.
    """
    rgb = down64(im)
    r = rgb[:, :, 0].astype(np.int16)
    g = rgb[:, :, 1].astype(np.int16)
    b = rgb[:, :, 2].astype(np.int16)
    red = (r > 145) & (r > g + 35) & (r > b + 35)
    yellow = (r > 175) & (g > 150) & (b < 120)
    ignore = red | yellow
    # Ice is near-white. A blue channel a few points above red used to mark the
    # whole Antarctic sheet as sea (the 6 s plate is 239,244,252).
    chroma = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    ice = (np.maximum(np.maximum(r, g), b) > 188) & (chroma < 38)
    sea = (((b > r + 18) & (b > g + 6) & (b > 36)) | (
        (r < 45) & (b > 28) & (b >= g - 4) & (b > r)
    )) & ~ice
    green = (g > 42) & (g + 8 > b) & (r > 28) & (g + 15 > r)
    brown = (r > 85) & (r > b + 12) & (g > 48) & (r < 235) & (b < 200)
    land = (ice | green | brown) & ~sea & ~ignore
    white = (r > 210) & (g > 210) & (b > 205)
    near = (
        np.pad(land, 1)[:-2, 1:-1].astype(np.uint8)
        + np.pad(land, 1)[2:, 1:-1]
        + np.pad(land, 1)[1:-1, :-2]
        + np.pad(land, 1)[1:-1, 2:]
    )
    land = land & ~(white & (near < 2))
    # Pins, the red dash, yellow mileage, the green 19H, and a small white
    # plane are not land. A white ice sheet stays, because its neighbourhood
    # is white. The same mask is applied to the reference and to our frame.
    red = (r > 150) & (r > g + 40) & (r > b + 40)
    yellow = (r > 175) & (g > 145) & (b < 140)
    neon = (g > 160) & (g > r + 40) & (g > b + 20)
    local = (
        np.pad(white, 2)[:-4, 2:-2].astype(np.uint8)
        + np.pad(white, 2)[4:, 2:-2]
        + np.pad(white, 2)[2:-2, :-4]
        + np.pad(white, 2)[2:-2, 4:]
    )
    plane = white & (local < 2)
    ov = red | yellow | neon | plane
    ov = ov | np.pad(ov, 1)[:-2, 1:-1] | np.pad(ov, 1)[2:, 1:-1] | np.pad(ov, 1)[1:-1, :-2] | np.pad(ov, 1)[1:-1, 2:]
    return land & ~ov


def edge_map(im):
    rgb = down64(im).astype(np.float32)
    gy = rgb.mean(2)
    gx = np.zeros_like(gy)
    gv = np.zeros_like(gy)
    gx[:, 1:-1] = gy[:, 2:] - gy[:, :-2]
    gv[1:-1, :] = gy[2:, :] - gy[:-2, :]
    mag = np.hypot(gx, gv)
    return mag


def mask_iou(a, b):
    inter = int(np.logical_and(a, b).sum())
    union = int(np.logical_or(a, b).sum())
    if union < 8:
        return 0.0
    return inter / union


def edge_corr(a, b):
    x = np.asarray(a, np.float64).ravel()
    y = np.asarray(b, np.float64).ravel()
    x = x - x.mean()
    y = y - y.mean()
    d = math.sqrt(float((x * x).sum() * (y * y).sum()))
    if d < 1e-8:
        return 0.0
    return float((x * y).sum() / d)


def _cam(lon, lat, hd, xs, ys=1.0):
    import gv2
    cam = gv2.Cam(float(lon), float(lat), max(0.04, float(hd)))
    if abs(float(xs) - 1.0) > 1e-3:
        cam.kx = cam.k * float(xs)
    if abs(float(ys) - 1.0) > 1e-3:
        cam.ky = cam.k * float(ys)
    return cam


def basemap_land(lon, lat, hd, xs=1.0, ys=1.0):
    """Land mask of the Mercator plate at this camera, 64×114."""
    import plate
    cam = _cam(lon, lat, hd, xs, ys)
    p = plate.source(cam)
    m = np.asarray(plate._mask(p))
    x0, y0, x1, y1, _ = plate.rect(cam, p)
    cols = np.linspace(x0, x1, FW)
    rows = np.linspace(y0, y1, FH)
    xx, yy = np.meshgrid(cols, rows)
    if p.get("wrap"):
        xx = np.mod(xx, p["w"])
    inside = (yy >= 0) & (yy < m.shape[0])
    if not p.get("wrap"):
        inside &= (xx >= 0) & (xx < m.shape[1])
    xi = np.clip(np.rint(xx).astype(np.int32), 0, m.shape[1] - 1)
    yi = np.clip(np.rint(yy).astype(np.int32), 0, m.shape[0] - 1)
    return (m[yi, xi] > 110) & inside


def _score(target, edges, lon, lat, hd, xs, objective, ys=1.0):
    hd = float(np.clip(hd, 0.04, 600))
    xs = float(np.clip(xs, 0.5, 4.0))
    ys = float(np.clip(ys, 0.6, 1.4))
    lon = float((lon + 180) % 360 - 180)
    lat = float(np.clip(lat, -80, 80))
    land = basemap_land(lon, lat, hd, xs, ys)
    iou = mask_iou(target, land)
    pen = abs(float(land.mean()) - float(target.mean()))
    # a rect that hangs off the world plate paints a flat bar and hides Greenland
    import plate as _plate
    cover = _plate._cover(_plate.source(_cam(lon, lat, hd, xs, ys)), _cam(lon, lat, hd, xs, ys))
    if cover < 0.995:
        pen += (0.995 - cover) * 2.0
    if objective == "mask":
        return iou - 0.45 * pen, iou, 0.0
    # coastline of our plate against the reference edges
    coast = np.zeros_like(land, np.float64)
    coast[:, 1:] += land[:, 1:] != land[:, :-1]
    coast[1:, :] += land[1:, :] != land[:-1, :]
    corr = edge_corr(edges, coast)
    if objective == "edge":
        return corr, iou, corr
    return 0.45 * iou + 0.55 * max(0.0, corr), iou, corr


def _nelder_mead(fn, x0, step, iters=36):
    """Minimise fn. x0 and step are 1d arrays. No bounds; fn clamps."""
    n = len(x0)
    simplex = [np.array(x0, np.float64)]
    for i in range(n):
        p = np.array(x0, np.float64)
        p[i] += step[i]
        simplex.append(p)
    vals = [fn(p) for p in simplex]
    for _ in range(iters):
        order = np.argsort(vals)
        simplex = [simplex[i] for i in order]
        vals = [vals[i] for i in order]
        best = simplex[0]
        worst = simplex[-1]
        cen = np.mean(simplex[:-1], axis=0)
        refl = cen + (cen - worst)
        fr = fn(refl)
        if vals[0] <= fr < vals[-2]:
            simplex[-1], vals[-1] = refl, fr
            continue
        if fr < vals[0]:
            exp = cen + 2 * (cen - worst)
            fe = fn(exp)
            simplex[-1], vals[-1] = (exp, fe) if fe < fr else (refl, fr)
            continue
        contr = cen + 0.5 * (worst - cen)
        fc = fn(contr)
        if fc < vals[-1]:
            simplex[-1], vals[-1] = contr, fc
            continue
        for i in range(1, n + 1):
            simplex[i] = best + 0.5 * (simplex[i] - best)
            vals[i] = fn(simplex[i])
    i = int(np.argmin(vals))
    return simplex[i], vals[i]


def _grid(bounds):
    axes = []
    for lo, hi, n in bounds:
        axes.append(np.linspace(lo, hi, n))
    return axes


def anchor_pair(a, b):
    """Camera that lands two landmarks on their reference pixels.

    Each landmark is (lon, lat, x_px, y_px) on a 1080×1920 frame. The fit is
    the Mercator scale and offset that puts both points on those pixels.
    """
    import gv2
    from modules.core import wx, wy, ppd_lat, lat_of, MERC_SIZE
    (lon1, lat1, x1, y1) = a
    (lon2, lat2, x2, y2) = b
    dwx = wx(lon2) - wx(lon1)
    dwy = wy(lat2) - wy(lat1)
    dx = float(x2) - float(x1)
    dy = float(y2) - float(y1)
    kx = dwx / dx
    ky = dwy / dy
    wx0 = wx(lon1) - (float(x1) - gv2.W / 2) * kx
    wy0 = wy(lat1) - (float(y1) - gv2.H / 2) * ky
    wp = float(MERC_SIZE.get())
    lon0 = (wx0 / wp) * 360.0 - 180.0
    lat0 = lat_of(wy0, wp)
    k = abs(ky)
    hd = k * gv2.H / ppd_lat(lat0)
    xs = abs(kx) / k
    return {
        "lon": round(float(lon0), 4),
        "lat": round(float(lat0), 4),
        "hd": round(float(hd), 4),
        "xs": round(float(xs), 3),
        "ys": 1.0,
    }
    """Zoom at which lat 80 down to lat -78 fills the 1920 px frame."""
    from modules.core import wy, ppd_lat
    return abs(wy(80.0) - wy(-78.0)) / ppd_lat(lat)


def full_height_hd(lat=15.0):
    """Zoom at which lat 80 down to lat -78 fills the 1920 px frame."""
    from modules.core import wy, ppd_lat
    return abs(wy(80.0) - wy(-78.0)) / ppd_lat(lat)


def solve(ref_im, proj="mercator", objective="auto", bounds=None, xs0=1.0):
    """Return the camera that best matches `ref_im`.

    `proj` is `mercator` or `globe`. Globe frames are not searched here as a
    flat map; the caller keeps the globe plate. `objective` is `mask`, `edge`,
    or `auto` (edge when the reference land mask is too thin to trust).

    The default zoom range includes the full Mercator height (lat ±80 on this
    plate) and an independent vertical scale `ys` in 0.6..1.4, seeded at
    lon 30, lat 15.
    """
    if proj not in ("mercator", "globe"):
        raise ValueError(f"projection must be mercator or globe, not {proj}")
    target = land_mask(ref_im)
    edges = edge_map(ref_im)
    frac = float(target.mean())
    if objective == "auto":
        objective = "edge" if frac < 0.08 else "mask"
    seed_hd = full_height_hd(15.0)
    if bounds is None:
        bounds = [(0, 55, 8), (2, 22, 5),
                  (seed_hd * 0.88, seed_hd * 1.12, 4),
                  (1.05, 1.7, 4), (0.72, 1.05, 4)]
    elif len(bounds) == 4:
        bounds = list(bounds) + [(1.0, 1.0, 1)]
    axes = _grid(bounds)
    best = None

    def consider(lon, lat, hd, xs, ys):
        nonlocal best
        score, iou, corr = _score(target, edges, lon, lat, hd, xs, objective, ys)
        if best is None or score > best[0]:
            best = (score, iou, corr, float(lon), float(lat), float(hd), float(xs), float(ys))

    # The full-height window is always scored, even if a coarse cell misses it.
    consider(30.0, 15.0, seed_hd, 1.39, 1.0)
    consider(30.0, 15.0, seed_hd, 1.39, 0.8)
    consider(30.0, 15.0, seed_hd, 1.2, 0.75)
    for lon in axes[0]:
        for lat in axes[1]:
            for hd in axes[2]:
                for xs in axes[3]:
                    for ys in axes[4]:
                        consider(lon, lat, hd, xs, ys)
    lon, lat, hd, xs, ys = best[3:]
    x0 = np.array([lon, lat, math.log(max(hd, 0.05)), xs, ys])
    step = np.array([
        max(1.0, (bounds[0][1] - bounds[0][0]) / 18),
        max(0.4, (bounds[1][1] - bounds[1][0]) / 14),
        0.12,
        max(0.04, (bounds[3][1] - bounds[3][0]) / 10),
        max(0.04, (bounds[4][1] - bounds[4][0]) / 8),
    ])

    def fn(p):
        sc, _, _ = _score(target, edges, p[0], p[1], math.exp(p[2]), p[3], objective, p[4])
        return -sc

    p, _ = _nelder_mead(fn, x0, step, iters=42)
    lon, lat = float(p[0]), float(p[1])
    hd, xs, ys = float(math.exp(p[2])), float(p[3]), float(p[4])
    score, iou, corr = _score(target, edges, lon, lat, hd, xs, objective, ys)
    hd = float(np.clip(hd, 0.04, 600))
    xs = float(np.clip(xs, 0.5, 4.0))
    ys = float(np.clip(ys, 0.6, 1.4))
    lon = float((lon + 180) % 360 - 180)
    lat = float(np.clip(lat, -80, 80))
    return {
        "proj": proj,
        "objective": objective,
        "lon": round(lon, 4),
        "lat": round(lat, 4),
        "hd": round(hd, 4),
        "xs": round(xs, 3),
        "ys": round(ys, 3),
        "iou": round(iou, 3),
        "edge": round(corr, 3),
        "score": round(score, 3),
        "ref_land": round(frac, 3),
        "full_height_hd": round(seed_hd, 1),
    }


def grab(video, t, cache=Path("/tmp/ggt_framing")):
    cache.mkdir(exist_ok=True)
    dest = cache / f"{Path(video).name}_{float(t):.2f}.png"
    if not dest.exists():
        subprocess.run(
            ["ffmpeg", "-y", "-ss", str(t), "-i", str(video), "-frames:v", "1", str(dest)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
        )
    return Image.open(dest).convert("RGB")


def write_camera(story, beat_id, solved):
    """Put a solved Mercator camera on one beat. Drops a globe plate."""
    beat = next(b for b in story["beats"] if b.get("id") == beat_id)
    beat["cam"] = {"moves": [[0.05, solved["lon"], solved["lat"], solved["hd"], "hard"]]}
    plate = beat.setdefault("plate", {})
    for key in ("proj", "disk", "span", "shift", "roll"):
        plate.pop(key, None)
    if abs(solved.get("xs", 1.0) - 1.0) >= 0.03:
        plate["xs"] = solved["xs"]
    else:
        plate.pop("xs", None)
    if abs(solved.get("ys", 1.0) - 1.0) >= 0.03:
        plate["ys"] = solved["ys"]
    else:
        plate.pop("ys", None)
    plate.setdefault("state", "sat")
    return beat


def beat_for_ref(story, t):
    pairs = (story.get("framing") or {}).get("pairs") or []
    hit = min(pairs, key=lambda p: abs(float(p["ref"]) - float(t)), default=None)
    if hit is None or abs(float(hit["ref"]) - float(t)) > 0.2:
        return None
    return hit["beat"]
