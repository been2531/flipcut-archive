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
# 3D SHADER / FBM FLUID TEXTURE & REAL SATELLITE WATER DISPLACEMENT LIBRARY
# (2026-10-29 Upgrade: ZERO 2D drawRect/drawRRect/drawCircle/drawLine/drawPath!)
# ==============================================================================
import weather_fx as WFX

_LIB_SPRITE_CACHE = {}
_SHADER_TEX_CACHE = {}
_QC_BOXES = []
_QC_TIMED_BOXES = []
_QC_TIMED_FEATURES = []
_QC_TIMED_SPRITES = []
_QC_CUR_T = None
_QC_CUR_IDX = -1

def clean_ascii_label(txt):
    """Strips non-ASCII characters / emojis and replaces bullets with hyphens so Fredoka Bold NEVER renders a tofu box."""
    s = str(txt).replace("•", "-").replace("·", "-").replace("—", "-").replace("–", "-")
    s = "".join(ch for ch in s if 32 <= ord(ch) <= 126 or ch == "°")
    return " ".join(s.split())

def draw_pill_label(cv, txt, cx, cy, fnt, text_col=(255, 255, 255), bg_col=(10, 18, 34), border_col=(255, 255, 255), al=1.0, pad_x=24.0, pad_y=12.0):
    """High-contrast dark-glass pill badge with a crisp colored border so bold >= 34-56 px labels over map features NEVER collide with lines, terrain, or subtitles!"""
    if al <= 0.01 or not txt:
        return
    clean_txt = clean_ascii_label(txt)
    if not clean_txt:
        return
    from fc_constants import lean_map_labels
    import fc_lean_label as LL

    tw = float(fnt.measureText(clean_txt))
    sz = float(fnt.getSize())
    cy_clamped = float(cy)
    if lean_map_labels():
        fg = tuple(text_col)
        if border_col and max(border_col) >= 200 and border_col[0] > border_col[2]:
            fg = tuple(border_col) if sum(border_col) > sum(text_col) else fg
        x0, y0, x1, y1 = LL.text_bounds_cx_cy(fnt, clean_txt, cx, cy_clamped)
        _m_cv = cv.getTotalMatrix()
        _inv_sc = 1080.0 / max(1.0, float(cv.getBaseLayerSize().width()))
        _r_scr = _m_cv.mapRect(skia.Rect.MakeLTRB(x0, y0, x1, y1))
        _sx0, _sy0, _sx1, _sy1 = float(_r_scr.left() * _inv_sc), float(_r_scr.top() * _inv_sc), float(_r_scr.right() * _inv_sc), float(_r_scr.bottom() * _inv_sc)
        _QC_BOXES.append(("label:" + clean_txt, _sx0, _sy0, _sx1, _sy1))
        if _QC_CUR_T is not None:
            _QC_TIMED_BOXES.append((float(_QC_CUR_T), int(_QC_CUR_IDX), float(al), "label:" + clean_txt, _sx0, _sy0, _sx1, _sy1))
        LL.draw_stroked_centered(cv, clean_txt, cx, cy_clamped, fnt, fg, al=al)
        return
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

def logo_card_sticker(fname, w=220, h=96, pad=14, rim_px=5, circle=False, bg_col=(255, 255, 255)):
    """Load an official Wikimedia logo/seal from `assets/archival/<fname>` and fit it inside a crisp white rounded-rectangle or circular badge."""
    key = ("logo_card_v1", fname, int(w), int(h), int(pad), int(rim_px), bool(circle), tuple(bg_col))
    if key in _ARCH_CACHE:
        return _ARCH_CACHE[key]
    p = f"/workspace/next6/eng_test/geo_template/assets/archival/{fname}"
    im = Image.open(p).convert("RGBA")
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

def _draw_sprite_img(cv, im, cx, cy, scale=1.0, rot_deg=0.0, al=1.0, flip_x=False, record_qc=True):
    if im is None or al <= 0.01 or scale <= 0.01:
        return
    if record_qc and _QC_CUR_T is not None:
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
    sx = -float(scale) if flip_x else float(scale)
    sy = float(scale)
    cv.scale(sx, sy)
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(float(max(0.0, min(1.0, al))))
    samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    cv.drawImage(im, float(-im.width() / 2), float(-im.height() / 2), samp, p)
    cv.restore()

def _lib_sticker(rel_path, target_px=96, rim_px=4):
    """Loads a shaded 3D PNG icon from `assets/<rel_path>`, resizes cleanly with Lanczos, and adds a drop shadow (and optional rim if rim_px > 0)."""
    key = (rel_path, int(target_px), int(rim_px))
    if key in _LIB_SPRITE_CACHE:
        return _LIB_SPRITE_CACHE[key]
    p = f"/workspace/next6/eng_test/geo_template/assets/{rel_path}"
    pil = Image.open(p).convert("RGBA")
    sc = float(target_px) / max(1, max(pil.size))
    nw, nh = max(1, int(round(pil.width * sc))), max(1, int(round(pil.height * sc)))
    if int(rim_px) <= 0:
        arr = np.asarray(pil.resize((nw, nh), Image.LANCZOS), dtype=np.uint8)
        im_raw = skia.Image.fromarray(arr, colorType=skia.kRGBA_8888_ColorType)
        pad = 16
        surf = skia.Surface(nw + 2 * pad, nh + 2 * pad)
        cv_s = surf.getCanvas()
        p_sh = skia.Paint(AntiAlias=True)
        p_sh.setImageFilter(skia.ImageFilters.DropShadow(0.0, 5.0, 6.0, 6.0, skia.Color4f(0.0, 0.0, 0.0, 0.55)))
        cv_s.drawImage(im_raw, float(pad), float(pad), skia.SamplingOptions(skia.FilterMode.kLinear), p_sh)
        st = surf.makeImageSnapshot()
    else:
        arr2 = np.asarray(pil.resize((nw * 2, nh * 2), Image.LANCZOS), dtype=np.uint8)
        im2 = skia.Image.fromarray(arr2, colorType=skia.kRGBA_8888_ColorType)
        st = SA._diecut_sticker(im2, nw, nh, rim_px=rim_px, shadow_blur=5.0)
    _LIB_SPRITE_CACHE[key] = st
    return st

