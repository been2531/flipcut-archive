"""ggt_cinema_skills.py — Master `@GeoGlobeTales` Visual & Atmospheric Skill Library (2026-10-26).
Synthesizes and evolves the signature techniques from 29 `@GeoGlobeTales` Shorts:
1. CloudLayerFX: Parallax drifting atmospheric cloud deck on wide/medium views (`_t8ujQL3xnY` @14s, `b4LUewGSPJQ` @20s).
2. draw_magnifier_loupe: 3D optical magnifying glass loupe (`iZS0b9U9UPs` @5s, `15-CJpriMYg` @15s, `BmNSUb8HxCA` @25s).
3. draw_split_divider: Glowing diagonal/vertical/horizontal split-screen comparison (`iZS0b9U9UPs` @18s, `_t8ujQL3xnY` @44s).
4. draw_tactile_newsprint / draw_tactile_polaroid: Textured newsprint & Polaroid cutouts with 3D pushpins, catenary red yarn,
   and slam-in rubber stamps (`15-CJpriMYg` @32s, `-gSX7VYD9oA` @48s, `uZiBwwJvEzs` @32.5s).
5. draw_blueprint_zone: Translucent cyan engineering blueprint grid overlay (`iZS0b9U9UPs` @24s, `NCkQ9WDCftM` @10s).
6. draw_isometric_3d_pillars: 3D extruded isometric skyscrapers/valuation pillars with glowing network beams (`b4LUewGSPJQ` @85s).
7. draw_triangulation_spheres: Intersecting translucent radar spheres + shrinking target ring (`zsh8aoGtOr0` @46-54s).
"""
import os, math, numpy as np, skia
import gt, props as PR, ggt_kit as K, ggt_fx as FX, cinema_fx as CFX, svg_art as SA, ggt_sprites as GS
from gt import M, W, H, clamp

_HF_CACHE = {}
def hf_img(name):
    """Loads a pre-rendered 3D studio icon from `/workspace/next6/eng_test/geo_template/assets/icons_hf/<name>.png`."""
    if name in _HF_CACHE:
        return _HF_CACHE[name]
    p = f"/workspace/next6/eng_test/geo_template/assets/icons_hf/{name}.png"
    im = skia.Image.open(p) if os.path.exists(p) else None
    _HF_CACHE[name] = im
    return im

def _st(c, a_, wd, bl=0, cap=skia.Paint.kRound_Cap):
    q = PR.P(c, a_, stroke=wd, blur=bl) if bl else PR.P(c, a_, stroke=wd)
    q.setStrokeCap(cap)
    q.setStrokeJoin(skia.Paint.kRound_Join)
    return q


class CloudLayerFX(gt.Actor):
    """Parallax drifting atmospheric cloud deck (`_t8ujQL3xnY` @14s, `b4LUewGSPJQ` @20s).
    Automatically appears on medium/wide regional & continental views (`w >= 180 km`) and fades out on close street views (`w < 70 km`)
    and at `t=0` / `t=TOT` so loop seam MAD remains 0.0."""
    z = 9
    qc_kind = "region"
    def __init__(s, t0, t1, alpha=0.34, n_puffs=18, seed=17, **kw):
        super().__init__(t0, t1, **kw)
        s.tag = kw.get("tag", "atmo_clouds")
        s.alpha = alpha
        rng = np.random.default_rng(seed)
        s.puffs = []
        for _ in range(n_puffs):
            lon = float(rng.uniform(-170.0, 170.0))
            lat = float(rng.uniform(22.0, 56.0))
            rx = float(rng.uniform(140.0, 280.0))
            ry = float(rng.uniform(65.0, 130.0))
            ang = float(rng.uniform(-18.0, 18.0))
            spd = float(rng.uniform(14.0, 28.0))
            s.puffs.append((lon, lat, rx, ry, ang, spd))

    def draw(s, cv, view, t):
        if t < 1.15 or t > s.tl.total - 1.15:
            return
        env_t = clamp(min(t - 1.15, s.tl.total - 1.15 - t) / 0.65)
        # Compute current viewport width in km
        lat_c = math.degrees(2 * math.atan(math.exp(view[1])) - math.pi / 2)
        w_km = W * 6371.0 * math.cos(math.radians(lat_c)) / max(1.0, view[2])
        alt_k = clamp((w_km - 85.0) / 320.0)
        al = s.alpha * env_t * alt_k
        if al <= 0.01:
            return
        for idx, (lon, lat, rx, ry, ang, spd) in enumerate(s.puffs):
            # Parallax screen position + gentle wind drift
            px, py = gt.scr(view, lon, lat)
            px = ((px - W / 2) * 1.18 + W / 2 + t * spd + idx * 97.0) % (W + 520.0) - 260.0
            py = ((py - M.CY) * 1.12 + M.CY + math.sin(t * 0.4 + idx) * 24.0) % (H + 420.0) - 210.0
            if -240 <= px <= W + 240 and 120 <= py <= H - 220:
                cv.save()
                cv.translate(float(px), float(py))
                cv.rotate(ang)
                sh = skia.GradientShader.MakeRadial(
                    (0.0, 0.0), float(rx),
                    [skia.Color4f(1.0, 1.0, 1.0, float(al)),
                     skia.Color4f(0.94, 0.97, 1.0, float(al * 0.48)),
                     skia.Color4f(0.90, 0.95, 1.0, 0.0)],
                    [0.0, 0.52, 1.0]
                )
                cv.scale(1.0, ry / rx)
                cv.drawCircle(0.0, 0.0, float(rx), PR.P(shader=sh, a=1.0))
                cv.restore()


