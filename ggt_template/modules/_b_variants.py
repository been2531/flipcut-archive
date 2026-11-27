"""Register cameras and render 3 basemap variants for network/timeline/boundary.

Look-first: stills only, modest grids, no full clips.
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parents[1]
QA = HERE / 'QA'
OUT = QA / 'b_work'
OUT.mkdir(exist_ok=True)

# Ensure the factory package imports when run as a file.
sys.path.insert(0, str(HERE))
os.environ.setdefault('GGT_STYLE', 'copy')

from modules.core import (W, H, Cam, build_mercator, crop_basemap, unproject,  # noqa: E402
                          text_sprite, paste, WHITE)
from modules.basemap_style import crop_land_mask, ne2_mercator, paint_basemap
from modules.copy_register import classify
from modules.demo_render import _load_ref_frame


JOBS = [
    dict(key='network_t4', mod='network', t=4.0, ref='ggt_6yqQ_corridor_t5.jpg',
         lo=(-90, 10), la=(-15, 25), hd=(160, 420), guess=(-42.0, 8.0, 340.0)),
    dict(key='network_t12', mod='network', t=6.8, ref='ggt_6yqQ_corridor_t12.jpg',
         lo=(130, 230), la=(-35, 25), hd=(70, 260), guess=(180.0, -8.0, 150.0)),
    dict(key='timeline_t4', mod='timeline', t=4.0, ref='ref3_year_t5.5.jpg',
         lo=(40, 110), la=(30, 72), hd=(40, 150), guess=(70.0, 55.0, 95.0)),
    dict(key='timeline_t8', mod='timeline', t=6.8, ref='ref3_year_t8.jpg',
         lo=(55, 80), la=(24, 44), hd=(6, 36), guess=(66.0, 33.0, 16.0)),
    dict(key='boundary_t4', mod='boundary', t=4.0, ref='f_0169.jpg',
         lo=(116, 138), la=(32, 52), hd=(12, 48), guess=(128.0, 44.0, 32.0)),
]


def _iou(a, b, clear=None):
    if clear is not None:
        a = a & clear
        b = b & clear
    inter = np.logical_and(a, b).sum()
    union = np.logical_or(a, b).sum()
    if union <= 0:
        return 0.0
    return float(inter) / float(union)


def _resize_mask(m, size):
    im = Image.fromarray(m.astype(np.uint8) * 255, 'L').resize(size, Image.NEAREST)
    return np.asarray(im) > 127


def score_cam(cam, ref_land, clear, scale=0.25, res='110m'):
    try:
        our = crop_land_mask(cam, scale=scale, res=res)
    except Exception:
        return -1.0
    tw, th = our.shape[1], our.shape[0]
    r = _resize_mask(ref_land, (tw, th))
    c = _resize_mask(clear, (tw, th)) if clear is not None else None
    return _iou(our, r, c)


def grid_search(job, ref_land, clear, n=7):
    lo0, lo1 = job['lo']
    la0, la1 = job['la']
    hd0, hd1 = job['hd']
    best = (-1.0, job['guess'])
    lons = np.linspace(lo0, lo1, n)
    lats = np.linspace(la0, la1, n)
    hds = np.geomspace(max(2.0, hd0), hd1, n)
    # also include the guess
    seeds = [(float(lo), float(la), float(hd)) for lo in lons for la in lats for hd in hds]
    seeds.append(tuple(map(float, job['guess'])))
    for lo, la, hd in seeds:
        cam = Cam(lo, la, hd)
        sc = score_cam(cam, ref_land, clear, scale=0.22, res='110m')
        if sc > best[0]:
            best = (sc, (lo, la, hd))
    # local refine
    lo, la, hd = best[1]
    dlo, dla = (lo1 - lo0) / (n * 1.6), (la1 - la0) / (n * 1.6)
    dhd = hd * 0.18
    for lo2 in np.linspace(lo - dlo, lo + dlo, 5):
        for la2 in np.linspace(la - dla, la + dla, 5):
            for hd2 in np.geomspace(max(2.0, hd - dhd), hd + dhd, 5):
                cam = Cam(float(lo2), float(la2), float(hd2))
                sc = score_cam(cam, ref_land, clear, scale=0.35, res='50m')
                if sc > best[0]:
                    best = (sc, (float(lo2), float(la2), float(hd2)))
    return best


def load_ref(name):
    im = _load_ref_frame(name)
    if im is None:
        raise FileNotFoundError(name)
    if im.size != (W, H):
        im = im.resize((W, H), Image.BILINEAR)
    return im.convert('RGB')


def ref_masks(ref):
    cls = classify(ref)
    land = cls['land']
    # score on land+sea, ignore caption chrome
    clear = (cls['land'] | cls['sea']) & ~cls['caption']
    if float(clear.mean()) < 0.08:
        clear = ~cls['caption']
    return land, clear, cls


def crop_src(merc, cam, grade=None):
    rgb = crop_basemap(merc, cam).convert('RGB')
    if not grade:
        return rgb
    fr = rgb.convert('RGBA')
    from modules import extras
    e = dict(kind=extras.KIND_GRADE, preset=str(grade), a=0, b=10, layer='grade')
    extras.draw_grade(fr, cam, e, 1.0)
    return fr.convert('RGB')


def sheet_row(images, labels, dest, title=''):
    tw, th = 360, 640
    pad, top = 16, 64
    n = len(images)
    sheet = Image.new('RGB', (pad + n * (tw + pad), top + th + 36), (12, 14, 18))
    d = ImageDraw.Draw(sheet)
    try:
        try:
            from ..paths import roboto as _roboto
        except Exception:
            from paths import roboto as _roboto
        f = ImageFont.truetype(_roboto('regular'), 28)
    except Exception:
        f = ImageFont.load_default()
    d.text((sheet.width // 2, 16), title, fill=(240, 240, 240), font=f, anchor='mt')
    for i, (im, lab) in enumerate(zip(images, labels)):
        x = pad + i * (tw + pad)
        if im is not None:
            sheet.paste(im.resize((tw, th), Image.BILINEAR).convert('RGB'), (x, top))
        d.text((x + tw // 2, top + th + 8), lab, fill=(230, 230, 230), font=f, anchor='mt')
    sheet.save(dest, quality=92)
    return dest


def detect_red_pins(ref, max_pts=6):
    """Rough red-blob centroids on a corridor ref (pins and X marks)."""
    arr = np.asarray(ref)
    r, g, b = arr[:, :, 0].astype(int), arr[:, :, 1].astype(int), arr[:, :, 2].astype(int)
    red = (r > 160) & (r > g + 50) & (r > b + 50) & (g < 120)
    # connected components via simple labeling
    from scipy import ndimage
    lab, n = ndimage.label(red)
    pts = []
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        if xs.size < 40:
            continue
        pts.append((int(xs.mean()), int(ys.mean()), int(xs.size)))
    pts.sort(key=lambda p: -p[2])
    return pts[:max_pts]


def main():
    print('building mercators...', flush=True)
    merc_bm = build_mercator()
    merc_ne2 = ne2_mercator()
    results = {}
    for job in JOBS:
        key = job['key']
        print(f'\n=== {key} ref={job["ref"]} ===', flush=True)
        ref = load_ref(job['ref'])
        land, clear, cls = ref_masks(ref)
        sc, camll = grid_search(job, land, clear, n=7)
        lon, lat, hd = camll
        cam = Cam(lon, lat, hd)
        # slightly finer polish: ± small steps
        print(f'  coarse best iou={sc:.3f} cam=({lon:.3f},{lat:.3f},{hd:.2f})', flush=True)

        # basemap variants
        var_a = crop_src(merc_bm, cam, grade={
            'network': 'ge_teal', 'timeline': 'ref3_vivid', 'boundary': 'ref4_chartreuse'
        }[job['mod']])
        var_b = crop_src(merc_ne2, cam, grade=None)
        var_c = crop_src(merc_bm, cam, grade=None)
        dest = OUT / f'{key}_basemap_variants.jpg'
        sheet_row(
            [ref, var_a, var_b, var_c],
            ['ref', 'A BM+grade', 'B NE2', 'C BM raw'],
            dest,
            title=f'{key}  cam=({lon:.2f},{lat:.2f},{hd:.1f})  iou={sc:.3f}',
        )
        print(f'  wrote {dest}', flush=True)

        # land-mask blend for eye check
        our_m = crop_land_mask(cam, scale=1.0, res='50m')
        blend = np.asarray(ref).copy()
        # red = ref land, cyan = our land
        ref_l = land
        our_l = our_m
        if our_l.shape != ref_l.shape:
            our_l = _resize_mask(our_l, (ref_l.shape[1], ref_l.shape[0]))
        only_ref = ref_l & ~our_l
        only_our = our_l & ~ref_l
        both = ref_l & our_l
        blend[only_ref] = (blend[only_ref] * 0.45 + np.array([220, 40, 40]) * 0.55).astype(np.uint8)
        blend[only_our] = (blend[only_our] * 0.45 + np.array([40, 200, 220]) * 0.55).astype(np.uint8)
        blend[both] = (blend[both] * 0.55 + np.array([40, 200, 80]) * 0.45).astype(np.uint8)
        Image.fromarray(blend).save(OUT / f'{key}_land_blend.jpg', quality=90)

        rec = dict(key=key, cam=[round(lon, 4), round(lat, 4), round(hd, 3)],
                   iou=round(sc, 4), ref=job['ref'], mod=job['mod'], t=job['t'])
        if job['mod'] == 'network':
            pins = detect_red_pins(ref)
            rec['red_blobs'] = []
            for x, y, area in pins:
                ll = unproject(cam, x, y)
                rec['red_blobs'].append(dict(xy=[x, y], ll=[round(ll[0], 4), round(ll[1], 4)],
                                             area=area))
            print('  pins', rec['red_blobs'], flush=True)
        results[key] = rec

    dest = OUT / 'cameras.json'
    dest.write_text(json.dumps(results, indent=2))
    print('WROTE', dest, flush=True)
    return results


if __name__ == '__main__':
    main()