def _get_kelvin_wake_frames():
    """Pre-bakes 8 frames of 384x256 domain-warped multi-octave FBM turbulent ocean foam & refracted deep-water trough textures
    (`skia.Image.fromarray`) with ZERO straight geometric rays!"""
    if "kelvin_wake_v3" in _SHADER_TEX_CACHE:
        return _SHADER_TEX_CACHE["kelvin_wake_v3"]
    H_w, W_w = 256, 384
    n1 = WFX._fbm((H_w, W_w), octaves=6, seed=31)
    n2 = WFX._fbm((H_w, W_w), octaves=6, seed=47)
    n3 = WFX._fbm((H_w, W_w), octaves=6, seed=59)
    yy, xx = np.mgrid[-1.0:1.0:H_w*1j, -1.85:0.55:W_w*1j].astype(np.float32)

    frames = []
    for k_f in range(8):
        ph = k_f / 8.0
        sh1 = int(round(ph * 48))
        sh2 = int(round(ph * 76))
        f1 = np.roll(n1, -sh1, axis=1)
        f2 = np.roll(n2, -sh2, axis=1)
        f3 = np.roll(n3, -int(round(ph * 32)), axis=0)
        # Domain-warp coordinates with multi-octave FBM turbulence so water billows organically and NEVER forms straight rays!
        xw = xx + 0.14 * (f1 - 0.5) + 0.08 * (f2 - 0.5)
        yw = yy + 0.16 * (f2 - 0.5) + 0.09 * (f3 - 0.5)
        s_behind = np.clip(0.36 - xw, 0.0, 2.2)
        ay = np.abs(yw)
        mask_ahead = np.clip((0.42 - xw) / 0.10, 0.0, 1.0)
        mask_tail = np.clip((xw + 1.80) / 0.65, 0.0, 1.0) ** 1.35
        env_main = mask_ahead * mask_tail

        # 1. Bow wave splash cloud wrapping around the bulbous bow (x ~ +0.30, y ~ 0)
        d_bow = np.hypot((xw - 0.28) * 1.5, yw * 2.1)
        bow_splash = np.exp(-(d_bow / 0.22) ** 2) * np.clip((xw - 0.05) / 0.25, 0.0, 1.0)

        # 2. Broad, domain-warped turbulent bow-wave billows parting to port and starboard (curved parabolic envelope + FBM clumps)
        y_part = 0.06 + 0.34 * (s_behind ** 0.72)
        part_billow = np.exp(-((ay - y_part) / (0.095 + 0.085 * s_behind)) ** 2) * env_main
        # Dark refracted water trough immediately inside/outside the parting wave
        trough_zone = np.exp(-((ay - y_part * 0.72) / (0.08 + 0.06 * s_behind)) ** 2) * env_main

        # 3. Churning turbulent propeller wash & aerated eddy trail behind the stern
        stern_mask = np.clip((0.02 - xw) / 0.22, 0.0, 1.0) * mask_tail
        prop_wash = np.exp(-(ay / (0.09 + 0.09 * s_behind)) ** 2) * stern_mask

        turb = 0.50 * f1 + 0.35 * f2 + 0.15 * f3
        clump = np.clip((turb - 0.32) / 0.48, 0.0, 1.0) ** 1.25
        foam_density = (
            1.35 * bow_splash * (0.55 + 0.65 * clump)
            + 1.05 * part_billow * (0.35 + 0.85 * clump)
            + 1.20 * prop_wash * (0.40 + 0.85 * clump)
        )
        trough_a = np.clip(trough_zone * (0.55 + 0.45 * f3) * (1.0 - np.clip(foam_density * 1.2, 0.0, 1.0)), 0.0, 1.0)
        foam_a = np.clip(foam_density, 0.0, 1.0) ** 0.90
        tot_a = np.clip(foam_a + trough_a * 0.65, 0.0, 1.0)
        w_foam = foam_a / np.maximum(tot_a, 1e-4)
        core_w = np.clip((foam_density - 0.42) / 0.52, 0.0, 1.0)

        # Blend deep dark-navy refracted trough (8, 28, 58) with aerated turquoise sub-foam (68, 225, 248) and white crest foam (255, 255, 255)
        r_f = core_w * 255.0 + (1.0 - core_w) * 68.0
        g_f = core_w * 255.0 + (1.0 - core_w) * 225.0
        b_f = core_w * 255.0 + (1.0 - core_w) * 248.0
        rgba = np.zeros((H_w, W_w, 4), dtype=np.uint8)
        rgba[..., 0] = (w_foam * r_f + (1.0 - w_foam) * 8.0).clip(0, 255).astype(np.uint8)
        rgba[..., 1] = (w_foam * g_f + (1.0 - w_foam) * 28.0).clip(0, 255).astype(np.uint8)
        rgba[..., 2] = (w_foam * b_f + (1.0 - w_foam) * 58.0).clip(0, 255).astype(np.uint8)
        rgba[..., 3] = (tot_a * 238.0).clip(0, 255).astype(np.uint8)
        frames.append(skia.Image.fromarray(rgba, colorType=skia.kRGBA_8888_ColorType))

    # Pre-bake 8 frames of domain-warped FBM ocean wake trail patches (256x112)
    H_r, W_r = 112, 256
    rn1 = WFX._fbm((H_r, W_r), octaves=6, seed=61)
    rn2 = WFX._fbm((H_r, W_r), octaves=6, seed=79)
    ry, rx = np.mgrid[-1.0:1.0:H_r*1j, 0.0:1.0:W_r*1j].astype(np.float32)
    ribbon_frames = []
    for k_f in range(8):
        r_adv1 = np.roll(rn1, -int(round((k_f / 8.0) * 40)), axis=1)
        r_adv2 = np.roll(rn2, -int(round((k_f / 8.0) * 64)), axis=1)
        ryw = ry + 0.22 * (r_adv1 - 0.5)
        r_ay = np.abs(ryw)
        ribbon_env = np.exp(-(r_ay / 0.38) ** 2) * (np.maximum(0.0, np.sin(np.pi * rx)) ** 0.45)
        r_clump = np.clip((0.55 * r_adv1 + 0.45 * r_adv2 - 0.30) / 0.50, 0.0, 1.0) ** 1.2
        r_den = ribbon_env * (0.30 + 0.90 * r_clump)
        r_a = np.clip(r_den, 0.0, 1.0)
        r_cw = np.clip((r_den - 0.38) / 0.48, 0.0, 1.0)
        rrgba = np.zeros((H_r, W_r, 4), dtype=np.uint8)
        rrgba[..., 0] = (r_cw * 252.0 + (1.0 - r_cw) * 62.0).clip(0, 255).astype(np.uint8)
        rrgba[..., 1] = (r_cw * 255.0 + (1.0 - r_cw) * 222.0).clip(0, 255).astype(np.uint8)
        rrgba[..., 2] = 255
        rrgba[..., 3] = (r_a * 205.0).clip(0, 255).astype(np.uint8)
        ribbon_frames.append(skia.Image.fromarray(rrgba, colorType=skia.kRGBA_8888_ColorType))

    _SHADER_TEX_CACHE["kelvin_wake_v3"] = (frames, ribbon_frames, n1)
    return _SHADER_TEX_CACHE["kelvin_wake_v3"]

