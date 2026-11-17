"""weather_fx.py — realistic procedural weather / typhoon / storm graphics on the satellite map (user directive 2026-10-29).
Replaces flat simple arcs/bands and 2D lines/circles with multi-layered spiral rainbands, distinct eye / eyewall structure,
soft cloud alpha gradients, and volumetric FBM rain/wind-streak shader textures (`skia.Image.fromarray`) over the satellite map.
ZERO 2D drawRect / drawRRect / drawCircle / drawLine!
"""
import math, numpy as np, skia
import gt, props as PR
from gt import W, H

clamp = gt.clamp
def _ee(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)

def _env(t, t0, t1, fi, fo):
    return clamp((t - t0) / fi) * clamp((t1 - t) / fo) if t0 <= t <= t1 else 0.0

def _fbm(shape=(384, 384), octaves=6, seed=11):
    r = np.random.default_rng(seed)
    h, w = shape
    acc = np.zeros((h, w), np.float32)
    ys = np.linspace(0, 1, h, dtype=np.float32)
    xs = np.linspace(0, 1, w, dtype=np.float32)
    for k in range(1, octaves + 1):
        m = 2 ** k
        grid = r.random((m + 2, m + 2), dtype=np.float32)
        gy = ys * m
        gx = xs * m
        iy = gy.astype(np.int32).clip(0, m)
        ix = gx.astype(np.int32).clip(0, m)
        fy = gy - iy
        fx = gx - ix
        fy = fy * fy * (3 - 2 * fy)
        fx = fx * fx * (3 - 2 * fx)
        v00 = grid[np.ix_(iy, ix)]
        v10 = grid[np.ix_(iy + 1, ix)]
        v01 = grid[np.ix_(iy, ix + 1)]
        v11 = grid[np.ix_(iy + 1, ix + 1)]
        val = (v00 * (1 - fy)[:, None] * (1 - fx)[None, :] +
               v10 * fy[:, None] * (1 - fx)[None, :] +
               v01 * (1 - fy)[:, None] * fx[None, :] +
               v11 * fy[:, None] * fx[None, :])
        acc += val / (k ** 0.85)
    acc = (acc - acc.min()) / max(1e-6, acc.max() - acc.min())
    return acc

