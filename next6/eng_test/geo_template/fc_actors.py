"""fc_actors — reusable, parameterised on-map choreography actors for FlipCut GGT episodes.

Every actor here was extracted from a hand-written episode class (kourou-rocket v15) and generalised; with the kourou
parameters they draw bit-identical frames.  Rules baked in (checked by preflight's auto-discovered [no-2d-procedural-art]
AST gate): no drawRect/drawRRect/drawCircle/drawOval/drawLine/drawPolygon; vehicles are 3D PNG assets + FBM/sea-pixel
shaders from ggt_cinema_skills; geographic splines/fans may use drawPath (map choreography, not 2D art).

Shared conventions
  t0,t1     seconds (resolved by gt.Actor.bind; anchors allowed)
  fi,fo     fade in / out (envelope = ggt_fx._env(t, t0, t1+fo, fi, fo))
  bob       (amp_px, freq) gentle vertical float for labels/cards
  label     dict(text, x, y, size=44, fg, bg, border, pad_x=22, pad_y=10, delay=0.0, anim="spring"|"ee", dur=0.65,
                 gate=False (draw only after delay), until=None (stop after dt>=until), bob_k=1.0)  -> CS.draw_pill_label
  screen_px optional constant used by QC (only set when given)
Use `named("MyBeatFX", ShipVoyageFX, z=19, vehicle=True)` to give a beat its own class name (FOCUS keys, SFX, QC)."""
import math, numpy as np, skia
import gt, props as PR, ggt_kit as K, ggt_fx as FX, ggt_sprites as GS, svg_art as SA, ggt_cinema_skills as CS
from gt import W, clamp
from fc_geo import dest, sc as _sc, screen_path

# ------------------------------------------------------------------ helpers
def _ease(kind, x):
    return GS._spring(x) if kind == "spring" else GS._ee(clamp(x))

def draw_label(cv, lab, dt, bob, al, font):
    """pill label from a label dict (see module doc)."""
    if not lab: return
    if lab.get("gate") and not dt > lab.get("delay", 0.0): return
    if lab.get("until") is not None and not dt < lab["until"]: return
    if lab.get("anim", "spring") == "spring": k = GS._spring(dt - lab.get("delay", 0.0))
    else: k = GS._ee(clamp((dt - lab.get("delay", 0.0)) / lab.get("dur", 0.65)))
    CS.draw_pill_label(cv, lab["text"], lab["x"], lab["y"] + bob * lab.get("bob_k", 1.0), font,
                       tuple(lab.get("fg", (255, 255, 255))), tuple(lab.get("bg", (10, 18, 34))), tuple(lab.get("border", (255, 214, 45))),
                       al=al * k, pad_x=lab.get("pad_x", 22), pad_y=lab.get("pad_y", 10))

class FCActor(gt.Actor):
    """base: envelope, bob, label font, optional screen_px."""
    z = 18; qc_kind = "region"; wake = True; key = True; phenomenon = False
    def __init__(s, t0, t1, fi=0.15, fo=0.18, bob=(4.0, 3.0), label=None, screen_px=None, **kw):
        super().__init__(t0, t1, **kw)
        s.tag = kw.get("tag", type(s).__name__.lower()); s.fi = fi; s.fo = fo; s.bob = tuple(bob); s.label = label
        s.f_lab = GS._font("Fredoka", 700, label.get("size", 44)) if label else None
        if screen_px is not None:
            s.screen_px = (lambda view, t, _v=float(screen_px): _v)
    def env(s, t):
        al = FX._env(t, s.t0, s.t1 + s.fo, s.fi, s.fo)
        return 0.0 if (al <= 0.01 or t < s.t0) else al
    def bobv(s, dt): return s.bob[0] * math.sin(dt * s.bob[1])

def named(name, base, **class_attrs):
    """subclass `base` under a beat-specific class name (keeps FOCUS/ROLL_SHAPES/QC keys stable)."""
    return type(name, (base,), dict(class_attrs))

