"""fc_truefleet (t701u/t702u "크게 나온 배와 작게 나온 배가 같이 있는 장면은 아마추어같아 / 현실성있게"): TRUE-SCALE ships.
Every ship is drawn at its real length in metres x the camera's ground scale (px per metre at the ship's latitude), so all ships in a
frame share one ground scale (realistic aerial perspective) and a zooming camera never changes a hull relative to the sea / its wake.

  true_px(view, lat, length_m)            -> on-screen hull length in px
  true_size(length_m)                     -> HeroShipFX `size` dict that is exactly true scale (px ∝ 1/view width, k 0.15..400 km)
  speed_prog(route, speed_mps, t_dur, u0) -> HeroShipFX `prog` keys for a constant real speed (no PCHIP acceleration / speed-ups)
  TrueFleetFX(t0, t1, ships=[...])        -> fleet of true-scale ships; each ship either
        dict(route=<spline pts>, speed=m/s, s0=m along route, length_m, file, wake=True)   moving (coupled world-space wake), or
        dict(at=[lon,lat], heading=deg (screen, 0=east, 90=south), length_m, file)          anchored / moored (slow yaw swing, no wake)
  ships_on_screen(view, t) on both classes -> [(x, y, px, length_m)] for the [mixed-scale-ships] gate (fc_capgate)."""
import math, numpy as np, skia
import gt, fc_actors as FA, fc_hero as HR, fc_shipscale as SS

M = gt.M; W, H = gt.W, gt.H
R_E = 6371000.0
SHIP_LEN_M = {"container_neopanamax_photoreal_3d.png": 240.0}   # hull length the asset depicts (13 x 40' bays + bridge, beam ~51 m)
def ship_len(file, default=240.0): return SHIP_LEN_M.get(file, default)
def px_per_m(view, lat): return view[2] / (R_E * math.cos(math.radians(lat)))
def true_px(view, lat, length_m): return px_per_m(view, lat) * length_m
def true_size(length_m, lat):
    """size dict for HeroShipFX/HR.size_for that is exact true scale between k 0.15 and 400 km (size_for log-interpolates; px*k const).
    size_for uses the view-centre latitude; the hero is at the view centre in its shots, elsewhere the error is < 0.1 % in Panama."""
    c = length_m * W / 1000.0          # px * km
    return dict(close_px=c / 0.15, k_close=0.15, wide_px=c / 400.0, k_wide=400.0, true_m=length_m)
def route_len_m(pts):
    xy = np.array([M.merc(p[0], p[1]) for p in pts], float); lat = np.array([p[1] for p in pts], float)
    seg = np.hypot(*np.diff(xy, axis=0).T) * R_E * np.cos(np.radians(0.5 * (lat[1:] + lat[:-1])))
    return float(seg.sum())
def speed_prog(pts, speed_mps, dur, u0=0.5):
    """constant-speed progress keys [(t_rel, u)]: u(t) = u0 + v t / L (two keys -> PCHIP is linear)."""
    L = route_len_m(pts); return [[0.0, u0], [float(dur), u0 + speed_mps * dur / L]]

def _hero_ships_on_screen(s, view, t):
    al = s.env(t)
    if not al: return []
    lon, lat, _ = s.geo_at(t); x, y = FA._sc(view, (lon, lat)); px = s.hero_px(view, t)
    return [(x, y, px, s.size.get("true_m", ship_len(s.file)), s.file, float(al))]
FA.HeroShipFX.ships_on_screen = _hero_ships_on_screen
_hero_px0 = FA.HeroShipFX.hero_px
def _hero_px(s, view, t):
    """(t703u) true-scale size dicts follow the readable-scale policy: true in close shots, eased to the readable floor when wide."""
    if isinstance(s.size, dict) and s.size.get("true_m"):
        lon, lat, _ = s.geo_at(t); return SS.draw_px(view, lat, s.size["true_m"])
    return _hero_px0(s, view, t)
FA.HeroShipFX.hero_px = _hero_px
FA.HeroShipFX.scale_factor = lambda s, view, t: SS.factor(view)

