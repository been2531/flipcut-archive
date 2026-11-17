"""2026 GeoGlobeTales hook / stage devices — the eight things the last month of
reference Shorts added outside the harvest sheet.

Reference frames this reproduces (see `work/ggt_recent_shorts_analysis.md`):

| device | reference frame |
|---|---|
| `WordmarkHook` | UK `X4xOSvcREyI` t≈0–8: cream serif country wordmark, letters ~0.6 W wide, camera dives *between* the letters |
| `MapLabel(angle_deg=…)` | UK t≈49 "Ireland" — serif label rotated along the island; `ZwZo-3ZLbA4` "Congressmen" |
| `MarkerOval` | `ZwZo-3ZLbA4` ≈0:07 hand-drawn yellow marker ellipse round a script word |
| `IconBubble` | UK t≈34 three circular icon badges on thin leader stands |
| `FlagCard` | UK t≈16 small clean flag cards beside the filled country |
| `ArchivePhotoCard` | `ZwZo-3ZLbA4` ≈0:07–0:12 white-framed archive photos tilted, sliding in with motion blur + shadow |
| `Bloom` / `NeonLine` | `iZS0b9U9UPs` dingo fence neon line, time-zone band outlines |
| `PlateStyle` | `iZS0b9U9UPs` t≈0:22 flat sand plate, `iaeYlPNeZio` t≈0:28 sepia archive plate, `ZwZo-3ZLbA4` t≈0:21 blueprint grid plate |

Everything is drawn by factory HANDLERS (`DRAW`), so demos, QC sampling and the
episode renderer all go through the same code. House rules that used to forbid
these treatments are now *bounded* instead of banned (QC_RULES.md: TILT_LABEL,
LEADER_LINE, FLAG_CARD, BLOOM, PLATE_STYLE).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from .core import (W, H, WHITE, INK, env, ease, ease_out, paste, text_sprite, ROOT,
                   project_path)
from .extras import _emit

KIND_WORDMARK = 'factory_wordmark'
KIND_MARKER = 'factory_marker'
KIND_BUBBLE = 'factory_iconbubble'
KIND_FLAGCARD = 'factory_flagcard'
KIND_ARCHIVE = 'factory_archive'
KIND_BLOOM = 'factory_bloom'
KIND_NEON = 'factory_neon'
KIND_PLATE = 'factory_plate'

# measured off the UK hook frame: the wordmark is warm cream, not pure white
WORDMARK_CREAM = (243, 233, 214)
MARKER_YELLOW = (242, 226, 58)
BUBBLE_RING = {'law': (58, 116, 210), 'church': (176, 140, 54),
               'document': (46, 128, 78), 'default': (58, 116, 210)}
CARD_SHADOW = dict(dx=10, dy=16, blur=16, alpha=130)


def _face(name):
    """Font path by id. 'montserrat' resolves to Montserrat, not the house face.

    `paths.face('montserrat')` fell through to `font_file()`, i.e. Archivo Black,
    so every device that names Montserrat (leader labels, marker ovals) was
    actually drawn in a 900-weight grotesque — the "Bering Strait" label read as
    a poster headline instead of the reference's normal label type.
    """
    from paths import face, face_path, montserrat
    key = str(name or '').strip().lower()
    if key in ('montserrat', 'sans', ''):
        return montserrat('bold')
    if key.startswith('montserrat_'):
        return montserrat(key.split('_', 1)[1])
    return face_path(name) or face(name)


def _serif_sprite(text, fs, col, font='playfair_black', glow=0, stroke=0,
                  shadow=None, tracking=0.0):
    """One line of display type with an optional soft glow halo."""
    path = _face(font)
    spr = text_sprite(text, size=int(fs), col=tuple(col),
                      stroke=int(stroke), font_path=path,
                      shadow=shadow)
    if tracking and len(text) > 1:
        spr = _tracked_sprite(text, int(fs), tuple(col), path, float(tracking),
                              int(stroke), shadow)
    if glow and glow > 0:
        g = spr.filter(ImageFilter.GaussianBlur(float(glow)))
        halo = Image.new('RGBA', spr.size, (0, 0, 0, 0))
        halo.alpha_composite(g, (0, 0))
        halo.alpha_composite(g, (0, 0))
        a = halo.getchannel('A').point(lambda v: int(v * 0.72))
        halo.putalpha(a)
        out = Image.new('RGBA', spr.size, (0, 0, 0, 0))
        out.alpha_composite(halo)
        out.alpha_composite(spr)
        spr = out
    return spr


def _tracked_sprite(text, fs, col, path, tracking, stroke=0, shadow=None):
    """Letter-spaced line (the reference wordmark is slightly tracked out)."""
    from PIL import ImageFont
    f = ImageFont.truetype(path, fs) if path else None
    if f is None:
        return text_sprite(text, size=fs, col=col, stroke=stroke, shadow=shadow)
    parts = [text_sprite(ch, size=fs, col=col, stroke=stroke, font_path=path,
                         shadow=shadow) for ch in text]
    gap = int(round(fs * tracking))
    wpx = sum(p.width for p in parts) + gap * max(0, len(parts) - 1)
    hpx = max((p.height for p in parts), default=fs)
    out = Image.new('RGBA', (max(1, wpx), max(1, hpx)), (0, 0, 0, 0))
    x = 0
    for p in parts:
        out.alpha_composite(p, (x, 0))
        x += p.width + gap
    return out


# --------------------------------------------------------------------------- #
# 1. WordmarkHook — oversized serif wordmark over the subject, camera dives in
# --------------------------------------------------------------------------- #
WORDMARK_LAYERS = ('under', 'over', 'top')
# Cream serif letters need separation from a busy map without a hard outline:
# a tight contact shadow plus a wide halo, and (when the ground is close to the
# type in luminance) a soft scrim behind the letter block. Measured defect: at
# the sepia close the wordmark sat on pale land with only a 1-px drop, so it read
# as embossed card while the reference reads as type printed on the page.
WORDMARK_SHADOW = dict(dx=0, dy=5, blur=9, col=(18, 14, 10), alpha=150)


def WordmarkHook(text, a, b, fs=150, col=None, font='playfair_black',
                 lines=None, lon=None, lat=None, xy=None, hd_ref=None,
                 align='center', glow=14, stroke=0, shadow=None, tracking=0.004,
                 reline=None, reline_w=6, reline_col=None, fit=0.92, host=None,
                 txt=None, angle_deg=0.0, layer='top'):
    """Geo-locked oversized wordmark.

    `lines`: optional list of ``{"text", "dx", "dy", "fs", "align"}`` where dx/dy
    are pixels from the anchor at the reference zoom. Without it the text is
    split on newlines and stacked around the anchor.

    The camera does not zoom *on* the wordmark: the letters are locked in the map
    plane and scale by ``hd_ref / hd(t)``, so a following `dive_through` beat
    lands the camera between the letters (UK hook t≈8).

    `layer`: where the letters sit in the draw stack. `top` (default) puts them
    over the country fill / boundary / coastline, so a hatch or a tint can no
    longer paint across the type; `under` keeps the old stack order, where the
    map furniture cuts the letters — which is only a deliberate look when
    `reline` draws the one outline you want across them.
    """
    layer = str(layer or 'top').strip().lower()
    if layer not in WORDMARK_LAYERS:
        layer = 'top'
    rows = []
    if lines:
        for row in lines:
            rows.append(dict(text=str(row.get('text') or ''),
                             dx=float(row.get('dx') or 0.0),
                             dy=float(row.get('dy') or 0.0),
                             fs=int(row.get('fs') or fs),
                             align=str(row.get('align') or align)))
    else:
        parts = [ln for ln in str(text or '').split('\n') if ln.strip()]
        n = max(1, len(parts))
        for i, ln in enumerate(parts):
            rows.append(dict(text=ln, dx=0.0,
                             dy=(i - (n - 1) / 2.0) * fs * 1.02,
                             fs=int(fs), align=align))
    e = dict(kind=KIND_WORDMARK, a=float(a), b=float(b), rows=rows,
             col=tuple(col or WORDMARK_CREAM), font=str(font),
             font_path=_face(font),
             lon=float(lon) if lon is not None else None,
             lat=float(lat) if lat is not None else None,
             xy=tuple(xy) if xy else None,
             hd_ref=float(hd_ref) if hd_ref else None,
             glow=float(glow or 0), stroke=int(stroke or 0),
             shadow=shadow, tracking=float(tracking or 0.0),
             reline=reline, reline_w=int(reline_w), reline_col=reline_col,
             fit=float(fit), angle_deg=float(angle_deg or 0.0),
             txt=txt or 'wordmark', layer=layer, wordmark=True)
    return _emit(e, host)


def _wm_anchor(view, e):
    if e.get('lon') is not None and e.get('lat') is not None:
        x, y = view(e['lon'], e['lat'])
    elif e.get('xy'):
        x, y = e['xy']
    else:
        x, y = W / 2.0, H * 0.34
    return float(x), float(y)


def _wm_scale(view, e):
    """Letter growth from the camera: hd_ref / hd, clamped to 0.4–6×."""
    hd_ref = float(e.get('hd_ref') or 0) or float(getattr(view, 'hd', 0) or 0)
    hd = float(getattr(view, 'hd', 0) or 0)
    if hd_ref <= 0 or hd <= 0:
        return 1.0
    return max(0.4, min(6.0, hd_ref / hd))


def _wm_sprites(e):
    """Render (and cache) each line sprite at 1.6× so a dive stays sharp."""
    cache = e.get('_wm_spr')
    key = (tuple((r['text'], r['fs']) for r in e['rows']), e['col'], e['font'],
           e['glow'], e['stroke'], e['tracking'], str(e.get('shadow')))
    if cache and cache.get('key') == key:
        return cache['rows']
    out = []
    for r in e['rows']:
        fs = int(round(r['fs'] * 1.6))
        spr = _serif_sprite(r['text'], fs, e['col'], e['font'], e['glow'] * 1.6,
                            e['stroke'], e.get('shadow'), e['tracking'])
        out.append((spr, r))
    e['_wm_spr'] = dict(key=key, rows=out)
    return out


def draw_wordmark(fr, view, e, t):
    al, _sc = env(t, e['a'], e['b'], 0.30, 0.22)
    if al <= 0:
        return
    k = _wm_scale(view, e)
    ax, ay = _wm_anchor(view, e)
    if e.get('shadow') is None and not e.get('_wm_shadow_set'):
        e['shadow'] = dict(WORDMARK_SHADOW)
        e['_wm_shadow_set'] = True
    sprites = _wm_sprites(e)
    boxes = []
    placed = []
    for spr, r in sprites:
        kk = k / 1.6                      # sprite was rendered at 1.6×
        # fit a very long line into the frame at reference zoom
        limit = float(e.get('fit') or 0.92) * W * max(1.0, k)
        if spr.width * kk > limit:
            kk = limit / max(1.0, spr.width)
        wpx = max(1, int(round(spr.width * kk)))
        hpx = max(1, int(round(spr.height * kk)))
        im = spr if abs(kk - 1.0) < 0.01 else spr.resize((wpx, hpx), Image.BILINEAR)
        if e.get('angle_deg'):
            im = im.rotate(float(e['angle_deg']), expand=True,
                           resample=Image.BICUBIC)
        cx = ax + float(r['dx']) * k
        dy = float(r['dy']) * k
        if r.get('align') == 'left':
            cx += im.width / 2.0
        elif r.get('align') == 'right':
            cx -= im.width / 2.0
        cy = ay + dy
        placed.append((im, cx, cy))
        boxes.append((cx - im.width / 2, cy - im.height / 2,
                      cx + im.width / 2, cy + im.height / 2))
    if boxes and placed:
        _wm_scrim(fr, boxes, e, al)
    for im, cx, cy in placed:
        paste(fr, im, cx, cy, al, 1.0)
    if boxes:
        e['_wm_box'] = (min(b[0] for b in boxes), min(b[1] for b in boxes),
                        max(b[2] for b in boxes), max(b[3] for b in boxes))
        e['_wm_k'] = k
        e['_wm_line_w'] = max((b[2] - b[0]) for b in boxes) / float(W)
    if e.get('reline'):
        _reline_outline(fr, view, e, al)


def _wm_scrim(fr, boxes, e, al):
    """Back the letters when the ground and the type share a luminance band.

    Reads the frame under the wordmark (it is drawn late, so the plate, fills and
    coast lines are already there) and, only when the contrast is poor, lays a
    soft feathered scrim behind the type — dark for cream type, light for ink
    type. Strong local contrast (dark ocean, night plate) is left untouched so
    the reference's "type straight on the map" look survives.
    """
    x0 = min(b[0] for b in boxes)
    y0 = min(b[1] for b in boxes)
    x1 = max(b[2] for b in boxes)
    y1 = max(b[3] for b in boxes)
    ix0, iy0 = int(max(0, x0)), int(max(0, y0))
    ix1, iy1 = int(min(fr.width, x1)), int(min(fr.height, y1))
    if ix1 - ix0 < 8 or iy1 - iy0 < 8:
        return
    arr = np.asarray(fr.convert('RGB').crop((ix0, iy0, ix1, iy1)), np.float32)
    lum = arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114
    mean = float(lum.mean())
    typ = sum(e['col'][:3]) / 3.0
    contrast = abs(mean - typ)
    e['_wm_ground_lum'] = round(mean, 1)
    e['_wm_contrast'] = round(contrast, 1)
    if contrast >= 46.0:
        return
    dark_type = typ >= 128.0
    pad = int(max(24, (x1 - x0) * 0.03))
    w, h = ix1 - ix0 + pad * 2, iy1 - iy0 + pad * 2
    scr = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(scr)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(min(w, h) * 0.22),
                        fill=((10, 8, 6, 255) if dark_type else (250, 246, 236, 255)))
    scr = scr.filter(ImageFilter.GaussianBlur(max(18.0, w * 0.05)))
    a = (1.0 - min(1.0, contrast / 46.0)) * 0.55 + 0.16
    scr.putalpha(scr.getchannel('A').point(lambda v: int(v * a * al)))
    fr.alpha_composite(scr, (ix0 - pad, iy0 - pad))


def _reline_outline(fr, view, e, al):
    """Draw the subject coastline *over* the letters (UK hook t≈8).

    In the reference the white country outline cuts across the wordmark, which
    is what makes the type read as part of the map rather than a sticker.
    """
    rings = e.get('reline_rings')
    if not rings:
        try:
            from .boundary import country_rings
            rings = country_rings(str(e['reline']))
        except Exception:
            rings = []
        e['reline_rings'] = rings
    if not rings:
        return
    col = tuple(e.get('reline_col') or (255, 255, 255))
    w = max(2, int(e.get('reline_w') or 6))
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for ring in rings:
        pts = [(p[0], p[1]) for p in project_path(view, ring)]
        if len(pts) < 3:
            continue
        d.line(pts + [pts[0]], fill=col + (int(255 * al),), width=w, joint='curve')
    glow = layer.filter(ImageFilter.GaussianBlur(max(2, w)))
    fr.alpha_composite(glow)
    fr.alpha_composite(layer)


# --------------------------------------------------------------------------- #
# 2. MarkerOval — hand-drawn marker ring (yellow) + optional script label
# --------------------------------------------------------------------------- #
def MarkerOval(a, b, lon=None, lat=None, xy=None, w=520, h=260, rot=0.0,
               col=None, width=9, label=None, label_font='caveat_bold',
               label_fs=74, label_col=None, seed=7, host=None, txt=None):
    e = dict(kind=KIND_MARKER, a=float(a), b=float(b),
             lon=float(lon) if lon is not None else None,
             lat=float(lat) if lat is not None else None,
             xy=tuple(xy) if xy else None,
             w=float(w), h=float(h), rot=float(rot or 0.0),
             col=tuple(col or MARKER_YELLOW), width=int(width),
             label=label, label_font=str(label_font), label_fs=int(label_fs),
             font_path=_face(str(label_font)) if label else None,
             label_col=tuple(label_col or (255, 255, 255)),
             seed=int(seed), txt=txt or 'marker_oval', layer='top')
    return _emit(e, host)


def _oval_pts(w, h, seed=7, rot=0.0, n=46, wobble=0.035):
    rng = np.random.default_rng(int(seed))
    ph = rng.uniform(0, 2 * math.pi, 4)
    amp = rng.uniform(0.005, wobble, 4)
    pts = []
    for i in range(n):
        u = 2 * math.pi * i / n
        j = 1.0 + sum(a * math.sin(u * (k + 2) + p)
                      for k, (a, p) in enumerate(zip(amp, ph)))
        x = math.cos(u) * (w / 2.0) * j
        y = math.sin(u) * (h / 2.0) * j
        r = math.radians(rot)
        pts.append((x * math.cos(r) - y * math.sin(r),
                    x * math.sin(r) + y * math.cos(r)))
    return pts


def _draw_marker_oval(layer, cx, cy, w, h, rot, col, width, seed=7):
    """Two offset passes with a varying width read as a felt-tip stroke."""
    d = ImageDraw.Draw(layer)
    pts = _oval_pts(w, h, seed=seed, rot=rot)
    a = col + (235,)
    for off, wid in ((0.0, width), (1.6, max(2, width // 2))):
        poly = [(cx + p[0] + off, cy + p[1] + off * 0.7) for p in pts]
        d.line(poly + [poly[0]], fill=a, width=wid, joint='curve')


def draw_marker(fr, view, e, t):
    al, _ = env(t, e['a'], e['b'], 0.25, 0.20)
    if al <= 0:
        return
    if e.get('lon') is not None and e.get('lat') is not None:
        x, y = view(e['lon'], e['lat'])
    else:
        x, y = e.get('xy') or (W / 2, H / 2)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    grow = 0.72 + 0.28 * ease(min(1.0, max(0.0, (t - e['a']) / 0.35)))
    _draw_marker_oval(layer, x, y, e['w'] * grow, e['h'] * grow,
                      e['rot'], e['col'], e['width'], e['seed'])
    if e.get('label'):
        fs = int(e['label_fs'] * grow)
        spr = text_sprite(str(e['label']), size=fs, col=tuple(e['label_col']),
                          stroke=3, font_path=_face(e['label_font']),
                          shadow=dict(dx=1, dy=2, blur=2, col=(0, 0, 0), alpha=170))
        paste(layer, spr, x, y, 1.0, 1.0)
    if al < 0.999:
        layer.putalpha(layer.getchannel('A').point(lambda v: int(v * al)))
    fr.alpha_composite(layer)
    e['_marker_box'] = (x - e['w'] / 2, y - e['h'] / 2, x + e['w'] / 2, y + e['h'] / 2)


# --------------------------------------------------------------------------- #
# 3. IconBubble — circular icon badge on a thin leader stand
# --------------------------------------------------------------------------- #
ICON_DIRS = ('assets/icons/fluent_color', 'assets/icons/system', 'assets/icons/props')


def icon_path(name):
    """Resolve an icon id to a library PNG (fluent_color → system → props)."""
    name = str(name or '').strip()
    if not name:
        return None
    if name.lower().endswith('.png'):
        for d in ICON_DIRS:
            p = ROOT / d / name
            if p.is_file():
                return p
        return None
    for d in ICON_DIRS:
        for suffix in ('', '.png'):
            p = ROOT / d / f'{name}{suffix}'
            if p.is_file():
                return p
    return None


def _white_icon(path, d):
    """Fluent/system colour icon → white glyph on its own alpha."""
    from PIL import ImageOps
    im = Image.open(path).convert('RGBA')
    im = ImageOps.contain(im, (int(d), int(d)), Image.LANCZOS)
    white = Image.new('RGBA', im.size, (255, 255, 255, 255))
    white.putalpha(im.getchannel('A'))
    return white


def IconBubble(icon, lon, lat, a, b, d=112, ring=None, field=None,
               stand=110.0, target=None, stroke=3, label=None, label_fs=38,
               host=None, txt=None, band='auto'):
    """Circular icon badge over a map point, on a thin leader stand.

    `target` is the map point the stand points at (default: the bubble's own
    anchor, stand length `stand` px straight down). `ring` names a palette
    entry (law / church / document) or an RGB triple.

    `band` keeps the badge out of the subtitle band (`caption_band_top()`):
    ``'auto'`` (default) lifts the badge so badge + label clear the band and
    cuts the leader at the band line; ``False``/``'off'`` disables it (frozen
    proofs). Measured defect at fundy_tide 11.00 s: the TIDE badge's label and
    its leader dot printed through `two high tides a day`.
    """
    ring_col = BUBBLE_RING.get(str(ring), ring) if ring is not None else None
    if not isinstance(ring_col, tuple):
        ring_col = BUBBLE_RING['default']
    e = dict(kind=KIND_BUBBLE, icon=str(icon), lon=float(lon), lat=float(lat),
             a=float(a), b=float(b), d=int(d), ring=tuple(ring_col),
             field=tuple(field or (34, 44, 86)), stand=float(stand),
             target=tuple(target) if target else None,
             stroke=int(stroke), label=label, label_fs=int(label_fs),
             font_path=_face('cinzel_bold') if label else None,
             band=band, txt=txt or f'icon:{icon}', layer='top')
    return _emit(e, host)


def _bubble_label_sprite(e):
    """The badge's caption sprite (cached on the element)."""
    if not e.get('label'):
        return None
    key = (str(e.get('label')), int(e.get('label_fs') or 38))
    if e.get('_bubble_lbl_key') == key:
        return e.get('_bubble_lbl')
    spr = text_sprite(str(e['label']), size=int(e.get('label_fs') or 38),
                      col=WHITE, stroke=0, font_path=_face('cinzel_bold'),
                      shadow=dict(dx=2, dy=3, blur=3, col=(0, 0, 0), alpha=190))
    e['_bubble_lbl'], e['_bubble_lbl_key'] = spr, key
    return spr


