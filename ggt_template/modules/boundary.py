"""Boundary Engine — mute-outside, faction tint, front steamroll.

Ported from template TerritoryTint / FillWipe / FrontLine behaviour so factory
demos can run without the live anim constructor table. Ocean is never painted.
"""
from __future__ import annotations
import math
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
from .core import (W, H, RED, WHITE, GOLD, AMBER, env, ease, paste, load_json)
from .searoute import screen_ocean_mask

KIND = 'factory_boundary'
KIND_FRONT = 'factory_front'
_NILE_RINGS = None

# Sampled from ref4 f_0169 fill #A30002 and f_0121 medallion fills.
FILL_CRIMSON = (163, 0, 2)       # #A30002 Manchuria fill
PIN_RED = (200, 30, 30)
OUTLINE_WHITE = (242, 238, 234)  # #F2EEEA political outline
FACTION = {
    'japan': FILL_CRIMSON,
    'neutral': (180, 140, 70),
    'red': FILL_CRIMSON,
    'ussr': (161, 162, 27),      # #A1A21B yellow-green faction land
    'yellow': (161, 162, 27),
    'usa': (9, 109, 185),        # #096DB9 Truman octagon
    'blue': (9, 109, 185),
    'amber': (226, 123, 43),     # #E27B2B fire-orange
}


def _emit(e, host):
    if host is not None:
        host.append(e); return e
    try:
        import anim
        return anim._add(**e)
    except Exception:
        return e


def project_ring(view, ring):
    return [view(float(p[0]), float(p[1])) for p in ring]


def ring_mask(view, rings, scale=1.0):
    hw, hh = int(W * scale), int(H * scale)
    im = Image.new('L', (hw, hh), 0)
    d = ImageDraw.Draw(im)
    for ring in rings or []:
        pts = [(x * scale, y * scale) for x, y in project_ring(view, ring)]
        if len(pts) >= 3:
            d.polygon(pts, fill=255)
    return im


def mute_outside(fr, view, subject_rings, desat=0.90, dim=0.48, alpha=1.0, outline=4,
                 gain=1.0, floor=0.0):
    """Grey the world outside subject_rings (including ocean) to match ref4 ~#242424."""
    if not subject_rings or alpha <= 0:
        return
    mask = ring_mask(view, subject_rings, scale=1.0)
    # soft edge so the mute doesn't alias
    edge = mask.filter(ImageFilter.MaxFilter(max(3, outline * 2 + 1)))
    arr = np.asarray(fr).astype(np.float32)
    rgb = arr[:, :, :3]
    gray = rgb.mean(axis=2, keepdims=True)
    muted = gray + (rgb - gray) * (1.0 - desat)
    muted *= dim
    # v10: the ref4 mute field is #303030, not a charcoal crush. `gain`/`floor`
    # lift the muted plate without touching the subject (defaults = frozen).
    if gain != 1.0 or floor:
        muted = muted * float(gain) + float(floor) * 255.0
    m = np.asarray(mask).astype(np.float32) / 255.0
    w = (1.0 - m) * float(alpha)
    try:
        # Mute also desaturates ocean (ref4 f_0025 sea is #2E2E2E). We never
        # *paint* ocean — fill_rings still clips to land.
        screen_ocean_mask(view, scale=1.0)
    except Exception:
        pass
    arr[:, :, :3] = rgb * (1.0 - w[..., None]) + muted * w[..., None]
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')
    fr.paste(out)
    if outline:
        _glow_outline(fr, view, subject_rings, alpha=alpha, width=max(4, int(outline)))


def _apply_lab_match(fr, mask, target_mean, target_std):
    """Per-channel affine in OpenCV Lab: match mean and std of the fill
    pixels to a ref-measured target, leaving local (terrain) variation.

    Shared with module B (ggt_factory_b/modules/boundary.py).
    """
    import cv2
    m = np.asarray(mask).astype(bool)
    if m.ndim == 3:
        m = m[:, :, 0]
    if int(m.sum()) < 80:
        return
    base = np.asarray(fr)
    rgb = base[:, :, :3].copy()
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    er = cv2.erode(m.astype(np.uint8),
                   cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))).astype(bool)
    sample = er if int(er.sum()) >= 80 else m
    pix = lab[sample]
    mu = pix.mean(axis=0)
    sd = np.maximum(pix.std(axis=0), 1e-3)
    tmu = np.asarray(target_mean, dtype=np.float32)
    tsd = np.asarray(target_std, dtype=np.float32)
    out = (lab - mu) * (tsd / sd) + tmu
    out = np.clip(out, 0, 255).astype(np.uint8)
    rgb2 = cv2.cvtColor(out, cv2.COLOR_LAB2RGB)
    base = base.copy()
    base[m, :3] = rgb2[m]
    mode = 'RGBA' if base.shape[2] == 4 else 'RGB'
    fr.paste(Image.fromarray(base, mode))


# OpenCV Lab (L 0-255, a/b 0-255 with 128 = 0) measured 2026-11-10
# from eroded interiors of the red fill (chrome / white outlines excluded).
LAB_TARGET = {
    # ref4_dive_t1.0 Japan crimson (full-res 1080x1920)
    'japan_dive': dict(mean=(88.03, 186.29, 174.67), std=(20.03, 8.84, 7.90)),
    # f_0121 Japan+Korea+China crimson (same grade; slightly darker sample)
    'japan_label': dict(mean=(77.90, 181.91, 166.88), std=(17.19, 7.81, 6.91)),
    # ref4 f_0169 / fill_28.0 Manchukuo+Korea+Japan crimson
    'manchukuo': dict(mean=(79.97, 181.87, 168.42), std=(21.27, 9.81, 9.48)),
    # ref3 t5.5 bright red USSR
    'ussr': dict(mean=(100.91, 186.27, 177.26), std=(23.55, 13.92, 8.94)),
    # ref3 t8 Afghanistan scarlet
    'afg': dict(mean=(97.78, 189.20, 175.39), std=(12.77, 6.61, 9.43)),
    # ref3 t8 orange-red Soviet surround
    'ussr_orange': dict(mean=(135.14, 190.98, 186.73), std=(20.18, 12.20, 8.14)),
}


