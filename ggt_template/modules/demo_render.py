"""Standalone 8–12s module demos + contact sheet. Low CPU priority."""
from __future__ import annotations
import os, sys, math, json, subprocess
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np

# nice as early as possible
try:
    os.nice(15)
except Exception:
    pass

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'modules'))

from modules.core import (W, H, Cam, interpolate_cam, apply_hold_drift, plan_glides,
                          build_mercator, crop_basemap, text_sprite, paste, WHITE, INK,
                          apply_reacts, collect_reacts, pose_at)
from modules import (network_from_data, flow_from_data, heatmap_from_ne_egypt,
                     timeline_from_events, compile_story, HANDLERS)
from modules.flow import FlowRoutes, from_eia_data
from modules.core import load_json
from modules import labels as labmod

FPS = int(os.environ.get('GGT_FPS', '30'))
TOTAL = 10.0
OUT = HERE / 'samples'
SHEET = HERE / 'MODULES_sheet.jpg'

def _clip_name(base):
    from modules.style import current as style_now
    return f'{base}_{style_now()}'


def _title(fr, text, y=1860):
    lab = text_sprite(text, 28, WHITE, stroke=5)
    paste(fr, lab, W/2, y, 0.9, 1.0)


# 'plate' sits between the base grade and the map overlays: a plate replaces the
# map body, so it must paint *after* the colour grade and *before* every overlay
# (the Inchon sepia plate was painted first and the grade then re-greened it).
LAYER_Z = {'grade': 0, 'plate': 0.5, 'under': 1, 'over': 2, 'clouds': 3, 'fx': 3,
           'top': 4, 'caption': 5}


def _draw_stack(fr, cam, elements, t):
    """Grade → under → over → clouds → captions (labels.flush last)."""
    ordered = sorted(elements or [], key=lambda e: LAYER_Z.get(e.get('layer'), 2))
    # Reference finish on the photo plate (10m coast ink + shelf + land clean)
    # before any element draws. Skipped in copy mode, where the frozen proofs
    # must keep their pixels, and at world scale, where the mask is already finer
    # than the frame.
    try:
        from .style import is_copy
        from .basemap_style import satellite_finish, LAND_ZOOM_K
        from .refdevices import plate_covers
        k = abs(float(getattr(cam, 'k', 1.0) or 1.0))
        # A full-alpha plate paints the whole frame a moment later, so the photo
        # finish under it is discarded — skipping it is pixel-identical.
        if not is_copy() and k < LAND_ZOOM_K and not plate_covers(elements, t):
            satellite_finish(fr, cam)
    except Exception:
        pass
    labmod.reset()
    for e in ordered:
        fn = HANDLERS.get(e.get('kind'))
        if fn:
            fn(fr, cam, e, t)
    labmod.flush(fr)


def render_still(keys, holds, elements, t, merc=None, cam=None):
    """Single-frame draw (used by copy overlays — no ffmpeg).

    Pass an explicit Cam (or (lon,lat,hd[,rot])) to skip HOLD_DRIFT so a
    registered pose lands exactly on the ref geography.
    """
    from modules.core import collect_reacts
    if merc is None:
        merc = build_mercator()
    try:
        from modules.searoute import set_ocean_merc
        set_ocean_merc(merc)
    except Exception:
        pass
    reacts = collect_reacts(elements)
    if cam is None:
        lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
        cam = Cam(lon, lat, hd, rot)
    elif not isinstance(cam, Cam):
        cam = Cam(*cam)
    rgb = crop_basemap(merc, cam)
    fr = rgb.convert('RGBA')
    _draw_stack(fr, cam, elements, t)
    return fr.convert('RGB'), cam



