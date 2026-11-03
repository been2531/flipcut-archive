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
import math, os, numpy as np, skia
import gt, props as PR, ggt_kit as K, ggt_fx as FX, ggt_sprites as GS, svg_art as SA, ggt_cinema_skills as CS
from gt import W, H, M, clamp
from fc_geo import dest, sc as _sc, screen_path
import fc_hero as HR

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
    globe_fn = None   # set by fc_spec for actors with globe=True: t -> curvature g (screen-layer actors then follow the curved globe)
    def P(s, view, t, p):
        g = s.globe_fn(t) if s.globe_fn else 0.0
        if g > 0.01: return K.globe_point(view, g, p[0], p[1])
        return _sc(view, p)
    def spath(s, view, t, pts):
        if not s.globe_fn: return screen_path(view, pts)
        q = [s.P(view, t, p) for p in pts]; pa = skia.Path(); pa.moveTo(*q[0])
        for z in q[1:]: pa.lineTo(*z)
        return pa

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
    shows = {"ship"}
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
        dt = t - s.t0; bob = s.bobv(dt); per = float(sum(s.dash)); ends = []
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
            ends.append((idx, pts[-1]))
        # (t703u "X 표시도 겹쳐서 2번 할 이유가 잘 안보인다") tracks that end at the SAME spot (stamps would stack) share ONE X; separate X marks stay: it lands at their mean end point,
        # timed on the LAST track of the group (when the blockage is complete); separate ends keep their own X
        groups = []
        for idx, (hx, hy) in ends:
            g = next((g for g in groups if math.hypot(hx - g["x"], hy - g["y"]) < 1.5 * s.x_r), None)
            if g: g["pts"].append((hx, hy)); g["idx"] = max(g["idx"], idx); g["x"] = sum(p[0] for p in g["pts"]) / len(g["pts"]); g["y"] = sum(p[1] for p in g["pts"]) / len(g["pts"])
            else: groups.append(dict(x=hx, y=hy, idx=idx, pts=[(hx, hy)]))
        for g in groups:
            tx = s.x_at + g["idx"] * s.stagger
            if dt > tx:
                ux = GS._spring(dt - tx) * (1.0 + 0.05 * math.sin(dt * 5.5))
                CS.draw_red_x_stamp(cv, g["x"], g["y"], r=s.x_r * ux, al=al)
        draw_label(cv, s.label, dt, bob, al, s.f_lab)

# ------------------------------------------------------------------ 3. launch / approach corridor fan
class CorridorFan(FCActor):
    """Open-ocean azimuth wedge from an apex (launch window, flight corridor, shipping lane fan).
      apex (lon,lat), az centre bearing, half half-angle deg, r_km radius, open_dur, a_fill, col=(45,245,175)"""
    z = 9; phenomenon = True
    def __init__(s, t0, t1, apex, az=40.5, half=51.0, r_km=320.0, open_dur=0.75, a_fill=0.44, col=(45, 245, 175),
                 grad=(0.25, 0.96, 0.68), edge=(80, 250, 185), edge_dark=(0, 40, 60), sweep=None, rays=None, **kw):
        kw.setdefault("fi", 0.18); kw.setdefault("fo", 0.20); kw.setdefault("bob", (4.5, 3.1)); super().__init__(t0, t1, **kw)
        s.ap = tuple(apex); s.az = az; s.hf = half; s.r = r_km; s.od = open_dur; s.af = a_fill; s.col = tuple(col)
        s.grad = tuple(grad); s.edge = tuple(edge); s.edge_dark = tuple(edge_dark)
        s.sweep = sweep   # dict(period=1.6, width=7.0, a=0.55): radar-style beam sweeping across the open wedge
        s.rays = rays     # dict(n=5, dash=(26,18), speed=90, w=4.0, a=0.75): launch azimuths flowing outward over the sea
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
        if s.rays and u > 0.2:
            ry = s.rays; n = ry.get("n", 5); per = float(sum(ry.get("dash", (26, 18))))
            for i in range(n):
                b = s.az - h + 2 * h * (i + 0.5) / n; pts = [_sc(view, dest(s.ap, b, d)) for d in np.linspace(0, s.r * 0.97 * u, 10)]
                pr = skia.Path(); pr.moveTo(*pts[0])
                for q in pts[1:]: pr.lineTo(*q)
                pd = CS._st((235, 255, 245), ry.get("a", 0.75) * al, ry.get("w", 4.0)); pd.setPathEffect(skia.DashPathEffect.Make(list(ry.get("dash", (26, 18))), (-dt * ry.get("speed", 90.0)) % per))
                cv.drawPath(pr, pd)
        if s.sweep and u > 0.6:
            sw = s.sweep; c = (dt / sw.get("period", 1.6)) % 1.0; b0 = s.az - h + 2 * h * GS._ee(c if int(dt / sw.get("period", 1.6)) % 2 == 0 else 1 - c)
            bw = sw.get("width", 7.0); arc2 = [dest(s.ap, b0 - bw + 2 * bw * k / 8, s.r) for k in range(9)]
            pb = skia.Path(); pb.moveTo(ax, ay)
            for p_ in arc2: pb.lineTo(*_sc(view, p_))
            pb.close(); fb = _sc(view, dest(s.ap, b0, s.r))
            gb = skia.GradientShader.MakeLinear([(ax, ay), fb], [skia.Color4f(1, 1, 1, sw.get("a", 0.55) * al), skia.Color4f(0.6, 1, 0.85, 0.05 * al)])
            cv.drawPath(pb, PR.P(shader=gb, a=1.0))
        draw_label(cv, s.label, dt, bob, al, s.f_lab)

# ------------------------------------------------------------------ 4. glowing spline (equator, safe coast, border, river...)
class GlowSplineFX(FCActor):
    """Progressive glowing geo spline (draw-on with optional comet head) + optional pulsing halo + pill label.
      spline, col, core_w=7.0, glow_w=24.0, head=False, grow=0.65, halo=dict(col, a=0.28, pulse=0.08, freq=4.0, width=44.0, blur=14)"""
    def __init__(s, t0, t1, spline, col=(45, 245, 175), core_w=7.0, glow_w=24.0, head=False, grow=0.65, halo=None, sweep=None, **kw):
        kw.setdefault("bob", (5.0, 3.4)); super().__init__(t0, t1, **kw)
        s.spline = list(spline); s.col = tuple(col); s.core_w = core_w; s.glow_w = glow_w; s.head = head; s.grow = grow; s.halo = halo
        s.sweep = sweep   # dict(period=1.1, len=0.18, n=2, col=(255,255,255), w=16.0, a=0.95): bright comets travelling the line (rotation / flow)
    def _gap_clip_rect(s, view, t, label_rect=None):
        """Union label pill + any map text (BigNum, etc.) overlapping this spline for glow clipping."""
        rects = []
        if label_rect is not None:
            rects.append(label_rect)
        elif s.label and isinstance(s.label, dict) and s.label.get("text"):
            lr = s._label_gap_rect(view, t)
            if lr is not None:
                rects.append(lr)
        ep = getattr(s, "_render_ep", None)
        if ep is not None and getattr(s, "spline", None):
            try:
                from fc_layout import _intersects, _spline_obstacle_box, _text_box
                import fc_keepout as KO

                sb = _spline_obstacle_box(s, ep, view, t)
                if sb:
                    for a in ep.actors:
                        if a is s or not (float(a.t0) <= t <= float(a.t1)):
                            continue
                        if KO.kind(a) != "text" and type(a).__name__ not in ("BigNum",):
                            continue
                        tb = _text_box(a, view, t, getattr(a, "off", (0, 0)) or (0, 0))
                        if tb and _intersects(tb, sb):
                            rects.append(skia.Rect.Make(*tb))
            except Exception:
                pass
        if not rects:
            return None
        pad = 40.0 if str(getattr(s, "tag", "")).lower() in ("date_line", "gap", "gapfx") else 28.0
        x0 = min(r.left() for r in rects) - pad
        y0 = min(r.top() for r in rects) - pad
        x1 = max(r.right() for r in rects) + pad
        y1 = max(r.bottom() for r in rects) + pad
        return skia.Rect.Make(x0, y0, x1, y1)

    def _label_gap_rect(s, view, t, lab=None):
        lab = lab if lab is not None else s.label
        if not (lab and isinstance(lab, dict) and lab.get("text")):
            return None
        try:
            import ggt_kit as K
            sz = float(lab.get("size", 44))
            f = skia.Font(K._tf("Fredoka", 700), sz)
            from fc_constants import lean_map_labels
            if lean_map_labels():
                import fc_lean_label as LL
                return skia.Rect.Make(*LL.text_bounds_cx_cy(f, lab["text"], float(lab.get("x", W / 2)), float(lab.get("y", H / 2))))
            tw = f.measureText(lab["text"])
            return skia.Rect.Make(float(lab.get("x", 0)) - tw / 2 - 20, float(lab.get("y", 0)) - sz, float(lab.get("x", 0)) + tw / 2 + 20, float(lab.get("y", 0)) + sz)
        except Exception:
            return None
    def _draw_spline_glow(s, cv, view, t, al, gap_rect=None):
        dt = t - s.t0; u = GS._ee(clamp(dt / s.grow))
        pa = s.spath(view, t, s.spline)
        if gap_rect is not None:
            cv.save()
            clip = skia.Path()
            clip.addRect(gap_rect)
            cv.clipPath(clip, skia.ClipOp.kDifference, doAntiAlias=True)
        if s.halo:
            hl = s.halo
            pa_h = pa
            if u < 0.999:   # t702u: halo/sweep only on the grown part (no glow running ahead of the growing line)
                _pmh = skia.PathMeasure(pa, False); pa_h = skia.Path(); _pmh.getSegment(0.0, float(_pmh.getLength() * u), pa_h, True)
            cv.drawPath(pa_h, CS._st(tuple(hl.get("col", s.col)), (hl.get("a", 0.28) + hl.get("pulse", 0.08) * math.sin(dt * hl.get("freq", 4.0))) * al * u,
                                   hl.get("width", 44.0), hl.get("blur", 14)))
        CS.draw_progressive_path(cv, pa, u, col=s.col, core_w=s.core_w, glow_w=s.glow_w, al=al, show_head=s.head)
        if s.sweep and u > 0.3:
            sw = s.sweep; pm = skia.PathMeasure(pa, False); L = pm.getLength()
            for k in range(sw.get("n", 2)):
                c = (((dt / sw.get("period", 1.1)) + k / sw.get("n", 2)) % 1.0) * u; ln = sw.get("len", 0.18)
                q = skia.Path(); pm.getSegment(float(L * max(0.0, c - ln)), float(L * c), q, True)
                cv.drawPath(q, CS._st(tuple(sw.get("col", (255, 255, 255))), 0.55 * al, sw.get("w", 16.0) * 2.2, sw.get("w", 16.0)))
                cv.drawPath(q, CS._st(tuple(sw.get("col", (255, 255, 255))), sw.get("a", 0.95) * al, sw.get("w", 16.0) * 0.45))
        if gap_rect is not None:
            cv.restore()
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        dt = t - s.t0; bob = s.bobv(dt)
        gap_rect = None
        if s.label and isinstance(s.label, dict) and s.label.get("text"):
            draw_label(cv, s.label, dt, bob, al, s.f_lab)
            gap_rect = s._label_gap_rect(view, t)
        s._draw_spline_glow(cv, view, t, al, gap_rect=s._gap_clip_rect(view, t, gap_rect))