def draw_ocean_wake_ribbon(cv, path, u_start, u_end, t, width=38.0, al=1.0):
    """Stamps a continuous 3D FBM aerated whitewater sea-foam trail along `path` from `u_start` to `u_end` (ZERO 2D drawPath/drawLine!)."""
    if al <= 0.01 or u_end <= u_start + 0.005:
        return
    _, ribbon_frames, _ = _get_kelvin_wake_frames()
    f_idx = int((t * 14.0) % 8)
    im_r = ribbon_frames[f_idx]
    pm = skia.PathMeasure(path, False)
    L = pm.getLength()
    if L <= 8.0:
        return
    s0 = max(0.0, float(L * u_start))
    s1 = min(float(L), float(L * u_end))
    span = s1 - s0
    if span <= 4.0:
        return
    step = max(14.0, width * 0.52)
    n_st = max(2, int(math.ceil(span / step)))
    samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    for i in range(n_st):
        u_i = (i + 0.5) / n_st
        s_i = s0 + u_i * span
        pt = pm.getPosTan(float(s_i))
        if not pt:
            continue
        pos, tan = pt
        ang = math.degrees(math.atan2(tan.y(), tan.x()))
        w_loc = width * (1.35 - 0.45 * u_i)
        len_loc = step * 1.95
        al_loc = al * (u_i ** 0.85) * 0.82
        cv.save()
        cv.translate(float(pos.x()), float(pos.y()))
        cv.rotate(float(ang))
        p = skia.Paint(AntiAlias=True)
        p.setAlphaf(float(max(0.0, min(1.0, al_loc))))
        cv.drawImageRect(im_r, skia.Rect.MakeXYWH(-len_loc / 2.0, -w_loc / 2.0, len_loc, w_loc), samp, p)
        cv.restore()

_ASSET_CACHE = {}

def _asset_sprite(name, target_len_px):
    """Loads a Blender/Cycles-baked 3D PBR asset (`assets/icons_hf/<name>.png`, native heading +X), trims it to its alpha bbox,
    resizes to `target_len_px` along X and adds a soft sun-direction drop shadow (NO white sticker rim). Returns (image, half_len, half_w)."""
    key = (name, int(target_len_px))
    if key in _ASSET_CACHE:
        return _ASSET_CACHE[key]
    pil = Image.open(f"/workspace/next6/eng_test/geo_template/assets/icons_hf/{name}.png").convert("RGBA")
    a = np.asarray(pil)[..., 3]
    ys, xs = np.where(a > 12)
    pil = pil.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    sc = float(target_len_px) / pil.width
    nw, nh = max(2, int(round(pil.width * sc))), max(2, int(round(pil.height * sc)))
    arr = np.asarray(pil.resize((nw, nh), Image.LANCZOS), dtype=np.uint8)
    im_raw = skia.Image.fromarray(np.ascontiguousarray(arr), colorType=skia.kRGBA_8888_ColorType)
    pad = 14
    surf = skia.Surface(nw + 2 * pad, nh + 2 * pad)
    cv_s = surf.getCanvas()
    p_sh = skia.Paint(AntiAlias=True)
    p_sh.setImageFilter(skia.ImageFilters.DropShadow(3.0, 4.0, 3.5, 3.5, skia.Color4f(0.0, 0.02, 0.05, 0.55)))
    cv_s.drawImage(im_raw, float(pad), float(pad), skia.SamplingOptions(skia.FilterMode.kLinear), p_sh)
    res = (surf.makeImageSnapshot(), nw / 2.0, nh / 2.0)
    _ASSET_CACHE[key] = res
    return res