def bubble_extent(e, x, y):
    """Screen box of what an IconBubble actually paints: disc + label.

    One source of truth for the renderer and `layout.chrome_box`: the label
    hangs under the disc, so a badge whose disc cleared the subtitle band could
    still print its caption through the words — and two adjacent badges could
    print their captions through each other (`EVERY 12 H` / `TIDE` at
    fundy_tide 11.00 s), which is why the label's width counts too.
    """
    r = float(e.get('d') or 112) / 2.0
    spr = _bubble_label_sprite(e)
    half_w = r
    bottom = y + r
    if spr is not None:
        half_w = max(half_w, spr.width / 2.0)
        bottom = max(bottom, y + r + spr.height * 1.1)   # centring in draw_iconbubble
    return (x - half_w, y - r, x + half_w, bottom)


def draw_iconbubble(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.28, 0.20)
    if al <= 0:
        return
    x, y = view(e['lon'], e['lat'])
    ddx, ddy = e.get('_chrome_dxy') or (0.0, 0.0)
    x, y = x + float(ddx), y + float(ddy)
    if not (-160 <= x <= W + 160 and -160 <= y <= H + 160):
        return
    d = float(e['d'])
    r = d / 2.0
    # where the stand lands
    if e.get('target'):
        tx, ty = view(e['target'][0], e['target'][1])
        tx, ty = tx + float(ddx), ty + float(ddy)
    else:
        tx, ty = x, y + float(e.get('stand') or 110)
    # the subtitle band: lift the badge (and its label) clear of it, and stop
    # the leader at the band line instead of printing through the words
    band_top = None
    if e.get('band', 'auto') not in (False, 'off', 'none', 'no'):
        band_top = float(caption_band_top())
        ext_bottom = bubble_extent(e, x, y)[3]
        need = ext_bottom - (band_top - BAND_CLEAR)
        if need > 0:
            y -= need
            ty -= need if not e.get('target') else 0.0
            e['_bubble_lifted'] = round(float(need), 1)
    dx, dy = tx - x, ty - y
    dist = math.hypot(dx, dy) or 1.0
    ux, uy = dx / dist, dy / dist
    sx, sy = x + ux * (r + 4), y + uy * (r + 4)
    tx0, ty0 = tx, ty
    cut = 0.0
    if band_top is not None and max(sy, ty) > band_top:
        if sy >= band_top:
            # the badge itself is at the line: keep a hairline pointing at it
            sy = band_top
            cut = dist
        else:
            f = (band_top - sy) / max(1e-6, ty0 - sy)
            tx0 = sx + (tx0 - sx) * f
            cut = math.hypot(tx0 - tx, band_top - ty)
            tx0, ty0 = tx0, band_top
        e['_bubble_trim'] = round(float(cut), 1)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d_ = ImageDraw.Draw(layer)
    # leader stand: dark hairline under a white 3 px line
    d_.line([(sx, sy), (tx0, ty0)], fill=(0, 0, 0, 110), width=int(e['stroke']) + 2)
    d_.line([(sx, sy), (tx0, ty0)], fill=(255, 255, 255, 245), width=int(e['stroke']))
    if cut <= 0.0:
        d_.ellipse([tx0 - 6, ty0 - 6, tx0 + 6, ty0 + 6], fill=(255, 255, 255, 250))
    # bubble: shadow, field disc, icon, ring
    shadow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse([x - r + 3, y - r + 7, x + r + 3, y + r + 7],
                                   fill=(0, 0, 0, 105))
    layer.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(6)))
    d_.ellipse([x - r, y - r, x + r, y + r], fill=tuple(e['field']) + (255,))
    ip = icon_path(e['icon'])
    if ip is not None:
        ic = _white_icon(ip, d * 0.60)
        layer.alpha_composite(ic, (int(x - ic.width / 2), int(y - ic.height / 2)))
    rw = max(4, int(round(d * 0.075)))
    d_.ellipse([x - r, y - r, x + r, y + r], outline=tuple(e['ring']) + (255,),
               width=rw)
    spr = _bubble_label_sprite(e)
    if spr is not None:
        paste(layer, spr, x + (spr.width / 2 - r) * 0.0, y + r + spr.height * 0.6, 1.0, 1.0)
    paste(fr, layer, W / 2, H / 2, al, sc)
    e['_bubble_box'] = (x - r, y - r, x + r, y + r)
    if spr is not None:
        e['_bubble_label_box'] = (x - spr.width / 2.0,
                                  y + r + spr.height * 0.1,
                                  x + spr.width / 2.0,
                                  y + r + spr.height * 1.1)
    e['_bubble_extent'] = bubble_extent(e, x, y)
    e['_bubble_stand'] = (sx, sy, tx0, ty0)
    e['_bubble_band_top'] = band_top


