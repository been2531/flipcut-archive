"""ggt_cinema_skills.py — `@GeoGlobeTales` Progressive Motion Graphics & Real Archival Cutout Library (2026-10-26).
STRICT RULES (from User Review t531u-t539u):
1. ZERO pre-drawn static lines, borders, routes, or arrows! Every line/border/arrow traces progressively (0% -> 100%)
   using `skia.PathMeasure` with a glowing leading head (`draw_progressive_path`, `ProgressivePerimeterFX`, `draw_progressive_callout`).
2. ZERO small-text rectangular boxes (`draw_ggt_pin` boxes banned)! Location names are large bold standalone text (56-66 px)
   with a thick dark outline + drop shadow at the end of a progressive curved arrow.
3. ZERO amateur cartoon human silhouettes! Real archival photographs (`assets/archival/*.jpg`) in crisp white die-cut
   frames / circular medallions with deep drop shadows.
"""
import os, math, numpy as np, skia
from PIL import Image, ImageOps
import gt, props as PR, ggt_kit as K, ggt_fx as FX, cinema_fx as CFX, svg_art as SA, ggt_sprites as GS
from gt import M, W, H, clamp

_HF_CACHE = {}
_ARCH_CACHE = {}

def hf_img(name):
    if name in _HF_CACHE:
        return _HF_CACHE[name]
    p = f"/workspace/next6/eng_test/geo_template/assets/icons_hf/{name}.png"
    im = skia.Image.open(p) if os.path.exists(p) else None
    _HF_CACHE[name] = im
    return im

def archival_sticker(filename, w, h, circle=False, rim_px=8, tint_sepia=False):
    """Loads a real archival photograph from `assets/archival/<filename>`, crops/resizes cleanly with Lanczos,
    and adds a crisp `@GeoGlobeTales` white die-cut sticker rim + soft drop shadow (rectangular Polaroid or circular portrait)."""
    key = (filename, int(w), int(h), bool(circle), int(rim_px), bool(tint_sepia))
    if key in _ARCH_CACHE:
        return _ARCH_CACHE[key]
    p = f"/workspace/next6/eng_test/geo_template/assets/archival/{filename}"
    pil = Image.open(p).convert("RGB")
    pil = ImageOps.fit(pil, (int(w), int(h)), Image.LANCZOS, centering=(0.5, 0.38))
    arr = np.asarray(pil).astype(np.float32)
    if tint_sepia:
        lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
        lum = np.clip((lum - 115.0) * 1.18 + 122.0, 0, 255)
        arr[..., 0] = np.clip(lum * 1.06, 0, 255)
        arr[..., 1] = np.clip(lum * 0.98, 0, 255)
        arr[..., 2] = np.clip(lum * 0.86, 0, 255)
    pad = rim_px + 18
    W_tot, H_tot = int(w) + 2 * pad, int(h) + 2 * pad
    surf = skia.Surface(W_tot, H_tot)
    cx, cy = W_tot / 2.0, H_tot / 2.0
    im_photo = skia.Image.fromarray(
        np.dstack([arr.astype(np.uint8), np.full((int(h), int(w)), 255, np.uint8)]),
        colorType=skia.kRGBA_8888_ColorType
    )
    with surf as cv:
        cv.clear(0)
        if circle:
            r = min(w, h) / 2.0
            cv.drawCircle(cx + 4, cy + 9, r + rim_px, PR.P((0, 0, 0), 0.62, blur=10))
            cv.drawCircle(cx, cy, r + rim_px, PR.P((255, 255, 255), 1.0))
            cv.save()
            c_path = skia.Path(); c_path.addCircle(cx, cy, r)
            cv.clipPath(c_path, doAntiAlias=True)
            cv.drawImage(im_photo, cx - w / 2.0, cy - h / 2.0)
            cv.restore()
            cv.drawCircle(cx, cy, r, GS._st((255, 214, 40), 0.95, 3.5))
        else:
            rc_out = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx - w / 2 - rim_px, cy - h / 2 - rim_px, w + 2 * rim_px, h + 2 * rim_px), 16, 16)
            rc_in = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx - w / 2, cy - h / 2, w, h), 10, 10)
            cv.save(); cv.translate(4, 9); cv.drawRRect(rc_out, PR.P((0, 0, 0), 0.62, blur=10)); cv.restore()
            cv.drawRRect(rc_out, PR.P((255, 255, 255), 1.0))
            cv.save()
            cv.clipRRect(rc_in, doAntiAlias=True)
            cv.drawImage(im_photo, cx - w / 2.0, cy - h / 2.0)
            cv.restore()
    snap = surf.makeImageSnapshot()
    _ARCH_CACHE[key] = snap
    return snap

def _st(c, a_, wd, bl=0, cap=skia.Paint.kRound_Cap):
    q = PR.P(c, a_, stroke=wd, blur=bl) if bl else PR.P(c, a_, stroke=wd)
    q.setStrokeCap(cap)
    q.setStrokeJoin(skia.Paint.kRound_Join)
    return q

