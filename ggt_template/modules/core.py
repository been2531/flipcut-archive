"""Shared projection, camera, style and data helpers for GGT factory modules."""
from __future__ import annotations
import contextvars
import json, math, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
W, H = 1080, 1920

try:  # machine-resolved inputs (font / basemap plate / caches)
    from .. import paths as _paths
    from ..paths import (FONT_PATH, BM_EQ, MERC_CACHE, PINNED_MERC,  # noqa: F401
                         NE_DIR, ne_shp, font_file)
except Exception:  # imported as top-level `modules` (demo/sample scripts)
    import sys as _sys
    _sys.path.insert(0, str(ROOT))
    from paths import (FONT_PATH, BM_EQ, MERC_CACHE, PINNED_MERC,  # noqa: F401
                       NE_DIR, ne_shp, font_file)
BM_EQ = str(BM_EQ) if BM_EQ else ''
MERC_CACHE = str(MERC_CACHE)
MERC_W = 4096
# Render-time mercator width. Default matches frozen module proofs (4096).
# Episodes may raise this (via MERC_SIZE.set) so a high-res Blue Marble
# source is not downsampled below the output pixel rate.
MERC_SIZE = contextvars.ContextVar('ggt_merc_size', default=MERC_W)

# Per-module crop/project style. A's approved stills used a no-wrap, truncating
# crop; B's used dateline wrap + round() (and optional tilt). Set this before
# building a plan (FactionTint defaults) and before render_still.
CROP_MODE = contextvars.ContextVar('ggt_crop_mode', default='wrap_b')
A_STYLE_MODULES = frozenset({'flow', 'camera', 'label', 'heatmap'})


def module_crop_mode(mod):
    return 'legacy_a' if str(mod) in A_STYLE_MODULES else 'wrap_b'

CYAN = (72, 214, 224)
CYAN_DIM = (40, 120, 130)
AMBER = (255, 176, 64)
AMBER_HOT = (255, 120, 48)
RED = (220, 64, 56)
WHITE = (255, 255, 255)
INK = (18, 20, 26)
GOLD = (255, 214, 120)

# Camera grammar (QC): glide >= 0.55s; pan <= 0.35 H/s; zoom <= 40%/s
GLIDE_MIN = 0.55
PAN_CAP = 0.35
ZOOM_CAP = 0.40
# 2026-11-16 — hook / cut-transition zoom allowance (owner: "카메라도 답답합니다").
# The 40 %/s cap is the *hold* rule: it keeps a long drift from reading as a
# lurch. It was also being applied to the opening 1.7x hook and to the whip into
# a beat cut, which is exactly where the reference channel moves 2.5–3x in under
# a second (Darien 2.7 s / ~8x). Inside those windows the cap is 1.40/s
# (= 140 %/s, 3.5x the steady cap) and the steady gate is untouched everywhere
# else. `ZOOM_CAP` stays the one number a still cannot exceed outside them.
ZOOM_CAP_HOOK = 1.40
HOOK_ZOOM_WINDOW = 3.0     # the first seconds of the cut (HOOK_3S)
TRANS_ZOOM_LEAD = 0.45     # a fast move is allowed this long before a beat cut
TRANS_ZOOM_TAIL = 0.35     # ... and this long after it
PAN_ACCEL = 1.2
EASE_PEAK = 1.875   # smootherstep max |s'| — plan durations so the peak stays in cap
EASE_ACCEL = 5.77   # smootherstep max |s''|
HOLD_PAN_H_S = 0.0      # house default: locked dwell (opt-in via harvest-copy)
HOLD_ROT_DEG_S = 0.0    # house default: no hold bank
GLIDE_ROLL_DEG_S = 0.0  # house default: no glide roll; opt-in per beat / harvest
HARVEST_HOLD_PAN_H_S = 0.021
HARVEST_HOLD_ROT_DEG_S = 0.55
HARVEST_GLIDE_ROLL_DEG_S = 4.5
GLIDE_ROLL_PEAK = 12.0  # max |d roll / dt| during a glide
GLIDE_ROLL_MAX_DEG = 8.0  # cap absolute bank so mid-dive never blacks the corners
REACT_ZOOM_PEAK = 0.32  # CAM_REACT_DIVE default peak log-zoom rate (under ZOOM_CAP)

# Opt-in camera presets (story.json `camera.preset`). Every triple sits inside
# the QC bands: pan 0.004–0.030 H/s, rot 0.05–0.80 °/s, glide roll whose median
# |d rot/dt| is ≥1.5 °/s and whose peak (rate × 1.875) stays ≤12 °/s.
MOTION_PRESETS = {
    'locked': dict(pan=0.0, rot=0.0, roll=0.0, breath=0.0),
    'drift': dict(pan=0.008, rot=0.14, roll=1.8, breath=0.004),   # near-still, alive
    'cinematic': dict(pan=0.012, rot=0.30, roll=3.4, breath=0.008),
    'punchy': dict(pan=0.020, rot=0.55, roll=5.0, breath=0.010),  # action / military
    # 80-second format default: a hold is never a dead freeze — the frame keeps
    # a monotone micro push (never a breathing in-and-out, which reads as jitter)
    'living': dict(pan=0.012, rot=0.34, roll=3.2, breath=0.013),
}
MOTION = contextvars.ContextVar('ggt_motion_rates', default=None)
# Living hold: log-zoom rate (per second) of the monotone push inside a hold.
# 0 keeps the frozen locked look; the 80 s format presets put 0.004–0.013 here.
HOLD_BREATH_LOG_S = 0.0
# A hold may drift at most this share of a frame in total. The rate is capped by
# HOLD_DRIFT (0.004–0.030 H/s), but a 19 s hold at 0.015 H/s walks the subject
# 0.29 H off its geography and then releases that offset in one short glide —
# measured as a 1.4 H/s pan spike on the 82 s demo. The integral is clamped, so
# a long hold still breathes but cannot leave the frame.
HOLD_DRIFT_MAX_H = 0.02
HOLD_BREATH = contextvars.ContextVar('ggt_hold_breath', default=None)
# A junction between two back-to-back glides keeps this share of the ease curve,
# so a 3-move hook does not stop dead at every key (see `chain_ease`).
CHAIN_KEEP = 0.62


def hold_breath():
    """Log-zoom rate of the living-hold push (0 = locked frame)."""
    v = HOLD_BREATH.get()
    return HOLD_BREATH_LOG_S if v is None else float(v)


def motion_rates():
    """Hold-pan, hold-rot and glide-roll rates. Harvest/copy keeps the frozen look.

    A story may opt in to a *camera preset* (`story.json` `camera.preset`, set by
    `compile_story` into `MOTION`): the house default is a locked frame, which
    reads as a slideshow on a 58 s cut; the presets below put a measured amount
    of life back inside the QC bands (`HOLD_DRIFT` pan 0.004–0.030 H/s, rot
    0.05–0.80 °/s, `CAM_ROLL` median ≥1.5 °/s, peak ≤12 °/s, bank ≤8°).
    """
    try:
        from .style import is_copy
        if is_copy():
            return (HARVEST_HOLD_PAN_H_S, HARVEST_HOLD_ROT_DEG_S, HARVEST_GLIDE_ROLL_DEG_S)
    except Exception:
        pass
    preset = MOTION.get()
    if preset:
        return preset
    return (HOLD_PAN_H_S, HOLD_ROT_DEG_S, GLIDE_ROLL_DEG_S)


def set_motion_preset(name=None, **override):
    """Activate a camera preset for the plan being compiled. None → house locked."""
    if name is None and not override:
        MOTION.set(None)
        HOLD_BREATH.set(None)
        return None
    if isinstance(name, (tuple, list)) and len(name) == 3:
        rates = tuple(float(v) for v in name)
        MOTION.set(rates)
        HOLD_BREATH.set(0.0)
        return rates
    spec = dict(MOTION_PRESETS.get(str(name or 'cinematic'), MOTION_PRESETS['cinematic']))
    for k, v in override.items():
        if k in ('pan', 'hold_pan'):
            spec['pan'] = float(v)
        elif k in ('rot', 'hold_rot'):
            spec['rot'] = float(v)
        elif k in ('roll', 'glide_roll'):
            spec['roll'] = float(v)
        elif k in ('breath', 'hold_zoom', 'living'):
            spec['breath'] = float(v)
    HOLD_BREATH.set(float(spec.get('breath') or 0.0))
    rates = (float(spec['pan']), float(spec['rot']), float(spec['roll']))
    MOTION.set(rates)
    return rates