# --------------------------------------------------------------------------- #
# 4. FlagCard — small clean flag card beside a filled country
# --------------------------------------------------------------------------- #
FLAG_ISO_EXTRA = {'south korea': 'KR', 'korea': 'KR', 'north korea': 'KP'}
FLAG_URL_EXTRA = {
    'KR': 'https://upload.wikimedia.org/wikipedia/commons/thumb/0/09/Flag_of_South_Korea.svg/1280px-Flag_of_South_Korea.svg.png',
    'KP': 'https://upload.wikimedia.org/wikipedia/commons/thumb/5/51/Flag_of_North_Korea.svg/1280px-Flag_of_North_Korea.svg.png',
}


def _load_flag(country):
    from .extras import load_flag, FLAG_ISO, FLAG_URLS
    key = str(country or '').strip().lower()
    iso = FLAG_ISO_EXTRA.get(key)
    if iso:
        FLAG_ISO.setdefault(key, iso)
        if iso not in FLAG_URLS:
            FLAG_URLS[iso] = FLAG_URL_EXTRA[iso]
    return load_flag(country)


def FlagCard(country, lon, lat, a, b, w=150, tilt=-5.0, border=6, host=None,
             fill_from=None, txt=None):
    """Small flag card (white border, slight tilt, soft shadow).

    NO_FLAG_CARD used to ban this outright; the rule now allows it only beside a
    fill of the same country, which is what `fill_from` records for QC.
    """
    e = dict(kind=KIND_FLAGCARD, country=str(country), lon=float(lon), lat=float(lat),
             a=float(a), b=float(b), w=float(w), tilt=float(tilt or 0.0),
             border=int(border), fill_from=fill_from,
             txt=txt or f'flagcard:{country}', layer='top')
    return _emit(e, host)


def draw_flagcard(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.25, 0.20)
    if al <= 0:
        return
    flag = _load_flag(e['country'])
    if flag is None:
        return
    wpx = int(e['w'])
    hpx = max(1, int(round(wpx * flag.height / max(1, flag.width))))
    body = flag.resize((wpx, hpx), Image.LANCZOS)
    b = int(e['border'])
    card = Image.new('RGBA', (wpx + b * 2, hpx + b * 2), (0, 0, 0, 0))
    ImageDraw.Draw(card).rectangle([0, 0, card.width - 1, card.height - 1],
                                   fill=(255, 255, 255, 255))
    card.alpha_composite(body, (b, b))
    if e.get('tilt'):
        card = card.rotate(-float(e['tilt']), expand=True, resample=Image.BICUBIC)
    shadow = Image.new('RGBA', card.size, (0, 0, 0, 0))
    shadow.alpha_composite(card)
    shadow = shadow.filter(ImageFilter.GaussianBlur(7))
    shadow.putalpha(shadow.getchannel('A').point(lambda v: int(v * 0.55)))
    x, y = view(e['lon'], e['lat'])
    paste(fr, shadow, x + 4, y + 8, al, sc)
    paste(fr, card, x, y, al, sc)
    e['_flagcard_box'] = (x - card.width / 2, y - card.height / 2,
                          x + card.width / 2, y + card.height / 2)


# --------------------------------------------------------------------------- #
# 5. ArchivePhotoCard — white-framed archive photo, tilt + slide + motion blur
# --------------------------------------------------------------------------- #
def _resolve_photo(src):
    src = str(src or '')
    if not src:
        return None
    p = None
    from pathlib import Path
    cand = Path(src)
    if cand.is_absolute() and cand.is_file():
        p = cand
    else:
        for d in ('assets/portraits', 'assets/portraits/cut', 'assets/graphics',
                  'assets/icons/props', 'data'):
            c = ROOT / d / src
            if c.is_file():
                p = c
                break
        if p is None:
            c = ROOT / src
            if c.is_file():
                p = c
    return p


def ArchivePhotoCard(src, a, b, w=520, tilt=-7.0, lon=None, lat=None, xy=None,
                     slide=(0, 190), blur=True, label=None, label_font='cinzel_bold',
                     label_fs=32, label_col=None, label_track=None, oval=None,
                     frame=16, shape='rect', host=None, txt=None):
    """White-framed archive photograph that slides up and settles at a tilt.

    `oval`: ``{"x":-0.1,"y":0.0,"w":0.7,"h":0.45,"rot":-6}`` draws the hand-drawn
    yellow marker ring over the photo (card-local fractions).

    `shape='hex'`: the 27-Years inset (hexagon portrait, thick white border,
    drop shadow) — a still card, so it does not slide; `frame` sets the border.
    """
    e = dict(kind=KIND_ARCHIVE, src=str(src), a=float(a), b=float(b), w=float(w),
             tilt=float(tilt or 0.0),
             lon=float(lon) if lon is not None else None,
             lat=float(lat) if lat is not None else None,
             xy=tuple(xy) if xy else None,
             slide=tuple(slide or (0, 0)), blur=bool(blur),
             label=label, label_font=str(label_font), label_fs=int(label_fs),
             label_col=tuple(label_col) if label_col else None,
             label_track=float(label_track) if label_track is not None else None,
             font_path=_face(str(label_font)) if label else None,
             oval=oval, frame=int(frame), shape=str(shape or 'rect'),
             txt=txt or f'archive:{src}', layer='top')
    return _emit(e, host)


def HexInset(src, a, b, w=470, xy=None, lon=None, lat=None, frame=22, tilt=0.0,
             host=None, txt=None):
    """Hexagonal archive portrait (27 Years 0.2 s): thick white border + shadow."""
    return ArchivePhotoCard(src, a, b, w=w, tilt=tilt, lon=lon, lat=lat, xy=xy,
                            slide=(0, 0), blur=False, frame=frame, shape='hex',
                            host=host, txt=txt or f'hexinset:{src}')


def _hex_pts(cx, cy, rx, ry):
    return [(cx - rx, cy), (cx - rx / 2.0, cy - ry), (cx + rx / 2.0, cy - ry),
            (cx + rx, cy), (cx + rx / 2.0, cy + ry), (cx - rx / 2.0, cy + ry)]


def _hex_card(im, w, frame):
    """White hexagonal frame around `im`, flat top/bottom, points left/right."""
    rx = w / 2.0
    ry = rx * math.sqrt(3) / 2.0
    b = max(0, int(frame))
    RX, RY = rx + b, ry + b * math.sqrt(3) / 2.0
    cw, ch = int(round(RX * 2)), int(round(RY * 2))
    out = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.polygon(_hex_pts(cw / 2.0, ch / 2.0, RX, RY), fill=(248, 247, 243, 255))
    # cover-fit the photo inside the inner hexagon
    tw, th = int(round(w)), int(round(ry * 2))
    src = im.convert('RGB')
    k = max(tw / max(1, src.width), th / max(1, src.height))
    src = src.resize((max(1, int(round(src.width * k))), max(1, int(round(src.height * k))) ),
                     Image.LANCZOS)
    ox = (src.width - tw) // 2
    oy = (src.height - th) // 2
    src = src.crop((ox, oy, ox + tw, oy + th))
    mask = Image.new('L', (cw, ch), 0)
    ImageDraw.Draw(mask).polygon(_hex_pts(cw / 2.0, ch / 2.0, rx, ry), fill=255)
    photo = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    photo.paste(src.convert('RGBA'), (int((cw - tw) / 2.0), int((ch - th) / 2.0)))
    body = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    body.paste(photo, (0, 0), mask)
    out.alpha_composite(body)
    ImageDraw.Draw(out).line(_hex_pts(cw / 2.0, ch / 2.0, RX, RY) +
                             [_hex_pts(cw / 2.0, ch / 2.0, RX, RY)[0]],
                             fill=(214, 210, 201, 255), width=2)
    return out


CARD_LABEL_COL = (58, 52, 44)
CARD_LABEL_TRACK = 0.06          # em between glyphs; printed captions are tracked out


def _card_caption(text, fs, max_w, col=None, font='montserrat',
                  track=CARD_LABEL_TRACK, stroke=0):
    """Card-border caption: tracked caps, no outline, shrunk to fit the border.

    Measured defect (fundy_tide 35.00 s, `MINAS BASIN · NASA 1999`): the caption
    was drawn with `text_sprite`'s house default `stroke=7` at 30 px, i.e. an
    outline 23 % of the cap height on both sides. The strokes met between
    letters, the counters of A/S/R filled, and the whole caption printed as one
    dark bar (55 % ink, a single connected glyph run — measured).

    A caption printed on a photo border is quiet type on paper, so: no stroke,
    letters tracked apart, and the size shrinks until it keeps a margin on both
    sides of the card.
    """
    txt = ' '.join(str(text or '').upper().split())
    if not txt:
        return None
    path = _face(font)
    col = tuple(col or CARD_LABEL_COL)
    fs = max(12, int(fs))
    spr = _tracked_sprite(txt, fs, col, path, float(track), int(stroke))
    while spr.width > max(24, int(max_w)) and fs > 11:
        fs -= 1
        spr = _tracked_sprite(txt, fs, col, path, float(track), int(stroke))
    return spr


def card_label_metrics(spr):
    """Ink fraction and glyph runs of a caption sprite (QC reads these back).

    A clean tracked caption is ~20–30 % ink with one run per glyph; the heavy
    outline version measured 55 % ink in a single run, which is the defect the
    `ARCHIVE_LABEL_TYPO` gate looks for.
    """
    import numpy as np
    if spr is None:
        return dict(ink=0.0, runs=0, w=0, h=0)
    a = np.asarray(spr, np.float32)
    ink = a[:, :, 3] > 0.35
    if not ink.any():
        return dict(ink=0.0, runs=0, w=spr.width, h=spr.height)
    cols = ink.any(axis=0)
    runs = int(np.sum(cols[1:] & ~cols[:-1])) + (1 if cols[0] else 0)
    return dict(ink=float(ink.mean()), runs=int(runs), w=int(spr.width),
                h=int(spr.height))