def draw_progressive_path(cv, path, u_prog, col=(80, 235, 255), core_w=6.5, glow_w=22.0, al=1.0, show_head=True):
    """Progressively draws `0 -> u_prog` of any `skia.Path` using `skia.PathMeasure`, placing a glowing comet head at the growing tip!"""
    u = clamp(u_prog)
    if u <= 0.005 or al <= 0.01:
        return None
    pm = skia.PathMeasure(path, False)
    L = pm.getLength()
    if L <= 1.0:
        return None
    seg = skia.Path()
    pm.getSegment(0.0, float(L * u), seg, True)
    if _QC_CUR_T is not None and L > 20.0:
        _m_cv = cv.getTotalMatrix()
        _inv_sc = 1080.0 / max(1.0, float(cv.getBaseLayerSize().width()))
        _bb_p = path.computeTightBounds()
        if max(_bb_p.width(), _bb_p.height()) * _inv_sc < 1450.0 or not path.isLastContourClosed():
            _pts_f = []
            for _qf in np.linspace(0.05, 0.95, 24):
                if _qf <= u:
                    _pt_f = pm.getPosTan(float(L * _qf))
                    if _pt_f:
                        _pos_f, _ = _pt_f
                        _mp_f = _m_cv.mapXY(float(_pos_f.x()), float(_pos_f.y()))
                        _pts_f.append((float(_mp_f.x() * _inv_sc), float(_mp_f.y() * _inv_sc)))
            if _pts_f:
                _QC_TIMED_FEATURES.append((float(_QC_CUR_T), int(_QC_CUR_IDX), float(al), "path", _pts_f))
    cv.drawPath(seg, _st((0, 0, 0), 0.52 * al, core_w + 6.0, 5))
    cv.drawPath(seg, _st(col, 0.58 * al, glow_w, 8))
    cv.drawPath(seg, _st((255, 255, 255), 0.98 * al, core_w))
    pt = pm.getPosTan(float(L * u))
    if pt and show_head:
        pos, tan = pt
        hx, hy = float(pos.x()), float(pos.y())
        cv.drawCircle(hx, hy, core_w * 3.4, PR.P(col, 0.82 * al, blur=8))
        cv.drawCircle(hx, hy, core_w * 1.5, PR.P((255, 255, 255), al))
        return (hx, hy, math.degrees(math.atan2(tan.y(), tan.x())))
    return None

def draw_progressive_callout(cv, tx, ty, lx, ly, txt, dt, col=(255, 255, 255), dot_col=(80, 235, 255), sz=58, bend=0.26, al=1.0):
    """`@GeoGlobeTales` Progressive Arrow + Standalone Bold Location Name (ZERO rectangular box!):
    1. `dt in [0.0, 0.38s]`: Target ring pulses at `(tx, ty)` while the curved white arrow progressively grows from `(tx, ty)` out to `(lx, ly)`.
    2. `dt >= 0.22s`: Once the arrow reaches ~60%, the large bold location name (`58 px`, thick black outline + drop shadow) pops in at `(lx, ly)`!"""
    if dt <= 0.0 or al <= 0.01:
        return
    u_dot = GS._spring(dt)
    if _QC_CUR_T is not None:
        _m_cv = cv.getTotalMatrix()
        _inv_sc = 1080.0 / max(1.0, float(cv.getBaseLayerSize().width()))
        _mp_t = _m_cv.mapXY(float(tx), float(ty))
        _QC_TIMED_FEATURES.append((float(_QC_CUR_T), int(_QC_CUR_IDX), float(al), "callout:" + str(txt), [(float(_mp_t.x() * _inv_sc), float(_mp_t.y() * _inv_sc))]))
    # 1. Glowing target dot + expanding pulse ring at map anchor (tx, ty)
    ph = (dt * 1.15) % 1.0
    cv.drawCircle(float(tx), float(ty), float((18 + 54 * ph) * u_dot), _st(dot_col, 0.75 * al * (1.0 - ph), 4.5))
    cv.drawCircle(float(tx), float(ty + 3), float(13 * u_dot), PR.P((0, 0, 0), 0.55 * al, blur=4))
    cv.drawCircle(float(tx), float(ty), float(13 * u_dot), PR.P((255, 255, 255), al))
    cv.drawCircle(float(tx), float(ty), float(9 * u_dot), PR.P(dot_col, al))

    # 2. Progressive curved arrow growing from target (tx, ty) toward label (lx, ly)
    u_arr = GS._ee(clamp((dt - 0.04) / 0.36))
    if u_arr > 0.02:
        dx, dy = lx - tx, ly - ty
        dist = math.hypot(dx, dy)
        if dist > 36:
            ux, uy = dx / dist, dy / dist
            nx, ny = -uy, ux
            sx, sy = tx + ux * 18.0, ty + uy * 18.0
            ex_full, ey_full = lx - ux * 32.0, ly - uy * 26.0
            mx, my = 0.5 * (sx + ex_full) + nx * dist * bend, 0.5 * (sy + ey_full) + ny * dist * bend
            full_pa = skia.Path()
            full_pa.moveTo(float(sx), float(sy))
            full_pa.quadTo(float(mx), float(my), float(ex_full), float(ey_full))
            pm = skia.PathMeasure(full_pa, False)
            L = pm.getLength()
            # Tapered Bezier stroke (2.8px at origin -> 6.8px at head) + filled triangular arrowhead (GGT_DEEP_BIBLE §F.1)
            n_st = 16
            for k_s in range(n_st):
                s0 = (k_s / n_st) * (L * u_arr)
                s1 = ((k_s + 1) / n_st) * (L * u_arr)
                w_k = 2.8 + 4.0 * ((k_s + 0.5) / n_st)
                sub = skia.Path()
                pm.getSegment(float(s0), float(s1), sub, True)
                cv.drawPath(sub, _st((0, 0, 0), 0.58 * al, w_k + 5.0, 4))
                cv.drawPath(sub, _st((255, 255, 255), 0.98 * al, w_k))
            pt = pm.getPosTan(float(L * u_arr))
            if pt:
                pos, tan = pt
                hx, hy = float(pos.x()), float(pos.y())
                ang = math.atan2(tan.y(), tan.x())
                ah = 24.0 * min(1.0, u_arr * 2.5)
                head = skia.Path()
                head.moveTo(hx, hy)
                head.lineTo(hx - ah * math.cos(ang - 0.46), hy - ah * math.sin(ang - 0.46))
                head.lineTo(hx - ah * math.cos(ang + 0.46), hy - ah * math.sin(ang + 0.46))
                head.close()
                cv.drawPath(head, PR.P((0, 0, 0), 0.55 * al, blur=4))
                cv.drawPath(head, PR.P((255, 255, 255), 0.98 * al))

    # 3. Bold standalone Location Name pops in at (lx, ly) after arrow reaches ~60% (dt >= 0.22s)
    if dt >= 0.22 and txt:
        u_txt = GS._spring(dt - 0.22)
        f = GS._font("Fredoka", 700, sz)
        cv.save()
        cv.translate(float(lx), float(ly))
        cv.scale(float(u_txt), float(u_txt))
        cv.rotate(-3.5)
        GS._cstr(cv, txt, 0, sz * 0.35, f, col, al=al, shadow=True, outline_col=(10, 14, 22), outline_w=12.0)
        cv.restore()


