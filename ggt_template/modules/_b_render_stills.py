"""Render Stage A stills + vs-ref sheets for network, timeline, boundary, story."""
from __future__ import annotations
import json, os, sys, traceback
from pathlib import Path

os.environ['GGT_STYLE'] = 'copy'
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image, ImageDraw, ImageFont
from modules.core import W, H, Cam, build_mercator
from modules.copy_demos import PLANS, reset_reg
from modules.demo_render import render_still, _load_ref_frame, VS_PAIRS, QA
from modules.copy_metric import compare, gate
from modules._b_variants import OUT, sheet_row, load_ref

OUT.mkdir(exist_ok=True)


def metric_row(ours, ref, cam=None):
    met = compare(ours, ref)
    # coast / caption extras if available
    try:
        from modules.copy_register import classify, coast_chamfer, caption_iou
        from modules.basemap_style import crop_land_mask
        cls = classify(ref)
        cap = None
        if hasattr(caption_iou, '__call__'):
            try:
                cap = caption_iou(ours, ref)
            except TypeError:
                cap = None
        land = None
        if cam is not None:
            try:
                land = crop_land_mask(cam, scale=1.0, res='50m')
                ch = coast_chamfer(ours if False else land, cls)
                # coast_chamfer signature may expect masks
                met['chamfer'] = ch
            except Exception as e:
                met['chamfer_error'] = str(e)
        if cap is not None:
            met['cap_iou'] = cap
    except Exception as e:
        met['extra_error'] = str(e)
    met['pass'] = bool(met.get('pass'))
    return met


def main():
    reset_reg()
    merc = build_mercator()
    all_metrics = {}
    for mod in ('network', 'timeline', 'boundary', 'story'):
        print(f'\n=== render {mod} ===', flush=True)
        try:
            keys, holds, el = PLANS[mod]()
        except Exception:
            traceback.print_exc()
            continue
        # prepend grade already in plans (story needs one)
        if mod == 'story':
            from modules import extras
            # Chartreuse only on the Manchuria beat, not the street plate.
            extras.ColorGrade('ref4_chartreuse', 5.0, 10, host=el,
                              land_mix=0.58, sea_mix=0.22, brightness=1.12)
            el[:] = [e for e in el if e.get('kind') == extras.KIND_GRADE] + [
                e for e in el if e.get('kind') != extras.KIND_GRADE
            ]
        locked = {
            ('network', 4.0): dict(lon=-32.0, lat=12.0, hd=260.0),
            ('network', 6.8): dict(lon=170.0, lat=-25.0, hd=200.0,
                                   tilt=50.0, fov=40.0, azi=0.0,
                                   north_clip_lat=70.0),
            ('timeline', 4.0): dict(lon=70.0, lat=55.0, hd=95.0),
            ('timeline', 6.8): dict(lon=65.565, lat=29.774, hd=12.05),
            ('boundary', 4.0): dict(lon=129.2, lat=43.2, hd=27.5),
            ('boundary', 6.8): dict(lon=129.2, lat=43.2, hd=27.5),
            ('story', 4.0): dict(lon=129.862, lat=32.775, hd=0.016),
            ('story', 6.8): dict(lon=129.2, lat=43.2, hd=27.5),
        }
        pairs = VS_PAIRS[mod]
        ims, labs = [], []
        ref_ims = []
        for t, refn in pairs:
            print(f'  still t={t} ref={refn}', flush=True)
            pose = locked.get((mod, float(t)))
            cam_arg = Cam(**pose) if pose else None
            try:
                ours, cam = render_still(keys, holds, el, t, merc=merc, cam=cam_arg)
            except Exception:
                traceback.print_exc()
                continue
            ours.save(OUT / f'{mod}_copy_t{t:.1f}.jpg', quality=92)
            ref = load_ref(refn)
            # Floor: legal stack (basemap + grade, no chrome) at the same camera.
            from modules.core import crop_basemap as _crop
            floor_im = _crop(merc, cam).convert('RGB')
            # apply the same ColorGrade elements
            try:
                from modules import extras as _ex
                fr = floor_im.convert('RGBA')
                for e in el:
                    if e.get('kind') == _ex.KIND_GRADE and e.get('a', 0) <= t <= e.get('b', 99):
                        _ex.DRAW[_ex.KIND_GRADE](fr, cam, e, t)
                floor_im = fr.convert('RGB')
            except Exception as _e:
                print('    floor grade skip', _e, flush=True)
            floor_im.save(OUT / f'{mod}_floor_t{t:.1f}.jpg', quality=90)
            floor_met = compare(floor_im, ref)
            met = compare(ours, ref)
            floor_s = float(floor_met['ssim'])
            ours_s = float(met['ssim'])
            floor_pass = ours_s >= (floor_s - 0.02)
            print(f'    SSIM={ours_s:.3f}  floor={floor_s:.3f}  '
                  f'ours-floor={ours_s-floor_s:+.3f}  floor_gate={floor_pass}  '
                  f'MAE={met["mae"]:.3f}', flush=True)
            all_metrics[f'{mod}_{t:.1f}'] = dict(
                ssim=round(ours_s, 4),
                mae=round(met['mae'], 4),
                hist=round(met['hist'], 4),
                floor_ssim=round(floor_s, 4),
                floor_mae=round(float(floor_met['mae']), 4),
                delta=round(ours_s - floor_s, 4),
                floor_gate=bool(floor_pass),
                gate=bool(met['pass']),
                cam=[round(cam.lon, 4), round(cam.lat, 4), round(cam.hd, 4)],
                tilt=round(float(getattr(cam, 'tilt', 0) or 0), 2),
                ref=refn,
            )
            ims.extend([ref, ours])
            labs.extend([f'ref {refn}', f'ours t={t:.1f}'])
            ref_ims.append((t, ref, ours))
            # overlay / blend
            import numpy as np
            a = np.asarray(ref).astype(np.float32)
            b = np.asarray(ours).astype(np.float32)
            blend = Image.fromarray(((a + b) / 2).astype(np.uint8))
            blend.save(OUT / f'{mod}_blend_t{t:.1f}.jpg', quality=90)
        if ims:
            dest = OUT / f'{mod}_copy_vs_ref.jpg'
            sheet_row(ims, labs, dest, title=f'{mod.upper()}  ·  copy vs ref')
            print('  wrote', dest, flush=True)
            # also drop into QA for the official sheet name
            dest2 = QA / f'{mod}_copy_vs_ref.jpg'
            Image.open(dest).save(dest2, quality=92)
            print('  wrote', dest2, flush=True)
    Path(OUT / 'metrics.json').write_text(json.dumps(all_metrics, indent=2))
    print('WROTE metrics', all_metrics, flush=True)


if __name__ == '__main__':
    main()
