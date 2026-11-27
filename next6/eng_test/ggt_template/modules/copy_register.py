"""Stage A registration: camera, cloud window, caption vs each paired ref.

Clouds are ALWAYS our own CloudVignette (vendored video/photo plate).
Ref pixels are never extracted or composited. Match by measurement: coverage, clear oval,
puff scale, luminance, lighting, edge softness.
"""
from __future__ import annotations
import json
import math
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from .core import W, H, Cam, HOLD_PAN_H_S, ROOT
from .copy_metric import (compare, gate, overlay_sheet, cloud_crop_sheet, SSIM_PASS,
                          MAE_PASS, CHAMFER_PASS_PX, CHAMFER_PASS_FRAC,
                          CHAMFER_MED_PASS_PX, CHAMFER_P90_PASS_PX,
                          CHAMFER_P90_FLOOR_SLACK_PX, p90_pass_limit, med_pass_limit,
                          CLOUD_CONTRAST_TOL, CLOUD_SPEC_TOL,
                          CLOUD_HIST_CORR_PASS, CLOUD_DARK_P2_SLACK_L, CLOUD_GRAD_P99_MULT,
                          cloud_hist_corr, cloud_darkest_p2_lstar, cloud_grad_p99,
                          dominant_puff_scale, cloud_band_contrast, cloud_band_energy,
                          hole_tangent_metrics, hole_edge_ramp_width,
                          hole_min_curvature_radius, alpha_smoothness_metrics)

REG_PATH = ROOT / 'data' / 'copy_register.json'
QA = ROOT / 'QA'
# Coastline edge-IoU dilation on the full 1080×1920 frame. Edges that fall
# within this many pixels of each other count as overlapping.
# 6 px ≈ 0.56 % of frame width (a few-pixel coast tolerance).
# Edge-IoU @ this dilation is informational; the gate is now chamfer.
EDGE_DILATE_PX = 6
# Stay this many pixels inside the clear region so the cloud-hole boundary
# is not treated as a coastline.
CHAMFER_CLEAR_ERODE = 16

# Visual clear-oval overrides (automated fit undershoots height on Brazil).
WINDOW_OVERRIDE = {
    'flow': {
        '4.0': [0.50, 0.395, 0.40, 0.225],
        '6.8': [0.50, 0.30, 0.48, 0.28],
    },
}


# Visually locked cameras (search would otherwise prefer a wrong zoom).
LOCKED_CAM = {
    # Flow: visual locks. Automated land-IoU search wanders (wrong zoom).
    # Re-score against NE2 after the parchment grade; refine by overlay.
    'flow': {
        # Solved by registering the ref tan/teal land mask into an 8192 NE2
        # mercator world (scale + translation, rot ~ 0). Affine x/y scale
        # ratio is ~1.00 — not a stretched 9:16 crop. Do not hand-search.
        '4.0': [81.592, 36.296, 358.87],
        '6.8': [-93.376, 19.680, 177.15],
    },
    'network': {
        '4.0': [-32.0, 12.0, 260.0],
        '6.8': [164.0, -8.0, 210.0],
    },
    'heatmap': {
        '4.0': [136.2, 36.2, 24.0],
        '6.8': [129.863, 32.773, 0.013],
    },
    'timeline': {
        '4.0': [56.3, 33.1, 180.0],
        '6.8': [66.3, 35.0, 20.0],
        '9.2': [66.3, 35.0, 20.0],
    },
    'boundary': {
        '4.0': [127.5, 45.0, 32.0],
        '6.8': [127.5, 45.0, 32.0],
    },
    'label': {
        '4.0': [129.863, 32.773, 0.013],
        '6.8': [143.23, 21.58, 71.76],
    },
    'camera': {
        '4.0': [137.6, 37.4, 22.0],
        '9.2': [129.863, 32.773, 0.013],
    },
    'story': {
        '4.0': [129.86245, 32.77295, 0.0175],
        '6.8': [127.5, 45.0, 32.0],
    },
}

SEEDS = {
    'flow': {
        '4.0': dict(cam=(80.0, 38.0, 315.0), dlon=10, dlat=8, dhd=50, clouds=True),
        '6.8': dict(cam=(-100.0, 48.0, 82.0), dlon=14, dlat=12, dhd=28, clouds=True),
    },
    'network': {
        '4.0': dict(cam=(-42.0, 8.0, 340.0), dlon=30, dlat=22, dhd=110, clouds=False),
        '6.8': dict(cam=(10.0, -58.0, 280.0), dlon=30, dlat=22, dhd=110, clouds=False),
    },
    'heatmap': {
        '4.0': dict(cam=(136.2, 36.2, 24.0), dlon=8, dlat=8, dhd=16, clouds=False),
        '6.8': dict(cam=(129.863, 32.773, 7.0), dlon=4, dlat=4, dhd=6, clouds=False),
    },
    'timeline': {
        '4.0': dict(cam=(70.0, 55.0, 95.0), dlon=25, dlat=18, dhd=50, clouds=False),
        '6.8': dict(cam=(66.0, 36.0, 70.0), dlon=20, dlat=16, dhd=40, clouds=False),
    },
    'boundary': {
        '4.0': dict(cam=(128.0, 44.0, 32.0), dlon=12, dlat=10, dhd=18, clouds=False),
        '6.8': dict(cam=(128.0, 44.0, 32.0), dlon=12, dlat=10, dhd=18, clouds=False),
    },
    'label': {
        '4.0': dict(cam=(129.863, 32.773, 6.5), dlon=4, dlat=4, dhd=5, clouds=False),
        '6.8': dict(cam=(136.5, 36.5, 26.0), dlon=8, dlat=8, dhd=14, clouds=False),
    },
    'camera': {
        '4.0': dict(cam=(137.6, 37.4, 22.0), dlon=8, dlat=8, dhd=12, clouds=False),
        '9.2': dict(cam=(129.863 - 1.15, 32.773 - 0.50, 5.4), dlon=4, dlat=4, dhd=4, clouds=False),
    },
}


def load_register():
    if REG_PATH.is_file():
        return json.loads(REG_PATH.read_text())
    return {}


def save_register(data):
    REG_PATH.parent.mkdir(parents=True, exist_ok=True)
    REG_PATH.write_text(json.dumps(data, indent=2))
    return REG_PATH


def authored_for_effective(lon, lat, hd, t, t_hold_start):
    """Invert HOLD_DRIFT so pose_at(t) lands on (lon, lat, hd)."""
    dt = max(0.0, float(t) - float(t_hold_start))
    return (float(lon) - HOLD_PAN_H_S * dt * float(hd) * 0.92,
            float(lat) - HOLD_PAN_H_S * dt * float(hd) * 0.39,
            float(hd))


def _channels(rgb):
    arr = np.asarray(rgb.convert('RGB') if hasattr(rgb, 'convert') else rgb)
    if arr.shape[0] != H or arr.shape[1] != W:
        arr = np.asarray(Image.fromarray(arr).resize((W, H), Image.BILINEAR))
    r = arr[:, :, 0].astype(np.int16)
    g = arr[:, :, 1].astype(np.int16)
    b = arr[:, :, 2].astype(np.int16)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    mx = np.maximum(np.maximum(r, g), b).astype(np.float32)
    mn = np.minimum(np.minimum(r, g), b).astype(np.float32)
    sat = (mx - mn) / np.maximum(mx, 1.0)
    return arr, r, g, b, lum, sat