def render_clip(name, keys, holds, elements, total=TOTAL, fps=FPS, title=''):
    OUT.mkdir(exist_ok=True)
    merc = build_mercator()
    n = int(round(total*fps))
    mp4 = OUT / f'{name}.mp4'
    cmd = [
        'ffmpeg','-hide_banner','-loglevel','error','-y',
        '-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),
        '-i','-','-c:v','libx264','-pix_fmt','yuv420p','-crf','20',
        str(mp4)
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    reacts = collect_reacts(elements)
    # keyframe times for the sheet: 1.5, 4.0, 6.8, 9.2
    shots = {}
    want = [1.5, 4.0, 6.8, 9.2]
    for i in range(n):
        t = i/fps
        lon,lat,hd,rot = pose_at(t, keys, holds, reacts)
        cam = Cam(lon, lat, hd, rot)
        rgb = crop_basemap(merc, cam)
        fr = rgb.convert('RGBA')
        _draw_stack(fr, cam, elements, t)
        for w in want:
            if abs(t-w) < 0.5/fps and w not in shots:
                shots[w] = fr.convert('RGB')
        if title and os.environ.get("GGT_STYLE") != "copy":
            _title(fr, title)
        proc.stdin.write(np.asarray(fr.convert('RGB')).tobytes())
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f'ffmpeg failed for {name} rc={rc}')
    # guarantee 4 shots
    for w in want:
        if w not in shots:
            # nearest already captured? skip
            pass
    print(f'wrote {mp4} ({n} frames, {total:.1f}s @ {fps}fps) shots={sorted(shots)}')
    return mp4, shots


def demo_network():
    """Straight corridor + red pins + X marks (GGT 6yqQ2N7Yy1Q grammar)."""
    from modules.style import is_copy
    if is_copy():
        from modules.copy_demos import plan_network
        keys, holds, el = plan_network()
        return render_clip(_clip_name('sample_network'), keys, holds, el, title='')
    from modules import network as netmod
    keys, holds = plan_glides([
        (1.0, -25.0, 24.0, 205),
        (5.4, -22.0, 22.0, 195),
    ], TOTAL)
    el = []
    netmod.Corridor('miami', 'alexandria', 0.15, TOTAL, distance_at=5.6, host=el)
    return render_clip(_clip_name('sample_network'), keys, holds, el, title='NETWORK  ·  straight corridor')


def demo_flow():
    from modules.style import is_copy
    if is_copy():
        from modules.copy_demos import plan_flow
        keys, holds, el = plan_flow()
        return render_clip(_clip_name('sample_flow'), keys, holds, el, title='')
    keys, holds = plan_glides([
        (1.0, 27.0, -11.0, 138),
        (9.6, 27.0, -11.0, 138),
    ], TOTAL)
    el = []
    # 2024 EIA volumes: Suez 4.8 vs Cape 9.3, Hormuz 20.7
    # Frame the African choice fork (Suez vs Cape) — drop Europe tails so
    # every live segment stays inside the safe frame with air around it.
    flow_from_data(0.2, TOTAL, year=2024, highlight='hormuz',
                   route_ids=['gulf_to_suez','gulf_to_cape'],
                   route_stops={'gulf_to_suez': 'alexandria', 'gulf_to_cape': 'cape_town'},
                   host=el)
    return render_clip(_clip_name('sample_flow'), keys, holds, el, title='FLOW  ·  EIA 2024 million b/d')


def demo_heatmap():
    from modules.style import is_copy
    if is_copy():
        from modules.copy_demos import plan_heatmap
        keys, holds, el = plan_heatmap()
        return render_clip(_clip_name('sample_heatmap'), keys, holds, el, title='')
    from modules import extras, timeline as tlmod
    keys, holds = plan_glides([
        (1.0, 31.0, 26.8, 16),
        (4.6, 31.0, 26.8, 16),
        (6.3, 31.24, 30.04, 10),
    ], TOTAL)
    el = []
    heatmap_from_ne_egypt(0.15, TOTAL, host=el)
    extras.TargetRings(31.24, 30.04, a=6.40, b=TOTAL, n=3, outer_px=450, stroke=8, host=el)
    tlmod.Timeline([{'t': 6.50, 'year': '1945-08-09', 'lon': 31.24, 'lat': 30.04, 'outer_px': 450}],
                   a=6.50, b=TOTAL, host=el)
    return render_clip(_clip_name('sample_heatmap'), keys, holds, el, title='HEATMAP  ·  Natural Earth POP_MAX')