# ------------------------------------------------------------------ 5. launch sequence
class LaunchSequenceFX(FCActor):
    """3D launcher (CS.draw_falcon_rocket = Blender-baked Ariane PBR sprite + Mach-diamond plume) climbing a geo track,
    progressive exhaust trail, optional spent booster tumbling to sea with FBM splash rings, pill label.
      track, dur=7.2, trail=dict(lag=0.16, col=(255,175,50), core=6.0, glow=22.0, a=0.85), rocket_scale=1.0
      booster=dict(at=1.4, fall=1.2, pos=0.48, drift=(95,85), spin=220.0, splash_n=2, splash_r=(16,42), splash_a=0.88, splash_spin=35.0) | None"""
    shows = {"rocket", "stage"}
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
    def __init__(s, t0, t1, routes, riders=None, nodes=None, **kw):
        kw.setdefault("fo", 0.20); kw.setdefault("bob", (4.0, 3.0)); super().__init__(t0, t1, **kw)
        s.routes = [dict(r, spline=list(r["spline"])) for r in routes]
        s.riders = [dict(r, spline=list(r["spline"])) for r in (riders or [])]   # [dict(spline, file, px, dur, delay=0, glow=(r,g,b), loop=False)] 3D sprites travelling the routes
        s.nodes = list(nodes or [])                                              # [dict(at, col, r=46)] pulsing glow nodes (endpoints)
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        dt = t - s.t0; bob = s.bobv(dt)
        for r in s.routes:
            if r.get("delay", 0.0): u = GS._ee(clamp((dt - r["delay"]) / r.get("dur", 0.65)))
            else: u = GS._ee(clamp(dt / r.get("dur", 0.65)))
            if r.get("min_u") is not None and not u > r["min_u"]: continue
            CS.draw_progressive_path(cv, screen_path(view, r["spline"]), u, col=tuple(r["col"]), core_w=r.get("core", 6.5), glow_w=r.get("glow", 20.0), al=al, show_head=r.get("head", False))
        for n_ in s.nodes:
            x, y = _sc(view, n_["at"]); pu = 0.75 + 0.25 * math.sin(dt * 4.2 + x * 0.01)
            glow_dot(cv, x, y, n_.get("r", 46.0) * pu, tuple(n_.get("col", (255, 214, 45))), al * min(1.0, dt / 0.4))
        for r in s.riders:
            u = clamp((dt - r.get("delay", 0.0)) / r.get("dur", 2.0))
            ra = 1.0
            if r.get("loop"):   # t686u: looping traffic sails at constant speed and fades at the route ends (no ease stop/zip, no pop)
                u = ((dt - r.get("delay", 0.0)) / r.get("dur", 2.0)) % 1.0; ra = clamp(u / 0.08) * clamp((1.0 - u) / 0.08)
            if dt < r.get("delay", 0.0): continue
            pm = skia.PathMeasure(screen_path(view, r["spline"]), False); L = pm.getLength(); pt = pm.getPosTan(float(L * (u if r.get("loop") else GS._ee(u))))
            al_r = al * ra
            if not pt: continue
            pos, tan = pt; x, y = float(pos.x()), float(pos.y())
            if al_r < 0.01: continue
            if r.get("glow"): glow_dot(cv, x, y, r["px"] * 0.55, tuple(r["glow"]), 0.55 * al_r)
            if r.get("plume"): plume(cv, x, y, math.degrees(math.atan2(tan.y(), tan.x())), r["px"], dt, al_r)
            HR.sprite(cv, r["file"], x, y, r["px"], math.degrees(math.atan2(tan.y(), tan.x())) + r.get("ang_off", 0.0), al_r)
        draw_label(cv, s.label, dt, bob, al, s.f_lab)



# ================================================================== hero-scale actors (lessons L012-L015: hero 3D assets read big)
_TEX = {}
def _glow_img():
    return CS._get_fx_textures()[4]
def glow_dot(cv, x, y, r, col, al):
    """soft additive-looking optical glow (shader texture, tinted) - no 2D circle primitive."""
    if al <= 0.01 or r <= 1: return
    im = _glow_img(); p = skia.Paint(AntiAlias=True); p.setAlphaf(float(min(1.0, al)))
    p.setColorFilter(skia.ColorFilters.Blend(skia.Color(*col), skia.BlendMode.kSrcIn))
    cv.drawImageRect(im, skia.Rect.MakeXYWH(x - r, y - r, 2 * r, 2 * r), skia.SamplingOptions(skia.FilterMode.kLinear), p)

def _smoke_frames():
    """8 frames of a billowing FBM launch-pad smoke/steam cloud (256x256): white-grey puffs, warm under-light near the core."""
    if "smoke" in _TEX: return _TEX["smoke"]
    import weather_fx as WFX
    n1 = WFX._fbm((256, 512), 6, 401); n2 = WFX._fbm((256, 512), 5, 433)
    yy, xx = np.mgrid[-1:1:256j, -1:1:256j].astype(np.float32); rr = np.hypot(xx, yy); th = np.arctan2(yy, xx)
    fr = []
    for k in range(8):
        a1 = n1[:, (np.arange(256) + k * 9) % 512]; a2 = n2[:, (np.arange(256) + 512 - k * 13) % 512]
        r_w = rr * (1.0 + 0.35 * (a1 - 0.5)) + 0.08 * np.sin(5 * th + k * 0.6) * rr
        puff = np.clip(1.0 - r_w / 0.92, 0, 1) ** 0.75 * np.clip((0.35 + 0.9 * a2), 0, 1.2)
        a = np.clip(puff * 1.25, 0, 1)
        lum = 175 + 70 * np.clip(a2 * 1.2, 0, 1) - 40 * np.clip(rr, 0, 1)
        warm = np.exp(-(rr / 0.28) ** 2) * 0.8
        rgb = np.dstack([lum + 60 * warm, lum + 25 * warm, lum - 25 * warm])
        fr.append(skia.Image.fromarray(np.ascontiguousarray(np.dstack([np.clip(rgb, 0, 255), a * 235]).astype(np.uint8)), colorType=skia.kRGBA_8888_ColorType))
    _TEX["smoke"] = fr; return fr

def smoke(cv, x, y, r, t, al, rot=0.0):
    if al <= 0.01 or r <= 2: return
    im = _smoke_frames()[int(t * 9) % 8]; p = skia.Paint(AntiAlias=True); p.setAlphaf(float(min(1.0, al)))
    cv.save(); cv.translate(x, y); cv.rotate(rot); cv.drawImageRect(im, skia.Rect.MakeXYWH(-r, -r, 2 * r, 2 * r), skia.SamplingOptions(skia.FilterMode.kLinear), p); cv.restore()

def plume(cv, x, y, ang, len_px, t, al, n=3):
    """Mach-diamond plasma jets (CS FBM texture) behind a rocket body of on-screen length len_px (nose +X); n=3 core+2 SRB, 1 core."""
    fr = CS._plasma_plume_frames()[int((t * 18.0) % 8)]; fl = 0.92 + 0.10 * math.sin(t * 41.0) + 0.05 * math.cos(t * 77.0)
    k = len_px / 172.0; hl, hw = 86.0, 17.5
    cv.save(); cv.translate(x, y); cv.rotate(ang); cv.scale(k, k)
    p = skia.Paint(AntiAlias=True); p.setAlphaf(float(min(1.0, al))); samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    jets = ((-hw * 0.62, 150.0, 34.0), (hw * 0.62, 150.0, 34.0), (0.0, 190.0, 44.0)) if n == 3 else ((0.0, 165.0, 34.0),)
    for oy, ln, wd in jets:
        L = ln * fl; cv.drawImageRect(fr, skia.Rect.MakeXYWH(-hl + 3.0 - L, oy - wd / 2.0, L, wd), samp, p)
    pa = skia.Paint(AntiAlias=True, BlendMode=skia.BlendMode.kPlus); pa.setAlphaf(float(min(1.0, al * 0.55)))   # additive hot core
    for oy, ln, wd in jets:
        L = ln * 0.55 * fl; cv.drawImageRect(fr, skia.Rect.MakeXYWH(-hl + 3.0 - L, oy - wd * 0.3, L, wd * 0.6), samp, pa)
    cv.restore()
    a = math.radians(ang); nx, ny = x - math.cos(a) * len_px * 0.5, y - math.sin(a) * len_px * 0.5      # nozzle bloom
    glow_dot(cv, nx, ny, len_px * 0.30 * fl, (255, 236, 190), al * 0.85)

