"""ggt_sprites.py — Clean GeoGlobeTales-style 3D/Vector Die-Cut Sticker Sprites & Map Actors (2026-10-26).
Follows the exact GeoGlobeTales visual grammar:
- Natural, bright satellite map (85-90% of screen, NO giant rectangular HUD boxes or multi-line text tables).
- Glossy 3D Fluent icons (`fluent/<name>.png`) and clean vector icons wrapped in a uniform 6px white die-cut sticker border +
  soft drop shadow so every icon pops cleanly over satellite terrain.
- Map-anchored animated actors for Mystery/Investigation (Hooded Suspect silhouette, FBI/Detective squad, Police Cars driving in
  with flashing red/blue emergency light rings, flying mail envelopes) and Company/AI (3D Wafer, 3D Go Board, GPU Core Die, Cargo Jet).
"""
import os, math, numpy as np, skia
from PIL import Image, ImageFilter, ImageDraw
import gt, props as PR, ggt_kit as K, ggt_fx as FX
from gt import W, H, clamp

ICON_ROOT = "/workspace/next6/eng_test/geo_template/assets/icon_lib"
_CACHE = {}

def _ee(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)

def _spring(u):
    if u <= 0: return 0.0
    if u < 0.14: return 1.14 * (1 - (1 - u / 0.14) ** 3)
    if u < 0.30: return 1.14 - 0.14 * (0.5 - 0.5 * math.cos(math.pi * (u - 0.14) / 0.16))
    return 1.0

def _st(c, a_, wd, bl=0, cap=skia.Paint.kRound_Cap):
    q = PR.P(c, a_, stroke=wd, blur=bl) if bl else PR.P(c, a_, stroke=wd)
    q.setStrokeCap(cap)
    q.setStrokeJoin(skia.Paint.kRound_Join)
    return q

def _font(fam="Fredoka", wght=700, sz=34):
    f = skia.Font(K._tf(fam, wght), float(sz))
    f.setSubpixel(True)
    return f

def make_diecut(pil_rgba, size=220, border_px=7, shadow_blur=10):
    """Resize RGBA image to `size` and add a crisp white die-cut sticker border + soft drop shadow (GeoGlobeTales style)."""
    w, h = pil_rgba.size
    sc = float(size) / max(w, h)
    nw, nh = max(8, int(round(w * sc))), max(8, int(round(h * sc)))
    im = pil_rgba.resize((nw, nh), Image.LANCZOS)
    pad = border_px + shadow_blur * 2 + 12
    cw, ch = nw + 2 * pad, nh + 2 * pad
    canv = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    canv.paste(im, (pad, pad))
    al = canv.split()[3]
    # Dilated white sticker outline
    dil = al.filter(ImageFilter.MaxFilter(border_px * 2 + 1)).filter(ImageFilter.GaussianBlur(0.8))
    dil_arr = np.clip(np.asarray(dil, dtype=np.float32) * 1.6, 0, 255).astype(np.uint8)
    white_rim = Image.new("RGBA", (cw, ch), (255, 255, 255, 0))
    white_rim.putalpha(Image.fromarray(dil_arr))
    # Soft drop shadow below white rim
    sh_al = Image.fromarray(dil_arr).filter(ImageFilter.GaussianBlur(shadow_blur))
    sh_arr = (np.asarray(sh_al, dtype=np.float32) * 0.55).astype(np.uint8)
    sh_im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    sh_im.putalpha(Image.fromarray(sh_arr))
    sh_im = sh_im.transform((cw, ch), Image.AFFINE, (1, 0, -3, 0, 1, -7))
    out = Image.alpha_composite(sh_im, white_rim)
    out = Image.alpha_composite(out, canv)
    return skia.Image.fromarray(np.asarray(out), colorType=skia.kRGBA_8888_ColorType)