# ------------------------------------------------------------------ 1. sea voyage
class ShipVoyageFX(FCActor):
    """3D top-down container ship sailing a geo route: real-sea-pixel Kelvin V + FBM wake ribbon (CS), optional flag/logo
    card and a count-up number pinned to open water.
      route      list[(lon,lat)] (spline)
      dur        seconds for ph0 -> ph0+span of the route;  ph0=0.10, span=0.85
      ribbon     dict(back=0.40, gap=0.045, width=40.0, a=0.55)  FBM foam trail behind the ship
      card       dict(file, w, h, pad, x, y, rot=-2.5, k=1.3) logo_card_sticker (screen px)
      count      dict(value, fmt="{val:,} km", at=(lon,lat), delay=0.12, fade=0.30, ramp=0.45, size=62, col, outline=12.0, bob_k=0.5)"""
    z = 19; vehicle = True
    def __init__(s, t0, t1, route, dur=3.55, ph0=0.10, span=0.85, ribbon=None, card=None, count=None, ship_scale=1.0, **kw):
        kw.setdefault("bob", (4.0, 2.8)); super().__init__(t0, t1, **kw)
        s.path = list(route); s.dur = dur; s.ph0 = ph0; s.span = span; s.ship_scale = ship_scale
        s.ribbon = dict(dict(back=0.40, gap=0.045, width=40.0, a=0.55), **(ribbon or {}))
        s.card = card; s.count = count
        s.lg = CS.logo_card_sticker(card["file"], card["w"], card["h"], pad=card.get("pad", 7)) if card else None
        s.f_cnt = skia.Font(K._tf("Fredoka", 700), count.get("size", 62)) if count else None
    def qc_anchor(s, view, t):
        pm = skia.PathMeasure(screen_path(view, s.path), False); ph = clamp(s.ph0 + s.span * ((t - s.t0) / s.dur))
        pos, _ = pm.getPosTan(float(pm.getLength() * ph)); return float(pos.x()), float(pos.y())
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        dt = t - s.t0; bob = s.bobv(dt)
        if s.lg is not None:
            c = s.card
            SA.draw_img(cv, s.lg, c["x"], c["y"] + bob, scale=GS._spring(dt * c.get("k", 1.3)), rot_deg=c.get("rot", -2.5), al=al)
        pa = screen_path(view, s.path)
        pm = skia.PathMeasure(pa, False); L_p = pm.getLength()
        if L_p > 10:
            ph = clamp(s.ph0 + s.span * (dt / s.dur)); rb = s.ribbon
            CS.draw_ocean_wake_ribbon(cv, pa, max(0.0, ph - rb["back"]), max(0.0, ph - rb["gap"]), t, width=rb["width"], al=rb["a"] * al)
            pt = pm.getPosTan(float(L_p * ph))
            if pt:
                pos, tan = pt
                CS.draw_cargo_ship_topdown(cv, float(pos.x()), float(pos.y()), math.degrees(math.atan2(tan.y(), tan.x())), t, scale=s.ship_scale, al=al, wake=True)
            c = s.count
            if c and dt > c.get("delay", 0.12):
                k = gt.clamp((dt - c.get("delay", 0.12)) / c.get("fade", 0.30))
                val = int(round(c["value"] * FX._ee(gt.clamp(dt / c.get("ramp", 0.45)))))
                kx, ky = _sc(view, c["at"])
                GS._cstr(cv, c.get("fmt", "{val:,} km").format(val=val), kx, ky + bob * c.get("bob_k", 0.5), s.f_cnt,
                         tuple(c.get("col", (255, 230, 55))), al * k, outline_w=c.get("outline", 12.0))