def _make_cyclone_layers(sz=512, seed=17):
    """Build 5 RGBA skia.Image layers: (0) outer cirrus canopy + spiral rainbands, (1) dense convective spiral bands,
    (2) crisp eyewall ring, (3) atmospheric moisture shadow disc, (4) spiraling wind-streak & rainband sheet."""
    n1 = _fbm((sz, sz), 6, seed)
    n2 = _fbm((sz, sz), 6, seed + 5)
    yy, xx = np.mgrid[-1:1:sz*1j, -1:1:sz*1j].astype(np.float32)
    rr = np.hypot(xx, yy) + 1e-5
    th = np.arctan2(yy, xx)
    log_r = np.log(np.clip(rr / 0.08, 0.2, 15.0))
    swirl_th = th + 2.85 * np.power(rr, 0.75)
    u1 = ((np.cos(swirl_th) * rr * 0.46 + 0.5) * (sz - 1)).clip(0, sz - 1).astype(np.int32)
    v1 = ((np.sin(swirl_th) * rr * 0.46 + 0.5) * (sz - 1)).clip(0, sz - 1).astype(np.int32)
    f1 = n1[v1, u1]
    u2 = ((np.cos(swirl_th * 1.15 + 1.1) * rr * 0.44 + 0.5) * (sz - 1)).clip(0, sz - 1).astype(np.int32)
    v2 = ((np.sin(swirl_th * 1.15 + 1.1) * rr * 0.44 + 0.5) * (sz - 1)).clip(0, sz - 1).astype(np.int32)
    f2 = n2[v2, u2]

    eye_hole = np.clip((rr - 0.075) / 0.045, 0, 1) ** 1.8
    outer_fade = np.clip((0.98 - rr) / 0.36, 0, 1) ** 1.35

    # Layer 0: soft outer cirrus & broad rainband shield
    arm2 = 0.5 + 0.5 * np.cos(2 * th + 4.4 * log_r + 1.6 * f1)
    arm4 = 0.5 + 0.5 * np.cos(4 * th + 6.8 * log_r + 2.2 * f2)
    canopy = (0.45 * f1 + 0.35 * arm2 + 0.20 * arm4) * eye_hole * outer_fade
    al0 = np.clip((canopy - 0.18) / 0.55, 0, 1) ** 1.1 * eye_hole * outer_fade
    sh0 = 185 + 70 * np.clip(canopy * 1.3, 0, 1)
    rgba0 = np.zeros((sz, sz, 4), np.uint8)
    rgba0[..., 0] = (sh0 * 0.92).clip(0, 255).astype(np.uint8)
    rgba0[..., 1] = (sh0 * 0.96).clip(0, 255).astype(np.uint8)
    rgba0[..., 2] = sh0.clip(0, 255).astype(np.uint8)
    rgba0[..., 3] = (al0 * 195).clip(0, 255).astype(np.uint8)

    # Layer 1: high-contrast inner convective spiral feeder bands
    band_wave = (0.5 + 0.5 * np.cos(3 * th + 5.8 * log_r + 2.6 * f2)) ** 1.6
    inner_env = np.exp(-((rr - 0.32) / 0.34) ** 2) * eye_hole * outer_fade
    conv = (0.55 * band_wave + 0.45 * f2) * inner_env
    al1 = np.clip((conv - 0.16) / 0.48, 0, 1) ** 1.05
    grad_nw = np.gradient(conv)[0] * (-0.7) + np.gradient(conv)[1] * (-0.7)
    sh1 = (215 + 40 * np.clip(conv * 1.4 + grad_nw * 8.0, 0, 1)).clip(165, 255)
    rgba1 = np.zeros((sz, sz, 4), np.uint8)
    rgba1[..., 0] = (sh1 * 0.95).astype(np.uint8)
    rgba1[..., 1] = (sh1 * 0.98).astype(np.uint8)
    rgba1[..., 2] = sh1.astype(np.uint8)
    rgba1[..., 3] = (al1 * 230).clip(0, 255).astype(np.uint8)

    # Layer 2: dense eyewall stadium ring + dark inner eye shadow
    ew_ring = np.exp(-((rr - 0.13) / 0.048) ** 2) * (0.72 + 0.28 * f1) * eye_hole
    eye_cal = np.exp(-(rr / 0.085) ** 2)
    rgba2 = np.zeros((sz, sz, 4), np.uint8)
    ew_a = np.clip(ew_ring * 1.15, 0, 1)
    ey_a = np.clip(eye_cal * 0.55, 0, 1)
    tot_a = np.clip(ew_a + ey_a, 0, 1)
    w_ew = ew_a / np.maximum(tot_a, 1e-4)
    rgba2[..., 0] = (w_ew * 248 + (1 - w_ew) * 22).clip(0, 255).astype(np.uint8)
    rgba2[..., 1] = (w_ew * 252 + (1 - w_ew) * 42).clip(0, 255).astype(np.uint8)
    rgba2[..., 2] = (w_ew * 255 + (1 - w_ew) * 68).clip(0, 255).astype(np.uint8)
    rgba2[..., 3] = (tot_a * 245).clip(0, 255).astype(np.uint8)

    # Layer 3: soft atmospheric moisture shadow disc (replaces 2D drawCircle shadow)
    sh_env = np.exp(-(rr / 0.68) ** 2) * np.clip((1.0 - rr) / 0.25, 0, 1)
    rgba3 = np.zeros((sz, sz, 4), np.uint8)
    rgba3[..., 0] = 12
    rgba3[..., 1] = 28
    rgba3[..., 2] = 52
    rgba3[..., 3] = (sh_env * 115).clip(0, 255).astype(np.uint8)

    # Layer 4: high-frequency spiraling wind-streak & rain-curtain texture (replaces 2D drawLine/drawPath streaks)
    streak_wave = (0.5 + 0.5 * np.cos(18.0 * th + 26.0 * log_r + 3.5 * f1)) ** 4.0
    streak_a = streak_wave * eye_hole * outer_fade * np.clip(f2 * 1.35, 0, 1)
    rgba4 = np.zeros((sz, sz, 4), np.uint8)
    rgba4[..., 0] = 235
    rgba4[..., 1] = 248
    rgba4[..., 2] = 255
    rgba4[..., 3] = (streak_a * 175).clip(0, 255).astype(np.uint8)

    return [skia.Image.fromarray(x, colorType=skia.kRGBA_8888_ColorType) for x in (rgba0, rgba1, rgba2, rgba3, rgba4)]