def fluent_sticker(name, size=200, border_px=7):
    """Load a glossy 3D icon from icon_lib (`fluent/` or `3dicons/`) and return a cached skia.Image with die-cut sticker border."""
    key = ("fluent", name, size, border_px)
    if key in _CACHE:
        return _CACHE[key]
    import sys
    sys.path.insert(0, ICON_ROOT)
    import find as _find
    rel = _find.path(name)
    fp = os.path.join(ICON_ROOT, rel)
    pil_im = Image.open(fp).convert("RGBA")
    sk_im = make_diecut(pil_im, size=size, border_px=border_px)
    _CACHE[key] = sk_im
    return sk_im

def suspect_sticker(size=230):
    """Build a crisp high-res vector illustration of the Iconic Hooded Unabomber Suspect (dark hoodie + aviator sunglasses + mystery '?')
    and wrap it in a 7px white die-cut sticker border + drop shadow."""
    key = ("suspect", size)
    if key in _CACHE:
        return _CACHE[key]
    S = 400
    surf = skia.Surface(S, S)
    cv = surf.getCanvas()
    cv.clear(skia.Color4f(0, 0, 0, 0))
    cx, cy = S / 2, S / 2 + 10
    # Red warning halo disc behind suspect
    cv.drawCircle(cx, cy - 10, 145, PR.P((215, 36, 36), 0.96))
    cv.drawCircle(cx, cy - 10, 145, _st((255, 214, 60), 1.0, 8.0))
    # Dark charcoal hoodie shoulders & torso
    sh_p = skia.Path()
    sh_p.moveTo(cx - 118, cy + 125)
    sh_p.quadTo(cx - 112, cy + 35, cx - 55, cy + 18)
    sh_p.lineTo(cx + 55, cy + 18)
    sh_p.quadTo(cx + 112, cy + 35, cx + 118, cy + 125)
    sh_p.close()
    cv.drawPath(sh_p, PR.P((32, 38, 48), 1.0))
    cv.drawPath(sh_p, _st((65, 75, 92), 1.0, 5.0))
    # Outer pointed hood
    hd = skia.Path()
    hd.moveTo(cx - 82, cy + 28)
    hd.cubicTo(cx - 95, cy - 85, cx - 45, cy - 142, cx, cy - 148)
    hd.cubicTo(cx + 45, cy - 142, cx + 95, cy - 85, cx + 82, cy + 28)
    hd.close()
    cv.drawPath(hd, PR.P((38, 45, 58), 1.0))
    cv.drawPath(hd, _st((85, 98, 120), 1.0, 5.0))
    # Shadowed inner face opening
    cv.drawOval(skia.Rect.MakeXYWH(cx - 52, cy - 105, 104, 122), PR.P((16, 20, 26), 1.0))
    # Iconic Aviator Sunglasses (reflective silver/amber lenses + gold bridge)
    for sgn in (-1, 1):
        lx = cx + sgn * 26
        ly = cy - 48
        lens = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(lx - 22, ly - 15, 44, 30), 10, 10)
        cv.drawRRect(lens, PR.P((255, 195, 50), 0.95))
        cv.drawRRect(lens, _st((255, 255, 255), 1.0, 3.5))
        cv.drawLine(lx - 12, ly - 8, lx + 8, ly + 8, _st((255, 255, 255), 0.85, 4.0))
    cv.drawLine(cx - 6, cy - 52, cx + 6, cy - 52, _st((255, 214, 60), 1.0, 4.5))
    # Hoodie drawstrings
    cv.drawLine(cx - 26, cy + 25, cx - 28, cy + 78, _st((220, 225, 235), 0.9, 4.5))
    cv.drawLine(cx + 26, cy + 25, cx + 28, cy + 78, _st((220, 225, 235), 0.9, 4.5))
    arr = surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
    sk_im = make_diecut(Image.fromarray(arr), size=size, border_px=8)
    _CACHE[key] = sk_im
    return sk_im