# ------------------------------------------------------------------ 2. blocked trajectories
class BlockedTrajectoriesFX(FCActor):
    """Dashed red trajectories that grow out of an origin and get slammed with crimson X stamps (e.g. launches over cities).
      tracks  list of geo polylines;  stagger=0.25, grow=0.65, x_at=0.40, x_r=42.0, col=(255,65,55), width=9.5, dash=(22,14), speed=55"""
    z = 17
    def __init__(s, t0, t1, tracks, stagger=0.25, grow=0.65, x_at=0.40, x_r=42.0, col=(255, 65, 55), width=9.5, dash=(22, 14), speed=55.0, **kw):
        kw.setdefault("bob", (4.0, 3.2)); super().__init__(t0, t1, **kw)
        s.tracks = [list(tr) for tr in tracks]; s.stagger = stagger; s.grow = grow; s.x_at = x_at; s.x_r = x_r
        s.col = tuple(col); s.width = width; s.dash = list(dash); s.speed = speed
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        dt = t - s.t0; bob = s.bobv(dt); per = float(sum(s.dash))
        for idx, tr in enumerate(s.tracks):
            u = GS._ee(clamp((dt - idx * s.stagger) / s.grow))
            if u <= 0.02: continue
            pts = [_sc(view, p) for p in tr]
            pa = skia.Path(); pa.moveTo(*pts[0])
            for q in pts[1:]: pa.lineTo(*q)
            d_p = CS._st(s.col, 0.96 * al, s.width)
            d_p.setPathEffect(skia.DashPathEffect.Make(s.dash, (-dt * s.speed) % per))
            cv.drawPath(pa, CS._st((0, 0, 0), 0.55 * al, s.width + 5.5, 4))
            cv.drawPath(pa, d_p)
            if dt > s.x_at + idx * s.stagger:
                ux = GS._spring(dt - (s.x_at + idx * s.stagger)) * (1.0 + 0.05 * math.sin(dt * 5.5))
                hx, hy = pts[-1]
                CS.draw_red_x_stamp(cv, hx, hy, r=s.x_r * ux, al=al)
        draw_label(cv, s.label, dt, bob, al, s.f_lab)

# ------------------------------------------------------------------ 3. launch / approach corridor fan
class CorridorFan(FCActor):
    """Open-ocean azimuth wedge from an apex (launch window, flight corridor, shipping lane fan).
      apex (lon,lat), az centre bearing, half half-angle deg, r_km radius, open_dur, a_fill, col=(45,245,175)"""
    z = 9; phenomenon = True
    def __init__(s, t0, t1, apex, az=40.5, half=51.0, r_km=320.0, open_dur=0.75, a_fill=0.44, col=(45, 245, 175),
                 grad=(0.25, 0.96, 0.68), edge=(80, 250, 185), edge_dark=(0, 40, 60), **kw):
        kw.setdefault("fi", 0.18); kw.setdefault("fo", 0.20); kw.setdefault("bob", (4.5, 3.1)); super().__init__(t0, t1, **kw)
        s.ap = tuple(apex); s.az = az; s.hf = half; s.r = r_km; s.od = open_dur; s.af = a_fill; s.col = tuple(col)
        s.grad = tuple(grad); s.edge = tuple(edge); s.edge_dark = tuple(edge_dark)
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        dt = t - s.t0; bob = s.bobv(dt)
        u = FX._ee(gt.clamp(dt / s.od)); h = max(0.5, s.hf * u) * (1.0 + 0.015 * math.sin(dt * 3.5))
        ax, ay = _sc(view, s.ap); L = [dest(s.ap, s.az - h, d) for d in np.linspace(0, s.r, 12)]; Rr = [dest(s.ap, s.az + h, d) for d in np.linspace(0, s.r, 12)]
        arc = [dest(s.ap, s.az + h - 2 * h * k / 20, s.r) for k in range(21)]
        pa = skia.Path(); pa.moveTo(ax, ay)
        for p in Rr[1:] + arc + L[::-1]: pa.lineTo(*_sc(view, p))
        pa.close()
        far = _sc(view, dest(s.ap, s.az, s.r)); gr = s.grad
        g = skia.GradientShader.MakeLinear([(ax, ay), far], [skia.Color4f(gr[0], gr[1], gr[2], s.af * al), skia.Color4f(gr[0], gr[1], gr[2], 0.0)])
        cv.drawPath(pa, PR.P(s.col, 0.18 * al)); cv.drawPath(pa, PR.P(shader=g, a=1.0))
        for side in (L, Rr):
            pts_s = [_sc(view, p) for p in side]
            pe = skia.Path(); pe.moveTo(*pts_s[0])
            for q in pts_s[1:]: pe.lineTo(*q)
            cv.drawPath(pe, CS._st(s.edge_dark, 0.45 * al, 12, 6)); cv.drawPath(pe, CS._st(s.edge, 0.95 * al, 5.5))
        draw_label(cv, s.label, dt, bob, al, s.f_lab)

