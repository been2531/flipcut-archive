"""Shared projection, camera, style and data helpers for GGT factory modules."""
from __future__ import annotations
import json, math, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
W, H = 1080, 1920
FONT_PATH = '/usr/share/fonts/truetype/sand-box/google/Archivo Black/ArchivoBlack-Regular.ttf'
BM_EQ = '/workspace/research/basemap/bm_land_ne_bathy_8192.jpg'
MERC_CACHE = '/tmp/ggt_factory_merc_4096.jpg'
MERC_W = 4096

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
HOLD_PAN_H_S = 0.0084   # HOLD_DRIFT measured pan
HOLD_ROT_DEG_S = 0.082  # HOLD_DRIFT measured rotation

def load_json(name):
    p = name if os.path.isabs(str(name)) else DATA / name
    with open(p) as f:
        return json.load(f)

def font(sz):
    return ImageFont.truetype(FONT_PATH, sz)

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

def wx(lon, wp=MERC_W):
    return (lon+180.0)/360.0*wp

def wy(lat, wp=MERC_W):
    r = math.radians(max(-85.0, min(85.0, lat)))
    return (1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*wp

def lat_of(y, wp=MERC_W):
    return math.degrees(math.atan(math.sinh(math.pi*(1-2*y/wp))))

def ppd_lat(lat, wp=MERC_W):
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

class Cam:
    def __init__(self, lon, lat, hd, rot=0.0):
        self.lon, self.lat, self.hd, self.rot = lon, lat, hd, rot
        self.k = hd * ppd_lat(lat) / H
        self.Xc, self.Yc = wx(lon), wy(lat)

    def __call__(self, lon, lat):
        x = (wx(lon)-self.Xc)/self.k + W/2
        y = (wy(lat)-self.Yc)/self.k + H/2
        if abs(self.rot) > 1e-4:
            cx, cy = W/2, H/2
            a = math.radians(self.rot)
            dx, dy = x-cx, y-cy
            x = cx + dx*math.cos(a) - dy*math.sin(a)
            y = cy + dx*math.sin(a) + dy*math.cos(a)
        return x, y

def interpolate_cam(keys, t, holds=None):
    """keys: [(t,lon,lat,hd), ...] sorted. Ease between keys unless the start time is a hold."""
    holds = holds or set()
    if t <= keys[0][0]:
        k = keys[0]; return k[1], k[2], k[3]
    if t >= keys[-1][0]:
        k = keys[-1]; return k[1], k[2], k[3]
    for a,b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            u0 = (t-a[0])/max(1e-6, b[0]-a[0])
            u = u0 if (round(a[0], 4) in holds) else ease(u0)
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

def apply_hold_drift(lon, lat, hd, t, keys, holds):
    """Subtle pan + rotation during holds (HOLD_DRIFT)."""
    rot = 0.0
    holds = holds or set()
    # find current hold interval [key_t, next_key_t)
    for a,b in zip(keys, keys[1:]+[(keys[-1][0]+1e6,)+keys[-1][1:]]):
        if round(a[0], 4) in holds and a[0] <= t < b[0]:
            dt = t - a[0]
            # 0.0084 H/s vertical-ish drift converted to degrees via hd
            lon += HOLD_PAN_H_S * dt * hd * 0.35
            lat += HOLD_PAN_H_S * dt * hd * 0.15
            rot = HOLD_ROT_DEG_S * dt
            break
    return lon, lat, hd, rot

def plan_glides(targets, total, hook_k=1.7, settle=1.0):
    """targets: list of (t_arrive, lon, lat, hd). Builds keys + holds honoring GLIDE_MIN and caps.
    First target gets a hook fly-in from hook_k wider view."""
    if not targets:
        raise ValueError('no camera targets')
    keys = []
    holds = set()
    t0, lo, la, hd = targets[0]
    # hook: t=0 wider, arrive at settle (or t0 if later)
    arrive = max(settle, t0)
    if arrive < GLIDE_MIN:
        arrive = GLIDE_MIN
    keys.append((0.0, lo, la, hd*hook_k))
    keys.append((arrive, lo, la, hd))
    holds.add(round(arrive, 4))
    for (pt, plo, pla, phd), (nt, nlo, nla, nhd) in zip(targets, targets[1:]+[(total,)+targets[-1][1:]]):
        # hold from previous arrive until next glide start
        # compute required glide length from pan/zoom caps
        dlat = abs(nla-pla)
        dlon = min(abs(nlo-plo), 360-abs(nlo-plo)) * math.cos(math.radians((pla+nla)/2))
        dist_deg = math.hypot(dlat, dlon)
        mean_hd = (phd+nhd)/2
        pan_h = dist_deg / max(mean_hd, 1e-3)
        zoom = abs(math.log(nhd)-math.log(phd))  # ln ratio ≈ percent/100 for small
        need = max(GLIDE_MIN, pan_h/PAN_CAP, (abs(nhd-phd)/max(phd,nhd))/ZOOM_CAP if max(phd,nhd) else GLIDE_MIN)
        need = min(need, 2.1)
        gap = nt - (keys[-1][0])
        if gap <= 0:
            continue
        glide = min(need, max(GLIDE_MIN, gap*0.45))
        if gap < GLIDE_MIN + 0.35:
            # not enough room; skip extra key and just retarget
            keys.append((nt, nlo, nla, nhd))
            holds.add(round(nt, 4))
            continue
        g0 = nt - glide
        if g0 <= keys[-1][0] + 0.05:
            g0 = keys[-1][0] + 0.05
            glide = nt - g0
        if glide >= GLIDE_MIN - 1e-6:
            keys.append((g0, plo, pla, phd))  # still holding previous framing
            holds.add(round(g0, 4))  # this key starts a hold? No — we want hold UNTIL g0
            # Actually: last key is (arrive, prev). Hold at that state until g0.
            # Adding (g0, prev) with hold-mark on the PREVIOUS key means interpolate_cam
            # treats start-of-segment as hold (linear/frozen). We marked previous arrive as hold,
            # so cam stays put from arrive → g0, then eases g0 → nt. Perfect.
            keys.append((nt, nlo, nla, nhd))
            holds.add(round(nt, 4))
        else:
            keys.append((nt, nlo, nla, nhd))
            holds.add(round(nt, 4))
    # unique sort
    uniq = {}
    for k in keys:
        uniq[round(k[0], 4)] = k
    keys = [uniq[t] for t in sorted(uniq)]
    return keys, holds

def text_sprite(text, size=48, col=WHITE, stroke=7, sc=INK):
    f = font(size)
    dummy = Image.new('RGBA', (8,8))
    d = ImageDraw.Draw(dummy)
    x0,y0,x1,y1 = d.textbbox((0,0), text, font=f, stroke_width=stroke)
    pad = stroke+4
    im = Image.new('RGBA', (x1-x0+pad*2, y1-y0+pad*2), (0,0,0,0))
    d = ImageDraw.Draw(im)
    d.text((pad-x0, pad-y0), text, font=f, fill=col+(255,), stroke_width=stroke, stroke_fill=sc+(255,))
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

def project_path(view, lls):
    return [view(lo, la) for lo, la in lls]

def build_mercator(src=BM_EQ, cache=MERC_CACHE, size=MERC_W):
    if os.path.exists(cache) and os.path.getmtime(cache) >= os.path.getmtime(src):
        Image.MAX_IMAGE_PIXELS = None
        return Image.open(cache).convert('RGB')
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

def crop_basemap(merc, cam):
    """Crop the mercator world to the camera and resize to WxH."""
    k, Xc, Yc = cam.k, cam.Xc, cam.Yc
    x0, y0 = Xc - W/2*k, Yc - H/2*k
    x1, y1 = Xc + W/2*k, Yc + H/2*k
    # sample via resize of padded crop
    ocean = (8, 28, 48)
    canvas = Image.new('RGB', (W, H), ocean)
    # map texture coords
    mw, mh = merc.size
    # If the requested rect is inside, crop+resize; else paste
    ix0, iy0, ix1, iy1 = int(math.floor(x0)), int(math.floor(y0)), int(math.ceil(x1)), int(math.ceil(y1))
    sx0, sy0 = max(0, ix0), max(0, iy0)
    sx1, sy1 = min(mw, ix1), min(mh, iy1)
    if sx1-sx0 < 2 or sy1-sy0 < 2:
        return canvas
    piece = merc.crop((sx0, sy0, sx1, sy1))
    # where does this sit on screen?
    dx0 = (sx0 - x0)/k; dy0 = (sy0 - y0)/k
    dx1 = (sx1 - x0)/k; dy1 = (sy1 - y0)/k
    tw, th = max(1, int(dx1-dx0)), max(1, int(dy1-dy0))
    piece = piece.resize((tw, th), Image.BILINEAR)
    canvas.paste(piece, (int(dx0), int(dy0)))
    if abs(cam.rot) > 0.05:
        canvas = canvas.rotate(-cam.rot, resample=Image.BILINEAR, expand=False, fillcolor=ocean)
    return canvas