def gpu_sticker(size=220):
    """Clean die-cut 3D-style GPU processor medallion with 4x4 glowing emerald cores and gold pins."""
    key = ("gpu", size)
    if key in _CACHE:
        return _CACHE[key]
    S = 360
    surf = skia.Surface(S, S)
    cv = surf.getCanvas()
    cv.clear(skia.Color4f(0, 0, 0, 0))
    cx, cy = S / 2, S / 2
    R = 110
    # Gold pins around substrate
    for k in np.linspace(-0.78, 0.78, 8):
        p = k * R
        cv.drawLine(cx + p, cy - R - 20, cx + p, cy - R, _st((255, 210, 65), 1.0, 7.0))
        cv.drawLine(cx + p, cy + R, cx + p, cy + R + 20, _st((255, 210, 65), 1.0, 7.0))
        cv.drawLine(cx - R - 20, cy + p, cx - R, cy + p, _st((255, 210, 65), 1.0, 7.0))
        cv.drawLine(cx + R, cy + p, cx + R + 20, cy + p, _st((255, 210, 65), 1.0, 7.0))
    rc = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx - R, cy - R, 2 * R, 2 * R), 18, 18)
    cv.drawRRect(rc, PR.P((18, 36, 26), 1.0))
    cv.drawRRect(rc, _st((118, 235, 60), 1.0, 6.0))
    step = (R * 1.56) / 4.0
    for r in range(4):
        for c in range(4):
            x0 = cx - R * 0.78 + c * step
            y0 = cy - R * 0.78 + r * step
            cell = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x0 + 4, y0 + 4, step - 8, step - 8), 6, 6)
            cv.drawRRect(cell, PR.P((118, 240, 65), 1.0))
    arr = surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
    sk_im = make_diecut(Image.fromarray(arr), size=size, border_px=8)
    _CACHE[key] = sk_im
    return sk_im

def wafer_sticker(size=230):
    """Clean die-cut 300mm iridescent rainbow silicon wafer sticker."""
    key = ("wafer", size)
    if key in _CACHE:
        return _CACHE[key]
    S = 360
    surf = skia.Surface(S, S)
    cv = surf.getCanvas()
    cv.clear(skia.Color4f(0, 0, 0, 0))
    cx, cy = S / 2, S / 2
    R = 135
    sh = skia.GradientShader.MakeLinear(
        [(cx - R, cy - R), (cx + R, cy + R)],
        [skia.Color4f(0.15, 0.48, 0.92, 1.0), skia.Color4f(0.30, 0.92, 0.95, 1.0), skia.Color4f(0.62, 0.30, 0.92, 1.0)],
        [0.0, 0.5, 1.0]
    )
    cv.drawCircle(cx, cy, R, PR.P(shader=sh, a=1.0))
    cv.save()
    c = skia.Path(); c.addCircle(cx, cy, R * 0.94); cv.clipPath(c, doAntiAlias=True)
    for g in np.linspace(-R, R, 8):
        cv.drawLine(cx + g, cy - R, cx + g, cy + R, _st((235, 250, 255), 0.55, 2.2))
        cv.drawLine(cx - R, cy + g, cx + R, cy + g, _st((235, 250, 255), 0.55, 2.2))
    cv.restore()
    cv.drawCircle(cx, cy, R, _st((120, 245, 255), 1.0, 6.0))
    arr = surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
    sk_im = make_diecut(Image.fromarray(arr), size=size, border_px=8)
    _CACHE[key] = sk_im
    return sk_im