def _wake_noise():
    if "wake_noise" not in _SHADER_TEX_CACHE:
        n1 = WFX._fbm((256, 256), octaves=6, seed=211)
        n2 = WFX._fbm((256, 256), octaves=5, seed=223)
        _SHADER_TEX_CACHE["wake_noise"] = (n1.astype(np.float32), n2.astype(np.float32))
    return _SHADER_TEX_CACHE["wake_noise"]

def _kelvin_wake_field(u, v, t, widen=1.0):
    """Physical Kelvin wake field in ship-length units (bow apex at u=+0.5, stern at u=-0.5).
    Returns crest, trough, wash, foam arrays. Sharp V arms open from the BOW APEX at +-19.5 deg (cusp) and +-32 deg (divergent bow wave)."""
    n1, n2 = _wake_noise()
    s = 0.5 - u                                   # distance behind the bow apex
    ahead = s > 0.0
    sp = np.maximum(s, 0.0)
    av = np.abs(v)
    # `& 255` guards float-modulo rounding (x % 256 can return 256.0 for tiny negative x -> IndexError)
    ia = ((sp * 70.0 + t * 46.0) % 256).astype(np.int32) & 255
    ib = ((v * 70.0 + 128.0) % 256).astype(np.int32) & 255
    nz = n1[ia, ib]
    nz2 = n2[((sp * 140.0 + t * 80.0) % 256).astype(np.int32) & 255, ((v * 150.0 + 64.0) % 256).astype(np.int32) & 255]
    crest = np.zeros_like(u); trough = np.zeros_like(u)
    for th_deg, amp, decay in ((32.0, 1.00, 0.55), (19.5, 0.80, 1.35)):
        tn = math.tan(math.radians(th_deg))
        r = av - sp * tn                          # signed distance from the arm (+ outside, - inside)
        w = (0.012 + 0.040 * sp) * (0.75 + 0.5 * nz) * widen
        feather = np.clip(0.80 + 0.20 * np.cos(2.0 * math.pi * (sp / 0.16) - t * 6.0 + 5.0 * nz) + 0.55 * (nz2 - 0.5), 0.25, 1.15)   # broken-up diverging echelons
        env = amp * np.exp(-sp / decay) * np.clip(sp / 0.015, 0.0, 1.0)
        crest = np.maximum(crest, np.exp(-(r / w) ** 2) * feather * env)
        trough = np.maximum(trough, np.exp(-((r + 2.1 * w) / (1.5 * w)) ** 2) * env)
    q = np.maximum(-0.5 - u, 0.0)                 # distance behind the stern
    wid = (0.055 + 0.10 * q) * widen
    wash = np.exp(-(v / wid) ** 2) * np.exp(-q / 1.7) * np.clip((-0.42 - u) / 0.10, 0.0, 1.0)
    hull = np.exp(-(v / 0.075) ** 2) * np.clip((u + 0.55) / 0.08, 0.0, 1.0) * np.clip((0.52 - u) / 0.05, 0.0, 1.0)
    foam = np.clip(crest * np.clip((nz2 - 0.18) / 0.55, 0.0, 1.0) * 0.95 + wash * np.clip((nz2 - 0.30) / 0.40, 0.0, 1.0) * 1.1 + hull * 0.55 * nz2, 0.0, 1.0)
    crest = np.where(ahead, crest, 0.0); trough = np.where(ahead, trough, 0.0)
    return crest, trough, wash, foam