class ProgressivePerimeterFX(gt.Actor):
    """Traces a glowing gold/cyan perimeter progressively (`0% -> 100%` over `trace_dur` seconds) around a building/campus/state
    ring with a bright laser head, and smoothly fills the interior as the trace completes!"""
    z = 7
    qc_kind = "region"
    def __init__(s, t0, t1, rings, col=(255, 214, 40), fill_a=0.36, core=6.0, glow=22.0, trace_dur=0.65, fo=0.30, **kw):
        super().__init__(t0, t1, **kw)
        s.tag = kw.get("tag", "prog_perim")
        s.rings = rings
        s.col = col
        s.fill_a = fill_a
        s.core = core
        s.glow = glow
        s.trace_dur = trace_dur
        s.fo = fo

    def draw(s, cv, view, t):
        al = FX._env(t, s.t0, s.t1 + s.fo, 0.12, s.fo)
        if al <= 0.01 or t < s.t0:
            return
        u_tr = GS._ee(clamp((t - s.t0) / s.trace_dur))
        u_fill = clamp((t - s.t0 - s.trace_dur * 0.45) / (s.trace_dur * 0.65))
        for r in s.rings:
            pts = [gt.scr(view, *p) for p in r]
            pa = skia.Path()
            pa.moveTo(*pts[0])
            for q in pts[1:]:
                pa.lineTo(*q)
            pa.close()
            if u_fill > 0.01 and s.fill_a > 0:
                cv.drawPath(pa, PR.P(s.col, s.fill_a * u_fill * al))
            draw_progressive_path(cv, pa, u_tr, col=s.col, core_w=s.core, glow_w=s.glow, al=al, show_head=(u_tr < 0.98))


# ==============================================================================
# BATCH-2 MASTER GGT SKILLS (`GGT_MASTER_50VID_BIBLE.md`)
# ==============================================================================
def draw_sniper_reticle(cv, x, y, r=36.0, al=1.0, col=(255, 42, 42), rot_deg=0.0):
    """Skill M-Reticle (`9rPFqhphbRM @33.5s`, Tile 4 of `mystery_and_infra_bible.jpg`):
    Crisp geometric red sniper target reticle with 4 crosshair ticks, white rim, and soft red outer glow."""
    if al <= 0.01 or r <= 1.0:
        return
    cv.save()
    cv.translate(float(x), float(y))
    cv.rotate(float(rot_deg))
    cv.drawCircle(0, 0, float(r), _st(col, 0.45 * al, 14.0, 6))
    cv.drawCircle(0, 0, float(r), _st((255, 255, 255), 0.95 * al, 6.5))
    cv.drawCircle(0, 0, float(r), _st(col, 0.98 * al, 3.8))
    for ang in (0, 90, 180, 270):
        ra = math.radians(ang)
        c0, s0 = math.cos(ra), math.sin(ra)
        cv.drawLine(c0 * (r * 0.45), s0 * (r * 0.45), c0 * (r * 1.32), s0 * (r * 1.32), _st((255, 255, 255), 0.95 * al, 5.5))
        cv.drawLine(c0 * (r * 0.45), s0 * (r * 0.45), c0 * (r * 1.32), s0 * (r * 1.32), _st(col, 0.98 * al, 3.2))
    cv.drawCircle(0, 0, 5.5, PR.P((255, 255, 255), al))
    cv.drawCircle(0, 0, 3.8, PR.P(col, al))
    cv.restore()