def _pchip(keys):
    from scipy.interpolate import PchipInterpolator
    ks = sorted(keys); f = PchipInterpolator([k[0] for k in ks], [k[1] for k in ks], extrapolate=False)
    return lambda x: float(f(min(max(x, ks[0][0]), ks[-1][0])))


# ---------------------------------------------------------------- photoreal hero water (lesson L022, t682u): photo plates + live displacement
_PH = {}
def photo_img(f):
    """hero_lib photo / matte -> skia.Image (cached)."""
    if f not in _PH:
        from PIL import Image as _I
        a = np.asarray(_I.open(HR._path(f)).convert("RGBA")).copy()
        im = skia.Image.fromarray(a, colorType=skia.kRGBA_8888_ColorType)
        try: im = im.withDefaultMipmaps()   # perf (t687u): build mip levels once, not on every mipmapped draw
        except Exception: pass
        _PH[f] = im
    return _PH[f]
def _noise_field(n=256, seed=9):
    """tileable smooth vector noise (RG, 128 = no shift) for skia DisplacementMap, cached; returned twice-tiled for scrolling."""
    k = ("nf", n, seed)
    if k not in _PH:
        rng = np.random.default_rng(seed); fx = np.fft.fftfreq(n)[None, :]; fy = np.fft.fftfreq(n)[:, None]; kk = np.sqrt(fx ** 2 + fy ** 2) + 1e-4
        ch = []
        for _ in range(2):
            sp = (kk ** -1.6) * np.exp(-(kk * n / 22.0) ** 2) * (kk * n > 1.5)
            h = np.real(np.fft.ifft2(sp * (rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n))))); h = h / (np.abs(h).max() + 1e-9)
            ch.append(np.clip(128 + 120 * h, 0, 255).astype(np.uint8))
        arr = np.dstack([ch[0], ch[1], np.full((n, n), 128, np.uint8), np.full((n, n), 255, np.uint8)])
        _PH[k] = np.tile(arr, (2, 2, 1))
    return _PH[k]
def disp_filter(t, rect, scale_px, speed=(0.0, 0.0), seed=9, n=256, off=None):
    """animated DisplacementMap: smooth noise scrolled by speed (noise px/s) mapped onto rect (local coords); off=(ox, oy) noise px
    overrides the time scroll (t687u: turbulence locked to distance travelled, not wall time)."""
    big = _noise_field(n, seed)
    if off is not None: ox = int(off[0]) % n; oy = int(off[1]) % n
    else: ox = int(t * speed[0]) % n; oy = int(t * speed[1]) % n
    win = np.ascontiguousarray(big[oy:oy + n, ox:ox + n]); im = skia.Image.fromarray(win, colorType=skia.kRGBA_8888_ColorType)
    src = skia.ImageFilters.Image(im, skia.Rect(0, 0, n, n), rect, skia.SamplingOptions(skia.FilterMode.kLinear))
    return skia.ImageFilters.DisplacementMap(skia.ColorChannel.kR, skia.ColorChannel.kG, float(scale_px), src, skia.ImageFilters.Offset(0.0, 0.0))
def refract_region(cv, cx, cy, rx, ry, ang, t, amt, speed=(0.0, -26.0)):
    """refraction/displacement of the ALREADY DRAWN sea inside a feathered ellipse (backdrop DisplacementMap)."""
    a_ = math.radians(ang); ex = math.hypot(rx * math.cos(a_), ry * math.sin(a_)) * 1.05; ey = math.hypot(rx * math.sin(a_), ry * math.cos(a_)) * 1.05
    rect = skia.Rect(max(cx - ex, -8.0), max(cy - ey, -8.0), min(cx + ex, W + 8.0), min(cy + ey, H + 8.0))   # perf: rotated-ellipse bbox, clipped to screen
    if rect.isEmpty(): return
    bd = disp_filter(t, rect, amt, speed, seed=13); rec = skia.Canvas.SaveLayerRec(rect, None, bd, 0); cv.saveLayer(rec)   # keep bd alive
    cv.save(); cv.translate(cx, cy); cv.rotate(ang); cv.scale(rx / max(ry, 1e-3), 1.0)
    sh = skia.GradientShader.MakeRadial(skia.Point(0, 0), float(ry), [skia.Color4f(0, 0, 0, 1), skia.Color4f(0, 0, 0, 1), skia.Color4f(0, 0, 0, 0)], [0.0, 0.55, 1.0])
    cv.drawPaint(skia.Paint(Shader=sh, BlendMode=skia.BlendMode.kDstIn)); cv.restore(); cv.restore()
def _xmask(cv, x0, x1, keep_left):
    """dstIn horizontal ramp in local coords: keep_left -> opaque left of x0 fading out by x1, else the complement."""
    c = [skia.Color4f(0, 0, 0, 1), skia.Color4f(0, 0, 0, 0)] if keep_left else [skia.Color4f(0, 0, 0, 0), skia.Color4f(0, 0, 0, 1)]
    sh = skia.GradientShader.MakeLinear([skia.Point(x0, 0), skia.Point(x1, 0)], c)
    cv.drawPaint(skia.Paint(Shader=sh, BlendMode=skia.BlendMode.kDstIn))
def photo_wake(cv, x, y, ang, L, t, al, file="wake_photoreal_matte.png", length=2.9, apex=0.53, cy=0.52, flow=0.55, boil=0.018):
    """real aerial wake plate (Kelvin arms + turquoise propeller wash, matted, arms pinched into a bow collar) attached to a ship of
    on-screen length L (bow +X at local x=+L/2).  Foam streams aft: two flow phases cross-faded, foam boils via animated
    displacement; the bow part stays locked to the hull."""
    im = photo_img(file); Ww = length * L; Hw = Ww * im.height() / im.width(); x0 = apex * L - Ww; y0 = -cy * Hw
    dst = lambda dx: skia.Rect.MakeXYWH(x0 - dx, y0, Ww, Hw); samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    cv.save(); cv.translate(float(x), float(y)); cv.rotate(float(ang))
    lay = skia.Rect.MakeXYWH(x0 - 0.1 * Ww, y0, Ww * 1.2, Hw)
    D = 0.045 * Ww; ph = (t * flow) % 1.0
    lp = skia.Paint(ImageFilter=disp_filter(t, lay, boil * L, speed=(-38.0, 6.0), seed=21)); cv.saveLayer(lay, lp)
    for q in (ph, (ph + 0.5) % 1.0):
        w = 1.0 - abs(2.0 * q - 1.0)
        if w > 0.01: cv.drawImageRect(im, dst(q * D), samp, skia.Paint(Alphaf=float(al * w)))
    _xmask(cv, -0.05 * L, 0.30 * L, True); _plate_edges(cv, x0, y0, Ww, Hw, L); cv.restore()
    cv.saveLayer(lay, None); cv.drawImageRect(im, dst(0.0), samp, skia.Paint(Alphaf=float(al))); _xmask(cv, -0.05 * L, 0.30 * L, False); _plate_edges(cv, x0, y0, Ww, Hw, L); cv.restore()
    cv.restore()