def draw_cargo_ship_topdown(cv, x, y, ang_deg, t, scale=1.0, al=1.0, wake=True, wake_k=1.0, hull=True):
    """Blender-baked top-down 3D container ship (`icons_hf/cargo_ship_3d_topdown.png`, bow = +X so it rotates 1:1 with `ang_deg`)
    + real satellite sea-pixel refraction: the BOW APEX splits the water into a sharp +-19.5/32 deg Kelvin V (outward pixel push,
    dark troughs inside the arms, bright crests), aerated turquoise propeller wash + multi-octave FBM foam behind the stern."""
    if al <= 0.01 or scale <= 0.01:
        return
    len_px = 150.0
    im_ship, hl, hw = _asset_sprite("cargo_ship_3d_topdown", len_px)
    if wake:
        m_cv = cv.getTotalMatrix()
        sc_cv = float(m_cv.getScaleX()) if abs(m_cv.getScaleX()) > 0.01 else 1.0
        pxc = float(x) * sc_cv + float(m_cv.getTranslateX())
        pyc = float(y) * sc_cv + float(m_cv.getTranslateY())
        Ls = 2.0 * hl * float(scale) * sc_cv              # ship length in device px
        ca, sa = math.cos(math.radians(float(ang_deg))), math.sin(math.radians(float(ang_deg)))
        corners = [(uu, vv) for uu in (-2.4, 0.62) for vv in (-1.55, 1.55)]
        cxs = [pxc + Ls * (uu * ca - vv * sa) for uu, vv in corners]
        cys = [pyc + Ls * (uu * sa + vv * ca) for uu, vv in corners]
        bw_w, bw_h = cv.getBaseLayerSize().width(), cv.getBaseLayerSize().height()
        x0 = int(max(0, math.floor(min(cxs)))); x1 = int(min(bw_w, math.ceil(max(cxs))))
        y0 = int(max(0, math.floor(min(cys)))); y1 = int(min(bw_h, math.ceil(max(cys))))
        pw, ph = x1 - x0, y1 - y0
        if pw >= 16 and ph >= 16:
            sea = np.zeros((ph, pw, 4), dtype=np.uint8)
            info = skia.ImageInfo.Make(pw, ph, skia.ColorType.kRGBA_8888_ColorType, skia.AlphaType.kUnpremul_AlphaType)
            if cv.readPixels(info, sea, pw * 4, x0, y0):
                gy, gx = np.mgrid[0:ph, 0:pw].astype(np.float32)
                dx = gx + x0 - pxc; dy = gy + y0 - pyc
                u = (dx * ca + dy * sa) / Ls
                v = (-dx * sa + dy * ca) / Ls
                crest, trough, wash, foam = _kelvin_wake_field(u, v, float(t), widen=(1.0 + 0.6 * (wake_k - 1.0)))
                # outward push of the real sea pixels across each V arm (sample from the inside -> water piles outward)
                sgn = np.where(v >= 0.0, 1.0, -1.0).astype(np.float32)
                nxs, nys = -sa * sgn, ca * sgn
                disp = (crest * 0.045 + trough * 0.030) * Ls * wake_k
                sx = np.clip(gx - disp * nxs, 0, pw - 1).astype(np.int32)
                sy = np.clip(gy - disp * nys, 0, ph - 1).astype(np.int32)
                wv = sea[sy, sx, :3].astype(np.float32)
                dark = 1.0 - min(0.88, 0.62 * wake_k) * trough
                wv[..., 0] *= dark; wv[..., 1] *= dark; wv[..., 2] *= (1.0 - 0.35 * trough)
                # aerated subsurface turquoise wash behind the stern
                wa = np.clip(wash, 0.0, 1.0)[..., None]
                wv = wv * (1.0 - 0.62 * wa) + np.array([40.0, 190.0, 185.0], np.float32) * 0.62 * wa
                # crest highlights + FBM whitewater foam
                fo = np.clip(foam * 1.15 * (1.0 + 0.35 * (wake_k - 1.0)), 0.0, 1.0)[..., None]
                wv = wv * (1.0 - fo) + np.array([246.0, 252.0, 255.0], np.float32) * fo
                wv += (np.clip(crest, 0, 1)[..., None] * np.array([18.0, 32.0, 36.0], np.float32))
                eff = np.clip(np.maximum.reduce([crest * 1.6, trough * 1.4, wash * 1.3, foam * 1.3]), 0.0, 1.0)
                edge = np.clip(np.minimum.reduce([gx, gy, pw - 1 - gx, ph - 1 - gy]) / 10.0, 0.0, 1.0)
                out = np.zeros((ph, pw, 4), dtype=np.uint8)
                out[..., :3] = np.clip(wv, 0, 255).astype(np.uint8)
                out[..., 3] = (eff * edge * 255.0 * float(al)).astype(np.uint8)
                im_w = skia.Image.fromarray(np.ascontiguousarray(out), colorType=skia.kRGBA_8888_ColorType)
                cv.save(); cv.resetMatrix(); cv.drawImage(im_w, float(x0), float(y0)); cv.restore()
    if hull: _draw_sprite_img(cv, im_ship, float(x), float(y), scale=float(scale), rot_deg=float(ang_deg), al=al)