CAM_REACT_S = 0.35
SAFE_X0, SAFE_Y0, SAFE_X1, SAFE_Y1 = 54, 192, 1026, 1480
UI_RIGHT_X, UI_RIGHT_Y0, UI_BOTTOM_Y = 990, 880, 1500
WORDS_MAX = 3
NUMBERS_MAX = 1
CLUTTER_MAX = 3
DWELL_MIN = 1.2

def load_json(name):
    p = name if os.path.isabs(str(name)) else DATA / name
    with open(p) as f:
        return json.load(f)

def font(sz):
    return ImageFont.truetype(font_file(), sz)

def ease(u):
    u = min(1.0, max(0.0, u))
    return u*u*u*(u*(6*u-15)+10)

def ease_out(u):
    u = min(1.0, max(0.0, u))
    return 1-(1-u)**3

def spring(u, peak=1.10):
    """0→peak→1 in u∈[0,1] (house pop)."""
    u = min(1.0, max(0.0, u))
    if u < 0.55:
        return peak * ease_out(u/0.55)
    return peak + (1-peak)*ease((u-0.55)/0.45)

def env(t, a, b, din=0.25, dout=0.18):
    if t < a or t > b:
        return 0.0, 0.0
    if t < a+din:
        u = (t-a)/din
        return ease_out(u), spring(u)
    if t > b-dout:
        u = (b-t)/dout
        return ease_out(u), 1.0 + 0.08*(1-u)
    return 1.0, 1.0

def wx(lon, wp=None):
    wp = MERC_SIZE.get() if wp is None else wp
    return (lon+180.0)/360.0*wp