# ------------------------------------------------------------------ 4. glowing spline (equator, safe coast, border, river...)
class GlowSplineFX(FCActor):
    """Progressive glowing geo spline (draw-on with optional comet head) + optional pulsing halo + pill label.
      spline, col, core_w=7.0, glow_w=24.0, head=False, grow=0.65, halo=dict(col, a=0.28, pulse=0.08, freq=4.0, width=44.0, blur=14)"""
    def __init__(s, t0, t1, spline, col=(45, 245, 175), core_w=7.0, glow_w=24.0, head=False, grow=0.65, halo=None, **kw):
        kw.setdefault("bob", (5.0, 3.4)); super().__init__(t0, t1, **kw)
        s.spline = list(spline); s.col = tuple(col); s.core_w = core_w; s.glow_w = glow_w; s.head = head; s.grow = grow; s.halo = halo
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        dt = t - s.t0; u = GS._ee(clamp(dt / s.grow)); bob = s.bobv(dt)
        pa = screen_path(view, s.spline)
        if s.halo:
            hl = s.halo
            cv.drawPath(pa, CS._st(tuple(hl.get("col", s.col)), (hl.get("a", 0.28) + hl.get("pulse", 0.08) * math.sin(dt * hl.get("freq", 4.0))) * al * u,
                                   hl.get("width", 44.0), hl.get("blur", 14)))
        CS.draw_progressive_path(cv, pa, u, col=s.col, core_w=s.core_w, glow_w=s.glow_w, al=al, show_head=s.head)
        draw_label(cv, s.label, dt, bob, al, s.f_lab)

# ------------------------------------------------------------------ 5. launch sequence
class LaunchSequenceFX(FCActor):
    """3D launcher (CS.draw_falcon_rocket = Blender-baked Ariane PBR sprite + Mach-diamond plume) climbing a geo track,
    progressive exhaust trail, optional spent booster tumbling to sea with FBM splash rings, pill label.
      track, dur=7.2, trail=dict(lag=0.16, col=(255,175,50), core=6.0, glow=22.0, a=0.85), rocket_scale=1.0
      booster=dict(at=1.4, fall=1.2, pos=0.48, drift=(95,85), spin=220.0, splash_n=2, splash_r=(16,42), splash_a=0.88, splash_spin=35.0) | None"""
    z = 22; vehicle = True; phenomenon = True
    def __init__(s, t0, t1, track, dur=7.2, trail=None, rocket_scale=1.0, booster=None, **kw):
        kw.setdefault("fo", 0.20); kw.setdefault("bob", (4.5, 3.2)); super().__init__(t0, t1, **kw)
        s.path = list(track); s.dur = dur; s.rocket_scale = rocket_scale
        s.trail = dict(dict(lag=0.16, col=(255, 175, 50), core=6.0, glow=22.0, a=0.85), **(trail or {}))
        s.booster = None if booster is False else dict(dict(at=1.4, fall=1.2, pos=0.48, drift=(95.0, 85.0), spin=220.0, splash_n=2,
                                                          splash_r=(16.0, 42.0), splash_a=0.88, splash_spin=35.0), **(booster or {}))
    def qc_anchor(s, view, t):
        pm = skia.PathMeasure(screen_path(view, s.path), False); u = GS._ee(clamp((t - s.t0) / s.dur))
        pos, _ = pm.getPosTan(float(pm.getLength() * u)); return float(pos.x()), float(pos.y())
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        dt = t - s.t0; u = GS._ee(clamp(dt / s.dur)); bob = s.bobv(dt); tr = s.trail
        pa = screen_path(view, s.path)
        CS.draw_progressive_path(cv, pa, max(0.0, u - tr["lag"]), col=tuple(tr["col"]), core_w=tr["core"], glow_w=tr["glow"], al=tr["a"] * al, show_head=False)
        pm = skia.PathMeasure(pa, False); L_p = pm.getLength()
        if L_p > 10:
            pt = pm.getPosTan(float(L_p * u))
            if pt:
                pos, tan = pt
                CS.draw_falcon_rocket(cv, float(pos.x()), float(pos.y()), math.degrees(math.atan2(tan.y(), tan.x())), t, scale=s.rocket_scale, al=al)
            b = s.booster
            if b and dt > b["at"]:
                u_st = clamp((dt - b["at"]) / b["fall"])
                pt_s = pm.getPosTan(float(L_p * b["pos"]))
                if pt_s:
                    ps, _ = pt_s
                    sx, sy = float(ps.x()) + b["drift"][0] * u_st, float(ps.y()) + b["drift"][1] * u_st
                    CS.draw_stage_booster(cv, sx, sy, dt * b["spin"], al=al)
                    for r_i in range(b["splash_n"]):
                        rk = clamp(u_st * 1.2 - r_i * 0.25)
                        if 0 < rk < 1:
                            CS.draw_ocean_splash_foam(cv, sx, sy, radius=b["splash_r"][0] + b["splash_r"][1] * rk, al=b["splash_a"] * al * (1.0 - rk), rot_deg=dt * b["splash_spin"] + r_i * 90.0)
        draw_label(cv, s.label, dt, bob, al, s.f_lab)