_WS = {}
def _wake_slices(file, n=3, w_frac=0.07, xs=(0.40, 0.47, 0.54)):
    """(t687u) trail stamps: n full-height column slices of the wake plate (birth columns just aft of the stern), left/right edges
    feathered (cosine) so overlapping stamps blend seamlessly.  Returns [(skia.Image, x_frac_of_plate)]."""
    k = (file, n, w_frac, xs)
    if k in _WS: return _WS[k]
    from PIL import Image as _I
    a = np.asarray(_I.open(HR._path(file)).convert("RGBA")).astype(np.float32); H_, W_ = a.shape[:2]; w = max(8, int(W_ * w_frac)); out = []
    for xf in xs[:n]:
        c = int(W_ * xf); sl = a[:, max(0, c - w // 2): c + w // 2].copy(); ww = sl.shape[1]
        f = 0.5 - 0.5 * np.cos(np.linspace(0, 2 * np.pi, ww)); sl[..., 3] *= f[None, :]
        out.append((skia.Image.fromarray(np.ascontiguousarray(sl.clip(0, 255).astype(np.uint8)), colorType=skia.kRGBA_8888_ColorType), xf))
    _WS[k] = out; return out
_SUN_SPRITE = None   # set by fc_truefleet (sun_sprite: one world-fixed sun direction for every ship's cast shadow, t703u)
def coupled_wake(cv, pm, L_p, u, du, x, y, ang, L, t, al, file="wake_photoreal_matte.png", length=2.9, apex=0.53, cy=0.52, boil=0.018,
                 trail=3.6, tan_half=0.25, near=1.05, scale_f=1.0, **_):
    """(t687u "배가 크게 보일 때 항적이 배의 움직임과 어색해") physically coupled wake for a hull of screen length L travelling a path:
      * near field (bow collar .. just aft of the stern) = the real wake plate rigidly locked to the hull (Kelvin pattern is stationary in
        the ship frame), no texture sliding; foam boil is a displacement whose noise offset is tied to DISTANCE TRAVELLED (u), so the
        turbulence moves at ship speed, not at a wall-clock rate
      * far field = foam stamps laid down in WORLD space at fixed route positions u_k = k*du behind the ship: each stamp is placed and
        rotated on the path tangent AT ITS OWN POSITION (so the trail follows turns instead of swinging with the hull), its V half-width
        grows with distance from the bow (Kelvin ~tan_half), and it decays with distance (trail ship-lengths).  Zoom only rescales.
    pm/L_p: screen PathMeasure + length of the route; u: ship progress (0..1); du: stamp spacing in route fraction (fixed per actor)."""
    im = photo_img(file); Ww = length * L; Hw = Ww * im.height() / im.width(); x0 = apex * L - Ww; y0 = -cy * Hw
    samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    Lu = L / max(1.0, L_p)                                                     # ship length in route fraction (current zoom)
    # ---- far field: world-anchored stamps (drawn first, under the near plate)
    sl = _wake_slices(file)
    # (t703u readable scale) the hull may be drawn scale_f x its true size in wide shots; the far trail spans the DRAWN hull lengths, so the
    # world-anchored stamp grid is decimated by octaves (multiples of the fixed du stay world-locked) and the odd stamps of the finer
    # octave fade out as scale_f grows (no flicker, constant stamp count, no sliding)
    lv = math.log2(max(1.0, scale_f)); n0 = int(math.floor(lv)); fr = lv - n0; m0 = 2 ** n0; du = du * m0
    # an enlarged hull keeps a short, compact wake (GGT Red Sea cut-outs: ~1 hull of foam), not a true-length trail blown up x scale_f
    if scale_f > 1.0: trail = max(1.0, trail / scale_f ** 0.65); sy_cap = 2.6 - 1.0 * min(1.0, (scale_f - 1.0) / 2.0)
    else: sy_cap = 2.6
    step_px = du * L_p
    cv0 = cv
    if step_px > 1.5 and al > 0.01 and WAKE_FAR_HALF:   # perf: far-field foam stamps composited at half res (they decay + spread anyway)
        sfw = _half_surface2(); cv = sfw.getCanvas(); cv.clear(skia.Color4f(0, 0, 0, 0)); cv.save(); cv.scale(0.5, 0.5)
    if step_px > 1.5 and al > 0.01:
        k1 = math.floor((u - near * Lu) / du); k0 = math.ceil((u - (near + trail) * Lu) / du)
        for k in range(k1, k0 - 1, -1):
            uk = k * du
            if uk < -(near + trail) * Lu - du: break
            pt = pm.getPosTan(float(L_p * max(0.0, uk)))
            if not pt: continue
            pos, tg = pt; dist_L = (u - uk) / Lu
            if uk < 0:   # the hull came from before the route start: extend the wake straight back along the first tangent
                pos = skia.Point(pos.x() + tg.x() * uk * L_p, pos.y() + tg.y() * uk * L_p)                                # ship lengths behind the hull centre
            fin = clamp((dist_L - near) / 0.35)                                # newest stamp fades in (no pop)
            fout = (1.0 - clamp((dist_L - near) / trail)) ** 1.25
            a_ = al * fin * fout
            if a_ < 0.01: continue
            odd = (k % 2) != 0
            if odd: a_ *= (1.0 - fr)
            if a_ < 0.01: continue
            img, xf = sl[(k * m0) % len(sl)]
            xb = x0 + xf * Ww; dist_b = apex * L - xb                         # birth column distance from the bow apex
            sy = max(1.0, (dist_L * L + apex * L) / max(1e-3, dist_b))         # V keeps opening with distance (Kelvin)
            sy = min(sy, sy_cap); sy_w = 1.0 + 0.10 * (dist_L - near)            # wash slowly spreads
            w_px = 2.2 * step_px * (1.0 if odd else 1.0 + fr); h_px = Hw * sy
            cv.save(); cv.translate(float(pos.x()), float(pos.y())); cv.rotate(math.degrees(math.atan2(tg.y(), tg.x())))
            cv.scale(1.0, 1.0)
            cv.drawImageRect(img, skia.Rect.MakeXYWH(-w_px / 2, -cy * h_px, w_px, h_px), samp, skia.Paint(Alphaf=float(min(1.0, a_))))
            cv.restore()
    if cv is not cv0:
        cv.restore(); cv0.drawImageRect(sfw.makeImageSnapshot(), skia.Rect(0, 0, W, H), skia.SamplingOptions(skia.FilterMode.kLinear)); cv = cv0
    # ---- near field: plate locked to the hull, faded out aft of the stern where the stamps take over
    cv.save(); cv.translate(float(x), float(y)); cv.rotate(float(ang))
    lx0 = -(near + 0.40) * L; lay = skia.Rect(lx0, y0, apex * L + 0.02 * Ww, y0 + Hw)   # perf: displacement only over the near field
    n_px = 256.0 / (1.2 * Ww); off = (u * L_p * n_px, 0.0)                    # noise offset = distance travelled (world-locked turbulence)
    lp = skia.Paint(ImageFilter=disp_filter(t, lay, boil * L, seed=21, off=off)); cv.saveLayer(lay, lp)
    cv.drawImageRect(im, skia.Rect.MakeXYWH(x0, y0, Ww, Hw), samp, skia.Paint(Alphaf=float(al)))
    _xmask(cv, -(near + 0.30) * L, -(near - 0.25) * L, False); _plate_edges(cv, x0, y0, Ww, Hw, L); cv.restore()
    cv.restore()
def _plate_edges(cv, x0, y0, Ww, Hw, L):
    """(hormuz 2026-10-29) feather the wake plate's own rectangle: the bow-side edge (x0+Ww, just ahead of the stem) and the
    top/bottom edges showed as straight cut lines in close-ups on rotated ships.  Soft ramps: 0.10 L at the bow edge, 14 % of the
    plate height top/bottom."""
    xr = x0 + Ww; k0, k1 = skia.Color4f(0, 0, 0, 1), skia.Color4f(0, 0, 0, 0)
    for a_, b_ in (((xr - 0.10 * L, 0), (xr, 0)), ((0, y0 + 0.14 * Hw), (0, y0)), ((0, y0 + 0.86 * Hw), (0, y0 + Hw))):
        sh = skia.GradientShader.MakeLinear([skia.Point(*a_), skia.Point(*b_)], [k0, k1])
        cv.drawPaint(skia.Paint(Shader=sh, BlendMode=skia.BlendMode.kDstIn))

class HeroShipFX(ShipVoyageFX):
    """ShipVoyageFX at hero scale (lesson L012): the 3D container ship is drawn from the full-res hero_lib asset at
    size_for(view, size) px (>=300 px in the close-up), the camera can lock onto geo_at(t) (HeroTrackCam), the Kelvin V
    pushes real sea pixels harder (wake_k) and the FBM foam ribbon scales with the hull.
      prog  [(t_rel, route_u), ...] PCHIP-smoothed progress (slow in the close-up, fast during the pull-back)
      size  dict(close_px=420, wide_px=150, k_close=40, k_wide=3000)      wake_k 2.0"""
    shows = {"ship"}
    hero_kind = "ship"; hero_min = 300.0
    def __init__(s, t0, t1, route, prog=None, size=None, wake_k=2.0, file="cargo_ship_3d_topdown.png", wake_photo=None, refract=0.03, deck_glow=None, livery=None, **kw):
        super().__init__(t0, t1, route, **kw); s.livery = livery   # t690u look variant (hue / warm / dark / grey) - see fc_hero.livery_filter
        s.deck_glow = deck_glow   # dict(t abs s, u0,u1 cargo span along hull 0=stern 1=bow, w hull-width frac, col, dur): highlight the cargo on the VO word
        s.wake_photo = wake_photo; s.refract = refract   # wake_photo: dict(file, length, flow, boil) -> photoreal plate instead of the procedural V
        s.prog = _pchip(prog) if prog else (lambda x: clamp(s.ph0 + s.span * x / s.dur))
        s.size = size or dict(close_px=420.0, wide_px=150.0, k_close=40.0, k_wide=3000.0); s.wake_k = wake_k; s.file = file
    def geo_at(s, t): return HR.geo_along(s.path, s.prog(t - s.t0))
    def hero_px(s, view, t): return HR.size_for(view, s.size)
    def _wake_du(s):
        """stamp spacing (route fraction) fixed per actor = 0.11 hull lengths at the close-up size (deterministic across render workers)."""
        if getattr(s, "_du", None) is None:
            xy = np.array([M.merc(p[0], p[1]) for p in s.path], float); dtot = float(np.hypot(*np.diff(xy, axis=0).T).sum())
            lat = float(np.mean([p[1] for p in s.path])); sc = gt.W / (s.size.get("k_close", 40.0) / (6371.0 * math.cos(math.radians(lat))))
            s._du = 0.15 * (s.size.get("close_px", 420.0) / sc) / max(1e-9, dtot)
        return s._du
    def _deck_glow(s, cv, x, y, ang, Lpx, t, al):
        g = s.deck_glow; dt = t - g.get("t", 0.0); dur = g.get("dur", 1.3)
        if dt < -0.15 or dt > dur: return
        e = clamp((dt + 0.15) / 0.25) * (1.0 - clamp((dt - 0.35) / (dur - 0.35))) * (0.85 + 0.15 * math.sin(dt * 14.0))
        u0, u1 = g.get("u0", 0.38), g.get("u1", 0.88); w = g.get("w", 0.13) * Lpx; L = (u1 - u0) * Lpx; cx = ((u0 + u1) / 2 - 0.5) * Lpx
        im = _glow_img(); p = skia.Paint(AntiAlias=True); p.setAlphaf(float(min(1.0, al * e * g.get("a", 0.75))))
        p.setColorFilter(skia.ColorFilters.Blend(skia.Color(*g.get("col", (255, 226, 140))), skia.BlendMode.kSrcIn)); p.setBlendMode(skia.BlendMode.kScreen)
        cv.save(); cv.translate(x, y); cv.rotate(ang)
        for k, (sl, sw) in enumerate(((1.25, 2.6), (1.05, 1.5))):
            cv.drawImageRect(im, skia.Rect.MakeXYWH(cx - sl * L / 2, -sw * w / 2, sl * L, sw * w), skia.SamplingOptions(skia.FilterMode.kLinear), p)
        cv.restore()
    def qc_anchor(s, view, t): lon, lat, _ = s.geo_at(t); return _sc(view, (lon, lat))
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        dt = t - s.t0; bob = s.bobv(dt); u = s.prog(dt); Lpx = s.hero_px(view, t)
        if s.lg is not None:
            c = s.card; SA.draw_img(cv, s.lg, c["x"], c["y"] + bob, scale=GS._spring((dt - c.get("delay", 0.0)) * c.get("k", 1.3)), rot_deg=c.get("rot", -2.5), al=al * (dt > c.get("delay", 0.0)))
        pa = screen_path(view, s.path); pm = skia.PathMeasure(pa, False); L_p = pm.getLength()
        if L_p > 10:
            rb = s.ribbon; back = min(rb["back"], 4.5 * Lpx / L_p); gap = 0.35 * Lpx / L_p
            if not s.wake_photo: CS.draw_ocean_wake_ribbon(cv, pa, max(0.0, u - back), max(0.0, u - gap), t, width=max(rb["width"], 0.62 * Lpx), al=rb["a"] * al)
            pt = pm.getPosTan(float(L_p * u))
            if pt and s.wake_photo:
                pos, tan = pt; x, y = float(pos.x()), float(pos.y()); ang = math.degrees(math.atan2(tan.y(), tan.x())); a_ = math.radians(ang)
                if s.refract and not s.wake_photo.get("coupled", True):   # backdrop refraction (perf t687u: skipped under the coupled wake - PSNR 41-45 dB without it)
                    refract_region(cv, x - math.cos(a_) * 0.9 * Lpx, y - math.sin(a_) * 0.9 * Lpx, 1.9 * Lpx, 0.55 * Lpx, ang, t, s.refract * Lpx)
                wp = dict(s.wake_photo)
                sf_ = s.scale_factor(view, t) if hasattr(s, "scale_factor") else 1.0
                if wp.pop("coupled", True): coupled_wake(cv, pm, L_p, u, s._wake_du(), x, y, ang, Lpx, t, al, scale_f=sf_, **wp)
                else: photo_wake(cv, x, y, ang, Lpx, t, al, **wp)
                if _SUN_SPRITE: _SUN_SPRITE(cv, s.file, x, y, Lpx, ang, al, livery=s.livery, fs=sf_)   # (t703u) world-fixed sun shadow
                else: HR.sprite(cv, s.file, x, y, Lpx, ang, al, shadow=(Lpx * 0.022, Lpx * 0.034, Lpx * 0.022, 0.62), livery=s.livery)
                if s.deck_glow: s._deck_glow(cv, x, y, ang, Lpx, t, al)
            elif pt:
                pos, tan = pt; x, y = float(pos.x()), float(pos.y()); ang = math.degrees(math.atan2(tan.y(), tan.x()))
                CS.draw_cargo_ship_topdown(cv, x, y, ang, t, scale=Lpx / 150.0, al=al, wake=True, wake_k=s.wake_k, hull=False)
                HR.sprite(cv, s.file, x, y, Lpx, ang, al, shadow=(Lpx * 0.018, Lpx * 0.026, Lpx * 0.01, 0.5))
            c = s.count
            if c and dt > c.get("delay", 0.12):
                k = gt.clamp((dt - c.get("delay", 0.12)) / c.get("fade", 0.30))
                val = int(round(c["value"] * FX._ee(gt.clamp((dt - c.get("delay", 0.12)) / c.get("ramp", 0.45)))))
                kx, ky = c["at"] if c.get("screen") else _sc(view, c["at"])
                GS._cstr(cv, c.get("fmt", "{val:,} km").format(val=val), kx, ky + bob * c.get("bob_k", 0.5), s.f_cnt, tuple(c.get("col", (255, 230, 55))), al * k, outline_w=c.get("outline", 12.0))
        draw_label(cv, s.label, dt, bob, al, s.f_lab)

def geo_dashed(cv, geo_path, col, a, w, dash, phase):
    """flowing dashed geo spline (ground tracks, azimuth rays): a map line, not vehicle art."""
    pd = CS._st(col, a, w); pd.setPathEffect(skia.DashPathEffect.Make(list(dash), phase)); cv.drawPath(geo_path, pd)
class HeroLaunchFX(FCActor):
    shows = {"rocket", "stage", "telescope"}
    """Full Ariane launch at hero scale (lessons L012/L013): FBM pad flash + billowing smoke, 3D rocket (hero_lib sprites)
    climbing `track` over the sea with Mach-diamond plume and exhaust trail, dashed ground-track ahead, twin SRB separation
    (clean offset-shadow boosters tumbling down to FBM foam splashes in the ocean), fairing separation and a 3D payload
    (JWST) deploying.  All positions are geographic, so a HeroTrackCam close-up and the pull-back stay consistent.
      track, dur, accel=1.6, size=dict(close_px, wide_px, k_close, k_wide)
      boosters=dict(at=0.30, fall=1.5, drift_km=(-28, 26), splash_px=1.3)   fairing=dict(at=0.62)   payload=dict(file, at=0.66, px=0.9)"""
    z = 22; vehicle = True; phenomenon = True; hero_kind = "rocket"; hero_min = 250.0
    def __init__(s, t0, t1, track, dur=4.5, accel=1.6, size=None, boosters=None, fairing=None, payload=None, smoke=None,
                 trail=None, ground=None, **kw):
        kw.setdefault("fo", 0.25); kw.setdefault("bob", (4.0, 3.0)); super().__init__(t0, t1, **kw)
        s.path = list(track); s.dur = dur; s.accel = accel
        s.size = size or dict(close_px=330.0, wide_px=150.0, k_close=40.0, k_wide=1500.0)
        s.bo = dict(dict(at=0.30, fall=1.5, drift_km=(-28.0, 26.0), splash_px=1.3), **(boosters or {})) if boosters is not False else None
        s.fa = dict(dict(at=0.62, drift=0.9), **(fairing or {})) if fairing is not False else None
        s.pl = dict(dict(file="jwst_3d.png", at=0.66, px=0.95), **(payload or {})) if payload else None
        s.sm = dict(dict(r=1.1, rise=2.4), **(smoke or {})); s.tr = dict(dict(col=(255, 175, 50), core=6.0, glow=22.0, a=0.85, lag=0.04), **(trail or {}))
        s.gr = ground if ground is not None else dict(col=(255, 230, 120), a=0.55, w=3.5, dash=(18, 14))
    def u_at(s, dt): return clamp(dt / s.dur) ** s.accel
    def t_of(s, u): return s.t0 + s.dur * (u ** (1.0 / s.accel))
    def geo_at(s, t): return HR.geo_along(s.path, s.u_at(t - s.t0))
    def hero_px(s, view, t): return HR.size_for(view, s.size)
    def qc_anchor(s, view, t): lon, lat, _ = s.geo_at(t); return _sc(view, (lon, lat))
    def _geo_off(s, p, dkm_fwd, dkm_side, hd):
        """offset a geo point by km along / across a screen heading (deg, y-down)."""
        a = math.radians(hd); dx = dkm_fwd * math.cos(a) - dkm_side * math.sin(a); dy = dkm_fwd * math.sin(a) + dkm_side * math.cos(a)
        return (p[0] + dx / (111.32 * math.cos(math.radians(p[1]))), p[1] - dy / 110.57)
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        dt = t - s.t0; u = s.u_at(dt); Lpx = s.hero_px(view, t); kmpx = HR.view_km(view) / gt.W
        pa = screen_path(view, s.path); pm = skia.PathMeasure(pa, False); Lp = pm.getLength()
        if Lp < 10: return
        lon, lat, hd = s.geo_at(t); x, y = _sc(view, (lon, lat)); px0, py0 = _sc(view, s.path[0])
        # ground track ahead (dashed, flowing) + exhaust trail behind
        if s.gr:
            q = skia.Path(); pm.getSegment(float(Lp * u), float(Lp), q, True); per = float(sum(s.gr["dash"]))
            geo_dashed(cv, q, tuple(s.gr["col"]), s.gr["a"] * al, s.gr["w"], s.gr["dash"], (-dt * 60.0) % per)
        CS.draw_progressive_path(cv, pa, max(0.0, u - s.tr["lag"]), col=tuple(s.tr["col"]), core_w=s.tr["core"] * max(1.0, Lpx / 220), glow_w=s.tr["glow"] * max(1.0, Lpx / 220), al=s.tr["a"] * al, show_head=False)
        # pad: ignition flash + billowing smoke that keeps rising/spreading
        fl = clamp(1.0 - dt / 0.9); glow_dot(cv, px0, py0, Lpx * (0.9 + 0.8 * (1 - fl)), (255, 236, 170), al * (0.35 + 0.65 * fl))
        sr = Lpx * s.sm["r"] * (0.35 + 0.65 * GS._ee(clamp(dt / s.sm["rise"])))
        for i in range(3):
            smoke(cv, px0 + (i - 1) * sr * 0.42, py0 + (0.18 - 0.1 * i) * sr, sr * (0.75 + 0.15 * i), t + i * 0.37, al * 0.88, rot=dt * (12 + 6 * i) * (-1) ** i)
        sep_b = s.bo and u >= s.bo["at"]; sep_f = s.fa and u >= s.fa["at"]
        # spent boosters: geographic ballistic fall + tumble + splash into the sea
        if s.bo and sep_b:
            tb = s.t_of(s.bo["at"]); ps = s.geo_at(tb); ft = clamp((t - tb) / s.bo["fall"])
            for sd in (-1, 1):
                fw, sdk = s.bo["drift_km"]; g = s._geo_off(ps[:2], fw * GS._ee(ft), sd * (0.16 * Lpx * kmpx + sdk * GS._ee(ft)), ps[2])
                bx, by = _sc(view, g)
                if ft < 1.0:
                    HR.sprite(cv, "ariane_booster_3d_clean.png", bx, by, s.bo.get("px", 0.80) * Lpx * (1.0 - 0.25 * ft), ps[2] + sd * (14 + 38 * ft ** 1.2), al * (1.0 - 0.3 * ft), shadow=(3.0, 4.0, 1.5, 0.35))
                    smoke(cv, bx - math.cos(math.radians(ps[2])) * 0.4 * Lpx, by - math.sin(math.radians(ps[2])) * 0.4 * Lpx, 0.18 * Lpx, t, al * 0.5 * (1 - ft))
                sp = clamp((t - tb - s.bo["fall"]) / 1.6)
                if 0 < sp < 1:
                    R = s.bo["splash_px"] * Lpx * 0.35
                    for r_i in range(3):
                        rk = clamp(sp * 1.3 - r_i * 0.2)
                        if 0 < rk < 1: CS.draw_ocean_splash_foam(cv, bx, by, radius=R * (0.4 + 1.2 * rk), al=0.95 * al * (1.0 - rk), rot_deg=dt * 40 + r_i * 90)
                    smoke(cv, bx, by, R * (0.5 + 0.6 * sp), t, al * 0.75 * (1 - sp))
        # fairing halves drifting apart + payload deploying
        if s.fa and sep_f:
            tf = s.t_of(s.fa["at"]); pf = s.geo_at(tf); ff = clamp((t - tf) / 1.8)
            for nm, sd in (("ariane_fairing_top_3d.png", -1), ("ariane_fairing_bot_3d.png", 1)):
                g = s._geo_off(pf[:2], 0.40 * Lpx * kmpx - 30 * ff * kmpx * Lpx / 300, sd * (0.05 * Lpx + 0.55 * Lpx * GS._ee(ff)) * kmpx, pf[2])
                fx, fy = _sc(view, g)
                if ff < 1: HR.sprite(cv, nm, fx, fy, 0.95 * Lpx, pf[2] + sd * 70 * ff, al * (1 - ff ** 2), shadow=(3.0, 4.0, 1.5, 0.3))
        if s.pl and u >= s.pl["at"]:
            tp = s.t_of(s.pl["at"]); fp = clamp((t - tp) / 1.2); k = GS._spring(t - tp)
            ahead = (0.55 + 0.45 * GS._ee(fp)) * Lpx; a = math.radians(hd)
            jx, jy = x + math.cos(a) * ahead, y + math.sin(a) * ahead
            glow_dot(cv, jx, jy, 0.75 * Lpx * s.pl["px"], (255, 215, 120), 0.55 * al * fp)
            HR.sprite(cv, s.pl["file"], jx, jy, s.pl["px"] * Lpx * (0.35 + 0.65 * k), hd + 25 * (1 - fp) + 6 * math.sin(dt * 1.7), al, shadow=(4.0, 6.0, 2.0, 0.4))
        # the launcher itself
        n = 1 if sep_b else 3; body = "ariane_upper_nofairing_3d.png" if sep_f else ("ariane_core_3d.png" if sep_b else "ariane_rocket_3d.png")
        plume(cv, x, y, hd, Lpx, t, al, n=n)
        HR.sprite(cv, body, x, y, Lpx, hd, al, shadow=(Lpx * 0.02, Lpx * 0.03, Lpx * 0.012, 0.45))
        draw_label(cv, s.label, dt, s.bobv(dt), al, s.f_lab)

class SpeedPinsFX(FCActor):
    """On-map comparison pins with count-up numbers (no bar charts): each pin = 3D map_pin sprite dropping onto its site,
    a pulsing glow at the base and a big number + name.  pins=[dict(at, name, value, fmt="{val:,} km/h", col, off=(dx,dy), delay)]"""
    z = 23; phenomenon = True
    def __init__(s, t0, t1, pins, stagger=0.45, count=0.9, pin_px=92.0, size=50, name_size=38, **kw):
        kw.setdefault("bob", (4.0, 3.0)); super().__init__(t0, t1, **kw)
        s.pins = pins; s.stagger = stagger; s.count = count; s.pin_px = pin_px
        s.f_num = skia.Font(K._tf("Fredoka", 700), size); s.f_name = skia.Font(K._tf("Fredoka", 700), name_size)
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        dt = t - s.t0
        for i, p in enumerate(s.pins):
            d = dt - p.get("delay", i * s.stagger)
            if d <= 0: continue
            x, y = s.P(view, t, p["at"]); k = GS._spring(d); col = tuple(p.get("col", (255, 214, 45)))
            glow_dot(cv, x, y, 70 * (0.8 + 0.2 * math.sin(d * 5)), col, al * 0.8 * min(1, d / 0.3))
            bob = 6.0 * math.sin(d * 3.2 + i)
            HR.sprite(cv, "map_pin.png", x, y - s.pin_px * 0.48 - 80 * (1 - min(1.0, k)) + bob, s.pin_px * k, 0.0, al, shadow=(4, 6, 2, 0.45))
            ox, oy = p.get("off", (0, -150)); v = int(round(p["value"] * GS._ee(clamp(d / s.count)) / 10.0) * 10) if d < s.count else p["value"]
            GS._cstr(cv, p.get("fmt", "{val:,} km/h").format(val=v), x + ox, y + oy + bob, s.f_num, col, al * min(1, d / 0.25), outline_w=12.0)
            GS._cstr(cv, p["name"], x + ox, y + oy + 52 + bob, s.f_name, (255, 255, 255), al * min(1, d / 0.25), outline_w=10.0)
        draw_label(cv, s.label, dt, s.bobv(dt), al, s.f_lab)

class HurricaneBeltFX(FCActor):
    """Atlantic hurricane belt: animated multi-layer FBM cyclones (weather_fx.TyphoonSpiralFX) drifting west through a
    lat band, plus a highlighted SAFE band below.  storms=[dict(track=[(lon,lat)..], r_km, seed, t0=0, t1=dur)]
      belt=dict(lat=(10,25), lon=(-75,-15), col=(255,90,60))   safe=dict(lat=(1.5,8.5), lon=(-62,-38), col=(45,245,175))"""
    shows = {"storm"}
    z = 20; phenomenon = True; vehicle = True; wake = True; weather_realistic = True
    _LAY = {}
    def __init__(s, t0, t1, storms, belt=None, safe=None, **kw):
        kw.setdefault("bob", (4.0, 3.0)); super().__init__(t0, t1, **kw)
        s.belt = belt; s.safe = safe; s.storms = storms; s.ty = []
        s.path = [tuple(p) for p in storms[0]["track"]] if storms else []
    def bind(s, tl):
        super().bind(tl)
        import weather_fx as WFX
        s.ty = []
        for i, st in enumerate(s.storms):
            a = s.t0 + st.get("t0", 0.0); b = s.t0 + st.get("t1", s.t1 - s.t0)
            seed = st.get("seed", 17 + i)
            if seed not in HurricaneBeltFX._LAY: HurricaneBeltFX._LAY[seed] = WFX._make_cyclone_layers(384, seed=seed)
            ty = WFX.TyphoonSpiralFX.__new__(WFX.TyphoonSpiralFX); gt.Actor.__init__(ty, a, b); ty.bind(tl)
            ty.tag = f"storm{i}"; ty.tr = [tuple(p) for p in st["track"]]; ty.path = ty.tr; ty.keys = [(a, 0.0), (b, 1.0)]
            ty.r_km = st.get("r_km", 260.0); ty.sgn = -1.0; ty.show_track = False; ty.fi = 0.45; ty.fo = 0.45; ty.layers = HurricaneBeltFX._LAY[seed]
            s.ty.append(ty)
    def _band(s, cv, view, b, al, dt, edge_a):
        la0, la1 = b["lat"]; lo0, lo1 = b["lon"]; col = tuple(b["col"])
        top = [_sc(view, (lo, la1)) for lo in np.linspace(lo0, lo1, 16)]; bot = [_sc(view, (lo, la0)) for lo in np.linspace(lo1, lo0, 16)]
        pa = skia.Path(); pa.moveTo(*top[0])
        for q in top[1:] + bot: pa.lineTo(*q)
        pa.close(); cv.drawPath(pa, PR.P(col, b.get("a", 0.20) * al))
        for edge in (top, bot[::-1]):
            pe = skia.Path(); pe.moveTo(*edge[0])
            for q in edge[1:]: pe.lineTo(*q)
            pd = CS._st(col, edge_a * al, 5.0); pd.setPathEffect(skia.DashPathEffect.Make([30.0, 16.0], (-dt * 70.0) % 46.0)); cv.drawPath(pe, pd)
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        dt = t - s.t0
        if s.belt: s._band(cv, view, s.belt, al * GS._ee(clamp(dt / 0.6)), dt, 0.75)
        if s.safe: s._band(cv, view, s.safe, al * GS._ee(clamp((dt - 0.5) / 0.6)) * (0.85 + 0.15 * math.sin(dt * 4.0)), -dt, 0.95)
        for ty in s.ty: ty.draw(cv, view, t)
        draw_label(cv, s.label, dt, s.bobv(dt), al, s.f_lab)
    def geo_at(s, t): return s.ty[0]._pos(t)[0] if s.ty else (0.0, 0.0)

REGISTRY = {c.__name__: c for c in (ShipVoyageFX, BlockedTrajectoriesFX, CorridorFan, GlowSplineFX, LaunchSequenceFX, PhotoCalloutFX, PayoffRoutesFX,
                                    HeroShipFX, HeroLaunchFX, SpeedPinsFX, HurricaneBeltFX)}


# ---------------------------------------------------------------- sea surface detail for close-ups (lesson L014: high graphic density)
_SEA = {}
def _sea_tex(seed=5, n=512, dir_deg=35.0):
    """tileable FFT swell height -> sun-lit overlay texture (grey 128 = neutral), cached."""
    key = (seed, n, dir_deg)
    if key in _SEA: return _SEA[key]
    rng = np.random.default_rng(seed); fx = np.fft.fftfreq(n)[None, :]; fy = np.fft.fftfreq(n)[:, None]
    a = math.radians(dir_deg); ku = fx * math.cos(a) + fy * math.sin(a); kv = -fx * math.sin(a) + fy * math.cos(a)
    kk = np.sqrt((ku * 2.2) ** 2 + (kv * 0.7) ** 2) + 1e-4                  # elongated crests across the swell direction
    spec = (kk ** -1.9) * np.exp(-(kk * n / 110.0) ** 2) * (kk * n > 3)
    h = np.real(np.fft.ifft2(spec * (rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n))))); h = (h - h.mean()) / (h.std() + 1e-9)
    gy, gx = np.gradient(h); sh = (gx * 0.75 - gy * 0.65); sh = sh / (np.abs(sh).max() + 1e-9)
    crest = np.clip(h - 1.4, 0, None) ** 1.5; crest = crest / (crest.max() + 1e-9)
    g = np.clip(128 + sh * 95 + crest * 70, 0, 255).astype(np.uint8)
    img = skia.Image.fromarray(np.dstack([g, g, g, np.full_like(g, 255)]), colorType=skia.kRGBA_8888_ColorType)
    _SEA[key] = img; return img