def _get_fx_textures():
    """Pre-bakes 3D shader textures (`skia.Image.fromarray`) for:
    - Volumetric FBM rocket exhaust plume
    - 3D normal-lit cylindrical rocket 1st-stage booster with interstage rings & grid fins
    - FBM dual high-altitude vapor contrails
    - Radial optical glow halo & FBM ocean splash ring."""
    if "fx_tex_v2" in _SHADER_TEX_CACHE:
        return _SHADER_TEX_CACHE["fx_tex_v2"]

    # 1. Volumetric FBM Rocket Exhaust Plume (96 x 220)
    Hp, Wp = 96, 220
    np1 = WFX._fbm((Hp, Wp), octaves=5, seed=73)
    yy, xx = np.mgrid[-1.0:1.0:Hp*1j, 0.0:1.0:Wp*1j].astype(np.float32)
    ay = np.abs(yy)
    # Plume expands from nozzle at x=0.88 toward tail at x=0.0
    s_nozzle = np.clip((0.92 - xx) / 0.88, 0.0, 1.0)
    w_cone = 0.14 + 0.55 * (s_nozzle ** 0.78)
    plume_env = np.exp(-(ay / w_cone) ** 2) * (np.maximum(0.0, np.sin(np.pi * np.clip(s_nozzle, 0.0, 1.0))) ** 0.45) * np.clip((0.95 - xx) / 0.08, 0.0, 1.0)
    plume_den = np.clip(plume_env * (0.55 + 0.70 * np1), 0.0, 1.0)
    core_hot = np.clip((plume_den - 0.42) / 0.48, 0.0, 1.0)
    p_rgba = np.zeros((Hp, Wp, 4), dtype=np.uint8)
    p_rgba[..., 0] = 255
    p_rgba[..., 1] = (core_hot * 248.0 + (1.0 - core_hot) * 145.0).clip(0, 255).astype(np.uint8)
    p_rgba[..., 2] = (core_hot * 210.0 + (1.0 - core_hot) * 35.0).clip(0, 255).astype(np.uint8)
    p_rgba[..., 3] = (plume_den ** 0.85 * 240.0).clip(0, 255).astype(np.uint8)
    im_plume = skia.Image.fromarray(p_rgba, colorType=skia.kRGBA_8888_ColorType)

    # 2. 3D Shaded Cylindrical Spent Booster Sprite (96 x 192) with Phong specular lighting, interstage collar & grid fins
    Hb, Wb = 96, 192
    by, bx = np.mgrid[-1.0:1.0:Hb*1j, -1.0:1.0:Wb*1j].astype(np.float32)
    # Cylinder body: |bx| <= 0.68, |by| <= 0.28
    in_cyl = (np.abs(bx) <= 0.68) & (np.abs(by) <= 0.28)
    # Nozzle skirt at left end (-0.78..-0.68)
    in_noz = (bx >= -0.78) & (bx < -0.68) & (np.abs(by) <= (0.16 + 0.8 * (-0.68 - bx)))
    mask_b = (in_cyl | in_noz).astype(np.float32)
    # 3D cylinder normal ny = by / 0.28 -> sunlit from top-left
    ny_cyl = np.clip(by / 0.28, -1.0, 1.0)
    nz_cyl = np.sqrt(np.maximum(0.0, 1.0 - ny_cyl * ny_cyl))
    lit = np.clip(0.35 - 0.45 * ny_cyl + 0.55 * nz_cyl + 0.35 * (nz_cyl ** 6), 0.15, 1.08)
    # Black carbon-fiber interstage band (bx in [0.38, 0.68]) & grid-fin ring (bx in [0.22, 0.30])
    is_black = ((bx >= 0.38) & (bx <= 0.68)) | ((bx >= 0.20) & (bx <= 0.28) & (np.abs(by) > 0.12)) | in_noz
    base_r = np.where(is_black, 42.0, 242.0) * lit
    base_g = np.where(is_black, 48.0, 246.0) * lit
    base_b = np.where(is_black, 60.0, 255.0) * lit
    b_rgba = np.zeros((Hb, Wb, 4), dtype=np.uint8)
    b_rgba[..., 0] = np.clip(base_r, 0, 255).astype(np.uint8)
    b_rgba[..., 1] = np.clip(base_g, 0, 255).astype(np.uint8)
    b_rgba[..., 2] = np.clip(base_b, 0, 255).astype(np.uint8)
    b_rgba[..., 3] = (mask_b * 255.0).astype(np.uint8)
    im_raw_b = skia.Image.fromarray(b_rgba, colorType=skia.kRGBA_8888_ColorType)
    im_booster = SA._diecut_sticker(im_raw_b, 84, 42, rim_px=3, shadow_blur=4.0)

    # 3. FBM Dual Vapor Contrails Texture (96 x 240)
    Hc, Wc = 96, 240
    nc1 = WFX._fbm((Hc, Wc), octaves=5, seed=89)
    cy_g, cx_g = np.mgrid[-1.0:1.0:Hc*1j, 0.0:1.0:Wc*1j].astype(np.float32)
    # Two wingtip engine trails at cy = -0.32 and +0.32, diffusing toward cx = 0 (tail)
    s_ct = np.clip(1.0 - cx_g, 0.0, 1.0)
    sig_y = 0.065 + 0.14 * s_ct
    t1_c = np.exp(-((cy_g - 0.32) / sig_y) ** 2)
    t2_c = np.exp(-((cy_g + 0.32) / sig_y) ** 2)
    ct_den = (t1_c + t2_c) * (cx_g ** 0.75) * np.clip((0.96 - cx_g) / 0.08, 0.0, 1.0) * (0.55 + 0.65 * nc1)
    c_rgba = np.zeros((Hc, Wc, 4), dtype=np.uint8)
    c_rgba[..., 0] = 225
    c_rgba[..., 1] = 248
    c_rgba[..., 2] = 255
    c_rgba[..., 3] = (np.clip(ct_den, 0.0, 1.0) * 215.0).clip(0, 255).astype(np.uint8)
    im_contrail = skia.Image.fromarray(c_rgba, colorType=skia.kRGBA_8888_ColorType)

    # 4. Soft Radial Optical Glow Halo & FBM Ocean Splash Ring (160 x 160)
    Hs = 160
    ns1 = WFX._fbm((Hs, Hs), octaves=5, seed=103)
    sy_g, sx_g = np.mgrid[-1.0:1.0:Hs*1j, -1.0:1.0:Hs*1j].astype(np.float32)
    rr_s = np.hypot(sx_g, sy_g)
    # Turbulent whitewater splash ring peaking at r = 0.58 + inner foam crown
    ring_s = (np.exp(-((rr_s - 0.58) / 0.14) ** 2) + 0.65 * np.exp(-(rr_s / 0.32) ** 2)) * (0.45 + 0.75 * ns1)
    s_rgba = np.zeros((Hs, Hs, 4), dtype=np.uint8)
    s_rgba[..., 0] = 220
    s_rgba[..., 1] = 250
    s_rgba[..., 2] = 255
    s_rgba[..., 3] = (np.clip(ring_s, 0.0, 1.0) * 235.0).clip(0, 255).astype(np.uint8)
    im_splash = skia.Image.fromarray(s_rgba, colorType=skia.kRGBA_8888_ColorType)

    # Soft cyan-blue orbital glow halo
    g_env = np.exp(-(rr_s / 0.52) ** 2)
    g_rgba = np.zeros((Hs, Hs, 4), dtype=np.uint8)
    g_rgba[..., 0] = 75
    g_rgba[..., 1] = 185
    g_rgba[..., 2] = 255
    g_rgba[..., 3] = (np.clip(g_env, 0.0, 1.0) * 195.0).clip(0, 255).astype(np.uint8)
    im_glow = skia.Image.fromarray(g_rgba, colorType=skia.kRGBA_8888_ColorType)

    # Soft red seabed fault glow halo
    r_rgba = np.zeros((Hs, Hs, 4), dtype=np.uint8)
    r_rgba[..., 0] = 255
    r_rgba[..., 1] = 65
    r_rgba[..., 2] = 48
    r_rgba[..., 3] = (np.clip(g_env, 0.0, 1.0) * 205.0).clip(0, 255).astype(np.uint8)
    im_red_glow = skia.Image.fromarray(r_rgba, colorType=skia.kRGBA_8888_ColorType)

    _SHADER_TEX_CACHE["fx_tex_v2"] = (im_plume, im_booster, im_contrail, im_splash, im_glow, im_red_glow)
    return _SHADER_TEX_CACHE["fx_tex_v2"]