def draw_stacked_glass_pills(cv, x_left, y_top, items, dt, al=1.0):
    """Skill M-Pills (`9Xvc6tkRSVc @42.0s`, Tile 5 of `multistate_and_routes_bible.jpg`):
    3 color-coded translucent glass pills (`height=62 px, radius=18 px, 78% alpha + 2.5 px white border`) stacked on the left margin!
    `items`: list of `(txt, bg_rgb)`."""
    if al <= 0.01:
        return
    f = GS._font("Fredoka", 700, 34)
    for idx, (txt, bg_col) in enumerate(items):
        u = GS._spring(dt - idx * 0.16)
        if u <= 0.02:
            continue
        tw = f.measureText(str(txt))
        pw = max(230.0, tw + 52.0)
        ph = 60.0
        cy = y_top + idx * 74.0
        cx = x_left + pw / 2.0
        cv.save()
        cv.translate(float(cx), float(cy))
        cv.scale(float(u), float(u))
        rc = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-pw / 2, -ph / 2, pw, ph), 18, 18)
        cv.drawRRect(rc, PR.P((0, 0, 0), 0.52 * al, blur=8))
        cv.drawRRect(rc, PR.P(bg_col, 0.82 * al))
        cv.drawRRect(rc, _st((255, 255, 255), 0.94 * al, 3.0))
        GS._cstr(cv, txt, 0, 11, f, (255, 255, 255), al, shadow=True, outline_w=0)
        cv.restore()


def draw_prohibition_row(cv, cx, cy, dt, al=1.0):
    """Skill M-Prohibition (`zM5dsxZucKM @18.0s`, Tile 8 of `mystery_and_infra_bible.jpg`):
    Horizontal row of 3 clean red prohibition slash-circle discs with white pictograms (`No Power ⚡`, `No Water 💧`, `No Phone ☎️`)
    popping in with a `0.25s` stagger!"""
    if al <= 0.01:
        return
    specs = [
        (-165.0, "bolt",  "No Power"),
        (   0.0, "drop",  "No Water"),
        ( 165.0, "phone", "No Phone"),
    ]
    f_lb = GS._font("Fredoka", 700, 28)
    for idx, (ox, kind, lbl) in enumerate(specs):
        u = GS._spring(dt - idx * 0.22)
        if u <= 0.02:
            continue
        px, py = cx + ox, cy
        r = 52.0 * u
        cv.save()
        cv.translate(float(px), float(py))
        cv.drawCircle(2, 5, r + 5, PR.P((0, 0, 0), 0.55 * al, blur=8))
        cv.drawCircle(0, 0, r + 4, PR.P((255, 255, 255), al))
        cv.drawCircle(0, 0, r, PR.P((20, 26, 38), 0.95 * al))
        # Crisp white/tinted interior pictogram
        if kind == "bolt":
            p = skia.Path()
            p.moveTo(6 * u, -26 * u); p.lineTo(-16 * u, 4 * u); p.lineTo(-2 * u, 4 * u)
            p.lineTo(-8 * u, 26 * u); p.lineTo(16 * u, -4 * u); p.lineTo(2 * u, -4 * u); p.close()
            cv.drawPath(p, PR.P((255, 220, 55), al))
        elif kind == "drop":
            p = skia.Path()
            p.moveTo(0, -26 * u)
            p.cubicTo(14 * u, -8 * u, 20 * u, 4 * u, 20 * u, 13 * u)
            p.cubicTo(20 * u, 24 * u, 11 * u, 28 * u, 0, 28 * u)
            p.cubicTo(-11 * u, 28 * u, -20 * u, 24 * u, -20 * u, 13 * u)
            p.cubicTo(-20 * u, 4 * u, -14 * u, -8 * u, 0, -26 * u); p.close()
            cv.drawPath(p, PR.P((80, 225, 255), al))
        else:
            # Classic telephone handset silhouette
            p = skia.Path()
            p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-14 * u, -22 * u, 28 * u, 44 * u), 6 * u, 6 * u))
            cv.drawPath(p, _st((255, 255, 255), al, 4.5 * u))
            cv.drawCircle(0, 15 * u, 3 * u, PR.P((255, 255, 255), al))
        # Red prohibition ring + 45-degree slash bar
        cv.drawCircle(0, 0, r - 3 * u, _st((235, 38, 42), al, 9.5 * u))
        d_sl = (r - 6 * u) * 0.707
        cv.drawLine(-d_sl, -d_sl, d_sl, d_sl, _st((235, 38, 42), al, 9.5 * u))
        cv.restore()
        GS._cstr(cv, lbl, px, py + r + 28 * u, f_lb, (255, 255, 255), al * u, outline_w=7.0)


def build_ggt_sfx(tl, segs, actors):
    """Generates `@GeoGlobeTales` high-density micro-SFX events (`~1.1-1.3 SFX/sec`, `-14 dB to -28 dB` under voice, `GGT_DEEP_BIBLE` §G.2):
    - Camera flights (`move` / `arc`): warm `whooshL` or `whoosh`
    - Progressive perimeter/route traces (`ProgressivePerimeterFX`, `FlightArcFX`): soft `sweep`
    - Labels, logos, cutouts & big numbers (`CountryLabel`, `BigNum`, hero actors): crisp `popb`, `click`, or `thud`."""
    ev = []
    for ta, tb, vb, kind in segs:
        t0 = gt.T(ta, tl)
        if kind != "drift" and t0 >= 0.05:
            ev.append((round(float(t0 + 0.08), 3), "whooshL" if (isinstance(kind, tuple) or (gt.T(tb, tl) - t0) > 1.3) else "whoosh", -6))
    for a in actors:
        cn = type(a).__name__
        t0 = float(getattr(a, "t0", 0.0))
        if t0 < 0.02 or t0 >= tl.total - 0.15:
            continue
        if cn in ("ProgressivePerimeterFX", "FlightArcFX", "StateFillFX"):
            ev.append((round(t0 + 0.04, 3), "sweep", -18))
        elif cn == "CountryLabel":
            ev.append((round(t0 + 0.02, 3), "popb", -15))
        elif cn == "BigNum":
            ev.append((round(t0 + 0.02, 3), "thud", -14))
        elif getattr(a, "key", False):
            ev.append((round(t0 + 0.06, 3), "popb", -14))
            ev.append((round(t0 + 0.28, 3), "click", -16))
            ev.append((round(t0 + 0.52, 3), "popb", -16))
    return ev