_LANDM = {}
def _land_mask():
    """legacy 4096-px world land mask (~10 km/px).  Kept for old callers; SeaSurfaceFX no longer uses it (t698u)."""
    if "m" not in _LANDM:
        from PIL import Image as _I; _I.MAX_IMAGE_PIXELS = None
        from fc_paths import MAPS3
        _LANDM["m"] = np.asarray(_I.open(os.path.join(MAPS3, "world4_bmng.jpg")).convert("L").resize((4096, 4096))) > 30
    return _LANDM["m"]
# ---------------------------------------------------------------- sea/land mask (t698u "땅에도 바다 때문에 영향이 있는 것 같은데?")
# Root cause of the ocean-on-land leak (all SeaSurfaceFX episodes since the photo sea, 2026-10-29):
#  1. the photo sea was masked by a 109x193 / 55x97 GRID sample, bilinear-upscaled -> ~10-20 px smeared coast, small islands eaten;
#  2. outside the mask_layer plate the 4096-px world mask (~10 km/px) was used -> square blocks of sea over St. Lawrence Is. etc.;
#  3. the mask came from ONE fixed plate (mask_layer) even when a different zoom layer was on screen -> coast of plate A over
#     imagery of plate B;
#  4. colour-only water test (dark & blue-ish) flagged dark tundra, cliff shadow, lakes and blue-graded land as sea;
#  5. at SEA_HALF_RES the mask itself was applied at 0.72x and upscaled -> soft 2-3 px halo of sea over the coastline.
# Now: per frame, a FULL-RES sea mask is composited exactly like mapr3.draw_base (same layers, zoom ramps, edge feathers, cull),
# from per-layer water masks (full plate res, disk-cached) that are guarded by the Natural Earth land core (>= 2 km inland is never
# sea; bmng layers: NE land exactly, because that land IS the polygon), opened (no specks), only large / plate-edge water bodies kept.
# The mask is applied at full res AFTER the half-res photo sea is upscaled.
SEA_MASK_VER = "t698u-v2"
LAND_CORE_KM = 2.0          # NE w50 coasts (USA, ...) are off by up to ~1.5 km; inland of that a pixel can never be sea
def _km_px(j, w):
    lat = math.degrees(math.atan(math.sinh(0.5 * (j["ytop"] + j["ybot"]))))
    return (j["x1"] - j["x0"]) * 6371.0 * math.cos(math.radians(lat)) / w