def _archive_sprite(e):
    cache = e.get('_arch_spr')
    if cache:
        return cache
    p = _resolve_photo(e['src'])
    if p is None:
        return None
    im = Image.open(p).convert('RGB')
    if str(e.get('shape') or 'rect') == 'hex':
        card = _hex_card(im, float(e['w']), int(e.get('frame') or 20))
        if e.get('tilt'):
            card = card.rotate(-float(e['tilt']), expand=True, resample=Image.BICUBIC)
        e['_arch_spr'] = card
        return card
    wpx = int(e['w'])
    hpx = max(1, int(round(wpx * im.height / max(1, im.width))))
    im = im.resize((wpx, hpx), Image.LANCZOS)
    fr_pad = int(e['frame'])
    cap = _card_caption(e.get('label'), int(e.get('label_fs') or 30),
                        wpx + fr_pad * 2 - fr_pad * 2 - 26,
                        col=e.get('label_col'), font=e.get('label_font') or 'montserrat',
                        track=float(e.get('label_track') if e.get('label_track') is not None
                                    else CARD_LABEL_TRACK)) if e.get('label') else None
    cap_h = cap.height if cap is not None else 0
    bottom = fr_pad + max(cap_h + 14, int(fr_pad * 2.2)) if cap is not None else fr_pad
    card = Image.new('RGBA', (wpx + fr_pad * 2, hpx + fr_pad + bottom),
                     (250, 249, 245, 255))
    card.alpha_composite(im.convert('RGBA'), (fr_pad, fr_pad))
    ImageDraw.Draw(card).rectangle([0, 0, card.width - 1, card.height - 1],
                                   outline=(210, 205, 195, 255), width=1)
    if cap is not None:
        # a printed caption sits on the border, optically centred in it
        cy = card.height - bottom / 2.0
        paste(card, cap, card.width / 2, cy, 1.0, 1.0)
        m = card_label_metrics(cap)
        e['_card_label'] = dict(text=' '.join(str(e['label']).upper().split()),
                                ink=round(m['ink'], 3), runs=m['runs'],
                                w=m['w'], h=m['h'])
    ov = e.get('oval')
    if ov:
        layer = Image.new('RGBA', card.size, (0, 0, 0, 0))
        cx = card.width / 2.0 + float(ov.get('x') or 0) * wpx
        cy = fr_pad + hpx / 2.0 + float(ov.get('y') or 0) * hpx
        _draw_marker_oval(layer, cx, cy, float(ov.get('w') or 0.6) * wpx,
                          float(ov.get('h') or 0.4) * hpx,
                          float(ov.get('rot') or 0), MARKER_YELLOW,
                          int(ov.get('width') or 7), int(ov.get('seed') or 5))
        card.alpha_composite(layer)
    if e.get('tilt'):
        card = card.rotate(-float(e['tilt']), expand=True, resample=Image.BICUBIC)
    e['_arch_spr'] = card
    return card


def draw_archive(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.22, 0.20)
    if al <= 0:
        return
    card = _archive_sprite(e)
    if card is None:
        return
    if e.get('lon') is not None and e.get('lat') is not None:
        x, y = view(e['lon'], e['lat'])
        x += e.get('xy', (0, 0))[0] if e.get('xy') else 0
        y += e.get('xy', (0, 0))[1] if e.get('xy') else 0
    else:
        x, y = e.get('xy') or (W * 0.5, H * 0.55)
    p = ease(min(1.0, max(0.0, (t - e['a']) / 0.45)))
    sx, sy = e.get('slide') or (0, 0)
    if str(e.get('shape') or 'rect') == 'hex':
        # a still inset: no slide ghosts, but the same shadow and settle
        shadow = Image.new('RGBA', card.size, (0, 0, 0, 0))
        shadow.alpha_composite(card)
        shadow = shadow.filter(ImageFilter.GaussianBlur(18))
        shadow.putalpha(shadow.getchannel('A').point(lambda v: int(v * 0.62)))
        paste(fr, shadow, x + 8, y + 16, al, sc)
        paste(fr, card, x, y, al, sc)
        e['_arch_box'] = (x - card.width / 2, y - card.height / 2,
                          x + card.width / 2, y + card.height / 2)
        e['_arch_y'] = (x, y)
        return
    px, py = x + sx * (1 - p), y + sy * (1 - p)
    shadow = Image.new('RGBA', card.size, (0, 0, 0, 0))
    shadow.alpha_composite(card)
    shadow = shadow.filter(ImageFilter.GaussianBlur(14))
    shadow.putalpha(shadow.getchannel('A').point(lambda v: int(v * 0.60)))
    paste(fr, shadow, px + 10, py + 18, al, sc)
    if e.get('blur') and p < 0.98:
        # motion-blur ghosts along the slide direction, fading as it settles
        fade = (1 - p)
        for i, step in enumerate((0.30, 0.58, 0.82)):
            gx = px + sx * (1 - p) * step * 0.4
            gy = py + sy * (1 - p) * step * 0.4
            paste(fr, card, gx, gy, al * 0.30 * fade, sc)
    paste(fr, card, px, py, al, sc)
    e['_arch_box'] = (px - card.width / 2, py - card.height / 2,
                      px + card.width / 2, py + card.height / 2)
    e['_arch_y'] = (px, py)


# --------------------------------------------------------------------------- #
# 6. Bloom — highlight bloom post pass (country outline / route neon)
# --------------------------------------------------------------------------- #
def Bloom(a, b, radius=16, strength=0.55, threshold=0.62, tint=None, q=4,
          host=None, txt=None):
    e = dict(kind=KIND_BLOOM, a=float(a), b=float(b), radius=float(radius),
             strength=float(strength), threshold=float(threshold),
             tint=tuple(tint) if tint else None, q=int(q),
             txt=txt or 'bloom', layer='fx')
    return _emit(e, host)