def draw_tactile_polaroid(cv, cx, cy, w, h, inside_fn, caption_txt="", tilt=-5.0, al=1.0, pin_col=(230, 38, 38)):
    """Tactile white-bordered Polaroid photo card pinned to the map with a 3D red pushpin & bottom caption."""
    if al <= 0.01:
        return
    cv.save()
    cv.translate(float(cx), float(cy))
    cv.rotate(float(tilt))
    pad = 14.0
    bot_pad = 52.0 if caption_txt else 20.0
    W_tot, H_tot = w + 2 * pad, h + pad + bot_pad
    rc = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-W_tot / 2, -H_tot / 2, W_tot, H_tot), 8, 8)
    cv.save(); cv.translate(5, 10); cv.drawRRect(rc, PR.P((0, 0, 0), 0.58 * al, blur=12)); cv.restore()
    cv.drawRRect(rc, PR.P((250, 248, 242), al))
    cv.drawRRect(rc, _st((215, 210, 198), al, 2.0))
    ph_rc = skia.Rect.MakeXYWH(-w / 2, -H_tot / 2 + pad, w, h)
    cv.save()
    cv.clipRect(ph_rc, doAntiAlias=True)
    cv.translate(0.0, float(-H_tot / 2 + pad + h / 2))
    if callable(inside_fn):
        inside_fn(cv)
    cv.restore()
    cv.drawRect(ph_rc, _st((40, 48, 60), 0.45 * al, 2.0))
    if caption_txt:
        GS._cstr(cv, caption_txt, 0, H_tot / 2 - 16, GS._font("Fredoka", 700, 28), (24, 28, 36), al, shadow=False, outline_w=0)
    CFX.draw_pushpin(cv, 0, -H_tot / 2 + 8, al=al, col=pin_col, scale=1.05)
    cv.restore()


def logo_card_sticker(fname, w=220, h=96, pad=14, rim_px=5, circle=False, bg_col=(255, 255, 255)):
    """Load an official Wikimedia logo/seal from `assets/archival/<fname>` and fit it (preserving aspect ratio!)
    inside a crisp white rounded-rectangle or circular badge with a bold white border & drop shadow."""
    key = ("logo_card_v1", fname, int(w), int(h), int(pad), int(rim_px), bool(circle), tuple(bg_col))
    if key in _ARCH_CACHE:
        return _ARCH_CACHE[key]
    p = f"/workspace/next6/eng_test/geo_template/assets/archival/{fname}"
    im = Image.open(p).convert("RGBA")
    # Fit inside (w - 2*pad, h - 2*pad) preserving aspect ratio
    avail_w = max(16, int(w - 2 * pad))
    avail_h = max(16, int(h - 2 * pad))
    sc = min(avail_w / max(1, im.width), avail_h / max(1, im.height))
    nw, nh = max(1, int(round(im.width * sc))), max(1, int(round(im.height * sc)))
    im_r = im.resize((nw, nh), Image.LANCZOS)
    canvas_im = Image.new("RGBA", (int(w), int(h)), (*bg_col, 255))
    ox = (int(w) - nw) // 2
    oy = (int(h) - nh) // 2
    canvas_im.paste(im_r, (ox, oy), im_r)
    arr = np.array(canvas_im, dtype=np.uint8)
    sk_raw = skia.Image.fromarray(arr, colorType=skia.kRGBA_8888_ColorType)

    pad_s = rim_px + 20
    W_tot, H_tot = int(w + 2 * pad_s), int(h + 2 * pad_s)
    surf = skia.Surface(W_tot, H_tot)
    cv = surf.getCanvas()
    cx, cy = W_tot / 2.0, H_tot / 2.0
    if circle:
        r = min(w, h) / 2.0
        cv.drawCircle(cx + 3, cy + 7, r + rim_px, PR.P((0, 0, 0), 0.62, blur=10))
        cv.drawCircle(cx, cy, r + rim_px, PR.P((255, 255, 255), 1.0))
        cv.save()
        pa = skia.Path(); pa.addCircle(cx, cy, r)
        cv.clipPath(pa, doAntiAlias=True)
        cv.drawImage(sk_raw, cx - w / 2.0, cy - h / 2.0)
        cv.restore()
        cv.drawCircle(cx, cy, r + rim_px * 0.5, _st((255, 255, 255), 0.98, rim_px))
    else:
        rc_out = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx - w / 2 - rim_px, cy - h / 2 - rim_px, w + 2 * rim_px, h + 2 * rim_px), 20, 20)
        rc_in = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx - w / 2, cy - h / 2, w, h), 15, 15)
        cv.save(); cv.translate(3, 7); cv.drawRRect(rc_out, PR.P((0, 0, 0), 0.62, blur=10)); cv.restore()
        cv.drawRRect(rc_out, PR.P((255, 255, 255), 1.0))
        cv.save()
        pa = skia.Path(); pa.addRRect(rc_in)
        cv.clipPath(pa, doAntiAlias=True)
        cv.drawImage(sk_raw, cx - w / 2.0, cy - h / 2.0)
        cv.restore()
        cv.drawRRect(rc_out, _st((220, 228, 240), 0.95, 2.5))
    _ARCH_CACHE[key] = surf.makeImageSnapshot()
    return _ARCH_CACHE[key]