def _bmng_land(name, j):
    P = M.PRECLEAN or {}
    return (P.get("land_src") == "bmng" and os.path.exists(f"{M.M3}/{name}_bmng.jpg") and int(j.get("z", 0)) <= P.get("land_zmax", 9)
            and (not P.get("land_layers") or name in str(P["land_layers"]).split("+")))
def land_guard(name, j, h, w):
    """bool (h,w): pixels of plate `name` that can never be sea (Natural Earth land core; exact NE land for bmng layers)"""
    from scipy import ndimage as _nd
    land = (1.0 - M._polysea(j, h, w)) > 0.5
    if _bmng_land(name, j): return land
    return _nd.distance_transform_edt(land) > max(3.0, LAND_CORE_KM / max(_km_px(j, w), 1e-6))
def _water_colour(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]; Y = a @ np.array([0.299, 0.587, 0.114], np.float32)
    return (b > r + 4) & (Y < 120)
def water_mask_arr(name, maxpx=4096):
    """uint8 (h,w) 255 = sea for mosaic `name` (disk-cached).  colour water minus the NE land guard, specks/necks opened, only
    large or plate-edge-connected water bodies, sub-60-px land specks in open water dropped, 0.7 px soft edge."""
    import json as _j, hashlib as _hl
    from PIL import Image as _I; from scipy import ndimage as _nd; _I.MAX_IMAGE_PIXELS = None
    D = M.M3; src = f"{D}/{name}.jpg"; j = _j.load(open(f"{D}/{name}.json"))
    sig = _hl.sha1(f"{SEA_MASK_VER}|{name}|{os.path.getmtime(src):.0f}|{maxpx}|{_bmng_land(name, j)}|{LAND_CORE_KM}".encode()).hexdigest()[:12]
    cdir = f"{D}/_grade/_seamask"; cf = f"{cdir}/{name}_{sig}.npy"
    if os.path.exists(cf): return np.load(cf), j
    im = _I.open(src).convert("RGB"); k = min(1.0, maxpx / max(im.size))
    if k < 1: im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), _I.BILINEAR)
    a = np.asarray(im).astype(np.float32); hh, ww = a.shape[:2]
    w = _water_colour(a) & ~land_guard(name, j, hh, ww)
    w = _nd.binary_opening(w, iterations=3); w = _nd.binary_closing(w, iterations=2)
    lab, n = _nd.label(w)
    if n:
        sz = _nd.sum(w, lab, range(1, n + 1)); edge = np.zeros(n + 1, bool)
        for e in (lab[0], lab[-1], lab[:, 0], lab[:, -1]): edge[np.unique(e)] = True
        keep = np.zeros(n + 1, bool); keep[1:] = (sz > max(400, w.size * 4e-4)) | (edge[1:] & (sz > 400)); w = keep[lab]
    land = ~w; lab2, n2 = _nd.label(land)
    if n2:
        sz2 = _nd.sum(land, lab2, range(1, n2 + 1)); k2 = np.ones(n2 + 1, bool); k2[0] = False; k2[1:] = sz2 >= 60; land = k2[lab2]
    out = np.clip(_nd.gaussian_filter((~land).astype(np.float32), 0.7) * 255 + 0.5, 0, 255).astype(np.uint8)
    try:
        os.makedirs(cdir, exist_ok=True); tmp = f"{cf}.{os.getpid()}.tmp.npy"; np.save(tmp, out); os.replace(tmp, cf)
    except Exception: pass
    return out, j
