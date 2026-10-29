"""fc_hero — hero-asset helpers shared by fc_actors / fc_spec / preflight (lessons L012-L014, HERO_LIB).

  sprite(file, len_px, ...)      draw a hero_lib / icons_hf 3D PBR sprite at an on-screen LENGTH (px along its +X heading)
  view_km(view)                  on-screen width of a mapr3 view in km
  size_for(view, size)           hero on-screen length from the camera width: size = dict(close_px, wide_px, k_close, k_wide)
                                 (log-interpolated: big in the tracking close-up, smaller - never tiny - when pulled back)
  geo_along(pts, u)              (lon, lat, heading_deg) at fraction u of a geo polyline (mercator arc length, same param as screen paths)
  HeroTrackCam(base, shots)      camera wrapper: during each shot the view locks onto an actor's geo_at(t) at width k km
                                 (smooth ramp in/out = 'hero close-up then pull-back'); outside shots it is the base EaseCam
  LIB / lib_item(id)             geo_template/assets/hero_lib/HERO_LIB.json registry (candidate / approved reusable 3D assets + FX presets)
No 2D procedural primitives here (preflight [no-2d-procedural-art] scans this module)."""
import os, math, json, numpy as np, skia
from PIL import Image
import gt
M = gt.M
TPL = os.path.dirname(os.path.abspath(__file__))
LIB_DIR = f"{TPL}/assets/hero_lib"; LIB_JSON = f"{LIB_DIR}/HERO_LIB.json"
_SAMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
_IMG = {}

def _path(f):
    for d in (LIB_DIR, f"{TPL}/assets/icons_hf"):
        if os.path.exists(f"{d}/{f}"): return f"{d}/{f}"
    raise FileNotFoundError(f)

def _load(f, shadow):
    key = (f, shadow)
    if key in _IMG: return _IMG[key]
    pil = Image.open(_path(f)).convert("RGBA"); a = np.asarray(pil)[..., 3]
    ys, xs = np.where(a > 12); pil = pil.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    arr = np.ascontiguousarray(np.asarray(pil, dtype=np.uint8)); im = skia.Image.fromarray(arr, colorType=skia.kRGBA_8888_ColorType)
    pad = 24; surf = skia.Surface(arr.shape[1] + 2 * pad, arr.shape[0] + 2 * pad); c = surf.getCanvas()
    p = skia.Paint(AntiAlias=True)
    if shadow:   # sun-direction OFFSET shadow (dx, dy, blur, alpha) - no symmetric glow halo around the sprite
        dx, dy, bl, al = shadow
        p.setImageFilter(skia.ImageFilters.DropShadow(dx, dy, bl, bl, skia.Color4f(0.0, 0.02, 0.05, al)))
    c.drawImage(im, float(pad), float(pad), _SAMP, p)
    out = (surf.makeImageSnapshot(), float(arr.shape[1]), pad)
    _IMG[key] = out; return out

_CF = {}
def livery_filter(liv):
    """(t690u) asset look variants without new art: dict(hue=deg, sat=x, warm=x (golden hour), dark=x (dusk/night), grey=x (overcast))."""
    if not liv: return None
    key = json.dumps(liv, sort_keys=True)
    if key in _CF: return _CF[key]
    h = math.radians(liv.get("hue", 0.0)); c, s_ = math.cos(h), math.sin(h)
    R = np.array([[.213 + c * .787 - s_ * .213, .715 - c * .715 - s_ * .715, .072 - c * .072 + s_ * .928],
                  [.213 - c * .213 + s_ * .143, .715 + c * .285 + s_ * .140, .072 - c * .072 - s_ * .283],
                  [.213 - c * .213 - s_ * .787, .715 - c * .715 + s_ * .715, .072 + c * .928 + s_ * .072]])
    sat = liv.get("sat", 1.0) * (1.0 - liv.get("grey", 0.0) * 0.6); L = np.array([.2126, .7152, .0722])
    S = (1 - sat) * np.outer(np.ones(3), L) + sat * np.eye(3); Mx = S @ R
    gain = np.array([1.0 + 0.12 * liv.get("warm", 0), 1.0 + 0.02 * liv.get("warm", 0), 1.0 - 0.14 * liv.get("warm", 0)]) * (1.0 - 0.45 * liv.get("dark", 0))
    Mx = Mx * gain[:, None]; m = [0.0] * 20
    for i in range(3):
        for j in range(3): m[i * 5 + j] = float(Mx[i, j])
    m[18] = 1.0; _CF[key] = skia.ColorFilters.Matrix(m); return _CF[key]
def sprite(cv, f, x, y, len_px, ang_deg=0.0, al=1.0, shadow=(5.0, 7.0, 2.5, 0.45), clip_u=None, livery=None):
    """draw sprite `f` centred at (x,y), rotated to ang_deg, scaled so its trimmed body is len_px long."""
    if al <= 0.01 or len_px <= 1: return
    im, w0, pad = _load(f, tuple(shadow) if shadow else None); k = float(len_px) / w0
    cv.save(); cv.translate(float(x), float(y)); cv.rotate(float(ang_deg)); cv.scale(k, k)
    p = skia.Paint(AntiAlias=True); p.setAlphaf(float(max(0.0, min(1.0, al))))
    if livery: p.setColorFilter(livery_filter(livery))
    cv.drawImage(im, -im.width() / 2.0, -im.height() / 2.0, _SAMP, p)
    cv.restore()

def lat_of(my): return math.degrees(2 * math.atan(math.exp(my)) - math.pi / 2)
def view_km(view): return gt.W / view[2] * 6371.0 * math.cos(math.radians(lat_of(view[1])))

