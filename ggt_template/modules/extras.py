"""Harvest extras — rings, stamps, counts, medallions, kinetic, caliper, arrows.

Drawn by factory HANDLERS so demos do not depend on live anim constructors.
Also ports RoadSign / ExplosionGlow / FlagPin / hatch / shape-drop / inset / stat pills.
"""
from __future__ import annotations
import math
import re
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageChops, ImageEnhance
from .core import (W, H, WHITE, INK, RED, GOLD, AMBER, env, ease, ease_out, paste,
                   text_sprite, font, soft_disc, live_float, spring, ROOT)

KIND_RINGS = 'factory_rings'
KIND_PROP = 'factory_prop'
KIND_STAMP = 'factory_stamp'
KIND_COUNT = 'factory_count'
KIND_MEDAL = 'factory_medallion'
KIND_KINETIC = 'factory_kinetic'
KIND_CALIPER = 'factory_caliper'
KIND_ARROW = 'factory_arrow'
KIND_EXPLOSION = 'factory_explosion'
KIND_ROADSIGN = 'factory_roadsign'
KIND_FLAGPIN = 'factory_flagpin'
KIND_HATCH = 'factory_hatch'
KIND_SHAPEDROP = 'factory_shapedrop'
KIND_INSET = 'factory_inset'
KIND_STATPILLS = 'factory_statpills'
KIND_INSET_DISC = 'factory_insetdisc'
KIND_MERIDIAN = 'factory_meridian'
KIND_GRADE = 'factory_grade'
KIND_CLOUDS = 'factory_clouds'
KIND_PARCHMENT = 'factory_parchment'
KIND_BASEMAP = 'factory_basemap'
KIND_PATH = 'factory_path'
KIND_FLAGFILL = 'factory_flagfill'
KIND_COUNTRYFILL = 'factory_countryfill'
KIND_MAPLABEL = 'factory_maplabel'
KIND_COUNTUP = 'factory_countup'
KIND_IMAGEINSET = 'factory_imageinset'
KIND_FLASHBURN = 'factory_flashburn'

MONTHS = ['January','February','March','April','May','June',
          'July','August','September','October','November','December']


def format_date(val):
    """'1945-08-09' or year → title case date / year string."""
    if val is None:
        return ''
    s = str(val).strip()
    if len(s) >= 10 and s[4] == '-' and s[7] == '-':
        try:
            y, m, d = int(s[0:4]), int(s[5:7]), int(s[8:10])
            suf = 'th' if 10 <= d % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(d % 10, 'th')
            return f"{MONTHS[m-1]} {d}{suf}, {y}"
        except (ValueError, IndexError):
            return s
    return s


def _emit(e, host):
    if host is not None:
        host.append(e); return e
    try:
        import anim
        return anim._add(**e)
    except Exception:
        return e


# sampled from ref4 t=9s rings / date: mean gold #CAA736 = (202, 167, 54)
RING_GOLD = (202, 167, 54)

RING_ORANGE = (210, 168, 48)  # measured ref4 f_0055 / dive t8.50 ring RGB ~ (202, 160, 50)
# Inner-arc median on f_0055 is ~(227, 177, 34); authored hotter so blur/composite lands there.
RING_ORANGE_INNER = (242, 176, 22)


def TargetRings(lon, lat, a, b, n=3, outer_px=450, stroke=8, col=None,
                spin_deg_s=20, expand=(20, 160), host=None, txt='rings',
                style='solid', dashes=8, gap_frac=0.30, col_inner=None,
                strokes=None, gap_fracs=None, core_px=None):
    e = dict(kind=KIND_RINGS, lon=float(lon), lat=float(lat), a=a, b=b,
             n=int(n), outer_px=int(outer_px), stroke=int(stroke),
             col=tuple(col or RING_GOLD), spin=float(spin_deg_s),
             expand=tuple(expand), txt=txt, layer='over',
             style=str(style or 'solid'), dashes=int(dashes),
             gap_frac=float(gap_frac),
             col_inner=tuple(col_inner) if col_inner is not None else None,
             strokes=tuple(int(s) for s in strokes) if strokes else None,
             gap_fracs=tuple(float(g) for g in gap_fracs) if gap_fracs else None,
             core_px=float(core_px) if core_px is not None else None)
    return _emit(e, host)


def draw_rings(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.35, 0.20)
    if al <= 0:
        return
    x, y = view(e['lon'], e['lat'])
    if not (-80 <= x <= W + 80 and -80 <= y <= H + 80):
        return
    n = max(2, int(e.get('n') or 3))
    outer = float(e.get('outer_px') or 360)
    # measured outer width ~360–420 px on the 1080 frame (f_0055)
    outer = max(240.0, min(480.0, outer))
    # recorded so the QC date-vs-ring gate measures the ring the renderer drew
    e['_ring_box'] = (x - outer / 2.0 - 4, y - outer / 2.0 - 4,
                      x + outer / 2.0 + 4, y + outer / 2.0 + 4)
    stroke = max(6, min(80, int(e.get('stroke') or 8)))
    col = e.get('col') or RING_GOLD
    exp0, exp1 = e.get('expand') or (20, 160)
    grow = ease(min(1.0, max(0.0, (t - e['a']) / 0.55)))
    spin = float(e.get('spin') or 20) * (t - e['a'])
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    bob = live_float(t, amp=2.0, period=2.8, seed=3)
    cx, cy = x, y + bob
    for i in range(n):
        frac = (i + 1) / n
        r = (exp0 + (outer / 2 - exp0) * grow) * frac
        r = max(8.0, r)
        use = col
        ci = e.get('col_inner')
        if ci and i < n - 1:
            use = ci
        rgba = (int(use[0]), int(use[1]), int(use[2]), int((220 - 28 * i) * al))
        style = e.get('style') or 'solid'
        strokes = e.get('strokes') or ()
        ring_stroke = int(strokes[i]) if i < len(strokes) else stroke
        ring_stroke = max(6, min(80, ring_stroke))
        if style == 'gapped':
            dashes = max(5, int(e.get('dashes') or 8))
            gaps = e.get('gap_fracs') or ()
            gap = float(gaps[i] if i < len(gaps) else (e.get('gap_frac') or 0.30))
            sweep = 360.0 / dashes
            arc = sweep * (1.0 - gap)
            phase = spin + i * 12.0
            bbox = [cx - r, cy - r, cx + r, cy + r]
            for k in range(dashes):
                a0 = phase + k * sweep
                d.arc(bbox, start=a0, end=a0 + arc, fill=rgba, width=ring_stroke)
        else:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=rgba, width=ring_stroke)
            # reticle ticks on the outer ring (solid style only)
            if i == n - 1:
                for k in range(4):
                    ang = math.radians(spin + k * 90)
                    x0 = cx + (r - 14) * math.cos(ang)
                    y0 = cy + (r - 14) * math.sin(ang)
                    x1 = cx + (r + 10) * math.cos(ang)
                    y1 = cy + (r + 10) * math.sin(ang)
                    d.line([(x0, y0), (x1, y1)], fill=rgba, width=stroke)
    # inner glow disc (core_px override for the solid centre of the street rings)
    core = float(e.get('core_px') if e.get('core_px') is not None else 18)
    glow = soft_disc(core * grow, (255, 200, 80), col, ring_w=3)
    paste(fr, glow, cx, cy, al * 0.85, 1.0)
    if stroke >= 12 or any(int(s) >= 12 for s in (e.get('strokes') or ())):
        ov = ov.filter(ImageFilter.GaussianBlur(radius=1.8))
    fr.alpha_composite(ov)


def Stamp(a, b, x=None, y=None, lon=None, lat=None, d=180, host=None, txt='no'):
    e = dict(kind=KIND_STAMP, a=a, b=b, x=x, y=y, lon=lon, lat=lat,
             d=int(d), txt=txt, layer='top')
    return _emit(e, host)