def wy(lat, wp=None):
    wp = MERC_SIZE.get() if wp is None else wp
    r = math.radians(max(-85.0, min(85.0, lat)))
    return (1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*wp

def lat_of(y, wp=None):
    wp = MERC_SIZE.get() if wp is None else wp
    return math.degrees(math.atan(math.sinh(math.pi*(1-2*y/wp))))

def ppd_lat(lat, wp=None):
    wp = MERC_SIZE.get() if wp is None else wp
    return wp/360.0/max(0.08, math.cos(math.radians(lat)))

def great_circle(lon1, lat1, lon2, lat2, n=56):
    """Spherical interpolation; n interior-inclusive samples."""
    p1 = _sph(lon1, lat1); p2 = _sph(lon2, lat2)
    dot = max(-1.0, min(1.0, p1[0]*p2[0]+p1[1]*p2[1]+p1[2]*p2[2]))
    om = math.acos(dot)
    if om < 1e-8:
        return [(lon1, lat1), (lon2, lat2)]
    out = []
    for i in range(n+1):
        t = i/n
        s1 = math.sin((1-t)*om)/math.sin(om); s2 = math.sin(t*om)/math.sin(om)
        x = s1*p1[0]+s2*p2[0]; y = s1*p1[1]+s2*p2[1]; z = s1*p1[2]+s2*p2[2]
        out.append((_lon(x,y,z), _lat(z)))
    return out

def _sph(lon, lat):
    lo, la = math.radians(lon), math.radians(lat)
    c = math.cos(la)
    return (c*math.cos(lo), c*math.sin(lo), math.sin(la))

def _lon(x,y,z):
    return math.degrees(math.atan2(y, x))

def _lat(z):
    return math.degrees(math.asin(max(-1.0, min(1.0, z))))

def polyline_len(pts):
    s = 0.0
    for a,b in zip(pts, pts[1:]):
        s += math.hypot(b[0]-a[0], b[1]-a[1])
    return s or 1.0

def partial(pts, frac):
    if frac <= 0 or len(pts) < 2:
        return [pts[0]] if pts else []
    if frac >= 1:
        return list(pts)
    goal = polyline_len(pts)*frac
    out = [pts[0]]; acc = 0.0
    for p,q in zip(pts, pts[1:]):
        l = math.hypot(q[0]-p[0], q[1]-p[1])
        if acc+l >= goal:
            u = (goal-acc)/max(l, 1e-9)
            out.append((p[0]+(q[0]-p[0])*u, p[1]+(q[1]-p[1])*u))
            return out
        out.append(q); acc += l
    return out

def axis_k(cam):
    """Per-axis mercator scale. Optional cam.kx / cam.ky let a still use a
    non-uniform crop (ref corridor shots whose kx/ky ratio is not 1)."""
    k = float(getattr(cam, 'k', 1.0) or 1.0)
    kx = getattr(cam, 'kx', None)
    ky = getattr(cam, 'ky', None)
    return (float(kx) if kx is not None else k,
            float(ky) if ky is not None else k)


class Cam:
    def __init__(self, lon, lat, hd, rot=0.0, tilt=0.0, fov=50.0, azi=0.0,
                 alt=None, cx=None, cy=None, north_clip_lat=None,
                 kx=None, ky=None):
        self.lon, self.lat, self.hd, self.rot = lon, lat, hd, rot
        self.k = hd * ppd_lat(lat) / H
        self.Xc, self.Yc = wx(lon), wy(lat)
        self.tilt = float(tilt or 0.0)
        self.fov = float(fov or 50.0)
        self.azi = float(azi or 0.0)
        self.alt = alt
        self.cx = cx
        self.cy = cy
        self.north_clip_lat = north_clip_lat
        self.kx = None if kx is None else float(kx)
        self.ky = None if ky is None else float(ky)

    def __call__(self, lon, lat):
        if CROP_MODE.get() != 'legacy_a' and abs(getattr(self, 'tilt', 0.0) or 0.0) > 0.05:
            from .tilt_map import forward
            return forward(lon, lat, self)
        if CROP_MODE.get() == 'legacy_a':
            x = (wx(lon) - self.Xc) / self.k + W / 2
            y = (wy(lat) - self.Yc) / self.k + H / 2
            if abs(self.rot) > 1e-4:
                cx, cy = W/2, H/2
                a = math.radians(self.rot)
                ddx, ddy = x-cx, y-cy
                x = cx + ddx*math.cos(a) - ddy*math.sin(a)
                y = cy + ddx*math.sin(a) + ddy*math.cos(a)
            return x, y
        # Shortest mercator-X to the camera, so Pacific-centred views wrap the dateline.
        # Period MUST be the live merc width (MERC_SIZE), not the harvest default
        # MERC_W=4096: wrapping at 4096 while wx() is in 19200/21248 space folds
        # far-away pins and cable vertices onto the wrong continent.
        kx, ky = axis_k(self)
        dx = wx(lon) - self.Xc
        mw = float(MERC_SIZE.get())
        dx = (dx + mw / 2.0) % mw - mw / 2.0
        x = dx / kx + W / 2
        y = (wy(lat) - self.Yc) / ky + H / 2
        if abs(self.rot) > 0.05:
            cx, cy = W/2, H/2
            # PIL Image.rotate(-rot) matches the standard R_{+rot} matrix in
            # image coordinates (y-down). The 43588fc a=-rot sign was opposite
            # the cropped plate and made overlays slide ~2 r sin(rot).
            a = math.radians(self.rot)
            ddx, ddy = x-cx, y-cy
            x = cx + ddx*math.cos(a) - ddy*math.sin(a)
            y = cy + ddx*math.sin(a) + ddy*math.cos(a)
        return x, y

def chain_ease(u, keep=None):
    """Ease that does not come to a full stop at a key between two glides.

    `plan_glides` gives every arrival its own smootherstep, so a 3-move hook used
    to hit zero velocity at each key and restart — the reference reads as one
    continuous move. Keeping `CHAIN_KEEP` of the linear ramp leaves that share of
    the velocity in the junction while the ease tail still settles (monotone, so
    the jitter metric stays at 0).
    """
    k = CHAIN_KEEP if keep is None else float(keep)
    u = min(1.0, max(0.0, float(u)))
    return (1.0 - k) * u + k * ease(u)


def segment_ease(keys, i, u0, holds):
    """Ease for segment i (keys[i] → keys[i+1]) at local progress `u0`.

    A key *between two moves* is a junction: velocity must not fall to zero
    there, or a 3-move hook reads as three stop-start hops. `chain_ease` is used
    on both sides of the junction so the incoming and outgoing segments leave the
    same share of velocity at the key (a one-sided chain still stepped 0 → 0.38
    of peak, measured as a 1.7 H/s² accel spike on the 82 s demo).
    """
    holds = holds or set()
    a = keys[i]
    if round(a[0], 4) in holds:
        return u0                                  # inside a hold: linear drift only
    if float(a[0]) >= HOOK_CHAIN_WINDOW:
        # outside the opening the house ease stays exactly as frozen: the chain
        # carry is an opening device, and applying it to every hop raised the
        # incheon 1950 peak pan accel from 1.18 to 1.44 H/s² (CAM_SMOOTH).
        return ease(u0)
    junction_in = i >= 1 and round(keys[i - 1][0], 4) not in holds
    junction_out = (i + 2 < len(keys)
                    and round(keys[i + 1][0], 4) not in holds
                    and round(keys[i + 1][0], 4) != round(a[0], 4))
    if junction_in or junction_out:
        return chain_ease(u0)
    return ease(u0)


def interpolate_cam(keys, t, holds=None):
    """keys: [(t,lon,lat,hd), ...] sorted. Ease between keys unless the start time is a hold."""
    holds = holds or set()
    if t <= keys[0][0]:
        k = keys[0]; return k[1], k[2], k[3]
    if t >= keys[-1][0]:
        k = keys[-1]; return k[1], k[2], k[3]
    for i, (a, b) in enumerate(zip(keys, keys[1:])):
        if a[0] <= t <= b[0]:
            u0 = (t-a[0])/max(1e-6, b[0]-a[0])
            u = segment_ease(keys, i, u0, holds)
            lon = a[1] + (b[1]-a[1])*u
            # unwrap lon for short path
            dlo = b[1]-a[1]
            if dlo > 180: lon = a[1] + (dlo-360)*u
            if dlo < -180: lon = a[1] + (dlo+360)*u
            lat = a[2] + (b[2]-a[2])*u
            hd = math.exp(math.log(a[3]) + (math.log(b[3])-math.log(a[3]))*u)
            return lon, lat, hd
    k = keys[-1]
    return k[1], k[2], k[3]

_HOLD_TAPER_S = 0.45


def _tapered_pan_dt(elapsed, hold_len, taper=_HOLD_TAPER_S):
    """Integral of a unit-rate that ramps to 0 over the last `taper` seconds."""
    if hold_len <= 1e-9:
        return 0.0
    elapsed = max(0.0, min(float(elapsed), float(hold_len)))
    if hold_len <= taper:
        return elapsed - (elapsed * elapsed) / (2.0 * hold_len)
    full = hold_len - taper
    if elapsed <= full:
        return elapsed
    u = (elapsed - full) / taper
    return full + taper * (u - 0.5 * u * u)


def _hold_rot_offset(elapsed, hold_len, taper=_HOLD_TAPER_S):
    """Live-hold bank that returns to 0 at the hold end (no landing snap)."""
    if hold_len <= 1e-9:
        return 0.0
    elapsed = max(0.0, min(float(elapsed), float(hold_len)))
    cap = GLIDE_ROLL_MAX_DEG
    fade = taper
    _hold_rot = motion_rates()[1]
    for _ in range(4):
        peak = min(cap, _hold_rot * max(0.0, hold_len - fade))
        need = (peak * EASE_PEAK / GLIDE_ROLL_PEAK) if peak > 1e-6 else taper
        fade = max(taper, need)
        if fade > hold_len:
            fade = hold_len
            break
    if hold_len <= fade + 1e-9:
        peak = min(cap, _hold_rot * hold_len * 0.5)
        return peak * math.sin(math.pi * (elapsed / hold_len))
    grow = hold_len - fade
    if elapsed <= grow:
        return min(cap, _hold_rot * elapsed)
    peak = min(cap, _hold_rot * grow)
    u = (elapsed - grow) / max(fade, 1e-6)
    return peak * (1.0 - ease(u))


def apply_hold_drift(lon, lat, hd, t, keys, holds):
    """Subtle pan + rotation during holds (HOLD_DRIFT), released in the next glide.

    Pan offset is *local to its hold*: it ramps in, eases out over the last
    ~0.45 s and is then blended back to the authored pose across the following
    glide, so the frame never snaps at the landing and the offset can never
    accumulate. The old version summed every earlier hold and kept the total
    (`so a later glide-start key does not snap the frame back`), which is fine
    at the house rate of 0 — but once a story opts in to a drift preset the sum
    walks the subject off its geography (measured on the Inchon pass: 0.6° of
    accumulated drift by t=25 s, i.e. the "261 ships" frame was pointed at the
    coast instead of the fleet).

    Rotation is live-hold only and returns to 0 at the hold end, so a glide can
    bank inside ±8° without sitting on a leftover +8° that snaps back on landing.
    """
    holds = holds or set()
    pan = motion_rates()[0]
    if (pan <= 1e-9 and motion_rates()[1] <= 1e-9) or not keys or len(keys) < 2:
        return lon, lat, hd, 0.0
    off_lo = off_la = off_rot = 0.0
    off_log = 0.0
    breath = hold_breath()
    seg = None
    for i, (a, b) in enumerate(zip(keys, keys[1:])):
        if a[0] <= t <= b[0]:
            seg = (i, a, b)
            break
    if seg is None or t <= keys[0][0]:
        return lon, lat, hd, 0.0
    i, a, b = seg
    # A hold that is followed by a short move (a snap / cut, < 0.8 s) stays
    # still: its drift offset would have to be released inside that move, and a
    # 0.02 H offset released in 0.55 s costs 1.8 H/s² of accel — over
    # PAN_ACCEL. Long holds keep the living drift.
    nxt_glide = (keys[i + 2][0] - keys[i + 1][0]) if (i + 2 < len(keys)) else 1e9
    if round(a[0], 4) in holds and nxt_glide < 0.8:
        return lon, lat, hd, 0.0
    if round(a[0], 4) in holds:
        # inside (or at the end of) a hold: local ramp
        el = max(0.0, t - a[0])
        hl = max(1e-6, b[0] - a[0])
        dt = min(_tapered_pan_dt(el, hl), HOLD_DRIFT_MAX_H / max(pan, 1e-9))
        off_lo = pan * dt * a[3] * 0.92
        off_la = pan * dt * a[3] * 0.39
        off_rot = _hold_rot_offset(el, hl)
        if breath > 1e-9:
            off_log = -breath * dt          # monotone push in, stops at the hold end
    else:
        # a glide: release the offset the previous hold ended with
        prev = keys[i - 1] if i >= 1 else None
        if (b[0] - a[0]) < 0.8:
            # short move: its hold was frozen (see above), so there is no offset
            # to release — releasing one anyway appeared from nowhere at the
            # glide start (measured 17.9 H/s² on the 82 s demo).
            return lon, lat, hd, 0.0
        if prev is not None and round(prev[0], 4) in holds:
            hl = max(1e-6, a[0] - prev[0])
            dt = min(_tapered_pan_dt(hl, hl), HOLD_DRIFT_MAX_H / max(pan, 1e-9))
            # Release the offset on its own clock, rate-limited: fading it over
            # the whole glide put a 0.02 H offset into a 0.55 s snap and measured
            # 0.31 H/s + 1.7 H/s² (over PAN_CAP / PAN_ACCEL). The offset is gone in
            # |offset| / (0.30 * PAN_CAP) seconds whatever the next move is.
            lo_off = pan * dt * prev[3] * 0.92
            la_off = pan * dt * prev[3] * 0.39
            ro_off = _hold_rot_offset(hl, hl)
            el2 = max(0.0, t - a[0])
            # half-cosine release: zero slope at both ends, peak rate
            # |offset_H| * π / (2 * t_rel) inside a third of the pan cap.
            # The offset is in DEGREES (rate × seconds × hd), so divide by hd to
            # get frame heights — using it raw made t_rel 2.2 s on a 0.55 s snap
            # and the offset stepped 0.018 H at the beat cut.
            hd_here = max(1e-6, float(a[3]))
            off_h = abs(pan * dt * 0.92)
            seg = max(1e-6, b[0] - a[0])
            t_rel = max(0.50, off_h * math.pi / max(0.60 * PAN_CAP, 1e-9))
            t_rel = min(t_rel, max(0.50, 0.6 * seg))
            t_rel_rot = max(0.50, abs(ro_off) * math.pi / max(1.0 * GLIDE_ROLL_PEAK, 1e-9))
            t_rel_rot = min(t_rel_rot, max(0.50, 0.6 * seg))
            dec = 0.5 * (1.0 + math.cos(math.pi * min(1.0, el2 / t_rel)))
            dec_rot = 0.5 * (1.0 + math.cos(math.pi * min(1.0, el2 / t_rel_rot)))
            off_lo = lo_off * dec
            off_la = la_off * dec
            off_rot = ro_off * dec_rot
            if breath > 1e-9:
                off_log = -breath * dt * dec
    if off_rot:
        off_rot = math.copysign(min(abs(off_rot), GLIDE_ROLL_MAX_DEG), off_rot)
    if abs(off_log) > 1e-9:
        hd = hd * math.exp(off_log)
    return lon + off_lo, lat + off_la, hd, off_rot


def glide_need(pan_h, zoom_frac, zoom_cap=ZOOM_CAP):
    """Minimum glide duration so the ease-curve peak stays inside CAM_SMOOTH caps."""
    t_pan = (pan_h * EASE_PEAK / PAN_CAP) if pan_h > 1e-6 else 0.0
    t_zoom = (zoom_frac * EASE_PEAK / zoom_cap) if zoom_frac > 1e-6 else 0.0
    t_acc = math.sqrt(EASE_ACCEL * pan_h / PAN_ACCEL) if pan_h > 1e-6 else 0.0
    return max(GLIDE_MIN, t_pan, t_zoom, t_acc)


def zoom_bands(cuts=(), hook_window=HOOK_ZOOM_WINDOW):
    """Intervals where ZOOM_CAP_HOOK applies: the hook, then each beat cut."""
    out = [(0.0, float(hook_window), ZOOM_CAP_HOOK)]
    for c in cuts or ():
        c = float(c)
        if c <= float(hook_window) + 1e-9:
            continue                       # inside the hook band already
        out.append((max(0.0, c - TRANS_ZOOM_LEAD), c + TRANS_ZOOM_TAIL, ZOOM_CAP_HOOK))
    return out


def zoom_cap_at(t, cuts=(), hook_window=HOOK_ZOOM_WINDOW):
    """Zoom-rate cap at time `t` (per second, log-zoom).

    1.40/s inside the hook window and the ±(0.45/0.35) s band of a beat cut,
    the steady 0.40/s everywhere else.
    """
    t = float(t)
    if t <= float(hook_window) + 1e-9:
        return ZOOM_CAP_HOOK
    for c in cuts or ():
        c = float(c)
        if c - TRANS_ZOOM_LEAD - 1e-9 <= t <= c + TRANS_ZOOM_TAIL + 1e-9:
            return ZOOM_CAP_HOOK
    return ZOOM_CAP


def is_fast_zoom(t, cuts=(), hook_window=HOOK_ZOOM_WINDOW):
    return zoom_cap_at(t, cuts, hook_window) > ZOOM_CAP + 1e-9


def _move_need(plo, pla, phd, nlo, nla, nhd, zoom_cap=ZOOM_CAP):
    dlat = abs(nla - pla)
    dlon = min(abs(nlo - plo), 360 - abs(nlo - plo)) * math.cos(math.radians((pla + nla) / 2.0))
    # Normalise the pan at the *tightest* frame of the move, not the mean: the
    # cap is H/s of the frame on screen, and on a zoom-in glide the same ground
    # speed is fastest at the end (measured: 0.35 planned → 0.376 actual, over
    # the Pusan→Incheon hop). Planning on the mean under-books exactly the hops
    # that dive while they travel.
    pan_h = math.hypot(dlat, dlon) / max(min(phd, nhd), 1e-3)
    zoom_frac = abs(math.log(max(nhd, 1e-6)) - math.log(max(phd, 1e-6)))
    return pan_h, zoom_frac, glide_need(pan_h, zoom_frac, zoom_cap=zoom_cap)


HOOK_CHAIN_WINDOW = 3.05       # shooting window the multi-shot opening covers


def _plan_hook(dests, total, hook_k=1.7, settle=1.0, snap_at=(), hook_cap=ZOOM_CAP):
    """The synthetic 1.7x opening zoom + the glide plan that follows it.

    `hook_cap` is the zoom-rate allowance for the opening move only
    (`ZOOM_CAP_HOOK` inside the 0–3 s hook window); the rest of the cut keeps
    the steady cap.
    """
    # time the next *moving* hop needs — same-pose lines are holds, not hops
    hook_need_full = glide_need(0.0, abs(math.log(max(hook_k, 1e-6))), zoom_cap=hook_cap)
    move_t, next_need = dests[-1][0], 0.0
    for d in dests[1:]:
        pan_h, zoom_frac, need = _move_need(dests[0][1], dests[0][2], dests[0][3],
                                           d[1], d[2], d[3])
        if pan_h >= 1e-4 or zoom_frac >= 1e-4:
            move_t, next_need = d[0], need
            break
    else:
        move_t, next_need = dests[-1][0], 0.0
    if len(dests) >= 2:
        hook_budget = max(0.0, move_t - next_need)
    else:
        hook_budget = max(settle, dests[0][0], hook_need_full, total * 0.25)
    if hook_budget + 1e-6 >= hook_need_full:
        arrive = max(settle, dests[0][0], hook_need_full)
        use_k = hook_k
    else:
        arrive = max(GLIDE_MIN, hook_budget)
        use_k = min(hook_k, max(1.05, math.exp(hook_cap * max(arrive, 1e-6) / EASE_PEAK)))
        arrive = max(arrive, glide_need(0.0, abs(math.log(use_k)), zoom_cap=hook_cap))
        arrive = min(arrive, max(GLIDE_MIN, move_t - next_need))
        # recompute k to match the (possibly clipped) duration
        use_k = min(hook_k, max(1.05, math.exp(hook_cap * max(arrive, 1e-6) / EASE_PEAK)))
    lo, la, hd = dests[0][1], dests[0][2], dests[0][3]
    keys = [(0.0, lo, la, hd * use_k), (arrive, lo, la, hd)]
    holds = {round(arrive, 4)}
    dests_rest = dests[1:] + [(float(total), dests[-1][1], dests[-1][2],
                              dests[-1][3])]
    return keys, holds, dests_rest


def plan_glides(targets, total, hook_k=1.7, settle=1.0, hook_cap=ZOOM_CAP,
                fast_cuts=()):
    """targets: list of (t_arrive, lon, lat, hd). Builds keys + holds honoring GLIDE_MIN and CAM_SMOOTH.

    Hook duration uses log(hook_k) so the ease peak stays ≤ ZOOM_CAP. If later authored
    arrives would starve a glide, the hook shortens (and hook_k shrinks) rather than
    blowing the cap. Glide-start keys (g0) are NEVER holds. Same-pose tails do not
    insert phantom keys (those snapped HOLD_DRIFT back to origin).
    """
    if not targets:
        raise ValueError('no camera targets')
    def _as_dest(item):
        if isinstance(item, dict):
            return (float(item.get('t', item.get('t0', item.get('t_arrive', 0)))),
                    float(item['lon']), float(item['lat']), float(item['hd']),
                    bool(item.get('dive_through')), bool(item.get('snap')))
        return (float(item[0]), float(item[1]), float(item[2]), float(item[3]), False, False)
    raw = [_as_dest(x) for x in targets]
    dests = [(t, lo, la, hd) for t, lo, la, hd, _d, _s in raw]
    dive_at = {round(t, 4) for t, lo, la, hd, d, _s in raw if d}
    # `snap`: a declared hard transition (turn / contrast). It still costs at
    # least GLIDE_MIN because a camera cannot teleport, but it takes the whole
    # budget in one go instead of easing in over a long glide.
    snap_at = {round(t, 4) for t, lo, la, hd, _d, sn in raw if sn}
    if hook_k <= 1.0:
        # The story supplies its own opening shots (a multi-shot hook beat):
        # start on the first shot's pose instead of synthesising the 1.7x hook
        # zoom, so the reference's 0.21/0.84/1.66/2.61 s rhythm survives. Each
        # shot is one eased move over its whole gap — no freeze between them,
        # and `chain_ease` carries the velocity through the junction keys.
        keys = [(0.0, dests[0][1], dests[0][2], dests[0][3])]
        holds = set()
        consumed = 1
        while consumed < len(dests) and dests[consumed][0] <= HOOK_CHAIN_WINDOW + 0.05:
            d = dests[consumed]
            keys.append((d[0], d[1], d[2], d[3]))
            consumed += 1
        holds.add(round(keys[-1][0], 4))
        dests_rest = dests[consumed:] + [(float(total), dests[-1][1], dests[-1][2],
                                          dests[-1][3])]
    else:
        _hook = _plan_hook(dests, total, hook_k, settle, snap_at, hook_cap=hook_cap)
        if _hook is None:
            return [], set()
        keys, holds, dests_rest = _hook
    fast_cuts = {round(float(c), 4) for c in (fast_cuts or ())}
    for nt, nlo, nla, nhd in dests_rest:
        pt, plo, pla, phd = keys[-1]
        if nt <= pt + 1e-6:
            continue  # authored arrive is behind the plan (hook overran it)
        # a hop that lands on a declared cut may whip: the zoom allowance is the
        # transition cap, so a 2–3x punch fits in the 0.45 s before the cut
        cap_here = ZOOM_CAP_HOOK if round(nt, 4) in fast_cuts else ZOOM_CAP
        pan_h, zoom_frac, need = _move_need(plo, pla, phd, nlo, nla, nhd, zoom_cap=cap_here)
        scale = max(phd, nhd, 1e-6) / max(min(phd, nhd), 1e-6)
        if round(nt, 4) in snap_at and nt - pt > GLIDE_MIN + 0.05:
            if need <= GLIDE_MIN + 0.05:
                # a snap keeps the frame alive up to its fast move: the previous
                # pose stays a hold (living drift), then the move takes GLIDE_MIN
                keys.append((nt - GLIDE_MIN, plo, pla, phd))
                keys.append((nt, nlo, nla, nhd))
                holds.add(round(nt, 4))
                continue
            # the move is bigger than a snap can carry without breaking the rate
            # caps (TRANSITION reports it) — fall through to a normal glide
        if round(nt, 4) in dive_at:
            need = max(need, 0.75 if scale > 4.0 else GLIDE_MIN)
        if pan_h < 1e-4 and zoom_frac < 1e-4:
            # same pose: keep holding. Do not insert a key at nt — that would
            # become the previous key for the next hop and starve its budget.
            holds.add(round(pt, 4))
            continue
        gap = nt - pt
        if gap < GLIDE_MIN:
            holds.discard(round(pt, 4))
            keys.append((nt, nlo, nla, nhd))
            holds.add(round(nt, 4))
            continue
        g0 = nt - need
        if g0 <= pt + 0.05:
            holds.discard(round(pt, 4))
            keys.append((nt, nlo, nla, nhd))
            holds.add(round(nt, 4))
        else:
            keys.append((g0, plo, pla, phd))  # current pose; NOT a hold
            keys.append((nt, nlo, nla, nhd))
            holds.add(round(nt, 4))
    uniq = {}
    for k in keys:
        uniq[round(k[0], 4)] = k
    keys = [uniq[t] for t in sorted(uniq)]
    return keys, holds


def apply_reacts(lon, lat, hd, rot, t, reacts):
    """One-way ease nudge that completes and stays.

    Small events: pan/rot. Big events set zoom_log (total ln hd change) so the
    ease peak is 8–16 %/s by default and never above ZOOM_CAP (CAM_REACT_DIVE).
    """
    for r in reacts or []:
        t0 = float(r.get('t', 0))
        if t < t0:
            continue
        dur = float(r.get('dur') or 0.40)
        u = 1.0 if t >= t0 + dur else ease((t - t0) / max(dur, 1e-6))
        pan_h = float(r.get('pan_h') or 0.025)
        lon += pan_h * u * hd * 0.35
        lat += pan_h * u * hd * 0.15
        rot += float(r.get('rot') or 0.40) * u
        z = r.get('zoom_log')
        if z is None and r.get('dive'):
            # request a visible dive whose ease peak is REACT_ZOOM_PEAK
            z = REACT_ZOOM_PEAK * dur / EASE_PEAK
        if z:
            z = min(float(z), ZOOM_CAP * dur / EASE_PEAK)
            hd = hd * math.exp(-abs(z) * u)
    return lon, lat, hd, rot


def glide_roll(t, keys, holds):
    """Signed bank angle during glides (alternating), easing back to ~0 on land.

    Hold-drift rot is added on top in pose_at and the sum is capped at
    GLIDE_ROLL_MAX_DEG. If a long hold has already used most of that budget,
    a same-sign bank would clip flat (CAM_ROLL median |d rot/dt| ≈ 0). When
    that clip would start before mid-glide, flip the bank so the hop still
    travels a visible roll inside the ±8° envelope. Short demos (small
    hold-rot) keep the original alternating signs.
    """
    if not keys or len(keys) < 2:
        return 0.0
    holds = holds or set()
    rot_at = {keys[0][0]: 0.0}
    fade_at = {}
    sign = 1.0
    for a, b in zip(keys, keys[1:]):
        frozen = round(a[0], 4) in holds
        if frozen:
            start = rot_at.get(a[0], 0.0)
            fade = 0.50
            if abs(start) > 1e-6:
                fade = max(0.50, abs(start) * EASE_PEAK / max(GLIDE_ROLL_PEAK, 1e-6))
            fade_at[a[0]] = fade
            u_end = ease(min(1.0, (b[0] - a[0]) / max(fade, 1e-6)))
            # carry leftover bank into the next key so a short hold does not snap
            rot_at[b[0]] = start * (1.0 - u_end)
        else:
            dur = max(1e-6, b[0] - a[0])
            # peak rate = glide_roll_rate * EASE_PEAK; house default is 0
            mag = min(GLIDE_ROLL_MAX_DEG, motion_rates()[2] * dur)
            bank = sign * mag
            # hold-rot at this glide's start (drift does not accumulate mid-glide)
            hrot = apply_hold_drift(0.0, 0.0, 1.0, a[0], keys, holds)[3]
            if (hrot * bank > 0 and mag > 1e-6
                    and (GLIDE_ROLL_MAX_DEG - abs(hrot)) / mag < 0.55):
                bank = -bank
            rot_at[b[0]] = bank
            sign *= -1.0
    if t <= keys[0][0]:
        return 0.0
    if t >= keys[-1][0]:
        last = keys[-1][0]
        start = rot_at.get(last, 0.0)
        if round(last, 4) in holds and abs(start) > 1e-6:
            fade = max(0.50, abs(start) * EASE_PEAK / max(GLIDE_ROLL_PEAK, 1e-6))
            uu = ease(min(1.0, (t - last) / fade))
            return start * (1.0 - uu)
        return start
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            u0 = (t - a[0]) / max(1e-6, b[0] - a[0])
            if round(a[0], 4) in holds:
                fade = fade_at.get(a[0], 0.50)
                uu = ease(min(1.0, (t - a[0]) / max(fade, 1e-6)))
                return rot_at[a[0]] * (1.0 - uu)
            return rot_at[a[0]] + (rot_at[b[0]] - rot_at[a[0]]) * ease(u0)
    return 0.0


def dive_react(t, zoom_log=None, dur=0.45, pan_h=0.03, rot=0.6):
    """Factory default CAM_REACT_DIVE payload."""
    if zoom_log is None:
        zoom_log = REACT_ZOOM_PEAK * dur / EASE_PEAK
    return dict(t=float(t), pan_h=pan_h, rot=rot, dur=dur, zoom_log=zoom_log, dive=True)


def live_float(t, amp=6.0, period=3.2, seed=0):
    """Living bob in pixels (lesson al)."""
    return amp * math.sin((t + seed * 0.37) * 2 * math.pi / period)

def pose_at(t, keys, holds, reacts=None):
    """Shared camera pose: ease + hold drift + glide roll + reacts."""
    lon, lat, hd = interpolate_cam(keys, t, holds)
    lon, lat, hd, rot = apply_hold_drift(lon, lat, hd, t, keys, holds)
    rot = rot + glide_roll(t, keys, holds)
    if rot:
        rot = math.copysign(min(abs(rot), GLIDE_ROLL_MAX_DEG), rot)
    lon, lat, hd, rot = apply_reacts(lon, lat, hd, rot, t, reacts)
    return lon, lat, hd, rot


def collect_reacts(elements):
    out = []
    for e in elements or []:
        out.extend(e.get('cam_reacts') or [])
    return out

def text_sprite(text, size=48, col=WHITE, stroke=7, sc=INK, font_path=None,
                weight=None, shadow=None):
    """Optional `shadow` dict (dx, dy, blur, col, alpha) matches module B's
    Montserrat Black captions ('invaded' / 'Manchuria')."""
    if font_path:
        f = ImageFont.truetype(font_path, size)
    elif any('\u3040' <= c <= '\u30ff' or '\u3400' <= c <= '\u9fff' for c in str(text)):
        jp_font = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
        f = ImageFont.truetype(jp_font, size) if os.path.isfile(jp_font) else font(size)
    else:
        f = font(size)
    if weight is not None:
        for axes in ([int(weight)], [100, int(weight)], [14, int(weight)],
                     [14, 100, int(weight)]):
            try:
                f.set_variation_by_axes(axes)
                break
            except Exception:
                continue
    sh = None
    if shadow:
        if shadow is True:
            shadow = {}
        sh = dict(dx=int(shadow.get('dx', 5)), dy=int(shadow.get('dy', 7)),
                  blur=int(shadow.get('blur', 5)),
                  col=tuple(shadow.get('col', (0, 0, 0))),
                  alpha=int(shadow.get('alpha', 200)))
    dummy = Image.new('RGBA', (8,8))
    d = ImageDraw.Draw(dummy)
    sw = int(stroke or 0)
    x0,y0,x1,y1 = d.textbbox((0,0), text, font=f, stroke_width=sw)
    extra = (abs(sh['dx']) + abs(sh['dy']) + sh['blur'] * 2) if sh else 0
    pad = sw + 4 + extra
    im = Image.new('RGBA', (x1-x0+pad*2, y1-y0+pad*2), (0,0,0,0))
    d = ImageDraw.Draw(im)
    ox, oy = pad-x0, pad-y0
    if sh:
        scol = sh['col'] + (sh['alpha'],)
        d.text((ox + sh['dx'], oy + sh['dy']), text, font=f, fill=scol,
               stroke_width=max(sw, 2), stroke_fill=scol)
        im = im.filter(ImageFilter.GaussianBlur(sh['blur']))
        d = ImageDraw.Draw(im)
    d.text((ox, oy), text, font=f, fill=col+(255,), stroke_width=sw,
           stroke_fill=(sc+(255,) if sw else col+(255,)))
    return im

def paste(fr, spr, x, y, al=1.0, sc=1.0):
    if al <= 0 or sc <= 0 or spr is None:
        return
    s = spr
    if abs(sc-1) > 0.01:
        s = spr.resize((max(1,int(spr.width*sc)), max(1,int(spr.height*sc))), Image.BILINEAR)
    if al < 0.999:
        s = s.copy()
        s.putalpha(s.getchannel('A').point(lambda v: int(v*al)))
    px, py = int(x-s.width/2), int(y-s.height/2)
    if px >= W or py >= H or px+s.width <= 0 or py+s.height <= 0:
        return
    fr.alpha_composite(s, (px, py))

def soft_disc(r, fill, ring=None, ring_w=3, shadow=True):
    pad = 14 if shadow else 4
    D = int(r*2 + pad*2 + 8)
    im = Image.new('RGBA', (D,D), (0,0,0,0))
    d = ImageDraw.Draw(im)
    cx = cy = D/2
    if shadow:
        sr = r*1.05
        d.ellipse([cx-sr+3, cy-sr+5, cx+sr+3, cy+sr+5], fill=(0,0,0,90))
        im = im.filter(ImageFilter.GaussianBlur(3))
        d = ImageDraw.Draw(im)
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=fill+(255,))
    if ring:
        d.ellipse([cx-r, cy-r, cx+r, cy+r], outline=ring+(255,), width=ring_w)
    return im