def _water_mask(name, maxpx=4096):   # back-compat name
    return water_mask_arr(name, maxpx)
_WMI = {}
def _water_img(name, fe):
    """RGBA skia image of the layer's water mask: RGB = sea (255) gray, A = the SAME edge feather mapr3._layer gives the imagery"""
    k = (name, fe)
    if k not in _WMI:
        wm, j = water_mask_arr(name); h, w = wm.shape
        al = np.full((h, w), 255, np.float32)
        if fe > 0:
            fx = np.clip(np.minimum(np.arange(w), w - 1 - np.arange(w)) / (fe * w), 0, 1); fy = np.clip(np.minimum(np.arange(h), h - 1 - np.arange(h)) / (fe * h), 0, 1)
            al = 255 * np.outer(fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx))
        a8 = al.astype(np.uint8); g = (wm.astype(np.uint16) * a8 // 255).astype(np.uint8)   # premultiplied
        _WMI[k] = skia.Image.fromarray(np.ascontiguousarray(np.dstack([g, g, g, a8])), colorType=skia.kRGBA_8888_ColorType).withDefaultMipmaps()
    return _WMI[k]
_MS = {}
LUMA_TO_ALPHA = skia.ColorFilters.Matrix([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0])
def sea_mask(view):
    """full-res sea mask for this view (RGB white = sea; apply with LUMA_TO_ALPHA + kDstIn), composited exactly like
    mapr3.draw_base: same LAYER_SPEC zoom ramps, same feathers, same occlusion cull, antimeridian copies."""
    if "s" not in _MS: _MS["s"] = skia.Surface(W, H)
    sf = _MS["s"]; c = sf.getCanvas(); L = M.layers(); cx, cy, sc = view[:3]
    c.clear(skia.ColorWHITE)                                   # draw_base's background colour is sea
    c.save(); c.translate(W / 2, M.CY); c.scale(sc, -sc); c.translate(-cx, -cy)
    half = (W / 2) / sc; offs = [o for o in (-2 * math.pi, 0, 2 * math.pi) if cx + half > -math.pi + o and cx - half < math.pi + o]
    alphas = [(1.0 if a == 0 else M.zw(sc, a, b)) for nm, a, b, fe in M.LAYER_SPEC]
    first = 0
    for i in range(len(M.LAYER_SPEC) - 1, 0, -1):
        if alphas[i] >= 1.0 and M._covers(L[M.LAYER_SPEC[i][0]], M.LAYER_SPEC[i][3], cx, cy, sc): first = i; break
    samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    for i, (nm, a, b, fe) in enumerate(M.LAYER_SPEC):
        if i < first or alphas[i] <= 0.003: continue
        l = L[nm]; img = _water_img(nm, fe); p = skia.Paint(AntiAlias=False); p.setAlphaf(alphas[i])
        for o in offs:
            r = skia.Rect(l["x0"] + o, l["ybot"], l["x1"] + o, l["ytop"])
            c.save(); c.translate(r.left(), r.bottom()); c.scale(r.width() / img.width(), -r.height() / img.height())
            c.drawImage(img, 0, 0, samp, p); c.restore()
    c.restore()
    return sf.makeImageSnapshot()
class SeaSurfaceFX(FCActor):
    """Geo-anchored FFT swell (overlay-blended, land-masked) that scrolls under the camera in close-ups so open water reads as
    moving sea, not a flat colour.  Fades with zoom: full below k_full km view width, gone above k_max.
      tile_km=22, a=0.75, layers=2 (crossing swells drifting at drift_kmps)"""
    z = 3; key = False
    def __init__(s, t0, t1, tile_km=22.0, a=0.75, k_full=150.0, k_max=600.0, drift_kmps=(0.9, -0.5), seed=5, photo=None, glint=None,
                 mask_layer=None, match=None, match_k=0.75, **kw):
        kw.setdefault("fi", 0.3); kw.setdefault("fo", 0.3); super().__init__(t0, t1, **kw)
        s.tile_km = tile_km; s.a = a; s.k_full = k_full; s.k_max = k_max; s.drift = drift_kmps; s.seed = seed
        s.photo = photo; s.glint = glint   # photo: real aerial ocean plate (mirror-tiled, geo-anchored); glint: dict(file, x, y, r, a) sun glint
        s.mask_layer = mask_layer          # (t698u: legacy, ignored - the mask now follows the visible layers) (hormuz 2026-10-29) mosaic name -> fine water mask from that plate (narrow straits/islands);
                                           # the 4096-px world mask is ~10 km/px and shows as square blocks in close-ups near coasts
        s.match = match; s.match_k = match_k   # (L023) [r,g,b] graded map-sea colour: the photo plate is colour-matched toward it,
                                               # so the photo-sea <-> map-sea crossfade during zooms shows no hue band
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        k = HR.view_km(view); al *= clamp((math.log(s.k_max) - math.log(max(k, 1e-3))) / (math.log(s.k_max) - math.log(s.k_full)))
        if al <= 0.01: return
        ppk = W / k                                   # px per km at the view centre
        mimg = sea_mask(view)                                   # (t698u) full-res mask matching the imagery on screen
        mp_ = skia.Paint(BlendMode=skia.BlendMode.kDstIn, ColorFilter=LUMA_TO_ALPHA)
        ox, oy = M.to_screen(view, -40.0, 20.0)                               # fixed geo origin -> texture scrolls with the camera
        if s.photo:
            cv.saveLayer(skia.Rect(0, 0, W, H), None)
            if SEA_HALF_RES:   # perf (t687u): the soft photo sea is rendered at SEA_RES and upscaled; the land mask stays FULL res (t698u)
                sf = _half_surface(); c2 = sf.getCanvas(); c2.clear(skia.Color4f(0, 0, 0, 0)); c2.save(); c2.scale(SEA_RES, SEA_RES)
                s._draw_photo(c2, view, t, al, ppk, ox, oy, None); c2.restore()
                cv.drawImageRect(sf.makeImageSnapshot(), skia.Rect(0, 0, W, H), skia.SamplingOptions(skia.FilterMode.kLinear))
            else: s._draw_photo(cv, view, t, al, ppk, ox, oy, None)
            cv.drawImage(mimg, 0, 0, skia.SamplingOptions(), mp_)
            cv.restore(); return
        lp = skia.Paint(BlendMode=skia.BlendMode.kOverlay, Alphaf=min(1.0, s.a * al))
        cv.saveLayer(skia.Rect(0, 0, W, H), lp)
        for i, (sc, rot, dk) in enumerate(((1.0, 0.0, s.drift), (0.57, 23.0, (-s.drift[1] * 0.8, s.drift[0] * 0.6)))):
            img = _sea_tex(s.seed + i); tile_px = s.tile_km * sc * ppk
            mx = skia.Matrix(); mx.setScale(tile_px / img.width(), tile_px / img.height())
            mx.postRotate(rot); mx.postTranslate(ox + dk[0] * t * ppk, oy + dk[1] * t * ppk)
            sh = img.makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat, skia.SamplingOptions(skia.FilterMode.kLinear), mx)
            p = skia.Paint(Shader=sh, Alphaf=1.0 if i == 0 else 0.55)
            if i: p.setBlendMode(skia.BlendMode.kOverlay)
            cv.drawPaint(p)
        cv.drawImage(mimg, 0, 0, skia.SamplingOptions(), mp_)
        cv.restore()