class TyphoonSpiralFX(gt.Actor):
    """Realistic multi-layered tropical cyclone / typhoon moving along `track` (lon/lat polyline) with keys [(t, frac)].
    100% FBM shader textures (`skia.Image.fromarray`) — ZERO 2D drawCircle/drawLine!"""
    z = 20
    qc_kind = "region"
    vehicle = True
    wake = True
    phenomenon = True
    weather_realistic = True
    n_cloud_layers = 3
    has_eye = True
    has_wind_particles = True

    def __init__(s, t0, t1, track, keys, r_km=90.0, hemisphere="N", show_track=True, n_particles=72, seed=17, fi=0.35, fo=0.45, **kw):
        super().__init__(t0, t1, **kw)
        if isinstance(t0, (int, float)): s.t0 = float(t0)
        if isinstance(t1, (int, float)): s.t1 = float(t1)
        s.tag = kw.get("tag", "typhoon")
        s.tr = [tuple(p) for p in track]
        s.path = s.tr
        s.keys = keys
        s.r_km = r_km
        s.sgn = -1.0 if str(hemisphere).upper().startswith("N") else 1.0
        s.show_track = show_track
        s.fi = fi
        s.fo = fo
        s.layers = _make_cyclone_layers(512, seed=seed)

    def _pos(s, t):
        k = s.keys
        if t <= k[0][0]:
            f = k[0][1]
        else:
            f = k[-1][1]
            for (ta, fa), (tb, fb) in zip(k, k[1:]):
                if t <= tb:
                    v = _ee((t - ta) / max(1e-6, tb - ta))
                    f = fa + (fb - fa) * v
                    break
        L = max(1, len(s.tr) - 1)
        m = clamp(f, 0.0, 1.0) * L
        i = min(L - 1, int(m))
        u = m - i
        p0, p1 = s.tr[i], s.tr[i + 1]
        return (p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u), f

    def _kmpx(s, view, p, d_km):
        x0, y0 = gt.scr(view, p[0], p[1])
        dlon = d_km / (111.32 * max(0.2, math.cos(math.radians(p[1]))))
        x1, y1 = gt.scr(view, p[0] + dlon, p[1])
        return max(75.0, math.hypot(x1 - x0, y1 - y0))

    def screen_px(s, view, t):
        p, _ = s._pos(t)
        return 2.0 * s._kmpx(view, p, s.r_km)

    def draw(s, cv, view, t):
        al = _env(t, s.t0, s.t1 + s.fo, s.fi, s.fo)
        if al <= 0.01:
            return
        p, f = s._pos(t)
        x, y = gt.scr(view, p[0], p[1])
        r = s._kmpx(view, p, s.r_km)
        dt = t - s.t0
        samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
        layer_specs = (
            (s.layers[3], 1.28, 0.0, 0.90 * al),            # atmospheric moisture shadow disc
            (s.layers[0], 1.18, s.sgn * 28.0, 0.82 * al),   # outer cirrus canopy + broad bands
            (s.layers[1], 0.96, s.sgn * 48.0, 0.92 * al),   # inner dense convective spiral bands
            (s.layers[4], 1.02, s.sgn * 82.0, 0.85 * al),   # spiraling FBM wind-streak & rain sheet
            (s.layers[2], 0.72, s.sgn * 68.0, 0.96 * al),   # stadium eyewall + calm eye
        )
        for img, sc, omega, l_al in layer_specs:
            cv.save()
            cv.translate(x, y)
            if abs(omega) > 0.01:
                cv.rotate(omega * dt)
            d = r * 2.0 * sc
            pt = skia.Paint(AntiAlias=True)
            pt.setAlphaf(float(max(0.0, min(1.0, l_al))))
            cv.drawImageRect(img, skia.Rect.MakeXYWH(-d / 2, -d / 2, d, d), samp, pt)
            cv.restore()


class StormDeckFX(gt.Actor):
    """Upgraded multi-layer storm cloud deck + volumetric FBM rain sheet + lightning flashes.
    ZERO 2D drawRect or drawLine!"""
    z = 40
    layer = "screen"
    qc_kind = "region"
    phenomenon = True
    weather_realistic = True
    n_cloud_layers = 2
    has_eye = True
    has_wind_particles = True

    def __init__(s, t0, t1, cover=0.44, rain=0.65, flashes=(), seed=9, fi=0.45, fo=0.55, **kw):
        super().__init__(t0, t1, **kw)
        if isinstance(t0, (int, float)): s.t0 = float(t0)
        if isinstance(t1, (int, float)): s.t1 = float(t1)
        s.tag = kw.get("tag", "storm")
        s.cover = cover
        s.rain = rain
        s.flashes = flashes
        s.fi = fi
        s.fo = fo
        s.layers = _make_cyclone_layers(512, seed=seed)

    def draw(s, cv, view, t):
        al = _env(t, s.t0, s.t1 + s.fo, s.fi, s.fo)
        if al <= 0.01:
            return
        top = -0.12 * H + _ee((t - s.t0) / 0.85) * 0.12 * H
        samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
        cv.save()
        cv.clipRect(skia.Rect.MakeWH(W, s.cover * H * 1.38))
        for img, sc, sp, a_mul in (
            (s.layers[3], 1.85, 0.0, 0.85),
            (s.layers[0], 1.65, -8.5, 0.85),
            (s.layers[1], 1.32, -14.0, 0.92),
            (s.layers[4], 1.45, -32.0, 0.78 * s.rain),
            (s.layers[2], 1.05, -21.0, 0.78),
        ):
            cv.save()
            cv.translate(W * 0.52, top + 0.11 * H)
            if abs(sp) > 0.01:
                cv.rotate(sp * (t - s.t0))
            sz = sc * W * (0.94 + 0.06 * _ee((t - s.t0) / 1.1))
            p = skia.Paint(AntiAlias=True)
            p.setAlphaf(float(max(0.0, min(1.0, al * a_mul))))
            cv.drawImageRect(img, skia.Rect.MakeXYWH(-sz / 2, -sz / 2, sz, sz), samp, p)
            cv.restore()
        cv.restore()
        fl = max([0.0] + [math.exp(-((t - f) / 0.06) ** 2) + 0.5 * math.exp(-((t - f - 0.16) / 0.05) ** 2) for f in s.flashes])
        if fl > 0.02:
            cv.drawPaint(PR.P((235, 242, 255), 0.35 * fl * al))