def thick_line(draw, pts, col, w, outline=True):
    if len(pts) < 2:
        return
    # split on huge jumps (dateline / out of frame wrap)
    segs, cur = [], [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0]-cur[-1][0], p[1]-cur[-1][1]) > W*0.7:
            if len(cur) > 1: segs.append(cur)
            cur = [p]
        else:
            cur.append(p)
    if len(cur) > 1: segs.append(cur)
    rgba = col if len(col)==4 else col+(255,)
    for seg in segs:
        if outline:
            draw.line(seg, fill=(12,14,18, int(rgba[3]*0.75)), width=w+6, joint='curve')
        draw.line(seg, fill=rgba, width=w, joint='curve')

def project_ll(cam, lon, lat):
    """The single lon/lat → screen-px transform.

    Every overlay (network cables/pins, labels, boundary, heatmap, flow,
    timeline) must project through Cam.__call__ / this helper so it shares
    the basemap's wrap (MERC_SIZE) and rotation (Image.rotate(-rot) == R_{+rot}).
    """
    return cam(lon, lat)


def basemap_project(cam, lon, lat):
    """Independent plate projection matching crop_basemap wrap + PIL rotate.

    Same math as wrap_b Cam.__call__ after the +rot fix. Kept separate so
    overlay_lock compares the live camera against this function rather than
    against a clone of whatever Cam currently does.
    """
    kx, ky = axis_k(cam)
    mw = float(MERC_SIZE.get())
    dx = wx(float(lon)) - cam.Xc
    dx = (dx + mw / 2.0) % mw - mw / 2.0
    x = dx / kx + W / 2.0
    y = (wy(float(lat)) - cam.Yc) / ky + H / 2.0
    rot = float(getattr(cam, 'rot', 0) or 0)
    if abs(rot) > 0.05:
        cx, cy = W / 2.0, H / 2.0
        a = math.radians(rot)
        ddx, ddy = x - cx, y - cy
        x = cx + ddx * math.cos(a) - ddy * math.sin(a)
        y = cy + ddx * math.sin(a) + ddy * math.cos(a)
    return x, y