def fill_rings(fr, view, rings, col, alpha=0.70, outline=4, texture=False,
               outline_width=None, thick_outline=False, lab_target=None,
               outline_style='soft', outline_rings=None, blend='alpha'):
    """Saturated land fill (faction / heatmap region). Clipped to land.

    texture=True is module A's terrain-modulated crimson (camera/label).
    blend='color'/'multiply'/'overlay' is module B's network/boundary/story path.
    """
    if not rings or alpha <= 0:
        return
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    mode = str(blend or 'alpha')
    cap = 0.92 if mode in ('multiply', 'overlay', 'color') else 0.85
    rgba = (int(col[0]), int(col[1]), int(col[2]), int(255 * min(cap, max(0.15, alpha))))
    for ring in rings:
        pts = project_ring(view, ring)
        if len(pts) >= 3:
            d.polygon(pts, fill=rgba)
    try:
        ocean = screen_ocean_mask(view, scale=1.0)
        arr = np.asarray(ov)
        arr[ocean, 3] = 0
        ov = Image.fromarray(arr, 'RGBA')
    except Exception:
        pass
    if texture:
        base = np.asarray(fr).astype(np.float32)
        over = np.asarray(ov).astype(np.float32)
        a = (over[:, :, 3:4] / 255.0)
        lum = (base[:, :, 0] * 0.299 + base[:, :, 1] * 0.587 + base[:, :, 2] * 0.114) / 255.0
        shade = (0.42 + 0.85 * lum)[:, :, None]
        tinted = over[:, :, :3] * shade
        out = base[:, :, :3] * (1.0 - a) + tinted * a
        fr_arr = np.asarray(fr).copy()
        fr_arr[:, :, :3] = np.clip(out, 0, 255).astype(np.uint8)
        fr.paste(Image.fromarray(fr_arr, 'RGBA' if fr_arr.shape[2] == 4 else 'RGB'))
    elif mode in ('multiply', 'overlay', 'color'):
        base = np.asarray(fr).astype(np.float32)
        over = np.asarray(ov).astype(np.float32)
        a = over[:, :, 3:4] / 255.0
        tint = over[:, :, :3]
        srcp = base[:, :, :3]
        if mode == 'color':
            yb = srcp[:, :, 0] * 0.30 + srcp[:, :, 1] * 0.59 + srcp[:, :, 2] * 0.11
            yt = tint[:, :, 0] * 0.30 + tint[:, :, 1] * 0.59 + tint[:, :, 2] * 0.11
            yt = np.maximum(yt, 1.0)
            colored = tint * (yb / yt)[:, :, None]
            y_c = (colored[:, :, 0] * 0.30 + colored[:, :, 1] * 0.59
                   + colored[:, :, 2] * 0.11)
            mask = (a[:, :, 0] > 0.05)
            if mask.any():
                y_mean = float(yb[mask].mean())
                y_new = yt + (yb - y_mean) * 1.15
                y_new = np.clip(y_new, yt * 0.35, 255.0)
                scale = (np.maximum(y_new, 1.0) / np.maximum(y_c, 1.0))[:, :, None]
                mixed = np.clip(colored * scale, 0, 255)
            else:
                mixed = colored
        elif mode == 'overlay':
            unit = srcp / 255.0
            tn = tint / 255.0
            ovl = np.where(unit < 0.5, 2.0 * unit * tn,
                           1.0 - 2.0 * (1.0 - unit) * (1.0 - tn))
            mixed = np.clip(ovl * 255.0 * 0.55 + tint * 0.45, 0, 255)
        else:
            yb = srcp[:, :, 0] * 0.30 + srcp[:, :, 1] * 0.59 + srcp[:, :, 2] * 0.11
            mask_px = (a[:, :, 0] > 0.05)
            if mask_px.any():
                p1, p99 = np.percentile(yb[mask_px], [5, 95])
            else:
                p1, p99 = 20.0, 220.0
            yn = np.clip((yb - p1) / (p99 - p1 + 1e-6), 0.0, 1.0)
            yn = np.clip(yn * 0.70 + 0.30, 0.0, 1.0)
            work = np.array([205.0, 22.0, 32.0], dtype=np.float32)
            mul = yn[:, :, None] * work
            lum = (yn * 255.0)[:, :, None]
            scr = 255.0 - (255.0 - mul) * (255.0 - lum) / 255.0
            mixed = np.clip(mul * 0.75 + scr * 0.25, 0, 255)
        rgb = srcp * (1.0 - a) + mixed * a
        base[:, :, :3] = rgb
        if base.shape[2] == 4:
            fr.paste(Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), 'RGBA'))
        else:
            fr.paste(Image.fromarray(np.clip(base[:, :, :3], 0, 255).astype(np.uint8), 'RGB'))
    else:
        fr.alpha_composite(ov)
    if lab_target:
        key = lab_target if isinstance(lab_target, str) else None
        tgt = LAB_TARGET.get(key) if key else lab_target
        if tgt:
            mk = Image.new('L', (W, H), 0)
            md = ImageDraw.Draw(mk)
            for ring in rings:
                pts = project_ring(view, ring)
                if len(pts) >= 3:
                    md.polygon(pts, fill=255)
            try:
                ocean = screen_ocean_mask(view, scale=1.0)
                arr = np.asarray(mk)
                arr[ocean] = 0
                mk = Image.fromarray(arr, 'L')
            except Exception:
                pass
            _apply_lab_match(fr, np.asarray(mk) > 0,
                             tgt.get('mean'), tgt.get('std'))
    if outline:
        w = int(outline_width) if outline_width else max(4, int(outline))
        _glow_outline(fr, view, outline_rings if outline_rings is not None else rings,
                      alpha=1.0, width=w, thick=thick_outline,
                      style=outline_style)
def major_rings(rings, min_pts=12, min_extent=0.15):
    """Drop tiny island specks that become blobby dots under a coast glow."""
    out = []
    for r in rings or []:
        if len(r) < int(min_pts):
            continue
        xs = [float(p[0]) for p in r]
        ys = [float(p[1]) for p in r]
        if (max(xs) - min(xs)) * (max(ys) - min(ys)) < float(min_extent):
            continue
        out.append(r)
    return out


def _draw_dashed(d, pts, fill, width, dash=18, gap=14):
    if len(pts) < 2:
        return
    closed = list(pts) + [pts[0]]
    acc = 0.0
    on = True
    seg = [closed[0]]
    for i in range(1, len(closed)):
        x0, y0 = closed[i - 1]
        x1, y1 = closed[i]
        dx, dy = x1 - x0, y1 - y0
        dist = math.hypot(dx, dy)
        if dist < 1e-3:
            continue
        left = dist
        ux, uy = dx / dist, dy / dist
        cx, cy = x0, y0
        while left > 1e-3:
            need = (dash if on else gap) - acc
            step = min(left, need)
            cx += ux * step
            cy += uy * step
            acc += step
            left -= step
            if on:
                seg.append((cx, cy))
            if acc >= (dash if on else gap) - 1e-6:
                if on and len(seg) >= 2:
                    d.line(seg, fill=fill, width=width, joint='curve')
                on = not on
                acc = 0.0
                seg = [(cx, cy)] if on else []
        if on:
            seg.append((x1, y1))
    if on and len(seg) >= 2:
        d.line(seg, fill=fill, width=width, joint='curve')


