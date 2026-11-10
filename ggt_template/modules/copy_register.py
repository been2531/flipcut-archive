"""Stage A registration: camera, cloud window, caption vs each paired ref.

Clouds are ALWAYS our own CloudVignette (procedural billow). Ref pixels are
never extracted or composited. Match by measurement: coverage, clear oval,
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
                          MAE_PASS)

REG_PATH = ROOT / 'data' / 'copy_register.json'
QA = ROOT / 'QA'
# Coastline edge-IoU dilation on the full 1080×1920 frame. Edges that fall
# within this many pixels of each other count as overlapping.
# 6 px ≈ 0.56 % of frame width (a few-pixel coast tolerance).
EDGE_DILATE_PX = 6

# Visual clear-oval overrides (automated fit undershoots height on Brazil).
WINDOW_OVERRIDE = {
    'flow': {
        '4.0': [0.50, 0.395, 0.40, 0.225],
        '6.8': [0.50, 0.30, 0.48, 0.28],
    },
}


# Visually locked cameras (search would otherwise prefer a wrong zoom).
LOCKED_CAM = {
    'flow': {
        '4.0': [80.0, 38.0, 315.0],
        '6.8': [-100.0, 52.5, 72.0],
    },
    'network': {
        '4.0': [-42.0, 8.0, 340.0],
        '6.8': [10.0, -58.0, 280.0],
    },
    'heatmap': {
        '4.0': [136.2, 36.2, 24.0],
        '6.8': [129.863, 32.773, 7.0],
    },
    'timeline': {
        '4.0': [70.0, 55.0, 95.0],
        '6.8': [66.0, 36.0, 70.0],
    },
    'boundary': {
        '4.0': [128.0, 44.0, 32.0],
        '6.8': [128.0, 44.0, 32.0],
    },
    'label': {
        '4.0': [129.863, 32.773, 6.5],
        '6.8': [136.5, 36.5, 26.0],
    },
    'camera': {
        '4.0': [137.6, 37.4, 22.0],
        '9.2': [128.713, 32.273, 5.4],
    },
}

SEEDS = {
    'flow': {
        '4.0': dict(cam=(80.0, 38.0, 315.0), dlon=6, dlat=5, dhd=20, clouds=True),
        '6.8': dict(cam=(-100.0, 52.5, 72.0), dlon=6, dlat=5, dhd=16, clouds=True),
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
    ice = (lum > 188) & (sat < 0.16) & ~caption
    # sea: teal/cyan — G well above R and close to B
    # cloud: slate blue — B above R, but not the green-heavy teal of open ocean
    sea = (b > r + 6) & (g >= r + 18) & (g >= b - 15) & ~land & ~caption
    cloud = (b > r + 8) & ~sea & ~land & ~caption
    cloud = _majority(cloud, 3)
    land = (land | ice) & ~cloud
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
        x0, x1 = int(xs[0]), int(xs[-1])
        if (x1 - x0) < 80:
            continue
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
    out = dict(
        fog_frac=fog,
        window=window,
        window_score=wscore,
        caption=cap,
        crop=list(crop) if crop else None,
        land_frac=float(cls['land'].mean()),
        edge_dilate_px=EDGE_DILATE_PX,
    )
    out.update(cloud_structure(cls))
    return out, cls


def _resize_mask(mask, tw, th):
    im = Image.fromarray(mask.astype(np.uint8) * 255, 'L').resize((tw, th), Image.NEAREST)
    return np.asarray(im) > 127


def search_camera(ref_land, ref_cloud, seed, dlon=30, dlat=22, dhd=80, scale=0.25):
    """Coarse-to-fine lon/lat/hd search maximizing land IoU in the clear oval."""
    from .searoute import screen_ocean_mask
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
            ocean = screen_ocean_mask(cam, scale=scale)
        except Exception:
            return -1.0
        if ocean.shape != (sh, sw):
            ocean = _resize_mask(ocean, sw, sh)
        our = ~ocean
        a = land & clear
        b = our & clear
        inter = np.logical_and(a, b).sum()
        union = np.logical_or(a, b).sum()
        return float(inter / union) if union else 0.0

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
    ocean = screen_ocean_mask(cam, scale=0.5)
    our = ~ocean
    land_h = _resize_mask(ref_land, ocean.shape[1], ocean.shape[0])
    clear_h = _resize_mask(clear if clear.shape == land.shape else ~ref_cloud,
                           ocean.shape[1], ocean.shape[0])
    e_iou = edge_iou(land_h & clear_h, our & clear_h, scale=0.5)
    return dict(cam=[round(best[0], 3), round(best[1], 3), round(best[2], 3)],
                land_iou=round(best_s, 4),
                edge_iou=round(e_iou, 4),
                evals=n_eval)


def register_pair(mod, tkey, ref_im, seed_info):
    measured, cls = measure_ref(ref_im, mod=mod, tkey=tkey)
    locked = (LOCKED_CAM.get(mod) or {}).get(tkey)
    if locked:
        from .searoute import screen_ocean_mask
        cam = Cam(*locked)
        ocean = screen_ocean_mask(cam, scale=0.5)
        our = ~ocean
        land_h = _resize_mask(cls['land'], ocean.shape[1], ocean.shape[0])
        cloud_h = _resize_mask(cls['cloud'], ocean.shape[1], ocean.shape[0])
        clear = ~cloud_h
        searched = dict(cam=[float(locked[0]), float(locked[1]), float(locked[2])],
                        land_iou=round(land_iou(land_h & clear, our & clear), 4),
                        edge_iou=round(edge_iou(land_h & clear, our & clear, scale=0.5), 4),
                        evals=0, locked=True)
    else:
        searched = search_camera(cls['land'], cls['cloud'], seed_info['cam'],
                                 dlon=seed_info.get('dlon', 30),
                                 dlat=seed_info.get('dlat', 22),
                                 dhd=seed_info.get('dhd', 80))
    rec = dict(measured)
    rec.update(searched)
    rec['clouds'] = bool(seed_info.get('clouds'))
    rec['t'] = tkey
    rec['module'] = mod
    rec.pop('texture', None)  # never ship or composite a ref photo plate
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
    if cam is not None:
        from .searoute import screen_ocean_mask
        ocean = screen_ocean_mask(cam, scale=0.5)
        our = ~ocean
        land_h = _resize_mask(rcls['land'], ocean.shape[1], ocean.shape[0])
        cloud_h = _resize_mask(rcls['cloud'], ocean.shape[1], ocean.shape[0])
        clear = ~cloud_h if float(cloud_h.mean()) >= 0.12 else np.ones_like(land_h)
        out['edge_iou'] = edge_iou(land_h & clear, our & clear, scale=0.5)
        out['land_iou'] = land_iou(land_h & clear, our & clear)
    else:
        clear = ~rcls['cloud'] if float(rcls['cloud'].mean()) >= 0.12 else np.ones_like(rcls['land'])
        out['edge_iou'] = edge_iou(rcls['land'] & clear, ccls['land'] & clear)
        out['land_iou'] = land_iou(rcls['land'] & clear, ccls['land'] & clear)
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


def render_overlays(data=None, modules=None):
    """Render each copy demo at registered cameras and write overlay + cloud crop."""
    os.environ['GGT_STYLE'] = 'copy'
    from .copy_demos import PLANS, reset_reg
    reset_reg()
    from .demo_render import VS_PAIRS, _load_ref_frame, render_still
    from .core import build_mercator
    data = data or load_register()
    merc = build_mercator()
    report = {}
    mods = modules or list(VS_PAIRS)
    proof = QA / 'harvest_proof'
    proof.mkdir(parents=True, exist_ok=True)
    for mod in mods:
        if mod not in PLANS:
            continue
        keys, holds, el = PLANS[mod]()
        pairs = []
        cloud_pairs = []
        rows = []
        for t, refn in VS_PAIRS[mod]:
            tkey = f'{float(t):.1f}'
            rec = (data.get(mod) or {}).get(tkey) or {}
            ref = _load_ref_frame(refn)
            cam = None
            if rec.get('cam'):
                cam = Cam(*rec['cam'])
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
            row = dict(module=mod, t=float(t), ref=refn, **{k: met[k] for k in met
                       if k in ('ssim', 'mae', 'hist', 'pass', 'edge_iou', 'land_iou',
                                'caption_iou', 'fog_frac_ref', 'fog_frac_copy', 'cloud_ssim')})
            if rec.get('cam'):
                row['cam'] = rec['cam']
            rows.append(row)
            print(f'{mod} t={tkey} SSIM={met["ssim"]:.3f} MAE={met["mae"]:.3f} '
                  f'edgeIoU={met.get("edge_iou")} capIoU={met.get("caption_iou")} '
                  f'fog={met.get("fog_frac_ref")}/{met.get("fog_frac_copy")} '
                  f'cloudSSIM={met.get("cloud_ssim")}  '
                  f'{"PASS" if met["pass"] else "FAIL"}', flush=True)
        overlay_sheet(pairs, QA / f'{mod}_copy_overlay.jpg',
                      title=f'{mod.upper()}  ·  copy overlay')
        if cloud_pairs:
            cloud_crop_sheet(cloud_pairs, QA / f'{mod}_cloud_crop.jpg',
                             title=f'{mod.upper()}  ·  cloud crop')
        report[mod] = rows
    return report


def write_metric_files(report):
    import datetime
    dest_json = QA / 'COPY_METRIC.json'
    dest_md = QA / 'COPY_METRIC.md'
    payload = dict(gate=dict(ssim=SSIM_PASS, mae=MAE_PASS, edge_iou=0.70,
                             caption_iou=0.80, coverage_tol=0.05),
                   modules=report)
    dest_json.write_text(json.dumps(payload, indent=2, default=str))
    lines = ['# Stage A copy metric', '',
             'Gate: SSIM ≥ 0.80 AND MAE ≤ 0.08 AND coastline edge-IoU ≥ 0.70 '
             'AND caption IoU ≥ 0.80 AND (if ref clouds ≥ 20%) coverage within ±5 pp.',
             'A bright diff is a fail. Clouds must read as puffy cumulus, not flat fog.',
             '']
    lines.append('| module | t | SSIM | MAE | edgeIoU | capIoU | fog ref/copy | cloudSSIM | gate |')
    lines.append('|---|---:|---:|---:|---:|---:|---|---:|---|')
    for mod, rows in report.items():
        for r in rows:
            fog = ''
            if r.get('fog_frac_ref') is not None:
                fog = f"{100*r['fog_frac_ref']:.1f}% / {100*r.get('fog_frac_copy', 0):.1f}%"
            cs = '' if r.get('cloud_ssim') is None else f"{r['cloud_ssim']:.3f}"
            ei = '' if r.get('edge_iou') is None else f"{r['edge_iou']:.3f}"
            ci = '' if r.get('caption_iou') is None else f"{r['caption_iou']:.3f}"
            flag = 'PASS' if r.get('pass') else 'FAIL'
            lines.append(
                f"| {mod} | {r['t']:.1f} | {r['ssim']:.3f} | {r['mae']:.3f} | "
                f"{ei} | {ci} | {fog} | {cs} | **{flag}** |")
    dest_md.write_text('\n'.join(lines) + '\n')
    return dest_json, dest_md


if __name__ == '__main__':
    os.environ['GGT_STYLE'] = 'copy'
    from .demo_render import VS_PAIRS, _load_ref_frame
    data = register_all(VS_PAIRS, _load_ref_frame)
    report = render_overlays(data)
    write_metric_files(report)
    print('done', REG_PATH)