def draw_bloom(fr, view, e, t):
    al, _ = env(t, e['a'], e['b'], 0.30, 0.30)
    if al <= 0:
        return
    q = max(2, int(e.get('q') or 4))
    arr = np.asarray(fr.convert('RGB'), dtype=np.float32)
    lum = (arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114) / 255.0
    thr = float(e.get('threshold') or 0.62)
    m = np.clip((lum - thr) / max(1e-3, 1.0 - thr), 0.0, 1.0)
    if m.max() <= 0:
        return
    small = Image.fromarray((m * 255).astype(np.uint8), 'L').resize(
        (max(1, W // q), max(1, H // q)), Image.BILINEAR)
    small = small.filter(ImageFilter.GaussianBlur(max(1.0, float(e['radius']) / q)))
    mask = np.asarray(small.resize((W, H), Image.BILINEAR), dtype=np.float32) / 255.0
    mask *= float(e.get('strength') or 0.5) * al
    if mask.max() <= 0:
        return
    src = arr.copy()
    tint = e.get('tint')
    if tint:
        glow = np.array(tint, np.float32)[None, None, :] * mask[:, :, None]
        out = 255.0 - (255.0 - src) * (255.0 - np.clip(glow, 0, 255)) / 255.0
    else:
        out = src + src * mask[:, :, None] * 0.9 + 60.0 * mask[:, :, None]
    out = np.clip(out, 0, 255)
    e['_bloom_gain'] = float(mask[mask > 0.02].mean()) if (mask > 0.02).any() else 0.0
    rgb = Image.fromarray(out.astype(np.uint8))
    fr.paste(rgb, (0, 0))


# --------------------------------------------------------------------------- #
# 7. NeonLine — glowing route / fence line
# --------------------------------------------------------------------------- #
def NeonLine(pts, a, b, col=None, w=7, glow=26, draw_s=0.9, dash=None,
             host=None, txt=None):
    """Glowing line through lon/lat points (fence, border, cable)."""
    e = dict(kind=KIND_NEON, pts=[(float(p[0]), float(p[1])) for p in pts],
             a=float(a), b=float(b), col=tuple(col or (0, 226, 255)),
             w=int(w), glow=float(glow), draw_s=float(draw_s), dash=dash,
             txt=txt or 'neon_line', layer='over')
    return _emit(e, host)


def draw_neon(fr, view, e, t):
    al, _ = env(t, e['a'], e['b'], 0.30, 0.25)
    if al <= 0:
        return
    pts = [(p[0], p[1]) for p in project_path(view, e['pts'])]
    if len(pts) < 2:
        return
    p = ease(min(1.0, max(0.0, (t - e['a']) / max(0.1, float(e.get('draw_s') or 0.9)))))
    n = max(2, int(round(len(pts) * p)))
    pts = pts[:n]
    if len(pts) < 2:
        return
    col = tuple(e['col'])
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(glow)
    d.line(pts, fill=col + (int(150 * al),), width=int(e['w']) * 4, joint='curve')
    glow = glow.filter(ImageFilter.GaussianBlur(float(e.get('glow') or 26) / 3.0))
    fr.alpha_composite(glow)
    core = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(core)
    d.line(pts, fill=col + (int(235 * al),), width=int(e['w']), joint='curve')
    d.line(pts, fill=(255, 255, 255, int(230 * al)), width=max(1, int(e['w']) // 3),
           joint='curve')
    fr.alpha_composite(core)
    e['_neon_len'] = len(pts)


# --------------------------------------------------------------------------- #
# 8. PlateStyle — per-beat plate presets (sand / sepia / blueprint) with a fade
# --------------------------------------------------------------------------- #
def PlateStyle(style='sand', a=0, b=10, host=None, **override):
    """Replace the map body with a reference plate for [a, b], cross-faded."""
    e = dict(kind=KIND_PLATE, style=str(style), a=float(a), b=float(b),
             txt=f'plate:{style}', layer='plate')
    e.update({k: override[k] for k in override})
    return _emit(e, host)


PLATE_KEYS = ('land_rgb', 'sea_rgb', 'coast_rgb', 'coast_w', 'res', 'simplify_deg',
              'relief', 'variant', 'sat', 'contrast', 'brightness', 'land_mix',
              'sea_mix', 'coast_smooth_px', 'coast_smooth_method', 'grid_px',
              'grid_col', 'grain', 'vignette', 'paper', 'fibers')


def _plate_paint_blend(fr, view, e, t, al):
    """paint_basemap writes the whole frame; blend it back with `al`."""
    tmp = fr.copy()
    from .basemap_style import paint_basemap
    kw = {k: e[k] for k in PLATE_KEYS if k in e and e[k] is not None}
    paint_basemap(tmp, view, style=e['style'], **kw)
    base = fr.convert('RGB')
    over = tmp.convert('RGB')
    blend = Image.blend(base, over, max(0.0, min(1.0, al)))
    fr.paste(blend, (0, 0))


# paint_basemap replaces the frame outright, so the element-level fade has to
# blend: plain paint at alpha 1, blended paint while the plate fades in/out.
def plate_covers(elements, t, tol=0.999):
    """True when a plate replaces the whole frame at `t` (alpha 1).

    A full-alpha plate paints every pixel, so anything drawn underneath it is
    discarded. The photo finish in `_draw_stack` costs about 1.7 s a frame; when
    a plate covers the frame it can be skipped without changing a pixel.
    """
    for e in elements or []:
        if e.get('kind') != KIND_PLATE:
            continue
        al, _ = env(t, e.get('a'), e.get('b'), 0.32, 0.28)
        if al >= tol:
            return True
    return False


def draw_plate(fr, view, e, t):
    al, _ = env(t, e['a'], e['b'], 0.32, 0.28)
    if al <= 0:
        return
    before = np.asarray(fr.convert('RGB'), dtype=np.float32)
    if al >= 0.999:
        from .basemap_style import paint_basemap
        kw = {k: e[k] for k in PLATE_KEYS if k in e and e[k] is not None}
        paint_basemap(fr, view, style=e['style'], **kw)
    else:
        _plate_paint_blend(fr, view, e, t, al)
    after = np.asarray(fr.convert('RGB'), dtype=np.float32)
    e['_plate_delta'] = float(np.abs(after - before).mean())
    e['_plate_style'] = e['style']
    e['_plate_mean_v'] = float((after.max(axis=2).mean()) / 255.0)


DRAW = {
    KIND_WORDMARK: draw_wordmark,
    KIND_MARKER: draw_marker,
    KIND_BUBBLE: draw_iconbubble,
    KIND_FLAGCARD: draw_flagcard,
    KIND_ARCHIVE: draw_archive,
    KIND_BLOOM: draw_bloom,
    KIND_NEON: draw_neon,
    KIND_PLATE: draw_plate,
}


# =========================================================================== #
# TIER-1 DEVICES — the ten-million-view set (work/ggt_deep_channel_bible.md §3/§5)
# =========================================================================== #
# What the top eight hits add on top of the 2026 hook devices above, with the
# frame each one was measured on:
#
# | device | reference |
# |---|---|
# | `HatchedFill` | Spain `f3DnZlduEoE` 0.84 s / 10.0 s — orange diagonal hatch + white outline, three countries hatched at 10 s |
# | `CountUpPictogram` | 80% Line `p5DfhG_DKSk` 0.6–2.7 s — glowing cyan 27%→80% over a row of ten white figures |
# | `StrikethroughLabel` | Caspian `xGmyqt_Ild0` 2.75 s — a red stroke through the word "Sea" |
# | `MeasureArrow` | 27 Years `mtXDt-TJht4` 55.1 s — white double-headed arrow between the Diomedes, "80 km" |
# | `RankBadge` | Brazil `_t8ujQL3xnY` 0.9–2.7 s — yellow "#1" replaced by "#5" above the land |
# | `KineticEmphasis` | Spain 1.65 s — oversized red "NOT" with a white outline, rolling diagonal |
# | `HexInset` (`ArchivePhotoCard shape='hex'`) | 27 Years 0.2 s — hexagon portrait, thick white border, drop shadow |
# | `LeaderLabel` | Diomede `kBR3Wi-fmns` 28.1 s — white name + hairline leader + dot on the village |
# | `PlateStyle('dark')` | Spain 10.0 s — near-black plate, grey coast, hatched fills stay readable |
# | `opening_hook` | Darien `ulmKClgP85g` 0.21→0.84→1.66→2.61 s — the 0–3 s rhythm every hit shares |
#
# Role colour is a *rule*, not a palette: red is prohibition/correction, yellow
# is rank/route, cyan is data (bible §4-3). `role_color()` is the single source.

KIND_HATCHED = 'factory_hatchedfill'
KIND_PICTO = 'factory_countuppict'
KIND_STRIKE = 'factory_strike'
KIND_MEASURE = 'factory_measure'
KIND_RANK = 'factory_rankbadge'
KIND_EMPHASIS = 'factory_emphasis'
KIND_HEX = 'factory_hexinset'
KIND_LEADER = 'factory_leaderlabel'

ACCENT_RED = (193, 28, 18)          # #C11C12 — measured off the Spain hatch
ACCENT_RED_BRIGHT = (214, 38, 28)   # the Caspian strike reads lighter than the fill
ACCENT_YELLOW = (255, 196, 0)       # #FFC400 — rank badge / route
ACCENT_CYAN = (53, 208, 232)        # #35D0E8 — data figure
HATCH_ORANGE = (214, 118, 42)       # Spain's fill at 0.84 s
ROLE_COLORS = {
    'no': ACCENT_RED, 'ban': ACCENT_RED, 'fix': ACCENT_RED, 'danger': ACCENT_RED,
    'rank': ACCENT_YELLOW, 'route': ACCENT_YELLOW, 'arrow': ACCENT_YELLOW,
    'num': ACCENT_CYAN, 'data': ACCENT_CYAN, 'figure': ACCENT_CYAN,
    'neutral': WHITE, 'white': WHITE,
}
ROLE_MEANING = {
    'no': 'prohibition / correction', 'ban': 'prohibition / correction',
    'fix': 'correction', 'danger': 'danger',
    'rank': 'rank / route', 'route': 'rank / route', 'arrow': 'route',
    'num': 'data figure', 'data': 'data figure', 'figure': 'data figure',
    'neutral': 'body copy', 'white': 'body copy',
}
SILHOUETTE_DIR = 'assets/icons/silhouette'


def role_color(role, default=WHITE):
    """Colour for a caption/type role. Unknown roles fall back to body white."""
    return ROLE_COLORS.get(str(role or '').strip().lower(), tuple(default))


def caption_tokens(text):
    """Split caption markup into (word, role) pairs.

    `{num:80%} live east` → ``[('80%', 'num'), ('live', None), ('east', None)]``.
    Unmarked copy keeps role None (body white), so every existing caption that
    has no braces renders exactly as before.
    """
    out = []
    raw = str(text or '')
    for chunk in raw.split():
        if chunk.startswith('{') and ':' in chunk and chunk.endswith('}'):
            role, word = chunk[1:-1].split(':', 1)
            for w in word.split():
                out.append((w, role.strip().lower()))
        else:
            out.append((chunk, None))
    return out


def caption_plain(text):
    """Caption text with the role markup stripped (what the viewer reads)."""
    return ' '.join(w for w, _r in caption_tokens(text))


def caption_highlights(text):
    """`highlights=` list for KineticTrail: (token, role colour) per marked word."""
    return [(w, role_color(r)) for w, r in caption_tokens(text) if r]


# --------------------------------------------------------------------------- #
# 9. HatchedFill — the second way to colour a country (Spain 0.84 s / 10 s)
# --------------------------------------------------------------------------- #
def _shade(col, k=0.62):
    return tuple(max(0, min(255, int(c * k))) for c in tuple(col)[:3])


def HatchedFill(country=None, a=0.0, b=10.0, rings=None, col=None, hatch_col=None,
                spacing=20, width=3, angle=45.0, alpha=0.55, hatch_alpha=0.85,
                outline=(255, 255, 255), outline_w=5, draw_on=0.9, host=None,
                txt=None):
    """Flat fill + diagonal hatch clipped to a country polygon, white outline.

    The reference swaps the *way a country is coloured* inside one film: flat
    fill (UK red), hatched fill (Spain orange), flag card, glow dot. This is the
    hatched one. `angle` is degrees clockwise from horizontal (45 = the Spain
    frame); `spacing`/`width` are screen pixels at the element's own zoom, so a
    dive keeps the same stripe count only if the beat holds the zoom.
    """
    if rings is None and country:
        try:
            from .boundary import country_rings
            rings = country_rings(str(country))
        except Exception:
            rings = []
    col = tuple(col or HATCH_ORANGE)
    e = dict(kind=KIND_HATCHED, rings=list(rings or []), country=country,
             a=float(a), b=float(b), col=col,
             hatch_col=tuple(hatch_col or _shade(col, 0.58)),
             spacing=int(spacing), width=int(width), angle=float(angle),
             alpha=float(alpha), hatch_alpha=float(hatch_alpha),
             outline=tuple(outline or (255, 255, 255)), outline_w=int(outline_w),
             draw_on=float(draw_on),
             txt=txt or f'hatchfill:{country or "zone"}', layer='under')
    return _emit(e, host)


def _ring_screen_pts(view, rings):
    out = []
    for ring in rings or []:
        pts = [(float(p[0]), float(p[1])) for p in project_path(view, ring)]
        if len(pts) >= 3:
            out.append(pts)
    return out


def draw_hatched(fr, view, e, t):
    al, _ = env(t, e['a'], e['b'], 0.30, 0.22)
    if al <= 0:
        return
    polys = _ring_screen_pts(view, e.get('rings'))
    if not polys:
        return
    mask = Image.new('L', (W, H), 0)
    md = ImageDraw.Draw(mask)
    xs, ys = [], []
    for pts in polys:
        md.polygon(pts, fill=255)
        xs.append(min(p[0] for p in pts))
        xs.append(max(p[0] for p in pts))
        ys.append(min(p[1] for p in pts))
        ys.append(max(p[1] for p in pts))
    cover = float(np.asarray(mask, dtype=np.uint8).mean()) / 255.0
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    fill = Image.new('RGBA', (W, H), tuple(e['col']) + (int(255 * al * float(e['alpha'])),))
    ov.paste(fill, (0, 0), mask)
    # diagonal hatch, clipped to the same polygon
    sp = max(6, int(e.get('spacing') or 20))
    ww = max(1, int(e.get('width') or 3))
    ang = math.radians(float(e.get('angle') or 45.0))
    dx, dy = math.cos(ang), math.sin(ang)
    px, py = -dy, dx
    L = math.hypot(W, H)
    cx, cy = W / 2.0, H / 2.0
    hat = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hat)
    n = int(L / sp) + 2
    hcol = tuple(e.get('hatch_col') or _shade(e['col']))
    ha = int(255 * al * float(e.get('hatch_alpha') or 0.85))
    for i in range(-n, n + 1):
        ox, oy = cx + px * i * sp, cy + py * i * sp
        hd.line([(ox - dx * L, oy - dy * L), (ox + dx * L, oy + dy * L)],
                fill=hcol + (ha,), width=ww)
    hat.putalpha(ImageChops.multiply(hat.getchannel('A'), mask))
    ov.alpha_composite(hat)
    fr.alpha_composite(ov)
    # white outline, drawn on over `draw_on` seconds
    if int(e.get('outline_w') or 0) > 0:
        from .core import partial as _partial
        u = ease(min(1.0, max(0.0, (t - float(e['a'])) / max(0.1, float(e.get('draw_on') or 0.9)))))
        if u > 0:
            ow = int(e['outline_w'])
            layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(layer)
            for pts in polys:
                Q = _partial(pts + [pts[0]], u)
                if len(Q) < 2:
                    continue
                d.line(Q, fill=(12, 14, 18, int(120 * al)), width=ow + 3, joint='curve')
                d.line(Q, fill=tuple(e.get('outline') or (255, 255, 255)) + (int(240 * al),),
                       width=ow, joint='curve')
            fr.alpha_composite(layer.filter(ImageFilter.GaussianBlur(0.6)))
    e['_hatch_cover'] = cover
    e['_hatch_box'] = (min(xs), min(ys), max(xs), max(ys)) if xs else None


# --------------------------------------------------------------------------- #
# 10. CountUpPictogram — glowing figure over a row of silhouettes (80% Line)
# --------------------------------------------------------------------------- #
def _silhouette_path(name):
    name = str(name or 'person').strip()
    if name.lower().endswith('.png'):
        p = ROOT / SILHOUETTE_DIR / name
        return p if p.is_file() else None
    for cand in (f'{name}_white.png', f'{name}.png', f'{name}_red.png'):
        p = ROOT / SILHOUETTE_DIR / cand
        if p.is_file():
            return p
    return None


def _tinted(path, col, px, alpha=255):
    im = Image.open(path).convert('RGBA')
    w = max(1, int(px))
    h = max(1, int(round(im.height * w / max(1, im.width))))
    im = im.resize((w, h), Image.LANCZOS)
    tint = Image.new('RGBA', im.size, tuple(col) + (255,))
    tint.putalpha(ImageChops.multiply(im.getchannel('A'),
                                      Image.new('L', im.size, int(alpha))))
    return tint


def CountUpPictogram(value, a, b, unit='%', label='', icon='person', n=10,
                     fs=170, xy=None, lon=None, lat=None, icon_px=90, gap=16,
                     col=None, icon_col=None, dim_col=(150, 156, 162),
                     glow=12, tick=0.9, fill=None, host=None, txt=None):
    """Figure counts up (0 → value) above a pictogram row that fills with it.

    Reference `p5DfhG_DKSk` 0.6–2.7 s: cyan 27% climbing to 80%, ten white
    figures filled left to right, the last one drawn smaller and faded. The
    icons come from the frozen `assets/icons/silhouette` library (no new art).
    """
    try:
        num = float(str(value).replace('%', '').replace(',', '').strip())
    except ValueError:
        num = 0.0
    e = dict(kind=KIND_PICTO, value=num, a=float(a), b=float(b),
             unit=str(unit or ''), label=str(label or ''),
             icon=str(icon or 'person'), n=int(n), fs=int(fs),
             xy=tuple(xy or (W * 0.30, H * 0.42)),
             lon=float(lon) if lon is not None else None,
             lat=float(lat) if lat is not None else None,
             icon_px=int(icon_px), gap=int(gap),
             col=tuple(col or ACCENT_CYAN), icon_col=tuple(icon_col or WHITE),
             dim_col=tuple(dim_col or (150, 156, 162)),
             glow=float(glow or 0), tick=float(tick or 0.9),
             fill=float(fill) if fill is not None else None,
             txt=txt or f'countup:{int(num)}{unit}', layer='top', chrome=True)
    return _emit(e, host)


def _picto_count(e, shown):
    n = max(1, int(e.get('n') or 10))
    frac = e.get('fill')
    if frac is None:
        frac = shown / 100.0 if str(e.get('unit') or '') == '%' else shown / max(1e-6, float(e.get('value') or 1))
    return max(0, min(n, int(round(float(frac) * n))))


def draw_countup_picto(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.14, 0.18)
    if al <= 0:
        return
    if e.get('lon') is not None and e.get('lat') is not None and view is not None:
        x, y = view(e['lon'], e['lat'])
        x += 0.0
    else:
        x, y = e.get('xy') or (W * 0.30, H * 0.42)
    dur = max(0.15, float(e.get('tick') or 0.9))
    u = ease(min(1.0, max(0.0, (t - float(e['a'])) / dur)))
    shown = float(e.get('value') or 0) * u
    num_txt = f'{shown:,.0f}' if abs(shown) >= 10000 else f'{shown:.0f}'
    txt = f"{num_txt}{e.get('unit') or ''}"
    fs = int(e.get('fs') or 150)
    col = tuple(e.get('col') or ACCENT_CYAN)
    spr = _serif_sprite(txt, fs, col, 'montserrat', glow=float(e.get('glow') or 0),
                        stroke=0, shadow=dict(dx=2, dy=4, blur=6, col=(0, 0, 0), alpha=200))
    pasted = paste(fr, spr, x, y, al, sc)
    # pictogram row under the figure
    n = max(1, int(e.get('n') or 10))
    app = _silhouette_path(e.get('icon') or 'person')
    ipx = int(e.get('icon_px') or 90)
    gapx = int(e.get('gap') or 16)
    filled = _picto_count(e, shown)
    row_w = n * ipx + (n - 1) * gapx
    # the row is the evidence: it may not run off the frame, so it shrinks (and
    # the whole group re-centres) instead of being cropped by the safe area
    max_w = 0.80 * W
    if row_w > max_w:
        k = max_w / float(row_w)
        ipx = max(16, int(ipx * k))
        gapx = max(4, int(gapx * k))
        row_w = n * ipx + (n - 1) * gapx
    x = min(max(x, row_w / 2.0 + 26.0), W - row_w / 2.0 - 26.0)
    dim_px = int(ipx * 0.82)
    x0 = x - row_w / 2.0 + ipx / 2.0
    ry = y + spr.height * 0.42 + ipx * 0.62
    row = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    shade = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for i in range(n):
        cx = x0 + i * (ipx + gapx)
        on = i < filled
        if app is not None:
            if on:
                ic = _tinted(app, tuple(e.get('icon_col') or WHITE), ipx, 255)
            else:
                ic = _tinted(app, tuple(e.get('dim_col') or (150, 156, 162)), dim_px, 150)
        else:                                     # drawn fallback (never a 3D person)
            r = ipx / 2.0 if on else dim_px / 2.0
            ic = Image.new('RGBA', (int(r * 2) + 2, int(r * 2.6) + 2), (0, 0, 0, 0))
            dd = ImageDraw.Draw(ic)
            c = tuple(e.get('icon_col') if on else e.get('dim_col'))
            dd.ellipse([1, 1, r * 2, r * 2], fill=c + (255 if on else 150,))
            dd.rectangle([r * 0.35, r * 2, r * 1.65, r * 2.5], fill=c + (255 if on else 150,))
        row.alpha_composite(ic, (int(cx - ic.width / 2), int(ry - ic.height / 2)))
        silhouette = Image.new('RGBA', ic.size, (0, 0, 0, 0))
        silhouette.putalpha(ic.getchannel('A'))
        shade.alpha_composite(silhouette, (int(cx - ic.width / 2) + 3,
                                           int(ry - ic.height / 2) + 5))
    # a soft dark shadow under the row keeps white figures readable on bright land
    shade = shade.filter(ImageFilter.GaussianBlur(5))
    shade.putalpha(shade.getchannel('A').point(lambda v: int(v * 0.55 * al)))
    fr.alpha_composite(shade)
    if al < 0.999:
        row.putalpha(row.getchannel('A').point(lambda v: int(v * al)))
    fr.alpha_composite(row)
    if e.get('label'):
        lab = text_sprite(str(e['label']), size=int(fs * 0.26), col=WHITE, stroke=4,
                          font_path=_face('montserrat'),
                          shadow=dict(dx=2, dy=3, blur=4, col=(0, 0, 0), alpha=190))
        paste(fr, lab, x, ry + ipx * 1.05, al, 1.0)
    e['_pic_fill'] = filled
    e['_pic_n'] = n
    e['_pic_shown'] = shown
    e['_count_box'] = (x - spr.width / 2, y - spr.height / 2,
                       x + spr.width / 2, y + spr.height / 2)
    e['_row_box'] = (x - row_w / 2.0, ry - ipx, x + row_w / 2.0, ry + ipx)


# --------------------------------------------------------------------------- #
# 11. StrikethroughLabel — the correction gesture (Caspian 2.75 s)
# --------------------------------------------------------------------------- #
def _strike_sprite(spr, col, width, angle=-7.0, keep=0.06):
    """Draw a marker strike across a text sprite (used by MapLabel too)."""
    w, h = spr.size
    out = spr.copy()
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    pad = w * keep
    x0, x1 = -pad, w + pad
    y = h / 2.0
    dy = math.tan(math.radians(angle)) * (x1 - x0) / 2.0
    p0 = (x0, y - dy)
    p1 = (x1, y + dy)
    d.line([p0, p1], fill=tuple(col) + (235,), width=int(width))
    d.line([(p0[0] + width * 0.5, p0[1] + width * 0.7),
            (p1[0] - width * 0.4, p1[1] + width * 0.6)],
           fill=tuple(col) + (180,), width=max(2, int(width * 0.45)))
    lay = lay.crop((0, 0, w, h))
    lay.putalpha(ImageChops.multiply(lay.getchannel('A'), spr.getchannel('A')))
    out.alpha_composite(lay)
    return out


def StrikethroughLabel(text, lon, lat, a, b, fs=86, col=None, font='montserrat',
                       stroke=0, glow=20, strike_word=None, strike_col=None,
                       strike_w=None, strike_angle=-7.0, dxy=(0, 0), align='center',
                       host=None, txt=None):
    """White label with a red marker stroke through one word.

    `strike_word` picks the word to cross out ("Sea" in "Caspian Sea"); without
    it the whole line is struck. `strike_w` defaults to 10 % of the font size —
    thick enough to read in a 0.6 s beat, thin enough to keep the letterforms.
    """
    from PIL import ImageFont
    path = _face(font) or _face('montserrat')
    f = ImageFont.truetype(str(path), int(fs)) if path else None
    full = f.getlength(str(text)) if f is not None else float(len(str(text)) * fs * 0.6)
    sw = str(strike_word or '')
    if sw and sw in str(text):
        i = str(text).index(sw)
        pre = f.getlength(str(text)[:i]) if f is not None else full * i / max(1, len(str(text)))
        seg = f.getlength(sw) if f is not None else full * len(sw) / max(1, len(str(text)))
    else:
        pre, seg = 0.0, full
    e = dict(kind=KIND_STRIKE, text=str(text), lon=float(lon), lat=float(lat),
             a=float(a), b=float(b), fs=int(fs), col=tuple(col or WHITE),
             font=str(font), font_path=path, stroke=int(stroke), glow=float(glow or 0),
             strike_word=sw or None,
             strike_col=tuple(strike_col or ACCENT_RED_BRIGHT),
             strike_w=int(strike_w or max(8, int(fs * 0.16))),
             strike_angle=float(strike_angle), dxy=tuple(dxy or (0, 0)),
             align=align, _full=float(full), _pre=float(pre), _seg=float(seg),
             txt=txt or f'strike:{text}', layer='top', chrome=True)
    return _emit(e, host)


def draw_strike_label(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.16, 0.16)
    if al <= 0:
        return
    x, y = view(e['lon'], e['lat'])
    dx, dy = e.get('dxy') or (0, 0)
    x, y = x + dx, y + dy
    spr = _serif_sprite(str(e.get('text') or ''), int(e.get('fs') or 86),
                        tuple(e.get('col') or WHITE), str(e.get('font') or 'montserrat'),
                        glow=float(e.get('glow') or 0), stroke=int(e.get('stroke') or 0),
                        shadow=dict(dx=2, dy=3, blur=5, col=(0, 0, 0), alpha=200))
    paste(fr, spr, x, y, al, sc)
    # strike geometry in frame space (the sprite is centred on x, y)
    full, pre = float(e.get('_full') or spr.width), float(e.get('_pre') or 0)
    seg = float(e.get('_seg') or full)
    left = x - full / 2.0 * sc
    x0 = left + pre * sc
    x1 = x0 + seg * sc
    grow = 1.0
    p = min(1.0, max(0.0, (t - float(e['a'])) / 0.28))
    grow = ease_out(p)
    x1 = x0 + (x1 - x0) * grow
    if x1 - x0 < 2:
        return
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    wdt = max(2, int(float(e.get('strike_w') or 8) * sc))
    ang = math.radians(float(e.get('strike_angle') or -7.0))
    pad = int(e.get('fs') or 86) * 0.13 * sc
    yy = y + pad * 0.15
    dyv = math.tan(ang) * ((x1 - x0) / 2.0 + pad)
    col = tuple(e.get('strike_col') or ACCENT_RED_BRIGHT)
    d.line([(x0 - pad, yy - dyv), (x1 + pad, yy + dyv)], fill=col + (int(240 * al),), width=wdt)
    d.line([(x0 - pad * 0.4, yy - dyv + wdt * 0.42), (x1 + pad * 0.3, yy + dyv + wdt * 0.30)],
           fill=col + (int(170 * al),), width=max(2, int(wdt * 0.4)))
    glow = ov.filter(ImageFilter.GaussianBlur(max(2.0, wdt * 1.2)))
    fr.alpha_composite(glow)
    fr.alpha_composite(ov)
    e['_strike_span'] = (x0, x1)
    e['_strike_w'] = wdt
    e['_strike_frac'] = float(seg / max(1.0, full))


# --------------------------------------------------------------------------- #
# 12. MeasureArrow — distance between two points (27 Years 55.1 s)
# --------------------------------------------------------------------------- #
def haversine_km(lon1, lat1, lon2, lat2):
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


# --------------------------------------------------------------------------- #
# caption band — the ref4 subtitle sits at y=1288 fs=80, so anything that
# lands there is behind the words. A measure arrow keeps its geometry but is
# cut at this line (and the QC gate reads the cut back).
# --------------------------------------------------------------------------- #
CAPTION_BAND_Y = 1288.0
CAPTION_BAND_HALF = 61.0        # half a fs-80 caption line + its stroke pad
BAND_CLEAR = 10.0
_CAPTION_BAND_TOP = CAPTION_BAND_Y - CAPTION_BAND_HALF - BAND_CLEAR


def caption_band_top():
    """Screen y above which a graphic is clear of the subtitle band."""
    return float(_CAPTION_BAND_TOP)


def set_caption_band(top=None):
    """Tighten the band from the captions the compiler actually staged."""
    global _CAPTION_BAND_TOP
    if top is None:
        _CAPTION_BAND_TOP = CAPTION_BAND_Y - CAPTION_BAND_HALF - BAND_CLEAR
    else:
        _CAPTION_BAND_TOP = min(float(top), CAPTION_BAND_Y)
    return _CAPTION_BAND_TOP


def MeasureArrow(p0, p1, a, b, text='auto', col=None, w=6, head=30, label_fs=54,
                 draw_s=0.8, dots=True, dot_col=None, glow=10, label_off=-46,
                 head_style='double', host=None, txt=None, band='auto',
                 band_top=None):
    """Straight measure between two lon/lat points: double arrow + distance text.

    `text='auto'` writes the great-circle distance ("80 km") from the coordinates
    it is drawn between, so the figure can never drift from the geometry.

    `band`: keep the arrow out of the subtitle band (`caption_band_top()`). The
    Inchon flank arrow ran from Incheon to Pusan and its Pusan head + dot landed
    on the `y=1288` caption plate, so "behind the front" printed through the
    arrow tip. ``'auto'`` (default) cuts the ink at the band line and records the
    cut so `check_measures` can measure it; a number sets the line by hand,
    ``False``/``'off'`` disables it (frozen proofs).
    """
    km = haversine_km(float(p0[0]), float(p0[1]), float(p1[0]), float(p1[1]))
    e = dict(kind=KIND_MEASURE, p0=(float(p0[0]), float(p0[1])),
             p1=(float(p1[0]), float(p1[1])),
             km=float(km), text=str(text if text is not None else 'auto'),
             a=float(a), b=float(b), col=tuple(col or WHITE), w=int(w),
             head=int(head), label_fs=int(label_fs), draw_s=float(draw_s),
             dots=bool(dots), dot_col=tuple(dot_col or (255, 96, 72)),
             glow=float(glow or 0), label_off=float(label_off),
             head_style=str(head_style or 'double'),
             band=band, band_top=band_top,
             txt=txt or f'measure:{km:.0f}km', layer='top', chrome=True)
    return _emit(e, host)


def _measure_band_top(e):
    """Resolve the element's band line (None = draw free)."""
    band = e.get('band', 'auto')
    if band in (False, 'off', 'none', 'no'):
        return None
    if band is True or band in ('auto', 'on', 'yes'):
        return float(caption_band_top())
    try:
        return float(band)
    except (TypeError, ValueError):
        return float(caption_band_top())


def _clip_y(x0, y0, x1, y1, top):
    """Clip a segment at y=top, returning the visible part and the cut length."""
    cut = 0.0
    if y0 > top and y1 > top:
        return None, None, None, None, float(math.hypot(x1 - x0, y1 - y0))
    if y0 > top:
        f = (y0 - top) / max(1e-6, y0 - y1)
        nx, ny = x0 + (x1 - x0) * f, top
        cut += float(math.hypot(nx - x0, ny - y0))
        x0, y0 = nx, ny
    if y1 > top:
        f = (y1 - top) / max(1e-6, y1 - y0)
        nx, ny = x1 + (x0 - x1) * f, top
        cut += float(math.hypot(nx - x1, ny - y1))
        x1, y1 = nx, ny
    return x0, y0, x1, y1, cut


def draw_measure(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.22, 0.20)
    if al <= 0:
        return
    x0, y0 = view(e['p0'][0], e['p0'][1])
    x1, y1 = view(e['p1'][0], e['p1'][1])
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 8:
        return
    # the subtitle band: cut the ink, keep the geometry (see MeasureArrow)
    top = _measure_band_top(e)
    trim = 0.0
    tx0, ty0, tx1, ty1 = x0, y0, x1, y1
    if top is not None:
        tx0, ty0, tx1, ty1, trim = _clip_y(x0, y0, x1, y1, top)
        e['_measure_trim'] = trim
        e['_measure_band_top'] = top
        if tx0 is None:
            e['_measure_ink'] = None       # entirely inside the band
            return
    p = ease(min(1.0, max(0.0, (t - float(e['a'])) / max(0.12, float(e.get('draw_s') or 0.8)))))
    ux, uy = (tx1 - tx0) / max(1e-6, math.hypot(tx1 - tx0, ty1 - ty0)), \
             (ty1 - ty0) / max(1e-6, math.hypot(tx1 - tx0, ty1 - ty0))
    col = tuple(e.get('col') or WHITE)
    wdt = int(e.get('w') or 6)
    hd = int(e.get('head') or 30)
    ax, ay = tx0 + ux * math.hypot(tx1 - tx0, ty1 - ty0) * p, \
             ty0 + uy * math.hypot(tx1 - tx0, ty1 - ty0) * p
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.line([(tx0, ty0), (ax, ay)], fill=(10, 12, 16, int(120 * al)), width=wdt + 3)
    d.line([(tx0, ty0), (ax, ay)], fill=col + (int(245 * al),), width=wdt)
    # heads: a triangle at each end, pointing outward along the line
    hw = hd * 0.42
    def head_at(x, y, sx, sy):
        bx, by = x - sx * hd, y - sy * hd
        nx, ny = -sy, sx
        d.polygon([(x, y), (bx + nx * hw, by + ny * hw), (bx - nx * hw, by - ny * hw)],
                  fill=col + (int(245 * al),))
    if p > 0.98:
        head_at(tx0, ty0, ux, uy)
        if str(e.get('head_style') or 'double') == 'double':
            head_at(tx1, ty1, -ux, -uy)
    if e.get('dots'):
        # a dot marks a real endpoint; a cut end gets no dot (the head stops it)
        ends = [(x0, y0), (x1, y1)]
        keep = [True, True]
        if top is not None:
            keep = [y0 <= top, y1 <= top]
        for (cx, cy), k in zip(ends, keep):
            if not k:
                continue
            dd = float(e.get('glow') or 10)
            dot = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(dot).ellipse([cx - dd, cy - dd, cx + dd, cy + dd],
                                        fill=tuple(e.get('dot_col') or (255, 96, 72)) + (int(170 * al),))
            fr.alpha_composite(dot.filter(ImageFilter.GaussianBlur(dd * 0.55)))
            ImageDraw.Draw(ov).ellipse([cx - 9, cy - 9, cx + 9, cy + 9],
                                       fill=tuple(e.get('dot_col') or (255, 96, 72)) + (int(235 * al),))
            ImageDraw.Draw(ov).ellipse([cx - 4, cy - 4, cx + 4, cy + 4],
                                       fill=(255, 245, 240, int(240 * al),))
    fr.alpha_composite(ov)
    # label: keep the auto figure in sync with the drawn geometry
    label = str(e.get('text') or '')
    if label.lower() in ('auto', '', 'none'):
        label = f'{float(e.get("km") or 0):.0f} km'
    ink = [tx0, ty0, tx1, ty1]
    if label and p > 0.35:
        fs = int(e.get('label_fs') or 54)
        spr = text_sprite(label, size=fs, col=WHITE, stroke=0,
                          font_path=_face('montserrat'),
                          shadow=dict(dx=2, dy=3, blur=5, col=(0, 0, 0), alpha=215))
        mx, my = (tx0 + tx1) / 2.0, (ty0 + ty1) / 2.0
        off = float(e.get('label_off') or 0)
        nx, ny = -uy, ux
        lx, ly = mx + nx * off, my + ny * off
        if top is not None:
            # the label is type: it may not sit in the subtitle either. Flip to
            # the other side of the line first, then clamp above the band.
            if abs(ly - my) > 1e-6 and ly + spr.height / 2.0 > top:
                ly = my - ny * abs(off)
                lx = mx - nx * abs(off)
            ly = min(ly, top - spr.height / 2.0 - 4.0)
        paste(fr, spr, lx, ly, al * min(1.0, (p - 0.35) / 0.3), sc)
        e['_label_box'] = (lx - spr.width / 2, ly - spr.height / 2,
                           lx + spr.width / 2, ly + spr.height / 2)
        ink += [lx - spr.width / 2, ly - spr.height / 2,
                lx + spr.width / 2, ly + spr.height / 2]
    xs, ys = ink[0::2], ink[1::2]
    e['_measure_ink'] = (min(xs), min(ys), max(xs), max(ys))
    e['_measure_px'] = L
    e['_measure_km'] = float(e.get('km') or 0)
    e['_measure_ang'] = math.degrees(math.atan2(-(y1 - y0), x1 - x0))


# --------------------------------------------------------------------------- #
# 13. RankBadge — "#1" → "#5" over the land (Brazil 0.9–2.7 s)
# --------------------------------------------------------------------------- #
def RankBadge(rank=1, lon=None, lat=None, a=0.0, b=10.0, xy=None, fs=64,
              col=None, leader=True, leader_px=70, swaps=None, font='montserrat',
              prefix='#', host=None, txt=None):
    """Yellow rank above a leader line that lands on the subject.

    `swaps`: ``[{"t": 2.7, "rank": 5}]`` replaces the figure on a hard beat (the
    reference swaps "#1" for "#5" at 2.74 s) with a small pop.
    """
    sw = []
    for row in swaps or []:
        sw.append(dict(t=float(row.get('t') or 0.0),
                       rank=int(row.get('rank') or rank)))
    e = dict(kind=KIND_RANK, rank=int(rank), lon=float(lon) if lon is not None else None,
             lat=float(lat) if lat is not None else None,
             xy=tuple(xy) if xy else None, a=float(a), b=float(b), fs=int(fs),
             col=tuple(col or ACCENT_YELLOW), leader=bool(leader),
             leader_px=float(leader_px or 70), swaps=sorted(sw, key=lambda r: r['t']),
             font=str(font), font_path=_face(str(font)),
             prefix=str('#' if prefix is None else prefix),
             txt=txt or f'rank:{rank}', layer='top', chrome=True)
    return _emit(e, host)


def _rank_now(e, t):
    rv = e.get('rank')
    rank = 1 if rv is None else int(rv)      # a count badge may legitimately be 0
    at = float(e.get('a') or 0.0)
    for row in e.get('swaps') or []:
        if float(row['t']) <= t:
            rank, at = int(row['rank']), float(row['t'])
    return rank, at


def draw_rankbadge(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.18, 0.18)
    if al <= 0:
        return
    if e.get('lon') is not None and e.get('lat') is not None:
        tx, ty = view(e['lon'], e['lat'])
    else:
        tx, ty = e.get('xy') or (W / 2, H / 2)
    rank, at = _rank_now(e, t)
    pre = e.get('prefix')
    txt = f'{"#" if pre is None else pre}{rank}'
    fs = int(e.get('fs') or 64)
    pop = 1.0
    age = t - at
    if age < 0.22:
        pop = 0.62 + 0.52 * ease_out(age / 0.22)
    spr = text_sprite(txt, size=fs, col=tuple(e.get('col') or ACCENT_YELLOW), stroke=0,
                      font_path=e.get('font_path') or _face('montserrat'),
                      shadow=dict(dx=2, dy=3, blur=4, col=(0, 0, 0), alpha=220))
    bx, by = tx, ty - float(e.get('leader_px') or 70)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if e.get('leader'):
        d = ImageDraw.Draw(ov)
        d.line([(bx, by + spr.height * 0.30 * sc), (tx, ty)],
               fill=(12, 14, 18, int(110 * al)), width=5)
        d.line([(bx, by + spr.height * 0.30 * sc), (tx, ty)],
               fill=(255, 255, 255, int(215 * al)), width=2)
        d.ellipse([tx - 6, ty - 6, tx + 6, ty + 6], fill=(255, 255, 255, int(240 * al)))
    fr.alpha_composite(ov)
    paste(fr, spr, bx, by, al, sc * pop)
    e['_rank_txt'] = txt
    e['_rank_box'] = (bx - spr.width * pop / 2, by - spr.height * pop / 2,
                      bx + spr.width * pop / 2, by + spr.height * pop / 2)
    e['_rank_leader'] = float(math.hypot(tx - bx, ty - (by + spr.height * 0.30)))


# --------------------------------------------------------------------------- #
# 14. KineticEmphasis — oversized role-coloured word (Spain 1.65 s "NOT")
# --------------------------------------------------------------------------- #
def KineticEmphasis(text, a, b, xy=None, lon=None, lat=None, rows=None, fs=220,
                    role='no', col=None, stroke=10, stroke_col=None, glow=26,
                    rotate=-8.0, sub=None, sub_fs=None, sub_col=None, fit=0.82,
                    host=None, txt=None):
    """Oversized emphasis word (+ optional white sub-line), role colours enforced.

    The reference puts a diagonal red "NOT" over Spain with a white outline and a
    red halo, then a small white "as" beside it: the emphasis line carries the
    whole hook. `role` decides the colour (red = prohibition/correction), so a
    yellow emphasis on a prohibition beat is a QC finding, not a taste call.
    """
    rws = []
    for row in rows or []:
        rws.append(dict(text=str(row.get('text') or ''),
                        role=str(row.get('role') or role),
                        fs=int(row.get('fs') or fs),
                        col=tuple(row.get('col')) if row.get('col') else None))
    if not rws:
        rws.append(dict(text=str(text or ''), role=str(role), fs=int(fs), col=None))
    e = dict(kind=KIND_EMPHASIS, rows=rws, a=float(a), b=float(b),
             xy=tuple(xy) if xy else None,
             lon=float(lon) if lon is not None else None,
             lat=float(lat) if lat is not None else None,
             role=str(role), col=tuple(col) if col else role_color(role),
             stroke=int(stroke), stroke_col=tuple(stroke_col or WHITE),
             glow=float(glow or 0), rotate=float(rotate or 0.0),
             sub=sub, sub_fs=int(sub_fs or max(40, int(fs * 0.30))),
             sub_col=tuple(sub_col or WHITE), fit=float(fit),
             txt=txt or f'emphasis:{rws[0]["text"]}', layer='top', chrome=True)
    return _emit(e, host)


def draw_emphasis(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.16, 0.18)
    if al <= 0:
        return
    if e.get('lon') is not None and e.get('lat') is not None:
        x, y = view(e['lon'], e['lat'])
        x += (e.get('xy') or (0, 0))[0]
        y += (e.get('xy') or (0, 0))[1]
    else:
        x, y = e.get('xy') or (W / 2, H * 0.40)
    age = t - float(e['a'])
    pop = 1.0
    if age < 0.30:
        pop = 0.55 + 0.72 * ease_out(age / 0.30)
    elif age < 0.48:
        pop = 1.27 - 0.27 * ease((age - 0.30) / 0.18)
    else:
        pop = 1.0
    block = Image.new('RGBA', (W * 2, H * 2), (0, 0, 0, 0))
    cy = H
    rows = e.get('rows') or []
    sprites = []
    for row in rows:
        role = str(row.get('role') or e.get('role') or 'no')
        col = tuple(row.get('col') or e.get('col') or role_color(role))
        fs = int(row.get('fs') or 200)
        spr = _serif_sprite(str(row.get('text') or ''), fs, col,
                            'montserrat', glow=float(e.get('glow') or 0),
                            stroke=int(e.get('stroke') or 0),
                            shadow=dict(dx=3, dy=5, blur=7, col=(0, 0, 0), alpha=190))
        if spr.width > float(e.get('fit') or 0.82) * W:
            k = float(e.get('fit') or 0.82) * W / spr.width
            spr = spr.resize((int(spr.width * k), int(spr.height * k)), Image.LANCZOS)
        sprites.append(spr)
    sub = str(e.get('sub') or '')
    if sub:
        sprites.append(_serif_sprite(sub, int(e.get('sub_fs') or 56),
                                     tuple(e.get('sub_col') or WHITE), 'montserrat',
                                     stroke=6, shadow=dict(dx=2, dy=3, blur=4,
                                                           col=(0, 0, 0), alpha=190)))
    total_h = sum(s.height for s in sprites) + int(0.04 * (len(sprites) - 1) * H)
    yy = cy - total_h / 2
    for spr in sprites:
        block.alpha_composite(spr, (int(W - spr.width / 2), int(yy)))
        yy += spr.height + int(0.04 * H)
    block = block.crop((0, 0, W * 2, H * 2))
    if e.get('rotate'):
        block = block.rotate(float(e['rotate']), resample=Image.BICUBIC)
    if abs(pop - 1.0) > 0.01:
        block = block.resize((max(1, int(block.width * pop)), max(1, int(block.height * pop))),
                             Image.BILINEAR)
    px = int(x - block.width / 2)
    py = int(y - block.height / 2)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    lay.alpha_composite(block, (max(-W, px), max(-H, py)))
    if al < 0.999:
        lay.putalpha(lay.getchannel('A').point(lambda v: int(v * al)))
    fr.alpha_composite(lay)
    bb = lay.getbbox()
    e['_emph_box'] = bb
    e['_emph_w'] = float((bb[2] - bb[0]) / W) if bb else 0.0


# --------------------------------------------------------------------------- #
# 15. LeaderLabel — hairline leader + dot on the subject (Diomede 28.1 s)
# --------------------------------------------------------------------------- #
def LeaderLabel(text, lon, lat, a, b, dy=-150, fs=92, col=None, leader=3, dot=7,
                align='center', font='montserrat', serif=False, shadow=True,
                tick=1.0, host=None, txt=None):
    """Name label above a map point with a hairline leader and an end dot."""
    face = 'playfair_bold' if (serif and font == 'montserrat') else str(font)
    e = dict(kind=KIND_LEADER, text=str(text), lon=float(lon), lat=float(lat),
             a=float(a), b=float(b), dy=float(dy), fs=int(fs),
             col=tuple(col or WHITE), leader=int(leader), dot=int(dot),
             align=str(align), font=face, font_path=_face(face),
             tick=float(tick or 1.0),
             shadow=(dict(dx=2, dy=3, blur=5, col=(0, 0, 0), alpha=205) if shadow else None),
             txt=txt or f'leader:{text}', layer='top', chrome=True)
    return _emit(e, host)


def draw_leaderlabel(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.20, 0.20)
    if al <= 0:
        return
    px, py = view(e['lon'], e['lat'])
    spr = text_sprite(str(e.get('text') or ''), size=int(e.get('fs') or 92),
                      col=tuple(e.get('col') or WHITE), stroke=0,
                      font_path=e.get('font_path') or _face('montserrat'),
                      shadow=e.get('shadow'))
    lx = px + (spr.width / 2.0 if str(e.get('align')) == 'left' else 0.0)
    ly = py + float(e.get('dy') or -150)
    p = ease(min(1.0, max(0.0, (t - float(e['a'])) / max(0.15, float(e.get('tick') or 1.0)))))
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    y0 = ly + spr.height / 2.0
    y1 = y0 + (py - y0) * p
    wd = int(e.get('leader') or 3)
    d.line([(lx, y0), (lx, y1)], fill=(10, 12, 16, int(110 * al)), width=wd + 2)
    d.line([(lx, y0), (lx, y1)], fill=(255, 255, 255, int(225 * al)), width=wd)
    if p > 0.9:
        r = int(e.get('dot') or 7)
        d.ellipse([px - r, py - r, px + r, py + r], fill=(255, 255, 255, int(245 * al)))
        d.ellipse([px - r * 0.45, py - r * 0.45, px + r * 0.45, py + r * 0.45],
                  fill=(20, 24, 30, int(210 * al)))
    fr.alpha_composite(ov)
    paste(fr, spr, lx if str(e.get('align')) != 'center' else px,
          ly, al, sc)
    e['_label_box'] = (px - spr.width / 2, ly - spr.height / 2,
                       px + spr.width / 2, ly + spr.height / 2)
    e['_leader_len'] = float(abs(py - (ly + spr.height / 2.0)))


# --------------------------------------------------------------------------- #
# 16. Opening hook presets — the 0–3 s rhythm every ten-million-view cut shares
# --------------------------------------------------------------------------- #
# bible §4-1: every hit has (1) a caption on screen at 0.0 s, (2) 2–4 camera
# moves inside 0–3 s, (3) at least one off-map visual in the same window.
# Darien `ulmKClgP85g` does 0.21 / 0.84 / 1.66 / 2.61 s: extreme close → pull out
# → wide → land. Our CAM_SMOOTH cap (40 %/s zoom, 0.35 H/s pan) does not allow
# the reference's ~8× pull-out inside 2.7 s in one path, so the preset spends the
# three moves on a 1.45× zoom with real pans between them and declares that gap.
OPENING_HOOKS = ('question_zoomout', 'countup', 'kinetic')
OPENING_HOOK_OFFMAP = ('HexInset', 'RankBadge', 'CountUpPictogram', 'StrikethroughLabel',
                       'FlagCard', 'WordmarkHook', 'KineticEmphasis', 'IconBubble',
                       'ArchivePhotoCard', 'LeaderLabel')


def opening_hook(kind='question_zoomout', lon=0.0, lat=0.0, hd=6.0, caption='',
                 a=0.0, b=3.0, host=None, **kw):
    """Build the first 3 s of a beat: camera shots + off-map device + caption.

    Returns a beat fragment::

        {'cam_shots': [{t, lon, lat, hd}, …], 'modules': [{engine: …}, …],
         'caption': '…', 'opening_hook': 'question_zoomout'}

    which `story.apply_opening_hook` merges into the first beat. Every shape here
    keeps the moves inside CAM_SMOOTH (`plan_glides` re-times each hop anyway).
    """
    kind = str(kind or 'question_zoomout')
    if kind not in OPENING_HOOKS:
        kind = 'question_zoomout'
    lon, lat, hd = float(lon), float(lat), float(hd)
    t0 = float(a)
    # 4-shot rhythm at 0.21 / 0.84 / 1.66 / 2.61 s of the reference, mapped onto
    # the 0–3 s window (a=0): extreme close → pull out → wider with a drift →
    # land on the subject. Each hop stays inside CAM_SMOOTH (40 %/s zoom), so the
    # three moves span ~1.6x instead of the reference's hard ~8x pull-out.
    ts = [t0 + 0.21, t0 + 0.84, t0 + 1.66, t0 + 2.61]
    shots = [
        dict(t=ts[0], lon=lon, lat=lat, hd=hd * 0.72),
        dict(t=ts[1], lon=lon + 0.04 * hd, lat=lat - 0.025 * hd, hd=hd * 0.80),
        dict(t=ts[2], lon=lon - 0.04 * hd, lat=lat + 0.025 * hd, hd=hd * 0.94),
        dict(t=ts[3], lon=lon, lat=lat, hd=hd),
    ]
    mods = []
    if kind == 'countup':
        mods.append(dict(engine='countup_pictogram', value=kw.get('value', 27),
                         unit=kw.get('unit', '%'), label=kw.get('label', ''),
                         n=10, fs=150, xy=list(kw.get('xy') or (W * 0.30, H * 0.40)),
                         tick=1.6, from_beat_start=True))
    elif kind == 'kinetic':
        mods.append(dict(engine='emphasis', text=kw.get('word') or 'NOT', fs=240,
                         role=kw.get('role') or 'no', rotate=-8,
                         xy=list(kw.get('xy') or (W * 0.5, H * 0.38)),
                         sub=kw.get('sub'), from_beat_start=True))
    else:
        dev = str(kw.get('device') or 'hex')
        if dev == 'hex':
            mods.append(dict(engine='hex_inset', src=kw.get('src') or 'truman_loc_1945.jpg',
                             w=int(kw.get('w') or 470), tilt=0,
                             xy=list(kw.get('xy') or (W * 0.5, H * 0.40)),
                             from_beat_start=True))
        elif dev == 'rank':
            mods.append(dict(engine='rank_badge', rank=kw.get('rank', 1), fs=64,
                             lon=lon, lat=lat, leader_px=70, from_beat_start=True))
        elif dev == 'flag':
            mods.append(dict(engine='flag_card', country=kw.get('country') or '',
                             lon=lon + hd * 0.20, lat=lat - hd * 0.20, w=150,
                             from_beat_start=True))
        else:
            # the label may name a *feature* beside the subject rather than the
            # subject itself (the Bering Strait label sits on the Chukotka shore
            # while the hook is centred on the Diomedes)
            mods.append(dict(engine='leader_label', text=kw.get('label') or '',
                             lon=float(kw.get('label_lon', lon)),
                             lat=float(kw.get('label_lat', lat)),
                             fs=float(kw.get('label_fs') or 88),
                             dy=float(kw.get('label_dy') if kw.get('label_dy') is not None else -150),
                             from_beat_start=True))
    for m in mods:
        m['hook_device'] = True
    return dict(kind=kind, cam_shots=shots, modules=mods,
                caption=caption, a=t0, b=t0 + max(2.9, float(b) - t0))


# --------------------------------------------------------------------------- #
# Handlers
# --------------------------------------------------------------------------- #
DRAW.update({
    KIND_HATCHED: draw_hatched,
    KIND_PICTO: draw_countup_picto,
    KIND_STRIKE: draw_strike_label,
    KIND_MEASURE: draw_measure,
    KIND_RANK: draw_rankbadge,
    KIND_EMPHASIS: draw_emphasis,
    KIND_LEADER: draw_leaderlabel,
})