_QC_BOXES = []
_QC_TIMED_BOXES = []
_QC_TIMED_FEATURES = []
_QC_TIMED_SPRITES = []
_QC_CUR_T = None
_QC_CUR_IDX = -1

def clean_ascii_label(txt):
    """Strips non-ASCII characters / emojis (like ✅, ❌) and replaces bullets with hyphens so Fredoka Bold NEVER renders a tofu box (□)."""
    s = str(txt).replace("•", "-").replace("·", "-").replace("—", "-").replace("–", "-")
    s = "".join(ch for ch in s if 32 <= ord(ch) <= 126 or ch == "°")
    return " ".join(s.split())

def draw_pill_label(cv, txt, cx, cy, fnt, text_col=(255, 255, 255), bg_col=(10, 18, 34), border_col=(255, 255, 255), al=1.0, pad_x=24.0, pad_y=12.0):
    """High-contrast dark-glass pill badge with a crisp colored border so bold >= 34-56 px labels over map features NEVER collide with lines, terrain, or subtitles!
    Automatically strips non-ASCII/emoji characters (zero tofu boxes!) and clamps y so the bottom edge never exceeds 1060 px (subtitle safe zone)."""
    if al <= 0.01 or not txt:
        return
    clean_txt = clean_ascii_label(txt)
    if not clean_txt:
        return
    tw = float(fnt.measureText(clean_txt))
    sz = float(fnt.getSize())
    pw = tw + 2.0 * pad_x
    ph = sz + 2.0 * pad_y
    _m_cv = cv.getTotalMatrix()
    _inv_sc = 1080.0 / max(1.0, float(cv.getBaseLayerSize().width()))
    _r_loc = skia.Rect.MakeXYWH(float(cx - pw / 2.0), float(cy - ph / 2.0), float(pw), float(ph))
    _r_scr = _m_cv.mapRect(_r_loc)
    _sx0, _sy0, _sx1, _sy1 = float(_r_scr.left() * _inv_sc), float(_r_scr.top() * _inv_sc), float(_r_scr.right() * _inv_sc), float(_r_scr.bottom() * _inv_sc)
    _QC_BOXES.append(("pill:" + clean_txt, _sx0, _sy0, _sx1, _sy1))
    if _QC_CUR_T is not None:
        _QC_TIMED_BOXES.append((float(_QC_CUR_T), int(_QC_CUR_IDX), float(al), "pill:" + clean_txt, _sx0, _sy0, _sx1, _sy1))
    cy_clamped = min(float(cy), 1060.0 - ph / 2.0) if float(cy) > 100.0 else float(cy)
    rc = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(float(cx - pw / 2.0), float(cy_clamped - ph / 2.0), float(pw), float(ph)), ph * 0.42, ph * 0.42)
    cv.drawRRect(rc, PR.P((0, 0, 0), 0.58 * al, blur=8))
    cv.drawRRect(rc, PR.P(bg_col, 0.92 * al))
    cv.drawRRect(rc, _st(border_col, 0.92 * al, 3.2))
    GS._cstr(cv, clean_txt, float(cx), float(cy_clamped + sz * 0.34), fnt, text_col, al=al, shadow=True, outline_w=6.0)