def goboard_sticker(size=230):
    """Clean die-cut 3D Kaya-wood Go board sticker with black & white stones and glowing cyan Move 37."""
    key = ("goboard", size)
    if key in _CACHE:
        return _CACHE[key]
    S = 360
    surf = skia.Surface(S, S)
    cv = surf.getCanvas()
    cv.clear(skia.Color4f(0, 0, 0, 0))
    cx, cy = S / 2, S / 2
    R = 125
    rc = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx - R, cy - R, 2 * R, 2 * R), 20, 20)
    cv.drawRRect(rc, PR.P((224, 180, 106), 1.0))
    cv.drawRRect(rc, _st((135, 92, 42), 1.0, 6.0))
    ks = np.linspace(-0.76, 0.76, 5)
    for k in ks:
        p = k * R
        cv.drawLine(cx + p, cy - R * 0.76, cx + p, cy + R * 0.76, _st((48, 32, 14), 0.85, 3.0))
        cv.drawLine(cx - R * 0.76, cy + p, cx + R * 0.76, cy + p, _st((48, 32, 14), 0.85, 3.0))
    step = (ks[1] - ks[0]) * R
    stones = [(-1, -1, 0), (0, -1, 1), (1, 0, 0), (-1, 1, 1), (0, 0, 0), (1, 1, 1), (0, 1, 0)]
    for idx, (ix, iy, col) in enumerate(stones):
        sx, sy = cx + ix * step, cy + iy * step
        c = (22, 25, 30) if col == 0 else (248, 250, 252)
        cv.drawCircle(sx + 2, sy + 4, 20, PR.P((0, 0, 0), 0.35, blur=4))
        cv.drawCircle(sx, sy, 20, PR.P(c, 1.0))
        cv.drawCircle(sx - 6, sy - 6, 5, PR.P((255, 255, 255), 0.45 if col == 0 else 0.9))
        if idx == len(stones) - 1:
            cv.drawCircle(sx, sy, 24, _st((80, 235, 255), 1.0, 5.0))
    arr = surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
    sk_im = make_diecut(Image.fromarray(arr), size=size, border_px=8)
    _CACHE[key] = sk_im
    return sk_im

def draw_img(cv, sk_img, x, y, scale=1.0, al=1.0, rot=0.0):
    if sk_img is None or al <= 0.01 or scale <= 0.01:
        return
    w, h = sk_img.width(), sk_img.height()
    cv.save()
    cv.translate(float(x), float(y))
    if rot:
        cv.rotate(float(rot))
    cv.scale(float(scale), float(scale))
    samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(float(al))
    cv.drawImageRect(sk_img, skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), samp, p)
    cv.restore()

def draw_pill(cv, x, y, txt, bg=(255, 214, 40), fg=(18, 22, 28), sz=36, al=1.0, scale=1.0):
    if not txt or al <= 0.01 or scale <= 0.01:
        return
    f = _font("Fredoka", 700, sz)
    tw = f.measureText(str(txt))
    pw, ph = tw + sz * 1.15, sz * 1.48
    cv.save()
    cv.translate(float(x), float(y))
    cv.scale(float(scale), float(scale))
    rc = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-pw / 2, -ph / 2, pw, ph), ph / 2, ph / 2)
    cv.drawRRect(rc, PR.P((0, 0, 0), 0.45 * al, blur=8))
    cv.drawRRect(rc, PR.P(bg, al))
    cv.drawRRect(rc, _st((255, 255, 255), 0.95 * al, 3.5))
    cv.drawString(str(txt), float(-tw / 2), float(sz * 0.36), f, PR.P(fg, al))
    cv.restore()