# ------------------------------------------------------------------ 6. the ONE archival photo + 3D satellites
class PhotoCalloutFX(FCActor):
    """The episode's single archival photo (die-cut sticker in a clear screen zone) + pill caption + optional 3D satellites
    on the map.  photo=dict(file, w, h, x, y, circle=False, rim=8, rot=-2.0); sats=dict(points=[(lon,lat)..], scale=1.32,
    stagger=0.15, amp=5.0, freq=3.0) | None.  Label uses the photo's spring (anim="spring", delay=0)."""
    z = 24; phenomenon = True
    def __init__(s, t0, t1, photo, sats=None, **kw):
        kw.setdefault("bob", (4.5, 3.0)); super().__init__(t0, t1, **kw)
        s.photo = photo; s.sats = sats
        s.im = CS.archival_sticker(photo["file"], photo["w"], photo["h"], circle=photo.get("circle", False), rim_px=photo.get("rim", 8))
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        dt = t - s.t0; u = GS._spring(dt); bob = s.bobv(dt); p = s.photo
        SA.draw_img(cv, s.im, p["x"], p["y"] + bob, scale=u, rot_deg=p.get("rot", -2.0), al=al)
        draw_label(cv, s.label, dt, bob, al, s.f_lab)
        if s.sats:
            st = s.sats
            for idx, sp in enumerate(st["points"]):
                sx, sy = _sc(view, sp)
                CS.draw_starlink_sat(cv, sx, sy + math.sin(dt * st.get("freq", 3.0) + idx) * st.get("amp", 5.0), 0.0, t, idx=idx,
                                     scale=st.get("scale", 1.32) * GS._spring(dt - st.get("stagger", 0.15) * idx), al=al)

# ------------------------------------------------------------------ 7. payoff: several routes drawn on together
class PayoffRoutesFX(FCActor):
    """Final payoff: several progressive geo routes drawn in sequence over the wide view + pill label.
      routes = [dict(spline, col, core=6.5, glow=20.0, head=False, delay=0.0, dur=0.65, min_u=None)]
      env_dur: ease duration for the label (anim "ee")"""
    z = 15; key = False
    def __init__(s, t0, t1, routes, **kw):
        kw.setdefault("fo", 0.20); kw.setdefault("bob", (4.0, 3.0)); super().__init__(t0, t1, **kw)
        s.routes = [dict(r, spline=list(r["spline"])) for r in routes]
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        dt = t - s.t0; bob = s.bobv(dt)
        for r in s.routes:
            if r.get("delay", 0.0): u = GS._ee(clamp((dt - r["delay"]) / r.get("dur", 0.65)))
            else: u = GS._ee(clamp(dt / r.get("dur", 0.65)))
            if r.get("min_u") is not None and not u > r["min_u"]: continue
            CS.draw_progressive_path(cv, screen_path(view, r["spline"]), u, col=tuple(r["col"]), core_w=r.get("core", 6.5), glow_w=r.get("glow", 20.0), al=al, show_head=r.get("head", False))
        draw_label(cv, s.label, dt, bob, al, s.f_lab)

REGISTRY = {c.__name__: c for c in (ShipVoyageFX, BlockedTrajectoriesFX, CorridorFan, GlowSplineFX, LaunchSequenceFX, PhotoCalloutFX, PayoffRoutesFX)}