# ==============================================================================
# ON-MAP VEHICLE & ORBITAL PHENOMENON CHOREOGRAPHY (`naro-space-center` style)
# ==============================================================================
def draw_falcon_rocket(cv, x, y, ang_deg, t, scale=1.0, al=1.0):
    """Naro/Falcon-9 style drawn launch vehicle (white cylindrical fuselage, black interstage & grid-fin bands,
    swept landing fins, and flickering multi-layer exhaust plume) flying along an on-map trajectory."""
    if al <= 0.01 or scale <= 0.01:
        return
    cv.save()
    cv.translate(float(x), float(y))
    cv.rotate(float(ang_deg))
    cv.scale(float(scale), float(scale))
    Lr, Br = 104.0, 22.0
    fl = 0.85 + 0.16 * math.sin(t * 47.0) + 0.09 * math.sin(t * 83.0)
    pl = skia.Path()
    pl.moveTo(-Lr * 0.46, -Br * 0.44)
    pl.quadTo(-Lr * (0.48 + 0.95 * fl), 0.0, -Lr * 0.46, Br * 0.44)
    pl.close()
    cv.drawPath(pl, PR.P((255, 145, 35), 0.80 * al, blur=7))
    cv.drawPath(pl, PR.P((255, 238, 155), 0.95 * al, blur=2))
    cv.save()
    cv.translate(3, 6)
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-Lr / 2, -Br / 2, Lr, Br), 6, 6), PR.P((0, 0, 0), 0.45 * al, blur=5))
    cv.restore()
    for sgn in (-1, 1):
        fn = skia.Path()
        fn.moveTo(-Lr * 0.42, sgn * Br * 0.45)
        fn.lineTo(-Lr * 0.58, sgn * Br * 1.12)
        fn.lineTo(-Lr * 0.24, sgn * Br * 0.45)
        fn.close()
        cv.drawPath(fn, PR.P((38, 44, 56), al))
    body = skia.Path()
    body.moveTo(-Lr * 0.48, -Br / 2)
    body.lineTo(Lr * 0.30, -Br / 2)
    body.quadTo(Lr * 0.58, 0.0, Lr * 0.30, Br / 2)
    body.lineTo(-Lr * 0.48, Br / 2)
    body.close()
    g = skia.GradientShader.MakeLinear(
        [(0.0, -Br / 2), (0.0, Br / 2)],
        [skia.Color4f(1, 1, 1, al), skia.Color4f(0.84, 0.88, 0.94, al), skia.Color4f(0.55, 0.62, 0.72, al)],
        [0.0, 0.55, 1.0]
    )
    cv.drawPath(body, PR.P(shader=g, a=1.0))
    cv.drawPath(body, _st((45, 55, 70), 0.85 * al, 1.8))
    # Falcon 9 black interstage & payload fairing band
    cv.drawRect(skia.Rect.MakeXYWH(-Lr * 0.12, -Br / 2, Lr * 0.09, Br), PR.P((28, 34, 44), 0.92 * al))
    cv.drawRect(skia.Rect.MakeXYWH(Lr * 0.14, -Br / 2, Lr * 0.05, Br), PR.P((28, 34, 44), 0.92 * al))
    cv.restore()


_LIB_SPRITE_CACHE = {}

def _draw_sprite_img(cv, im, cx, cy, scale=1.0, rot_deg=0.0, al=1.0):
    if im is None or al <= 0.01 or scale <= 0.01:
        return
    if _QC_CUR_T is not None:
        _hw, _hh = 0.42 * im.width() * float(scale), 0.42 * im.height() * float(scale)
        _m_cv = cv.getTotalMatrix()
        _inv_sc = 1080.0 / max(1.0, float(cv.getBaseLayerSize().width()))
        _r_loc = skia.Rect.MakeXYWH(float(cx - _hw), float(cy - _hh), float(2.0 * _hw), float(2.0 * _hh))
        _r_scr = _m_cv.mapRect(_r_loc)
        _QC_TIMED_SPRITES.append((float(_QC_CUR_T), int(_QC_CUR_IDX), float(al), "sprite", float(_r_scr.left() * _inv_sc), float(_r_scr.top() * _inv_sc), float(_r_scr.right() * _inv_sc), float(_r_scr.bottom() * _inv_sc)))
    cv.save()
    cv.translate(float(cx), float(cy))
    if abs(rot_deg) > 0.01:
        cv.rotate(float(rot_deg))
    cv.scale(float(scale), float(scale))
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(float(max(0.0, min(1.0, al))))
    samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    cv.drawImage(im, float(-im.width() / 2), float(-im.height() / 2), samp, p)
    cv.restore()


def _lib_sticker(rel_path, target_px=96, rim_px=4):
    """Loads a shaded 3D PNG icon from `assets/<rel_path>`, resizes cleanly with Lanczos, and adds a crisp white die-cut rim + drop shadow."""
    key = (rel_path, int(target_px), int(rim_px))
    if key in _LIB_SPRITE_CACHE:
        return _LIB_SPRITE_CACHE[key]
    p = f"/workspace/next6/eng_test/geo_template/assets/{rel_path}"
    pil = Image.open(p).convert("RGBA")
    sc = float(target_px) / max(1, max(pil.size))
    nw, nh = max(1, int(round(pil.width * sc))), max(1, int(round(pil.height * sc)))
    arr2 = np.asarray(pil.resize((nw * 2, nh * 2), Image.LANCZOS), dtype=np.uint8)
    im2 = skia.Image.fromarray(arr2, colorType=skia.kRGBA_8888_ColorType)
    st = SA._diecut_sticker(im2, nw, nh, rim_px=rim_px, shadow_blur=5.0)
    _LIB_SPRITE_CACHE[key] = st
    return st


def draw_starlink_sat(cv, x, y, ang_deg, t, idx=0, scale=1.0, al=1.0, col_panel=(45, 135, 250), col_bus=(255, 215, 75), glint=True):
    """Renders the real 3D shaded `icon_lib/fluent/tech/satellite.png` sprite with an orbital glow halo (ZERO procedural rectangles!)."""
    if al <= 0.01 or scale <= 0.01:
        return
    if glint:
        gl = 0.55 + 0.45 * math.sin(t * 5.0 + idx * 1.3)
        cv.drawCircle(float(x), float(y), float((22.0 + 10.0 * gl) * scale), PR.P(col_panel, 0.35 * gl * al, blur=8))
    im = _lib_sticker("icon_lib/fluent/tech/satellite.png", target_px=76, rim_px=4)
    _draw_sprite_img(cv, im, float(x), float(y), scale=0.82 * float(scale), rot_deg=float(ang_deg) * 0.15, al=al)