def project_43588fc(cam, lon, lat):
    """wrap_b formula from commit 43588fc (R_{-rot}). Must disagree when |rot|>0."""
    kx, ky = axis_k(cam)
    mw = float(MERC_SIZE.get())
    dx = wx(float(lon)) - cam.Xc
    dx = (dx + mw / 2.0) % mw - mw / 2.0
    x = dx / kx + W / 2.0
    y = (wy(float(lat)) - cam.Yc) / ky + H / 2.0
    rot = float(getattr(cam, 'rot', 0) or 0)
    if abs(rot) > 1e-4:
        cx, cy = W / 2.0, H / 2.0
        a = math.radians(-rot)
        ddx, ddy = x - cx, y - cy
        x = cx + ddx * math.cos(a) - ddy * math.sin(a)
        y = cy + ddx * math.sin(a) + ddy * math.cos(a)
    return x, y


def project_path(view, lls):
    return [view(lo, la) for lo, la in lls]

def _box_filter_x(arr, win):
    """Horizontal box filter via prefix sums (win forced odd)."""
    import numpy as np
    win = max(3, int(win) | 1)
    pad = win // 2
    padded = np.pad(arr.astype(np.float64), ((0, 0), (pad, pad)), mode='edge')
    c = np.cumsum(padded, axis=1)
    c = np.concatenate([np.zeros((arr.shape[0], 1), np.float64), c], axis=1)
    return (c[:, win:] - c[:, :-win]) / float(win)


