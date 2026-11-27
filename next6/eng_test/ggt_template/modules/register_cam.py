"""Solve Flow cameras by registering the ref land mask into our NE2 mercator world.

Similarity (scale + translation, rotation ~ 0) first; then ECC MOTION_AFFINE.
A global affine is allowed. A non-rigid warp is not.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

from .core import W, H, MERC_W, Cam, wx, wy, lat_of, ppd_lat, crop_basemap
from .copy_register import (
    classify, coast_chamfer, edge_iou, land_iou, QA,
)

WORLD_W = 8192
CACHE = Path('/tmp/ggt_basemap')
CACHE.mkdir(parents=True, exist_ok=True)


def ne2_world(size=WORLD_W, variant='nodr'):
    from .basemap_style import ne2_path
    from .core import build_mercator
    src = ne2_path(variant)
    cache = CACHE / f'merc_{src.stem}_{int(size)}.jpg'
    print(f'NE2 mercator {size} from {src} -> {cache}', flush=True)
    return build_mercator(src=str(src), cache=str(cache), size=int(size))


def ne2_land_mask(merc):
    """Land = not NE2 ocean. Ice/glacier counts as land (refs paint it beige)."""
    arr = np.asarray(merc)
    r = arr[:, :, 0].astype(np.int16)
    g = arr[:, :, 1].astype(np.int16)
    b = arr[:, :, 2].astype(np.int16)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    ocean = ((b > r + 10) & (g > r + 2)) | ((lum < 78) & (b + 8 >= r))
    land = ~ocean
    im = Image.fromarray(land.astype(np.uint8) * 255, 'L')
    im = im.filter(ImageFilter.MedianFilter(size=3))
    return np.asarray(im) > 127


def ref_land_clear(ref_rgb):
    """Tan-vs-teal land inside the ref's clear (non-cloud) map area."""
    cls = classify(ref_rgb)
    caption = cls['caption']
    # Confident map pixels: classified land or sea, not caption, not cloud.
    clear = (cls['land'] | cls['sea']) & ~caption & ~cls['cloud']
    land = cls['land'] & clear
    # Broader clear for scoring (includes mixed rim near clouds, still no caption)
    score_clear = ~cls['cloud'] & ~caption
    if float(clear.mean()) < 0.04:
        clear = score_clear
        land = cls['land'] & clear
    return land, clear, score_clear, cls