class MapSticker(gt.Actor):
    """Single clean GGT die-cut sticker (3D fluent icon or custom vector sprite) anchored to `pos` with optional offset, leader line,
    and a short 1-3 word Pill label directly underneath."""
    z = 22
    qc_kind = "region"
    phenomenon = True
    wake = True
    key = True
    def __init__(s, t0, t1, pos, icon, size=200, off=(0, 175), label=None, pill_bg=(255, 214, 40), pill_fg=(18, 22, 28), leader=True, fo=0.3, **kw):
        super().__init__(t0, t1, **kw)
        s.tag = kw.get("tag", str(icon))
        s.pos = pos
        s.icon = icon
        s.size = size
        s.off = off
        s.callout_offset = off if math.hypot(*off) >= 160 else None
        s.label = label
        s.pbg = pill_bg
        s.pfg = pill_fg
        s.leader = leader
        s.fo = fo
        if icon == "suspect": s.img = suspect_sticker(size)
        elif icon == "gpu": s.img = gpu_sticker(size)
        elif icon == "wafer": s.img = wafer_sticker(size)
        elif icon == "goboard": s.img = goboard_sticker(size)
        else: s.img = fluent_sticker(icon, size)

    def screen_px(s, view, t):
        return float(s.size)

    def draw(s, cv, view, t):
        al = FX._env(t, s.t0, s.t1 + s.fo, 0.12, s.fo)
        if al <= 0.01:
            return
        u = _spring(t - s.t0)
        bx, by = gt._pos(s.pos, view, t)
        x, y = bx + s.off[0], by + s.off[1]
        if s.leader and math.hypot(s.off[0], s.off[1]) > 40:
            dx, dy = x - bx, y - by
            L = math.hypot(dx, dy) + 1e-6
            sx, sy = bx + dx / L * 28, by + dy / L * 28
            ex, ey = x - dx / L * (s.size * 0.42), y - dy / L * (s.size * 0.42)
            cv.drawLine(sx, sy, ex, ey, _st((0, 0, 0), 0.35 * al, 9, 4))
            cv.drawLine(sx, sy, ex, ey, _st((255, 255, 255), 0.95 * al, 4.5))
            cv.drawCircle(sx, sy, 6, PR.P((255, 255, 255), al))
        draw_img(cv, s.img, x, y, scale=u, al=al)
        if s.label:
            draw_pill(cv, x, y + s.size * 0.46 * u, s.label, bg=s.pbg, fg=s.pfg, sz=34, al=al, scale=u)


class PoliceCarConvoyFX(gt.Actor):
    """3D Police Cars (`fluent/police_car` / `oncoming_police_car`) driving in along map paths toward a target with flashing
    Red & Blue emergency siren halos!"""
    z = 24
    qc_kind = "region"
    vehicle = True
    wake = True
    phenomenon = True
    key = True
    def __init__(s, t0, t1, target, starts, dur=1.1, size=145, fo=0.3, **kw):
        super().__init__(t0, t1, **kw)
        s.tag = kw.get("tag", "police")
        s.target = target
        s.starts = starts
        s.path = [starts[0], target]
        s.dur = dur
        s.size = size
        s.fo = fo
        s.img_side = fluent_sticker("police_car", size=size, border_px=6)
        s.img_front = fluent_sticker("oncoming_police_car", size=size, border_px=6)

    def screen_px(s, view, t):
        return float(s.size * 1.4)

    def draw(s, cv, view, t):
        al = FX._env(t, s.t0, s.t1 + s.fo, 0.15, s.fo)
        if al <= 0.01:
            return
        tx, ty = gt.scr(view, *s.target)
        for idx, st_ll in enumerate(s.starts):
            sx, sy = gt.scr(view, *st_ll)
            dt = max(0.0, t - s.t0 - idx * 0.12)
            u = _ee(clamp(dt / s.dur))
            # Stop at a tactical perimeter ring (110 px from target) so cars surround the site without covering the center
            dx, dy = tx - sx, ty - sy
            L = math.hypot(dx, dy) + 1e-6
            stop_d = max(0.0, L - 115.0)
            px = sx + (dx / L) * stop_d * u
            py = sy + (dy / L) * stop_d * u
            # Dashed tire/approach track
            d = _st((255, 255, 255), 0.75 * al, 3.5)
            d.setPathEffect(skia.DashPathEffect.Make([10, 8], 0))
            cv.drawLine(sx, sy, px, py, d)
            # Alternating Red & Blue flashing police siren halos
            is_red = (int((t - s.t0) * 9.0 + idx) % 2 == 0)
            s_col = (255, 40, 45) if is_red else (40, 145, 255)
            ph = ((t - s.t0) * 2.2 + idx * 0.33) % 1.0
            cv.drawCircle(px, py - 12, 32 + 58 * ph, _st(s_col, 0.75 * al * (1 - ph), 6.0, 4))
            cv.drawCircle(px, py - 12, 26, PR.P(s_col, 0.45 * al, blur=10))
            im = s.img_front if abs(dy) > abs(dx) * 1.2 else s.img_side
            draw_img(cv, im, px, py, scale=_spring(dt + 0.05), al=al)