def draw_airliner_topdown(cv, x, y, ang_deg, scale=1.0, al=1.0, col_body=(255, 255, 255), col_wing=(75, 225, 255), contrail_len=78.0):
    """Renders dual contrails + the shaded 3D `icon_lib/fluent/transport/airplane.png` sprite."""
    if al <= 0.01 or scale <= 0.01:
        return
    if contrail_len > 5.0:
        cv.save()
        cv.translate(float(x), float(y))
        cv.rotate(float(ang_deg))
        cv.scale(float(scale), float(scale))
        for sy in (-10.0, 10.0):
            g_ct = skia.GradientShader.MakeLinear(
                [(-16.0, sy), (-16.0 - contrail_len, sy)],
                [skia.Color4f(0.85, 0.96, 1.0, 0.78 * al), skia.Color4f(0.85, 0.96, 1.0, 0.0)]
            )
            cv.drawLine(-16.0, sy, -16.0 - contrail_len, sy, PR.P(shader=g_ct, a=1.0, stroke=4.2))
        cv.restore()
    im = _lib_sticker("icon_lib/fluent/transport/airplane.png", target_px=78, rim_px=4)
    # Fluent airplane points toward top-right (~-45 deg), so rotate by ang_deg + 45
    _draw_sprite_img(cv, im, float(x), float(y), scale=0.85 * float(scale), rot_deg=float(ang_deg) + 45.0, al=al)


def draw_cargo_ship_topdown(cv, x, y, ang_deg, t, scale=1.0, al=1.0, wake=True):
    """Renders Kelvin V-wake + the shaded 3D `icons_hf/ship.png` container/cargo ship sprite."""
    if al <= 0.01 or scale <= 0.01:
        return
    if wake:
        cv.save()
        cv.translate(float(x), float(y))
        cv.rotate(float(ang_deg))
        cv.scale(float(scale), float(scale))
        L, B = 76.0, 24.0
        for sg in (-1, 1):
            w_pa = skia.Path()
            w_pa.moveTo(-L * 0.35, 0.0)
            w_pa.lineTo(-L * 1.25, sg * B * 1.35)
            cv.drawPath(w_pa, _st((255, 255, 255), 0.58 * al, 4.5, 2))
        for k in range(1, 5):
            cv.drawCircle(-L * (0.35 + 0.22 * k), 0.0, B * (0.32 + 0.16 * k), PR.P((255, 255, 255), 0.28 * al * (1.0 - k / 5.5), blur=4))
        cv.restore()
    im = _lib_sticker("icons_hf/ship.png", target_px=105, rim_px=5)
    _draw_sprite_img(cv, im, float(x), float(y), scale=0.90 * float(scale), rot_deg=0.0, al=al)


def draw_red_x_stamp(cv, x, y, r=42.0, al=1.0):
    """`naro-space-center` `BlockedRoute`-style bold white-rimmed crimson X stamp."""
    if al <= 0.01 or r <= 1.0:
        return
    if _QC_CUR_T is not None:
        _m_cv = cv.getTotalMatrix()
        _inv_sc = 1080.0 / max(1.0, float(cv.getBaseLayerSize().width()))
        _mp_x = _m_cv.mapXY(float(x), float(y))
        _QC_TIMED_FEATURES.append((float(_QC_CUR_T), int(_QC_CUR_IDX), float(al), "red_x", [(float(_mp_x.x() * _inv_sc), float(_mp_x.y() * _inv_sc))]))
    for c_, wd in (((0, 0, 0), 22.0), ((255, 255, 255), 18.0), ((235, 38, 38), 11.0)):
        q = _st(c_, (0.55 if c_ == (0, 0, 0) else 1.0) * al, wd, 4 if c_ == (0, 0, 0) else 0)
        cv.drawLine(float(x - r), float(y - r), float(x + r), float(y + r), q)
        cv.drawLine(float(x - r), float(y + r), float(x + r), float(y - r), q)


def draw_anchor_hook(cv, x, y, ang_deg=0.0, scale=1.0, al=1.0):
    """Renders the shaded 3D `icon_lib/fluent/water/anchor.png` sprite with a glowing red seabed fault ring."""
    if al <= 0.01 or scale <= 0.01:
        return
    cv.drawCircle(float(x), float(y), float(30.0 * scale), PR.P((255, 55, 42), 0.42 * al, blur=8))
    im = _lib_sticker("icon_lib/fluent/water/anchor.png", target_px=72, rim_px=4)
    _draw_sprite_img(cv, im, float(x), float(y), scale=0.85 * float(scale), rot_deg=-15.0, al=al)


def draw_stage_booster(cv, x, y, rot_deg, al=1.0):
    """Naro-style tumbling spent 1st-stage cylindrical booster."""
    if al <= 0.01:
        return
    cv.save()
    cv.translate(float(x), float(y))
    cv.rotate(float(rot_deg))
    rc = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-20, -7.5, 40, 15), 3.5, 3.5)
    cv.drawRRect(rc, PR.P((0, 0, 0), 0.48 * al, blur=4))
    g_st = skia.GradientShader.MakeLinear([(0, -7.5), (0, 7.5)], [skia.Color4f(0.96, 0.97, 1.0, al), skia.Color4f(0.55, 0.60, 0.68, al)])
    cv.drawRRect(rc, PR.P(shader=g_st, a=1.0))
    cv.drawRRect(rc, _st((40, 48, 60), 0.85 * al, 1.5))
    cv.drawRect(skia.Rect.MakeXYWH(10, -7.5, 6, 15), PR.P((28, 34, 44), 0.92 * al))
    cv.restore()