def _glow_outline(fr, view, rings, alpha=1.0, width=4, thick=False,
                  style='soft'):
    """Coast outline.

    A styles: soft / thin / glow / thick / dashed (camera, label, heatmap).
    B styles: white / dark / white_thin (network, boundary, story, timeline).
    """
    style = str(style or 'soft')
    if style in ('white', 'dark', 'white_thin'):
        rim = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(rim)
        from .style import is_copy
        dark = style == 'dark'
        thin = style == 'white_thin'
        if dark:
            inner = (24, 10, 12)
        else:
            inner = (255, 255, 255) if is_copy() else OUTLINE_WHITE
        w = max(2, min(22, int(width)))
        if is_copy() and not dark and not thin:
            w = max(w, 14)
        if thin:
            w = max(2, min(6, int(width) if width else 3))
        if dark:
            w = max(3, min(8, w))
        for ring in rings:
            pts = project_ring(view, ring)
            if len(pts) < 2:
                continue
            closed = pts + [pts[0]]
            if dark:
                d.line(closed, fill=inner + (int(220 * alpha),), width=w + 2, joint='curve')
                d.line(closed, fill=inner + (int(255 * alpha),), width=max(3, w), joint='curve')
            elif thin:
                d.line(closed, fill=inner + (int(90 * alpha),), width=w + 4, joint='curve')
                d.line(closed, fill=inner + (int(230 * alpha),), width=max(2, w), joint='curve')
            else:
                d.line(closed, fill=inner + (int(70 * alpha),), width=w + 16, joint='curve')
                d.line(closed, fill=inner + (int(160 * alpha),), width=w + 8, joint='curve')
                d.line(closed, fill=inner + (int(240 * alpha),), width=max(5, w // 2), joint='curve')
        if is_copy() and not dark and not thin:
            rim = rim.filter(ImageFilter.GaussianBlur(radius=1.6))
        fr.alpha_composite(rim)
        return
    rim = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(rim)
    from .style import is_copy
    inner = (255, 255, 255) if is_copy() else OUTLINE_WHITE
    if style == 'thick':
        w = max(6, min(12, int(width) or 9))
        col = (232, 232, 230)
        for ring in rings:
            pts = project_ring(view, ring)
            if len(pts) < 2:
                continue
            closed = pts + [pts[0]]
            d.line(closed, fill=col + (int(80 * alpha),), width=w + 6, joint='curve')
            d.line(closed, fill=col + (int(220 * alpha),), width=w, joint='curve')
        if is_copy():
            rim = rim.filter(ImageFilter.GaussianBlur(radius=1.3))
        fr.alpha_composite(rim)
        return
    if style == 'glow':
        w = max(3, min(8, int(width)))
        halo = inner + (int(100 * alpha),)
        core = inner + (int(240 * alpha),)
        for ring in rings:
            pts = project_ring(view, ring)
            if len(pts) < 2:
                continue
            closed = pts + [pts[0]]
            d.line(closed, fill=halo, width=w + 6, joint='curve')
            d.line(closed, fill=core, width=w, joint='curve')
        if is_copy():
            rim = rim.filter(ImageFilter.GaussianBlur(radius=1.1))
        fr.alpha_composite(rim)
        return
    if style in ('thin', 'dashed'):
        w = max(2, min(7, int(width)))
        col = inner + (int(235 * alpha),)
        for ring in rings:
            pts = project_ring(view, ring)
            if len(pts) < 2:
                continue
            if style == 'dashed':
                _draw_dashed(d, pts, col, w)
            else:
                d.line(pts + [pts[0]], fill=col, width=w, joint='curve')
        if is_copy():
            rim = rim.filter(ImageFilter.GaussianBlur(radius=0.8))
        fr.alpha_composite(rim)
        return
    w = max(3, min(28, int(width)))
    if thick:
        w = max(10, min(28, w))
    elif is_copy():
        from .core import CROP_MODE
        if CROP_MODE.get() == 'legacy_a':
            # 6783e9a soft glow (flow Spain/Portugal/Japan tints)
            w = max(w, 14)
        else:
            w = max(6, min(w, 10))
    # ours: a printed coast, not a neon rim. The old soft outline painted 21 px
    # and 13 px white bands under a 5 px core, which on the Diomede "one Russian"
    # frame read as a glowing sticker border around both countries. The halo is
    # now half as wide and a third as strong, and the core stays 3–4 px.
    for ring in rings:
        pts = project_ring(view, ring)
        if len(pts) < 2:
            continue
        closed = pts + [pts[0]]
        if is_copy():
            d.line(closed, fill=inner + (int(70 * alpha),), width=w + 16, joint='curve')
            d.line(closed, fill=inner + (int(160 * alpha),), width=w + 8, joint='curve')
            d.line(closed, fill=inner + (int(240 * alpha),), width=max(5, w // 2), joint='curve')
        else:
            d.line(closed, fill=inner + (int(34 * alpha),), width=w + 7, joint='curve')
            d.line(closed, fill=inner + (int(105 * alpha),), width=w + 3, joint='curve')
            d.line(closed, fill=inner + (int(232 * alpha),), width=max(3, min(4, w // 2 + 1)), joint='curve')
    if is_copy():
        from .core import CROP_MODE
        radius = 1.6 if CROP_MODE.get() == 'legacy_a' else 3.2
        rim = rim.filter(ImageFilter.GaussianBlur(radius=radius))
    fr.alpha_composite(rim)
def FactionTint(rings, a, b, faction=None, alpha=0.70, host=None, txt='tint',
                border_pins=True, texture=False, outline_width=None,
                thick_outline=False, lab_target=None, outline_style=None,
                outline_rings=None, blend='alpha', col=None, outline=4,
                pin_ll=None, marker_d=50, dot_ll=None, dot_d=20,
                dot_style='solid', country=None, pin_emblem=None):
    if col is None:
        faction = faction or 'neutral'
        col = FACTION.get(faction) or FACTION['neutral']
    else:
        faction = faction or 'custom'
    if outline_style is None:
        from .core import CROP_MODE
        outline_style = 'soft' if CROP_MODE.get() == 'legacy_a' else 'white'
    e = dict(kind=KIND, style='tint', rings=[list(r) for r in rings], a=a, b=b,
             faction=faction, col=col, alpha=float(alpha), txt=txt, layer='under',
             country=country,
             border_pins=bool(border_pins), marker_d=int(marker_d),
             texture=bool(texture), outline_width=outline_width,
             thick_outline=bool(thick_outline), lab_target=lab_target,
             outline_style=str(outline_style),
             blend=str(blend), outline=int(outline),
             dot_d=int(dot_d), dot_style=str(dot_style or 'solid'))
    if pin_emblem:
        # the border pins used to be rising suns for every country; a story may
        # name its own mark so Japanese iconography does not leak onto a Korean
        # or American border (same fix as FrontLine.emblem)
        e['pin_emblem'] = str(pin_emblem)
    if outline_rings is not None:
        e['outline_rings'] = [list(r) for r in outline_rings]
    if pin_ll:
        e['pin_ll'] = [tuple(p) for p in pin_ll]
    if dot_ll:
        e['dot_ll'] = [tuple(p) for p in dot_ll]
    return _emit(e, host)
def japan_buffered_coast(buffer_km=10.0, south_buffer_km=16.0, simplify_deg=0.045,
                         inset_km=0.0):
    """Buffered, simplified NE Japan land outlines (public-domain 10m admin-0).

    Main islands (Honshu, Kyushu, Shikoku) are buffered separately so the
    Inland Sea channels stay open. A positive buffer followed by a smaller
    negative buffer rounds them into coarse blobs (heatmap t4.0). Southern
    Ryukyu/Amami islands are buffered more and unioned into rounded group
    blobs. Hokkaido is omitted (off-frame / no ring in the heatmap and
    label t6.8 refs).
    """
    import shapefile
    from shapely.geometry import shape
    from shapely.ops import unary_union
    key = ('jp_buf', buffer_km, south_buffer_km, simplify_deg, 0.5, inset_km)
    if key in _NE_CACHE:
        return _NE_CACHE[key]
    r = shapefile.Reader(_NE_SHP)
    fields = [f[0] for f in r.fields[1:]]
    found = None
    for rec, shp in zip(r.iterRecords(), r.iterShapes()):
        d = dict(zip(fields, rec))
        if str(d.get('ADMIN') or '').strip() == 'Japan':
            found = shape(shp.__geo_interface__)
            break
    if found is None:
        raise KeyError('Japan not in NE shapefile')
    geoms = list(getattr(found, 'geoms', None) or [found])
    buf = float(buffer_km) / 111.0
    sbuf = float(south_buffer_km) / 111.0
    inset = float(inset_km or 0.0) / 111.0
    mains, south = [], []
    for g in geoms:
        if g.is_empty:
            continue
        minx, miny, maxx, maxy = g.bounds
        ext = (maxx - minx) * (maxy - miny)
        cy = g.centroid.y
        if ext >= 2.0 and cy > 41.0:
            continue  # Hokkaido
        if ext >= 2.0:
            mains.append(g)
        elif cy < 31.6 and minx < 132.5:
            south.append(g)
        # Skip other nearshore islets (Goto, Iki, etc.) — the ref only
        # thick-outlines the three mains plus the Ryukyu/Amami chain.
    def _round_buf(g, pos, neg):
        b = g.buffer(pos)
        if neg > 0:
            b2 = b.buffer(-neg)
            if b2 is not None and not b2.is_empty:
                b = b2
        try:
            b = b.simplify(simplify_deg, preserve_topology=True)
        except Exception:
            pass
        return b

    blobs = []
    for g in mains:
        blobs.append(_round_buf(g, buf, inset))
    if south:
        u = unary_union([g.buffer(sbuf) for g in south])
        if inset > 0 and u is not None and not u.is_empty:
            u2 = u.buffer(-inset)
            if u2 is not None and not u2.is_empty:
                u = u2
        south_blobs = list(getattr(u, 'geoms', None) or [u])
        # Drop leftover specks; keep the 4–6 large merged sausages.
        for g in south_blobs:
            if g is None or g.is_empty:
                continue
            minx, miny, maxx, maxy = g.bounds
            if (maxx - minx) * (maxy - miny) < 0.5:
                continue
            blobs.append(g)
    rings = []
    for b in blobs:
        if b is None or b.is_empty:
            continue
        try:
            b = b.simplify(simplify_deg, preserve_topology=True)
        except Exception:
            pass
        rings.extend(_rings_from_geom(b, simplify=0.0))
    _NE_CACHE[key] = rings
    return rings


def CoastGlow(rings, a, b, width=16, host=None, txt='coast',
              outline_style='thin', min_pts=12, min_extent=0.15):
    """White glowing coastline only — no mute, no fill (heatmap t4.0)."""
    use = major_rings(rings, min_pts=min_pts, min_extent=min_extent)
    e = dict(kind=KIND, style='outline', rings=[list(r) for r in use], a=a, b=b,
             outline_width=int(width), outline_style=str(outline_style or 'thin'),
             txt=txt, layer='under')
    return _emit(e, host)


def MuteOutside(rings, a, b, desat=0.90, dim=0.48, host=None, txt='mute',
                gain=1.0, floor=0.0, outline=4):
    e = dict(kind=KIND, style='mute', rings=[list(r) for r in rings], a=a, b=b,
             desat=desat, dim=dim, txt=txt, layer='under',
             gain=float(gain), floor=float(floor), outline=int(outline))
    return _emit(e, host)


FRONT_ROWS = 2          # two rows of emblem discs (SHOT_GRAMMAR 02)
FRONT_EDGE_GLOW = (8, 14)   # leading-edge glow width band, px


def FrontLine(path, attackers=None, defenders=None, a=0, b=10,
              marker_d=50, spacing=80, host=None, txt='front', rows=FRONT_ROWS,
              emblem='rising_sun', def_emblem=None, att_col=None, def_col=None):
    """Front line as two rows of 50 px emblem discs (ref4 / SHOT_GRAMMAR 02).

    The discs ride the edge: attackers in the front row, the second row
    staggered behind so the line reads as a column of units instead of a
    dotted rule. `emblem` picks the attacker mark (`rising_sun` for a Japanese
    front, `star`/`hammer_sickle`/`disc`/`custom:<png>` otherwise); the
    defender row defaults to a plain disc so no second faction is implied.
    """
    e = dict(kind=KIND_FRONT, path=list(path),
             attackers=list(attackers or []), defenders=list(defenders or []),
             a=a, b=b, marker_d=int(marker_d), spacing=int(spacing),
             rows=int(max(1, min(2, rows))), emblem=str(emblem),
             def_emblem=None if def_emblem is None else str(def_emblem),
             att_col=None if att_col is None else tuple(att_col),
             def_col=None if def_col is None else tuple(def_col),
             steamroll=None, txt=txt, layer='over')
    return _emit(e, host)


def FrontSteamroll(path, a, b, t0=None, t1=None, marker_d=50, spacing=72,
                   host=None, txt='steamroll', followers=(), rows=FRONT_ROWS,
                   emblem='rising_sun', def_emblem=None, att_col=None, def_col=None):
    """Advancing front with a glowing leading edge (≥2 s), BATTLEFIELD §B3.

    `t0..t1` is the advance (forced to ≥2 s); the line is drawn over `a..b`.
    `followers` is a list of geo points that flip to the attacker emblem as the
    edge passes them (the 'Seoul pin flips' beat).
    """
    e = FrontLine(path, a=a, b=b, marker_d=marker_d, spacing=spacing, host=host,
                  txt=txt, rows=rows, emblem=emblem, def_emblem=def_emblem,
                  att_col=att_col, def_col=def_col)
    t0 = float(a if t0 is None else t0)
    t1 = float(max(t0 + 2.0, t1 if t1 is not None else (b - 0.2)))
    e['steamroll'] = (t0, t1)
    e['followers'] = [(float(lo), float(la)) for lo, la in followers]
    # no camera react: a 0.4 s dive react spiked the zoom check to 70 %/s
    # (CAM_SMOOTH > 40 %/s). The follow-pan belongs to the beat, not the line.
    return e


def Steamroll(elem, t0, t1):
    """Attach a steamroll (advance 0→1 over [t0,t1], ≥ 2 s) to a FrontLine element."""
    elem['steamroll'] = (float(t0), float(max(t1, t0 + 2.0)))
    elem['cam_reacts'] = [{'t': float(t0), 'pan_h': 0.03, 'rot': 0.5, 'dur': 0.40, 'dive': True}]
    return elem


def corridor_poly(pts, half_w_deg=0.55):
    """Offset a polyline into a closed corridor polygon (geographic degrees)."""
    if len(pts) < 2:
        return list(pts)
    left, right = [], []
    for i, (lo, la) in enumerate(pts):
        if i == 0:
            dlo, dla = pts[1][0] - lo, pts[1][1] - la
        elif i == len(pts) - 1:
            dlo, dla = lo - pts[i - 1][0], la - pts[i - 1][1]
        else:
            dlo = pts[i + 1][0] - pts[i - 1][0]
            dla = pts[i + 1][1] - pts[i - 1][1]
        L = math.hypot(dlo, dla) or 1.0
        nx, ny = -dla / L * half_w_deg, dlo / L * half_w_deg
        left.append((lo + nx, la + ny))
        right.append((lo - nx, la - ny))
    return left + list(reversed(right))



_USSR_ADMINS = (
    'Russia', 'Ukraine', 'Belarus', 'Lithuania', 'Latvia', 'Estonia',
    'Moldova', 'Georgia', 'Armenia', 'Azerbaijan', 'Kazakhstan',
    'Uzbekistan', 'Turkmenistan', 'Kyrgyzstan', 'Tajikistan',
)


def _rings_from_geom(geom, simplify=0.03):
    try:
        geom = geom.simplify(simplify, preserve_topology=True)
    except Exception:
        pass
    out = []
    geoms = getattr(geom, 'geoms', None) or [geom]
    for g in geoms:
        try:
            ext = list(g.exterior.coords)
        except Exception:
            continue
        if len(ext) >= 3:
            out.append([(float(x), float(y)) for x, y in ext])
    return out


def _load_ne_admin0(name):
    """Load a named admin-0 country from the Natural Earth 10m shapefile."""
    if name in _NE_CACHE:
        return _NE_CACHE[name]
    import shapefile
    from shapely.geometry import shape
    r = shapefile.Reader(_NE_SHP)
    fields = [f[0] for f in r.fields[1:]]
    target = name.strip().lower()
    found = None
    for rec, shp in zip(r.iterRecords(), r.iterShapes()):
        d = dict(zip(fields, rec))
        aliases = {str(d.get(k) or '').strip().lower()
                   for k in ('ADMIN', 'NAME', 'NAME_EN', 'NAME_LONG', 'GEOUNIT')}
        if target in aliases:
            found = shape(shp.__geo_interface__)
            break
    if found is None:
        raise KeyError(f'country_rings: {name!r} not in ne_rings.json or {_NE_SHP}')
    rings = _rings_from_geom(found)
    if not rings:
        raise KeyError(f'country_rings: {name!r} produced no rings')
    _NE_CACHE[name] = rings
    return rings



try:  # NE admin-1 resolved per host (GGT_NE_ADM1, data/ne_adm1, research/ne/admin1)
    from ..paths import ne_adm1_shp as _ne_adm1_shp
except Exception:
    from paths import ne_adm1_shp as _ne_adm1_shp
_ADM1_SHP = str(_ne_adm1_shp('ne_10m_admin_1_states_provinces.shp'))


_USSR_ADMINS = (
    'Russia', 'Ukraine', 'Belarus', 'Lithuania', 'Latvia', 'Estonia',
    'Moldova', 'Georgia', 'Armenia', 'Azerbaijan', 'Kazakhstan',
    'Uzbekistan', 'Turkmenistan', 'Kyrgyzstan', 'Tajikistan',
)

def _ne_geom(admin):
    """Single NE 10m admin-0 geometry, exact ADMIN match (public domain)."""
    import shapefile
    from shapely.geometry import shape
    r = shapefile.Reader(_NE_SHP)
    fields = [f[0] for f in r.fields[1:]]
    target = admin.strip().lower()
    for rec, shp in zip(r.iterRecords(), r.iterShapes()):
        d = dict(zip(fields, rec))
        if str(d.get('ADMIN') or '').strip().lower() == target:
            return shape(shp.__geo_interface__)
    raise KeyError(f'NE admin-0 {admin!r} not found')


_NE_CACHE = {}
try:  # Natural Earth admin-0 resolved per host (GGT_NE_DIR, /tmp/ne, data/ne)
    from ..paths import ne_shp as _ne_shp
except Exception:
    from paths import ne_shp as _ne_shp
_NE_SHP = str(_ne_shp('ne_10m_admin_0_countries.shp'))





def _manchukuo_geom():
    """1945 Manchukuo extent from Natural Earth 10m admin-1 (public domain).

    Core: Liaoning + Jilin + Heilongjiang. Plus the historical Xing'an /
    Hulunbuir arm (eastern Inner Mongolia) and Rehe (northern Hebei).
    Not modern 'all of northeast China' and not Russian territory north of
    the Amur. Derived, not a third-party historical shapefile.
    """
    import shapefile
    from shapely.geometry import shape, box
    from shapely.ops import unary_union
    r = shapefile.Reader(_ADM1_SHP)
    fields = [f[0] for f in r.fields[1:]]
    want = {}
    for rec, shp in zip(r.iterRecords(), r.iterShapes()):
        d = dict(zip(fields, rec))
        if str(d.get('adm0_a3') or '') != 'CHN':
            continue
        iso = str(d.get('iso_3166_2') or '')
        if iso in ('CN-HL', 'CN-JL', 'CN-LN', 'CN-NM', 'CN-HE'):
            want[iso] = shape(shp.__geo_interface__)
    parts = [want['CN-HL'], want['CN-JL'], want['CN-LN']]
    # Xing'an / Hulunbuir arm — east of ~116.2E, north of ~41.6N, cut off the
    # Gobi / Alxa west. Also keeps Tongliao/Chifeng slivers that were in Rehe.
    if 'CN-NM' in want:
        # Hulunbuir / north Xing'an: keep the modern Mongolia border (~115.5E).
        # A clip at 116.15 was cutting the western arm.
        parts.append(want['CN-NM'].intersection(box(114.90, 46.20, 126.8, 53.7)))
        # Chifeng / Tongliao / Hinggan (eastern Inner Mongolia only).
        parts.append(want['CN-NM'].intersection(box(116.50, 41.50, 126.8, 46.35)))
    # Rehe (Jehol): Chengde lobe, not Beijing or the North China Plain.
    if 'CN-HE' in want:
        # Fengning / Chengde / Weichang only. 115.1E was pulling in
        # Zhangjiakou (Chahar) and leaving a box corner at the frame edge.
        parts.append(want['CN-HE'].intersection(box(116.20, 40.35, 119.85, 43.10)))
    return unary_union(parts)


def country_rings(name='Egypt'):

    """Real Natural Earth admin-0 exterior rings (no kite hulls).

    Egypt is vendored in data/ne_rings.json. Other names (Japan, Russia, …)
    are loaded on demand from the public-domain NE 10m shapefile.
    """
    doc = load_json('ne_rings.json')
    if name in doc.get('countries', {}):
        rings = doc['countries'][name]['admin0']
        return [[(float(x), float(y)) for x, y in ring] for ring in rings if len(ring) >= 3]
    if name == 'Manchuria':
        # Ref4 f_0169 fills northeast China, not all of China.
        from shapely.geometry import box
        china = _ne_geom('China')
        geom = china.intersection(box(115.0, 38.0, 138.0, 55.5))
        rings = _rings_from_geom(geom, simplify=0.04)
        _NE_CACHE[name] = rings
        return rings
    if name in ('Manchukuo', 'Manchuria1945'):
        rings = _rings_from_geom(_manchukuo_geom(), simplify=0.02)
        _NE_CACHE[name] = rings
        return rings
    if name in ('ManchuriaKorea', 'ManchukuoKorea', 'ManchukuoKoreaJapan'):
        # f_0169 crimson region is 1945 Manchukuo + Korea + Japan (all crimson).
        from shapely.ops import unary_union
        geom = unary_union([
            _manchukuo_geom(),
            _ne_geom('North Korea'),
            _ne_geom('South Korea'),
            _ne_geom('Japan'),
        ])
        rings = _rings_from_geom(geom, simplify=0.02)
        _NE_CACHE[name] = rings
        return rings
    if name in ('USSR', 'Soviet Union', 'SovietUnion'):
        # 1979 Soviet Union = NE 10m union of the 15 republics (public domain).
        from shapely.ops import unary_union
        geoms = [_ne_geom(n) for n in _USSR_ADMINS]
        rings = _rings_from_geom(unary_union(geoms), simplify=0.04)
        _NE_CACHE[name] = rings
        return rings
    return _load_ne_admin0(name)


def nile_subject_rings():
    """Nile valley + delta = union of NE 10m Egypt admin-1 governorates.

    Source: Natural Earth 10m admin-1 (public domain), stored in data/ne_rings.json.
    The Mediterranean coastline of the delta is the real coast, not a city-hull.
    """
    global _NILE_RINGS
    if _NILE_RINGS is not None:
        return _NILE_RINGS
    doc = load_json('ne_rings.json')
    rings = doc['countries']['Egypt']['nile_admin1']
    _NILE_RINGS = [[(float(x), float(y)) for x, y in ring] for ring in rings if len(ring) >= 3]
    return _NILE_RINGS


def rising_sun_pin(d=50):
    """Ref4 f_0169 faction pin: ~50 px red disc, white radiating wedges."""
    d = int(max(40, min(70, d)))
    pad = 4
    S = d + pad * 2
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    cx = cy = S / 2.0
    r = d / 2.0
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(200, 30, 30, 255))
    n = 16
    step = 360.0 / n
    for i in range(0, n, 2):
        a0 = math.radians(i * step - 90)
        a1 = math.radians((i + 1) * step - 90)
        pts = [(cx, cy),
               (cx + r * math.cos(a0), cy + r * math.sin(a0)),
               (cx + r * math.cos(a1), cy + r * math.sin(a1))]
        dr.polygon(pts, fill=(255, 255, 255, 255))
    return im



def hs_disc_pin(d=50):
    """Red 50 px disc with the PD gold hammer-and-sickle (ref4 outer pins)."""
    import cairosvg
    from io import BytesIO
    d = int(max(40, min(70, d)))
    pad = 4
    S = d + pad * 2
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    cx = cy = S / 2.0
    r = d / 2.0
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(200, 24, 24, 255))
    svg = Path(__file__).resolve().parents[1] / 'assets' / 'emblems' / 'hammer_sickle.svg'
    raw = svg.read_text().replace('fill:#cc0000', 'fill:#cc0000;fill-opacity:0')
    glyph_d = int(d * 0.72)
    png = cairosvg.svg2png(bytestring=raw.encode('utf-8'),
                           output_width=glyph_d, output_height=glyph_d)
    glyph = Image.open(BytesIO(png)).convert('RGBA')
    arr = np.asarray(glyph).copy()
    rr, gg, bb, aa = arr[:,:,0], arr[:,:,1], arr[:,:,2], arr[:,:,3]
    arr[(rr > 140) & (gg < 80) & (bb < 80), 3] = 0
    # force gold
    gold = arr.copy()
    vis = gold[:, :, 3] > 16
    gold[vis, 0] = 255
    gold[vis, 1] = 215
    gold[vis, 2] = 0
    glyph = Image.fromarray(gold, 'RGBA')
    im.alpha_composite(glyph, ((S - glyph_d) // 2, (S - glyph_d) // 2))
    return im


def solid_pin(d=50, col=(200, 30, 30)):
    """Ref4 f_0169 opposing-faction pin: solid ~50 px disc (no copied emblem)."""
    d = int(max(40, min(70, d)))
    pad = 4
    S = d + pad * 2
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    cx = cy = S / 2.0
    r = d / 2.0
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=tuple(col) + (255,))
    return im


def star_pin(d=50, col=(200, 30, 30), star_col=(255, 255, 255), points=5):
    """Disc with a plain five-point star (no national flag copied).

    The neutral attacker mark for fronts that are not Japan: the old front line
    always painted a rising sun, so a Korean or American front carried Japanese
    iconography. A drawn star is geometric, uncopyrighted, and reads at 50 px.
    """
    d = int(max(40, min(70, d)))
    pad = 4
    S = d + pad * 2
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    cx = cy = S / 2.0
    r = d / 2.0
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=tuple(col) + (255,))
    ro = r * 0.62
    ri = ro * 0.42
    pts = []
    for i in range(points * 2):
        ang = -math.pi / 2 + i * math.pi / points
        rr = ro if i % 2 == 0 else ri
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    dr.polygon(pts, fill=tuple(star_col) + (255,))
    return im


def custom_emblem_pin(spec, d=50, col=(200, 30, 30)):
    """PNG emblem (alpha) centred on the disc; `spec` is a path or asset name."""
    d = int(max(40, min(70, d)))
    raw = str(spec or '').strip().strip('"\'')
    cand = [Path(raw)] if raw else []
    if raw and not Path(raw).is_absolute():
        cand += [Path(__file__).resolve().parents[1] / raw,
                 Path(__file__).resolve().parents[1] / 'assets' / 'emblems' / raw]
    src = next((p for p in cand if p.is_file()), None)
    if src is None:
        raise FileNotFoundError(f'FrontLine emblem custom:{raw} not found')
    pad = 4
    S = d + pad * 2
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    cx = cy = S / 2.0
    r = d / 2.0
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=tuple(col) + (255,))
    glyph_d = int(d * 0.72)
    glyph = Image.open(src).convert('RGBA').resize((glyph_d, glyph_d), Image.LANCZOS)
    im.alpha_composite(glyph, ((S - glyph_d) // 2, (S - glyph_d) // 2))
    return im


# Emblem grammar for a front line. `rising_sun` is the ref4 *Japan* mark; every
# other story must name its own, otherwise Japanese iconography leaks into a
# Korean / American / neutral front (S09 in REFERENCE_COVERAGE was PARTIAL).
FRONT_EMBLEMS = ('rising_sun', 'hammer_sickle', 'star', 'disc', 'custom')
_EMBLEM_ALIAS = {
    'rising_sun': 'rising_sun', 'risingsun': 'rising_sun', 'sun': 'rising_sun',
    'japan': 'rising_sun', 'jp': 'rising_sun',
    'hammer_sickle': 'hammer_sickle', 'hammersickle': 'hammer_sickle',
    'ussr': 'hammer_sickle', 'soviet': 'hammer_sickle', 'soviet_union': 'hammer_sickle',
    'star': 'star', 'usa': 'star', 'us': 'star', 'rok': 'star', 'korea': 'star',
    'south_korea': 'star', 'north_korea': 'star', 'dprk': 'star', 'neutral': 'star',
    'disc': 'disc', 'solid': 'disc', 'dot': 'disc', 'none': 'disc', 'plain': 'disc',
}


def emblem_kind(emblem):
    """Normalise an emblem name ('Japan', 'hammer-sickle', 'custom:x.png')."""
    raw = str(emblem or 'rising_sun').strip()
    low = raw.lower().replace('-', '_').replace(' ', '_')
    if low.startswith('custom:'):
        return 'custom', raw.split(':', 1)[1]
    return _EMBLEM_ALIAS.get(low, None), None


def emblem_pin(emblem, d=50, col=(200, 30, 30)):
    """Render a front-line disc for the requested emblem (raises if unknown)."""
    kind, arg = emblem_kind(emblem)
    if kind == 'rising_sun':
        return rising_sun_pin(d)
    if kind == 'hammer_sickle':
        return hs_disc_pin(d)
    if kind == 'star':
        return star_pin(d, col)
    if kind == 'disc':
        return solid_pin(d, col)
    if kind == 'custom':
        return custom_emblem_pin(arg, d, col)
    raise ValueError(f"FrontLine emblem {emblem!r} is not one of {FRONT_EMBLEMS}")


def pins_along_border(ring, n=8, side='in', offset_deg=0.28, lat_min=None):
    """Place n pins just inside or outside a political ring, along its northern stretch."""
    if not ring or len(ring) < 3:
        return []
    pts = list(ring)
    if pts[0] != pts[-1]:
        pts = pts + [pts[0]]
    segs = []
    total = 0.0
    for a, b in zip(pts, pts[1:]):
        # skip southern desert stretch if asked
        mid_lat = (a[1] + b[1]) / 2.0
        if lat_min is not None and mid_lat < lat_min:
            continue
        l = math.hypot(b[0] - a[0], b[1] - a[1])
        segs.append((a, b, l, total))
        total += l
    if total < 1e-6 or not segs:
        return []
    out = []
    for i in range(n):
        goal = (i + 0.5) / n * total
        for a, b, l, acc in segs:
            if acc + l >= goal and l > 0:
                u = (goal - acc) / l
                lo = a[0] + (b[0] - a[0]) * u
                la = a[1] + (b[1] - a[1]) * u
                dlo, dla = b[0] - a[0], b[1] - a[1]
                L = math.hypot(dlo, dla) or 1.0
                # outward normal (approx, lon/lat)
                nx, ny = dla / L, -dlo / L
                sign = -1.0 if side == 'in' else 1.0
                out.append((lo + sign * nx * offset_deg, la + sign * ny * offset_deg))
                break
    return out


def _densify(pts, step=0.28):
    if len(pts) < 2:
        return list(pts)
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(round(d / max(step, 1e-6))))
        for i in range(1, n + 1):
            u = i / float(n)
            out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
    return out


def _offset_var(pts, width_fn):
    if len(pts) < 2:
        return list(pts)
    left, right = [], []
    for i, (lo, la) in enumerate(pts):
        if i == 0:
            dlo, dla = pts[1][0] - lo, pts[1][1] - la
        elif i == len(pts) - 1:
            dlo, dla = lo - pts[i - 1][0], la - pts[i - 1][1]
        else:
            dlo = pts[i + 1][0] - pts[i - 1][0]
            dla = pts[i + 1][1] - pts[i - 1][1]
        L = math.hypot(dlo, dla) or 1.0
        w = width_fn(lo, la)
        nx, ny = -dla / L * w, dlo / L * w
        left.append((lo + nx, la + ny))
        right.append((lo - nx, la - ny))
    return left + list(reversed(right))


def _hull(points):
    pts = sorted(set((round(p[0], 5), round(p[1], 5)) for p in points))
    if len(pts) <= 3:
        return pts
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def draw(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.50, 0.20)
    if al <= 0:
        return
    style = e.get('style') or 'tint'
    rings = e.get('rings') or []
    if style == 'mute':
        mute_outside(fr, view, rings, desat=e.get('desat', 0.90),
                     dim=e.get('dim', 0.48), alpha=al,
                     outline=int(e.get('outline') or 4),
                     gain=float(e.get('gain') or 1.0),
                     floor=float(e.get('floor') or 0.0))
    elif style == 'outline':
        _glow_outline(fr, view, rings, alpha=al,
                      width=int(e.get('outline_width') or 4), thick=False,
                      style=e.get('outline_style') or 'thin')
    else:
        fill_rings(fr, view, rings, e.get('col') or FACTION['japan'],
                   alpha=float(e.get('alpha') or 0.70) * al,
                   outline=int(e.get('outline') or 4),
                   texture=bool(e.get('texture')),
                   outline_width=e.get('outline_width'),
                   thick_outline=bool(e.get('thick_outline')),
                   lab_target=e.get('lab_target'),
                   outline_style=e.get('outline_style') or 'soft',
                   outline_rings=e.get('outline_rings'),
                   blend=e.get('blend') or 'alpha')
        if e.get('pin_ll') or e.get('dot_ll') or e.get('border_pins', True):
            from .core import paste as _paste
            md = int(e.get('marker_d') or 50)
            sun = e.setdefault('_sun_pin', emblem_pin(e.get('pin_emblem') or 'rising_sun', md))
            pins = e.get('pin_ll')
            if pins:
                for lo, la in pins:
                    x, y = view(lo, la)
                    _paste(fr, sun, x, y, al, 1.0)
            dots = e.get('dot_ll')
            if dots:
                dd = int(e.get('dot_d') or 50)
                if str(e.get('dot_style') or 'solid') == 'hammer_sickle':
                    disc = e.setdefault('_hs_pin', hs_disc_pin(dd))
                else:
                    disc = e.setdefault('_solid_pin', solid_pin(dd, (200, 24, 24)))
                for lo, la in dots:
                    x, y = view(lo, la)
                    _paste(fr, disc, x, y, al, 1.0)
            elif e.get('border_pins', True):
                disc = e.setdefault('_solid_pin', solid_pin(md, (200, 30, 30)))
                for ring in rings:
                    for lo, la in pins_along_border(ring, n=8, side='in', lat_min=29.8):
                        x, y = view(lo, la)
                        _paste(fr, sun, x, y, al, 1.0)
                    for lo, la in pins_along_border(ring, n=8, side='out',
                                                    offset_deg=0.38, lat_min=30.0):
                        x, y = view(lo, la)
                        _paste(fr, disc, x, y, al, 1.0)
def draw_front(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.35, 0.20)
    if al <= 0:
        return
    path = e.get('path') or []
    if len(path) < 2:
        return
    pts = [view(p[0], p[1]) for p in path]
    steam = e.get('steamroll')
    advance = 0.0
    if steam:
        t0, t1 = steam
        if t >= t0:
            advance = ease(min(1.0, max(0.0, (t - t0) / max(1e-6, t1 - t0))))
    total = 0.0
    lens = []
    for a, b in zip(pts, pts[1:]):
        l = math.hypot(b[0] - a[0], b[1] - a[1])
        lens.append(l)
        total += l
    contact = advance * total

    def _pt(frac):
        goal = max(0.0, min(1.0, frac)) * total
        acc = 0.0
        for (a, b), l in zip(zip(pts, pts[1:]), lens):
            if acc + l >= goal and l > 0:
                u = (goal - acc) / l
                return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
            acc += l
        return pts[-1]

    def _dir(frac):
        p1 = _pt(max(0.0, frac - 0.02))
        p2 = _pt(min(1.0, frac + 0.02))
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        L = math.hypot(dx, dy) or 1.0
        return dx / L, dy / L

    # 1. attacker wash behind the contact
    att_col = tuple(e.get('att_col') or (200, 30, 30))
    if contact > 8:
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        drawn = [pts[0]]
        acc = 0.0
        for (a, b), l in zip(zip(pts, pts[1:]), lens):
            if acc + l >= contact:
                u = (contact - acc) / max(l, 1e-6)
                drawn.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
                break
            drawn.append(b)
            acc += l
        if len(drawn) >= 2:
            d.line(drawn, fill=tuple(att_col) + (int(160 * al),), width=70, joint='curve')
        fr.alpha_composite(ov.filter(ImageFilter.GaussianBlur(8)))

    from .core import paste as _paste
    md = int(e.get('marker_d') or 50)
    md = max(40, min(70, md))
    rows = int(e.get('rows') or FRONT_ROWS)
    spacing = float(e.get('spacing') or 72)
    def_col = tuple(e.get('def_col') or (200, 30, 30))
    # The emblem option used to be accepted and then ignored: every front drew
    # the ref4 rising sun, so a Korean or American line carried Japanese
    # iconography. `emblem_pin` renders the requested mark (see FRONT_EMBLEMS).
    try:
        sun = e.setdefault('_att_pin', emblem_pin(e.get('emblem') or 'rising_sun', md, att_col))
    except Exception as exc:                                     # noqa: BLE001
        e['_emblem_error'] = str(exc)
        sun = e.setdefault('_att_pin', solid_pin(md, att_col))
    d_em = e.get('def_emblem')
    if d_em is None:
        # the defender must stay distinguishable from the attacker
        kind, _ = emblem_kind(e.get('emblem') or 'rising_sun')
        d_em = 'star' if kind == 'disc' else 'disc'
    try:
        disc = e.setdefault('_def_pin', emblem_pin(d_em, md, def_col))
    except Exception:                                            # noqa: BLE001
        disc = e.setdefault('_def_pin', solid_pin(md, def_col))
    frac_contact = (contact / total) if total else 0.0
    n_ahead = max(3, int((1.0 - frac_contact) * total / max(spacing, 1.0)))

    # 2. two rows of emblem discs riding the whole edge — the front row sits on
    #    the line, the second row is staggered half a step to the side. Behind
    #    the contact the same line shows the attacker emblem (ref4 front).
    n_all = max(3, int(total / max(spacing, 1.0)) + 1)
    for row in range(rows):
        for i in range(n_all):
            frac = i / max(1, n_all - 1)
            x, y = _pt(frac)
            dx, dy = _dir(frac)
            nx, ny = -dy, dx
            side = 1.0 if row % 2 == 0 else -1.0
            x += nx * (side * row * md * 0.62)
            y += ny * (side * row * md * 0.62)
            if steam is None:
                # a static front still has two sides: the attacker emblem rides
                # the first row, the defender disc the second (before, a front
                # without a steamroll drew only red discs and never showed the
                # emblem the story asked for)
                pin = sun if row % 2 == 0 else disc
            else:
                pin = disc if frac >= frac_contact else sun
            _paste(fr, pin, x, y, al * (0.80 if row else 1.0), 1.0)

    # 3. glowing leading edge at the contact (8–14 px, ≥2 s of advance)
    if steam and 0.0 < advance < 1.0:
        cx, cy = _pt(frac_contact)
        dx, dy = _dir(frac_contact)
        nx, ny = -dy, dx
        L = 190.0
        p1 = (cx - nx * L, cy - ny * L)
        p2 = (cx + nx * L, cy + ny * L)
        pulse = 0.78 + 0.22 * math.sin((t - steam[0]) * 9.0)
        gw = int((FRONT_EDGE_GLOW[0] + FRONT_EDGE_GLOW[1]) / 2)
        glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.line([p1, p2], fill=(255, 226, 150, int(150 * pulse * al)), width=gw + 14)
        glow = glow.filter(ImageFilter.GaussianBlur(9))
        fr.alpha_composite(glow)
        edge = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ed = ImageDraw.Draw(edge)
        ed.line([p1, p2], fill=(255, 244, 210, int(240 * al)), width=gw)
        ed.line([p1, p2], fill=(255, 255, 255, int(255 * al)), width=max(3, gw // 3))
        fr.alpha_composite(edge)
        e['_edge_px'] = gw
        e['_edge_at'] = round(frac_contact, 3)
    elif advance >= 1.0:
        e['_edge_px'] = 0
        e['_edge_at'] = 1.0


def egypt_front_path():
    """Suez–Sinai approach used as a steamroll demo path (NE city coords)."""
    return [(32.55, 31.0), (32.35, 30.0), (32.0, 29.0), (31.4, 27.5), (30.8, 26.0)]