def _sst(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
_SHADOW_IMG = {}
def _shadow_img(f):
    """hull silhouette (alpha only, dark navy) for the world-fixed cast shadow."""
    if f in _SHADOW_IMG: return _SHADOW_IMG[f]
    im, w0, pad = HR._load(f, None); sf = skia.Surface(im.width(), im.height()); c = sf.getCanvas(); c.clear(skia.Color4f(0, 0, 0, 0))
    p = skia.Paint(ColorFilter=skia.ColorFilters.Blend(skia.Color(0, 6, 14), skia.BlendMode.kSrcIn)); c.drawImage(im, 0, 0, HR._SAMP, p)
    _SHADOW_IMG[f] = (sf.makeImageSnapshot(), w0); return _SHADOW_IMG[f]
def sun_sprite(cv, f, x, y, L, ang, al, livery=None, pol=None, fs=None):
    """(t703u realism points) photoreal hull + ONE world-fixed sun: the cast shadow is offset along the plate's sun direction
    (SS.POLICY sun_dir, screen space, the same for every ship and heading) by sun_len hull lengths, blurred sun_blur hull lengths -
    unlike the old baked DropShadow, which rotated with the hull.  Then the hull without a baked shadow."""
    pol = pol or SS.POLICY
    if al <= 0.01 or L <= 1: return
    if L > 14:
        im, w0 = _shadow_img(f); k = float(L) / w0; dx, dy = pol["sun_dir"]; n = math.hypot(dx, dy) or 1.0; o = pol["sun_len"] * L
        cv.save(); cv.translate(float(x + dx / n * o), float(y + dy / n * o)); cv.rotate(float(ang)); cv.scale(k, k)
        bl = max(0.6, pol["sun_blur"] * L) / k
        p = skia.Paint(AntiAlias=True, ImageFilter=skia.ImageFilters.Blur(bl, bl)); p.setAlphaf(float(min(1.0, al * pol["sun_a"])))
        cv.drawImage(im, -im.width() / 2.0, -im.height() / 2.0, HR._SAMP, p); cv.restore()
    iw = SS.icon_w(fs, pol) if fs else 0.0
    if iw > 0.01 and L > 14:   # icon mode (wide shots): GGT cut-out rim around the same photoreal hull
        im, w0 = _shadow_img(f); k = float(L) / w0; r = pol.get("icon_rim", 2.3) / k
        cv.save(); cv.translate(float(x), float(y)); cv.rotate(float(ang)); cv.scale(k, k)
        p = skia.Paint(AntiAlias=True, ImageFilter=skia.ImageFilters.Dilate(r, r), ColorFilter=skia.ColorFilters.Blend(skia.Color(245, 245, 245), skia.BlendMode.kSrcIn))
        p.setAlphaf(float(min(1.0, al * iw * 0.95))); cv.drawImage(im, -im.width() / 2.0, -im.height() / 2.0, HR._SAMP, p); cv.restore()
    HR.sprite(cv, f, x, y, L, ang, al, shadow=None, livery=livery)

class TrueFleetFX(FA.FCActor):
    z = 19; phenomenon = True; vehicle = True; wake = True; shows = {"ship"}
    def __init__(s, t0, t1, ships, wake_photo=None, key=True, max_factor=None, declutter=True, fade_km=None, **kw):
        kw.setdefault("fi", 0.4); kw.setdefault("fo", 0.4); super().__init__(t0, t1, **kw)
        s.max_factor = max_factor; s.declutter = declutter; s.fade_km = fade_km
        s.key = bool(key)   # background traffic (lock chambers, canal transits) is not a key hold subject
        s.wp = dict(wake_photo or dict(file="wake_photoreal_matte.png", length=2.9, boil=0.018))
        s.ships = []
        for sh in ships:
            sh = dict(sh); sh.setdefault("file", "container_neopanamax_photoreal_3d.png"); sh.setdefault("length_m", ship_len(sh["file"]))
            if "route" in sh:
                sh["route"] = [tuple(p) for p in sh["route"]]; sh["Lm"] = route_len_m(sh["route"])
                sh["du"] = 0.15 * sh["length_m"] / sh["Lm"]          # world stamp spacing: 0.15 hull lengths (fixed -> world-anchored)
            s.ships.append(sh)
        # [quality] gate: a vehicle actor carries its real geo path (moving routes, or the anchorage positions)
        s.path = [p for sh in s.ships for p in (sh["route"] if "route" in sh else [tuple(sh["at"])])]
    def _state(s, sh, view, t):
        dt = t - s.t0
        if "route" in sh:
            u = (sh.get("s0", 0.0) + sh.get("speed", 6.0) * dt) / sh["Lm"]
            lon, lat, _ = HR.geo_along(sh["route"], u); x, y = FA._sc(view, (lon, lat))
            pa = FA.screen_path(view, sh["route"]); pm = skia.PathMeasure(pa, False); Lp = pm.getLength()
            pt = pm.getPosTan(float(Lp * min(max(u, 0.0), 1.0)))
            ang = math.degrees(math.atan2(pt[1].y(), pt[1].x())) if pt else 0.0
            return x, y, lat, ang, u, pm, Lp
        lon, lat = sh["at"]; x, y = FA._sc(view, (lon, lat))
        ang = sh.get("heading", 0.0) + sh.get("swing", 1.2) * math.sin(0.21 * t + 1.7 * hash(tuple(sh["at"])) % 6.28)
        return x, y, lat, ang, None, None, None
    def _layout(s, view, t):
        """(t703u readable scale) per ship: state, drawn px (frame factor, capped by max_factor for ships that must fit a structure,
        e.g. lock chambers - the chambers are true scale, so the hulls must fit them) and a visibility weight: fades smoothly as the camera
        widens past fade_km=(k0, k1) km (queues / lock ships leave before they would crowd a wide frame) and when
        its drawn hull overlaps a higher-priority (earlier-listed) ship (declutter, GGT keeps every ship clear of the others)."""
        f = SS.factor(view); fmax = s.max_factor; out = []
        for i, sh in enumerate(s.ships):
            st = s._state(sh, view, t); x, y, lat = st[0], st[1], st[2]
            tp = true_px(view, lat, sh["length_m"]); fd = min(f, fmax) if fmax else f; L = tp * fd
            w = 1.0
            if s.fade_km: k = HR.view_km(view); w *= 1.0 - _sst((k - s.fade_km[0]) / max(1e-6, s.fade_km[1] - s.fade_km[0]))
            dc = SS.POLICY.get("declutter", 0)
            if dc and s.declutter:
                for (x2, y2, L2, w2) in [(o[1][0], o[1][1], o[2], o[3]) for o in out if o[3] > 0.02]:
                    d = math.hypot(x - x2, y - y2) / max(1e-6, 0.5 * (L + L2))
                    w *= _sst((d - dc * 0.75) / (dc * 0.35)) if d < dc * 1.1 else 1.0
            out.append((sh, st, L, w))
        return out
    def ships_on_screen(s, view, t):
        al = s.env(t); out = []
        if not al: return out
        for sh, st, px, w in s._layout(view, t):
            x, y = st[0], st[1]
            if w * al > 0.02 and -px < x < W + px and -px < y < H + px: out.append((x, y, px, sh["length_m"], sh["file"], float(w * al)))
        return out
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        for sh, st, L, w in s._layout(view, t):
            x, y, lat, ang, u, pm, Lp = st; a_ = al * w
            if a_ < 0.01: continue
            if not (-3 * L - 50 < x < W + 3 * L + 50 and -3 * L - 50 < y < H + 3 * L + 50): continue
            if L < 1.2: continue
            fs = L / max(1e-6, true_px(view, lat, sh["length_m"]))
            if u is not None and sh.get("wake", True) and L > 6:
                FA.coupled_wake(cv, pm, Lp, u, sh["du"], x, y, ang, L, t, a_ * sh.get("wake_a", 1.0) * (1.0 - 0.45 * SS.icon_w(fs)), scale_f=fs, **s.wp)
            sun_sprite(cv, sh["file"], x, y, L, ang, a_, fs=fs)
FA.REGISTRY["TrueFleetFX"] = TrueFleetFX
FA._SUN_SPRITE = sun_sprite