def destreak_columns(arr, land_min_frac=0.08, win_frac=40, max_delta=22.0):
    """Remove pale vertical scan/JPEG stripes from an equirectangular plate.

    Blue Marble ``bm12000`` (and the land+NE-bathy composite built from it)
    carries column-constant brightness curtains, most visible on desert.
    A horizontal band-pass (~0.6°–8°) isolates those curtains from both
    fine texture and continental gradients; averaging the band-pass down
    flat land columns yields the stripe, which is subtracted on land only
    so N–S water (Red Sea, Nile) is not flattened.
    """
    import numpy as np
    rgb = np.asarray(arr)
    if rgb.ndim != 3 or rgb.shape[2] < 3:
        return rgb
    h, w = rgb.shape[:2]
    r = rgb[:, :, 0].astype(np.int16)
    g = rgb[:, :, 1].astype(np.int16)
    b = rgb[:, :, 2].astype(np.int16)
    ocean = (b > r + 18) & (b > g + 12) & (r < 80)
    land = ~ocean
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    # flat land: low horizontal roughness, so mountains do not bias the stripe
    hx = np.abs(np.diff(lum, axis=1, prepend=lum[:, :1]))
    rough_cut = np.percentile(hx[land], 45) if land.any() else 0
    flat = land & (hx <= rough_cut)
    narrow = _box_filter_x(lum, w * 0.6 / 360.0)
    wide = _box_filter_x(lum, w * 8.0 / 360.0)
    bp = narrow - wide
    n = flat.sum(axis=0).astype(np.float64)
    col = np.zeros(w, np.float64)
    ok = n > (land_min_frac * h)
    if not ok.any():
        return rgb
    col[ok] = (bp * flat).sum(axis=0)[ok] / n[ok]
    idx = np.arange(w)
    col[~ok] = np.interp(idx[~ok], idx[ok], col[ok])
    # light extra smooth so the correction itself is not noisy
    col = _box_filter_x(col[None, :], max(7, int(w * 0.35 / 360.0)))[0]
    delta = np.clip(-col, -float(max_delta), float(max_delta))
    delta[~ok] = 0.0
    out = rgb.copy()
    step = 512
    for x0 in range(0, w, step):
        x1 = min(w, x0 + step)
        sl = land[:, x0:x1]
        d = delta[x0:x1]
        chunk = out[:, x0:x1].astype(np.int16)
        chunk = chunk + (d[None, :, None] * sl[:, :, None]).astype(np.int16)
        out[:, x0:x1] = np.clip(chunk, 0, 255).astype(np.uint8)
    return out


