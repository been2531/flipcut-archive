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
import gt, fc_actors as FA, fc_hero as HR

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
    if not s.env(t): return []
    lon, lat, _ = s.geo_at(t); x, y = FA._sc(view, (lon, lat)); px = s.hero_px(view, t)
    return [(x, y, px, s.size.get("true_m", ship_len(s.file)), s.file)]
FA.HeroShipFX.ships_on_screen = _hero_ships_on_screen

class TrueFleetFX(FA.FCActor):
    z = 19; phenomenon = True; vehicle = True; wake = True; shows = {"ship"}
    def __init__(s, t0, t1, ships, wake_photo=None, key=True, **kw):
        kw.setdefault("fi", 0.4); kw.setdefault("fo", 0.4); super().__init__(t0, t1, **kw)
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
    def ships_on_screen(s, view, t):
        al = s.env(t); out = []
        if not al: return out
        for sh in s.ships:
            x, y, lat, ang, *_ = s._state(sh, view, t); px = true_px(view, lat, sh["length_m"])
            if -px < x < W + px and -px < y < H + px: out.append((x, y, px, sh["length_m"], sh["file"]))
        return out
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        for sh in s.ships:
            x, y, lat, ang, u, pm, Lp = s._state(sh, view, t); L = true_px(view, lat, sh["length_m"])
            if not (-3 * L - 50 < x < W + 3 * L + 50 and -3 * L - 50 < y < H + 3 * L + 50): continue
            if L < 1.2: continue
            if u is not None and sh.get("wake", True) and L > 6:
                FA.coupled_wake(cv, pm, Lp, u, sh["du"], x, y, ang, L, t, al * sh.get("wake_a", 1.0), **s.wp)
            HR.sprite(cv, sh["file"], x, y, L, ang, al, shadow=(L * 0.022, L * 0.034, L * 0.022, 0.62) if L > 40 else None)
FA.REGISTRY["TrueFleetFX"] = TrueFleetFX