def _down(mask, f):
    if f <= 1:
        return mask.astype(np.uint8)
    h, w = mask.shape
    im = Image.fromarray(mask.astype(np.uint8) * 255, 'L')
    small = im.resize((max(1, w // f), max(1, h // f)), Image.BILINEAR)
    return (np.asarray(small) > 127).astype(np.uint8)


def warp_world_to_frame(world, M, order=0):
    """Sample `world` at ref-pixel locations via 2x3 matrix M (ref -> world)."""
    from scipy.ndimage import map_coordinates
    xs = np.arange(W, dtype=np.float64)
    ys = np.arange(H, dtype=np.float64)
    XX, YY = np.meshgrid(xs, ys)
    X = M[0, 0] * XX + M[0, 1] * YY + M[0, 2]
    Y = M[1, 0] * XX + M[1, 1] * YY + M[1, 2]
    samp = map_coordinates(world.astype(np.float32), [Y, X], order=order,
                           mode='constant', cval=0.0)
    return samp > 0.5


def similarity_M(s, tx, ty):
    return np.array([[s, 0.0, tx], [0.0, s, ty]], dtype=np.float64)


def cam_from_M(M, world_w=WORLD_W):
    """Convert a ref->world 2x3 matrix into centre lon/lat + zoom (+ stretch)."""
    cx, cy = W / 2.0, H / 2.0
    Xc = float(M[0, 0] * cx + M[0, 1] * cy + M[0, 2])
    Yc = float(M[1, 0] * cx + M[1, 1] * cy + M[1, 2])
    lon = Xc / float(world_w) * 360.0 - 180.0
    # clip Y to valid mercator before unproject
    Yc_c = min(max(Yc, 1.0), world_w - 1.0)
    lat = lat_of(Yc_c, wp=world_w)
    sx = math.hypot(float(M[0, 0]), float(M[1, 0]))
    sy = math.hypot(float(M[0, 1]), float(M[1, 1]))
    rot = math.degrees(math.atan2(float(M[1, 0]), float(M[0, 0])))
    k_world = sx
    k_4096 = k_world * (float(MERC_W) / float(world_w))
    hd = k_4096 * H / max(ppd_lat(lat, wp=MERC_W), 1e-6)
    ky_ratio = (sy / sx) if sx > 1e-9 else 1.0
    # shear-ish leftover: off-diagonal relative to scales
    shear = abs(float(M[0, 1])) / max(sy, 1e-9)
    return dict(
        lon=float(lon), lat=float(lat), hd=float(hd), rot=float(rot),
        sx=float(sx), sy=float(sy), ky_ratio=float(ky_ratio),
        shear=float(shear), Xc=Xc, Yc=Yc,
        M=[[float(M[0, 0]), float(M[0, 1]), float(M[0, 2])],
           [float(M[1, 0]), float(M[1, 1]), float(M[1, 2])]],
    )


def score_M(world, ref_land, clear, M):
    our = warp_world_to_frame(world, M, order=0)
    valid = clear
    iou = land_iou(ref_land & valid, our & valid)
    eio = edge_iou(ref_land & valid, our & valid, scale=1.0)
    ch = coast_chamfer(ref_land, our, valid, scale=1.0)
    cham = None if ch is None else float(ch['coast_chamfer'])
    return dict(land_iou=iou, edge_iou=eio, chamfer=cham, chamfer_info=ch, our=our)


def _match_at_scale(world_u8, ref_u8, clear_u8, s, f):
    """matchTemplate + phase-corr candidates of ref into world at scale s.

    s maps full-res ref pixels -> world pixels. f is the downsample factor
    both images are processed at.
    """
    ws = max(16, int(round(world_u8.shape[0] / (s * f))))
    world_s = np.asarray(
        Image.fromarray(world_u8 * 255, 'L').resize((ws, ws), Image.BILINEAR)
    )
    world_s = (world_s > 127).astype(np.uint8)
    ref_L = _down(ref_u8, f)
    clr_L = _down(clear_u8, f)
    hL, wL = ref_L.shape
    pad = max(hL, wL)
    canvas = np.zeros((ws + 2 * pad, ws + 2 * pad), np.uint8)
    canvas[pad:pad + ws, pad:pad + ws] = world_s
    templ = ref_L.astype(np.float32)
    image = canvas.astype(np.float32)
    mask = (clr_L * 255).astype(np.uint8)
    # Zero cloud pixels in the template so they don't contribute.
    templ_m = templ * (clr_L.astype(np.float32))
    candidates = []
    try:
        res = cv2.matchTemplate(image, templ_m, cv2.TM_CCORR_NORMED)
        # top-3 peaks, with suppression
        work = res.copy()
        for _ in range(3):
            _mn, mx, _mnloc, mxloc = cv2.minMaxLoc(work)
            ox_c, oy_c = int(mxloc[0]), int(mxloc[1])
            ox, oy = ox_c - pad, oy_c - pad
            candidates.append((float(mx), ox, oy, 'ccorr'))
            y0, y1 = max(0, oy_c - 8), min(work.shape[0], oy_c + 9)
            x0, x1 = max(0, ox_c - 8), min(work.shape[1], ox_c + 9)
            work[y0:y1, x0:x1] = -1.0
    except cv2.error:
        pass
    # phase correlation on same-size pads
    try:
        rh, rw = ref_L.shape
        side_h = max(canvas.shape[0], rh)
        side_w = max(canvas.shape[1], rw)
        a = np.zeros((side_h, side_w), np.float32)
        b = np.zeros((side_h, side_w), np.float32)
        a[:canvas.shape[0], :canvas.shape[1]] = canvas.astype(np.float32)
        # place ref at origin; shift from phaseCorrelate(a, b) is how much
        # to translate b to match a? OpenCV: phaseCorrelate(src1, src2)
        # returns (dx, dy) such that src2 translated by (dx,dy) aligns with src1.
        b[:rh, :rw] = templ_m
        (dx, dy), resp = cv2.phaseCorrelate(b, a)
        ox = int(round(dx)) - pad
        oy = int(round(dy)) - pad
        candidates.append((float(resp), ox, oy, 'phase'))
    except cv2.error:
        pass
    # score each candidate with IoU at this level (cheap)
    scored = []
    for corr, ox, oy, kind in candidates:
        # extract window from canvas at (oy+pad, ox+pad)
        y0 = oy + pad
        x0 = ox + pad
        if y0 + hL <= 0 or x0 + wL <= 0 or y0 >= canvas.shape[0] or x0 >= canvas.shape[1]:
            continue
        win = np.zeros((hL, wL), np.uint8)
        sy0, sx0 = max(0, y0), max(0, x0)
        sy1, sx1 = min(canvas.shape[0], y0 + hL), min(canvas.shape[1], x0 + wL)
        wy0, wx0 = sy0 - y0, sx0 - x0
        win[wy0:wy0 + (sy1 - sy0), wx0:wx0 + (sx1 - sx0)] = canvas[sy0:sy1, sx0:sx1]
        valid = clr_L.astype(bool)
        inter = int(((win > 0) & (ref_L > 0) & valid).sum())
        union = int((((win > 0) | (ref_L > 0)) & valid).sum())
        iou = inter / union if union else 0.0
        # Coast-aware score: bulk land IoU prefers a zoomed-in interior match
        # (t30 pinned to the scale floor). Dilated edge IoU fixes the scale.
        def _edge(m):
            im = Image.fromarray(m.astype(np.uint8) * 255, 'L')
            dil = np.asarray(im.filter(ImageFilter.MaxFilter(3))) > 127
            ero = np.asarray(im.filter(ImageFilter.MinFilter(3))) > 127
            return dil & ~ero
        ea = _edge((ref_L > 0) & valid)
        eb = _edge((win > 0) & valid)
        eu = int((ea | eb).sum())
        e_iou = (int((ea & eb).sum()) / eu) if eu else 0.0
        score = 0.35 * iou + 0.65 * e_iou
        scored.append(dict(corr=corr, ox=ox, oy=oy, kind=kind, iou=iou,
                           e_iou=e_iou, score=score, s=s, f=f))
    return scored


def search_similarity(world, ref_land, clear, s_lo=0.95, s_hi=9.0):
    """Coarse-to-fine scale + translation search. Returns best (s, tx, ty)."""
    world_u8 = world.astype(np.uint8)
    ref_u8 = ref_land.astype(np.uint8)
    clear_u8 = clear.astype(np.uint8)
    best = None
    def _rk(c):
        return c.get('score', c['iou'])

    def _bucket_seeds(pool, n_bands=8, n_keep=10, sep=0.08):
        bands = list(np.geomspace(s_lo, s_hi, n_bands + 1))
        picked = []
        for lo, hi in zip(bands[:-1], bands[1:]):
            group = [c for c in pool if lo <= c['s'] < hi * 1.001]
            if group:
                picked.append(max(group, key=_rk))
        ranked = sorted(pool, key=_rk, reverse=True)
        seeds = []
        for c in picked + ranked:
            if all(abs(math.log(c['s'] / s0)) > sep for s0 in seeds):
                seeds.append(c['s'])
            if len(seeds) >= n_keep:
                break
        return seeds or ([ranked[0]['s']] if ranked else [])

    # Level 8: wide scale sweep
    scales = list(np.geomspace(s_lo, s_hi, 48))
    cands = []
    for s in scales:
        cands.extend(_match_at_scale(world_u8, ref_u8, clear_u8, float(s), f=8))
    cands.sort(key=_rk, reverse=True)
    print(f'  coarse f=8 top5: ' + ', '.join(
        f"s={c['s']:.3f} sc={c.get('score',0):.3f} iou={c['iou']:.3f} e={c.get('e_iou',0):.3f} {c['kind']}"
        for c in cands[:5]
    ), flush=True)
    seeds = _bucket_seeds(cands)
    print(f'  scale seeds: ' + ', '.join(f'{x:.3f}' for x in seeds), flush=True)
    fine = []
    for s0 in seeds:
        lo = max(s_lo, s0 * 0.82)
        hi = min(s_hi, s0 * 1.22)
        for s in np.geomspace(lo, hi, 16):
            fine.extend(_match_at_scale(world_u8, ref_u8, clear_u8, float(s), f=4))
    fine.sort(key=_rk, reverse=True)
    print(f'  refine f=4 top5: ' + ', '.join(
        f"s={c['s']:.3f} sc={c.get('score',0):.3f} iou={c['iou']:.3f} e={c.get('e_iou',0):.3f} {c['kind']}"
        for c in fine[:5]
    ), flush=True)
    # finer around every seed (not just the global winner) so a mid-range
    # scale cannot be dropped because an interior match won the floor.
    finer = list(fine)
    seen = set()
    for s0 in _bucket_seeds(fine or cands, n_keep=8, sep=0.06):
        key = round(s0, 3)
        if key in seen:
            continue
        seen.add(key)
        lo = max(s_lo, s0 * 0.94)
        hi = min(s_hi, s0 * 1.06)
        for s in np.linspace(lo, hi, 11):
            finer.extend(_match_at_scale(world_u8, ref_u8, clear_u8, float(s), f=2))
    # Evaluate diverse full-res candidates (best per bucket + top overall)
    pool_ranked = sorted(finer, key=_rk, reverse=True)
    pool = []
    for c in pool_ranked:
        rec = (round(c['s'], 3), c['ox'], c['oy'])
        if rec in [(round(p['s'], 3), p['ox'], p['oy']) for p in pool]:
            continue
        pool.append(c)
        if len(pool) >= 28:
            break
    # guarantee each scale band is represented
    bands = list(np.geomspace(s_lo, s_hi, 9))
    for lo, hi in zip(bands[:-1], bands[1:]):
        group = [c for c in pool_ranked if lo <= c['s'] < hi * 1.001]
        if not group:
            continue
        best = max(group, key=_rk)
        rec = (round(best['s'], 3), best['ox'], best['oy'])
        if rec not in [(round(p['s'], 3), p['ox'], p['oy']) for p in pool]:
            pool.append(best)
    # unique-ish (s, ox, oy)
    uniq = []
    for c in pool:
        tx = c['ox'] * c['s'] * c['f']
        ty = c['oy'] * c['s'] * c['f']
        rec = (round(c['s'], 3), round(tx, 1), round(ty, 1))
        if rec in [(round(u['s'], 3), round(u['tx'], 1), round(u['ty'], 1)) for u in uniq]:
            continue
        uniq.append(dict(s=float(c['s']), tx=float(tx), ty=float(ty),
                         seed_iou=c['iou'], kind=c['kind']))
    print(f'  full-res scoring {len(uniq)} candidates', flush=True)
    ranked = []
    for u in uniq:
        M = similarity_M(u['s'], u['tx'], u['ty'])
        sc = score_M(world, ref_land, clear, M)
        ranked.append((sc['land_iou'], sc['chamfer'] if sc['chamfer'] is not None else 999.0,
                       u, sc, M))
    # Prefer low chamfer (single-line coasts) over bulk land IoU.
    ranked.sort(key=lambda t: (t[1] if t[1] < 80 else 80, -t[0]))
    for i, (iou, cham, u, sc, M) in enumerate(ranked[:5]):
        print(f'    #{i} s={u["s"]:.3f} tx={u["tx"]:.1f} ty={u["ty"]:.1f} '
              f'iou={iou:.3f} chamfer={cham:.2f} edge={sc["edge_iou"]:.3f} '
              f'({u["kind"]})', flush=True)
    if not ranked:
        raise RuntimeError('similarity search found no candidates')
    iou, cham, u, sc, M = ranked[0]
    return dict(s=u['s'], tx=u['tx'], ty=u['ty'], M=M, score=sc, kind=u['kind'])


def _ecc_levels(templ, image, mask, motion, init, levels=4):
    """Coarse-to-fine findTransformECC. warp maps template -> image coords."""
    warp = np.array(init, dtype=np.float32)
    last_cc = -1.0
    criteria = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 80, 1e-6)
    h, w = templ.shape
    for lvl in range(levels - 1, -1, -1):
        sc = 2 ** lvl
        tw, th = max(16, w // sc), max(16, h // sc)
        t = cv2.resize(templ, (tw, th), interpolation=cv2.INTER_AREA)
        i = cv2.resize(image, (tw, th), interpolation=cv2.INTER_AREA)
        m = None
        if mask is not None:
            m = cv2.resize(mask, (tw, th), interpolation=cv2.INTER_NEAREST)
        wmat = warp.copy()
        wmat[:, 2] = wmat[:, 2] / sc
        try:
            cc, wmat = cv2.findTransformECC(
                t, i, wmat, motion, criteria, inputMask=m, gaussFiltSize=5)
            last_cc = float(cc)
        except cv2.error as ex:
            print(f'    ECC lvl {lvl} failed: {ex}', flush=True)
            continue
        wmat[:, 2] = wmat[:, 2] * sc
        warp = wmat
    return last_cc, warp.astype(np.float64)


def ecc_refine(world, ref_land, clear, M0, motion=cv2.MOTION_AFFINE):
    """ECC that maps the ref mask into a camera-cropped world land image.

    We first crop the world with the similarity camera implied by M0 so both
    images are 1080x1920, run ECC (warp: ref -> our-crop), then compose back
    into a ref->world matrix.
    """
    cam_info = cam_from_M(M0)
    # Build our crop by sampling the world with the *current* similarity cam
    # (uniform scale). Using warp_world_to_frame(M0) is the same sampling.
    our = warp_world_to_frame(world, M0, order=0).astype(np.float32)
    ref_f = ref_land.astype(np.float32)
    # Blur a little so ECC has a gradient (binary masks are piecewise-flat).
    our_b = cv2.GaussianBlur(our, (0, 0), 2.0)
    ref_b = cv2.GaussianBlur(ref_f, (0, 0), 2.0)
    mask = (clear.astype(np.uint8) * 255)
    init = np.eye(2, 3, dtype=np.float32)
    cc, W_ref_to_our = _ecc_levels(ref_b, our_b, mask, motion, init, levels=4)
    print(f'    ECC cc={cc:.4f} W=\n{W_ref_to_our}', flush=True)
    # Compose: ref -> our-crop -> world
    # our_x = a*xr + b*yr + tx
    # world_x = M0[0,0]*our_x + M0[0,1]*our_y + M0[0,2]
    # Since M0 is similarity [[s,0,tx0],[0,s,ty0]]:
    # world_x = s * our_x + tx0
    A = M0[:, :2]          # 2x2
    t = M0[:, 2]           # 2
    B = W_ref_to_our[:, :2]
    u = W_ref_to_our[:, 2]
    M = np.zeros((2, 3), dtype=np.float64)
    M[:, :2] = A @ B
    M[:, 2] = A @ u + t
    return cc, M


def measure_matched_land(ref_rgb, ref_land, our_land, clear):
    """Mean ref RGB inside matched clear-land pixels (eroded to avoid coasts)."""
    from scipy.ndimage import binary_erosion
    arr = np.asarray(ref_rgb.convert('RGB') if hasattr(ref_rgb, 'convert') else ref_rgb)
    matched = ref_land & our_land & clear
    if matched.any():
        matched = binary_erosion(matched, iterations=4)
    if not matched.any():
        matched = ref_land & our_land & clear
    if not matched.any():
        return None, 0
    mean = arr[matched].mean(axis=0)
    return [round(float(x), 2) for x in mean], int(matched.sum())


def save_blend(path, ref_rgb, our_rgb, ref_land, our_land, clear, title):
    ref = np.asarray(ref_rgb.convert('RGB') if hasattr(ref_rgb, 'convert') else ref_rgb)
    our = np.asarray(our_rgb.convert('RGB') if hasattr(our_rgb, 'convert') else our_rgb)
    blend = (0.5 * ref.astype(np.float32) + 0.5 * our.astype(np.float32))
    # tint coasts: ref cyan, our red, overlap white
    from .copy_register import true_coasts
    ea = true_coasts(ref_land, clear)
    eb = true_coasts(our_land, clear)
    vis = blend.copy()
    vis[ea] = (80, 220, 255)
    vis[eb] = (255, 72, 72)
    vis[ea & eb] = (255, 255, 255)
    # side by side: ref | blend | our | coast overlay
    tiles = [
        Image.fromarray(ref.astype(np.uint8)),
        Image.fromarray(blend.astype(np.uint8)),
        Image.fromarray(our.astype(np.uint8)),
        Image.fromarray(vis.astype(np.uint8)),
    ]
    labels = ['ref', '50/50 blend', 'our crop', 'coasts (cyan=ref red=ours)']
    tw, th = 270, 480
    sheet = Image.new('RGB', (tw * 4 + 20, th + 40), (20, 22, 26))
    from .core import text_sprite, paste
    for i, (im, lab) in enumerate(zip(tiles, labels)):
        tile = im.resize((tw, th), Image.BILINEAR)
        sheet.paste(tile, (10 + i * tw, 32))
    try:
        paste(sheet, text_sprite(title, 16, (255, 255, 255), stroke=2),
              sheet.width / 2, 16, 1, 1)
    except Exception:
        pass
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path, quality=92)
    return path


def solve_pair(world, ref_path, tag):
    print(f'\n=== register {tag} {ref_path} ===', flush=True)
    ref = Image.open(ref_path).convert('RGB')
    if ref.size != (W, H):
        ref = ref.resize((W, H), Image.BILINEAR)
    ref_land, clear, score_clear, cls = ref_land_clear(ref)
    print(f'  ref land={ref_land.mean():.3f} clear={clear.mean():.3f} '
          f'score_clear={score_clear.mean():.3f}', flush=True)

    sim = search_similarity(world, ref_land, score_clear)
    M_sim = sim['M']
    sc_sim = sim['score']
    info_sim = cam_from_M(M_sim)
    print(f'  SIMILARITY cam=({info_sim["lon"]:.3f}, {info_sim["lat"]:.3f}, '
          f'{info_sim["hd"]:.2f}) rot={info_sim["rot"]:.3f} '
          f'sx/sy={info_sim["sx"]:.3f}/{info_sim["sy"]:.3f} '
          f'iou={sc_sim["land_iou"]:.3f} chamfer={sc_sim["chamfer"]}', flush=True)

    results = {'similarity': dict(info_sim, score={
        'land_iou': sc_sim['land_iou'],
        'edge_iou': sc_sim['edge_iou'],
        'chamfer': sc_sim['chamfer'],
    })}

    # ECC translation-only refine (stays similarity)
    try:
        cc_t, M_t = ecc_refine(world, ref_land, score_clear, M_sim,
                               motion=cv2.MOTION_TRANSLATION)
        sc_t = score_M(world, ref_land, score_clear, M_t)
        info_t = cam_from_M(M_t)
        print(f'  ECC-TRANS cam=({info_t["lon"]:.3f}, {info_t["lat"]:.3f}, '
              f'{info_t["hd"]:.2f}) iou={sc_t["land_iou"]:.3f} '
              f'chamfer={sc_t["chamfer"]} cc={cc_t:.4f}', flush=True)
        results['ecc_translation'] = dict(info_t, ecc_cc=cc_t, score={
            'land_iou': sc_t['land_iou'], 'edge_iou': sc_t['edge_iou'],
            'chamfer': sc_t['chamfer'],
        })
    except Exception as ex:
        print(f'  ECC-TRANS failed: {ex}', flush=True)
        M_t, sc_t, info_t = M_sim, sc_sim, info_sim

    # ECC affine
    try:
        cc_a, M_a = ecc_refine(world, ref_land, score_clear, M_t,
                               motion=cv2.MOTION_AFFINE)
        sc_a = score_M(world, ref_land, score_clear, M_a)
        info_a = cam_from_M(M_a)
        print(f'  ECC-AFFINE cam=({info_a["lon"]:.3f}, {info_a["lat"]:.3f}, '
              f'{info_a["hd"]:.2f}) ky_ratio={info_a["ky_ratio"]:.4f} '
              f'rot={info_a["rot"]:.3f} shear={info_a["shear"]:.4f} '
              f'sx/sy={info_a["sx"]:.3f}/{info_a["sy"]:.3f} '
              f'iou={sc_a["land_iou"]:.3f} chamfer={sc_a["chamfer"]} '
              f'cc={cc_a:.4f}', flush=True)
        results['ecc_affine'] = dict(info_a, ecc_cc=cc_a, score={
            'land_iou': sc_a['land_iou'], 'edge_iou': sc_a['edge_iou'],
            'chamfer': sc_a['chamfer'],
        })
    except Exception as ex:
        print(f'  ECC-AFFINE failed: {ex}', flush=True)
        M_a, sc_a, info_a = M_t, sc_t, info_t
        results['ecc_affine'] = None

    # Pick the better of similarity-family vs affine by (chamfer, then IoU)
    def _key(sc):
        ch = sc['chamfer'] if sc['chamfer'] is not None else 999.0
        return (ch, -sc['land_iou'])

    pick_name, pick_M, pick_sc, pick_info = 'similarity', M_sim, sc_sim, info_sim
    if sc_t is not None and _key(sc_t) < _key(pick_sc):
        pick_name, pick_M, pick_sc, pick_info = 'ecc_translation', M_t, sc_t, info_t
    affine_better = False
    if results.get('ecc_affine') and sc_a is not None:
        # "much better": chamfer drops by >15% or IoU up by >0.04
        sim_ch = pick_sc['chamfer'] if pick_sc['chamfer'] is not None else 999.0
        aff_ch = sc_a['chamfer'] if sc_a['chamfer'] is not None else 999.0
        if (aff_ch < sim_ch * 0.85) or (sc_a['land_iou'] > pick_sc['land_iou'] + 0.04):
            affine_better = True
            pick_name, pick_M, pick_sc, pick_info = 'ecc_affine', M_a, sc_a, info_a
        elif _key(sc_a) < _key(pick_sc):
            # slightly better — still report, but keep similarity unless stretch is real
            if abs(info_a['ky_ratio'] - 1.0) < 0.03 and abs(info_a['rot']) < 1.5:
                pick_name, pick_M, pick_sc, pick_info = 'ecc_affine~sim', M_a, sc_a, info_a

    print(f'  PICK {pick_name} ky_ratio={pick_info["ky_ratio"]:.4f} '
          f'affine_much_better={affine_better}', flush=True)

    # Render a real NE2 crop (4096 mercator via Cam) for the eye-check blend
    cam = Cam(pick_info['lon'], pick_info['lat'], pick_info['hd'])
    from .basemap_style import ne2_mercator
    our_rgb = crop_basemap(ne2_mercator(), cam)
    land_rgb, n_match = measure_matched_land(ref, ref_land, pick_sc['our'], score_clear)
    print(f'  matched land RGB={land_rgb} n={n_match}', flush=True)

    blend_path = QA / f'register_blend_{tag}.jpg'
    save_blend(blend_path, ref, our_rgb, ref_land, pick_sc['our'], score_clear,
               f'{tag} {pick_name} lon={pick_info["lon"]:.2f} lat={pick_info["lat"]:.2f} '
               f'hd={pick_info["hd"]:.1f} ch={pick_sc["chamfer"]}')
    print(f'  wrote {blend_path}', flush=True)

    out = dict(
        tag=tag,
        pick=pick_name,
        affine_much_better=affine_better,
        cam=[round(pick_info['lon'], 4), round(pick_info['lat'], 4),
             round(pick_info['hd'], 3)],
        ky_ratio=round(pick_info['ky_ratio'], 4),
        rot=round(pick_info['rot'], 3),
        sx=round(pick_info['sx'], 4),
        sy=round(pick_info['sy'], 4),
        land_iou=round(pick_sc['land_iou'], 4),
        edge_iou=round(pick_sc['edge_iou'], 4),
        chamfer=None if pick_sc['chamfer'] is None else round(pick_sc['chamfer'], 3),
        matched_land_rgb=land_rgb,
        matched_n=n_match,
        variants=results,
        blend=str(blend_path),
    )
    return out, pick_info, pick_sc, ref, ref_land, score_clear


def main(only=None):
    import sys
    from .demo_render import _load_ref_frame
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    if only is None and args:
        only = args[0]
    mask_path = CACHE / 'ne2_land_8192.png'
    if mask_path.is_file():
        print(f'loading cached land mask {mask_path}', flush=True)
        world = np.asarray(Image.open(mask_path).convert('L')) > 127
    else:
        print('building 8192 NE2 world + land mask...', flush=True)
        merc = ne2_world(WORLD_W)
        world = ne2_land_mask(merc)
        Image.fromarray(world.astype(np.uint8) * 255, 'L').save(mask_path)
    print(f'  world land frac={world.mean():.3f} shape={world.shape}', flush=True)

    pairs = [
        ('t25', Path('/workspace/ggt_factory/QA/refs/ggt_brazil_cape_t25.jpg')),
        ('t30', Path('/workspace/ggt_factory/QA/refs/ggt_brazil_cape_t30.jpg')),
    ]
    if only:
        pairs = [p for p in pairs if p[0] == only]
        if not pairs:
            raise SystemExit(f'unknown pair {only}')
    # fallback via demo loader
    out = {}
    for tag, path in pairs:
        if not path.is_file():
            name = 'ggt_brazil_cape_t25.jpg' if tag == 't25' else 'ggt_brazil_cape_t30.jpg'
            im = _load_ref_frame(name)
            tmp = Path(f'/tmp/{name}')
            im.save(tmp)
            path = tmp
        rec, info, sc, ref, ref_land, clear = solve_pair(world, path, tag)
        out[tag] = rec
    dest = QA / 'register_cam.json'
    dest.write_text(json.dumps(out, indent=2, default=str))
    print(f'\nWROTE {dest}', flush=True)
    print(json.dumps({k: {kk: vv for kk, vv in rec.items() if kk != 'variants'}
                      for k, rec in out.items()}, indent=2))
    return out


if __name__ == '__main__':
    main()