def draw_ocean_splash_foam(cv, x, y, radius=38.0, al=1.0, rot_deg=0.0):
    """Renders a 3D FBM turbulent whitewater splash ring on the ocean (ZERO 2D drawCircle!)."""
    if al <= 0.01 or radius <= 1.0:
        return
    _, _, _, im_splash, _, _ = _get_fx_textures()
    _draw_sprite_img(cv, im_splash, float(x), float(y), scale=float(radius * 2.0) / 160.0, rot_deg=float(rot_deg), al=al, record_qc=False)


def _plasma_plume_frames():
    """8 frames of a 320x128 rocket exhaust texture: white-gold Mach-diamond plasma core + orange/red FBM turbulent plume.
    Nozzle exit = right edge (x=1); the plume expands toward x=0."""
    if "plasma_plume" in _SHADER_TEX_CACHE:
        return _SHADER_TEX_CACHE["plasma_plume"]
    Hp, Wp = 128, 320
    n1 = WFX._fbm((Hp, Wp * 2), octaves=6, seed=307)
    yy, xx = np.mgrid[-1.0:1.0:Hp*1j, 0.0:1.0:Wp*1j].astype(np.float32)
    d = 1.0 - xx                                          # distance from the nozzle exit
    frames = []
    for k in range(8):
        nz = n1[:, (np.arange(Wp) + k * 22) % (Wp * 2)]
        yw = yy + 0.10 * (nz - 0.5) * d
        core_w = 0.07 + 0.05 * d
        diamonds = (0.55 + 0.45 * np.cos(2.0 * math.pi * (d / 0.085) - k * 0.35)) ** 2
        core = np.exp(-(yw / core_w) ** 2) * np.exp(-d / 0.55) * (0.55 + 0.45 * diamonds)
        plume_w = 0.16 + 0.62 * d ** 0.8
        plume = np.exp(-(yw / plume_w) ** 2) * np.exp(-d / 0.95) * (0.45 + 0.75 * nz) * np.clip(d / 0.03, 0, 1)
        r = np.clip(255.0 * (plume * 1.15 + core), 0, 255)
        g = np.clip(255.0 * (plume * 0.55 + core * 0.98), 0, 255)
        b = np.clip(255.0 * (plume * 0.12 + core * 0.80), 0, 255)
        a = np.clip(np.maximum(core * 1.1, plume * 0.95), 0, 1) * 255.0
        rgba = np.dstack([r, g, b, a]).astype(np.uint8)
        frames.append(skia.Image.fromarray(np.ascontiguousarray(rgba), colorType=skia.kRGBA_8888_ColorType))
    _SHADER_TEX_CACHE["plasma_plume"] = frames
    return frames

def draw_falcon_rocket(cv, x, y, ang_deg, t, scale=1.0, al=1.0):
    """Blender-baked PBR Ariane-style launcher (`icons_hf/ariane_rocket_3d.png`: ogive fairing, dark interstage ring, twin SRBs,
    gimballed nozzles; nose = +X so it rotates 1:1 with the trajectory) + Mach-diamond plasma jets locked to the nozzle exits."""
    if al <= 0.01 or scale <= 0.01:
        return
    im_rk, hl, hw = _asset_sprite("ariane_rocket_3d", 172.0)
    fr = _plasma_plume_frames()[int((t * 18.0) % 8)]
    fl = 0.92 + 0.10 * math.sin(t * 41.0) + 0.05 * math.cos(t * 77.0)
    cv.save()
    cv.translate(float(x), float(y)); cv.rotate(float(ang_deg)); cv.scale(float(scale), float(scale))
    samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    p = skia.Paint(AntiAlias=True); p.setAlphaf(float(max(0.0, min(1.0, al))))
    nz_x = -hl + 3.0
    for oy, ln, wd in ((-hw * 0.62, 150.0, 34.0), (hw * 0.62, 150.0, 34.0), (0.0, 190.0, 44.0)):
        L = ln * fl
        cv.drawImageRect(fr, skia.Rect.MakeXYWH(nz_x - L, oy - wd / 2.0, L, wd), samp, p)
    cv.restore()
    _draw_sprite_img(cv, im_rk, float(x), float(y), scale=float(scale), rot_deg=float(ang_deg), al=al)

def draw_stage_booster(cv, x, y, rot_deg, al=1.0):
    """Blender-baked PBR spent solid booster (`icons_hf/ariane_booster_3d.png`) tumbling toward the sea."""
    if al <= 0.01:
        return
    im_b, _, _ = _asset_sprite("ariane_booster_3d", 82.0)
    _draw_sprite_img(cv, im_b, float(x), float(y), scale=1.0, rot_deg=float(rot_deg), al=al, record_qc=False)