def classify(rgb):
    """Return dict of boolean masks + caption box for a 1080x1920 frame."""
    arr, r, g, b, lum, sat = _channels(rgb)
    caption = (lum > 205) & (sat < 0.22)
    caption[: int(0.10 * H)] = False
    # land: warm parchment / vegetated / desert (R > B, R ~ G)
    land = (r > b + 16) & (r + 6 >= g) & (lum > 118) & (lum < 222) & ~caption
    # Faction crimson (ref4 Japan fill) is land, not ink.
    crimson = ((sat > 0.40) & (r > 110) & (r > g + 40) & (np.abs(g.astype(np.int16) - b.astype(np.int16)) < 40)
               & (lum > 35) & (lum < 200) & ~caption)
    land = land | crimson
    ice = (lum > 188) & (sat < 0.16) & ~caption
    # sea: teal/cyan — G well above R and close to B
    # cloud: slate blue — B above R, but not the green-heavy teal of open ocean
    sea = (b > r + 6) & (g >= r + 18) & (g >= b - 15) & ~land & ~caption
    cloud = (b > r + 8) & ~sea & ~land & ~caption
    cloud = _majority(cloud, 3)
    land = (land | ice) & ~cloud
    # Overlay ink (orange dashes, green dots) is not shoreline. Dilate so
    # anti-aliased rims don't remain as phantom coasts (t30 right-edge tail).
    # The first cut (sat>0.32, r>140, lum>110) also matched our compensated
    # parchment (sat ~0.32–0.36, r-g ~12) and erased most copy land, leaving
    # thin inland ribbons that inflated chamfer p90. Orange ink is much
    # redder than parchment (dash ~[221,139,35], r-g ~80, sat ~0.84).
    try:
        from scipy.ndimage import binary_dilation
        # Orange route ink only (g well above b). Pure crimson (g≈b) stays land.
        hot = ((sat > 0.38) & (r > 150) & (r > g + 20) & (g > b + 25)
               & (lum > 110) & ~caption)
        green = (sat > 0.32) & (g > r + 12) & (g > 130) & ~caption
        land = land & ~binary_dilation(hot | green, iterations=3)
    except Exception:
        pass
    cap_box = detect_caption_from_mask(caption)
    return dict(rgb=arr, land=land, sea=sea, cloud=cloud, caption=caption,
                ice=ice, cap_box=cap_box, lum=lum, sat=sat)


def _majority(mask, k=3):
    im = Image.fromarray(mask.astype(np.uint8) * 255, 'L')
    im = im.filter(ImageFilter.MedianFilter(size=k))
    return np.asarray(im) > 127


def detect_caption_from_mask(white):
    row = white.mean(axis=1)
    ys = np.where(row > 0.012)[0]
    if len(ys) < 6:
        return None
    bands = []
    start = prev = int(ys[0])
    for y in ys[1:]:
        y = int(y)
        if y - prev > 16:
            bands.append((start, prev))
            start = y
        prev = y
    bands.append((start, prev))
    best = None
    best_score = -1
    for y0, y1 in bands:
        h = y1 - y0 + 1
        if h < 10 or h > 140:
            continue
        cy = 0.5 * (y0 + y1) / H
        if cy < 0.52 or cy > 0.90:
            continue
        sl = white[y0:y1 + 1]
        col = sl.mean(axis=0)
        xs = np.where(col > 0.06)[0]
        if len(xs) < 24:
            continue
        # largest contiguous run (ignore nearby route dashes / sparkle)
        best_a = best_b = int(xs[0])
        a = prev = int(xs[0])
        for x in xs[1:]:
            x = int(x)
            if x - prev > 36:
                if prev - a > best_b - best_a:
                    best_a, best_b = a, prev
                a = x
            prev = x
        if prev - a > best_b - best_a:
            best_a, best_b = a, prev
        x0, x1 = best_a, best_b
        if (x1 - x0) < 80:
            continue
        # Grow the band to include descenders / capital tops whose row-mean
        # across the full 1080 px frame falls under 0.012 (a 12 px 'p' tail
        # is only ~0.011 of the width). Require a handful of ink pixels.
        gy0, gy1 = int(y0), int(y1)
        while gy0 > 0 and int(white[gy0 - 1, x0:x1 + 1].sum()) >= 6:
            gy0 -= 1
        while gy1 < white.shape[0] - 1 and int(white[gy1 + 1, x0:x1 + 1].sum()) >= 6:
            gy1 += 1
        y0, y1, h = gy0, gy1, gy1 - gy0 + 1
        sl = white[y0:y1 + 1]
        score = float(sl.sum())
        if score > best_score:
            best_score = score
            best = dict(x0=x0, y0=int(y0), x1=x1, y1=int(y1),
                        cx=int((x0 + x1) / 2), cy=int((y0 + y1) / 2),
                        w=int(x1 - x0), h=int(h))
    return best


def bbox_iou(a, b):
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    ax0, ay0, ax1, ay1 = a['x0'], a['y0'], a['x1'], a['y1']
    bx0, by0, bx1, by1 = b['x0'], b['y0'], b['x1'], b['y1']
    ix0, iy0 = max(ax0, bx0), max(ay0, by0)
    ix1, iy1 = min(ax1, bx1), min(ay1, by1)
    iw, ih = max(0, ix1 - ix0), max(0, iy1 - iy0)
    inter = iw * ih
    union = (ax1 - ax0) * (ay1 - ay0) + (bx1 - bx0) * (by1 - by0) - inter
    return float(inter / union) if union > 0 else 0.0


def _edge(mask, rad=None):
    if rad is None:
        rad = EDGE_DILATE_PX
    rad = max(1, int(round(rad)))
    im = Image.fromarray(mask.astype(np.uint8) * 255, 'L')
    k = rad * 2 + 1
    dil = np.asarray(im.filter(ImageFilter.MaxFilter(k))) > 127
    ero = np.asarray(im.filter(ImageFilter.MinFilter(k))) > 127
    return dil & ~ero


def edge_iou(a, b, dilate_px=None, scale=1.0):
    """IoU of dilated coastline bands. dilate_px is full-res pixels."""
    if dilate_px is None:
        dilate_px = EDGE_DILATE_PX
    rad = max(1, int(round(float(dilate_px) * float(scale))))
    ea, eb = _edge(a, rad=rad), _edge(b, rad=rad)
    inter = np.logical_and(ea, eb).sum()
    union = np.logical_or(ea, eb).sum()
    return float(inter / union) if union else 0.0


def land_iou(a, b):
    inter = np.logical_and(a, b).sum()
    union = np.logical_or(a, b).sum()
    return float(inter / union) if union else 0.0


def true_coasts(land, clear, erode_px=CHAMFER_CLEAR_ERODE, scale=1.0):
    """1 px land/sea edges inside the eroded clear hole (not the cloud rim)."""
    from scipy.ndimage import binary_erosion
    if clear is None:
        safe = np.ones_like(land, dtype=bool)
    else:
        er = max(1, int(round(float(erode_px) * float(scale))))
        safe = binary_erosion(clear.astype(bool), iterations=er)
    return _edge(land, rad=1) & safe