def draw_stamp(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    u = min(1.0, max(0.0, (t - e['a']) / 0.40))
    sc = spring(u) if u < 1 else 1.0
    al = min(1.0, u * 2)
    if e.get('lon') is not None:
        x, y = view(e['lon'], e['lat'])
        ddx, ddy = e.get('_chrome_dxy') or (0.0, 0.0)
        x, y = x + ddx, y + ddy
    else:
        x = e.get('x') if e.get('x') is not None else W / 2
        y = e.get('y') if e.get('y') is not None else H * 0.42
    y = y + live_float(t, amp=4.0, period=3.4, seed=1)
    D = max(160, min(200, int(e.get('d') or 180)))
    im = Image.new('RGBA', (D + 8, D + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    m = 4
    d.ellipse([m, m, D + m, D + m], outline=RED + (240,), width=14)
    # diagonal slash
    inset = 28
    d.line([(m + inset, m + inset), (m + D - inset, m + D - inset)],
           fill=RED + (240,), width=14)
    paste(fr, im, x, y, al, sc)


def CountGrid(a, b, n=24, cell=48, gap=10, col=None, origin=None, host=None, txt='count',
              icon=None, rows=None, cols=None, aspect=1.0, overlap=0):
    e = dict(kind=KIND_COUNT, a=a, b=b, n=int(n), cell=int(cell), gap=int(gap),
             col=tuple(col or GOLD), origin=origin or (W * 0.22, H * 0.38),
             txt=txt, layer='over', icon=icon, rows=rows, cols=cols,
             aspect=float(aspect or 1.0), overlap=int(overlap or 0))
    return _emit(e, host)


def _person(cell, col):
    im = Image.new('RGBA', (cell, cell), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fill = col + (255,)
    # flat silhouette: head + body (never a 3D person)
    hr = max(4, int(cell * 0.16))
    cx = cell / 2
    d.ellipse([cx - hr, 4, cx + hr, 4 + 2 * hr], fill=fill)
    body = [cx, 4 + 2 * hr + 1,
            cx + cell * 0.28, cell - 6,
            cx - cell * 0.28, cell - 6]
    d.polygon(body, fill=fill)
    return im


def draw_count(fr, view, e, t):
    # The element has a lifetime: a count grid that only checked its start kept
    # painting over every later beat (measured on the Inchon stills — the
    # 75,000-troop grid was still on screen during the tide beat at t=34.5 s).
    if t < e['a'] or t > float(e.get('b') if e.get('b') is not None else 1e9):
        return
    n = max(12, int(e.get('n') or 24))
    cell = max(28, min(80, int(e.get('cell') or 48)))
    gap = int(e['gap']) if e.get('gap') is not None else 10
    if e.get('cols') and e.get('rows'):
        cols, rows = int(e['cols']), int(e['rows'])
        n = cols * rows
    else:
        cols = int(math.ceil(math.sqrt(n * 0.75)))
        rows = int(math.ceil(n / cols))
    ox, oy = e.get('origin') or (W * 0.22, H * 0.38)
    stagger = 0.10
    icon = e.get('icon')
    spr = None
    if icon:
        ip = Path(icon)
        if not ip.is_file():
            ip = Path(ROOT) / icon
        if ip.is_file():
            raw = Image.open(ip).convert('RGBA')
            # Width fills the cell (packed, no dash-thin gap). Height follows
            # aspect so figures stay standing rather than square-squashed.
            fh = max(cell, int(round(cell * float(e.get('aspect') or 1.0))))
            spr = raw.resize((cell, fh), Image.LANCZOS)
    if spr is None:
        spr = _person(cell, e.get('col') or GOLD)
    for i in range(n):
        t0 = e['a'] + (i // cols) * stagger
        if t < t0:
            continue
        u = min(1.0, (t - t0) / 0.30)
        sc = spring(u)
        al = min(1.0, u * 1.8)
        c, r = i % cols, i // cols
        step_y = (spr.size[1] if spr is not None else cell) + gap - int(e.get('overlap') or 0)
        step_y = max(8, step_y)
        x = ox + c * (cell + gap)
        y = oy + r * step_y
        if not (e.get('cols') and e.get('rows')):
            if y + cell > 1500 or (x + cell > 990 and y > 880):
                continue
        paste(fr, spr, x, y, al, sc)


def Medallion(name, faction='japan', a=0, b=10, d=None, lon=None, lat=None,
              x=None, y=None, host=None, hero=False, shape='octagon'):
    dw = 0.25 * W if hero else 0.25 * W  # ref4 t=20s ~270 px (0.25 W)
    e = dict(kind=KIND_MEDAL, name=str(name), faction=faction, a=a, b=b,
             d=float(d or dw), lon=lon, lat=lat, x=x, y=y, hero=bool(hero),
             shape=shape or 'octagon', txt=name, layer='top')
    return _emit(e, host)


_FACTION_COL = {
    'japan': (161, 3, 18), 'red': (161, 3, 18),      # #A10312
    'ussr': (161, 162, 27), 'yellow': (161, 162, 27),
    'usa': (9, 109, 185), 'blue': (9, 109, 185),      # #096DB9
}

_PORTRAITS = {
    'hirohito': 'hirohito_dress_uniform.jpg',
    'truman': 'truman_loc_1945.jpg',
    'harry s. truman': 'truman_loc_1945.jpg',
    'harry truman': 'truman_loc_1945.jpg',
}


def _portrait_path(name):
    key = (name or '').lower().strip()
    fn = _PORTRAITS.get(key)
    if fn is None:
        for k, v in _PORTRAITS.items():
            if k in key or key in k:
                fn = v
                break
    if not fn:
        return None
    for base in (ROOT / 'assets' / 'portraits',
                 Path('/workspace/ggt_factory/assets/portraits'),
                 Path('/workspace/wt-ggt-factory/ggt_template/assets/portraits')):
        cand = base / fn
        if cand.is_file():
            return cand
    return None


def _octagon_pts(cx, cy, r):
    return [(cx + r * __import__('math').cos(__import__('math').radians(-90 + i * 45 + 22.5)),
             cy + r * __import__('math').sin(__import__('math').radians(-90 + i * 45 + 22.5)))
            for i in range(8)]


def _medallion_sprite(name, faction='japan', d=270, shape='octagon', style=None):
    """Octagon medallion. style='copy' uses a thicker faction-colored rim (ref4 t=20s);
    style='ours' uses a thin neutral grey border (house)."""
    from .style import current as _style
    style = style or _style()
    import math
    col = _FACTION_COL.get(faction, (161, 3, 18))
    src = _portrait_path(name)
    S = 4
    D = int(d * S)
    m = Image.new('L', (D, D), 0)
    md = ImageDraw.Draw(m)
    cx = cy = D / 2
    r = D * 0.485
    if shape != 'octagon':
        md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    else:
        md.polygon(_octagon_pts(cx, cy, r), fill=255)
    bg = Image.new('RGBA', (D, D), col + (255,))
    bg.putalpha(m)
    if src is not None:
        p = Image.open(src).convert('RGBA')
        if p.height > p.width * 1.1:
            p = p.crop((0, 0, p.width, int(p.height * 0.48)))
        side = min(p.width, p.height)
        left = (p.width - side) // 2
        top = max(0, int((p.height - side) * 0.02))
        if top + side > p.height:
            top = p.height - side
        p = p.crop((left, top, left + side, top + side)).resize((D, D), Image.LANCZOS)
        g = ImageOps.grayscale(p)
        p = Image.merge('RGBA', (g, g, g, Image.new('L', (D, D), 255)))
        p = ImageEnhance.Contrast(ImageEnhance.Brightness(p).enhance(1.08)).enhance(1.22)
        pl = Image.new('RGBA', (D, D))
        pl.paste(p, (0, 0))
        pl.putalpha(ImageChops.multiply(pl.getchannel('A'), m))
    else:
        # flat greyscale bust fallback (no photo)
        pl = Image.new('RGBA', (D, D), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pl)
        br = int(D * 0.18)
        pd.ellipse([D/2 - br, D*0.28 - br, D/2 + br, D*0.28 + br], fill=(230, 230, 230, 240))
        pd.polygon([(D*0.22, D*0.82), (D*0.78, D*0.82), (D*0.68, D*0.48), (D*0.32, D*0.48)],
                   fill=(210, 210, 210, 240))
        pl.putalpha(ImageChops.multiply(pl.getchannel('A'), m))
    ring = Image.new('RGBA', (D, D), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    if style == 'copy':
        grey = col + (255,)
        lip = (20, 20, 22, 210)
        tw = max(10, D // 20)
    else:
        grey = (145, 150, 158, 255)
        lip = (50, 52, 58, 210)
        tw = max(3, D // 60)
    if shape == 'octagon':
        pts2 = _octagon_pts(cx, cy, r)
        rd.line(pts2 + [pts2[0]], fill=lip, width=max(2, S))
        rd.line(pts2 + [pts2[0]], fill=grey, width=tw)
    else:
        rd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=lip, width=max(2, S))
        rd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=grey, width=tw)
    out = Image.new('RGBA', (D, D), (0, 0, 0, 0))
    out.alpha_composite(bg)
    out.alpha_composite(pl)
    out.alpha_composite(ring)
    out = out.resize((int(d), int(d)), Image.LANCZOS)
    mask = out.getchannel('A')
    pad = 18
    canvas = Image.new('RGBA', (int(d) + pad * 2, int(d) + pad * 2 + 42), (0, 0, 0, 0))
    sh = Image.new('RGBA', (int(d), int(d)), (0, 0, 0, 0))
    sh.putalpha(mask.point(lambda v: int(v * 0.40)))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), (pad + 4, pad + 6))
    canvas.alpha_composite(out, (pad, pad))
    if name:
        ft = font(max(18, int(d) // 11))
        bb = ft.getbbox(name)
        tw_, th = bb[2] - bb[0], bb[3] - bb[1]
        pw, ph = tw_ + 28, th + 14
        pill = Image.new('RGBA', (pw, ph), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pill)
        pd.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=ph // 2, fill=(18, 18, 22, 250))
        pd.text((pw / 2, ph / 2), name, font=ft, fill=(232, 200, 70, 255), anchor='mm')
        canvas.alpha_composite(pill, ((canvas.width - pw) // 2, pad + int(d) - ph // 2 - 2))
    box = canvas.getbbox()
    return canvas.crop(box) if box else canvas




# --- v10 medallion -----------------------------------------------------------
# 10/10 spec (2026-11-14 audit, see work/module_scorecard.md group 2):
#   octagon, rim 3% of D (thin), 1 px dark hairline outside and inside,
#   grayscale bust filling the disc (head at 8.5% D, shoulders cut by the
#   bottom edge), bottom name pill overlapping the frame, soft drop shadow.
MEDAL_V10_RIM = 0.030        # hairline inset as a fraction of D (ref4 reads ~3%)
MEDAL_V10_HAIRLINE = 1.0     # px at render size
MEDAL_V10_PILL_H = 0.150     # pill height / D
MEDAL_V10_PILL_Y = 0.470     # pill centre below the medallion centre / D
MEDAL_V10_PILL_W = 0.940     # pill width / D
MEDAL_V10_VIGNETTE = 0.16    # corner darkening
MEDAL_V10_BUST_CLIP = 0.545  # bust cut-off below the centre / D (hidden by the pill)
MEDAL_V10_BUST_HALF = 0.460  # bust side cut-off either side of the centre / D
_CROP_DOC = None
_CUT_CACHE = {}


def _cut_index():
    try:
        import json
        return json.loads((ROOT / 'assets' / 'portraits' / 'cut' / 'index.json').read_text())
    except Exception:
        return {}


def _portrait_cut(src_path):
    """Bust cut-out PNG for a portrait source, or None.

    `tools/cutout_portrait.py` writes `assets/portraits/cut/<stem>_cut.png` plus
    the head box as fractions of the cut image. Without that file the medallion
    falls back to the framed crop (visible photo rectangle — the stage-1 defect).
    """
    src_path = Path(src_path)
    key = src_path.name
    if key in _CUT_CACHE:
        return _CUT_CACHE[key]
    cut = src_path.parent / 'cut' / f'{src_path.stem}_cut.png'
    head = ((_cut_index().get('portraits') or {}).get(key) or {}).get('head')
    out = None
    if cut.is_file() and head:
        out = (Image.open(cut).convert('RGBA'), [float(v) for v in head])
    _CUT_CACHE[key] = out
    return out


def _bust_sprite(src_path, D, head_frac=None, head_top=None, head_cx=None):
    """Cut-out bust scaled so the head height / top clearance hit the v10 spec."""
    doc = _crop_doc()
    tgt = doc.get('targets') or {}
    head_frac = float(head_frac if head_frac is not None else tgt.get('head_frac', 0.55))
    head_top = float(head_top if head_top is not None else tgt.get('head_top', 0.13))
    head_cx = float(head_cx if head_cx is not None else tgt.get('head_cx', 0.50))
    got = _portrait_cut(src_path)
    if got is None:
        return None
    img, (hx0, hy0, hx1, hy1) = got
    hh = max(1.0, (hy1 - hy0) * img.height)
    sc = (head_frac * D) / hh
    w2 = max(2, int(round(img.width * sc)))
    h2 = max(2, int(round(img.height * sc)))
    im = img.resize((w2, h2), Image.LANCZOS)
    x = int(round(D * head_cx - (hx0 + hx1) / 2.0 * w2))
    y = int(round(head_top * D - hy0 * h2))
    canvas = Image.new('RGBA', (D, D), (0, 0, 0, 0))
    canvas.alpha_composite(im, (x, y))
    return canvas


def _bust_clip(D, shape='octagon'):
    """Mask for the bust: the octagon plus a small overflow below its bottom
    edge (ref4 lets the shoulders run past the field and the name pill covers
    the cut), so the silhouette — not a photo rectangle — meets the field."""
    S = 4
    m = Image.new('L', (D * S, D * S), 0)
    md = ImageDraw.Draw(m)
    cx = cy = D * S / 2.0
    r = D * S * 0.5 - S * 1.5
    if shape == 'circle':
        md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    else:
        md.polygon(_octagon_pts(cx, cy, r), fill=255)
    hw = MEDAL_V10_BUST_HALF * D * S
    yb = cy + MEDAL_V10_BUST_CLIP * D * S
    md.rectangle([cx - hw, cy, cx + hw, yb], fill=255)
    return m.resize((D, D), Image.LANCZOS)


def _medallion_sprite_v10(name, faction='japan', d=270, shape='octagon', style='v10'):
    """10/10 octagon medallion: crimson field, cut-out bust, thin rim, name pill.

    ref4 f_0121 construction: the faction colour is the **field** (not a rim
    band), the bust is a cut-out silhouette over it, a hairline traces the
    octagon, and the gold name pill overlaps the bottom edge.
    """
    d = int(d)
    S = 4
    D = d * S
    col = _FACTION_COL.get(faction, (161, 3, 18))
    cx = cy = D / 2.0
    r = D * 0.5 - S * 1.5
    shape = 'octagon' if shape not in ('circle',) else 'circle'

    def _sh(rr):
        m = Image.new('L', (D, D), 0)
        if shape == 'circle':
            ImageDraw.Draw(m).ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=255)
        else:
            ImageDraw.Draw(m).polygon(_octagon_pts(cx, cy, rr), fill=255)
        return m

    mask_out = _sh(r)
    canvas = Image.new('RGBA', (D, D), (0, 0, 0, 0))

    # 1. crimson field — a slight radial fall-off keeps it from reading flat
    field = Image.new('RGBA', (D, D), col + (255,))
    yy, xx = __import__('numpy').mgrid[0:D, 0:D]
    rad = __import__('numpy').sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (D * 0.5)
    shade = (0.86 + 0.14 * (1.0 - __import__('numpy').clip(rad, 0, 1))).astype('float32')
    arr = __import__('numpy').asarray(field).astype('float32')
    arr[:, :, :3] *= shade[:, :, None]
    field = Image.fromarray(arr.astype('uint8'), 'RGBA')
    field.putalpha(mask_out)
    canvas.alpha_composite(field)

    # 2. octagon hairline — under the bust so the shoulders cover the bottom
    # edge (ref4 f_0121). No inset line: it would cross the face as a scratch.
    hd = ImageDraw.Draw(canvas)
    hw = max(1, int(S))
    if shape == 'circle':
        hd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(10, 10, 12, 230), width=hw)
    else:
        pts = _octagon_pts(cx, cy, r)
        hd.line(pts + [pts[0]], fill=(10, 10, 12, 230), width=hw)

    # 3. bust: cut-out silhouette (falls back to the framed crop if missing)
    src = _portrait_path(name)
    plate = None
    if src is not None:
        plate = _bust_sprite(src, D)
    if plate is None and src is not None:
        plate = _portrait_plate(src, D, mask_out)
    if plate is None:
        plate = Image.new('RGBA', (D, D), (0, 0, 0, 0))
        pd = ImageDraw.Draw(plate)
        br = int(D * 0.17)
        pd.ellipse([cx - br, D * 0.27 - br, cx + br, D * 0.27 + br], fill=(232, 232, 232, 255))
        pd.polygon([(D * 0.20, D * 0.95), (D * 0.80, D * 0.95), (D * 0.70, D * 0.46),
                    (D * 0.30, D * 0.46)], fill=(214, 214, 214, 255))
        plate.putalpha(ImageChops.multiply(plate.getchannel('A'), mask_out))
    else:
        plate.putalpha(ImageChops.multiply(plate.getchannel('A'), _bust_clip(D, shape)))
    canvas.alpha_composite(plate)

    out = canvas.resize((d, d), Image.LANCZOS)

    # name pill, overlapping the bottom edge
    pill_w = int(d * MEDAL_V10_PILL_W)
    pill_h = int(d * MEDAL_V10_PILL_H)
    fs = max(14, int(pill_h * 0.66))
    ft = ImageFont.truetype(font_file(), fs)
    bb = ft.getbbox(name or '')
    tw_, th = bb[2] - bb[0], bb[3] - bb[1]
    # never let a long name stretch the pill past the disc: shrink the type
    while fs > 12 and tw_ > pill_w - int(pill_h * 0.55):
        fs -= 1
        ft = ImageFont.truetype(font_file(), fs)
        bb = ft.getbbox(name or '')
        tw_, th = bb[2] - bb[0], bb[3] - bb[1]
    pill = Image.new('RGBA', (pill_w, pill_h), (0, 0, 0, 0))
    pdw = ImageDraw.Draw(pill)
    pdw.rounded_rectangle([0, 0, pill_w - 1, pill_h - 1], radius=max(3, pill_h // 3),
                          fill=(12, 12, 16, 236), outline=(238, 204, 74, 190), width=max(1, pill_h // 26))
    pdw.text((pill_w / 2, pill_h / 2 + 1), name, font=ft, fill=(238, 204, 74, 255), anchor='mm')

    pad = max(10, int(d * 0.10))
    framed = Image.new('RGBA', (d + pad * 2, d + pad * 2), (0, 0, 0, 0))
    sh = Image.new('RGBA', (d, d), (0, 0, 0, 0))
    sh.putalpha(out.getchannel('A').point(lambda v: int(v * 0.45)))
    framed.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(3, int(d * 0.03)))),
                           (pad + int(d * 0.015), pad + int(d * 0.025)))
    framed.alpha_composite(out, (pad, pad))
    pill_y = int(pad + d / 2 + int(MEDAL_V10_PILL_Y * d) - pill_h // 2)
    framed.alpha_composite(pill, (pad + (d - pill_w) // 2, pill_y))
    box = framed.getbbox()
    return framed.crop(box) if box else framed


def _crop_doc():
    global _CROP_DOC
    if _CROP_DOC is None:
        try:
            import json
            _CROP_DOC = json.loads((ROOT / 'data' / 'medallion_crops.json').read_text())
        except Exception:
            _CROP_DOC = {'targets': {}, 'portraits': {}, 'fallback': {'band': [0.0, 0.42]}}
    return _CROP_DOC


def _bust_box(src, d, src_name=None):
    """Square source box whose content puts the head at the v10 framing."""
    doc = _crop_doc()
    tgt = doc.get('targets') or {}
    head_frac = float(tgt.get('head_frac', 0.50))
    head_top = float(tgt.get('head_top', 0.085))
    head_cx = float(tgt.get('head_cx', 0.50))
    spec = (doc.get('portraits') or {}).get(src_name or '')
    W_, H_ = src.size
    if spec and spec.get('head'):
        hx0, hy0, hx1, hy1 = [float(v) for v in spec['head']]
        head_h = max(1.0, (hy1 - hy0) * H_)
        scale = (head_frac * d) / head_h          # output px per source px
        side = d / scale                          # source px per side
        cx = (hx0 + hx1) / 2.0 * W_
        top = hy0 * H_ - (head_top * d) / scale
        left = cx - (head_cx * d) / scale
    else:
        fb = doc.get('fallback') or {}
        b0, b1 = fb.get('band', [0.0, 0.42])
        band_h = max(1.0, (b1 - b0) * H_)
        side = min(W_, band_h)
        left = (W_ - side) / 2.0
        top = b0 * H_
    left = max(0.0, min(left, W_ - side))
    top = max(0.0, min(top, H_ - side))
    return left, top, side


def _portrait_plate(src_path, d, shape_mask):
    """Grayscale bust, disc-masked, with a bottom scrim and edge vignette."""
    d = int(d)
    src = Image.open(src_path).convert('RGB')
    bx, by, side = _bust_box(src, d, Path(src_path).name)
    crop = src.crop((int(bx), int(by), int(bx + side), int(by + side))).resize((d, d), Image.LANCZOS)
    g = ImageOps.grayscale(crop)
    g = ImageEnhance.Contrast(ImageEnhance.Brightness(g).enhance(1.04)).enhance(1.16)
    plate = Image.merge('RGBA', (g, g, g, Image.new('L', (d, d), 255)))
    # bottom scrim so the name pill never sits on busy detail
    scrim = Image.new('L', (d, d), 0)
    sd = ImageDraw.Draw(scrim)
    for i in range(int(d * 0.34)):
        y = d - 1 - i
        sd.line([(0, y), (d, y)], fill=int(150 * (1 - i / max(1.0, d * 0.34)) ** 1.6))
    plate = Image.composite(Image.merge('RGBA', [Image.new('L', (d, d), 0)] * 3 +
                                        [scrim]), plate, scrim)
    # vignette: darken toward the framed edge
    vig = Image.new('L', (d, d), 0)
    vd = ImageDraw.Draw(vig)
    vd.rectangle([0, 0, d, d], fill=0)
    vd.ellipse([-d * 0.10, -d * 0.10, d * 1.10, d * 1.10], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(int(d * 0.08))).point(
        lambda v: int(v * MEDAL_V10_VIGNETTE))
    dark = Image.new('RGBA', (d, d), (0, 0, 0, 255))
    plate = Image.composite(Image.blend(plate, dark, 0.55), plate, vig)
    plate.putalpha(ImageChops.multiply(plate.getchannel('A'), shape_mask))
    return plate





def _medallion_bob_seed(name):
    """Stable stand-in for hash(name) % 9.

    builtin hash() is randomised per process (PYTHONHASHSEED), so the
    label t6.8 Hirohito/Truman medallions drifted by several pixels
    across otherwise identical renders. These two seeds recreate the
    approved aa69229 still (label_copy_t6.8.jpg). Other names fall
    back to crc32 so they stay deterministic too.
    """
    key = name or ''
    pinned = {
        'Hirohito': 8,
        'Harry S. Truman': 0,
    }
    if key in pinned:
        return pinned[key]
    import zlib
    return zlib.crc32(key.encode('utf-8')) % 9


def draw_medallion(fr, view, e, t):
    al, sc0 = env(t, e['a'], e['b'], 0.40, 0.20)
    if al <= 0:
        return
    u = min(1.0, max(0.0, (t - e['a']) / 0.40))
    sc = spring(u) * sc0
    if e.get('lon') is not None:
        x, y = view(e['lon'], e['lat'])
    else:
        x = e.get('x') if e.get('x') is not None else W * 0.32
        y = e.get('y') if e.get('y') is not None else H * 0.36
    y = y + live_float(t, amp=6.0, period=3.1, seed=_medallion_bob_seed(e.get('name') or ''))
    D = int(e.get('d') or 0.25 * W)
    D = max(int(0.22 * W), min(int(0.32 * W), D))
    cache = e.setdefault('_spr', {})
    from .style import current as _style
    st = e.get('style') or _style()
    key = (e.get('name'), e.get('faction'), D, e.get('shape') or 'octagon', st)
    im = cache.get(key)
    if im is None:
        if st in ('v10', 'ours'):
            # The house look *is* the ref4 medallion now: crimson field, cut-out
            # bust, thin rim. Leaving 'ours' on the old photo-crop sprite kept a
            # grey studio rectangle inside the octagon in every demo/story render
            # (measured on the Suez/Cape close shot). 'copy' stays frozen for
            # reference overlays.
            im = _medallion_sprite_v10(e.get('name') or '', e.get('faction') or 'japan',
                                       d=D, shape=e.get('shape') or 'octagon', style=st)
        else:
            im = _medallion_sprite(e.get('name') or '', e.get('faction') or 'japan',
                                   d=D, shape=e.get('shape') or 'octagon', style=st)
        cache[key] = im
    paste(fr, im, x, y, al, sc)



CAPTION_REVEAL_S = 0.25
PARTIAL_WORD_MAX_S = 0.20


def _word_reveal(raw, t, a, dur=CAPTION_REVEAL_S):
    """Word-by-word pop; the full phrase is visible within `dur` seconds."""
    parts = re.findall(r'\S+|\s+', str(raw or ''))
    words = [p for p in parts if p.strip()]
    n = len(words)
    if n == 0:
        return ''
    elapsed = max(0.0, float(t) - float(a))
    step = dur / max(n, 1)
    if elapsed >= dur - 1e-9:
        k = n
    else:
        k = min(n, 1 + int(elapsed / max(step, 1e-9)))
    shown, seen = [], 0
    for part in parts:
        if part.strip():
            seen += 1
            if seen > k:
                break
        shown.append(part)
    return ''.join(shown).rstrip()


def visible_caption_text(text, t, a, reveal='typewriter', reveal_s=0.55):
    """What KineticTrail would paint at time t. Never required to be a prefix
    of `text` for phrase-pop (it is the whole string)."""
    raw = str(text or '')
    if t < a:
        return ''
    mode = str(reveal or 'typewriter').lower()
    if mode in ('phrase', 'pop', 'full'):
        return raw
    if mode in ('words', 'word'):
        return _word_reveal(raw, t, a, CAPTION_REVEAL_S)
    u = ease(min(1.0, max(0.0, (t - a) / max(float(reveal_s), 1e-6))))
    n = max(1, int(len(raw) * u))
    return raw[:n]


def is_partial_word_shown(shown, full):
    """True when `shown` is a mid-word prefix of `full`."""
    shown = str(shown or '')
    full = str(full or '')
    if not shown or shown == full:
        return False
    if not full.startswith(shown):
        if full.startswith(shown.rstrip()):
            shown = shown.rstrip()
        else:
            return False
    if len(shown) >= len(full):
        return False
    prev, nxt = shown[-1], full[len(shown)]
    wordish = lambda c: c.isalnum() or c in "%–—'’"
    return wordish(prev) and wordish(nxt)


def KineticTrail(text, a, b, anchor=None, fs=40, col=None, host=None,
                 font_path=None, stroke=6, weight=None, fit_box=None,
                 shadow=None, lon=None, lat=None, dy=40, dxy=(0, 0), opacity=1.0,
                 reveal=None, highlights=None):
    e = dict(kind=KIND_KINETIC, text=str(text), a=a, b=b,
             anchor=anchor or (W / 2, H * 0.58), fs=int(fs),
             col=tuple(col or GOLD), txt=text, layer='top', chrome=True,
             font_path=font_path, stroke=int(stroke), weight=weight,
             shadow=shadow, opacity=float(opacity),
             reveal=str(reveal or 'typewriter'))
    if highlights:
        e['highlights'] = [(str(h[0]), tuple(h[1])) for h in highlights if h]
    if lon is not None and lat is not None:
        e['lon'] = float(lon)
        e['lat'] = float(lat)
        if dxy and tuple(dxy) != (0, 0):
            e['dxy'] = (float(dxy[0]), float(dxy[1]))
        else:
            e['dxy'] = (0.0, float(dy))
    if fit_box:
        e['fit_box'] = dict(fit_box)
    return _emit(e, host)



HOOK_RED = (255, 56, 56)


def _text_sprite_highlights(line, size=48, col=None, stroke=7, font_path=None,
                            weight=None, shadow=None, highlights=None):
    """Render a line, painting highlight substrings (e.g. hook '90%') in red."""
    col = tuple(col or GOLD)
    if not highlights:
        return text_sprite(line, size=size, col=col, stroke=stroke,
                           font_path=font_path, weight=weight, shadow=shadow)
    parts = [line]
    tags = [None]
    for token, hcol in highlights:
        nxt_p, nxt_t = [], []
        for part, tag in zip(parts, tags):
            if tag is not None or not token or token not in part:
                nxt_p.append(part); nxt_t.append(tag)
                continue
            left, right = part.split(token, 1)
            if left:
                nxt_p.append(left); nxt_t.append(None)
            nxt_p.append(token); nxt_t.append(tuple(hcol))
            if right:
                nxt_p.append(right); nxt_t.append(None)
        parts, tags = nxt_p, nxt_t
    sprites = []
    for part, tag in zip(parts, tags):
        if part == '':
            continue
        sprites.append(text_sprite(part, size=size, col=tag or col, stroke=stroke,
                                   font_path=font_path, weight=weight, shadow=shadow))
    if not sprites:
        return text_sprite(line, size=size, col=col, stroke=stroke,
                           font_path=font_path, weight=weight, shadow=shadow)
    if len(sprites) == 1:
        return sprites[0]
    gap = max(2, int(round(size * 0.04)))
    w = sum(sp.width for sp in sprites) + gap * (len(sprites) - 1)
    h = max(sp.height for sp in sprites)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    x = 0
    for sp in sprites:
        out.alpha_composite(sp, (x, (h - sp.height) // 2))
        x += sp.width + gap
    return out


def caption_lines(text, fs, max_w, font_path=None, weight=None, max_lines=2):
    """Wrap a caption to the safe width at a fixed size (ref4 keeps one/two lines).

    An eight-word story line at 80 px is ~1 500 px wide, so the frame cut it on
    both sides (measured on the Suez/Cape twist). Wrapping at word boundaries
    keeps the authored 72–88 px size and the safe area instead of shrinking the
    type into a caption nobody can read. A single word wider than the safe area
    is left alone (the caller then shrinks it).
    """
    words = [w for w in str(text or '').split() if w]
    if not words:
        return ['']
    def _w(s):
        spr = text_sprite(s, size=fs, col=WHITE, stroke=0,
                          font_path=font_path, weight=weight)
        return spr.width
    lines, cur = [], ''
    for w in words:
        trial = (cur + ' ' + w).strip()
        if cur and _w(trial) > max_w:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        # keep two lines: join the tail back on and let the caller shrink
        head = lines[:max_lines - 1]
        return head + [' '.join(lines[max_lines - 1:])]
    if len(lines) == 2 and len(lines[1].split()) == 1 and len(words) >= 3:
        # balance: a lone last word reads as a mistake ("Same map. New" /
        # "weights."), so split where the two lines come out closest.
        best = None
        for i in range(1, len(words)):
            l1, l2 = ' '.join(words[:i]), ' '.join(words[i:])
            wm = max(_w(l1), _w(l2))
            if wm <= max_w and (best is None or wm < best[0]):
                best = (wm, l1, l2)
        if best:
            lines = [best[1], best[2]]
    return lines


def draw_kinetic(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    raw = str(e.get('text') or '')
    multiline = '\n' in raw
    if not multiline:
        words = [w for w in raw.split() if w]
        if not (3 <= len(words) <= 8):
            # still draw; QC will flag if out of band
            pass
        text = ' '.join(words)
    else:
        text = '\n'.join(ln.strip() for ln in raw.split('\n'))
    shown = visible_caption_text(text, t, e['a'], reveal=e.get('reveal') or 'typewriter')
    if not shown:
        return
    fs = max(14, int(e.get('fs') or 40))
    _st = e.get('stroke')
    stroke = 6 if _st is None else int(_st)
    op = float(e.get('opacity') or 1.0)
    ax, ay = e.get('anchor') or (W / 2, H * 0.58)
    if e.get('lon') is not None and e.get('lat') is not None:
        px, py = view(e['lon'], e['lat'])
        dx, dy = e.get('dxy') or (0, 0)
        ax, ay = px + dx, py + dy
    # ours-mode CAPGAP: keep above the lower UI band. Copy must sit on the ref y.
    from .style import is_copy
    if not is_copy():
        ay = min(ay, 1288)
    if multiline and not (e.get('fit_box') and is_copy()):
        lines = [ln for ln in shown.split('\n')]
        sprites = []
        for line in lines:
            if line == '':
                continue
            spr = _text_sprite_highlights(line, size=fs, col=e.get('col') or GOLD, stroke=stroke,
                                          font_path=e.get('font_path'), weight=e.get('weight'),
                                          shadow=e.get('shadow'), highlights=e.get('highlights'))
            if op < 0.999:
                spr = spr.copy()
                spr.putalpha(spr.getchannel('A').point(lambda v, o=op: int(v * o)))
            sprites.append(spr)
        if not sprites:
            return
        gap = max(4, int(round(fs * 0.10)))
        total_h = sum(s.height for s in sprites) + gap * (len(sprites) - 1)
        y = ay - total_h / 2.0
        for spr in sprites:
            paste(fr, spr, ax, y + spr.height / 2.0, 1.0, 1.0)
            y += spr.height + gap
        return
    spr = text_sprite(shown.replace('\n', ' '), size=fs, col=e.get('col') or GOLD, stroke=stroke,
                      font_path=e.get('font_path'), weight=e.get('weight'),
                      shadow=e.get('shadow'))
    # wrap inside the safe area (a long line used to run off both frame edges)
    if not multiline and not e.get('fit_box'):
        from .core import SAFE_X0, SAFE_X1
        max_w = (SAFE_X1 - SAFE_X0) - 16
        if spr.width > max_w:
            lines = caption_lines(text, fs, max_w, font_path=e.get('font_path'),
                                  weight=e.get('weight'))
            if len(lines) > 1:
                joined = ' '.join(lines)
                L = len(shown.replace('\n', ' '))
                sprites, pos = [], 0
                for ln in lines:
                    take = ln[:max(0, min(len(ln), L - pos))]
                    pos += len(ln) + 1
                    if not take.strip():
                        continue
                    sprites.append(text_sprite(take, size=fs, col=e.get('col') or GOLD,
                                               stroke=stroke, font_path=e.get('font_path'),
                                               weight=e.get('weight'), shadow=e.get('shadow')))
                if sprites:
                    if op < 0.999:
                        sprites = [s.copy() for s in sprites]
                        for s in sprites:
                            s.putalpha(s.getchannel('A').point(lambda v, o=op: int(v * o)))
                    gap = max(4, int(round(fs * 0.14)))
                    total_h = sum(s.height for s in sprites) + gap * (len(sprites) - 1)
                    y = ay - total_h / 2.0
                    for s in sprites:
                        paste(fr, s, ax, y + s.height / 2.0, 1.0, 1.0)
                        y += s.height + gap
                    return
    if op < 0.999:
        spr = spr.copy()
        spr.putalpha(spr.getchannel('A').point(lambda v, o=op: int(v * o)))
    fit = e.get('fit_box')
    if fit and is_copy():
        arr = np.asarray(spr)
        lum = arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114
        ys, xs = np.where((arr[:, :, 3] > 16) & (lum > 180))
        if len(xs) >= 4:
            spr = spr.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
        tw = max(8, int(fit.get('w') or spr.size[0]))
        th = max(8, int(fit.get('h') or spr.size[1]))
        # Resize the bright fill to the measured ref cap-height (and width).
        # Drawing taller than the detector box made copy IoU overshoot; matching
        # cap-height directly keeps glyph proportions and the detected box.
        # Size to the measured box but keep AA so the glyph stays thin and
        # grey-white rather than a bold sticker. Ref ink is ~215–230, not 255.
        spr = spr.resize((tw, th), Image.Resampling.BICUBIC)
        # Keep measured grey-white RGB but raise ink alpha so descenders and
        # AA edges still clear the lum>205 detector after compositing on clouds.
        arr = np.asarray(spr).copy()
        a = arr[:, :, 3]
        arr[:, :, 3] = np.where(a > 24, np.full_like(a, 255), a)
        spr = Image.fromarray(arr, 'RGBA')
        ax = float(fit.get('cx') or ax)
        ay = float(fit.get('cy') or ay)
    paste(fr, spr, ax, ay, 1.0, 1.0)


def Caliper(a_ll, b_ll, text, a, b, fs=48, col=None, host=None):
    e = dict(kind=KIND_CALIPER, a_ll=tuple(a_ll), b_ll=tuple(b_ll),
             text=str(text), a=a, b=b, fs=int(fs),
             col=tuple(col or WHITE), txt=text, layer='over', figure=True)
    return _emit(e, host)


def draw_caliper(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.35, 0.20)
    if al <= 0:
        return
    x0, y0 = view(*e['a_ll'])
    x1, y1 = view(*e['b_ll'])
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    col = (e.get('col') or WHITE) + (int(230 * al),)
    d.line([(x0, y0), (x1, y1)], fill=col, width=4)
    # end ticks perpendicular
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    px, py = -dy / L * 14, dx / L * 14
    d.line([(x0 - px, y0 - py), (x0 + px, y0 + py)], fill=col, width=5)
    d.line([(x1 - px, y1 - py), (x1 + px, y1 + py)], fill=col, width=5)
    fr.alpha_composite(ov)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    # label-collision solver: try both sides, several offsets and along-shifts
    # so a wide "39 km" sprite cannot sit under the Hormuz node (half-width ~80 px)
    nx, ny = px / 14.0, py / 14.0  # unit perpendicular
    tx, ty = -ny, nx                 # unit tangent along the measuring line
    fs = max(42, int(e.get('fs') or 48))
    spr = text_sprite(str(e.get('text') or ''), size=fs, col=e.get('col') or WHITE, stroke=7)
    from .core import SAFE_X0, SAFE_Y0, SAFE_X1, SAFE_Y1
    from . import labels
    avoids = [list(b) for b in (e.get('avoid_boxes') or [])]
    avoid = e.get('avoid')
    if avoid:
        ax, ay = avoid
        avoids.append([ax - 40, ay - 40, ax + 40, ay + 40])
    min_off = int(spr.width / 2 + 48)
    offsets = sorted(set([min_off, min_off + 28, min_off + 56, min_off + 88,
                          min_off + 128, 110, 140, 180, 220]))
    shifts = [0, 40, -40, 80, -80, 120, -120]

    def _fits(box):
        if box[0] < SAFE_X0 or box[1] < SAFE_Y0 or box[2] > SAFE_X1 or box[3] > SAFE_Y1:
            return False
        for ob in avoids:
            if not (box[2] <= ob[0] or ob[2] <= box[0] or box[3] <= ob[1] or ob[3] <= box[1]):
                return False
        return True

    best = None
    best_key = None
    for side in (1, -1):
        for off in offsets:
            for sh in shifts:
                cx = mx + nx * off * side + tx * sh
                cy = my + ny * off * side + ty * sh
                box = [cx - spr.width / 2, cy - spr.height / 2,
                       cx + spr.width / 2, cy + spr.height / 2]
                if not _fits(box):
                    continue
                far = 0.0
                if avoid:
                    far = (cx - avoid[0]) ** 2 + (cy - avoid[1]) ** 2
                key = (off, abs(sh), -far)
                if best_key is None or key < best_key:
                    best_key = key
                    best = (cx, cy, box)
    if best is None:
        cx = min(max(mx, SAFE_X0 + spr.width / 2), SAFE_X1 - spr.width / 2)
        cy = min(max(my - min_off, SAFE_Y0 + spr.height / 2), SAFE_Y1 - spr.height / 2)
        box = [cx - spr.width / 2, cy - spr.height / 2,
               cx + spr.width / 2, cy + spr.height / 2]
        best = (cx, cy, box)
    mx, my, box = best
    labels.propose(str(e.get('text') or ''), mx, my, col=e.get('col') or WHITE,
                   size=fs, stroke=2, kind='caliper', priority=96,
                   ax=mx, ay=my, figure=True)
    e['_caliper_box'] = box
    e['_caliper_text'] = str(e.get('text') or '')


HERO_ARROW = (251, 215, 2)      # ref4 hero yellow, measured on f_0121 arrows
HERO_STROKE = 28                # px — QC band 26-30 (`HERO_STROKE`)
HERO_ARROW_SHADOW = dict(dx=6, dy=6, alpha=190, blur=1.2)   # 6 px offset, α≥180
HERO_HEAD_MULT = 2.2            # arrow head = 2.2× stroke
HERO_DRAW_S = 0.65              # draw-on spring, ≥0.6 s


def CurvedArrow(a_ll, b_ll, a, b, bulge=0.22, stroke=HERO_STROKE, col=None, host=None,
                txt='arrow', hero=True, shadow=None):
    """Hero tactical arrow (ref4 f_0121 / BATTLEFIELD_CONCEPT §B3).

    28 px saturated yellow stroke, 6 px α190 cast shadow, head at 2.2× the
    stroke, spring draw-on over 0.65 s. `hero=False` keeps the old thin
    secondary line for a two-arrow composition.
    """
    e = dict(kind=KIND_ARROW, a_ll=tuple(a_ll), b_ll=tuple(b_ll), a=a, b=b,
             bulge=float(bulge), stroke=int(stroke), col=tuple(col or (HERO_ARROW if hero else GOLD)),
             txt=txt, layer='over', hero=bool(hero),
             shadow=dict(shadow if shadow is not None else HERO_ARROW_SHADOW))
    return _emit(e, host)


def arrow_length_est(e):
    """Great-circle-ish length in px for the frame, from the projected ends."""
    return None


def arrow_area_px(e, view=None, pts=None):
    """Rasterised-ish area of the arrow glyph (stroke × length + head triangle).

    Used by QC (`FORCE_AREA`, ≥10 000 px²) and reported on the sheet. A
    view function may be passed; without one the geographic length is scaled
    by the mercator pixel size at the arrow's mid latitude.
    """
    if pts is None:
        if view is not None:
            pts = [view(*e['a_ll']), view(*e['b_ll'])]
        else:
            from .core import Cam, ppd_lat
            lat = (e['a_ll'][1] + e['b_ll'][1]) / 2.0
            k = 34.19 * ppd_lat(lat) / H
            dx = (e['b_ll'][0] - e['a_ll'][0]) * abs(__import__('math').cos(__import__('math').radians(lat)))
            dy = e['b_ll'][1] - e['a_ll'][1]
            pts = [(0, 0), (dx * 111.32 * 360 / 40075 * 4096 / 360 / k * 360 / 360,
                            -dy * 111.32 * 360 / 40075 * 4096 / 360 / k)] if False else [(0, 0), (0, 0)]
    L = math.hypot(pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]) * max(1.0, float(e.get('bulge') or 0.22) * 3.0)
    stroke = float(e.get('stroke') or HERO_STROKE)
    head = stroke * HERO_HEAD_MULT
    return int(round(stroke * L + 0.5 * head * head * 1.05))


def _bezier(p0, p1, p2, n=32):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        x = u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0]
        y = u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def draw_arrow(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.55, 0.20)
    if al <= 0:
        return
    p0 = view(*e['a_ll'])
    p2 = view(*e['b_ll'])
    dx, dy = p2[0] - p0[0], p2[1] - p0[1]
    L = math.hypot(dx, dy) or 1
    bulge = max(0.15, float(e.get('bulge') or 0.22))
    ctrl = (p0[0] + dx / 2 - dy / L * bulge * L,
            p0[1] + dy / 2 + dx / L * bulge * L)
    pts = _bezier(p0, ctrl, p2, n=40)
    # spring draw-on (≥0.6 s): overshoot-free ease-out cubic, then settle
    dur = max(HERO_DRAW_S, 0.6)
    u = min(1.0, max(0.0, (t - e['a']) / dur))
    draw_u = 1.0 - (1.0 - u) ** 3
    k = max(2, int(len(pts) * draw_u))
    Q = pts[:k]
    stroke = max(14, int(e.get('stroke') or HERO_STROKE))
    col = e.get('col') or HERO_ARROW
    sh = e.get('shadow') or {}
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    def _head(Qpts, width, fill):
        if len(Qpts) < 2:
            return
        hx, hy = Qpts[-1]
        tx, ty = Qpts[-2]
        vx, vy = hx - tx, hy - ty
        vL = math.hypot(vx, vy) or 1
        vx, vy = vx / vL, vy / vL
        hs = width * HERO_HEAD_MULT
        nxp, nyp = -vy, vx
        left = (hx - vx * hs + nxp * hs * 0.62, hy - vy * hs + nyp * hs * 0.62)
        right = (hx - vx * hs - nxp * hs * 0.62, hy - vy * hs - nyp * hs * 0.62)
        d.polygon([(hx + vx * hs * 0.25, hy + vy * hs * 0.25), left, right], fill=fill)

    if len(Q) >= 2:
        # 1. cast shadow: same path, 6 px offset, α≥180 (ref4 arrow has a hard
        #    drop shadow so yellow reads on both the teal sea and the red fill)
        if sh:
            off = [(x + float(sh.get('dx', 6)), y + float(sh.get('dy', 6))) for x, y in Q]
            shadow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            sd = ImageDraw.Draw(shadow)
            sd.line(off, fill=(0, 0, 0, int(min(255, max(180, float(sh.get('alpha', 190)))) * al)),
                    width=stroke + 2, joint='curve')
            _head(off, stroke, (0, 0, 0, int(min(255, max(180, float(sh.get('alpha', 190)))) * al)))
            if float(sh.get('blur', 0) or 0) > 0:
                shadow = shadow.filter(ImageFilter.GaussianBlur(float(sh.get('blur', 1.2))))
            fr.alpha_composite(shadow)
        # 2. body
        d.line(Q, fill=col + (int(240 * al),), width=stroke, joint='curve')
        _head(Q, stroke, col + (int(255 * al),))
        # 3. travelling pulse after draw-on
        if draw_u > 0.98:
            ph = ((t - e['a']) * 0.55) % 1.0
            ix = min(len(pts) - 1, int(ph * (len(pts) - 1)))
            px, py = pts[ix]
            d.ellipse([px - 9, py - 9, px + 9, py + 9], fill=WHITE + (int(190 * al),))
    fr.alpha_composite(ov)
    e['_area_px'] = arrow_area_px(e, pts=pts)


def ExplosionGlow(lon, lat, a, b, r=160, host=None, txt='explosion', look='photo'):
    """Photographic blast (ref4) or a crisp yellow-white core + orange halo (ref3)."""
    e = dict(kind=KIND_EXPLOSION, lon=float(lon), lat=float(lat), a=a, b=b,
             r=int(r), txt=txt, layer='over', look=str(look or 'photo'))
    return _emit(e, host)


HERO_PROP_W = (0.18, 0.22)     # hero prop width band, fraction of W (QC `PROP_SIZE`)
HERO_PROP_DEF = 0.20
BLAST_PLATES = ['explosion00.png', 'explosion03.png', 'explosion06.png', 'explosion08.png',
                'blackSmoke00.png', 'blackSmoke05.png', 'blackSmoke10.png',
                'blackSmoke15.png', 'blackSmoke20.png',
                'spark_01.png', 'spark_02.png', 'spark_03.png', 'fire_01.png', 'fire_02.png']


def CutoutProp(name, a, b, x=None, y=None, w=None, rot=0, host=None, txt='prop',
               yaw=0, hero=True, src=None, lon=None, lat=None):
    """A prop from the frozen library (`extrude` / `models3d` / photo cut-out).

    `name` is a keyword ('warship', 'carrier', 'tank', …) or an explicit file.
    The resolved file is recorded on the element so `ASSET_REUSE` and
    `qc.check_clip` can prove the beat used a library asset, never a hand-drawn
    placeholder. Hero props are 18–22 %W including their cast shadow
    (`CutoutProp w=520` was 48 %W — the stage-2 defect).
    """
    ww = float(w) if w else (HERO_PROP_DEF * W if hero else 0.12 * W)
    if hero:
        lo, hi = HERO_PROP_W[0] * W, HERO_PROP_W[1] * W
        ww = max(lo, min(hi, ww))
    e = dict(kind=KIND_PROP, name=str(name), a=a, b=b,
             lon=None if lon is None else float(lon),
             lat=None if lat is None else float(lat),
             x=None if x is None else float(x),
             y=None if y is None else float(y),
             w=int(round(ww)), rot=float(rot or 0), yaw=float(yaw or 0),
             hero=bool(hero), src=src, txt=txt, layer='over')
    return _emit(e, host)


def _resolve_prop(e):
    """(PIL image, info) for a prop element, from the frozen library."""
    name = e.get('name') or ''
    if e.get('src'):
        p = Path(str(e['src']))
        if not p.is_file():
            p = ROOT / str(e['src'])
        if p.is_file():
            return Image.open(p).convert('RGBA'), dict(path=str(p), family='explicit')
    try:
        from .asset_registry import resolve_prop
    except Exception:
        resolve_prop = None
    if resolve_prop is not None:
        hit = resolve_prop(name, yaw=e.get('yaw') or 0)
        if hit:
            if hit.get('family') == 'models3d':
                from .core import load_library_prop
                h = int(round(float(e.get('w') or 216) * 0.9))
                spr = load_library_prop(name, height=max(40, h), yaw=e.get('yaw') or 0)
                if spr is not None:
                    return spr, hit
            p = Path(hit['path'])
            if p.is_file():
                return Image.open(p).convert('RGBA'), hit
    # last resort: a file path as given
    p = Path(name)
    if not p.is_file():
        p = ROOT / 'assets' / 'icons' / 'props' / name
    if p.is_file():
        return Image.open(p).convert('RGBA'), dict(path=str(p), family='icons/props')
    return None, None


SKY_LIGHT = (-0.45, -1.0)      # unit vector toward the light (top-left)


def _ground_lum(fr, cx, cy, w, h):
    """Mean luminance of the map under a prop (before it is pasted)."""
    x0, y0 = int(max(0, cx - w * 0.6)), int(max(0, cy - h * 0.6))
    x1, y1 = int(min(fr.width, cx + w * 0.6)), int(min(fr.height, cy + h * 0.6))
    if x1 <= x0 or y1 <= y0:
        return 128.0
    arr = np.asarray(fr.convert('RGB').crop((x0, y0, x1, y1)), np.float32)
    return float(arr[:, :, 0].mean() * 0.299 + arr[:, :, 1].mean() * 0.587 +
                 arr[:, :, 2].mean() * 0.114)


def _project_silhouette(im, squash=0.46, shear=0.58, grow=1.06):
    """Body silhouette projected onto the ground plane (light from top-left).

    The earlier attempt squashed the whole sprite vertically, which on a 45°
    yaw prop smeared a horizontal blob that no longer followed the hull. An
    affine projection (shear down-right + vertical squash) keeps the shadow
    aligned with the body at any rotation.
    """
    w, h = im.size
    body = im.split()[-1].point(lambda v: 255 if v > 150 else 0)
    pad = int(w * 0.35)
    out_w, out_h = int(w * grow) + pad * 2, int(h * squash) + pad * 2
    # AFFINE maps output→input: x_in = (x_out - pad - shear*y_out) / grow,
    # y_in = (y_out - pad) / squash
    a = 1.0 / grow
    b = shear / grow
    d = 1.0 / squash
    data = (a, b, -pad / grow, 0.0, d, -pad / squash)
    return body.transform((out_w, out_h), Image.AFFINE, data,
                          resample=Image.BICUBIC, fillcolor=0), (pad, pad)


def _ground_shadow(im, dom='sea', strength=1.0, dark=True):
    """Cast + contact shadow for a prop (or a soft light pool on a dark plate)."""
    w, h = im.size
    body = im.split()[-1].point(lambda v: 255 if v > 150 else 0)
    if not dark:
        # On a night/blueprint plate a cast shadow is invisible; the reference
        # instead lifts the water right under the hull, so the prop sits in a
        # faint pool of light. Centred on the hull, no directional offset.
        pool = body.resize((max(2, int(w * 1.10)), max(4, int(h * 0.52))), Image.LANCZOS)
        pool = pool.filter(ImageFilter.GaussianBlur(max(4.0, w * 0.05)))
        lay = Image.new('RGBA', pool.size, (150, 172, 196, 255))
        lay.putalpha(pool.point(lambda v: int(v * 0.20 * strength)))
        return lay, (0, 0), None
    sil, (pad_x, pad_y) = _project_silhouette(im, squash=0.44 if dom == 'sea' else 0.55)
    sil = sil.filter(ImageFilter.GaussianBlur(max(3.0, w * 0.030)))
    lay = Image.new('RGBA', sil.size, (6, 8, 10, 255))
    lay.putalpha(sil.point(lambda v: int(v * 0.50 * strength)))
    # tight contact shadow: darker and right under the hull
    tight = body.resize((max(2, int(w * 0.76)), max(4, int(h * 0.16))), Image.LANCZOS)
    tight = tight.filter(ImageFilter.GaussianBlur(max(2.0, w * 0.016)))
    tlay = Image.new('RGBA', tight.size, (4, 5, 7, 255))
    tlay.putalpha(tight.point(lambda v: int(v * 0.62 * strength)))
    return lay, (pad_x, pad_y), tlay


def _rim_light(im, amount=0.30):
    """Thin top-left edge highlight so the cut-out reads as a lit 3D object."""
    a = im.split()[-1]
    er = a.filter(ImageFilter.MinFilter(5))
    edge = ImageChops.subtract(a, er)
    rim = ImageChops.offset(edge, 1, 1)
    out = im.copy()
    light = Image.new('RGBA', im.size, (255, 246, 226, 255))
    light.putalpha(rim.point(lambda v: int(v * amount)))
    out.alpha_composite(light)
    return out


def _water_reflection(im, strength=0.22):
    """A faint mirrored copy under the hull: the visual cue that it is *in* the sea."""
    w, h = im.size
    flip = im.transpose(Image.FLIP_TOP_BOTTOM)
    flip = flip.resize((max(2, w), max(2, int(h * 0.55))), Image.LANCZOS)
    flip = flip.filter(ImageFilter.GaussianBlur(max(2.0, w * 0.02)))
    a = flip.split()[-1].point(lambda v: int(v * strength))
    flip.putalpha(a)
    return flip


def draw_prop(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    u = min(1.0, max(0.0, (t - e['a']) / 0.40))
    al = min(1.0, u * 2.0)
    im, info = _resolve_prop(e)
    if im is None:
        return
    e['_prop'] = info
    # terrain domain: a warship on land / a tank in the sea is an error the eye
    # catches immediately (stage-2: carrir hugged Honshu, tank on the SW coast)
    dom = e.get('_domain')
    if dom is None:
        try:
            from .asset_registry import prop_domain
            dom = prop_domain(e.get('name') or '', (info or {}).get('path'))
        except Exception:
            dom = None
        e['_domain'] = dom
    if e.get('lon') is not None and e.get('lat') is not None:
        # a prop bound to a place on the map (spec: lon/lat), not a frame anchor;
        # a layout nudge arrives as a pixel delta so it survives the projection
        lon, lat = float(e['lon']), float(e['lat'])
        if dom in ('sea', 'land') and not e.get('_terrain_fixed'):
            try:
                from .asset_registry import snap_terrain
                slon, slat, moved = snap_terrain(lon, lat, dom)
                if moved and moved > 0:
                    lon, lat = slon, slat
                    e['lon'], e['lat'] = slon, slat
                    e['_terrain_snap_deg'] = round(float(moved), 3)
            except Exception:
                pass
        px, py = view(lon, lat)
        ddx, ddy = e.get('_chrome_dxy') or (0.0, 0.0)
        e['x'], e['y'] = float(px + ddx), float(py + ddy)
    else:
        e.setdefault('x', W * 0.72)
        e.setdefault('y', H * 0.58)
    rot = float(e.get('rot') or 0)
    if abs(rot) > 0.05:
        im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    # `w` must mean the prop's *body*, not its transparent plate: the models3d
    # renders are 512² with the model ~40 % of the frame, so a bank of 20 %W
    # drew a 9 %W ship (measured on pp_warship: ink 217/512 of the pasted box).
    body = im.split()[-1].point(lambda v: 255 if v > 18 else 0).getbbox()
    if body and (body[2] - body[0]) >= 8:
        im = im.crop(body)
    tw = max(40, int(e.get('w') or HERO_PROP_DEF * W))
    th = max(20, int(round(tw * im.size[1] / max(im.size[0], 1))))
    im = im.resize((tw, th), Image.LANCZOS)
    cx = float(e.get('x') or W * 0.72)
    cy = float(e.get('y') or H * 0.58)
    # ground the prop on the map: cast + contact shadow, a water reflection for
    # sea/air props, and a cool ambient tint sampled from the ground underneath.
    # (Was: no shadow at all for models3d props — the Diomede cargo ship read as
    # a sticker on the dark plate; photo cut-outs got one flat offset copy.)
    try:
        ground = _ground_lum(fr, cx, cy, tw, th)
        dark_ground = ground > 46.0
        sh_layer, (pad_x, pad_y), tight = _ground_shadow(
            im, dom=str(dom or 'sea'), dark=dark_ground)
        if dark_ground:
            paste(fr, sh_layer, cx + pad_x * 0.55, cy + th * 0.30 + pad_y * 0.2, al, 1.0)
            if tight is not None:
                paste(fr, tight, cx + tw * 0.06, cy + th * 0.40, al, 1.0)
        else:
            paste(fr, sh_layer, cx + pad_x, cy + th * 0.16 + pad_y, al, 1.0)
        if dom == 'sea':
            refl = _water_reflection(im, strength=0.12 if not dark_ground else 0.10)
            paste(fr, refl, cx, cy + th * 0.44, al, 1.0)
        im = _rim_light(im, amount=0.40 if not dark_ground else 0.24)
    except Exception:
        pass
    paste(fr, im, cx, cy, al, 1.0)
    e['_prop_box'] = (im.width, im.height)


# --------------------------------------------------------------------- ImpactFX
BLAST_MIN_D = 0.15          # impact diameter / W (QC `FORCE_BLAST`)


def ImpactFX(lon, lat, a, b, r=110, look='photo', host=None, txt='impact',
             flash=True, punch=1.0):
    """Photographic strike: assets/blasts multi-frame core + smoke, flash on the
    hit frame, shock ring. Fires **at** the verb (t0 = a), never after it.

    `r` is the fire-core radius; the core diameter is 2.4 r and must be ≥15 %W
    (r ≥ 68). A flat dot or a still sprite is blocked by `ASSET_REUSE`.
    """
    d_px = 2.4 * float(r)
    r = int(max(BLAST_MIN_D * W / 2.4, min(240, float(r))))
    e = dict(kind=KIND_EXPLOSION, lon=float(lon), lat=float(lat), a=a, b=b,
             r=int(r), d_px=int(round(2.4 * r)), txt=txt, layer='over',
             look=str(look or 'photo'), impact=True, flash=bool(flash),
             punch=float(punch), plates=list(BLAST_PLATES))
    return _emit(e, host)


_NOISE_CACHE = {}
_BLAST_CACHE = {}


def _fractal_noise(h, w, seed=1, octaves=4):
    key = (h, w, seed, octaves)
    hit = _NOISE_CACHE.get(key)
    if hit is not None:
        return hit
    rng = np.random.RandomState(seed)
    acc = np.zeros((h, w), np.float32)
    amp = 1.0
    tot = 0.0
    for o in range(octaves):
        step = 2 ** (octaves - 1 - o)
        sh, sw = max(2, h // step), max(2, w // step)
        base = rng.rand(sh, sw).astype(np.float32)
        im = Image.fromarray((base * 255).astype(np.uint8), 'L').resize((w, h), Image.BILINEAR)
        acc += np.asarray(im, np.float32) / 255.0 * amp
        tot += amp
        amp *= 0.55
    acc /= max(tot, 1e-6)
    _NOISE_CACHE[key] = acc
    return acc


def _blast_plate(name):
    """Load a vendored CC0 plate from assets/blasts (see LICENSES.md)."""
    cache = _BLAST_CACHE.setdefault('_files', {})
    if name in cache:
        return cache[name]
    path = Path(ROOT) / 'assets' / 'blasts' / name
    if not path.is_file():
        cache[name] = None
        return None
    im = Image.open(path).convert('RGBA')
    arr = np.asarray(im).copy()
    rgb = arr[:, :, :3].astype(np.float32)
    lum = rgb.max(axis=2)
    if float(arr[:, :, 3].mean()) > 250:
        # Kenney particle-pack plates are white/colour on opaque black
        arr[:, :, 3] = np.clip((lum - 14) * 1.65, 0, 255).astype(np.uint8)
    arr[:, :, 3][lum < 12] = 0
    cache[name] = Image.fromarray(arr, 'RGBA')
    return cache[name]


def _recolor_fire(im):
    """Push a plate toward orange-red (kill white-hot cores that read as glow-balls)."""
    arr = np.asarray(im, np.float32)
    rgb, a = arr[:, :, :3], arr[:, :, 3]
    # boost red, pull green/blue so yellow-white cores become orange-red
    out = np.empty_like(arr)
    out[:, :, 0] = np.clip(rgb[:, :, 0] * 1.08, 0, 255)
    out[:, :, 1] = np.clip(rgb[:, :, 1] * 0.62, 0, 255)
    out[:, :, 2] = np.clip(rgb[:, :, 2] * 0.22, 0, 255)
    out[:, :, 3] = a
    return Image.fromarray(out.astype(np.uint8), 'RGBA')


def photo_blast_sprite(r=160, phase=0.0, seed=0):
    """Ref4 mute_4.0 treatment: Kenney CC0 explosion + dark smoke + sparks,
    composited with an additive orange-red core (not a white glow-ball)."""
    r = max(48, min(240, int(r)))
    ph = int((phase * 6.0) % 6)
    key = ('plates', r, ph, seed)
    hit = _BLAST_CACHE.get(key)
    if hit is not None:
        return hit
    expl_names = ['explosion00.png', 'explosion03.png', 'explosion06.png', 'explosion08.png']
    smoke_names = ['blackSmoke00.png', 'blackSmoke05.png', 'blackSmoke10.png',
                   'blackSmoke15.png', 'blackSmoke20.png']
    spark_names = ['spark_01.png', 'spark_02.png', 'spark_03.png']
    fire_names = ['fire_01.png', 'fire_02.png']
    expl = _blast_plate(expl_names[(seed + ph) % len(expl_names)])
    smoke = _blast_plate(smoke_names[(seed + 2) % len(smoke_names)])
    smoke2 = _blast_plate(smoke_names[(seed + 4 + ph) % len(smoke_names)])
    fire = _blast_plate(fire_names[seed % len(fire_names)])
    spark = _blast_plate(spark_names[(seed + ph) % len(spark_names)])
    ext = 2.05
    s = int(r * 2 * ext) | 1
    cx = cy = s // 2
    canvas = Image.new('RGBA', (s, s), (0, 0, 0, 0))

    def _paste_scaled(src, scale, ox=0, oy=0, opacity=1.0):
        if src is None:
            return
        w = max(8, int(r * 2 * scale))
        im = src.resize((w, w), Image.LANCZOS)
        if opacity < 0.999:
            a = im.getchannel('A').point(lambda v: int(v * opacity))
            im.putalpha(a)
        canvas.alpha_composite(im, (int(cx - w / 2 + ox), int(cy - w / 2 + oy)))

    # 1. dark grey/black smoke plume (larger, lifted)
    if smoke is not None:
        _paste_scaled(smoke, 2.05, oy=-int(0.28 * r), opacity=0.82)
    if smoke2 is not None:
        _paste_scaled(smoke2, 1.55, ox=int(0.12 * r), oy=-int(0.42 * r), opacity=0.70)
    # 2. explosion plate, graded orange-red
    if expl is not None:
        _paste_scaled(_recolor_fire(expl), 1.55, oy=-int(0.08 * r), opacity=0.95)
    # 3. additive orange-red core (fire plate + procedural core, never white)
    core = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    if fire is not None:
        fw = max(8, int(r * 1.35))
        fim = _recolor_fire(fire.resize((fw, fw), Image.LANCZOS))
        core.alpha_composite(fim, (int(cx - fw / 2), int(cy - fw / 2 + 0.02 * r)))
    yy, xx = np.mgrid[0:s, 0:s]
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / float(max(r, 1))
    blob = np.clip((0.38 - dist) / 0.38, 0, 1) ** 1.15
    add = np.zeros((s, s, 4), np.float32)
    add[:, :, 0] = blob * 255
    add[:, :, 1] = blob * 78
    add[:, :, 2] = blob * 18
    add[:, :, 3] = blob * 200
    core = Image.alpha_composite(core, Image.fromarray(add.astype(np.uint8), 'RGBA'))
    canvas = Image.alpha_composite(canvas, core)
    # 4. sparks
    if spark is not None:
        rng = np.random.RandomState(seed + ph * 3)
        sw0 = max(10, int(r * 0.55))
        sim = spark.resize((sw0, sw0), Image.LANCZOS)
        sim = _recolor_fire(sim)
        for i in range(5):
            ang = rng.rand() * 2 * math.pi
            rad = (0.35 + 0.85 * rng.rand()) * r
            sw = max(8, int(sw0 * (0.45 + 0.7 * rng.rand())))
            piece = sim.resize((sw, sw), Image.BILINEAR)
            a = piece.getchannel('A').point(lambda v: int(v * (0.45 + 0.4 * rng.rand())))
            piece.putalpha(a)
            px = int(cx + math.cos(ang) * rad - sw / 2)
            py = int(cy + math.sin(ang) * rad - sw / 2 - 0.15 * r)
            canvas.alpha_composite(piece, (px, py))
    canvas = canvas.filter(ImageFilter.GaussianBlur(0.6))
    _BLAST_CACHE[key] = canvas
    return canvas



def _paste_additive(fr, spr, x, y, al=1.0):
    """Screen-blend a glow sprite so yellow-white cores stay additive."""
    if al <= 0 or spr is None:
        return
    s = spr
    if al < 0.999:
        s = s.copy()
        s.putalpha(s.getchannel('A').point(lambda v: int(v * al)))
    px, py = int(x - s.width / 2), int(y - s.height / 2)
    if px >= W or py >= H or px + s.width <= 0 or py + s.height <= 0:
        return
    # crop to frame
    sx0 = 0 if px >= 0 else -px
    sy0 = 0 if py >= 0 else -py
    dx0 = max(0, px)
    dy0 = max(0, py)
    sx1 = min(s.width, W - dx0 + sx0)
    sy1 = min(s.height, H - dy0 + sy0)
    if sx1 - sx0 < 2 or sy1 - sy0 < 2:
        return
    piece = np.asarray(s.crop((sx0, sy0, sx1, sy1))).astype(np.float32)
    box = (dx0, dy0, dx0 + (sx1 - sx0), dy0 + (sy1 - sy0))
    dst_im = fr.crop(box)
    dst = np.asarray(dst_im.convert('RGBA')).astype(np.float32)
    a = piece[:, :, 3:4] / 255.0
    # screen blend on rgb, then re-apply
    screen = 255.0 - (255.0 - dst[:, :, :3]) * (255.0 - piece[:, :, :3]) / 255.0
    out = dst[:, :, :3] * (1.0 - a) + screen * a
    dst[:, :, :3] = np.clip(out, 0, 255)
    fr.paste(Image.fromarray(dst.astype(np.uint8), 'RGBA'), (dx0, dy0))


def hot_blast_sprite(r=70, seed=0):
    """Crisp additive yellow-white core + orange halo (ref3 year t8)."""
    r = max(16, min(220, int(r)))
    key = ('hot', r, int(seed))
    hit = _BLAST_CACHE.get(key)
    if hit is not None:
        return hit
    ext = 2.8
    s = int(r * 2 * ext) | 1
    cx = cy = s // 2
    yy, xx = np.mgrid[0:s, 0:s]
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / float(max(r, 1))
    # Soft glow around a crisp yellow-white core (ref3 t8, ~5% W).
    halo = np.clip((1.85 - dist) / 1.85, 0, 1) ** 1.35
    core = np.clip((0.78 - dist) / 0.78, 0, 1) ** 0.70
    white = np.clip((0.36 - dist) / 0.36, 0, 1) ** 0.55
    add = np.zeros((s, s, 4), np.float32)
    add[:, :, 0] = np.clip(halo * 255 + core * 60 + white * 30, 0, 255)
    add[:, :, 1] = np.clip(halo * 120 + core * 220 + white * 50, 0, 255)
    add[:, :, 2] = np.clip(halo * 18 + core * 50 + white * 210, 0, 255)
    add[:, :, 3] = np.clip(halo * 180 + core * 110 + white * 60, 0, 255)
    # additive core is applied at paste-time by drawing on black then
    # compositing; keep a premultiplied-looking alpha so the core stays
    # yellow-white, not muddy.
    spr = Image.fromarray(add.astype(np.uint8), 'RGBA')
    # radial starburst rays (ref3 t8)
    rng = np.random.RandomState(int(seed) + 7)
    d = ImageDraw.Draw(spr)
    for i in range(16):
        ang = (i / 16.0) * 2 * math.pi + rng.rand() * 0.14
        length = r * (1.15 + 0.70 * rng.rand())
        half = max(2.0, r * 0.06)
        x1 = cx + math.cos(ang) * r * 0.18
        y1 = cy + math.sin(ang) * r * 0.18
        x2 = cx + math.cos(ang) * length
        y2 = cy + math.sin(ang) * length
        px = math.cos(ang + math.pi / 2) * half
        py = math.sin(ang + math.pi / 2) * half
        d.polygon([(x1 - px, y1 - py), (x1 + px, y1 + py), (x2, y2)],
                  fill=(255, 236, 170, int(200 + 40 * rng.rand())))
    for _ in range(8):
        ang = rng.rand() * 2 * math.pi
        rad = (0.25 + 0.7 * rng.rand()) * r
        pr = max(2, int(2 + rng.rand() * 3))
        px = int(cx + math.cos(ang) * rad)
        py = int(cy + math.sin(ang) * rad)
        d.ellipse([px - pr, py - pr, px + pr, py + pr],
                  fill=(255, 230, 140, int(160 + 80 * rng.rand())))
    _BLAST_CACHE[key] = spr
    return spr


def _recolor_glow(im):
    """Punchy bright yellow core, warm (not pink) halo — ref3 t8 dots."""
    arr = np.asarray(im, np.float32)
    rgb, a = arr[:, :, :3], arr[:, :, 3]
    lum = rgb.max(axis=2)
    tt = np.clip(lum / 255.0, 0, 1)
    core_w = np.clip((tt - 0.45) / 0.55, 0, 1)
    mid_w = np.clip((tt - 0.18) / 0.40, 0, 1) * (1.0 - core_w)
    rim_w = (np.clip((0.40 - tt) / 0.40, 0, 1) * (tt > 0.02).astype(np.float32))
    out = np.empty_like(arr)
    out[:, :, 0] = np.clip(core_w * 255 + mid_w * 255 + rim_w * 255, 0, 255)
    out[:, :, 1] = np.clip(core_w * 250 + mid_w * 210 + rim_w * 170, 0, 255)
    out[:, :, 2] = np.clip(core_w * 160 + mid_w * 80 + rim_w * 40, 0, 255)
    out[:, :, 3] = np.clip(a * 1.15, 0, 255)
    return Image.fromarray(out.astype(np.uint8), 'RGBA')


def glow_blast_sprite(r=54, seed=0):
    """Small photographed yellow-white glow + pinkish halo (Kenney CC0). No rays."""
    r = max(16, min(160, int(r)))
    key = ('glow', r, int(seed))
    hit = _BLAST_CACHE.get(key)
    if hit is not None:
        return hit
    fire = _blast_plate('fire_01.png')
    expl = _blast_plate('explosion03.png')
    ext = 2.15
    s = int(r * 2 * ext) | 1
    cx = cy = s // 2
    canvas = Image.new('RGBA', (s, s), (0, 0, 0, 0))

    def _paste_scaled(src, scale, opacity=1.0):
        if src is None:
            return
        w = max(8, int(r * 2 * scale))
        im = src.resize((w, w), Image.LANCZOS)
        if opacity < 0.999:
            a = im.getchannel('A').point(lambda v: int(v * opacity))
            im.putalpha(a)
        canvas.alpha_composite(im, (int(cx - w / 2), int(cy - w / 2)))

    if fire is not None:
        _paste_scaled(_recolor_glow(fire), 1.55, opacity=0.90)
    if expl is not None:
        _paste_scaled(_recolor_glow(expl), 1.05, opacity=0.95)
    yy, xx = np.mgrid[0:s, 0:s]
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / float(max(r, 1))
    # Hot yellow core ~4% W (diameter) with a warm halo. r is the core scale.
    halo = np.clip((1.55 - dist) / 1.55, 0, 1) ** 1.45
    core = np.clip((0.62 - dist) / 0.62, 0, 1) ** 0.60
    white = np.clip((0.28 - dist) / 0.28, 0, 1) ** 0.50
    add = np.zeros((s, s, 4), np.float32)
    add[:, :, 0] = np.clip(halo * 255 + core * 40 + white * 20, 0, 255)
    add[:, :, 1] = np.clip(halo * 190 + core * 240 + white * 40, 0, 255)
    add[:, :, 2] = np.clip(halo * 40 + core * 80 + white * 160, 0, 255)
    add[:, :, 3] = np.clip(halo * 170 + core * 120 + white * 70, 0, 255)
    canvas = Image.alpha_composite(canvas, Image.fromarray(add.astype(np.uint8), 'RGBA'))
    canvas = canvas.filter(ImageFilter.GaussianBlur(0.8))
    _BLAST_CACHE[key] = canvas
    return canvas


def draw_explosion(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    al, sc = env(t, e['a'], e['b'], 0.22, 0.20)
    if al <= 0:
        return
    x, y = view(e['lon'], e['lat'])
    look = str(e.get('look') or 'photo')
    if look in ('hot', 'glow'):
        r = max(16, min(220, int(e.get('r') or 70)))
        seed = int(abs(e.get('lon', 0) * 17 + e.get('lat', 0) * 31)) % 97
        spr = (glow_blast_sprite(r, seed=seed) if look == 'glow'
               else hot_blast_sprite(r, seed=seed))
        _paste_additive(fr, spr, x, y, al)
        return
    r = max(80, min(240, int(e.get('r') or 160)))
    phase = t - e['a']
    seed = int(abs(e.get('lon', 0) * 17 + e.get('lat', 0) * 31)) % 97
    if e.get('impact'):
        # hit frame: white-hot flash (0–3 frames) + expanding shock ring, so the
        # blast lands on the verb instead of fading in
        fu = min(1.0, max(0.0, (t - e['a']) / 0.16))
        if e.get('flash', True) and fu < 1.0:
            fl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            fd = ImageDraw.Draw(fl)
            fr_r = r * (1.6 + 1.4 * fu)
            fd.ellipse([x - fr_r, y - fr_r, x + fr_r, y + fr_r],
                       fill=(255, 236, 190, int(210 * (1 - fu))))
            fr.alpha_composite(fl)
        ru = min(1.0, max(0.0, (t - e['a']) / 0.55))
        if ru < 1.0:
            rr = r * (0.9 + 2.4 * ru)
            ring = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            rd = ImageDraw.Draw(ring)
            rd.ellipse([x - rr, y - rr, x + rr, y + rr],
                       outline=(255, 210, 150, int(190 * (1 - ru))), width=max(2, int(10 * (1 - ru)) + 2))
            fr.alpha_composite(ring)
    spr = photo_blast_sprite(r, phase=phase, seed=seed)
    paste(fr, spr, x, y, al, sc)


def RoadSign(a, b, top='GOOD CHOICE', bottom='BAD CHOICE', w=280,
             x=None, y=None, host=None, txt='road_sign'):
    """Two-panel choice sign copied from ref4 ~48s (yellow over crimson)."""
    e = dict(kind=KIND_ROADSIGN, a=a, b=b, top=str(top), bottom=str(bottom),
             w=int(w), x=x if x is not None else W * 0.78,
             y=y if y is not None else 980.0, txt=txt, layer='top', chrome=True)
    return _emit(e, host)


def _sign_text(text, max_w, fs, col):
    """Panel caption that actually fits: shrink until it clears `max_w`.

    Stroke 0 is deliberate — a 2 px INK stroke on the heavy display face fills
    the counters of O/D/C and the words read as one black blob on the yellow
    panel (stage-2 still defect). Contrast comes from the panel colour instead.
    """
    text = ' '.join(str(text or '').upper().split())[:18]
    fs = max(16, int(fs))
    spr = text_sprite(text, size=fs, col=col, stroke=0)
    while spr.width > max_w and fs > 15:
        fs -= 1
        spr = text_sprite(text, size=fs, col=col, stroke=0)
    return spr


def _road_sign_sprite(top, bottom, w=280):
    h = int(w * 0.78)
    pole_h = int(h * 0.32)
    canv = Image.new('RGBA', (w + 24, h + pole_h + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(canv)
    cx = (w + 24) // 2
    d.rectangle([cx - 6, h - 10, cx + 6, h + pole_h], fill=(200, 200, 205, 255))
    d.rounded_rectangle([10, 8, w + 12, h - 4], radius=16,
                        fill=(24, 24, 26, 255), outline=(230, 230, 230, 255), width=4)
    mid = 8 + (h - 12) // 2
    d.rounded_rectangle([16, 14, w + 6, mid - 4], radius=10, fill=(234, 196, 42, 255))
    d.rounded_rectangle([16, mid + 4, w + 6, h - 12], radius=10, fill=(163, 0, 2, 255))
    panel_w = (w + 6) - 16 - 34          # inner panel minus a 17 px side margin each
    fs = int(w * 0.115)
    ts = _sign_text(top, panel_w, fs, (18, 18, 20))
    bs = _sign_text(bottom, panel_w, fs, (255, 255, 255))
    paste(canv, ts, (w + 24) / 2, (14 + mid - 4) / 2, 1, 1)
    paste(canv, bs, (w + 24) / 2, (mid + 4 + h - 12) / 2, 1, 1)
    return canv


def draw_roadsign(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    al, sc = env(t, e['a'], e['b'], 0.18, 0.18)
    if al <= 0:
        return
    spr = _road_sign_sprite(e.get('top') or 'GOOD CHOICE',
                            e.get('bottom') or 'BAD CHOICE',
                            int(e.get('w') or 280))
    # a sign posted on the ground has a cast shadow and a couple of degrees of
    # tilt; pasted flat with a grey pole it read as a sticker on the sand plate
    tilt = float(e.get('rot') if e.get('rot') is not None else -3.0)
    if abs(tilt) > 0.1:
        spr = spr.rotate(tilt, expand=True, resample=Image.BICUBIC)
    sh = Image.new('RGBA', spr.size, (0, 0, 0, 0))
    sh.alpha_composite(spr)
    sh = sh.filter(ImageFilter.GaussianBlur(12))
    sh.putalpha(sh.getchannel('A').point(lambda v: int(v * 0.45)))
    paste(fr, sh, float(e.get('x') or W * 0.78) + 10,
          float(e.get('y') or 980) + 16, al, sc)
    paste(fr, spr, float(e.get('x') or W * 0.78), float(e.get('y') or 980), al, sc)



def _white_flag_sprite(d=90):
    """Plain white rectangular flag on a thin pole (ref4 Japan dive)."""
    d = max(50, int(d))
    w, h = int(d * 1.15), int(d * 1.45)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    pole_x = max(3, w // 10)
    dr.line([(pole_x, 2), (pole_x, h - 2)], fill=(230, 230, 228, 255), width=max(3, w // 18))
    fx0, fy0 = pole_x + 1, 4
    fx1, fy1 = w - 4, int(h * 0.52)
    dr.rectangle([fx0, fy0, fx1, fy1], fill=(248, 248, 246, 255), outline=(226, 226, 224, 255))
    return im


def FlagPin(lon, lat, a, b, faction='japan', h=50, host=None, txt=None):
    """Map pin: rising-sun disc for japan, solid disc for other factions (ref4 ~50px)."""
    e = dict(kind=KIND_FLAGPIN, lon=float(lon), lat=float(lat), a=a, b=b,
             faction=faction, h=int(h), txt=txt or f'flag:{faction}', layer='over')
    return _emit(e, host)


def draw_flagpin(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    from .boundary import rising_sun_pin, solid_pin, FACTION
    al, sc = env(t, e['a'], e['b'], 0.18, 0.16)
    if al <= 0:
        return
    x, y = view(e['lon'], e['lat'])
    y = y + live_float(t, amp=3.0, period=3.0, seed=5)
    d = max(40, min(70, int(e.get('h') or 50)))
    faction = (e.get('faction') or 'japan').lower()
    if faction in ('white', 'banner', 'blank'):
        spr = _white_flag_sprite(d)
    elif faction in ('japan', 'red'):
        spr = rising_sun_pin(d)
    else:
        spr = solid_pin(d, FACTION.get(faction, (200, 30, 30)))
    paste(fr, spr, x, y, al, sc)


def HatchZone(rings, a, b, col=None, spacing=22, width=4, host=None, txt='hatch',
              alpha=0.52):
    """Diagonal hatch clipped to a political ring (a printed fill, not a flag)."""
    e = dict(kind=KIND_HATCH, rings=rings, a=a, b=b,
             col=tuple(col or (163, 0, 2)), spacing=int(spacing), width=int(width),
             alpha=float(alpha), txt=txt, layer='under')
    return _emit(e, host)


def draw_hatch(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    from .core import project_path
    al, sc = env(t, e['a'], e['b'], 0.35, 0.25)
    if al <= 0:
        return
    mask = Image.new('L', fr.size, 0)
    md = ImageDraw.Draw(mask)
    for ring in (e.get('rings') or []):
        pts = project_path(view, ring)
        if len(pts) >= 3:
            md.polygon(pts, fill=255)
    ov = Image.new('RGBA', fr.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    col = tuple(e.get('col') or (163, 0, 2))
    sp = max(12, min(36, int(e.get('spacing') or 22)))
    ww = max(2, min(8, int(e.get('width') or 4)))
    fw, fh = fr.size
    for i in range(-fh, fw + fh, sp):
        d.line([(i, 0), (i + fh, fh)], fill=col + (int(255 * float(e.get('alpha') or 0.52)),), width=ww)
    r, g, b, a = ov.split()
    a = ImageChops.multiply(a, mask)
    ov = Image.merge('RGBA', (r, g, b, a))
    if al < 1:
        ov.putalpha(a.point(lambda p: int(p * al)))
    fr.alpha_composite(ov)


def ShapeDrop(rings, a, b, dx=200, dy=-280, col=None, alpha=0.88, host=None, txt='shape_drop'):
    """Detached filled country silhouette offset in screen space (ref shape-drop)."""
    e = dict(kind=KIND_SHAPEDROP, rings=rings, a=a, b=b,
             dx=int(dx), dy=int(dy), col=tuple(col or (163, 0, 2)),
             fill_alpha=float(alpha), txt=txt, layer='over')
    return _emit(e, host)


def draw_shapedrop(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    from .core import project_path
    al, sc = env(t, e['a'], e['b'], 0.28, 0.20)
    if al <= 0:
        return
    u = ease_out(min(1.0, max(0.0, (t - e['a']) / 0.55)))
    dx = int(e.get('dx') or 200) * u
    dy = int(e.get('dy') or -280) * u
    ov = Image.new('RGBA', fr.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    col = tuple(e.get('col') or (163, 0, 2))
    fa = float(e.get('fill_alpha') or 0.88)
    for ring in (e.get('rings') or []):
        pts = [(p[0] + dx, p[1] + dy) for p in project_path(view, ring)]
        if len(pts) >= 3:
            d.polygon(pts, fill=col + (int(230 * al * fa),))
            d.line(pts + [pts[0]], fill=(242, 238, 234) + (int(240 * al),), width=4)
    fr.alpha_composite(ov)


def InsetCard(title, rows, a, b, xy=None, host=None, txt='inset'):
    """Labeled inset card: title plus up to three name/figure rows (one figure each)."""
    clean = []
    for row in (rows or [])[:3]:
        if isinstance(row, (list, tuple)) and len(row) >= 2:
            clean.append((str(row[0]), str(row[1])))
    e = dict(kind=KIND_INSET, title=str(title or ''), rows=clean, a=a, b=b,
             xy=tuple(xy or (90, 240)), txt=txt, layer='top', chrome=True)
    return _emit(e, host)


def draw_inset(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    al, sc = env(t, e['a'], e['b'], 0.22, 0.18)
    if al <= 0:
        return
    rows = e.get('rows') or []
    w, h = 360, 70 + 52 * max(1, len(rows))
    card = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=18,
                        fill=(18, 18, 20, 220), outline=(202, 167, 54, 230), width=3)
    title = text_sprite(str(e.get('title') or '')[:18], size=28, col=(202, 167, 54), stroke=2)
    paste(card, title, w / 2, 28, 1, 1)
    for i, (name, fig) in enumerate(rows):
        y = 70 + i * 52
        ns = text_sprite(str(name)[:16], size=24, col=WHITE, stroke=2)
        fs = text_sprite(str(fig)[:10], size=24, col=(202, 167, 54), stroke=2)
        paste(card, ns, 110, y, 1, 1)
        paste(card, fs, w - 90, y, 1, 1)
    x, y = e.get('xy') or (90, 240)
    paste(fr, card, x + w / 2, y + h / 2, al, sc)


def StatPills(items, a, b, x=90, y0=240, host=None, txt='stat_pills'):
    """Up to three chrome pills on the left margin (word + one figure each)."""
    clean = []
    for row in (items or [])[:3]:
        if isinstance(row, dict):
            clean.append((str(row.get('label') or row.get('name') or ''),
                          str(row.get('value') or row.get('fig') or row.get('figure') or '')))
        elif isinstance(row, (list, tuple)) and len(row) >= 2:
            clean.append((str(row[0]), str(row[1])))
    e = dict(kind=KIND_STATPILLS, items=clean, a=a, b=b, x=float(x), y0=float(y0),
             txt=txt, layer='top', chrome=True)
    return _emit(e, host)


def draw_statpills(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    al, sc = env(t, e['a'], e['b'], 0.22, 0.18)
    if al <= 0:
        return
    x = float(e.get('x') or 90)
    y0 = float(e.get('y0') or 240)
    for i, (word, fig) in enumerate(e.get('items') or []):
        label = f"{word}  {fig}"
        spr = text_sprite(label[:22], size=28, col=WHITE, stroke=5)
        # pill backdrop
        pw, ph = spr.size[0] + 36, spr.size[1] + 18
        pill = Image.new('RGBA', (pw, ph), (0, 0, 0, 0))
        d = ImageDraw.Draw(pill)
        d.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=ph // 2,
                            fill=(20, 20, 22, 210), outline=(202, 167, 54, 200), width=2)
        paste(pill, spr, pw / 2, ph / 2, 1, 1)
        paste(fr, pill, x + pw / 2, y0 + i * (ph + 16), al, sc)



# --------------------------------------------------------------------------- #
# InsetDisc / TideGauge  (SHOT_GRAMMAR 18 — magnifier bubble; BATTLEFIELD §B8)
# --------------------------------------------------------------------------- #
INSET_D_BAND = (420, 520)      # px — QC `TIDE_GAUGE`
INSET_RING = (8, 12)           # px ring width


def InsetDisc(lon, lat, a, b, d=470, zoom=2.2, host=None, txt='inset_disc',
              ring=None, label=None, style='inset'):
    """Circular magnifier bubble over a point of the map.

    Copies the frame under the bubble at `zoom`, so it always matches the
    current grade/camera (no second basemap path). Ring 8–12 px, gold.
    """
    d = int(max(INSET_D_BAND[0], min(INSET_D_BAND[1], float(d))))
    e = dict(kind=KIND_INSET_DISC, lon=float(lon), lat=float(lat), a=a, b=b,
             d=int(d), zoom=float(zoom), ring=int(ring or 10), label=label,
             style=str(style), txt=txt, layer='top', chrome=True)
    return _emit(e, host)


def _disc_ring_sprite(d, ring=10):
    """The gold glass ring of a magnifier disc, as its own sprite.

    A 10 px gold line on dark sea reads as a hairline, so the ring is built
    from three contrast steps — a soft gold glow outside, a near-black
    hairline, the gold itself, then a bright inner lip — and it is pasted
    **after** content that fills the disc (the tide sheet) so nothing tints it.
    """
    S = 4
    D = int(d * S)
    ring_px = max(2, int(ring) * S)
    glow = Image.new('RGBA', (D, D), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([2, 2, D - 3, D - 3], outline=(238, 204, 74, 120), width=ring_px + 10)
    glow = glow.filter(ImageFilter.GaussianBlur(ring_px * 0.9))
    im = Image.new('RGBA', (D, D), (0, 0, 0, 0))
    im.alpha_composite(glow)
    dd = ImageDraw.Draw(im)
    dd.ellipse([1, 1, D - 2, D - 2], outline=(8, 10, 12, 215), width=max(3, ring_px // 2))
    dd.ellipse([ring_px // 2, ring_px // 2, D - 1 - ring_px // 2, D - 1 - ring_px // 2],
               outline=(240, 202, 62, 250), width=ring_px)
    dd.ellipse([ring_px, ring_px, D - 1 - ring_px, D - 1 - ring_px],
               outline=(255, 248, 220, 190), width=max(2, ring_px // 5))
    return im.resize((d, d), Image.LANCZOS)


def draw_inset_disc(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    # Fade over the element's own window. `env(t, a, a+0.30, ...)` treated the
    # 0.30 s fade-in as the element's lifetime, so every sample past a+0.30 s
    # returned alpha 0 and the disc (and its gold ring) was never painted —
    # the tide gauge showed only its water sheet + ticks on a bare sea.
    al, sc = env(t, e['a'], e['b'], 0.30, 0.25)
    if al <= 0:
        return
    d = int(e.get('d') or 470)
    D = int(d * 4)
    x, y = view(e['lon'], e['lat'])
    z = max(1.2, float(e.get('zoom') or 2.2))
    half = d / 2.0 / z
    box = (int(x - half), int(y - half), int(x + half), int(y + half))
    src = fr.crop(box).resize((D, D), Image.LANCZOS)
    src = ImageEnhance.Brightness(src).enhance(float(e.get('lift', 1.22)))
    src = ImageEnhance.Contrast(src).enhance(1.06)
    disc = Image.new('RGBA', (D, D), (0, 0, 0, 0))
    m = Image.new('L', (D, D), 0)
    ImageDraw.Draw(m).ellipse([0, 0, D - 1, D - 1], fill=255)
    disc.paste(src, (0, 0))
    disc.putalpha(m)
    # glass edge: inner shadow + ring
    disc = disc.resize((d, d), Image.LANCZOS)
    disc = Image.alpha_composite(disc, _disc_ring_sprite(d, int(e.get('ring') or 10)))
    paste(fr, disc, x, y, al, sc)
    lab = e.get('label')
    if lab:
        spr = text_sprite(str(lab), size=30, col=WHITE, stroke=5)
        paste(fr, spr, x, y + d / 2 - 26, al, 1.0)
    e['_box'] = (int(x - d / 2), int(y - d / 2), int(x + d / 2), int(y + d / 2))


def TideGauge(lon, lat, a, b, d=470, level=0.62, label='32 ft', host=None,
              txt='tide_gauge', col=None, zoom=2.4, lift=1.22, ring=10, rise=None):
    """Water-level gauge inside an InsetDisc (Wolmido mudflat, BATTLEFIELD §B8).

    Reuses one InsetDisc instead of a full-screen gauge: the disc is the
    magnifier, the tide is a rising semi-transparent sheet with a bright
    waterline and a graduated scale on the left of the disc.
    """
    d = int(max(INSET_D_BAND[0], min(INSET_D_BAND[1], float(d))))
    e = dict(kind='tide_gauge', lon=float(lon), lat=float(lat), a=a, b=b,
             d=int(d), zoom=float(zoom), ring=int(ring), label=str(label),
             lift=float(lift), style='tide', txt=txt, layer='top', chrome=True)
    e['level'] = float(level)
    e['water'] = tuple(col or (36, 120, 150))
    if rise is not None:      # seconds to reach `level`, then hold (still QA)
        e['rise'] = max(0.3, float(rise))
    return _emit(e, host)


def InsentDiscBase(lon, lat, a, b, d=470, zoom=2.2, host=None, txt='inset',
                   ring=None, label=None, style='inset'):
    d = int(max(INSET_D_BAND[0], min(INSET_D_BAND[1], float(d))))
    e = dict(kind=KIND_INSET_DISC, lon=float(lon), lat=float(lat), a=a, b=b,
             d=int(d), zoom=float(zoom), ring=int(ring or 10), label=label,
             style=str(style), txt=txt, layer='top', chrome=True)
    return _emit(e, host)


def draw_tide(fr, view, e, t):
    """InsetDisc + rising water sheet (the ref's "~3 hr window" beat)."""
    if t < e['a'] or t > e['b']:
        return
    # draw the disc first (same geometry as InsetDisc)
    draw_inset_disc(fr, view, dict(e, label=None), t)
    d = int(e.get('d') or 470)
    x, y = view(e['lon'], e['lat'])
    D = int(d * 4)
    u = min(1.0, max(0.0, (t - e['a']) / max(0.8, float(e.get('rise') or
                                                       (e['b'] - e['a']) * 0.75))))
    lvl = float(e.get('level') or 0.62) * u
    if lvl <= 0.01:
        return
    water = Image.new('RGBA', (D, D), (0, 0, 0, 0))
    wd = ImageDraw.Draw(water)
    ytop = int(D * (1.0 - lvl))
    # a flat sheet read as a coloured filter over the magnified map; the water
    # now deepens toward the bottom (depth) and keeps a bright meniscus line
    wcol = tuple(e.get('water') or (36, 120, 150))
    for i in range(D - ytop):
        uu = i / max(1, D - ytop)
        a = int(120 + 55 * uu)
        c = (int(wcol[0] * (1.0 - 0.25 * uu)), int(wcol[1] * (1.0 - 0.18 * uu)),
             int(min(255, wcol[2] * (1.0 + 0.10 * uu))))
        wd.line([(0, ytop + i), (D, ytop + i)], fill=c + (a,))
    wd.line([(0, ytop), (D, ytop)], fill=(206, 244, 255, 240), width=5)
    cut = Image.new('L', (D, D), 0)
    ImageDraw.Draw(cut).ellipse([0, 0, D - 1, D - 1], fill=255)
    water.putalpha(ImageChops.multiply(water.getchannel('A'), cut))
    water = water.resize((d, d), Image.LANCZOS)
    paste(fr, water, x, y, 1.0, 1.0)
    # graduated scale
    ticks = Image.new('RGBA', (d, d), (0, 0, 0, 0))
    td = ImageDraw.Draw(ticks)
    rr = d / 2 - 16
    for i in range(11):
        a0 = math.radians(150 + 240 * i / 10.0)
        x0 = d / 2 + math.cos(a0) * (rr - (18 if i % 5 == 0 else 11))
        y0 = d / 2 + math.sin(a0) * (rr - (18 if i % 5 == 0 else 11))
        x1 = d / 2 + math.cos(a0) * rr
        y1 = d / 2 + math.sin(a0) * rr
        td.line([(x0, y0), (x1, y1)], fill=(240, 230, 200, 220),
                width=4 if i % 5 == 0 else 2)
    paste(fr, ticks, x, y, 1.0, 1.0)
    # ring after the sheet: the tide tint otherwise washes the gold to olive
    paste(fr, _disc_ring_sprite(d, int(e.get('ring') or 10)), x, y, 1.0, 1.0)
    if e.get('label'):
        # the figure sat inside the disc in a heavy stroked sans and read as a
        # UI badge; it is now serif type above the dial with a soft shadow
        from paths import face_path as _fp
        face_path = _fp('playfair_black') or None
        spr = text_sprite(str(e['label']), size=max(44, int(d * 0.13)),
                          col=(255, 252, 242), stroke=0, font_path=face_path,
                          shadow=dict(dx=0, dy=4, blur=8, col=(0, 0, 0), alpha=200))
        paste(fr, spr, x, y - d * 0.30, 1.0, 1.0)
    e['_level_drawn'] = round(lvl, 3)
    e['_box'] = (int(x - d / 2), int(y - d / 2), int(x + d / 2), int(y + d / 2))


def ProhibitionStamp(a, b, x=None, y=None, d=200, host=None, txt='prohibition',
                     ring_px=18, label='PROHIBITED'):
    """ref4 f_0044 stamp: 180–220 px disc, 18 px red ring, gold caps label."""
    e = dict(kind=KIND_STAMP, a=a, b=b, x=x, y=y, d=int(d), ring_px=int(ring_px),
             label=str(label or 'PROHIBITED'), style='prohibition',
             txt=txt, layer='top')
    return _emit(e, host)


def Meridian(lon, a, b, col=None, stroke=6, dashed=False, host=None, txt='meridian'):
    """Gold historic meridian or dashed date-line (GGT Brazil t=10s / Diomede t=20s)."""
    e = dict(kind=KIND_MERIDIAN, lon=float(lon), a=a, b=b,
             col=tuple(col or RING_GOLD), stroke=int(stroke), dashed=bool(dashed),
             txt=txt, layer='over')
    return _emit(e, host)


def draw_meridian(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    al, sc = env(t, e['a'], e['b'], 0.25, 0.20)
    if al <= 0:
        return
    lon = float(e['lon'])
    pts = []
    lat = -80.0
    while lat <= 80.0:
        pts.append(view(lon, lat))
        lat += 1.5
    ov = Image.new('RGBA', fr.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    col = tuple(e.get('col') or RING_GOLD) + (int(230 * al),)
    w = max(3, min(10, int(e.get('stroke') or 6)))
    if e.get('dashed'):
        # break into short dashes
        on, off = 18, 12
        acc = 0.0
        draw = True
        for a, b in zip(pts, pts[1:]):
            seg = ((a[0]-b[0])**2 + (a[1]-b[1])**2) ** 0.5
            if draw:
                d.line([a, b], fill=col, width=w)
            acc += seg
            if draw and acc >= on:
                acc = 0; draw = False
            elif (not draw) and acc >= off:
                acc = 0; draw = True
    else:
        d.line(pts, fill=col, width=w)
    fr.alpha_composite(ov)



# ---------------------------------------------------------------------------
# Layered look: ColorGrade + CloudVignette (toggleable; not a separate basemap)
# Refs decompose as: normal mercator  +  grade  +  overlays  +  edge clouds.
# ---------------------------------------------------------------------------

try:  # host-resolved display faces (frozen host path first)
    from ..paths import montserrat as _montserrat, font_file
except Exception:
    from paths import montserrat as _montserrat, font_file
MONTSERRAT_BOLD = _montserrat('bold')

GRADE_PRESETS = {
    # GGT Brazil `_t8ujQL3xnY`: desaturated warm land, muted teal sea
    'brazil_warm': dict(saturation=0.34, contrast=0.94, brightness=1.04,
                        land_tint=(157, 149, 115), land_mix=0.78,
                        sea_tint=(93, 125, 127), sea_mix=0.74),
    # ref4 f_0025 mute: near-greyscale, darkened land and sea
    'ref4_mute': dict(saturation=0.14, contrast=1.06, brightness=0.58,
                      land_tint=(46, 48, 50), land_mix=0.42,
                      sea_tint=(26, 32, 38), sea_mix=0.48),
    # 6yqQ / GE-like: slight teal sea, otherwise close to raw satellite
    'ge_teal': dict(saturation=0.92, contrast=1.04, brightness=1.02,
                    land_tint=(0, 0, 0), land_mix=0.0,
                    sea_tint=(18, 70, 88), sea_mix=0.18),
    'identity': dict(saturation=1.0, contrast=1.0, brightness=1.0,
                     land_tint=(0, 0, 0), land_mix=0.0,
                     sea_tint=(0, 0, 0), sea_mix=0.0),
    # NASA BM greyscaled + hillshade (not the black ref4_mute crush)
    'grey_hill': dict(saturation=0.0, contrast=1.08, brightness=1.55,
                      land_tint=(168, 168, 170), land_mix=0.16,
                      sea_tint=(88, 90, 94), sea_mix=0.14, hillshade=True,
                      shade_floor=0.70),
    # ref4 f_0169: Esri-like satellite with a chartreuse land/sea grade.
    # Legal stand-in is BM+NE bathy (PD) plus this grade — never Esri tiles.
    'ref4_chartreuse': dict(saturation=1.12, contrast=1.08, brightness=1.06,
                            land_tint=(147, 148, 39), land_mix=0.78,
                            sea_tint=(32, 96, 128), sea_mix=0.22),
    # f_0055 street plate: slightly darker, closer to the ref's mean luma.
    'ref4_street': dict(saturation=0.94, contrast=1.12, brightness=0.90,
                        land_tint=(0, 0, 0), land_mix=0.0,
                        sea_tint=(0, 0, 0), sea_mix=0.0),
    # ref3 1979 year-counter: vivid satellite, slightly teal sea (Esri look,
    # legal stand-in BM+NE bathy or NE2, never Esri).
    'ref3_vivid': dict(saturation=1.05, contrast=1.08, brightness=1.04,
                       land_tint=(196, 164, 121), land_mix=0.08,
                       sea_tint=(34, 93, 102), sea_mix=0.16),
    # ---- v10 (2026-11-14 audit) -------------------------------------------
    # Measured ref4_dive_t1.0: sea #062C3F (6,44,63), land patch (63,86,39),
    # frame mean S 0.635 / V 0.384, p5 V 0.239 (never crushed to black).
    # The BM+NE-bathy plate already ships a deep-teal sea with bathymetry,
    # so this preset only has to protect that hue and lift land chroma.
    'ref4_natural': dict(saturation=1.05, contrast=1.06, brightness=0.95,
                         land_tint=(45, 68, 28), land_mix=0.62, land_colorize=True,
                         sea_tint=(22, 58, 76), sea_mix=0.28),
}

CLOUD_PRESETS = {
    # Brazil: thick billowy cumulus around a clear oval (coverage ~60-70%)
    'brazil_puff': dict(density=1.12, softness=0.42, color=(67, 79, 94),
                        window=(0.50, 0.40, 0.40, 0.24), drift=5.5, alpha=0.97,
                        target_coverage=0.65, lit=(76, 88, 103), belly=(58, 69, 85),
                        puff_cells=4.0, puff_px=133.0),
    'brazil_edge': dict(density=1.12, softness=0.42, color=(67, 79, 94),
                        window=(0.50, 0.40, 0.40, 0.24), drift=5.5, alpha=0.97,
                        target_coverage=0.65, lit=(76, 88, 103), belly=(58, 69, 85),
                        puff_cells=4.0, puff_px=133.0),
    'light_edge': dict(density=0.55, softness=0.50, color=(48, 56, 68),
                       window=(0.50, 0.44, 0.52, 0.38), drift=4.0, alpha=0.50,
                       target_coverage=0.22, lit=(150, 156, 166), belly=(30, 36, 46)),
}


def ColorGrade(preset='brazil_warm', a=0, b=10, host=None, **override):
    """Recolor the current frame (land/sea separately). Apply FIRST, layer='grade'."""
    e = dict(kind=KIND_GRADE, preset=str(preset), a=a, b=b, layer='grade',
             txt=f'grade:{preset}')
    for k in ('saturation', 'contrast', 'brightness', 'land_mix', 'sea_mix',
              'land_tint', 'sea_tint', 'shade_floor', 'land_lab', 'sea_lab',
              'desaturate_land', 'land_shoulder', 'land_colorize'):
        if k in override:
            e[k] = override[k]
    return _emit(e, host)


def CloudVignette(preset='brazil_edge', a=0, b=10, host=None, **override):
    """Drifting cloud/fog around the frame edge. Apply LAST among map layers."""
    e = dict(kind=KIND_CLOUDS, preset=str(preset), a=a, b=b, layer='clouds',
             txt=f'clouds:{preset}')
    e.update({k: override[k] for k in override})
    return _emit(e, host)


def BasemapStyle(style='satellite', a=0, b=10, host=None, **override):
    """Selectable basemap preset: parchment | satellite | clean_vector | mute.

    Parchment is situational (history / exploration), not the default.
    Clouds and ColorGrade stay independent — this only replaces the map body.
    Episodes pick a style per story beat; unknown/omitted → satellite.
    """
    from .basemap_style import default_basemap_for
    style = default_basemap_for(style, fallback='satellite')
    e = dict(kind=KIND_BASEMAP, style=style, a=a, b=b, layer='grade',
             txt=f'basemap:{style}')
    e.update({k: override[k] for k in override})
    return _emit(e, host)


def ParchmentBasemap(a=0, b=10, host=None, **override):
    """Back-compat wrapper. Prefer BasemapStyle('parchment', ...)."""
    return BasemapStyle('parchment', a=a, b=b, host=host, **override)


def draw_parchment(fr, view, e, t):
    al, _ = env(t, e['a'], e['b'], 0.05, 0.05)
    if al <= 0:
        return
    from .basemap_style import paint_parchment
    kw = dict(
        land_rgb=tuple(e.get('land_rgb') or (157, 149, 115)),
        sea_rgb=tuple(e.get('sea_rgb') or (93, 125, 127)),
        coast_rgb=tuple(e.get('coast_rgb') or (112, 108, 82)),
        coast_w=int(e.get('coast_w') if e.get('coast_w') is not None else 2),
        res=str(e.get('res') or '50m'),
        simplify_deg=float(e.get('simplify_deg') or 0.0),
        relief=float(e.get('relief') if e.get('relief') is not None else 0.26),
        coast_smooth_px=float(e.get('coast_smooth_px') or 0.0),
        coast_smooth_method=str(e.get('coast_smooth_method') or 'offset'),
    )
    # These were previously dropped, so the NE2 crop stayed pale cream
    # instead of reaching the measured warmer tan.
    if e.get('land_mix') is not None:
        kw['land_mix'] = float(e['land_mix'])
    if e.get('sea_mix') is not None:
        kw['sea_mix'] = float(e['sea_mix'])
    if e.get('sat') is not None:
        kw['sat'] = float(e['sat'])
    if e.get('contrast') is not None:
        kw['contrast'] = float(e['contrast'])
    if e.get('brightness') is not None:
        kw['brightness'] = float(e['brightness'])
    paint_parchment(fr, view, **kw)


def draw_basemap(fr, view, e, t):
    al, _ = env(t, e['a'], e['b'], 0.05, 0.05)
    if al <= 0:
        return
    from .basemap_style import paint_basemap
    style = e.get('style') or 'satellite'
    keys = ('land_rgb', 'sea_rgb', 'coast_rgb', 'coast_w', 'res', 'simplify_deg',
            'relief', 'variant', 'sat', 'contrast', 'brightness', 'land_mix', 'sea_mix',
            'coast_smooth_px', 'coast_smooth_method')
    kw = {k: e[k] for k in keys if k in e and e[k] is not None}
    paint_basemap(fr, view, style=style, **kw)


def draw_grade(fr, view, e, t):
    al, _ = env(t, e['a'], e['b'], 0.12, 0.12)
    if al <= 0:
        return
    preset = dict(GRADE_PRESETS.get(e.get('preset') or 'identity') or GRADE_PRESETS['identity'])
    for k in ('saturation', 'contrast', 'brightness', 'land_mix', 'sea_mix',
              'land_tint', 'sea_tint', 'shade_floor', 'land_colorize'):
        if e.get(k) is not None:
            preset[k] = e[k]
    arr = np.asarray(fr)
    rgb = arr[:, :, :3].astype(np.float32)
    lum = rgb[:, :, 0] * 0.299 + rgb[:, :, 1] * 0.587 + rgb[:, :, 2] * 0.114
    sat = float(preset['saturation'])
    rgb = lum[:, :, None] + (rgb - lum[:, :, None]) * sat
    ocean = None
    try:
        from .searoute import screen_ocean_mask
        raw = screen_ocean_mask(view, scale=0.4)
        ocean = np.asarray(Image.fromarray((np.asarray(raw).astype(np.uint8) * 255), 'L')
                           .resize((W, H), Image.BILINEAR)) > 127
    except Exception:
        ocean = None
    if ocean is not None:
        lt = np.array(preset.get('land_tint') or (0, 0, 0), np.float32)
        st = np.array(preset.get('sea_tint') or (0, 0, 0), np.float32)
        lm, sm = float(preset.get('land_mix') or 0), float(preset.get('sea_mix') or 0)
        land = ~ocean
        if lm > 0:
            if preset.get('land_colorize'):
                # Tint with the terrain's own luminance so relief survives
                # (a flat linear mix turned Asia into one lime field).
                ll = lum[land]
                ref_l = float(np.mean(ll)) or 1.0
                ratio = np.clip(ll / ref_l, 0.35, 1.9)[:, None]
                tinted = lt[None, :] * ratio
                rgb[land] = rgb[land] * (1.0 - lm) + tinted * lm
            else:
                rgb[land] = rgb[land] * (1.0 - lm) + lt * lm
        if sm > 0:
            rgb[ocean] = rgb[ocean] * (1.0 - sm) + st * sm
    rgb = (rgb - 127.5) * float(preset['contrast']) + 127.5
    rgb *= float(preset['brightness'])
    if preset.get('hillshade'):
        # shade from the satellite's own luminance gradients (BM-encoded relief)
        gy, gx = np.gradient(lum.astype(np.float32))
        shade = (-0.55 * gx + 0.80 * gy)
        shade = shade - float(np.mean(shade))
        sstd = float(np.std(shade)) or 1.0
        floor = float(preset.get('shade_floor') or 0.52)
        shade = np.clip(0.62 + 0.48 * (shade / (2.4 * sstd)), floor, 1.22)
        rgb = rgb * shade[:, :, None]
    knee = e.get('land_shoulder')
    if knee and ocean is not None:
        # Highlight shoulder on land: bright desert (>200) next to dark lakes
        # reads as stray white text and fights the white labels/captions.
        k = float(knee)
        l2 = rgb[:, :, 0] * 0.299 + rgb[:, :, 1] * 0.587 + rgb[:, :, 2] * 0.114
        hi = (~ocean) & (l2 > k)
        if hi.any():
            tgt = k + (l2[hi] - k) * 0.35
            rgb[hi] = rgb[hi] * (tgt / np.maximum(l2[hi], 1e-3))[:, None]
    rgb = np.clip(rgb, 0, 255)
    if al < 0.999:
        orig = arr[:, :, :3].astype(np.float32)
        rgb = orig * (1.0 - al) + rgb * al
    out = arr.copy()
    out[:, :, :3] = rgb.astype(np.uint8)
    fr.paste(Image.fromarray(out))
    land_lab = e.get('land_lab')
    sea_lab = e.get('sea_lab')
    if land_lab or sea_lab:
        try:
            from .searoute import screen_ocean_mask
            from .boundary import _apply_lab_match
            raw = screen_ocean_mask(view, scale=0.5)
            ocean = np.asarray(Image.fromarray(
                (np.asarray(raw).astype(np.uint8) * 255), 'L'
            ).resize((W, H), Image.BILINEAR)) > 127
            if e.get('desaturate_land'):
                import cv2 as _cv2
                arr = np.asarray(fr).copy()
                lab = _cv2.cvtColor(arr[:, :, :3], _cv2.COLOR_RGB2LAB)
                land = ~ocean
                lab[land, 1] = 128
                lab[land, 2] = 128
                arr[:, :, :3] = _cv2.cvtColor(lab, _cv2.COLOR_LAB2RGB)
                fr.paste(Image.fromarray(arr))
            if land_lab:
                _apply_lab_match(fr, ~ocean, land_lab.get('mean'), land_lab.get('std'))
            if sea_lab:
                _apply_lab_match(fr, ocean, sea_lab.get('mean'), sea_lab.get('std'))
        except Exception:
            pass


def _value_noise_field(h, w, cells_y, seed, ox=0.0, oy=0.0):
    """Smooth value noise via bilinear resize of a low-res random grid."""
    rng = np.random.RandomState(int(seed) % (2 ** 31 - 1))
    cells_y = max(2, int(cells_y))
    cells_x = max(2, int(round(cells_y * w / max(h, 1))))
    pad = 6
    grid = rng.rand(cells_y + pad, cells_x + pad).astype(np.float32)
    scale_y = h / float(cells_y)
    scale_x = w / float(cells_x)
    big = Image.fromarray((grid * 255.0).astype(np.uint8), 'L').resize(
        (max(w + 8, int((cells_x + pad) * scale_x)),
         max(h + 8, int((cells_y + pad) * scale_y))),
        Image.BILINEAR)
    arr = np.asarray(big, np.float32) / 255.0
    px = int(abs(ox)) % max(1, arr.shape[1] - w)
    py = int(abs(oy)) % max(1, arr.shape[0] - h)
    return arr[py:py + h, px:px + w]


def _billow_field(h, w, seed, t, base_cells=4.5, octaves=6, drift=5.0):
    """Multi-octave billow: rounded puffs (1 - |2n-1|), not grainy fBm fog."""
    acc = np.zeros((h, w), np.float32)
    tot = 0.0
    amp = 1.0
    cells = float(base_cells)
    for o in range(int(octaves)):
        n = _value_noise_field(
            h, w, max(2, int(round(cells))), seed + 17 * o + 3,
            ox=t * drift * (1.1 + 0.35 * o),
            oy=t * drift * (0.62 + 0.22 * o))
        puff = 1.0 - np.abs(n * 2.0 - 1.0)
        puff = np.power(np.clip(puff, 0.0, 1.0), 1.45)
        acc += puff * amp
        tot += amp
        amp *= 0.52
        cells *= 2.05
    if tot > 0:
        acc /= tot
    return acc


def _warp_billow(h, w, seed, t, base_cells=4.5, octaves=6, drift=5.0):
    # Pad so domain-warp lookup never clips at the frame edge. Clipping
    # flattened the top ~15% into a hard horizontal band (y≈150–350).
    pad = max(12, int(round(0.18 * max(h, w))))
    hp, wp = h + 2 * pad, w + 2 * pad
    wx = _billow_field(hp, wp, seed + 41, t * 0.55, base_cells=3.0, octaves=3, drift=drift * 0.55)
    wy = _billow_field(hp, wp, seed + 73, t * 0.55, base_cells=3.2, octaves=3, drift=drift * 0.70)
    base = _billow_field(hp, wp, seed, t, base_cells=base_cells, octaves=octaves, drift=drift)
    sl = (slice(pad, pad + h), slice(pad, pad + w))
    y = np.arange(h, dtype=np.float32)[:, None] + pad + (wy[sl] - 0.5) * (0.10 * h)
    x = np.arange(w, dtype=np.float32)[None, :] + pad + (wx[sl] - 0.5) * (0.10 * w)
    yi = np.clip(np.rint(y).astype(np.int32), 0, hp - 1)
    xi = np.clip(np.rint(x).astype(np.int32), 0, wp - 1)
    return base[yi, xi]


def _shade_puffs(density, lit, belly):
    """Lit rims / dark valleys from contrast-stretched puff height.

    Pixel gradients of large billow cells are tiny, so a world-space normal
    collapses to a constant. Stretch the height field to 0–1 and use it as
    the main shade, with a scaled gradient for a rim highlight.
    """
    lo, hi = np.percentile(density, [10, 90])
    n = np.clip((density - float(lo)) / max(float(hi - lo), 1e-3), 0.0, 1.0)
    # Isolate mounds: only peaks go bright, valleys stay near belly.
    # Soft rims — a large gy gain turned billows into plastic ridges.
    peak = np.power(n, 1.15)
    gy, gx = np.gradient(n)
    rim = np.clip(gy * 3.2 - gx * 1.4, -0.14, 0.24)
    shade = np.clip(0.08 + 0.84 * peak + rim, 0.0, 1.0)
    rgb = np.empty(density.shape + (3,), np.float32)
    lit = np.asarray(lit, np.float32)
    belly = np.asarray(belly, np.float32)
    for i in range(3):
        rgb[:, :, i] = belly[i] + (lit[i] - belly[i]) * shade
    return rgb


def _window_cover(h, w, window, softness=0.35, irreg=None):
    cx, cy, rx, ry = window
    ys = (np.arange(h) + 0.5) / h
    xs = (np.arange(w) + 0.5) / w
    xx, yy = np.meshgrid(xs, ys)
    ell = ((xx - cx) / max(float(rx), 1e-3)) ** 2 + ((yy - cy) / max(float(ry), 1e-3)) ** 2
    if irreg is not None:
        # puff the clear-oval boundary so it is not a hard geometric ellipse
        ell = ell / np.clip(0.62 + 0.78 * (irreg - 0.5), 0.38, 1.45)
    soft = max(float(softness), 0.08)
    edge = np.clip((ell - 0.62) / soft, 0.0, 1.0)
    edge = edge * edge * (3.0 - 2.0 * edge)
    return np.clip(edge, 0.0, 1.0), ell


def _chaikin(pts, rounds=5):
    """Corner-cutting so long polygon chords become a smooth loop."""
    pts = [(float(x), float(y)) for x, y in pts]
    if len(pts) < 3:
        return pts
    for _ in range(int(rounds)):
        out = []
        n = len(pts)
        for i in range(n):
            p = pts[i]
            q = pts[(i + 1) % n]
            out.append((0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]))
            out.append((0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1]))
        pts = out
    return pts


def _contour_cover(h, w, contour, softness=0.35, irreg=None, hole_inset=0.0, top_margin=0.0):
    """Soft organic cloud cover = 1 outside a blob fitted to the contour.

    Straight simplify-chords (t25 top-left diagonal, boxy hole band) are
    rounded by Chaikin smoothing, a large open/close, and a noisy signed
    distance so the hole reads as a puffy blob, not a polygon.
    """
    mask = Image.new('L', (w, h), 0)
    pts = []
    tm = float(top_margin or 0.0)
    for p in contour:
        if not p:
            continue
        px, py = float(p[0]), float(p[1])
        if tm > 0:
            # Rounded lid: a flat top-chord (t30 Alaska/Canada) is pushed
            # down to an arch so cloud closes over the frame edge.
            edge = abs(px - 0.50) / 0.50
            y_floor = tm + 0.04 * edge * edge
            py = max(py, y_floor)
        pts.append((px * w, py * h))
    if len(pts) >= 3:
        pts = _chaikin(pts, rounds=5)
        ImageDraw.Draw(mask).polygon(pts, fill=255)
    # Large rounding, then a heavy blur+rethreshold so long simplify-chords
    # (t25 top-left diagonal, boxy hole band) collapse into an oval blob.
    k = 41
    mask = mask.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.MinFilter(k))
    mask = mask.filter(ImageFilter.MinFilter(k)).filter(ImageFilter.MaxFilter(k))
    arr = np.asarray(mask, np.float32) / 255.0
    try:
        from scipy.ndimage import distance_transform_edt, gaussian_filter
        arr = gaussian_filter(arr, sigma=52.0)
        arr = (arr > 0.42).astype(np.float32)
        inside = arr > 0.5
        if inside.any() and (~inside).any():
            sdf = distance_transform_edt(inside) - distance_transform_edt(~inside)
            if irreg is not None:
                wobble = gaussian_filter(np.asarray(irreg, np.float32) - 0.5, sigma=36.0)
                sdf = sdf + wobble * 22.0
            inset = float(hole_inset or 0.0)
            if inset:
                sdf = sdf - inset
            fade = max(12.0, float(softness) * h * 0.10)
            arr = 1.0 / (1.0 + np.exp(-sdf / fade))
    except Exception:
        rad = max(10.0, float(softness) * h * 0.16)
        arr = np.asarray(mask.filter(ImageFilter.GaussianBlur(radius=rad)), np.float32) / 255.0
        if irreg is not None:
            arr = np.clip(arr + (irreg - 0.5) * 0.22, 0.0, 1.0)
    cover = 1.0 - arr
    if tm > 0:
        # Opaque cloud caps in the top-left and top-right (ref t30 above
        # Alaska/Canada) without pushing the hole centre down onto land.
        ys = (np.arange(h) + 0.5) / float(h)
        xs = (np.arange(w) + 0.5) / float(w)
        xx, yy = np.meshgrid(xs, ys)
        left = np.exp(-((xx - 0.0) / 0.22) ** 2 - (yy / 0.07) ** 2)
        right = np.exp(-((xx - 1.0) / 0.26) ** 2 - (yy / 0.08) ** 2)
        cover = np.clip(cover + np.clip(left + right, 0.0, 1.0) * 0.55, 0.0, 1.0)
    return np.clip(cover, 0.0, 1.0)



_PHOTO_CACHE = {}


def _load_cloud_photo(path, crop):
    key = (str(path), tuple(crop))
    if key in _PHOTO_CACHE:
        return _PHOTO_CACHE[key]
    if not path.is_file():
        return None
    im = Image.open(path).convert('RGB')
    w, h = im.size
    x0, y0, x1, y1 = crop
    box = (int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h))
    if box[2] - box[0] < 32 or box[3] - box[1] < 32:
        return None
    arr = np.asarray(im.crop(box), np.float32)
    _PHOTO_CACHE[key] = arr
    return arr


def _mirror_tile(arr, h, w, ox=0, oy=0):
    """Fill (h, w) by mirroring `arr` so seams do not form a grid."""
    src = arr
    if src.ndim == 2:
        src = src[:, :, None]
    th, tw = src.shape[:2]
    reps_y = int(np.ceil((h + th) / th)) + 1
    reps_x = int(np.ceil((w + tw) / tw)) + 1
    rows = []
    for i in range(reps_y):
        band = src if (i % 2 == 0) else src[::-1]
        tiles = []
        for j in range(reps_x):
            tiles.append(band if (j % 2 == 0) else band[:, ::-1])
        rows.append(np.concatenate(tiles, axis=1))
    big = np.concatenate(rows, axis=0)
    y0 = int(oy) % th
    x0 = int(ox) % tw
    out = big[y0:y0 + h, x0:x0 + w]
    if arr.ndim == 2:
        return out[:, :, 0]
    return out


def _rotate_place(lum, h, w, rng):
    """Random rotation + offset crop without black wedges or a tiled grid.

    A mirror mosaic large enough to cover (h, w) after rotation; vacated
    corners are filled by neighbouring tiles. The crop stays in the
    centre third when the mosaic is big enough.
    """
    src = np.asarray(lum, np.float32)
    if src.ndim != 2:
        src = src[:, :, 0]
    sh, sw = src.shape[:2]
    # Enough tiles that a centre-third crop still covers the dest, even
    # for a wide short plate (e.g. a sky-cropped 16:9 deck).
    reps_y = max(3, int(np.ceil((3.0 * h) / max(sh, 1))) + 1)
    reps_x = max(3, int(np.ceil((3.0 * w) / max(sw, 1))) + 1)
    rows = []
    for i in range(reps_y):
        band = src if (i % 2 == 0) else src[::-1]
        tiles = [band if (j % 2 == 0) else band[:, ::-1] for j in range(reps_x)]
        rows.append(np.concatenate(tiles, axis=1))
    mosaic = np.concatenate(rows, axis=0)
    im = Image.fromarray(np.clip(mosaic, 0, 255).astype(np.uint8), 'L')
    ang = float(rng.uniform(0.0, 360.0))
    rot = im.rotate(ang, resample=Image.BILINEAR, expand=False)
    ra = np.asarray(rot, np.float32)
    mh, mw = ra.shape[:2]
    y0_min, y0_max = mh // 3, max(mh // 3, 2 * mh // 3 - h)
    x0_min, x0_max = mw // 3, max(mw // 3, 2 * mw // 3 - w)
    oy = int(rng.randint(y0_min, y0_max + 1)) if y0_max > y0_min else max(0, (mh - h) // 2)
    ox = int(rng.randint(x0_min, x0_max + 1)) if x0_max > x0_min else max(0, (mw - w) // 2)
    out = ra[oy:oy + h, ox:ox + w]
    if out.shape != (h, w):
        tiled = np.pad(out, ((0, max(0, h - out.shape[0])), (0, max(0, w - out.shape[1]))), mode='reflect')
        out = tiled[:h, :w]
    return out


def _cloud_video_catalog():
    """Vendored commercial-OK video plates (extracted frames) under assets/clouds/.

    CapCut/AE map edits typically overlay a stock 'sea of clouds' /
    'aerial clouds from above' clip. We use a Pexels-licensed equivalent,
    sampled across time so the deck slowly billows. See LICENSES.md.
    Never load QA/refs or extracted ref plates.
    """
    root = ROOT / 'assets' / 'clouds'
    return [
        # Pexels 38883211 — packed cauliflower cumulus (lit tops, dark crevices).
        # Frames cropped to the densest heap band (y 0.40–0.74 of the clip).
        (root / 'pexels_38883211', (0.0, 0.0, 1.0, 1.0), 240.0, 1.0),
    ]


def _cloud_photo_catalog():
    """Still-photo fallback if video frames are missing. No NOAA popcorn mix."""
    root = ROOT / 'assets' / 'clouds'
    return [
        (root / 'pexels_aerial_164172.jpg', (0.0, 0.40, 1.0, 1.0), 95.0, 1.0),
    ]


def _sample_plate_lum(path, crop, u):
    """Luminance of a still, or a time-interpolated video-frame pair."""
    frames = []
    if path.is_dir():
        frames = sorted(path.glob('f*.jpg')) + sorted(path.glob('f*.png'))
    if frames:
        n = len(frames)
        x = (float(u) % 1.0) * max(n - 1, 0)
        i0 = int(np.floor(x))
        i1 = min(i0 + 1, n - 1)
        frac = float(x - i0)
        a = _load_cloud_photo(frames[i0], crop)
        b = _load_cloud_photo(frames[i1], crop) if i1 != i0 else a
        if a is None:
            arr = b
        elif b is None:
            arr = a
        else:
            arr = a * (1.0 - frac) + b * frac
    else:
        arr = _load_cloud_photo(path, crop)
    if arr is None:
        return None
    return (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]).astype(np.float32)


def _place_plate(lum, h, w, puff_px, native_puff, rng):
    scale = float(puff_px) / max(float(native_puff), 1.0)
    nh = max(32, int(round(lum.shape[0] * scale)))
    nw = max(32, int(round(lum.shape[1] * scale)))
    small = np.asarray(
        Image.fromarray(np.clip(lum, 0, 255).astype(np.uint8), 'L').resize((nw, nh), Image.BILINEAR),
        np.float32)
    return _rotate_place(small, h, w, rng)


def _billow_bandpass(n, w):
    """Band-pass at the puff scale: wavelengths ~W/12 to W/6 (working-res w)."""
    from scipy.ndimage import gaussian_filter
    # working w is half of the full frame, so W_full/12 ≡ w/6, W_full/6 ≡ w/3.
    sig_hi = max(4.0, (w / 6.0) / 2.8)
    sig_lo = max(sig_hi + 1.0, (w / 3.0) / 2.8)
    return gaussian_filter(n, sig_hi) - gaussian_filter(n, sig_lo)


def _dense_mosaic(lum, h, w, puff_px, native_puff, rng, n_patches=3):
    """Several rotated placements, blended by local contrast so no patch stays flat."""
    from scipy.ndimage import uniform_filter
    patches, weights = [], []
    for _ in range(int(n_patches)):
        p = _place_plate(lum, h, w, puff_px, native_puff, rng)
        mu = uniform_filter(p, 21)
        var = np.maximum(uniform_filter(p * p, 21) - mu * mu, 0.0)
        # Prefer lit heap fields over the plate's smooth dark undersides.
        lo, hi = np.percentile(mu, [25, 88])
        bias = np.clip((mu - float(lo)) / max(float(hi - lo), 1e-3), 0.0, 1.0)
        patches.append(p)
        weights.append(np.sqrt(var) * (0.35 + 0.65 * bias) + 0.08)
    stack = np.stack(weights, 0)
    wts = stack / np.maximum(stack.sum(axis=0, keepdims=True), 1e-3)
    acc = sum(wts[i] * patches[i] for i in range(len(patches)))
    return acc.astype(np.float32)


def _photo_height_field(h, w, seed, puff_px=80.0, t=0.0):
    """Luminance height 0-1 from the video plate (dense mosaic, no noise).

    Frames are sampled by t so the deck slowly billows. Several contrast-
    weighted placements fill any locally flat region with heaps from
    another offset of the same plate. A W/6–W/12 band-pass plus a top-lit
    hillshade restore puff tops vs crevices the slate tint would flatten.
    """
    rng = np.random.RandomState(int(seed) + 13)
    u = (0.085 * float(t) + 0.12 + 0.01 * (int(seed) % 7)) % 1.0
    lum = None
    native = 240.0
    catalog = list(_cloud_video_catalog()) + list(_cloud_photo_catalog())
    seen_video = False
    for path, crop, native_puff, wt in catalog:
        is_video = path.is_dir()
        if is_video:
            cand = _sample_plate_lum(path, crop, u)
            if cand is None:
                continue
            lum, native, seen_video = cand, float(native_puff), True
            break
        if seen_video:
            continue
        cand = _sample_plate_lum(path, crop, u)
        if cand is None:
            continue
        lum, native = cand, float(native_puff)
        break
    if lum is None:
        return None
    acc = _dense_mosaic(lum, h, w, puff_px, native, rng, n_patches=3)
    lo, hi = np.percentile(acc, [6, 94])
    n = np.clip((acc - float(lo)) / max(float(hi - lo), 1e-3), 0.0, 1.0)
    try:
        from scipy.ndimage import gaussian_filter
        bp = _billow_bandpass(n, w)
        amp = float(bp.std()) + 1e-4
        n = np.clip(n + 0.95 * (bp / amp) * 0.13, 0.0, 1.0)
        # Top-lit / dark-underside at the same billow scale (y grows downward).
        gy, gx = np.gradient(gaussian_filter(n, max(4.0, (w / 6.0) / 2.8)))
        shade = 0.5 + 0.26 * np.tanh(gy / (float(np.std(gy)) * 0.85 + 1e-6))
        n = np.clip(n * (0.70 + 0.60 * shade), 0.0, 1.0)
    except Exception:
        pass
    n = np.clip(0.10 + 0.82 * n, 0.0, 1.0)
    return n.astype(np.float32)


def _land_from_frame(fr, h, w):
    """Painted parchment land at working res (clouds not yet drawn)."""
    small = np.asarray(fr.convert('RGB').resize((w, h), Image.BILINEAR), np.float32)
    r, g, b = small[:, :, 0], small[:, :, 1], small[:, :, 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    land = (r > b + 16) & (r + 6 >= g) & (lum > 118) & (lum < 222)
    return land.astype(np.float32)


def _land_sdf_cover(h, w, land, margin=22.0, softness=0.35, displace=None, top_margin=0.0):
    """Cloud cover = 1 outside a heavily blurred land-distance hole.

    The hole hugs land and extends just past the coasts. A short feather
    (not a wide halo) is the puff edge. Organic displacement comes from
    the plate itself, so no straight simplify-chords survive.
    """
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    land_b = np.asarray(land, dtype=bool)
    if land_b.shape != (h, w):
        land_b = np.array(Image.fromarray(land_b.astype(np.uint8) * 255, 'L').resize((w, h), Image.NEAREST)) > 127
    if land_b.any() and (~land_b).any():
        sdf = distance_transform_edt(land_b).astype(np.float32) - distance_transform_edt(~land_b).astype(np.float32)
    else:
        sdf = np.zeros((h, w), np.float32)
    sdf = gaussian_filter(sdf, sigma=38.0)
    if displace is not None:
        wob = gaussian_filter(np.asarray(displace, np.float32) - 0.5, sigma=30.0)
        sdf = sdf + wob * 16.0
    # sdf > 0 inside land. Hole = land plus a modest sea margin.
    sdf_hole = sdf + float(margin)
    fade = max(7.0, float(softness) * h * 0.028)
    inside = 1.0 / (1.0 + np.exp(-sdf_hole / fade))
    cover = 1.0 - inside
    tm = float(top_margin or 0.0)
    if tm > 0:
        ys = (np.arange(h) + 0.5) / float(h)
        xs = (np.arange(w) + 0.5) / float(w)
        xx, yy = np.meshgrid(xs, ys)
        left = np.exp(-((xx - 0.0) / 0.22) ** 2 - (yy / 0.07) ** 2)
        right = np.exp(-((xx - 1.0) / 0.26) ** 2 - (yy / 0.08) ** 2)
        cover = np.clip(cover + np.clip(left + right, 0.0, 1.0) * 0.40, 0.0, 1.0)
    return np.clip(cover, 0.0, 1.0).astype(np.float32)


def _search_land_cover(h, w, land, target_fog, displace=None, top_margin=0.0, hole_inset=0.0):
    """Binary-search the sea margin so cloud coverage matches the ref fog."""
    base = 20.0 - 0.35 * float(hole_inset or 0.0)
    lo, hi = 6.0, 54.0
    best_err, best = 9.0, None
    for _ in range(11):
        mid = 0.5 * (lo + hi)
        cover = _land_sdf_cover(h, w, land, margin=mid + (base - 20.0),
                                displace=displace, top_margin=top_margin)
        cov = float((cover > 0.22).mean())
        err = abs(cov - float(target_fog))
        if err < best_err:
            best_err, best = err, cover
        if cov > float(target_fog):
            lo = mid
        else:
            hi = mid
    return best if best is not None else _land_sdf_cover(h, w, land, margin=22.0,
                                                         displace=displace, top_margin=top_margin)


def _raster_contour(h, w, contour, top_margin=0.0):
    mask = Image.new('L', (w, h), 0)
    pts = []
    tm = float(top_margin or 0.0)
    for p in contour:
        if not p:
            continue
        px, py = float(p[0]), float(p[1])
        if tm > 0:
            edge = abs(px - 0.50) / 0.50
            py = max(py, tm + 0.04 * edge * edge)
        pts.append((px * w, py * h))
    if len(pts) >= 3:
        pts = _chaikin(pts, rounds=5)
        ImageDraw.Draw(mask).polygon(pts, fill=255)
    return np.asarray(mask, np.float32) / 255.0


def _disk_radius_px(radius):
    r = max(1, int(round(radius)))
    yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
    return (xx * xx + yy * yy) <= (r * r)


def _feather_hole(blob, fade_px, puff=None):
    """Wide alpha ramp whose local edge is displaced by plate luminance.

    blob=True is the clear hole. High plate puffs poke into the hole as
    wisps; dark crevices recede, so the edge breaks into puffs instead of
    a smooth cut-out line. ``fade_px`` is the total 0–100% ramp width
    (10–90% ≈ 0.8 × fade).
    """
    from scipy.ndimage import distance_transform_edt
    blob = np.asarray(blob, dtype=bool)
    if blob.any() and (~blob).any():
        sdf = (distance_transform_edt(~blob).astype(np.float32)
               - distance_transform_edt(blob).astype(np.float32))
    else:
        sdf = np.full(blob.shape, 1.0e3 if not blob.any() else -1.0e3, np.float32)
    fade = max(8.0, float(fade_px))
    if puff is not None:
        pv = np.clip(np.asarray(puff, np.float32), 0.0, 1.0)
        if pv.shape != blob.shape:
            pv = np.array(
                Image.fromarray((np.clip(pv, 0, 1) * 255).astype(np.uint8), 'L').resize(
                    (blob.shape[1], blob.shape[0]), Image.BILINEAR),
                np.float32) / 255.0
        # High puffs extend into the hole; low puffs pull back.
        poke = (pv - 0.38) * (0.62 * fade)
        sdf = sdf + poke
    cover = np.clip((sdf + 0.5 * fade) / fade, 0.0, 1.0)
    return cover.astype(np.float32)


def _open_min_radius(blob, radius_px):
    """Morphological opening so every convex tip has radius >= radius_px."""
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    blob = np.asarray(blob, dtype=bool)
    r = max(2.0, float(radius_px))
    if not blob.any():
        return blob
    dist_in = distance_transform_edt(blob).astype(np.float32)
    eroded = dist_in > r
    if not eroded.any():
        return blob
    opened = distance_transform_edt(~eroded) <= r
    # Light blur kills opening faceting without shrinking the radius much.
    sm = gaussian_filter(opened.astype(np.float32), sigma=max(1.5, 0.20 * r))
    return sm > 0.50


def _keep_large_land(land_b, min_frac=0.012):
    from scipy.ndimage import label
    lab, n = label(np.asarray(land_b, dtype=bool))
    if n == 0:
        return np.asarray(land_b, dtype=bool)
    h, w = lab.shape
    min_area = float(min_frac) * h * w
    sizes = [(i, int((lab == i).sum())) for i in range(1, n + 1)]
    sizes.sort(key=lambda kv: -kv[1])
    keep = np.zeros(lab.shape, dtype=bool)
    for i, area in sizes:
        if area >= min_area or i == sizes[0][0]:
            keep |= lab == i
    return keep


def _raster_fitted_ellipse(mask, scale=1.06):
    """Solid PCA ellipse around a binary mask, slightly enlarged.

    Used to bow long land-following sides into a broad rounded blob so the
    hole reads like the ref (generous teal sea, no stadium-flat coasts).
    """
    ys, xs = np.nonzero(mask)
    if len(xs) < 80:
        return None
    x = xs.astype(np.float64)
    y = ys.astype(np.float64)
    cx, cy = float(x.mean()), float(y.mean())
    cov = np.cov(x - cx, y - cy)
    try:
        evals, evecs = np.linalg.eigh(cov)
    except np.linalg.LinAlgError:
        return None
    axes = 2.0 * np.sqrt(np.maximum(evals, 1.0))
    # Floor the minor axis so the blob cannot be flatter than ~5:4.
    # A very elongated PCA ellipse has long sides whose radius of
    # curvature is too large to turn 8° over 12% of W.
    axes = np.maximum(axes, 0.85 * float(axes.max()))
    axes = axes * float(scale)
    yy, xx = np.indices(mask.shape)
    relx = xx.astype(np.float64) - cx
    rely = yy.astype(np.float64) - cy
    lx = evecs[0, 0] * relx + evecs[1, 0] * rely
    ly = evecs[0, 1] * relx + evecs[1, 1] * rely
    a = max(float(axes[0]), 1.0)
    b = max(float(axes[1]), 1.0)
    return (lx / a) ** 2 + (ly / b) ** 2 <= 1.0



_LAST_HOLE_ALPHA = None  # geometric cover (0=clear hole, 1=cloud); no puff poke


def peek_last_hole_alpha(out_hw=None):
    """Last unmodulated hole cover written by ``_organic_hole_cover``, or None."""
    g = _LAST_HOLE_ALPHA
    if g is None:
        return None
    arr = __import__('numpy').asarray(g, __import__('numpy').float32)
    if out_hw is not None and arr.shape != tuple(out_hw):
        from PIL import Image
        import numpy as np
        arr = np.array(
            Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), 'L').resize(
                (int(out_hw[1]), int(out_hw[0])), Image.BILINEAR),
            np.float32) / 255.0
    return arr


def _smoothstep(x, e0, e1):
    """Hermite smoothstep: C1, max|∇| / mean|∇| on the ramp = 1.5."""
    import numpy as np
    span = float(e1) - float(e0)
    t = np.clip((np.asarray(x, np.float32) - float(e0)) / max(span, 1e-6), 0.0, 1.0)
    return (t * t * (3.0 - 2.0 * t)).astype(np.float32)


def _edt_sdf(inside):
    """Signed distance of a set (positive inside). One field, not composited."""
    import numpy as np
    from scipy.ndimage import distance_transform_edt
    inside = np.asarray(inside, dtype=bool)
    if not inside.any():
        return np.full(inside.shape, -1.0e3, np.float32)
    if np.all(inside):
        return np.full(inside.shape, 1.0e3, np.float32)
    return (distance_transform_edt(inside).astype(np.float32)
            - distance_transform_edt(~inside).astype(np.float32))


def _sdf_curvature_limit(sdf, radius_px):
    """Close then open the SDF so tips meet min-radius and lobe waists fill.

    Applied to the continuous field; the result is still one SDF. A light
    blur restores C1 after the EDT rebuilds.
    """
    import numpy as np
    from scipy.ndimage import gaussian_filter
    r = max(2.0, float(radius_px))
    r_close = 0.80 * r
    # Close (dilate then erode): fill the Florida/Gulf waist so the southern
    # end is a smooth continuation, not a detachable lobe.
    sdf = _edt_sdf(sdf > -r_close)
    sdf = _edt_sdf(sdf > r_close)
    # Open (erode then dilate): every remaining convex tip has radius >= r.
    sdf = _edt_sdf(sdf > r)
    sdf = _edt_sdf(sdf > -r)
    sdf = gaussian_filter(sdf.astype(np.float32), sigma=max(2.0, 0.10 * r))
    return sdf


def _organic_hole_cover(h, w, contour, land=None, target_fog=0.65, displace=None,
                        top_margin=0.0, hole_inset=0.0, puff=None):
    """One smooth SDF hole, one hermite ramp, plate-modulated.

    Dilate land by 8–12% of W and blur that signed distance (sigma ~7% of W)
    so tips round and concavities fill in the SDF itself — no binary
    ellipse union, no morphological opening of a thresholded mask, no
    max/min of separately thresholded layers. Coverage is a parallel
    offset of the same SDF. A single hermite smoothstep, whose argument
    is displaced by plate luminance, is the only ramp.
    """
    global _LAST_HOLE_ALPHA
    from scipy.ndimage import distance_transform_edt, gaussian_filter, binary_dilation
    import numpy as np

    seed = None
    dilate_fracs = (0.08, 0.09, 0.10, 0.11, 0.12)
    if land is not None:
        land_b = np.asarray(land) > 0.5
        if land_b.shape != (h, w):
            land_b = np.array(
                Image.fromarray(land_b.astype(np.uint8) * 255, 'L').resize((w, h), Image.NEAREST)
            ) > 127
        land_b = _keep_large_land(land_b)
        if contour:
            guide = _raster_contour(h, w, contour, top_margin=0.0)
            near = binary_dilation(guide > 0.35, structure=_disk_radius_px(0.06 * w))
            hugged = land_b & near
            if float(hugged.mean()) >= 0.04:
                land_b = hugged
        if float(land_b.mean()) >= 0.04:
            seed = land_b
    if seed is None:
        if contour:
            guide = _raster_contour(h, w, contour, top_margin=0.0)
            seed = guide > 0.5
            dilate_fracs = (0.00, 0.02, 0.04)
        else:
            _LAST_HOLE_ALPHA = np.ones((h, w), np.float32)
            return np.ones((h, w), np.float32)

    if seed.any() and (~seed).any():
        dist_sea = distance_transform_edt(~seed).astype(np.float32)
    else:
        dist_sea = np.zeros((h, w), np.float32)

    # Working-res fade matching the approved 10–90% width of a 160 px
    # linear ramp at 1080 (hermite 10–90 is ~0.608 of the 0–100 width).
    fade = 160.0 * (float(w) / 1080.0)
    sigma = 0.070 * float(w)
    min_radius = 0.06 * float(w)

    pv = None
    if puff is not None:
        pv = np.clip(np.asarray(puff, np.float32), 0.0, 1.0)
        if pv.shape != (h, w):
            pv = np.array(
                Image.fromarray((np.clip(pv, 0, 1) * 255).astype(np.uint8), 'L').resize(
                    (w, h), Image.BILINEAR),
                np.float32) / 255.0

    def coverage_of(cover):
        if pv is not None:
            puff_fn = 0.12 + 0.88 * np.power(pv, 0.75)
            lift = cover * cover * (3.0 - 2.0 * cover)
            pred = cover * (puff_fn * (1.0 - lift) + 0.94 * lift)
            return float((pred > 0.42).mean())
        return float((cover > 0.40).mean())

    def build_sdf(dfrac):
        # Smooth SDF of dilated land (positive inside the hole), then apply
        # the curvature limit to that same field.
        raw = (dfrac * float(w) + 0.5) - dist_sea
        sdf = gaussian_filter(raw.astype(np.float32), sigma=sigma)
        return _sdf_curvature_limit(sdf, min_radius)

    def covers_from_sdf(sdf):
        geom = _smoothstep(-sdf, -0.5 * fade, 0.5 * fade)
        if pv is None:
            return geom, geom
        poke = (pv - 0.38) * (0.62 * fade)
        vis = _smoothstep(-sdf + poke, -0.5 * fade, 0.5 * fade)
        return vis, geom

    best_err, best, best_geom = 9.0, None, None
    for dfrac in dilate_fracs:
        sdf_base = build_sdf(dfrac)
        lo, hi = -0.06 * float(w), 0.16 * float(w)
        for _ in range(11):
            mid = 0.5 * (lo + hi)
            vis, geom = covers_from_sdf(sdf_base - mid)
            cov = coverage_of(vis)
            err = abs(cov - float(target_fog))
            if err < best_err:
                best_err, best, best_geom = err, vis, geom
            if cov > float(target_fog):
                hi = mid  # too much cloud → grow hole (smaller m)
            else:
                lo = mid
    if best is None:
        best = np.ones((h, w), np.float32)
        best_geom = best
    _LAST_HOLE_ALPHA = np.clip(best_geom, 0.0, 1.0).astype(np.float32)
    return np.clip(best, 0.0, 1.0).astype(np.float32)



_TONE_TARGET_CACHE = None


def _load_tone_target(preset=None):
    """Lab CDFs for cloud-region histogram match (luminance + chroma).

    Prefers CDFs passed on the extra/preset (per-timestamp register);
    falls back to assets/clouds/tone_target.json baked from the flow refs.
    """
    global _TONE_TARGET_CACHE
    import numpy as np
    if preset:
        l_cdf = preset.get('tone_l_cdf')
        a_cdf = preset.get('tone_a_cdf')
        b_cdf = preset.get('tone_b_cdf')
        if l_cdf is not None and a_cdf is not None and b_cdf is not None:
            l_range = preset.get('tone_l_range') or (0.0, 100.0)
            ab_range = preset.get('tone_ab_range') or (-40.0, 40.0)
            out = {
                'l_cdf': np.asarray(l_cdf, np.float64),
                'a_cdf': np.asarray(a_cdf, np.float64),
                'b_cdf': np.asarray(b_cdf, np.float64),
                'l_range': tuple(l_range),
                'ab_range': tuple(ab_range),
            }
            for k in ('a_mean', 'a_std', 'b_mean', 'b_std'):
                if preset.get(k) is not None or preset.get('tone_' + k) is not None:
                    out[k] = float(preset.get('tone_' + k) if preset.get('tone_' + k) is not None else preset.get(k))
            return out
    if _TONE_TARGET_CACHE is not None:
        return _TONE_TARGET_CACHE
    try:
        import json
        path = Path(__file__).resolve().parent.parent / 'assets' / 'clouds' / 'tone_target.json'
        data = json.loads(path.read_text())
        _TONE_TARGET_CACHE = {
            'l_cdf': np.asarray(data['l_cdf'], np.float64),
            'a_cdf': np.asarray(data['a_cdf'], np.float64),
            'b_cdf': np.asarray(data['b_cdf'], np.float64),
            'l_range': tuple(data.get('l_range') or (0.0, 100.0)),
            'ab_range': tuple(data.get('ab_range') or (-40.0, 40.0)),
            'a_mean': data.get('a_mean'),
            'a_std': data.get('a_std'),
            'b_mean': data.get('b_mean'),
            'b_std': data.get('b_std'),
        }
        return _TONE_TARGET_CACHE
    except Exception:
        return None


def _channel_cdf(vals, lo, hi, bins=256):
    import numpy as np
    hist, _ = np.histogram(np.asarray(vals, np.float64), bins=int(bins), range=(float(lo), float(hi)))
    cdf = np.cumsum(hist).astype(np.float64)
    total = float(cdf[-1])
    if total <= 0:
        return np.linspace(0.0, 1.0, int(bins))
    cdf = cdf / total
    cdf = cdf * (1.0 - 1e-6) + np.linspace(0.0, 1e-6, int(bins))
    cdf[-1] = 1.0
    return cdf


def _match_channel(field, mask, target_cdf, lo, hi):
    """Histogram-match one Lab channel; curve from mask, applied everywhere."""
    import numpy as np
    tgt = np.asarray(target_cdf, np.float64)
    bins = int(tgt.size)
    src = field[mask]
    src_cdf = _channel_cdf(src, lo, hi, bins=bins)
    xs = np.linspace(float(lo), float(hi), bins)
    p = np.interp(field, xs, src_cdf)
    return np.interp(p, tgt, xs).astype(np.float32)


def _match_chroma_moments(channel, mask, tgt_mean, tgt_std):
    """Shift/scale one chroma channel so mask pixels match target mean/std."""
    import numpy as np
    src = channel[mask]
    mu = float(src.mean())
    sd = float(src.std())
    if tgt_mean is None:
        return channel
    if tgt_std is None or tgt_std <= 1e-6 or sd <= 1e-6:
        return (channel + (float(tgt_mean) - mu)).astype(np.float32)
    scale = float(tgt_std) / sd
    # Don't expand chroma — only compress toward the softer ref.
    scale = min(scale, 1.0)
    return ((channel - mu) * scale + float(tgt_mean)).astype(np.float32)


def _match_cloud_tone(rgb, sample_mask, target, hf=0.0, puff=0.0, puff_px=90.0):
    """Match cloud-layer luminance (histogram) and chroma (mean/std) to the ref.

    Full independent CDF matching of a* and b* produced out-of-gamut purple
    patches, so chroma uses moment matching only. Optional ``hf`` mildly
    attenuates fine detail; ``puff`` reduces billow-band contrast (used when
    that band's spectrum fraction is still high).
    """
    import numpy as np
    if target is None:
        return rgb
    mask = np.asarray(sample_mask, dtype=bool)
    if int(mask.sum()) < 200:
        return rgb
    try:
        from skimage.color import rgb2lab, lab2rgb
    except Exception:
        return rgb
    arr = np.clip(np.asarray(rgb, np.float32), 0.0, 255.0)
    lab = rgb2lab(arr / 255.0).astype(np.float32)
    l_lo, l_hi = target['l_range']
    lab[:, :, 0] = _match_channel(lab[:, :, 0], mask, target['l_cdf'], l_lo, l_hi)
    lab[:, :, 1] = _match_chroma_moments(
        lab[:, :, 1], mask, target.get('a_mean'), target.get('a_std'))
    lab[:, :, 2] = _match_chroma_moments(
        lab[:, :, 2], mask, target.get('b_mean'), target.get('b_std'))
    out = np.clip(lab2rgb(np.clip(lab, [-0, -80, -80], [100, 80, 80])) * 255.0,
                  0.0, 255.0).astype(np.float32)
    # Stay on the cloud side of classify's sea test (g < r+18) so the
    # lighter matched fade does not get counted as open ocean.
    out[:, :, 1] = np.minimum(out[:, :, 1], out[:, :, 0] + 15.0)
    hf = float(hf or 0.0)
    if hf > 1e-4:
        from scipy.ndimage import gaussian_filter
        blur = gaussian_filter(out, sigma=(2.2, 2.2, 0))
        out = out * (1.0 - hf) + blur * hf
    puff = float(puff or 0.0)
    if puff > 1e-4:
        from scipy.ndimage import gaussian_filter
        wl = max(24.0, float(puff_px or 90.0))
        sig_hi = max(2.0, (wl / np.sqrt(2.0)) / 2.8)
        sig_lo = max(sig_hi + 0.5, (wl * np.sqrt(2.0)) / 2.8)
        bp = gaussian_filter(out, sigma=(sig_hi, sig_hi, 0)) - gaussian_filter(
            out, sigma=(sig_lo, sig_lo, 0))
        out = out - puff * bp
    return np.clip(out, 0.0, 255.0).astype(np.float32)


def _tint_photo_n(n, lit, belly):
    rgb = np.empty(n.shape + (3,), np.float32)
    lit = np.asarray(lit, np.float32)
    belly = np.asarray(belly, np.float32)
    for i in range(3):
        rgb[:, :, i] = belly[i] + (lit[i] - belly[i]) * n
    return rgb


def draw_clouds(fr, view, e, t):
    """Puffy cumulus from a vendored video/photo plate (550af7e compositor).

    Video frames live under assets/clouds/ and are listed in LICENSES.md.
    Composite: plate luminance, mirror mosaic, soft SDF hole. No procedural
    cells, Voronoi or noise. Never sample QA/refs or extracted ref plates.

    Optional e['texture'] is allowed only for vendored CC0/public-domain files
    under assets/ (not QA/refs or extracted ref plates).
    """
    al, _ = env(t, e['a'], e['b'], 0.20, 0.18)
    if al <= 0:
        return
    tex = e.get('texture')
    if tex:
        path = Path(tex)
        ok = path.is_file() and ('/assets/' in str(path).replace('\\', '/'))
        ok = ok and ('cloud_plates' not in str(path)) and ('/refs/' not in str(path))
        if ok:
            plate = Image.open(path).convert('RGBA')
            if plate.size != (W, H):
                plate = plate.resize((W, H), Image.BILINEAR)
            if al < 0.999:
                arr = np.asarray(plate).copy()
                arr[:, :, 3] = (arr[:, :, 3].astype(np.float32) * al).astype(np.uint8)
                plate = Image.fromarray(arr, 'RGBA')
            fr.alpha_composite(plate)
            return
    preset = dict(CLOUD_PRESETS.get(e.get('preset') or 'brazil_puff') or CLOUD_PRESETS['brazil_puff'])
    for k in ('density', 'softness', 'color', 'window', 'drift', 'alpha',
              'target_coverage', 'lit', 'belly', 'seed', 'puff_cells', 'match_rgb',
              'clear_contour', 'hole_inset', 'top_margin', 'cloud_gap', 'cloud_unsharp',
              'tone_l_cdf', 'tone_a_cdf', 'tone_b_cdf', 'tone_l_range', 'tone_ab_range',
              'tone_hf', 'tone_puff', 'tone_a_mean', 'tone_a_std', 'tone_b_mean', 'tone_b_std'):
        if e.get(k) is not None:
            preset[k] = e[k]
    h2, w2 = H // 2, W // 2
    drift = float(preset.get('drift') or 5.5)
    seed = int(e.get('seed') or preset.get('seed') or 11)
    # Keep the approved heap scale (user: plate and deck stay).
    puff_px = float(preset.get('puff_px') or 80.0)
    photo_n = _photo_height_field(h2, w2, seed, puff_px=puff_px, t=t)
    if photo_n is None:
        return
    density = photo_n
    window = preset.get('window') or (0.50, 0.40, 0.36, 0.22)
    contour = preset.get('clear_contour')
    target_fog = float(preset.get('target_coverage') if preset.get('target_coverage') is not None else 0.65)
    land = _land_from_frame(fr, h2, w2)
    if contour or float(land.mean()) > 0.08:
        cover = _organic_hole_cover(
            h2, w2, contour, land=land, target_fog=target_fog, displace=None,
            top_margin=0.0,
            hole_inset=float(preset.get('hole_inset') or 0.0),
            puff=photo_n)
        ell = None
        cover_comp = 1.0
    else:
        cover, ell = _window_cover(h2, w2, window, softness=preset.get('softness') or 0.38,
                                  irreg=density)
        cover_comp = 0.91
    puff = density  # full-contrast height for shading
    density = density * (0.12 + 0.88 * cover)
    def _alpha_natural(thr=None):
        # One field: puff-modulated at the hole edge (so the fade breaks
        # into billows) and smoothly opaque in deep cloud. The lift is a
        # hermite of the same cover — no max() with a second threshold.
        a = np.clip(cover, 0.0, 1.0)
        puff_fn = 0.12 + 0.88 * np.power(np.clip(puff, 0.0, 1.0), 0.75)
        lift = a * a * (3.0 - 2.0 * a)
        a = a * (puff_fn * (1.0 - lift) + 0.94 * lift)
        a = np.clip(a * float(preset.get('density') or 1.0), 0.0, 1.0)
        return np.clip(a, 0.0, 1.0)
    # One alpha field: the SDF smoothstep (already puff-displaced) times
    # plate luminance. No opacity-floor layer — that drew the ghost ring.
    alpha_n = _alpha_natural()
    lit = np.array(preset.get('lit') or (88, 100, 116), np.float32)
    belly = np.array(preset.get('belly') or preset.get('color') or (46, 56, 70), np.float32)
    # Keep the slate tone but do not crush billow contrast: a real rim /
    # crevice gap at the puff scale, from the plate (not a cell painter).
    mid = 0.5 * (lit + belly)
    gap = 28.0
    gap_b = 34.0
    lit = np.clip(mid + np.maximum(lit - mid, gap), 48, 175)
    belly = np.clip(mid - np.maximum(mid - belly, gap_b), 18, 95)
    rgb = _tint_photo_n(photo_n, lit, belly)
    match = preset.get('match_rgb') or preset.get('color')
    if match is not None:
        vis = alpha_n > 0.45
        if int(vis.sum()) > 50:
            # Median, not mean: isolation makes a dark-valley-skewed
            # distribution whose mean-shift flattened 뭉글뭉글 contrast.
            cur = np.median(rgb[vis], axis=0)
            rgb = rgb + (np.array(match, np.float32) - cur)
    # Even a slow left/right luminance envelope (t25 right-third) without
    # flattening the billow mounds (large-sigma column trend only).
    try:
        from scipy.ndimage import gaussian_filter1d
        lum = rgb.mean(axis=2)
        wt = alpha_n
        col = (lum * wt).sum(axis=0) / np.maximum(wt.sum(axis=0), 1e-3)
        valid = wt.sum(axis=0) > (0.05 * rgb.shape[0])
        if int(valid.sum()) > 12:
            trend = gaussian_filter1d(col, sigma=max(22.0, rgb.shape[1] * 0.10))
            target = float(np.median(col[valid]))
            rgb = rgb + (target - trend)[None, :, None]
    except Exception:
        pass
    # Only lift a leftover lighter strip in the top ~15% — a full-frame
    # row/column flatten was erasing the large billow mounds themselves.
    try:
        from scipy.ndimage import gaussian_filter1d
        lum = rgb.mean(axis=2)
        wt = alpha_n
        row = (lum * wt).sum(axis=1) / np.maximum(wt.sum(axis=1), 1e-3)
        thick = wt.sum(axis=1) > (0.25 * rgb.shape[1])
        top_n = max(8, int(0.16 * rgb.shape[0]))
        if int(thick[:top_n].sum()) > 6:
            trend = gaussian_filter1d(row, sigma=80)
            target = float(np.median(trend[thick]))
            fade = np.clip(1.0 - (np.arange(rgb.shape[0]) / float(top_n)), 0.0, 1.0)
            rgb = rgb + ((target - trend) * fade)[:, None, None]
    except Exception:
        pass
    # Billow-scale clarity only (around W/12 at working res), never a fine
    # 14 px unsharp that carves cells.
    try:
        from scipy.ndimage import gaussian_filter
        sig = max(6.0, (w2 / 6.0) / 2.8)
        amt = 0.90
        blur = gaussian_filter(rgb, sigma=(sig, sig, 0))
        sharp = np.clip(blur + amt * (rgb - blur), 0, 255)
        wgt = np.clip((cover - 0.20) / 0.28, 0.0, 1.0)[:, :, None]
        rgb = rgb * (1.0 - wgt) + sharp * wgt
        n3 = photo_n[:, :, None]
        rgb = rgb * (0.84 + 0.16 * n3)
    except Exception:
        pass
    # Tone match last, on the cloud layer only: lift shadows / compress
    # contrast / shift chroma toward the ref cloud region. Hole alpha and
    # the plate source stay untouched.
    try:
        target = _load_tone_target(preset)
        vis = alpha_n > 0.45
        rgb = _match_cloud_tone(
            rgb, vis, target,
            hf=float(preset.get('tone_hf') or 0.0),
            puff=float(preset.get('tone_puff') or 0.0),
            puff_px=float(preset.get('puff_px') or 80.0) * (float(rgb.shape[1]) / 540.0))
    except Exception:
        pass
    # Mild hole-rim soften only — the previous 0.28 slate mix flattened puffs
    # into a translucent band around the hole.
    try:
        from scipy.ndimage import gaussian_filter
        rim = np.clip(1.0 - np.abs(cover - 0.42) / 0.34, 0.0, 1.0)
        a_blur = gaussian_filter(alpha_n, sigma=3.0)
        alpha_n = alpha_n * (1.0 - 0.35 * rim) + a_blur * (0.35 * rim)
    except Exception:
        pass
    layer = np.zeros((h2, w2, 4), np.uint8)
    layer[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    layer[:, :, 3] = np.clip(alpha_n * 255.0 * float(preset.get('alpha') or 0.99) * al, 0, 255).astype(np.uint8)
    ov = Image.fromarray(layer, 'RGBA').resize((W, H), Image.BILINEAR)
    ov = ov.filter(ImageFilter.GaussianBlur(radius=0.50 if photo_n is not None else 0.9))
    fr.alpha_composite(ov)



def _catmull_rom(pts, n=16, closed=False, alpha=0.5):
    """Dense centripetal Catmull-Rom (alpha=0.5) — less overshoot than uniform."""
    if len(pts) < 3:
        return list(pts)
    P = list(pts)
    if closed:
        P = [P[-1]] + P + [P[0], P[1]]
    else:
        P = [P[0]] + P + [P[-1]]

    def _tj(ti, pa, pb):
        dx, dy = pb[0] - pa[0], pb[1] - pa[1]
        return ti + (dx * dx + dy * dy) ** (alpha * 0.5)

    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        t0 = 0.0
        t1 = _tj(t0, p0, p1)
        t2 = _tj(t1, p1, p2)
        t3 = _tj(t2, p2, p3)
        if t2 - t1 < 1e-9:
            out.append(p1)
            continue
        steps = n if i < len(P) - 3 else n + 1
        for j in range(steps):
            t = t1 + (t2 - t1) * (j / float(n))
            def _lerp(pa, pb, ta, tb, tt):
                if abs(tb - ta) < 1e-9:
                    return pa
                u = (tt - ta) / (tb - ta)
                return (pa[0] + (pb[0] - pa[0]) * u, pa[1] + (pb[1] - pa[1]) * u)
            a1 = _lerp(p0, p1, t0, t1, t)
            a2 = _lerp(p1, p2, t1, t2, t)
            a3 = _lerp(p2, p3, t2, t3, t)
            b1 = _lerp(a1, a2, t0, t2, t)
            b2 = _lerp(a2, a3, t1, t3, t)
            out.append(_lerp(b1, b2, t1, t2, t))
    return out


def GoldPath(ll, a, b, width=10, col=None, host=None, txt='path',
             smooth=True, closed=False):
    """Screen polyline through (lon,lat) points — ref3 t8 yellow city path."""
    e = dict(kind=KIND_PATH, ll=[(float(p[0]), float(p[1])) for p in ll],
             a=a, b=b, width=int(width), col=tuple(col or (255, 220, 40)),
             txt=txt, layer='top', chrome=True,
             smooth=bool(smooth), closed=bool(closed))
    return _emit(e, host)


def draw_path(fr, view, e, t):
    from .core import env as _env
    al, _sc = _env(t, e['a'], e['b'], 0.30, 0.15)
    if al <= 0:
        return
    pts = [view(lo, la) for lo, la in (e.get('ll') or [])]
    if len(pts) < 2:
        return
    if e.get('smooth', True) and len(pts) >= 3:
        pts = _catmull_rom(pts, n=18, closed=bool(e.get('closed')))
    from PIL import ImageDraw
    d = ImageDraw.Draw(fr, 'RGBA')
    w = max(4, int(e.get('width') or 10))
    col = tuple(e.get('col') or (255, 220, 40))
    d.line(pts, fill=(20, 16, 0, int(160 * al)), width=w + 6, joint='curve')
    d.line(pts, fill=col + (int(240 * al),), width=w, joint='curve')


def _hammer_sickle_sprite(d=200):
    """PD hammer-and-sickle + five-point star, gold, with a soft glow."""
    d = max(64, int(d))
    key = ('_hs', d)
    hit = getattr(_hammer_sickle_sprite, '_cache', {}).get(key)
    if hit is not None:
        return hit
    import cairosvg
    from io import BytesIO
    svg = Path(__file__).resolve().parents[1] / 'assets' / 'emblems' / 'hammer_sickle.svg'
    raw = svg.read_text()
    # drop the red field so we get a transparent gold glyph
    raw = raw.replace('fill:#cc0000', 'fill:#cc0000;fill-opacity:0')
    png = cairosvg.svg2png(bytestring=raw.encode('utf-8'), output_width=d, output_height=d)
    glyph = Image.open(BytesIO(png)).convert('RGBA')
    arr = np.asarray(glyph).copy()
    # keep yellow / gold; punch remaining red field
    r, g, b, a = arr[:,:,0], arr[:,:,1], arr[:,:,2], arr[:,:,3]
    red_field = (r > 140) & (g < 80) & (b < 80)
    arr[red_field, 3] = 0
    glyph = Image.fromarray(arr, 'RGBA')
    # five-point star above the emblem, same gold
    star_h = int(d * 0.28)
    star = Image.new('RGBA', (d, star_h + 8), (0, 0, 0, 0))
    sd = ImageDraw.Draw(star)
    cx, cy, rad = d / 2.0, star_h * 0.55, star_h * 0.42
    pts = []
    for i in range(5):
        a0 = math.radians(-90 + i * 72)
        a1 = math.radians(-90 + i * 72 + 36)
        pts.append((cx + rad * math.cos(a0), cy + rad * math.sin(a0)))
        pts.append((cx + rad * 0.40 * math.cos(a1), cy + rad * 0.40 * math.sin(a1)))
    sd.polygon(pts, fill=(255, 215, 0, 255))
    # stack star above glyph
    canvas = Image.new('RGBA', (d, d + star_h // 2), (0, 0, 0, 0))
    canvas.alpha_composite(star, (0, 0))
    canvas.alpha_composite(glyph, (0, star_h // 3))
    # Larger additive yellow bloom: pad the canvas, paint a wide radial
    # halo, then a blurred glyph glow (ref3 t4 neon emblem).
    pad = max(48, int(d * 0.95))
    padded = Image.new('RGBA', (canvas.width + 2 * pad, canvas.height + 2 * pad),
                       (0, 0, 0, 0))
    padded.alpha_composite(canvas, (pad, pad))
    ow, oh = padded.size
    yy, xx = np.mgrid[0:oh, 0:ow]
    cx, cy = ow / 2.0, oh / 2.0
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / float(max(d, 1))
    halo = np.clip((1.85 - dist) / 1.85, 0, 1) ** 1.45
    core = np.clip((0.85 - dist) / 0.85, 0, 1) ** 0.85
    radial = np.zeros((oh, ow, 4), np.float32)
    radial[:, :, 0] = np.clip(halo * 255 + core * 50, 0, 255)
    radial[:, :, 1] = np.clip(halo * 245 + core * 60, 0, 255)
    radial[:, :, 2] = np.clip(halo * 30 + core * 10, 0, 90)
    radial[:, :, 3] = np.clip(halo * 190 + core * 120, 0, 240)
    def _yellow_glow(src, radius, alpha=1.0):
        g = src.filter(ImageFilter.GaussianBlur(radius=radius))
        arr = np.asarray(g).copy().astype(np.float32)
        arr[:, :, 0] = np.clip(arr[:, :, 0] * 1.25 + 60, 0, 255)
        arr[:, :, 1] = np.clip(arr[:, :, 1] * 1.22 + 50, 0, 255)
        arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.22, 0, 60)
        arr[:, :, 3] = np.clip(arr[:, :, 3] * alpha * 1.65, 0, 255)
        return Image.fromarray(arr.astype(np.uint8), 'RGBA')
    bloom = _yellow_glow(padded, max(28, d // 5), alpha=0.95)
    tight = _yellow_glow(padded, max(10, d // 12), alpha=1.0)
    out = Image.new('RGBA', padded.size, (0, 0, 0, 0))
    out.alpha_composite(Image.fromarray(radial.astype(np.uint8), 'RGBA'))
    out.alpha_composite(bloom)
    out.alpha_composite(tight)
    out.alpha_composite(padded)
    cache = getattr(_hammer_sickle_sprite, '_cache', {})
    cache[key] = out
    _hammer_sickle_sprite._cache = cache
    return out


def HammerSickle(lon, lat, a, b, d=200, host=None, txt='emblem'):
    """Glowing gold hammer, sickle and star on western Russia (ref3 t4)."""
    e = dict(kind='factory_emblem', lon=float(lon), lat=float(lat), a=a, b=b,
             d=int(d), txt=txt, layer='top', chrome=True)
    return _emit(e, host)


def draw_emblem(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    al, sc = env(t, e['a'], e['b'], 0.22, 0.18)
    if al <= 0:
        return
    x, y = view(e['lon'], e['lat'])
    spr = _hammer_sickle_sprite(int(e.get('d') or 200))
    # Additive composite so the yellow bloom actually lights the land.
    _paste_additive(fr, spr, x, y, al)




# ---------------------------------------------------------------------------
# Named-country pack: flag (or tint) clipped to NE admin-0 + on-map label
# ---------------------------------------------------------------------------
FLAG_DIR = ROOT / 'assets' / 'flags'
FLAG_ISO = {
    'yemen': 'YE', 'egypt': 'EG', 'saudi arabia': 'SA', 'saudi': 'SA',
    'japan': 'JP', 'china': 'CN', 'india': 'IN', 'france': 'FR',
    'united kingdom': 'GB', 'uk': 'GB', 'spain': 'ES', 'italy': 'IT',
    'germany': 'DE', 'brazil': 'BR', 'united states': 'US', 'usa': 'US',
}
# Wikimedia Commons SVG → PNG thumbs (public domain / commercial-OK national flags)
FLAG_URLS = {
    'YE': 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/89/Flag_of_Yemen.svg/1280px-Flag_of_Yemen.svg.png',
    'EG': 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/fe/Flag_of_Egypt.svg/1280px-Flag_of_Egypt.svg.png',
    'SA': 'https://upload.wikimedia.org/wikipedia/commons/thumb/0/0d/Flag_of_Saudi_Arabia.svg/1280px-Flag_of_Saudi_Arabia.svg.png',
}
MAPLABEL_SHADOW = dict(dx=0, dy=4, blur=7, col=(0, 0, 0), alpha=195)
MAPLABEL_HALO = dict(dx=0, dy=1, blur=5, col=(255, 255, 255), alpha=120)
MAPLABEL_CREAM = (246, 239, 223)
MAPLABEL_INK = (26, 22, 18)
MAPLABEL_FACE = 'playfair_bold'
SEA_TINT = (32, 92, 118)


def _flag_iso(name):
    return FLAG_ISO.get(str(name or '').strip().lower())


def load_flag(name):
    """Load a cached national flag PNG, downloading from Wikimedia if needed."""
    iso = _flag_iso(name) or str(name or '').strip().upper()
    if not iso:
        return None
    FLAG_DIR.mkdir(parents=True, exist_ok=True)
    path = FLAG_DIR / f'{iso}.png'
    if not path.is_file():
        url = FLAG_URLS.get(iso)
        if not url:
            return None
        import urllib.request
        req = urllib.request.Request(url, headers={'User-Agent': 'GGTFactory/1.0 (flag cache; educational)'})
        with urllib.request.urlopen(req, timeout=30) as r:
            path.write_bytes(r.read())
    try:
        return Image.open(path).convert('RGBA')
    except Exception:
        return None


def country_centroid(rings):
    best, best_a = None, -1.0
    for ring in rings or []:
        if len(ring) < 3:
            continue
        a = cx = cy = 0.0
        for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
            c = x1 * y2 - x2 * y1
            a += c
            cx += (x1 + x2) * c
            cy += (y1 + y2) * c
        a *= 0.5
        if abs(a) > best_a:
            best_a = abs(a)
            if abs(a) > 1e-12:
                best = (cx / (6.0 * a), cy / (6.0 * a))
            else:
                best = (float(ring[0][0]), float(ring[0][1]))
    return best


def FlagFill(country, a, b, mode='flag', alpha=0.78, outline=5, host=None, txt=None):
    """Flag texture (or sea tint) clipped to NE admin-0 rings, plus a thin outline."""
    from .boundary import country_rings
    name = str(country or '').strip()
    rings = country_rings(name)
    e = dict(kind=KIND_FLAGFILL, country=name, rings=[list(r) for r in rings],
             a=float(a), b=float(b), mode=str(mode or 'flag'),
             alpha=float(alpha), outline=int(outline),
             txt=txt or f'flag:{name}', layer='under', chrome=False,
             border_pins=False)
    cen = country_centroid(rings)
    if cen:
        e['lon'], e['lat'] = float(cen[0]), float(cen[1])
    return _emit(e, host)


def CountryFill(country, a, b, mode='tint', alpha=0.32, outline=4, col=None, host=None, txt=None):
    """Light colour fill fallback (seas / when a flag does not fit)."""
    from .boundary import country_rings
    name = str(country or '').strip()
    rings = country_rings(name)
    e = dict(kind=KIND_COUNTRYFILL, country=name, rings=[list(r) for r in rings],
             a=float(a), b=float(b), mode=str(mode or 'tint'),
             alpha=float(alpha), outline=int(outline),
             col=tuple(col or SEA_TINT),
             txt=txt or f'tint:{name}', layer='under', chrome=False,
             border_pins=False)
    cen = country_centroid(rings)
    if cen:
        e['lon'], e['lat'] = float(cen[0]), float(cen[1])
    return _emit(e, host)


def MapLabel(text, lon, lat, a, b, fs=44, col=None, dxy=None, host=None, txt=None,
             angle_deg=0.0, font=None, style=None, stroke=1, shadow=None,
             strike=False, strike_word=None, strike_col=None, strike_w=None,
             strike_angle=-7.0, auto_col=True):
    """On-map country/place name, geo-locked through the shared camera.

    Default look is the reference's: a serif name set straight on the map with a
    soft dark shadow and no card. It was a grey rounded pill with a 0-px stroke;
    at 1080 every country name read as a UI chip (measured on the Diomede
    "Russia"/"USA" pair and the Incheon frame), which no reference frame does —
    GeoGlobeTales sets serif type on the land or water instead.

    `auto_col` picks cream on a dark ground and ink on a light plate by sampling
    the frame under the label, so the same story beat reads on satellite, sand,
    sepia, blueprint and dark plates without authoring a colour per plate.

    `angle_deg` (counter-clockwise) and `style='text'` are the 2026-11-15 X4
    relaxation: the reference rotates a country name along its island (UK t≈49
    "Ireland") instead of pinning it upright in a pill. Bounded by TILT_LABEL
    (8–42°, place names only, one tilted label on screen at a time).

    `font`: 'playfair_bold' (default), 'cinzel_bold', 'montserrat' or a script
    face from assets/fonts.
    """
    from paths import face as _face_path
    use_style = str(style or 'text').strip().lower()
    use_font = str(font or '').strip()
    if not use_font:
        use_font = MAPLABEL_FACE if use_style in ('text', 'bare', 'serif') else 'montserrat'
    font_path = None
    weight = 900
    if use_font and use_font not in ('sans', 'montserrat'):
        font_path = _face_path(use_font, fallback=False) or MONTSERRAT_BOLD
        weight = None                       # a static OFL face, no variable axis
    if shadow is True:
        shadow = dict(MAPLABEL_SHADOW)
    elif shadow is None and use_style in ('text', 'bare', 'serif'):
        shadow = dict(MAPLABEL_SHADOW)
    auto = bool(auto_col) and col is None
    e = dict(kind=KIND_MAPLABEL, text=str(text or ''), lon=float(lon), lat=float(lat),
             a=float(a), b=float(b), fs=int(fs),
             col=(tuple(col) if col else MAPLABEL_CREAM),
             dxy=tuple(dxy or (0, -42)),
             font_path=font_path or MONTSERRAT_BOLD, weight=weight, stroke=int(stroke or 0),
             shadow=(dict(shadow) if isinstance(shadow, dict) else None),
             angle_deg=float(angle_deg or 0.0), style=use_style,
             font_name=use_font or 'montserrat', auto_col=auto,
             strike=bool(strike), strike_word=strike_word,
             strike_col=(tuple(strike_col) if strike_col else None),
             strike_w=(int(strike_w) if strike_w else None),
             strike_angle=float(strike_angle if strike_angle is not None else -7.0),
             txt=txt or str(text or 'maplabel'), layer='top', chrome=True)
    return _emit(e, host)


# Light country tints (flag-derived). A flag texture on a near-rectangular
# country (Egypt) read as a small floating card in the 1536 render.
COUNTRY_TINT = {
    'egypt': (232, 70, 80), 'yemen': (232, 70, 80), 'saudi arabia': (70, 170, 110),
    'eritrea': (90, 160, 230), 'djibouti': (110, 180, 235), 'somalia': (90, 160, 230),
    'sudan': (232, 70, 80),
}


def country_tint(name):
    return COUNTRY_TINT.get(str(name or '').strip().lower(), (236, 96, 96))


def CountryPack(country, a, b, host=None, mode='tint'):
    """Outline + flag-or-tint + on-map label for a named country.

    Default is a light tint over the full land polygon with a draw-on
    outline; mode='flag' keeps the old flag texture (harvest/demo use).
    """
    dest = host if host is not None else []
    name = str(country or '').strip()
    use = str(mode or 'tint')
    if use == 'tint':
        CountryFill(name, a, b, mode='tint', alpha=0.42, col=country_tint(name), host=dest)
        dest[-1]['outline_anim'] = 0.8
    else:
        FlagFill(name, a, b, mode='flag', host=dest)
    e = dest[-1] if dest else {}
    lon, lat = e.get('lon'), e.get('lat')
    if lon is None or lat is None:
        cen = country_centroid(e.get('rings') or [])
        if cen:
            lon, lat = cen
    if lon is not None and lat is not None:
        MapLabel(name, lon, lat, a, b, host=dest)
    return dest[-1] if dest else e


def _draw_country_poly(fr, view, e, t, flag_im=None, tint=None):
    if t < e['a'] or t > e['b']:
        return
    al, _sc = env(t, e['a'], e['b'], 0.22, 0.18)
    if al <= 0:
        return
    rings = e.get('rings') or []
    if not rings:
        return
    mask = Image.new('L', (W, H), 0)
    md = ImageDraw.Draw(mask)
    xs, ys = [], []
    for ring in rings:
        from .core import project_path as _pp
        pts = [(p[0], p[1]) for p in _pp(view, ring)]
        if len(pts) < 3:
            continue
        md.polygon(pts, fill=255)
        for p in pts:
            xs.append(p[0]); ys.append(p[1])
    if not xs:
        return
    try:
        from .searoute import screen_ocean_mask
        ocean = screen_ocean_mask(view, scale=1.0)
        marr = np.asarray(mask)
        marr[ocean] = 0
        mask = Image.fromarray(marr)
    except Exception:
        pass
    x0 = max(0, int(math.floor(min(xs))) - 2)
    y0 = max(0, int(math.floor(min(ys))) - 2)
    x1 = min(W, int(math.ceil(max(xs))) + 2)
    y1 = min(H, int(math.ceil(max(ys))) + 2)
    if x1 <= x0 or y1 <= y0:
        return
    clip = mask.crop((x0, y0, x1, y1))
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    alpha = float(e.get('alpha') or 0.45) * al
    if flag_im is not None:
        tex = flag_im.resize((max(1, x1 - x0), max(1, y1 - y0)), Image.BILINEAR).convert('RGBA')
        ta = tex.split()[-1]
        ta = ImageChops.multiply(ta, clip.point(lambda v: int(v * alpha)))
        tex.putalpha(ta)
        ov.paste(tex, (x0, y0), tex)
    else:
        col = tuple(tint or e.get('col') or SEA_TINT)
        fill = Image.new('RGBA', (x1 - x0, y1 - y0), col + (int(255 * alpha),))
        fill.putalpha(clip.point(lambda v: int(v * alpha)))
        if e.get('outline_anim'):
            ov.paste(fill, (x0, y0))      # true alpha (mask-paste squared it: ~0.18)
        else:
            ov.paste(fill, (x0, y0), fill)  # legacy look (approved stills)
    fr.alpha_composite(ov)
    if e.get('outline_anim'):
        _draw_outline_on(fr, view, e, t, rings, al)
        return
    try:
        from .boundary import _glow_outline
        _glow_outline(fr, view, rings, alpha=al, width=int(e.get('outline') or 5))
    except Exception:
        from .core import project_path as _pp
        d = ImageDraw.Draw(fr)
        for ring in rings:
            pts = [(p[0], p[1]) for p in _pp(view, ring)]
            if len(pts) >= 2:
                d.line(pts + [pts[0]], fill=(242, 238, 234, int(230 * al)), width=int(e.get('outline') or 5))


def _draw_outline_on(fr, view, e, t, rings, al):
    """Country outline that draws itself on over e['outline_anim'] seconds."""
    from .core import project_path as _pp, partial as _partial
    dur = max(0.1, float(e.get('outline_anim') or 0.8))
    u = ease(min(1.0, max(0.0, (t - float(e['a'])) / dur)))
    if u <= 0:
        return
    # a coast outline is a printed line, not a sticker border: 5 px white over a
    # 9 px near-black underlay was the heaviest edge in every frame (Diomede
    # "one Russian, one American"), so the line is thinner and the underlay is
    # half the weight it was.
    w = max(2, min(4, int(e.get('outline') or 4)))
    d = ImageDraw.Draw(fr, 'RGBA')
    big = sorted(rings, key=lambda r: -len(r))
    for ring in big:
        pts = [(p[0], p[1]) for p in _pp(view, ring)]
        if len(pts) < 3:
            continue
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        if max(xs) - min(xs) < 6 and max(ys) - min(ys) < 6:
            continue
        Q = _partial(pts + [pts[0]], u)
        if len(Q) < 2:
            continue
        d.line(Q, fill=(20, 12, 10, int(95 * al)), width=w + 2, joint='curve')
        d.line(Q, fill=(255, 253, 246, int(225 * al)), width=w, joint='curve')


def draw_flagfill(fr, view, e, t):
    flag = None
    if str(e.get('mode') or 'flag') == 'flag':
        flag = load_flag(e.get('country'))
    _draw_country_poly(fr, view, e, t, flag_im=flag,
                       tint=None if flag is not None else SEA_TINT)


def draw_countryfill(fr, view, e, t):
    _draw_country_poly(fr, view, e, t, flag_im=None, tint=e.get('col') or SEA_TINT)


LABEL_PILL = {
    'yemen': (176, 72, 72), 'egypt': (196, 164, 86), 'saudi arabia': (56, 118, 78),
    'red sea': (36, 96, 128), 'indian ocean': (40, 108, 138),
    'mediterranean': (48, 112, 146), 'jeddah': (196, 148, 78),
    'cape': (176, 136, 72), 'cape town': (176, 136, 72),
}


def _frame_lum(fr, box):
    """Mean luminance of a frame region (used for automatic label contrast)."""
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(fr.width, max(x0 + 1, x1)), min(fr.height, max(y0 + 1, y1))
    if x1 <= x0 or y1 <= y0:
        return 128.0
    arr = np.asarray(fr.convert('RGB').crop((x0, y0, x1, y1)), np.float32)
    return float(arr[:, :, 0].mean() * 0.299 + arr[:, :, 1].mean() * 0.587 +
                 arr[:, :, 2].mean() * 0.114)


def draw_maplabel(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    from .layout import layout_at, PILL_X0, PILL_X1, PILL_Y0, PILL_Y1
    win = layout_at(e, t)
    if win and win.get('hide'):
        return
    al, sc = env(t, e['a'], e['b'], 0.18, 0.16)
    if al <= 0:
        return
    x, y = view(e['lon'], e['lat'])
    if win and win.get('dxy') is not None:
        dx, dy = win['dxy']
    else:
        dx, dy = e.get('dxy') or (0, -42)
    text = str(e.get('text') or '')
    col = e.get('col') or WHITE
    shadow = e.get('shadow')
    if e.get('auto_col'):
        # contrast is a property of the ground, not of the label: sample it
        fs0 = int(e.get('fs') or 44)
        probe = text_sprite(text, size=fs0, col=WHITE, stroke=0,
                            font_path=e.get('font_path') or MONTSERRAT_BOLD,
                            weight=e.get('weight'))
        lum = _frame_lum(fr, (x + dx - probe.width / 2, y + dy - probe.height / 2,
                              x + dx + probe.width / 2, y + dy + probe.height / 2))
        if lum > 150:
            col = MAPLABEL_INK
            shadow = dict(MAPLABEL_HALO)
        else:
            col = MAPLABEL_CREAM
            shadow = dict(MAPLABEL_SHADOW)
    spr = text_sprite(text, size=int(e.get('fs') or 44),
                      col=tuple(col), stroke=int(e.get('stroke') or 0),
                      font_path=e.get('font_path') or MONTSERRAT_BOLD,
                      weight=e.get('weight'), shadow=shadow)
    if e.get('strike'):
        # correction gesture on an existing geo-locked label (Caspian 2.75 s):
        # the stroke is painted into the sprite so a tilt rotates it with the type
        from .refdevices import _strike_sprite, ACCENT_RED_BRIGHT
        fs = int(e.get('fs') or 44)
        spr = _strike_sprite(spr, tuple(e.get('strike_col') or ACCENT_RED_BRIGHT),
                             int(e.get('strike_w') or max(6, int(fs * 0.10))),
                             float(e.get('strike_angle') or -7.0))
        e['_strike_frac'] = 1.0 if not e.get('strike_word') else (
            len(str(e['strike_word'])) / max(1, len(text)))
        e['_strike_span'] = (0.0, float(spr.width))
        e['_strike_w'] = int(e.get('strike_w') or max(6, int(fs * 0.10)))
    if e.get('angle_deg'):
        spr = spr.rotate(float(e['angle_deg']), expand=True, resample=Image.BICUBIC)
    if str(e.get('style') or 'pill') in ('text', 'bare', 'serif'):
        # tilted / serif place name: no pill card, drop it on the map
        cx, cy = x + dx, y + dy
        cx = min(max(cx, PILL_X0 + spr.width / 2.0), PILL_X1 - spr.width / 2.0)
        cy = min(max(cy, PILL_Y0 + spr.height / 2.0), PILL_Y1 - spr.height / 2.0)
        paste(fr, spr, cx, cy, al, sc)
        e['_label_box'] = (cx - spr.width / 2, cy - spr.height / 2,
                           cx + spr.width / 2, cy + spr.height / 2)
        return
    pill_col = e.get('pill') or LABEL_PILL.get(text.lower()) or (48, 72, 96)
    pad_x, pad_y = 22, 12
    pw, ph = spr.width + pad_x * 2, spr.height + pad_y * 2
    cx, cy = x + dx, y + dy
    hw, hh = pw / 2.0, ph / 2.0
    cx = min(max(cx, PILL_X0 + hw), PILL_X1 - hw)
    cy = min(max(cy, PILL_Y0 + hh), PILL_Y1 - hh)
    card = Image.new('RGBA', (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=18,
                        fill=tuple(pill_col) + (int(220 * al),))
    card.alpha_composite(spr, (pad_x, pad_y))
    paste(fr, card, cx, cy, 1.0, sc)




def CountUp(value, a, b, suffix='%', prefix='', label='', fs=160, xy=None,
            lon=None, lat=None, col=None, host=None, tick=0.45, txt=None):
    """Big on-map number slam (120–200 px) with a scale overshoot and a tick-up."""
    try:
        num = float(str(value).replace('%', '').replace(',', '').strip())
        if suffix == '' and str(value).strip().endswith('%'):
            suffix = '%'
    except ValueError:
        num = 0.0
        prefix = str(value)
        suffix = ''
    fs = int(fs)
    fs = max(120, min(200, fs))
    e = dict(kind=KIND_COUNTUP, value=num, suffix=str(suffix or ''),
             prefix=str(prefix or ''), label=str(label or ''),
             fs=fs, xy=tuple(xy or (W / 2, 520)),
             a=float(a), b=float(b), col=tuple(col or HOOK_RED),
             tick=float(tick), txt=txt or f'{int(num)}{suffix}',
             layer='top', chrome=True,
             sub_fs=max(CARD_SUB_MIN_FS, int(fs * 0.27)))
    if lon is not None and lat is not None:
        e['lon'] = float(lon)
        e['lat'] = float(lat)
    return _emit(e, host)


CARD_SUB_MIN_FS = 44  # stat-card subtitle floor (1536: 37 px read as unreadable)


def countup_sub_fs(e):
    """Subtitle px. Cards built before the floor (no 'sub_fs') keep the legacy size."""
    if e.get('sub_fs') is not None:
        return int(e['sub_fs'])
    return max(28, int((e.get('fs') or 160) * 0.22))


def draw_countup(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    al, sc = env(t, e['a'], e['b'], 0.10, 0.16)
    if al <= 0:
        return
    dur = max(float(e.get('tick') or 0.45), 1e-6)
    u = ease(min(1.0, (t - e['a']) / dur))
    shown = int(round(float(e.get('value') or 0) * u))
    # thousands separator on a spoken figure (ref4 / GGT read "75,000", not
    # "75000"; every 5-digit slam looked like a serial number without it)
    num_txt = f'{shown:,}' if abs(shown) >= 10000 else str(shown)
    text = f"{e.get('prefix') or ''}{num_txt}{e.get('suffix') or ''}"
    age = t - e['a']
    if age < 0.22:
        slam = 0.55 + 0.63 * ease(age / 0.22)
    else:
        slam = 1.18 - 0.18 * ease(min(1.0, (age - 0.22) / 0.20))
    if e.get('xy'):
        x, y = e.get('xy')
    elif e.get('lon') is not None and e.get('lat') is not None:
        x, y = view(e['lon'], e['lat'])
    else:
        x, y = (W / 2, 520)
    spr = text_sprite(text, size=int(e.get('fs') or 160),
                      col=tuple(e.get('col') or HOOK_RED), stroke=0,
                      font_path=MONTSERRAT_BOLD, weight=900,
                      shadow=dict(dx=3, dy=4, blur=6, col=(0, 0, 0), alpha=210))
    paste(fr, spr, x, y, al, slam * sc)
    label = str(e.get('label') or '')
    if label:
        lab = text_sprite(label, size=countup_sub_fs(e),
                          col=WHITE, stroke=5, font_path=MONTSERRAT_BOLD, weight=800,
                          shadow=dict(dx=2, dy=3, blur=4, col=(0, 0, 0), alpha=200))
        paste(fr, lab, x, y + spr.height * 0.42 + lab.height * 0.15, al, sc)


def ImageInset(title, image, a, b, xy=None, max_w=460, host=None, txt=None):
    """Photo / diagram inset (licensed or original plate, never an unchecked archival file)."""
    e = dict(kind=KIND_IMAGEINSET, title=str(title or ''), image=str(image or ''),
             a=float(a), b=float(b), xy=tuple(xy or (540, 640)),
             max_w=int(max_w), txt=txt or str(title or 'inset'),
             layer='top', chrome=True)
    return _emit(e, host)


def draw_imageinset(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    al, sc = env(t, e['a'], e['b'], 0.20, 0.16)
    if al <= 0:
        return
    path = Path(e.get('image') or '')
    if not path.is_file():
        path = ROOT / e.get('image')
    if not path.is_file():
        return
    im = Image.open(path).convert('RGBA')
    max_w = int(e.get('max_w') or 460)
    if im.width > max_w:
        nh = max(1, int(im.height * max_w / im.width))
        im = im.resize((max_w, nh), Image.BILINEAR)
    title = str(e.get('title') or '')
    pad = 18
    tw, th = im.size
    card_h = th + pad * 2 + (48 if title else 0)
    card_w = tw + pad * 2
    card = Image.new('RGBA', (card_w, card_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([0, 0, card_w - 1, card_h - 1], radius=20,
                        fill=(16, 18, 22, 230), outline=(202, 167, 54, 230), width=3)
    y0 = pad
    if title:
        ts = text_sprite(title[:22], size=28, col=(202, 167, 54), stroke=2)
        paste(card, ts, card_w / 2, 28, 1, 1)
        y0 = 52
    card.alpha_composite(im, (pad, y0))
    x, y = e.get('xy') or (540, 640)
    paste(fr, card, x, y, al, sc)



def FlashBurn(t, dur=0.55, side='left', peak=0.82, host=None, txt='flashburn'):
    """Asymmetric film-burn / flash cut (ref4 'terrifying' beat) as a factory element.

    Ported from `anim.FlashBurn` so a story.json module list can stage the same
    transition between a dive-through and the beat after the hit: the burn is a
    *transition*, timed on the cut instant, not a map graphic.
    """
    dur = max(0.20, float(dur))
    e = dict(kind=KIND_FLASHBURN, a=float(t) - dur / 2.0, b=float(t) + dur / 2.0,
             t0=float(t), dur=dur, side=str(side or 'left'), peak=float(peak),
             txt=txt, layer='top')
    return _emit(e, host)


def draw_flashburn(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    u = (t - e['a']) / max(1e-6, e['b'] - e['a'])
    pk = math.sin(math.pi * u) ** 1.2 * float(e.get('peak') or 0.82)
    if pk <= 0.01:
        return
    side = str(e.get('side') or 'left')
    yy, xx = np.mgrid[0:H // 8, 0:W // 8]
    xx = xx * 8.0
    if side == 'left':
        g = np.clip(1 - (xx / (W * 0.55)), 0, 1) ** 0.7
    elif side == 'right':
        g = np.clip((xx - W * 0.45) / (W * 0.55), 0, 1) ** 0.7
    else:  # centre bloom
        yy8 = yy * 8.0
        r = np.hypot((xx - W * 0.5) / (W * 0.55), (yy8 - H * 0.5) / (H * 0.55))
        g = np.clip(1 - r, 0, 1) ** 0.7
    a = (g * pk * 255).astype('uint8')
    m = Image.fromarray(a).resize((W, H), Image.BILINEAR)
    fr.alpha_composite(Image.merge('RGBA', (Image.new('L', (W, H), 255),
                                           Image.new('L', (W, H), 240),
                                           Image.new('L', (W, H), 200), m)))
    edge = Image.fromarray((np.clip(g * (1 - g) * 4, 0, 1) * pk * 200).astype('uint8'))
    edge = edge.resize((W, H), Image.BILINEAR)
    fr.alpha_composite(Image.merge('RGBA', (Image.new('L', (W, H), 255),
                                           Image.new('L', (W, H), 80),
                                           Image.new('L', (W, H), 40), edge)))
    e['_burn'] = round(pk, 3)


DRAW = {
    KIND_RINGS: draw_rings,
    KIND_PROP: draw_prop,
    KIND_STAMP: draw_stamp,
    KIND_COUNT: draw_count,
    KIND_MEDAL: draw_medallion,
    KIND_KINETIC: draw_kinetic,
    KIND_CALIPER: draw_caliper,
    KIND_ARROW: draw_arrow,
    KIND_EXPLOSION: draw_explosion,
    KIND_ROADSIGN: draw_roadsign,
    KIND_FLAGPIN: draw_flagpin,
    KIND_HATCH: draw_hatch,
    KIND_SHAPEDROP: draw_shapedrop,
    KIND_INSET: draw_inset,
    KIND_STATPILLS: draw_statpills,
    KIND_MERIDIAN: draw_meridian,
    KIND_PATH: draw_path,
    'factory_emblem': draw_emblem,
    KIND_GRADE: draw_grade,
    KIND_CLOUDS: draw_clouds,
    KIND_PARCHMENT: draw_parchment,
    KIND_BASEMAP: draw_basemap,
    KIND_FLAGFILL: draw_flagfill,
    KIND_COUNTRYFILL: draw_countryfill,
    KIND_MAPLABEL: draw_maplabel,
    KIND_COUNTUP: draw_countup,
    KIND_IMAGEINSET: draw_imageinset,
    KIND_INSET_DISC: draw_inset_disc,
    'tide_gauge': draw_tide,
    KIND_FLASHBURN: draw_flashburn,
}