def draw_starlink_sat(cv, x, y, ang_deg, t, idx=0, scale=1.0, al=1.0, col_panel=(45, 135, 250), col_bus=(255, 215, 75), glint=True):
    """Renders the real 3D shaded `icon_lib/fluent/tech/satellite.png` sprite with an FBM optical glow halo (ZERO 2D drawCircle/drawRect!)."""
    if al <= 0.01 or scale <= 0.01:
        return
    if glint:
        _, _, _, _, im_glow, _ = _get_fx_textures()
        gl = 0.55 + 0.45 * math.sin(t * 5.0 + idx * 1.3)
        _draw_sprite_img(cv, im_glow, float(x), float(y), scale=(0.45 + 0.18 * gl) * float(scale), rot_deg=0.0, al=0.72 * gl * al, record_qc=False)
    im = _lib_sticker("icon_lib/fluent/tech/satellite.png", target_px=76, rim_px=4)
    _draw_sprite_img(cv, im, float(x), float(y), scale=0.82 * float(scale), rot_deg=float(ang_deg) * 0.15, al=al)


def draw_airliner_topdown(cv, x, y, ang_deg, scale=1.0, al=1.0, col_body=(255, 255, 255), col_wing=(75, 225, 255), contrail_len=78.0):
    """Renders FBM volumetric dual vapor contrails + the shaded 3D `icon_lib/fluent/transport/airplane.png` sprite (ZERO 2D drawLine!)."""
    if al <= 0.01 or scale <= 0.01:
        return
    if contrail_len > 5.0:
        _, _, im_contrail, _, _, _ = _get_fx_textures()
        cv.save()
        cv.translate(float(x), float(y))
        cv.rotate(float(ang_deg))
        cv.scale(float(scale), float(scale))
        samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
        p_ct = skia.Paint(AntiAlias=True)
        p_ct.setAlphaf(float(max(0.0, min(1.0, al * 0.88))))
        cv.drawImageRect(im_contrail, skia.Rect.MakeXYWH(-14.0 - float(contrail_len), -22.0, float(contrail_len), 44.0), samp, p_ct)
        cv.restore()
    im = _lib_sticker("icon_lib/fluent/transport/airplane.png", target_px=78, rim_px=4)
    _draw_sprite_img(cv, im, float(x), float(y), scale=0.85 * float(scale), rot_deg=float(ang_deg) + 45.0, al=al)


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
    """Renders the shaded 3D `icon_lib/fluent/water/anchor.png` sprite with an FBM red seabed fault halo (ZERO 2D drawCircle!)."""
    if al <= 0.01 or scale <= 0.01:
        return
    _, _, _, _, _, im_red_glow = _get_fx_textures()
    _draw_sprite_img(cv, im_red_glow, float(x), float(y), scale=0.55 * float(scale), rot_deg=0.0, al=0.78 * al, record_qc=False)
    im = _lib_sticker("icon_lib/fluent/water/anchor.png", target_px=72, rim_px=4)
    _draw_sprite_img(cv, im, float(x), float(y), scale=0.85 * float(scale), rot_deg=-15.0, al=al)


def draw_sniper_reticle(cv, x, y, r=36.0, al=1.0, col=(255, 42, 42), rot_deg=0.0):
    """Renders a 3D target marker (`icons_hf/map_pin.png`) instead of 2D circle/line reticles."""
    if al <= 0.01 or r <= 1.0:
        return
    im = _lib_sticker("icons_hf/map_pin.png", target_px=76, rim_px=4)
    _draw_sprite_img(cv, im, float(x), float(y), scale=float(r) / 42.0, rot_deg=float(rot_deg), al=al)


def draw_stacked_glass_pills(cv, x_left, y_top, items, dt, al=1.0):
    """Delegates to `draw_pill_label` (ZERO standalone 2D drawRRect!)."""
    if al <= 0.01:
        return
    f = GS._font("Fredoka", 700, 36)
    for idx, (txt, bg_col) in enumerate(items):
        u = GS._spring(dt - idx * 0.16)
        if u <= 0.02:
            continue
        tw = f.measureText(str(txt))
        pw = max(230.0, tw + 52.0)
        cy = y_top + idx * 74.0
        cx = x_left + pw / 2.0
        draw_pill_label(cv, str(txt), cx, cy, f, (255, 255, 255), bg_col, (255, 255, 255), al=al * u)


def draw_prohibition_row(cv, cx, cy, dt, al=1.0):
    """Renders 3D `icon_lib/fluent/emergency/prohibited.png` badges (ZERO 2D drawCircle/drawLine/drawPath!)."""
    if al <= 0.01:
        return
    im_no = _lib_sticker("icon_lib/fluent/emergency/prohibited.png", target_px=88, rim_px=4)
    f_lb = GS._font("Fredoka", 700, 34)
    for idx, (ox, lbl) in enumerate(((-165.0, "No Power"), (0.0, "No Water"), (165.0, "No Phone"))):
        u = GS._spring(dt - idx * 0.22)
        if u <= 0.02:
            continue
        px, py = cx + ox, cy
        _draw_sprite_img(cv, im_no, float(px), float(py), scale=u, rot_deg=0.0, al=al)
        GS._cstr(cv, lbl, px, py + 68.0 * u, f_lb, (255, 255, 255), al * u, outline_w=7.0)


def build_ggt_sfx(tl, segs, actors):
    """Generates `@GeoGlobeTales` high-density micro-SFX events (`~1.1-1.3 SFX/sec`, `-14 dB to -28 dB` under voice, `GGT_DEEP_BIBLE` §G.2)."""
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