def coast_chamfer(ref_land, copy_land, clear, scale=1.0):
    """Symmetric mean chamfer of true coastlines, in full-res pixels.

    Returns a dict or None if either side has no coast pixels. Distances
    computed on the (possibly downsampled) arrays are divided by `scale`.
    """
    from scipy.ndimage import distance_transform_edt
    ea = true_coasts(ref_land, clear, scale=scale)
    eb = true_coasts(copy_land, clear, scale=scale)
    if not ea.any() or not eb.any():
        return None
    da = distance_transform_edt(~ea)
    db = distance_transform_edt(~eb)
    fwd = da[eb]
    rev = db[ea]
    inv = 1.0 / max(float(scale), 1e-6)
    mean = 0.5 * (float(fwd.mean()) + float(rev.mean())) * inv
    med = 0.5 * (float(np.median(fwd)) + float(np.median(rev))) * inv
    p90 = 0.5 * (float(np.percentile(fwd, 90)) + float(np.percentile(rev, 90))) * inv
    # worst pixel: the edge point farthest from the other coastline
    if float(fwd.max()) >= float(rev.max()):
        ys, xs = np.where(eb)
        i = int(np.argmax(fwd))
        worst = float(fwd[i]) * inv
    else:
        ys, xs = np.where(ea)
        i = int(np.argmax(rev))
        worst = float(rev[i]) * inv
    xi, yi = float(xs[i]) / float(scale), float(ys[i]) / float(scale)
    return {
        'coast_chamfer': mean,
        'coast_chamfer_med': med,
        'coast_chamfer_p90': p90,
        'coast_chamfer_worst': worst,
        'chamfer_worst_xy': (xi, yi),
    }


def chamfer_offset_image(copy_im, ref_land, copy_land, clear, info):
    """Copy frame with cyan=ref coasts, red=copy coasts, yellow ring at worst."""
    from PIL import ImageDraw
    base = copy_im.convert('RGB').resize((W, H), Image.BILINEAR) if copy_im.size != (W, H) else copy_im.convert('RGB')
    arr = (np.asarray(base).astype(np.float32) * 0.55).clip(0, 255).astype(np.uint8)
    ea = true_coasts(ref_land, clear)
    eb = true_coasts(copy_land, clear)
    arr[ea] = (80, 220, 255)
    arr[eb] = (255, 72, 72)
    both = ea & eb
    arr[both] = (255, 255, 255)
    im = Image.fromarray(arr, 'RGB').convert('RGBA')
    d = ImageDraw.Draw(im)
    if info and info.get('chamfer_worst_xy'):
        x, y = info['chamfer_worst_xy']
        r = 28
        d.ellipse([x - r, y - r, x + r, y + r], outline=(255, 220, 40, 255), width=5)
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(255, 220, 40, 255))
        label = f"worst {info.get('coast_chamfer_worst', 0):.0f}px  mean {info.get('coast_chamfer', 0):.1f}px"
        d.rectangle([x + 24, y - 36, x + 24 + 9 * len(label), y - 8], fill=(12, 14, 18, 200))
        from .core import text_sprite, paste
        paste(im, text_sprite(label, 22, (255, 220, 40), stroke=3), x + 24, y - 22, 0, 1)
    return im


def fit_window(cloud):
    """Ellipse (cx, cy, rx, ry) in 0-1 coords whose interior is the clear oval."""
    # downsample — shape of the oval is what matters, not pixel noise
    if cloud.shape[0] > 600:
        cloud = np.asarray(
            Image.fromarray(cloud.astype(np.uint8) * 255, 'L').resize((270, 480), Image.BILINEAR)
        ) > 127
    h, w = cloud.shape
    yy = (np.arange(h) + 0.5) / h
    xx = (np.arange(w) + 0.5) / w
    XX, YY = np.meshgrid(xx, yy)
    best = (0.50, 0.38, 0.40, 0.26)
    best_s = -1e9
    # coarse then refine
    for cx in np.linspace(0.42, 0.58, 9):
        for cy in np.linspace(0.26, 0.48, 12):
            for rx in np.linspace(0.26, 0.52, 14):
                for ry in np.linspace(0.16, 0.38, 12):
                    inside = ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 < 1.0
                    if inside.sum() < 2000:
                        continue
                    # want clear inside, cloudy outside
                    s = (1.0 - float(cloud[inside].mean())) * 0.62 + float(cloud[~inside].mean()) * 0.38
                    if s > best_s:
                        best_s = s
                        best = (float(cx), float(cy), float(rx), float(ry))
    return list(best), float(best_s)