def build_mercator(src=None, cache=None, size=MERC_W):
    """Mercator plate at `size` px wide.

    Order: cached mercator → requested/source equirectangular plate → the
    pinned mercator shipped in `data/basemap_cache/` → cached → pinned.
    A missing source is no longer fatal: the factory ships a pinned mercator
    so stills render on a host without the 8k Blue Marble plate.
    """
    src = src or BM_EQ
    cache = cache or MERC_CACHE
    src_ok = bool(src) and os.path.exists(src)
    if os.path.exists(cache) and (not src_ok or os.path.getmtime(cache) >= os.path.getmtime(src)):
        Image.MAX_IMAGE_PIXELS = None
        return Image.open(cache).convert('RGB')
    if not src_ok:
        if os.path.exists(cache):
            return Image.open(cache).convert('RGB')
        if PINNED_MERC and str(PINNED_MERC) != str(cache) and os.path.exists(PINNED_MERC):
            Image.MAX_IMAGE_PIXELS = None
            return Image.open(PINNED_MERC).convert('RGB')
    import numpy as np
    Image.MAX_IMAGE_PIXELS = None
    eq = Image.open(src).convert('RGB')
    eq_rs = eq.resize((size, eq.height), Image.BILINEAR)
    arr = np.asarray(eq_rs)
    ys = (np.arange(size)+0.5)/size
    lat = np.degrees(np.arctan(np.sinh(np.pi*(1-2*ys))))
    ey = np.clip((90-lat)/180*(arr.shape[0]-1), 0, arr.shape[0]-1).astype(np.int32)
    out = arr[ey]
    im = Image.fromarray(out)
    im.save(cache, quality=92)
    return im