def demo_timeline():
    from modules.style import is_copy
    if is_copy():
        from modules.copy_demos import plan_timeline
        keys, holds, el = plan_timeline()
        return render_clip(_clip_name('sample_timeline'), keys, holds, el, title='')
    # Story-compiled Suez vs Cape, with a year pill driving 2023→2024
    plan = compile_story('story_suez_cape.json')
    keys, holds = plan['cam_keys'], set(plan['holds'])
    el = list(plan.get('elements') or [])
    # No stat pills / inset card: a dashboard card is not GGT grammar. The
    # numbers live in the year pill and the flow widths.
    print('story plan', json.dumps(plan['report'], default=str), 'errors', plan['errors'],
          'kinds', [e.get('kind') for e in el])
    return render_clip(_clip_name('sample_timeline'), keys, holds, el, title='TIMELINE + STORY  ·  2023→2024 EIA')



def demo_boundary():
    from modules.style import is_copy
    if is_copy():
        from modules.copy_demos import plan_boundary
        keys, holds, el = plan_boundary()
        return render_clip(_clip_name('sample_boundary'), keys, holds, el, title='')
    keys, holds = plan_glides([
        (1.0, 31.4, 28.2, 24),
        (6.4, 31.8, 29.4, 16),
    ], TOTAL)
    el = []
    from modules import boundary
    rings = boundary.country_rings('Egypt')
    boundary.MuteOutside(rings, 0.4, TOTAL, host=el)
    boundary.FactionTint(rings, 0.55, TOTAL, faction='japan', alpha=0.72, host=el)
    front = boundary.FrontLine(boundary.egypt_front_path(), a=1.4, b=TOTAL,
                               marker_d=50, spacing=80, host=el)
    boundary.Steamroll(front, 3.2, 7.4)
    from modules import extras
    extras.HatchZone(rings, 5.6, TOTAL, spacing=22, width=4, host=el)
    extras.ShapeDrop(rings, 5.6, TOTAL, dx=200, dy=-280, host=el)
    return render_clip(_clip_name('sample_boundary'), keys, holds, el, title='BOUNDARY  ·  mute + faction + steamroll')


def demo_label():
    """Sequenced like ref4: rings+gold date+one white word, THEN two large medallions."""
    from modules import extras, timeline as tlmod, boundary
    from modules.style import is_copy
    if is_copy():
        from modules.copy_demos import plan_label
        keys, holds, el = plan_label()
        return render_clip(_clip_name('sample_label'), keys, holds, el, title='')
    keys, holds = plan_glides([
        (1.2, 31.25, 30.05, 11),
        (5.0, 31.25, 30.05, 11),
        (6.4, 31.2, 27.2, 22),
    ], TOTAL)
    el = []
    extras.TargetRings(31.25, 30.05, a=1.35, b=5.15, n=3, outer_px=450, stroke=8, host=el)
    tlmod.Timeline([{'t': 1.70, 'year': '1945-08-09', 'lon': 31.25, 'lat': 30.05, 'outer_px': 450}],
                   a=1.70, b=5.15, host=el)
    word = '9th,' if is_copy() else 'Cairo'
    extras.KineticTrail(word, a=2.10, b=5.15, anchor=(W / 2, 1240), fs=76, col=WHITE, host=el)
    rings = boundary.country_rings('Egypt')
    boundary.MuteOutside(rings, 5.50, TOTAL, host=el)
    boundary.FactionTint(rings, 5.55, TOTAL, faction='japan', alpha=0.55, host=el,
                         border_pins=False)
    md = 0.28 * W
    extras.Medallion('Hirohito', faction='japan', a=5.70, b=TOTAL,
                     x=W * 0.28, y=H * 0.40, d=md, host=el)
    extras.Medallion('Truman', faction='usa', a=5.70, b=TOTAL,
                     x=W * 0.72, y=H * 0.40, d=md, host=el)
    return render_clip(_clip_name('sample_label'), keys, holds, el, title='LABEL  ·  date then pair')