def size_for(view, size):
    if not isinstance(size, dict): return float(size)
    k = view_km(view); kc, kw = size.get("k_close", 60.0), size.get("k_wide", 3000.0)
    u = min(1.0, max(0.0, (math.log(k) - math.log(kc)) / max(1e-6, math.log(kw) - math.log(kc))))
    return math.exp(math.log(size["close_px"]) + (math.log(size["wide_px"]) - math.log(size["close_px"])) * u)

def geo_along(pts, u):
    xy = np.array([M.merc(p[0], p[1]) for p in pts], float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
    s = min(max(u, 0.0), 1.0) * d[-1]; i = int(min(len(d) - 2, max(0, np.searchsorted(d, s, side="right") - 1)))
    f = (s - d[i]) / max(1e-12, d[i + 1] - d[i]); x, y = xy[i] + (xy[i + 1] - xy[i]) * f
    hd = math.degrees(math.atan2(-(xy[i + 1][1] - xy[i][1]), xy[i + 1][0] - xy[i][0]))   # screen heading (y down)
    lon = math.degrees(x); return (lon, lat_of(y), hd)

def _ss(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

class HeroTrackCam:
    """shots = [dict(actor=<actor>, t0, t1, k=km width, rin=0.6, rout=0.9, off=(dx_px, dy_px))].
    The actor must implement geo_at(t) -> (lon, lat).  off places the hero off-centre (e.g. lead room ahead of a ship)."""
    def __init__(s, base, shots):
        s.base = base; s.shots = shots
    def __getattr__(s, k): return getattr(s.base, k)
    def bind(s, tl): s.base.bind(tl)
    def weight(s, t):
        best = (0.0, None)
        for sh in s.shots:
            a, b = sh["t0"], sh["t1"]
            if not (a <= t <= b): continue
            w = min(_ss((t - a) / sh.get("rin", 0.6)) if sh.get("rin", 0.6) > 0 else 1.0,
                    _ss((b - t) / sh.get("rout", 0.9)) if sh.get("rout", 0.9) > 0 else 1.0)
            if w > best[0]: best = (w, sh)
        return best
    def _anchor(s, sh, t):
        """(t690u) staging presets - where the camera looks during the shot:
          topdown_dive   lock on the hero, zoom from the base view straight down onto it (kourou-rocket)
          frame_entry    camera HOLDS on the point the hero reaches at hold_t; the ship sails into frame and through it
          lateral_glide  camera glides alongside at `glide` x the hero's speed, so the hull slowly overtakes the frame (parallax vs sea)
          distant_push   lock on the hero from far, slow push-in (k keys) - hero stays modest
          pass_by        no lock (background ship) - use no track at all; listed for the staging log"""
        a = sh["actor"]; pr = sh.get("preset", "topdown_dive")
        if sh.get("release_out") and t > sh["t1"] - sh.get("rout", 0.9):
            # (t686u smooth) pull-back releases the lock: the camera stops chasing a fast hero while it zooms out (no whip pan);
            # the anchor coasts on the hero's velocity at release and decays (tau) -> no velocity step
            tr_ = sh["t1"] - sh.get("rout", 0.9); tau = 0.5; p0 = a.geo_at(tr_)[:2]; p1 = a.geo_at(tr_ - 0.05)[:2]
            c = tau * (1.0 - math.exp(-(t - tr_) / tau)) / 0.05
            return (p0[0] + (p0[0] - p1[0]) * c, p0[1] + (p0[1] - p1[1]) * c)
        if pr == "frame_entry" and sh.get("hold_t") is not None: return a.geo_at(sh["hold_t"])[:2]
        if pr == "lateral_glide":
            tm = sh.get("hold_t") if sh.get("hold_t") is not None else 0.5 * (sh["t0"] + sh["t1"])
            return a.geo_at(tm + sh.get("glide", 0.55) * (t - tm))[:2]
        return a.geo_at(t)[:2]
    def target(s, sh, t):
        lon, lat = s._anchor(sh, t); v = M.mview(lon, lat, 1.0)
        k = sh["k"]
        if isinstance(k, (list, tuple)):   # [(t, km), ...] log-interpolated zoom keys inside the shot
            ks = sorted(k); k = ks[0][1] if t <= ks[0][0] else ks[-1][1]
            for (a, ka), (b, kb) in zip(ks, ks[1:]):
                if a <= t <= b: k = math.exp(math.log(ka) + (math.log(kb) - math.log(ka)) * _ss((t - a) / max(1e-6, b - a))); break
        sc_ = gt.W / (k / (6371.0 * math.cos(math.radians(lat))))
        dx, dy = sh.get("off", (0.0, 0.0))
        return (v[0] - dx / sc_, v[1] + dy / sc_, sc_)
    def view(s, t):
        v = s.base.view(t); w, sh = s.weight(t)
        if not sh or w <= 0: return v
        return M.lerpview(v, s.target(sh, t), w)

def hero_windows(cam):
    """[(actor, t_full0, t_full1)] fully-locked part of every hero shot (used by the [hero-size] gate)."""
    out = []
    for sh in getattr(cam, "shots", []):
        out.append((sh["actor"], sh["t0"] + sh.get("rin", 0.6), sh["t1"] - sh.get("rout", 0.9)))
    return out

def lib():
    return json.load(open(LIB_JSON)) if os.path.exists(LIB_JSON) else {"items": {}}
def lib_item(i):
    it = lib()["items"].get(i)
    if it is None: raise KeyError(f"hero_lib item {i!r} not in {LIB_JSON}")
    return it