def fit_clear_contour(cloud, n_points=96):
    """Simplify the largest clear (non-cloud) blob to a closed 0-1 contour."""
    from skimage import measure
    clear = (~cloud).astype(np.uint8)
    im = Image.fromarray(clear * 255, 'L')
    im = im.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9))
    # shrink the clear hole so billow can wrap the continents (coverage was ~10 pp low)
    im = im.filter(ImageFilter.MinFilter(49))
    small = im.resize((180, 320), Image.BILINEAR)
    arr = np.asarray(small) > 127
    padded = np.pad(arr.astype(np.float32), 3, mode='constant', constant_values=0.0)
    cons = measure.find_contours(padded, 0.5)
    if not cons:
        return None
    def _area(c):
        # shoelace on (row, col)
        x = c[:, 1]; y = c[:, 0]
        return float(abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))) * 0.5)
    cons = sorted(cons, key=_area, reverse=True)
    c = cons[0]
    # drop pad
    c = c - 3.0
    h, w = arr.shape
    # subsample / shapely simplify
    pts = [(float(col) / w, float(row) / h) for row, col in c]
    try:
        from shapely.geometry import Polygon
        poly = Polygon(pts)
        if poly.is_valid and not poly.is_empty:
            poly = poly.simplify(0.004, preserve_topology=True)
            if poly.geom_type == 'Polygon' and not poly.is_empty:
                pts = list(poly.exterior.coords)
    except Exception:
        step = max(1, len(pts) // n_points)
        pts = pts[::step]
    # bound length
    if len(pts) > n_points:
        idx = np.linspace(0, len(pts) - 1, n_points).astype(int)
        pts = [pts[i] for i in idx]
    out = []
    for p in pts:
        x = float(min(1.0, max(0.0, p[0])))
        y = float(min(1.0, max(0.0, p[1])))
        # Do not let the hole clip to the frame — that draws a hard straight
        # edge (the rectangular top we were seeing on t=25).
        if x < 0.03 or x > 0.97 or y < 0.04 or y > 0.96:
            continue
        out.append([round(x, 4), round(y, 4)])
    if len(out) >= 5 and out[0] != out[-1]:
        out.append(out[0])
    return out if len(out) >= 6 else None


def pick_cloud_crop(cloud, min_h=340):
    """Axis-aligned crop covering the cloudiest wide band (for side-by-side)."""
    h, w = cloud.shape
    min_h = min(min_h, h // 2)
    best_y, best = 0, -1.0
    step = 16
    for y in range(0, h - min_h + 1, step):
        m = float(cloud[y:y + min_h].mean())
        if m > best:
            best, best_y = m, y
    return (0, int(best_y), int(w), int(best_y + min_h))


def _mean_rgb(arr, mask):
    if mask is None or not mask.any():
        return None
    return [round(float(x), 2) for x in arr[mask].mean(axis=0)]


def cloud_structure(cls):
    """Puff scale + lighting stats from OUR classifier (not exported pixels)."""
    cloud = cls['cloud']
    lum = cls['lum']
    arr = cls['rgb']
    if not cloud.any():
        return {}
    clum = lum[cloud]
    hi = cloud & (lum >= np.median(clum))
    lo = cloud & (lum < np.median(clum))
    gy, gx = np.gradient(lum)
    gmag = np.hypot(gx, gy)
    char = float(clum.std() / (float(gmag[cloud].mean()) + 1e-6))
    # map characteristic length (px) to billow cell count along height
    puff_cells = float(np.clip(H / max(char * 3.2, 80.0), 3.0, 8.0))
    cap_rgb = None
    if cls.get('cap_box'):
        b = cls['cap_box']
        crop = arr[b['y0']:b['y1'], b['x0']:b['x1']]
        lc = 0.299 * crop[:, :, 0] + 0.587 * crop[:, :, 1] + 0.114 * crop[:, :, 2]
        ink = crop[lc > 200]
        if len(ink):
            cap_rgb = [round(float(x), 1) for x in ink.mean(axis=0)]
    return dict(
        cloud_rgb=_mean_rgb(arr, cloud),
        lit=_mean_rgb(arr, hi),
        belly=_mean_rgb(arr, lo),
        land_rgb=_mean_rgb(arr, cls['land']),
        sea_rgb=_mean_rgb(arr, cls['sea']),
        lum_mean=round(float(clum.mean()), 2),
        lum_std=round(float(clum.std()), 2),
        puff_char_px=round(char, 1),
        puff_cells=round(puff_cells, 2),
        caption_rgb=cap_rgb,
    )


def measure_ref(rgb, mod=None, tkey=None):
    cls = classify(rgb)
    fog = float(cls['cloud'].mean())
    window, wscore = fit_window(cls['cloud']) if fog > 0.12 else ([0.5, 0.42, 0.55, 0.40], 0.0)
    if mod and tkey and WINDOW_OVERRIDE.get(mod, {}).get(tkey):
        window = list(WINDOW_OVERRIDE[mod][tkey])
    cap = cls['cap_box']
    crop = pick_cloud_crop(cls['cloud']) if fog > 0.12 else None
    # Orange dash corridors (t30 Atlantic) must not pull the hole sideways —
    # that left the Caribbean inside the polygon and parchment leaked through.
    try:
        from scipy.ndimage import binary_dilation
        arr, sat, lum = cls['rgb'], cls['sat'], cls['lum']
        r = arr[:, :, 0].astype(np.int16)
        hot = (sat > 0.32) & (r > 140) & (lum > 110) & ~cls['caption']
        blocked = binary_dilation(hot, iterations=6)
        cloud_for_hole = cls['cloud'] | blocked
    except Exception:
        cloud_for_hole = cls['cloud']
    contour = fit_clear_contour(cloud_for_hole) if fog > 0.12 else None
    out = dict(
        fog_frac=fog,
        window=window,
        window_score=wscore,
        caption=cap,
        crop=list(crop) if crop else None,
        clear_contour=contour,
        land_frac=float(cls['land'].mean()),
        edge_dilate_px=EDGE_DILATE_PX,
    )
    out.update(cloud_structure(cls))
    return out, cls


def _resize_mask(mask, tw, th):
    im = Image.fromarray(mask.astype(np.uint8) * 255, 'L').resize((tw, th), Image.NEAREST)
    return np.asarray(im) > 127


def search_camera(ref_land, ref_cloud, seed, dlon=30, dlat=22, dhd=80, scale=0.25,
                  res='50m', simplify_deg=0.0):
    """Coarse-to-fine lon/lat/hd search maximizing dilated coastline edge-IoU."""
    from .basemap_style import crop_land_mask
    sh = int(H * scale)
    sw = int(W * scale)
    land = _resize_mask(ref_land, sw, sh)
    clear = _resize_mask(~ref_cloud, sw, sh) if ref_cloud is not None else np.ones((sh, sw), bool)
    if float(clear.mean()) < 0.08:
        clear = np.ones((sh, sw), bool)

    def score(lon, lat, hd):
        hd = max(3.0, float(hd))
        cam = Cam(float(lon), float(lat), hd, 0.0)
        try:
            our = crop_land_mask(cam, scale=scale, res=res, simplify_deg=simplify_deg)
        except Exception:
            return -1.0
        if our.shape != (sh, sw):
            our = _resize_mask(our, sw, sh)
        return edge_iou(land & clear, our & clear, scale=scale)

    lon0, lat0, hd0 = [float(x) for x in seed]
    best = (lon0, lat0, hd0)
    best_s = score(*best)
    spans = [
        (dlon, dlat, dhd, 7, 7, 5),
        (max(4.0, dlon * 0.28), max(3.0, dlat * 0.28), max(6.0, dhd * 0.28), 5, 5, 5),
        (max(1.2, dlon * 0.10), max(1.0, dlat * 0.10), max(2.0, dhd * 0.10), 5, 5, 5),
    ]
    n_eval = 1
    for slon, slat, shd, nl, na, nh in spans:
        lons = np.linspace(best[0] - slon, best[0] + slon, nl)
        lats = np.linspace(best[1] - slat, best[1] + slat, na)
        hds = np.geomspace(max(3.0, best[2] - shd), best[2] + shd, nh)
        for lon in lons:
            for lat in lats:
                for hd in hds:
                    s = score(lon, lat, hd)
                    n_eval += 1
                    if s > best_s:
                        best_s = s
                        best = (float(lon), float(lat), float(hd))
    cam = Cam(*best)
    from .basemap_style import crop_land_mask
    our = crop_land_mask(cam, scale=0.5, res=res, simplify_deg=simplify_deg)
    land_h = _resize_mask(ref_land, our.shape[1], our.shape[0])
    clear_h = _resize_mask(clear if clear.shape == land.shape else ~ref_cloud,
                           our.shape[1], our.shape[0])
    e_iou = edge_iou(land_h & clear_h, our & clear_h, scale=0.5)
    l_iou = land_iou(land_h & clear_h, our & clear_h)
    return dict(cam=[round(best[0], 3), round(best[1], 3), round(best[2], 3)],
                land_iou=round(l_iou, 4),
                edge_iou=round(e_iou, 4),
                evals=n_eval,
                search_score=round(best_s, 4),
                basemap_res=res,
                simplify_deg=simplify_deg)


def register_pair(mod, tkey, ref_im, seed_info):
    measured, cls = measure_ref(ref_im, mod=mod, tkey=tkey)
    from .basemap_style import crop_land_mask, measure_coast, pick_generalization
    locked = (LOCKED_CAM.get(mod) or {}).get(tkey)
    seed_cam = list(locked or seed_info['cam'])
    # pick NE generalisation at the seed camera (fast; search uses the winner)
    clear = ~cls['cloud']
    try:
        picked = pick_generalization(cls['land'], clear, Cam(*seed_cam), edge_iou)
    except Exception as ex:
        print(f'  pick_generalization failed: {ex}', flush=True)
        picked = {'res': '50m', 'simplify_deg': 0.0, 'edge_iou': None, 'tried': []}
    res = picked.get('res') or '50m'
    simp = float(picked.get('simplify_deg') or 0.0)
    if locked:
        cam = Cam(*locked)
        our = crop_land_mask(cam, scale=0.5, res=res, simplify_deg=simp)
        land_h = _resize_mask(cls['land'], our.shape[1], our.shape[0])
        cloud_h = _resize_mask(cls['cloud'], our.shape[1], our.shape[0])
        clr = ~cloud_h
        searched = dict(cam=[float(locked[0]), float(locked[1]), float(locked[2])],
                        land_iou=round(land_iou(land_h & clr, our & clr), 4),
                        edge_iou=round(edge_iou(land_h & clr, our & clr, scale=0.5), 4),
                        evals=0, locked=True,
                        basemap_res=res, simplify_deg=simp,
                        gen_tried=picked.get('tried'))
    else:
        searched = search_camera(cls['land'], cls['cloud'], seed_info['cam'],
                                 dlon=seed_info.get('dlon', 30),
                                 dlat=seed_info.get('dlat', 22),
                                 dhd=seed_info.get('dhd', 80),
                                 res=res, simplify_deg=simp)
        searched['gen_tried'] = picked.get('tried')
    rec = dict(measured)
    rec.update(searched)
    rec['clouds'] = bool(seed_info.get('clouds'))
    rec['t'] = tkey
    rec['module'] = mod
    rec.pop('texture', None)  # never ship or composite a ref photo plate
    try:
        coast_rgb, coast_w = measure_coast(ref_im, cls['land'])
        rec['coast_rgb'] = list(coast_rgb)
        rec['coast_w'] = int(coast_w)
    except Exception:
        rec.setdefault('coast_rgb', [112, 108, 82])
        rec.setdefault('coast_w', 2)
    return rec, cls


def register_all(pairs_by_mod, loader):
    """pairs_by_mod: {mod: [(t, ref_name), ...]}; loader(ref_name) -> RGB image."""
    data = load_register()
    for mod, pairs in pairs_by_mod.items():
        data.setdefault(mod, {})
        for t, refn in pairs:
            tkey = f'{float(t):.1f}'
            seed = (SEEDS.get(mod) or {}).get(tkey) or dict(cam=(0, 0, 200), dlon=40, dlat=30, dhd=120)
            ref = loader(refn)
            if ref is None:
                print(f'skip {mod} t={tkey}: missing {refn}', flush=True)
                continue
            print(f'register {mod} t={tkey} seed={seed["cam"]} ...', flush=True)
            rec, _ = register_pair(mod, tkey, ref, seed)
            rec['ref'] = refn
            data[mod][tkey] = rec
            print(f'  cam={rec["cam"]} landIoU={rec["land_iou"]} edgeIoU={rec["edge_iou"]} '
                  f'fog={rec["fog_frac"]:.3f} win={rec["window"]} cap={rec.get("caption")}',
                  flush=True)
    save_register(data)
    return data


def ne_structural_floor(ref_land, clear, cam, rec=None):
    """Chamfer of the style-smoothed NE land mask vs the classified ref."""
    rec = rec or {}
    from .basemap_style import crop_land_mask, smooth_land_mask
    res = rec.get('basemap_res') or '50m'
    simp = float(rec.get('simplify_deg') or 0.0)
    our = crop_land_mask(cam, scale=1.0, res=res, simplify_deg=simp)
    if our.shape != ref_land.shape:
        our = _resize_mask(our, ref_land.shape[1], ref_land.shape[0])
    method = rec.get('coast_smooth_method') or 'offset'
    d = rec.get('coast_smooth_px')
    our = smooth_land_mask(our, method=method, d=float(d if d is not None else 0.0))
    return coast_chamfer(ref_land, our, clear)


def extra_metrics(copy_im, ref_im, cam=None, rec=None):
    """Coastline edge-IoU, caption IoU, cloud coverage, cloud-crop SSIM."""
    from skimage.metrics import structural_similarity as ssim
    rcls = classify(ref_im)
    ccls = classify(copy_im)
    out = {
        'caption_iou': bbox_iou(rcls['cap_box'], ccls['cap_box']),
        'caption_ref': rcls['cap_box'],
        'caption_copy': ccls['cap_box'],
    }
    cloudy = bool(rec and rec.get('clouds'))
    if cloudy:
        out['fog_frac_ref'] = float(rcls['cloud'].mean())
        out['fog_frac_copy'] = float(ccls['cloud'].mean())
        scale = dominant_puff_scale(ref_im, rcls['cloud'])
        if scale is not None:
            out['puff_scale_px'] = scale
            cr = cloud_band_contrast(ref_im, rcls['cloud'], scale)
            cc = cloud_band_contrast(copy_im, ccls['cloud'], scale)
            if cr is not None:
                out['cloud_contrast_ref'] = cr
            if cc is not None:
                out['cloud_contrast_copy'] = cc
            sr = cloud_band_energy(ref_im, rcls['cloud'], scale)
            sc = cloud_band_energy(copy_im, ccls['cloud'], scale)
            if sr is not None:
                out['cloud_spec_ref'] = sr
            if sc is not None:
                out['cloud_spec_copy'] = sc
        ok, min_turn, min_int = hole_tangent_metrics(ccls['cloud'])
        if ok is not None:
            out['hole_turn_ok'] = bool(ok)
            out['hole_min_turn_deg'] = min_turn
            out['hole_min_interior_deg'] = min_int
        r_ramp = hole_edge_ramp_width(ref_im, rcls['cloud'])
        c_ramp = hole_edge_ramp_width(copy_im, ccls['cloud'])
        if r_ramp is not None:
            out['hole_ramp_ref'] = r_ramp
        if c_ramp is not None:
            out['hole_ramp_copy'] = c_ramp
        min_r, r_ok = hole_min_curvature_radius(ccls['cloud'])
        if min_r is not None:
            out['hole_min_radius_px'] = min_r
            out['hole_min_radius_ok'] = bool(r_ok)
        a_ok, a_p999, a_mean, a_iso = alpha_smoothness_metrics(cloud_mask=ccls['cloud'])
        if a_ok is not None:
            out['alpha_smooth_ok'] = bool(a_ok)
            out['alpha_grad_p999'] = a_p999
            out['alpha_grad_ramp_mean'] = a_mean
            out['alpha_isoline_ok'] = bool(a_iso)
        hc = cloud_hist_corr(copy_im, ref_im, ccls['cloud'], rcls['cloud'])
        if hc is not None:
            out['cloud_hist_corr'] = hc
        dref = cloud_darkest_p2_lstar(ref_im, rcls['cloud'])
        dcpy = cloud_darkest_p2_lstar(copy_im, ccls['cloud'])
        if dref is not None:
            out['cloud_dark_p2_ref'] = dref
        if dcpy is not None:
            out['cloud_dark_p2_copy'] = dcpy
        gr = cloud_grad_p99(ref_im, rcls['cloud'])
        gc = cloud_grad_p99(copy_im, ccls['cloud'])
        if gr is not None:
            out['cloud_grad_p99_ref'] = gr
        if gc is not None:
            out['cloud_grad_p99_copy'] = gc
    clear = ~rcls['cloud'] if float(rcls['cloud'].mean()) >= 0.12 else np.ones_like(rcls['land'])
    # Prefer visible (classified) coasts in the clear region — this is what
    # the overlay shows. Fall back to NE vector land vs ref if copy land is empty.
    vis_iou = edge_iou(rcls['land'] & clear, ccls['land'] & clear)
    vis_land = land_iou(rcls['land'] & clear, ccls['land'] & clear)
    ch = coast_chamfer(rcls['land'], ccls['land'], clear, scale=1.0)
    if ch:
        out.update(ch)
    if cam is not None:
        try:
            from .street_stack import maybe_street_crop, STREET_HD_MAX
            from .core import Cam
            hd = float(getattr(cam, 'hd', 99) if not isinstance(cam, (list, tuple)) else cam[2])
            if hd <= STREET_HD_MAX:
                plate = maybe_street_crop(cam if isinstance(cam, Cam) else Cam(*cam[:3]))
                if plate is not None:
                    from .copy_metric import compare as _cmp
                    out['street_floor_ssim'] = float(_cmp(plate, ref_im)['ssim'])
        except Exception:
            pass
    if cam is not None:
        try:
            floor = ne_structural_floor(rcls['land'], clear, cam, rec)
            if floor:
                out['ne_floor_p90'] = float(floor['coast_chamfer_p90'])
                out['ne_floor_med'] = float(floor['coast_chamfer_med'])
                out['p90_limit'] = p90_pass_limit(out)
                out['med_limit'] = med_pass_limit(out)
        except Exception:
            pass
    if cam is not None:
        from .basemap_style import crop_land_mask
        res = (rec or {}).get('basemap_res') or '50m'
        simp = float((rec or {}).get('simplify_deg') or 0.0)
        try:
            our = crop_land_mask(cam, scale=0.5, res=res, simplify_deg=simp)
            land_h = _resize_mask(rcls['land'], our.shape[1], our.shape[0])
            clear_h = _resize_mask(clear, our.shape[1], our.shape[0])
            vec_iou = edge_iou(land_h & clear_h, our & clear_h, scale=0.5)
            vec_land = land_iou(land_h & clear_h, our & clear_h)
        except Exception:
            vec_iou, vec_land = vis_iou, vis_land
        # Report the visible-coast IoU (gate target). Keep vector as debug.
        out['edge_iou'] = vis_iou
        out['land_iou'] = vis_land
        out['edge_iou_vec'] = vec_iou
        out['land_iou_vec'] = vec_land
    else:
        out['edge_iou'] = vis_iou
        out['land_iou'] = vis_land
    crop = None
    if cloudy and rec and rec.get('crop'):
        crop = rec['crop']
    elif cloudy:
        crop = list(pick_cloud_crop(rcls['cloud']))
    if crop:
        x0, y0, x1, y1 = [int(v) for v in crop]
        r_c = np.asarray(ref_im.convert('RGB'))[y0:y1, x0:x1]
        c_c = np.asarray(copy_im.convert('RGB'))[y0:y1, x0:x1]
        if r_c.size and c_c.size and r_c.shape == c_c.shape:
            ry = (r_c[:, :, 0] * 0.299 + r_c[:, :, 1] * 0.587 + r_c[:, :, 2] * 0.114).astype(np.float64)
            cy = (c_c[:, :, 0] * 0.299 + c_c[:, :, 1] * 0.587 + c_c[:, :, 2] * 0.114).astype(np.float64)
            out['cloud_ssim'] = float(ssim(ry, cy, data_range=255.0, win_size=7))
            out['cloud_crop'] = crop
            out['cloud_crop_ref'] = Image.fromarray(r_c)
            out['cloud_crop_copy'] = Image.fromarray(c_c)
    return out


CAM_EXTRA_KEYS = ('rot', 'tilt', 'fov', 'azi', 'alt', 'cx', 'cy',
                  'north_clip_lat', 'kx', 'ky')


def cam_from_record(rec):
    """Build a Cam from a register row, including optional tilt/fov/clip."""
    if not rec or not rec.get('cam'):
        return None
    raw = rec['cam']
    if isinstance(raw, dict):
        return Cam(**raw)
    kw = {k: rec[k] for k in CAM_EXTRA_KEYS if rec.get(k) is not None}
    return Cam(*raw, **kw)


def render_overlays(data=None, modules=None):
    """Render each copy demo at registered cameras and write overlay + cloud crop."""
    os.environ['GGT_STYLE'] = 'copy'
    from .copy_demos import PLANS, reset_reg
    reset_reg()
    from .demo_render import VS_PAIRS, _load_ref_frame, render_still
    from .core import build_mercator, CROP_MODE, module_crop_mode
    data = data or load_register()
    merc = build_mercator()
    report = {}
    mods = modules or list(VS_PAIRS)
    proof = QA / 'harvest_proof'
    proof.mkdir(parents=True, exist_ok=True)
    for mod in mods:
        if mod not in PLANS:
            continue
        style_tok = CROP_MODE.set(module_crop_mode(mod))
        try:
            keys, holds, el = PLANS[mod]()
            pairs = []
            cloud_pairs = []
            offset_pairs = []
            rows = []
            for t, refn in VS_PAIRS[mod]:
                tkey = f'{float(t):.1f}'
                rec = (data.get(mod) or {}).get(tkey) or {}
                ref = _load_ref_frame(refn)
                cam = cam_from_record(rec)
                copy_im, used = render_still(keys, holds, el, float(t), merc=merc, cam=cam)
                copy_im.save(proof / f'{mod}_copy_t{tkey}.jpg', quality=92)
                met = compare(copy_im, ref)
                extra = extra_metrics(copy_im, ref, cam=used if isinstance(used, Cam) else cam, rec=rec)
                crop_ref = extra.pop('cloud_crop_ref', None)
                crop_copy = extra.pop('cloud_crop_copy', None)
                met.update({k: extra[k] for k in extra if k != 'cloud_crop'})
                # don't store huge caption dicts in the sheet label path
                met.pop('caption_ref', None)
                met.pop('caption_copy', None)
                met['pass'] = gate(met)
                lab = f't={tkey}  {refn}'
                pairs.append((lab, ref, copy_im, met))
                if crop_ref is not None and crop_copy is not None:
                    cloud_pairs.append((lab, crop_ref, crop_copy, met))
                try:
                    rcls_o = classify(ref)
                    ccls_o = classify(copy_im)
                    clear_o = ~rcls_o['cloud'] if float(rcls_o['cloud'].mean()) >= 0.12 else np.ones_like(rcls_o['land'])
                    info = {k: met[k] for k in ('coast_chamfer', 'coast_chamfer_worst', 'chamfer_worst_xy')
                            if k in met}
                    off = chamfer_offset_image(copy_im, rcls_o['land'], ccls_o['land'], clear_o, info)
                    offset_pairs.append((lab, off, met))
                except Exception:
                    pass
                row = dict(module=mod, t=float(t), ref=refn, **{k: met[k] for k in met
                           if k in ('ssim', 'mae', 'hist', 'pass', 'edge_iou', 'land_iou',
                                    'caption_iou', 'fog_frac_ref', 'fog_frac_copy', 'cloud_ssim',
                                    'cloud_contrast_ref', 'cloud_contrast_copy', 'cloud_spec_ref', 'cloud_spec_copy',
                                    'cloud_hist_corr', 'cloud_dark_p2_ref', 'cloud_dark_p2_copy',
                                    'cloud_grad_p99_ref', 'cloud_grad_p99_copy',
                                    'puff_scale_px', 'hole_turn_ok', 'hole_min_turn_deg', 'hole_min_interior_deg',
                                    'hole_ramp_ref', 'hole_ramp_copy', 'hole_min_radius_px', 'hole_min_radius_ok',
                                    'alpha_smooth_ok', 'alpha_grad_p999', 'alpha_grad_ramp_mean', 'alpha_isoline_ok',
                                    'coast_chamfer', 'coast_chamfer_med', 'coast_chamfer_p90',
                                    'coast_chamfer_worst', 'ne_floor_p90', 'ne_floor_med',
                                    'p90_limit', 'med_limit', 'street_floor_ssim')})
                if rec.get('cam'):
                    row['cam'] = rec['cam']
                    for extra_k in ('tilt', 'fov', 'azi', 'north_clip_lat'):
                        if rec.get(extra_k) is not None:
                            row[extra_k] = rec[extra_k]
                rows.append(row)
                print(f'{mod} t={tkey} SSIM={met["ssim"]:.3f} MAE={met["mae"]:.3f} '
                      f'med={met.get("coast_chamfer_med")} '
                      f'p90={met.get("coast_chamfer_p90")} '
                      f'edgeIoU={met.get("edge_iou")} capIoU={met.get("caption_iou")} '
                      f'fog={met.get("fog_frac_ref")}/{met.get("fog_frac_copy")} '
                      f'cloudSSIM={met.get("cloud_ssim")} '
                      f'cCon={met.get("cloud_contrast_ref")}/{met.get("cloud_contrast_copy")} '
                      f'spec={met.get("cloud_spec_ref")}/{met.get("cloud_spec_copy")} '
                      f'hist={met.get("cloud_hist_corr")} '
                      f'darkP2={met.get("cloud_dark_p2_ref")}/{met.get("cloud_dark_p2_copy")} '
                      f'gradP99={met.get("cloud_grad_p99_ref")}/{met.get("cloud_grad_p99_copy")} '
                      f'scale={met.get("puff_scale_px")} '
                      f'turn={met.get("hole_turn_ok")}/{met.get("hole_min_turn_deg")}/{met.get("hole_min_interior_deg")} '
                      f'ramp={met.get("hole_ramp_ref")}/{met.get("hole_ramp_copy")} '
                      f'Rmin={met.get("hole_min_radius_px")}/{met.get("hole_min_radius_ok")} '
                      f'aSm={met.get("alpha_smooth_ok")}/{met.get("alpha_grad_p999")}/{met.get("alpha_grad_ramp_mean")}/{met.get("alpha_isoline_ok")} '
                      f'floor_p90={met.get("ne_floor_p90")} lim={met.get("p90_limit")} '
                      f'floorSSIM={met.get("street_floor_ssim")} '
                      f'{"PASS" if met["pass"] else "FAIL"}', flush=True)
            overlay_sheet(pairs, QA / f'{mod}_copy_overlay.jpg',
                          title=f'{mod.upper()}  ·  copy overlay')
            if cloud_pairs:
                cloud_crop_sheet(cloud_pairs, QA / f'{mod}_cloud_crop.jpg',
                                 title=f'{mod.upper()}  ·  cloud crop')
            if offset_pairs:
                _write_chamfer_sheet(offset_pairs, QA / f'{mod}_chamfer_offset.jpg',
                                     title=f'{mod.upper()}  ·  coastline chamfer (yellow = worst offset)')
            report[mod] = rows
        finally:
            CROP_MODE.reset(style_tok)
    return report


def _write_chamfer_sheet(pairs, dest, title='coastline chamfer'):
    """One column per timestamp: copy frame with coasts + worst-offset ring."""
    from PIL import ImageDraw
    if not pairs:
        return None
    tw, th = 360, 640
    pad, top = 16, 72
    cols = max(1, len(pairs))
    sheet = Image.new('RGBA', (pad + cols * (tw + pad), top + th + 70), (12, 14, 18, 255))
    from .core import text_sprite, paste
    paste(sheet, text_sprite(title, 26, (255, 255, 255), stroke=4), sheet.width / 2, 28, 1, 1)
    for i, (lab, im, met) in enumerate(pairs):
        x = pad + i * (tw + pad)
        y = top
        sheet.paste(im.resize((tw, th), Image.BILINEAR).convert('RGBA'), (x, y))
        ch = met.get('coast_chamfer')
        wrost = met.get('coast_chamfer_worst')
        line = lab
        if ch is not None:
            line += f"  mean {ch:.1f}px"
        if wrost is not None:
            line += f"  worst {wrost:.0f}px"
        paste(sheet, text_sprite(line, 16, (255, 255, 255), stroke=3),
              x + tw / 2, y + th + 22, 1, 1)
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert('RGB').save(dest, quality=92)
    return dest


def write_metric_files(report):
    import datetime
    dest_json = QA / 'COPY_METRIC.json'
    dest_md = QA / 'COPY_METRIC.md'
    payload = dict(gate=dict(ssim=SSIM_PASS, mae=MAE_PASS,
                             coast_chamfer_med_px=CHAMFER_MED_PASS_PX,
                             coast_chamfer_p90_px=CHAMFER_P90_PASS_PX,
                             coast_chamfer_p90_floor_slack_px=CHAMFER_P90_FLOOR_SLACK_PX,
                             coast_chamfer_p90_rule='max(24, NE-structural-floor p90 + 6)',
                             coast_chamfer_mean_reported=True,
                             coast_chamfer_px=CHAMFER_PASS_PX,
                             coast_chamfer_frac=CHAMFER_PASS_FRAC,
                             caption_iou=0.80, coverage_tol=0.05,
                             cloud_contrast_tol=CLOUD_CONTRAST_TOL,
                             cloud_spec_tol=CLOUD_SPEC_TOL,
                             cloud_hist_corr=CLOUD_HIST_CORR_PASS,
                             cloud_dark_p2_slack_L=CLOUD_DARK_P2_SLACK_L,
                             cloud_grad_p99_mult=CLOUD_GRAD_P99_MULT),
                   modules=report)
    dest_json.write_text(json.dumps(payload, indent=2, default=str))
    lines = ['# Stage A copy metric', '',
             'Gate: SSIM ≥ 0.80 AND MAE ≤ 0.08 AND coastline **median** chamfer '
             f'≤ max({CHAMFER_MED_PASS_PX:.2f} px, NE-structural-floor median) '
             f'AND p90 ≤ max({CHAMFER_P90_PASS_PX:.0f}, NE-structural-floor p90 + '
             f'{CHAMFER_P90_FLOOR_SLACK_PX:.0f}) '
             'AND caption IoU ≥ 0.80 AND (if ref clouds ≥ 20%) coverage within ±5 pp '
             'AND billow-band contrast (around the ref dominant puff scale) within ±20% of the ref '
             'AND billow-band spectrum energy (same band) within ±20% of the ref '
             'AND cloud-mask luminance histogram correlation ≥ 0.85 '
             'AND darkest 2% of the cloud region no darker than the ref darkest 2% minus 10 L* '
             'AND 99th-percentile gradient in the cloud region ≤ 1.3× the ref '
             'AND over every 12% of W of hole-contour arc length the tangent turns ≥ 8° AND no hole-contour corner is sharper than 120° interior AND hole-edge 10–90% luminance ramp along normals within ±25% of the ref AND min hole-contour radius of curvature ≥ 6% of W AND cloud alpha is C1-smooth (99.9th-percentile |∇alpha| over the frame ≤ 1.5× the mean |∇alpha| inside the ramp band, and no closed iso-line of alpha outside the ramp band). '
             'Clouds are a vendored video/photo plate (no procedural cells, Voronoi or noise). '
             'Street-level (hd ≤ 0.20°, legal S2+OSM vs an Esri-looking ref): '
             'SSIM ≥ street-floor SSIM − 0.02 instead of the absolute 0.80, and MAE is not gated. '
             'The street floor is the same camera rendered with our legal stack (Sentinel-2 cloudless + OSM). '
             'Registration still uses the coast limits. Every chrome element (dates, rings, '
             'medallions, corridor, labels) must be present with matched position/size (IoU ≥ 0.8). '
             'Legal sources stay mandatory; Esri tiles stay forbidden. By-eye review is required. '
             'The NE-structural-floor is the chamfer of the style-smoothed NE land '
             'mask vs the classified ref at the locked camera (see HARVEST_SPEC). '
             'Mean chamfer is reported but not gated (long tails from islands / leftover ink). '
             'Edge-IoU @ 6 px is reported but not a gate (see HARVEST_SPEC projection test).',
             'A bright diff is a fail. Clouds must read as puffy cumulus, not flat fog.',
             '']
    lines.append('| module | t | SSIM | MAE | med | p90 | p90 lim | floor p90 | mean | edgeIoU | capIoU | fog ref/copy | cloudSSIM | cCon ref/copy | spec ref/copy | hist | darkP2 ref/copy | gradP99 ref/copy | scale | turn | gate |')
    lines.append('|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---:|---|---:|---|---:|---|---:|---|---:|---|')
    for mod, rows in report.items():
        for r in rows:
            fog = ''
            if r.get('fog_frac_ref') is not None:
                fog = f"{100*r['fog_frac_ref']:.1f}% / {100*r.get('fog_frac_copy', 0):.1f}%"
            cs = '' if r.get('cloud_ssim') is None else f"{r['cloud_ssim']:.3f}"
            ccon = ''
            if r.get('cloud_contrast_ref') is not None:
                ccon = f"{r['cloud_contrast_ref']:.2f}/{r.get('cloud_contrast_copy', 0):.2f}"
            cspec = ''
            if r.get('cloud_spec_ref') is not None:
                cspec = f"{r['cloud_spec_ref']:.2f}/{r.get('cloud_spec_copy', 0):.2f}"
            hist = '' if r.get('cloud_hist_corr') is None else f"{r['cloud_hist_corr']:.3f}"
            darkp = ''
            if r.get('cloud_dark_p2_ref') is not None:
                darkp = f"{r['cloud_dark_p2_ref']:.1f}/{r.get('cloud_dark_p2_copy', 0):.1f}"
            gp = ''
            if r.get('cloud_grad_p99_ref') is not None:
                gp = f"{r['cloud_grad_p99_ref']:.2f}/{r.get('cloud_grad_p99_copy', 0):.2f}"
            sca = '' if r.get('puff_scale_px') is None else f"{r['puff_scale_px']:.0f}px"
            st = ''
            if r.get('hole_turn_ok') is not None:
                st = ('ok' if r['hole_turn_ok'] else 'FAIL')
                if r.get('hole_min_turn_deg') is not None:
                    st += f" {r['hole_min_turn_deg']:.1f}deg"
                if r.get('hole_min_interior_deg') is not None:
                    st += f"/{r['hole_min_interior_deg']:.0f}int"
            if r.get('hole_ramp_ref') is not None:
                st += f" ramp {r['hole_ramp_ref']:.0f}"
                if r.get('hole_ramp_copy') is not None:
                    st += f"/{r['hole_ramp_copy']:.0f}px"
            if r.get('hole_min_radius_px') is not None:
                rk = 'ok' if r.get('hole_min_radius_ok') else 'FAIL'
                st += f" R {r['hole_min_radius_px']:.0f}px {rk}"
            if r.get('alpha_smooth_ok') is not None:
                ak = 'ok' if r['alpha_smooth_ok'] else 'FAIL'
                st += f" aSm {ak}"
                if r.get('alpha_grad_p999') is not None and r.get('alpha_grad_ramp_mean') is not None:
                    st += f" {r['alpha_grad_p999']:.4f}/{r['alpha_grad_ramp_mean']:.4f}"
                if r.get('alpha_isoline_ok') is False:
                    st += " isoFAIL"
            ei = '' if r.get('edge_iou') is None else f"{r['edge_iou']:.3f}"
            ci = '' if r.get('caption_iou') is None else f"{r['caption_iou']:.3f}"
            med = '' if r.get('coast_chamfer_med') is None else f"{r['coast_chamfer_med']:.2f}px"
            p90 = '' if r.get('coast_chamfer_p90') is None else f"{r['coast_chamfer_p90']:.2f}px"
            ch = '' if r.get('coast_chamfer') is None else f"{r['coast_chamfer']:.2f}px"
            flo = '' if r.get('ne_floor_p90') is None else f"{r['ne_floor_p90']:.2f}px"
            lim = '' if r.get('p90_limit') is None else f"{r['p90_limit']:.2f}px"
            flag = 'PASS' if r.get('pass') else 'FAIL'
            ssim_s = f"{r['ssim']:.3f}"
            if r.get('street_floor_ssim') is not None:
                ssim_s += f" (fl {r['street_floor_ssim']:.3f})"
            lines.append(
                f"| {mod} | {r['t']:.1f} | {ssim_s} | {r['mae']:.3f} | "
                f"{med} | {p90} | {lim} | {flo} | {ch} | {ei} | {ci} | {fog} | {cs} | {ccon} | {cspec} | {hist} | {darkp} | {gp} | {sca} | {st} | **{flag}** |")
    dest_md.write_text('\n'.join(lines) + '\n')
    return dest_json, dest_md


if __name__ == '__main__':
    os.environ['GGT_STYLE'] = 'copy'
    from .demo_render import VS_PAIRS, _load_ref_frame
    data = register_all(VS_PAIRS, _load_ref_frame)
    report = render_overlays(data)
    write_metric_files(report)
    print('done', REG_PATH)