def demo_camera():
    from modules.style import is_copy
    if is_copy():
        from modules.copy_demos import plan_camera
        keys, holds, el = plan_camera()
        return render_clip(_clip_name('sample_camera'), keys, holds, el, title='')
    keys, holds = plan_glides([
        {'t': 1.0, 'lon': 31.2, 'lat': 26.8, 'hd': 28},
        {'t': 6.8, 'lon': 31.25, 'lat': 30.05, 'hd': 9, 'dive_through': True},
    ], TOTAL)
    el = []
    from modules import extras, boundary
    rings = boundary.country_rings('Egypt')
    # Fade mute + faction fill out as the dive lands so t=9.2 reads as
    # bare satellite + rings (ref4 t=8.5), not a still-tinted country.
    boundary.MuteOutside(rings, 0.35, 6.50, host=el)
    boundary.FactionTint(rings, 0.55, 6.50, faction='japan', alpha=0.74, host=el,
                         border_pins=False)
    extras.TargetRings(31.25, 30.05, a=7.05, b=TOTAL, n=3, outer_px=450, stroke=8, host=el)
    from modules import timeline as tlmod
    tlmod.Timeline([{'t': 7.25, 'year': '1945-08-09', 'lon': 31.25, 'lat': 30.05, 'outer_px': 450}],
                   a=7.25, b=TOTAL, host=el)
    return render_clip(_clip_name('sample_camera'), keys, holds, el, title='CAMERA  ·  tilt roll + dive-through')


def contact_sheet(all_shots):
    """4 rows (modules) × 4 timestamp columns."""
    order = ['sample_network','sample_flow','sample_heatmap','sample_timeline',
             'sample_boundary','sample_label','sample_camera']
    labels = ['NETWORK','FLOW','HEATMAP','TIMELINE','BOUNDARY','LABEL','CAMERA']
    times = [1.5, 4.0, 6.8, 9.2]
    tw, th = 320, 569
    pad, top = 12, 64
    sheet = Image.new('RGB', (pad + 4*(tw+pad), top + 7*(th+pad) + 20), (12,14,18))
    d = ImageDraw.Draw(sheet)
    title = text_sprite('GGT factory modules   ·   10s demos', 36, WHITE, stroke=4)
    paste(sheet.convert('RGBA'), title, sheet.width/2, 32, 1, 1)  # can't paste on RGB this way
    # redo as RGBA
    sheet = Image.new('RGBA', sheet.size, (12,14,18,255))
    paste(sheet, title, sheet.width/2, 32, 1, 1)
    for c, t in enumerate(times):
        lab = text_sprite(f't = {t:.1f}s', 22, WHITE, stroke=3)
        paste(sheet, lab, pad + c*(tw+pad) + tw/2, 58, 1, 1)
    for r, (name, lab) in enumerate(zip(order, labels)):
        shots = all_shots.get(name) or {}
        for c, t in enumerate(times):
            im = shots.get(t)
            x = pad + c*(tw+pad)
            y = top + r*(th+pad)
            if im is None:
                continue
            thumb = im.resize((tw, th), Image.BILINEAR)
            sheet.paste(thumb.convert('RGBA'), (x, y))
        tag = text_sprite(lab, 24, WHITE, stroke=4)
        paste(sheet, tag, pad + 8 + tag.width/2, top + r*(th+pad) + 22, 1, 1)
    out = sheet.convert('RGB')
    out.save(SHEET, quality=92)
    print('wrote', SHEET, out.size)
    return SHEET