SEA_HALF_RES = True
_HS = {}
WAKE_FAR_HALF = False   # t696u: far-field wake looked soft at half res -> full res (quality over ~5% render time)
def _half_surface2():
    if "w" not in _HS: _HS["w"] = skia.Surface(W // 2, H // 2)
    return _HS["w"]
SEA_RES = 0.72
def _half_surface():
    if "s" not in _HS: _HS["s"] = skia.Surface(int(round(W * SEA_RES)), int(round(H * SEA_RES)))
    return _HS["s"]
def _photo_mean(f):
    k = ("mean", f)
    if k not in _PH:
        from PIL import Image as _I
        _PH[k] = np.asarray(_I.open(HR._path(f)).convert("RGB")).reshape(-1, 3).mean(0)
    return _PH[k]
def _sea_photo(s, cv, view, t, al, ppk, ox, oy, mimg):
    """real aerial ocean plate: base swell (geo-anchored, mirror-tiled) + a second slower swell layer drifting across it (the sea
    moves even when the camera holds) + sun glint sparkles through a screen-fixed glint lobe (glint is view-dependent)."""
    samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    def sh(f, tile_km, rot, dx, dy):
        im = photo_img(f); tp = tile_km * ppk; mx = skia.Matrix(); mx.setScale(tp / im.width(), tp / im.width()); mx.postRotate(rot)
        mx.postTranslate(ox + dx * ppk, oy + dy * ppk)
        tm = skia.TileMode.kRepeat if 'seamless' in f else skia.TileMode.kMirror   # (diomede t696u) seamless plates tile without the mirror diamond
        return im.makeShader(tm, tm, samp, mx)
    lp = skia.Paint(Alphaf=min(1.0, s.a * al))
    if s.match:   # (L023) per-channel gain pulling the photo plate's mean colour toward the graded map sea -> no hue band in the crossfade
        mu = _photo_mean(s.photo); k = s.match_k; gn = [(1 - k) + k * float(s.match[c]) / max(mu[c], 1.0) for c in range(3)]
        lp.setColorFilter(skia.ColorFilters.Matrix([gn[0], 0, 0, 0, 0, 0, gn[1], 0, 0, 0, 0, 0, gn[2], 0, 0, 0, 0, 0, 1, 0]))
    cv.saveLayer(skia.Rect(0, 0, W, H), lp)
    cv.drawPaint(skia.Paint(Shader=sh(s.photo, s.tile_km, 0.0, 0.0, 0.0)))
    cv.drawPaint(skia.Paint(Shader=sh(s.photo, s.tile_km * 0.71, 31.0, s.drift[0] * t, s.drift[1] * t), Alphaf=0.38))
    g = s.glint
    if g:
        cv.saveLayer(skia.Rect(0, 0, W, H), skia.Paint(BlendMode=skia.BlendMode.kScreen, Alphaf=g.get("a", 0.9)))
        cv.drawPaint(skia.Paint(Shader=sh(g["file"], s.tile_km * 0.5, 0.0, 0.3 * t, 0.0)))
        lobe = skia.GradientShader.MakeRadial(skia.Point(g.get("x", 0.78) * W, g.get("y", 0.25) * H), g.get("r", 0.75) * W,
                                              [skia.Color4f(0, 0, 0, 1), skia.Color4f(0, 0, 0, 0.35), skia.Color4f(0, 0, 0, 0)], [0.0, 0.5, 1.0])
        cv.drawPaint(skia.Paint(Shader=lobe, BlendMode=skia.BlendMode.kDstIn)); cv.restore()
    if mimg is not None: cv.drawImage(mimg, 0, 0, skia.SamplingOptions(), skia.Paint(BlendMode=skia.BlendMode.kDstIn, ColorFilter=LUMA_TO_ALPHA))
    cv.restore()
SeaSurfaceFX._draw_photo = _sea_photo
REGISTRY["SeaSurfaceFX"] = SeaSurfaceFX

class FallingStagesFX(FCActor):
    """spent rocket stages (3D booster sprite) tumbling down onto map points, landing with an FBM smoke burst + hot glow
    (illustrates "would drop rocket stages over cities").  drops=[dict(at=(lon,lat), delay, px=150, spin=1)], fall=1.0 s"""
    z = 21; phenomenon = True; vehicle = True; wake = True; shows = {"stage", "rocket"}
    def __init__(s, t0, t1, drops, fall=1.0, file="ariane_booster_3d_clean.png", **kw):
        kw.setdefault("bob", (3.0, 2.6)); super().__init__(t0, t1, **kw)
        s.drops = drops; s.fall = fall; s.file = file; s.path = [tuple(d["at"]) for d in drops]
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        dt = t - s.t0
        for i, d in enumerate(s.drops):
            q = (dt - d.get("delay", 0.0)) / s.fall
            if q <= 0: continue
            x, y = _sc(view, d["at"]); px = d.get("px", 150.0); f = min(1.0, q)
            hy = (1.0 - GS._ee(f) ** 1.6) * 260.0; hx = (1.0 - f) * 90.0 * d.get("spin", 1)
            if q < 1.0:
                smoke(cv, x - hx + 0.3 * px, y - hy - 0.25 * px, 0.22 * px, t + i, al * 0.6 * (1 - f))
                HR.sprite(cv, s.file, x - hx, y - hy, px * (1.25 - 0.35 * f), 70.0 + d.get("spin", 1) * 260.0 * f, al, shadow=(6, 9, 3, 0.4))
            else:
                k = min(1.0, (q - 1.0) * s.fall / 0.6)
                glow_dot(cv, x, y, px * (0.45 + 0.5 * k), (255, 120, 60), al * (1.0 - 0.5 * k))
                smoke(cv, x, y - 0.12 * px * k, px * (0.35 + 0.45 * k), t + i, al * 0.85)
                HR.sprite(cv, s.file, x + 0.08 * px, y + 0.04 * px, px * 0.9, 70.0 + d.get("spin", 1) * 260.0, al * 0.9, shadow=(6, 9, 3, 0.4))
REGISTRY["FallingStagesFX"] = FallingStagesFX