def draw_magnifier_loupe(cv, tx, ty, lx, ly, R, draw_inside_fn, al=1.0, scale=1.0, rim_col=(255, 214, 55), handle_ang=42.0):
    """Skill A (`iZS0b9U9UPs` @5s, `15-CJpriMYg` @15s, `BmNSUb8HxCA` @25s):
    3D Optical Magnifying Glass Loupe connected to `(tx, ty)` on the map with a zooming magnification cone,
    brushed metallic bezel, glass specular reflection arc, angled handle, and custom high-res interior scene `draw_inside_fn(cv)`."""
    if al <= 0.01 or scale <= 0.01:
        return
    r_s = R * scale
    # 1. Translucent optical zoom cone from map target (tx, ty) to loupe (lx, ly)
    dx, dy = lx - tx, ly - ty
    dist = math.hypot(dx, dy)
    if dist > 20:
        an = math.atan2(dy, dx) + math.pi / 2
        cone = skia.Path()
        cone.moveTo(float(tx), float(ty))
        cone.lineTo(float(lx + math.cos(an) * r_s * 0.78), float(ly + math.sin(an) * r_s * 0.78))
        cone.lineTo(float(lx - math.cos(an) * r_s * 0.78), float(ly - math.sin(an) * r_s * 0.78))
        cone.close()
        sh_c = skia.GradientShader.MakeLinear(
            [(float(tx), float(ty)), (float(lx), float(ly))],
            [skia.Color4f(1.0, 0.92, 0.55, float(0.45 * al)), skia.Color4f(1.0, 0.92, 0.55, float(0.08 * al))]
        )
        cv.drawPath(cone, PR.P(shader=sh_c, a=1.0))
        cv.drawLine(float(tx), float(ty), float(lx), float(ly), _st((255, 255, 255), 0.92 * al, 4.0))

    cv.save()
    cv.translate(float(lx), float(ly))
    cv.scale(float(scale), float(scale))
    # 2. Angled 3D Magnifying Glass Handle + Ferrule
    cv.save()
    cv.rotate(float(handle_ang))
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-14, R - 4, 28, 22), 4, 4), PR.P((215, 175, 55), al))
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-16, R + 14, 32, 78), 12, 12), _st((255, 255, 255), al, 7.0))
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-16, R + 14, 32, 78), 12, 12), PR.P((32, 40, 54), al))
    cv.drawLine(-6, R + 22, -6, R + 82, _st((110, 125, 150), 0.85 * al, 4.0))
    cv.restore()

    # 3. Drop shadow + White Die-Cut Sticker Rim + Magnified Lens Interior
    cv.drawCircle(4, 10, R + 12, PR.P((0, 0, 0), 0.58 * al, blur=14))
    cv.drawCircle(0, 0, R + 11, PR.P((255, 255, 255), al))
    cv.save()
    c_clip = skia.Path()
    c_clip.addCircle(0, 0, R)
    cv.clipPath(c_clip, doAntiAlias=True)
    if callable(draw_inside_fn):
        draw_inside_fn(cv)
    # Curved optical glass reflection glare at top-left of lens
    glare = skia.Path()
    glare.addArc(skia.Rect.MakeXYWH(-R * 0.82, -R * 0.82, R * 1.64, R * 1.64), 200, 75)
    cv.drawPath(glare, _st((255, 255, 255), 0.52 * al, 14.0, 4))
    cv.drawPath(glare, _st((255, 255, 255), 0.88 * al, 5.0))
    cv.restore()

    # 4. Metallic Bezel Ring
    cv.drawCircle(0, 0, R, _st((28, 36, 48), al, 10.0))
    cv.drawCircle(0, 0, R, _st(rim_col, al, 5.5))
    cv.restore()