REF4 = Path('/workspace/research/ggt_refs/frames/ref4_6fps')
QA = HERE / 'QA'
# module → (our_t, ref4_frame) pairs chosen to match mute/rings/pins/date grammar
# factory time → the ref4 frame that shows the SAME visual moment/technique
# (ref4 timestamps: f_0025 mute t≈4s, f_0055 rings+gold date t≈9s,
#  f_0121 medallions t≈20s, f_0169 crimson fill + rising-sun pins t≈28s)
VS_PAIRS = {
    'network':  [(4.0, 'ggt_6yqQ_corridor_t5.jpg'), (6.8, 'ggt_6yqQ_corridor_t12.jpg')],
    'flow':     [(4.0, 'ggt_brazil_cape_t25.jpg'), (6.8, 'ggt_brazil_cape_t30.jpg')],
    'heatmap':  [(4.0, 'f_0025.jpg'), (6.8, 'f_0055.jpg')],
    'timeline': [(4.0, 'ref3_year_t5.5.jpg'), (6.8, 'ref3_year_t8.jpg'), (9.2, 'ref3_year_t8.jpg')],
    'boundary': [(4.0, 'f_0169.jpg'), (6.8, 'f_0169.jpg')],
    'label':    [(4.0, 'f_0055.jpg'), (6.8, 'f_0121.jpg')],
    'camera':   [(4.0, 'ref4_dive_t1.0.jpg'), (9.2, 'ref4_dive_t8.50.jpg')],
    'story':    [(4.0, 'f_0055.jpg'), (6.8, 'f_0169.jpg')],
}

REF_FULL = {
    'f_0025.jpg': Path('/tmp/ref4_full/mute_4.0.jpg'),
    'f_0055.jpg': Path('/tmp/ref4_full/rings_9.0.jpg'),
    'f_0121.jpg': Path('/tmp/ref4_full/meds_20.0.jpg'),
    'f_0169.jpg': Path('/tmp/ref4_full/fill_28.0.jpg'),
}


def _load_ref_frame(refn):
    """Load a reference frame, preferring full-res (same 1080x1920 scale as factory)."""
    candidates = [Path(refn), QA / 'refs' / refn, REF_FULL.get(refn), REF4 / refn]
    for c in candidates:
        if c and Path(c).is_file():
            return Image.open(c).convert('RGB')
    return None


def vs_ref_sheets(all_shots, style='ours'):
    """Side-by-side factory frame | matching ref frame at the same display scale."""
    QA.mkdir(exist_ok=True)
    paths = {}
    tw, th = 360, 640
    pad, top = 16, 70
    for key, pairs in VS_PAIRS.items():
        shots = all_shots.get(f'sample_{key}') or all_shots.get(f'sample_{key}_{style}') or {}
        sheet = Image.new('RGBA', (pad + 4*(tw+pad), top + (th+pad) + 20), (12,14,18,255))
        title = text_sprite(f'{key.upper()}  ·  {style} vs ref', 32, WHITE, stroke=4)
        paste(sheet, title, sheet.width/2, 28, 1, 1)
        captions = []
        col = 0
        for t, refn in pairs:
            ours = shots.get(t)
            ref = _load_ref_frame(refn)
            for im, cap in ((ours, f'factory t={t:.1f}s'), (ref, f'ref4 {refn}')):
                x = pad + col*(tw+pad)
                y = top
                if im is not None:
                    sheet.paste(im.resize((tw, th), Image.BILINEAR).convert('RGBA'), (x, y))
                lab = text_sprite(cap, 20, WHITE, stroke=3)
                paste(sheet, lab, x + tw/2, y + th + 14, 1, 1)
                col += 1
        out = sheet.convert('RGB')
        dest = QA / f'{key}_{style}_vs_ref.jpg'
        out.save(dest, quality=92)
        print('wrote', dest, out.size)
        paths[key] = dest
        if style == 'ours':
            out.save(QA / f'{key}_vs_ref.jpg', quality=92)
    return paths


def main():
    all_for_contact = {}
    for style in ('copy', 'ours'):
        os.environ['GGT_STYLE'] = style
        print('STYLE', style, flush=True)
        shots = {}
        for fn, key in (
            (demo_network, 'sample_network'),
            (demo_flow, 'sample_flow'),
            (demo_heatmap, 'sample_heatmap'),
            (demo_timeline, 'sample_timeline'),
            (demo_boundary, 'sample_boundary'),
            (demo_label, 'sample_label'),
            (demo_camera, 'sample_camera'),
        ):
            _mp4, sh = fn()
            shots[key] = sh
            shots[f'{key}_{style}'] = sh
        vs_ref_sheets(shots, style=style)
        if style == 'ours':
            all_for_contact = shots
    contact_sheet(all_for_contact)


if __name__ == '__main__':
    main()