def _crop_basemap_legacy_a(merc, cam):
    """A's crop: isotropic k, truncating int(), periodic in X.

    The original no-wrap path clipped the mercator and repeated the last
    column, which stretched the dateline (Kamchatka on flow t4) into a
    horizontal stripe across the leftover ocean. Tile the world in X so
    that sliver shows the far side of the dateline instead. Resize/paste
    still use truncating int() so cameras that do not cross the seam
    stay pixel-identical to the frozen A stills.
    """
    k, Xc, Yc = cam.k, cam.Xc, cam.Yc
    rot = float(getattr(cam, 'rot', 0) or 0)
    theta = math.radians(abs(rot)) if abs(rot) > 0.05 else 0.0
    extra_w = (W * math.cos(theta) + H * math.sin(theta) - W)
    extra_h = (W * math.sin(theta) + H * math.cos(theta) - H)
    Wp = int(math.ceil(W + extra_w + 4)) if theta else W
    Hp = int(math.ceil(H + extra_h + 4)) if theta else H
    x0, y0 = Xc - Wp / 2 * k, Yc - Hp / 2 * k
    x1, y1 = Xc + Wp / 2 * k, Yc + Hp / 2 * k
    ocean = (8, 28, 48)
    canvas = Image.new('RGB', (Wp, Hp), ocean)
    mw, mh = merc.size
    iy0, iy1 = int(math.floor(y0)), int(math.ceil(y1))
    sy0, sy1 = max(0, iy0), min(mh, iy1)
    if sy1 - sy0 < 2:
        return canvas.crop((0, 0, W, H)) if (Wp, Hp) != (W, H) else canvas
    t0 = int(math.floor(x0 / mw))
    t1 = int(math.floor((x1 - 1e-9) / mw))
    pasted = False
    for tile in range(t0, t1 + 1):
        origin = tile * mw
        sx0 = int(math.floor(max(0.0, x0 - origin)))
        sx1 = int(math.ceil(min(float(mw), x1 - origin)))
        if sx1 - sx0 < 2:
            continue
        piece = merc.crop((sx0, sy0, sx1, sy1))
        dx0 = (origin + sx0 - x0) / k
        dy0 = (sy0 - y0) / k
        dx1 = (origin + sx1 - x0) / k
        dy1 = (sy1 - y0) / k
        tw, th = max(1, int(dx1 - dx0)), max(1, int(dy1 - dy0))
        piece = piece.resize((tw, th), Image.BILINEAR)
        canvas.paste(piece, (int(dx0), int(dy0)))
        pasted = True
    if not pasted:
        return canvas.crop((0, 0, W, H)) if (Wp, Hp) != (W, H) else canvas
    if abs(rot) > 0.05:
        canvas = canvas.rotate(-rot, resample=Image.BILINEAR, expand=False, fillcolor=ocean)
        left = max(0, (Wp - W) // 2)
        top = max(0, (Hp - H) // 2)
        canvas = canvas.crop((left, top, left + W, top + H))
    return canvas


def crop_basemap(merc, cam, mode=None):
    """Crop the mercator world to the camera and resize to WxH.

    When the camera is banked we sample a larger rectangle, rotate, then
    center-crop so the 1080×1920 frame never shows fillcolor corners.
    Street-scale cameras (hd below ~0.2°) use OSM+Sentinel-2 instead of
    the low-res world mercator. A tilted camera (cam.tilt) uses the
    perspective map-plane sampler (tilt_map), not a sphere.

    mode='legacy_a' is A's isotropic-k + truncating resize/paste path
    (flow/camera/label/heatmap), now periodic in X so a near-360° camera
    does not stretch the dateline column. mode='wrap_b' (default) is B's dateline-wrap +
    round() path used by network/timeline/boundary/story.
    """
    mode = mode or CROP_MODE.get() or 'wrap_b'
    try:
        from modules.street_stack import maybe_street_crop
        street = maybe_street_crop(cam)
        if street is not None:
            return street
    except Exception:
        pass
    # Regional plate stack (NASA GIBS, public domain): a city-scale camera is
    # served by the finest regional plate that fully covers the frame instead
    # of the 4096 px world plate, which upsampled 65–135× and turned the coast
    # into stair blocks. `GGT_NO_REGION=1` restores the world plate.
    try:
        from modules.basemap_region import maybe_region_crop
        region = maybe_region_crop(cam, mode=mode)
        if region is not None:
            return region
    except Exception:
        pass
    if mode == 'legacy_a':
        return _crop_basemap_legacy_a(merc, cam)
    if abs(float(getattr(cam, 'tilt', 0) or 0)) > 0.05:
        from modules.tilt_map import render_plate
        return render_plate(merc, cam)
    kx, ky = axis_k(cam)
    Xc, Yc = cam.Xc, cam.Yc
    rot = float(getattr(cam, 'rot', 0) or 0)
    theta = math.radians(abs(rot)) if abs(rot) > 0.05 else 0.0
    extra_w = (W * math.cos(theta) + H * math.sin(theta) - W)
    extra_h = (W * math.sin(theta) + H * math.cos(theta) - H)
    Wp = int(math.ceil(W + extra_w + 4)) if theta else W
    Hp = int(math.ceil(H + extra_h + 4)) if theta else H
    x0, y0 = Xc - Wp / 2 * kx, Yc - Hp / 2 * ky
    x1, y1 = Xc + Wp / 2 * kx, Yc + Hp / 2 * ky
    ocean = (8, 28, 48)
    canvas = Image.new('RGB', (Wp, Hp), ocean)
    mw, mh = merc.size
    iy0, iy1 = int(math.floor(y0)), int(math.ceil(y1))
    sy0, sy1 = max(0, iy0), min(mh, iy1)
    if sy1 - sy0 < 2:
        return canvas.crop((0, 0, W, H)) if (Wp, Hp) != (W, H) else canvas
    # Horizontal wrap: the mercator is periodic in X (Pacific-centred cameras).
    t0 = int(math.floor(x0 / mw))
    t1 = int(math.floor((x1 - 1e-9) / mw))
    pasted = False
    for tile in range(t0, t1 + 1):
        origin = tile * mw
        sx0 = int(math.floor(max(0.0, x0 - origin)))
        sx1 = int(math.ceil(min(float(mw), x1 - origin)))
        if sx1 - sx0 < 2:
            continue
        piece = merc.crop((sx0, sy0, sx1, sy1))
        dx0 = (origin + sx0 - x0) / kx
        dy0 = (sy0 - y0) / ky
        dx1 = (origin + sx1 - x0) / kx
        dy1 = (sy1 - y0) / ky
        tw, th = max(1, int(round(dx1 - dx0))), max(1, int(round(dy1 - dy0)))
        piece = piece.resize((tw, th), Image.BILINEAR)
        canvas.paste(piece, (int(round(dx0)), int(round(dy0))))
        pasted = True
    if not pasted:
        return canvas.crop((0, 0, W, H)) if (Wp, Hp) != (W, H) else canvas
    if abs(rot) > 0.05:
        canvas = canvas.rotate(-rot, resample=Image.BILINEAR, expand=False, fillcolor=ocean)
        left = max(0, (Wp - W) // 2)
        top = max(0, (Hp - H) // 2)
        canvas = canvas.crop((left, top, left + W, top + H))
    return canvas


def unproject(cam, x, y):
    """Inverse of Cam.__call__ (ignores tiny numerical drift)."""
    if abs(float(getattr(cam, 'tilt', 0) or 0)) > 0.05:
        from modules.tilt_map import invert_grid
        # invert a 1x1 grid at this pixel (full-res coords)
        # Use a small helper: sample the full invert is wasteful; do a 1-pixel call
        class _C:  # noqa: reuse cam
            pass
        lon, lat, valid, mx, my = invert_grid(1, 1, cam)
        # invert_grid uses pixel centres of a 1x1 image = mid-frame. Do exact:
        import numpy as np
        # fall back: project-search is avoided; evaluate the same math at (x,y)
        from modules.tilt_map import _basis, _fov_terms
        eye, fwd, right, up, _alt = _basis(cam)
        th, tw, cx, cy = _fov_terms(cam)
        cam_x = (float(x) - cx) / (W / 2.0) * tw
        cam_y = (float(y) - cy) / (H / 2.0) * th
        d = fwd + right * cam_x + up * cam_y
        if d[2] >= -1e-8:
            return cam.lon, cam.lat
        tpar = -eye[2] / d[2]
        mx = eye[0] + tpar * d[0]
        my = eye[1] + tpar * d[1]
        lon = (mx / float(MERC_SIZE.get()) * 360.0 - 180.0 + 180.0) % 360.0 - 180.0
        return lon, lat_of(my)
    if abs(cam.rot) > 0.05:
        cx, cy = W / 2.0, H / 2.0
        # Inverse of Cam.__call__ which applies R_{+rot}.
        a = math.radians(-cam.rot)
        dx, dy = x - cx, y - cy
        x = cx + dx * math.cos(a) - dy * math.sin(a)
        y = cy + dx * math.sin(a) + dy * math.cos(a)
    kx, ky = axis_k(cam)
    X = cam.Xc + (x - W / 2.0) * kx
    Y = cam.Yc + (y - H / 2.0) * ky
    lon = (X / float(MERC_SIZE.get()) * 360.0 - 180.0 + 180.0) % 360.0 - 180.0
    return lon, lat_of(Y)


def glow_lines(fr, segments, col, w, blur=7, extra=16, alpha=110):
    """Single blur pass for many polylines (network cables, etc.)."""
    if not segments:
        return
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    glow = (col[0], col[1], col[2], alpha)
    for pts in segments:
        if len(pts) >= 2:
            thick_line(d, pts, glow, w + extra, outline=False)
    ov = ov.filter(ImageFilter.GaussianBlur(blur))
    fr.alpha_composite(ov)


def point_along(pts, frac):
    """Interpolate a polyline by arc-length fraction. Returns (x,y,dx,dy)."""
    if not pts:
        return (W / 2, H / 2, 1, 0)
    if len(pts) == 1:
        return (pts[0][0], pts[0][1], 1, 0)
    total = polyline_len(pts)
    goal = max(0.0, min(1.0, frac)) * total
    acc = 0.0
    for p, q in zip(pts, pts[1:]):
        l = math.hypot(q[0] - p[0], q[1] - p[1])
        if acc + l >= goal and l > 1e-9:
            u = (goal - acc) / l
            return (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u, q[0] - p[0], q[1] - p[1])
        acc += l
    p, q = pts[-2], pts[-1]
    return (q[0], q[1], q[0] - p[0], q[1] - p[1])


_PROP_CACHE = {}


def tint_prop(img, tint, spec=0.55):
    """Restrained painted-metal tint that keeps the 3D render's shading.

    The models3d library is baked with Cycles lighting: bright lit faces, soft
    ambient occlusion, painted specular. Multiplying in *luminance* (not a flat
    colour fill) keeps that read — the mid-tone lands on the material colour,
    shadows stay dark, and the brightest faces drift back toward white so a
    highlight is still a highlight. Only chroma is ours; the volume stays the
    renderer's.
    """
    import numpy as np
    arr = np.asarray(img.convert('RGBA')).astype(np.float32)
    rgb, al = arr[:, :, :3], arr[:, :, 3]
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    body = lum[al > 40]
    mid = float(np.percentile(body, 62)) if body.size else 200.0
    gain = lum / max(mid, 1.0)
    t = np.array(tint, np.float32)
    col = t[None, None, :] * gain[:, :, None]
    hi = np.clip((lum - 200.0) / 55.0, 0.0, 1.0)[:, :, None] ** 1.25
    col = col * (1.0 - hi * float(spec)) + 255.0 * (hi * float(spec))
    out = np.dstack([np.clip(col, 0, 255), al])
    return Image.fromarray(out.astype(np.uint8), 'RGBA')


def trim_to_body(img, th=140, pad=0.22):
    """Crop a render to its opaque body so `w` means the prop's width.

    The models3d plates are 512² with the model ~40 % of the frame and a wide,
    faint baked shadow: `getbbox()` (alpha > 0) kept that margin, so a prop
    declared 20 %W drew a model at 9 %W (measured on the stage-2 carrier).
    """
    import numpy as np
    a = np.asarray(img.convert('RGBA').split()[-1])
    ys, xs = np.where(a > th)
    if not len(xs):
        return img
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
    p = int(round(max(x1 - x0, y1 - y0) * float(pad)))
    return img.crop((max(0, x0 - p), max(0, y0 - p),
                     min(img.width, x1 + p), min(img.height, y1 + p)))


def load_library_prop(keyword, height=140, yaw=0, with_shadow=True, tint=True):
    """Load a models3d library sprite: rendered shading + material tint + shadow."""
    ck = (str(keyword).lower(), int(height), int(round(yaw or 0)), bool(with_shadow),
          bool(tint))
    if ck in _PROP_CACHE:
        return _PROP_CACHE[ck]
    material = None
    if tint:
        try:
            from .asset_registry import prop_material
            material = prop_material(keyword)
        except Exception:
            material = None
    try:
        import anim
        spr = anim.library_sprite(keyword, w=height, yaw=yaw, with_shadow=with_shadow)
        if material:
            spr = tint_prop(spr, material[1], material[2])
        spr = trim_to_body(spr)
        _PROP_CACHE[ck] = spr
        return spr
    except Exception:
        pass
    root = ROOT / 'assets' / 'models3d' / 'props'
    stems = {
        'cargo_ship': ['pp_cargo_ship', 'ship_cargo_a', 'ship_cargo_b'],
        'cargo': ['pp_cargo_ship', 'ship_cargo_a'],
        'ship': ['pp_cargo_ship', 'ship_cargo_a', 'ship_large'],
        'airplane': ['pp_airplane', 'pp_aeroplane', 'pp_jet'],
        'aeroplane': ['pp_aeroplane', 'pp_airplane'],
        'plane': ['pp_airplane', 'pp_aeroplane'],
        'jet': ['pp_jet', 'pp_airplane'],
        'carrier': ['pp_warship', 'pp_battleship', 'ship_large'],
        'warship': ['pp_warship', 'pp_battleship'],
    }.get(str(keyword).lower(), [str(keyword), f'pp_{keyword}'])
    path = None
    stem = None
    for s in stems:
        cand = root / f'{s}.png'
        if cand.is_file():
            path, stem = cand, s
            break
        for f in root.glob('*.png') if root.is_dir() else []:
            if '_shadow' in f.name or '_y' in f.name:
                continue
            if str(keyword).lower() in f.stem:
                path, stem = f, f.stem
                break
        if path:
            break
    if path is None:
        _PROP_CACHE[ck] = None
        return None
    if yaw and abs(yaw) > 1:
        yp = root / f'{stem}_y{int(round(yaw)):03d}.png'
        if yp.is_file():
            path = yp
    main = Image.open(path).convert('RGBA')
    canvas = Image.new('RGBA', main.size, (0, 0, 0, 0))
    if with_shadow:
        sp = Path(str(path)[:-4] + '_shadow.png')
        if sp.is_file():
            sh = Image.open(sp).convert('RGBA')
            shadow = Image.new('RGBA', sh.size, (0, 0, 0, 0))
            shadow.putalpha(sh.split()[-1].point(lambda v: int(v * 0.55)))
            canvas.alpha_composite(shadow)
    canvas.alpha_composite(main)
    bbox = canvas.getbbox()
    if bbox:
        canvas = canvas.crop(bbox)
    sc = height / max(1, canvas.height)
    canvas = canvas.resize((max(1, int(canvas.width * sc)), max(1, int(canvas.height * sc))), Image.BILINEAR)
    if material:
        canvas = tint_prop(canvas, material[1], material[2])
    canvas = trim_to_body(canvas)
    _PROP_CACHE[ck] = canvas
    return canvas


def dwell_needed(text):
    nw = sum(1 for w in str(text).split() if any(c.isalnum() for c in w))
    return max(DWELL_MIN, 0.25 * nw + 0.6)