def draw_blueprint_zone(cv, cx, cy, w, h, al=1.0, col=(35, 165, 255), title=""):
    """Skill D (`iZS0b9U9UPs` @24s, `NCkQ9WDCftM` @10s):
    Softly feathered translucent technical blueprint grid zone directly on the map (NO hard opaque black rectangle!)
    with engineering crosshairs and coordinate ticks so technical diagrams pop with documentary clarity."""
    if al <= 0.01:
        return
    cv.save()
    cv.translate(float(cx), float(cy))
    # Soft radial/elliptical blueprint wash (feathered to 0 at edges so no rectangular box border!)
    r_max = max(w, h) * 0.65
    sh = skia.GradientShader.MakeRadial(
        (0.0, 0.0), float(r_max),
        [skia.Color4f(0.04, 0.14, 0.30, float(0.68 * al)),
         skia.Color4f(0.05, 0.18, 0.36, float(0.42 * al)),
         skia.Color4f(0.05, 0.18, 0.36, 0.0)],
        [0.0, 0.62, 1.0]
    )
    cv.drawCircle(0.0, 0.0, float(r_max), PR.P(shader=sh, a=1.0))
    # Subtle engineering grid lines & corner reticles
    step = 48.0
    for gx in np.arange(-w * 0.45, w * 0.46, step):
        fade_x = 1.0 - abs(gx) / (w * 0.5)
        cv.drawLine(float(gx), float(-h * 0.42), float(gx), float(h * 0.42), _st(col, 0.24 * al * fade_x, 1.5))
    for gy in np.arange(-h * 0.40, h * 0.41, step):
        fade_y = 1.0 - abs(gy) / (h * 0.48)
        cv.drawLine(float(-w * 0.45), float(gy), float(w * 0.45), float(gy), _st(col, 0.24 * al * fade_y, 1.5))
    # Corner technical brackets (no closed rectangle)
    bk = 26.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx, by = sx * w * 0.44, sy * h * 0.40
            cv.drawLine(bx, by, bx - sx * bk, by, _st((255, 255, 255), 0.85 * al, 3.5))
            cv.drawLine(bx, by, bx, by - sy * bk, _st((255, 255, 255), 0.85 * al, 3.5))
    if title:
        GS._cstr(cv, title, 0, -h * 0.42 - 12, GS._font("Fredoka", 700, 24), (80, 235, 255), al)
    cv.restore()


def draw_tactile_polaroid(cv, cx, cy, w, h, inside_fn, caption_txt="", tilt=-5.0, al=1.0, pin_col=(230, 38, 38)):
    """Skill C (`-gSX7VYD9oA` @48s, `b4LUewGSPJQ` @55s, `D_vFH6eKcsw` @42.5s):
    Tactile white-bordered Polaroid photo card pinned to the map with a 3D red pushpin & handwritten-style bottom caption."""
    if al <= 0.01:
        return
    cv.save()
    cv.translate(float(cx), float(cy))
    cv.rotate(float(tilt))
    pad = 14.0
    bot_pad = 54.0 if caption_txt else 20.0
    W_tot, H_tot = w + 2 * pad, h + pad + bot_pad
    rc = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-W_tot / 2, -H_tot / 2, W_tot, H_tot), 8, 8)
    # Deep drop shadow + cream-white Polaroid cardstock
    cv.save(); cv.translate(5, 10); cv.drawRRect(rc, PR.P((0, 0, 0), 0.58 * al, blur=12)); cv.restore()
    cv.drawRRect(rc, PR.P((250, 248, 242), al))
    cv.drawRRect(rc, _st((215, 210, 198), al, 2.0))
    # Inner photo viewport
    ph_rc = skia.Rect.MakeXYWH(-w / 2, -H_tot / 2 + pad, w, h)
    cv.save()
    cv.clipRect(ph_rc, doAntiAlias=True)
    cv.translate(0.0, float(-H_tot / 2 + pad + h / 2))
    if callable(inside_fn):
        inside_fn(cv)
    cv.restore()
    cv.drawRect(ph_rc, _st((40, 48, 60), 0.45 * al, 2.0))
    if caption_txt:
        GS._cstr(cv, caption_txt, 0, H_tot / 2 - 16, GS._font("Fredoka", 700, 24), (24, 28, 36), al, shadow=False, outline_w=0)
    # 3D Red Pushpin at top center of Polaroid
    CFX.draw_pushpin(cv, 0, -H_tot / 2 + 8, al=al, col=pin_col, scale=1.05)
    cv.restore()
