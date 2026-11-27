#!/usr/bin/env python3
"""Step 2 of the fixed-camera territory timelapse: frames + QC.

One plate, four eras, one camera. What moves is only the territory ink and the
year: the year counts up through the transition while the new era's land
spreads across the plate from a story-chosen direction (Warsaw outward for
1918, two fronts for 1939, west for 1945). Text carries a dark extruded bevel,
an ink outline and two drop shadows, so it holds on cream land and on the dark
1939 fills alike.

    python3 anim_render.py still 3.0 anim/out/s030.png
    python3 anim_render.py mp4 0 29.4 anim/out/silent.mp4
"""
from __future__ import annotations

import gc
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import geo  # noqa: E402
import render as R  # noqa: E402

S = R.S
CW, CH, BAND = R.CW, R.CH, R.BAND
W2, H2 = CW, CH + BAND * S
FPS = 30
FFMPEG = "/workspace/bin/ffmpeg"

STATES = HERE / "anim" / "states"
OUT = HERE / "anim" / "out"
OUT.mkdir(parents=True, exist_ok=True)

FONT = Path("/workspace/flipcut-archive/ggt_template/assets/fonts")
CINZEL = str(FONT / "Cinzel-Bold.ttf")
MONT_B = str(FONT / "Montserrat-Bold.ttf")
MONT_SB = str(FONT / "Montserrat-SemiBold.ttf")
MONT_M = str(FONT / "Montserrat-Medium.ttf")

# ------------------------------------------------------------------ timeline
DUR = 29.4
ACTS = [
    dict(year=1795, t0=0.00, t1=6.40, kicker="THIRD PARTITION",
         cap="Gone from the map for 123 years",
         src="BORDERS: HISTORICAL-BASEMAPS (1800) · NATURAL EARTH 10M",
         labels=["PRUSSIA", "RUSSIA", "AUSTRIA"]),
    dict(year=1918, t0=9.00, t1=14.40, kicker="INDEPENDENCE",
         cap="Poland returns to the map",
         src="BORDERS: CShapes 2.0 (1921–1939) · NATURAL EARTH 10M",
         labels=["WARSAW", "WILNO", "LWÓW"]),
    dict(year=1939, t0=17.00, t1=21.60, kicker="INVADED AND DIVIDED",
         cap="Germany 48%, the USSR 52%",
         src="BORDERS: CShapes 2.0 · 28 SEP 1939 TREATY MAP · BELLIGERENT ZONES",
         labels=["WARSAW", "WILNO", "LWÓW"]),
    dict(year=1945, t0=24.20, t1=DUR, kicker="NEW BORDERS",
         cap="Shifted west, one fifth smaller",
         src="BORDERS: CShapes 2.0 (1945) · NATURAL EARTH 10M · POTSDAM / YALTA",
         labels=["WARSAW", "WROCŁAW", "GDAŃSK"]),
]
TRANS = [
    dict(t0=6.40, t1=9.00, a=1795, b=1918, kind="west", p_max=1.62, band=0.55),
    dict(t0=14.40, t1=17.00, a=1918, b=1939, kind="twofront", p_max=1.52, band=0.50),
    dict(t0=21.60, t1=24.20, a=1939, b=1945, kind="west", p_max=1.62, band=0.55),
]

META = json.loads((STATES / "meta.json").read_text())
LABELS = META["labels"]

# label life: (t_in, t_out) — fades are 0.42 s
LABEL_LIFE = {
    "PRUSSIA": (1.05, 6.55), "RUSSIA": (1.30, 6.55), "AUSTRIA": (1.55, 6.55),
    "WARSAW": (9.28, 99.0), "WILNO": (9.62, 21.92), "LWÓW": (9.96, 21.92),
    "WROCŁAW": (24.62, 99.0), "GDAŃSK": (24.96, 99.0),
}
FADE = 0.42

# ------------------------------------------------------------------ typography
CREAM = (252, 247, 235)
INK = (26, 21, 15)
INK_SOFT = (58, 50, 39)

YEAR_XY = (66 * S, 104 * S)
KICK_Y = 432 * S
KICK_RULE_Y = 486 * S
CAP_Y = CH + 58 * S
SRC_XY = (CW - 74 * S, CH + 200 * S)


def smoothstep(a, b, x):
    if a == b:
        return 1.0 if x >= b else 0.0
    u = min(1.0, max(0.0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


# ------------------------------------------------------------------ 3D text
class Style:
    def __init__(self, face=CREAM, face_lo=None, outline=INK, outline_w=7,
                 extrude=14, ext_dir=(0.85, 1.15), ext_hi=(96, 74, 44), ext_lo=(16, 12, 8),
                 shadows=(((26, 34), 30, (13, 19, 23), 150), ((7, 10), 7, (18, 13, 8), 175)),
                 rim=0.55, halo=None):
        self.face = face
        self.face_lo = face_lo or face
        self.outline = outline
        self.outline_w = outline_w
        self.extrude = extrude
        self.ext_dir = ext_dir
        self.ext_hi = ext_hi
        self.ext_lo = ext_lo
        self.shadows = shadows
        self.rim = rim
        self.halo = halo          # (color, width, blur) light halo behind ink


YEAR_STYLE = Style(face=(255, 252, 245), face_lo=(228, 214, 188), outline_w=8, extrude=13,
                   ext_hi=(104, 82, 50), ext_lo=(30, 23, 15),
                   shadows=(((30, 40), 34, (12, 18, 22), 165), ((8, 11), 8, (18, 13, 8), 180)))
KICK_STYLE = Style(face=(252, 247, 236), face_lo=(238, 230, 214), outline_w=5, extrude=7,
                   ext_dir=(0.7, 1.0), ext_hi=(88, 66, 38), ext_lo=(20, 15, 9),
                   shadows=(((12, 16), 12, (12, 16, 20), 150), ((3, 4), 3, (18, 13, 8), 170)), rim=0.35)
CITY_STYLE = Style(face=INK, face_lo=(46, 38, 27), outline_w=3, extrude=4,
                   ext_dir=(0.6, 0.8), ext_hi=(210, 198, 176), ext_lo=(120, 108, 88),
                   shadows=(((2, 3), 3, (24, 18, 10), 130),),
                   rim=0.0, halo=((252, 247, 235), 5, 2.6))
STATE_STYLE = Style(face=INK_SOFT, face_lo=(74, 64, 50), outline_w=2, extrude=3,
                    ext_dir=(0.6, 0.8), ext_hi=(214, 204, 184), ext_lo=(140, 128, 108),
                    shadows=(((2, 3), 3, (24, 18, 10), 110),),
                    rim=0.0, halo=((250, 245, 233), 4, 2.2))


def tracked_len(d, text, font, tracking):
    return sum(d.textlength(c, font=font) for c in text) + tracking * max(0, len(text) - 1)


def draw_tracked(d, xy, text, font, fill, tracking):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill, anchor="la")
        x += d.textlength(ch, font=font) + tracking


def text_layer(text, font, tracking=0.0, anchor="la", style=YEAR_STYLE, blur_y=0.0):
    """RGBA crop of `text` with bevel + outline + 2 shadows.

    Returns dict(img, paste=(dx,dy) to add to the anchor, ink=(x0,y0,x1,y1) in
    canvas coords relative to the anchor, so QC measures what was drawn.
    """
    probe = ImageDraw.Draw(Image.new("L", (8, 8)))
    tw = tracked_len(probe, text, font, tracking)
    asc, desc = font.getmetrics()
    pad = 64 + int(sum(s[0][0] ** 2 + s[0][1] ** 2 for s in style.shadows) ** 0.5) + style.extrude
    M = int(pad)
    lw = int(math.ceil(tw)) + 2 * M
    lh = asc + desc + 2 * M
    mask = Image.new("L", (lw, lh), 0)
    md = ImageDraw.Draw(mask)
    draw_tracked(md, (M, M), text, font, 255, tracking)
    m = np.asarray(mask, dtype=np.uint8)

    # the ink box (what the eye reads as the letter mass)
    bb = mask.getbbox()
    if bb is None:
        return None
    ix0, iy0, ix1, iy1 = bb
    # paste offset from the anchor: the line box top stays on the anchor y, and
    # the ink is aligned left / centre / right by the anchor letter
    if anchor[0] == "m":
        dxa = -(ix0 + ix1) / 2
    elif anchor[0] == "r":
        dxa = -ix1
    else:
        dxa = -ix0
    dya = -M

    def shift(a, dx, dy):
        out = np.zeros_like(a)
        dx, dy = int(round(dx)), int(round(dy))
        ys0, ys1 = max(0, -dy), a.shape[0] - max(0, dy)
        xs0, xs1 = max(0, -dx), a.shape[1] - max(0, dx)
        out[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx] = a[ys0:ys1, xs0:xs1]
        return out

    def gblur(a, r):
        if r <= 0:
            return a.astype(np.float32)
        return ndimage.gaussian_filter(a.astype(np.float32), (r, r))

    layer = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))

    # 1. two drop shadows, deepest first
    for (dx, dy), blur, col, alpha in style.shadows:
        sh = gblur(shift(m, dx, dy), blur * 0.55)
        sh = (sh * (alpha / 255.0)).clip(0, 255).astype(np.uint8)
        im = Image.new("RGBA", (lw, lh), col + (0,))
        im.putalpha(Image.fromarray(sh))
        layer = Image.alpha_composite(layer, im)

    # 2. light halo (city names on dark fills)
    if style.halo:
        col, hw, hb = style.halo
        sil = ndimage.maximum_filter(m, size=2 * hw + 1)
        sil = gblur(sil, hb)
        im = Image.new("RGBA", (lw, lh), col + (0,))
        im.putalpha(Image.fromarray((sil * 0.82).clip(0, 255).astype(np.uint8)))
        layer = Image.alpha_composite(layer, im)

    # 3. solid extrusion, far step darkest
    ex, ey = style.ext_dir
    ext = m.copy()
    for i in range(1, style.extrude + 1):
        ext = np.maximum(ext, shift(m, ex * i, ey * i))
    hi = np.array(style.ext_hi, dtype=np.float32)
    lo = np.array(style.ext_lo, dtype=np.float32)
    # vertical ramp across the extrusion depth so the side wall reads as a wall
    yy = np.mgrid[0:lh, 0:lw][0].astype(np.float32)
    t = ((yy - (iy0 - 2)) / max(1.0, (style.extrude * style.ext_dir[1] + (iy1 - iy0) * 0.25)))
    t = np.clip(t, 0, 1)[..., None]
    ext_rgb = (hi * (1 - t) + lo * t).astype(np.uint8)
    im = Image.fromarray(np.dstack([ext_rgb, (ext * 0.96).astype(np.uint8)]), "RGBA")
    layer = Image.alpha_composite(layer, im)

    # 4. ink outline around the whole silhouette (crisp edge on any ground)
    if style.outline_w:
        out = ndimage.maximum_filter(m, size=2 * style.outline_w + 1)
        im = Image.new("RGBA", (lw, lh), style.outline + (0,))
        im.putalpha(Image.fromarray(out))
        layer = Image.alpha_composite(layer, im)

    # 5. face with a vertical light ramp + an inner top rim
    yy = np.mgrid[0:lh, 0:lw][0].astype(np.float32)
    g = np.clip((yy - iy0) / max(1.0, (iy1 - iy0)), 0, 1)[..., None]
    face = np.array(style.face, dtype=np.float32) * (1 - g) + np.array(style.face_lo, dtype=np.float32) * g
    im = Image.fromarray(np.dstack([face.astype(np.uint8), m]), "RGBA")
    layer = Image.alpha_composite(layer, im)
    if style.rim > 0:
        inner = np.clip(m.astype(np.int16) - shift(m, 2.2, 2.2).astype(np.int16), 0, 255)
        rim = (inner * style.rim).astype(np.uint8)
        im = Image.new("RGBA", (lw, lh), (255, 253, 246, 0))
        im.putalpha(Image.fromarray(rim))
        layer = Image.alpha_composite(layer, im)

    if blur_y > 0:
        layer = layer.filter(ImageFilter.GaussianBlur(blur_y))

    paste = (dxa, dya)
    ink = (dxa + ix0, dya + iy0, dxa + ix1, dya + iy1)
    return dict(img=layer, paste=paste, ink=ink, size=(lw, lh))


def place(frame, tl, ax, ay, alpha=1.0, scale=1.0, dx=0.0, dy=0.0):
    """Paste a text layer (from text_layer) so its ink lands at (ax, ay)."""
    if tl is None or alpha <= 0.004:
        return None
    img = tl["img"]
    px = ax + tl["paste"][0] + dx
    py = ay + tl["paste"][1] + dy
    if scale != 1.0:
        w, h = img.size
        nw, nh = int(w * scale), int(h * scale)
        img = img.resize((nw, nh), Image.LANCZOS)
        px = ax + (tl["paste"][0] + dx) * scale
        py = ay + (tl["paste"][1] + dy) * scale
    if alpha < 0.996:
        mask = img.getchannel("A").point(lambda v: int(v * alpha))
    else:
        mask = img.getchannel("A")
    frame.paste(img, (int(round(px)), int(round(py))), mask)
    ink = tl["ink"]
    return (ax + ink[0] * scale + dx * (scale if scale != 1 else 1),
            ay + ink[1] * scale + dy * (scale if scale != 1 else 1),
            ax + ink[2] * scale, ay + ink[3] * scale)


# ------------------------------------------------------------------ frame plan
def act_at(t):
    cur = ACTS[0]
    for a in ACTS:
        if t >= a["t0"] - 1e-9:
            cur = a
    return cur


def transition_at(t):
    for tr in TRANS:
        if tr["t0"] <= t <= tr["t1"]:
            return tr
    return None


def year_at(t):
    tr = transition_at(t)
    if tr is None:
        return float(act_at(t)["year"]), 0.0
    u = (t - tr["t0"]) / (tr["t1"] - tr["t0"])
    # the count starts a beat after the sweep and lands just before the hold
    v = ease(min(1.0, max(0.0, (u - 0.10) / 0.80)))
    y0, y1 = tr["a"], tr["b"]
    dy = (y1 - y0) * v
    # years per frame, for the motion blur
    u2 = min(1.0, max(0.0, (u + 1 / FPS / (tr["t1"] - tr["t0"]) - 0.10) / 0.80))
    v2 = ease(u2)
    vb = (ease(min(1.0, max(0.0, (u - 1 / FPS / (tr["t1"] - tr["t0"]) - 0.10) / 0.80))) if u > 0 else v)
    speed = abs(v2 - vb) * (y1 - y0)
    return y0 + dy, speed


def label_alpha(name, t):
    t_in, t_out = LABEL_LIFE[name]
    a = smoothstep(t_in - FADE, t_in, t) * (1.0 - smoothstep(t_out - FADE, t_out, t))
    return max(0.0, min(1.0, a))


# ------------------------------------------------------------------ map
_bases = {}


def base(year):
    if year not in _bases:
        if len(_bases) >= 2:
            _bases.clear()
            gc.collect()
        _bases[year] = np.asarray(Image.open(STATES / f"base_{year}.png").convert("RGB"))
    return _bases[year]


def front(p, v, band, knee):
    """Wide-band wash: a directional dissolve, not a hard wipe.

    A narrow band cut a circle across the plate (the old radial attempt) and the
    seam read as a lens over the map; with a band this wide the change is a
    smooth gradient travelling west to east, so no geometry is invented.
    """
    return np.clip((p - v) / band, 0.0, 1.0)


def sweep(kind, p, band, y0, y1):
    xs = (np.arange(CW, dtype=np.float32) + 0.5) / CW
    ys = (np.arange(y0, y1, dtype=np.float32) + 0.5) / CH
    if kind == "west":
        m = np.broadcast_to(front(p, xs[None, :], band, 0.62), (y1 - y0, CW))
    elif kind == "twofront":
        v = np.abs(xs - 0.5)[None, :]
        m = np.broadcast_to(front(p, v, band, 0.30), (y1 - y0, CW))
    else:  # centre-out (kept for reference)
        X = xs[None, :]
        Y = ys[:, None]
        d = np.sqrt((X - RAD_C[0]) ** 2 + (Y - RAD_C[1]) ** 2) / RAD_NORM
        m = np.broadcast_to(front(p, d, band, 0.34), (y1 - y0, CW))
    return m


RAD_C = (LABELS["WARSAW"]["x"] / CW, LABELS["WARSAW"]["y"] / CH)
RAD_NORM = max(math.hypot(cx - RAD_C[0], cy - RAD_C[1])
               for cx, cy in ((0, 0), (1, 0), (0, 1), (1, 1)))


def map_frame(t):
    tr = transition_at(t)
    if tr is None:
        return base(act_at(t)["year"]).copy()
    A, B = base(tr["a"]), base(tr["b"])
    u = ease((t - tr["t0"]) / (tr["t1"] - tr["t0"]))
    p = u * tr["p_max"]
    out = A.copy()          # the caption band is identical in every state
    for y0 in range(0, CH, 410):
        y1 = min(CH, y0 + 410)
        m = sweep(tr["kind"], p, tr["band"], y0, y1)[..., None]
        a = A[y0:y1].astype(np.int16)
        b = B[y0:y1].astype(np.int16)
        out[y0:y1] = (a + ((b - a) * (m * 255.0).astype(np.int16)) // 255).astype(np.uint8)
    return out


# ------------------------------------------------------------------ text cache
_cache = {}
F_YEAR = ImageFont.truetype(CINZEL, int(266 * S))
F_KICK = ImageFont.truetype(MONT_SB, int(30 * S))
F_LAB = ImageFont.truetype(CINZEL, int(31 * S))
F_STATE = ImageFont.truetype(MONT_SB, int(23 * S))
F_CAP = ImageFont.truetype(MONT_SB, int(42 * S))
F_SM = ImageFont.truetype(MONT_M, int(15 * S))
CAP_STYLE = Style(face=R.INK, face_lo=R.INK, outline=None, outline_w=0, extrude=0, rim=0, shadows=())
SRC_STYLE = Style(face=(96, 84, 68), face_lo=(96, 84, 68), outline=None, outline_w=0,
                  extrude=0, rim=0, shadows=())

# every caption shares one ink top, so the band never shifts between stats
CAP_REF = min(CAP_Y + 30 * S + (text_layer(c["cap"], F_CAP, 0.4 * S, "ma", CAP_STYLE) or {"ink": (0, 0)})["ink"][1]
              for c in ACTS)



def cached(text, font, tracking, style, anchor="la"):
    k = (text, id(font), tracking, id(style), anchor)
    if k not in _cache:
        if len(_cache) > 40:
            _cache.clear()
        _cache[k] = text_layer(text, font, tracking, anchor, style)
    return _cache[k]


def frame(t, want_boxes=True):
    m = map_frame(t)
    frame_img = Image.fromarray(m).convert("RGBA")
    del m
    boxes = {}

    # ---- year (counts through a transition, motion-blurred while it spins)
    yv, speed = year_at(t)
    tr = transition_at(t)
    yr = int(round(yv))
    blur = 0.0
    if tr is not None:
        blur = min(4.2, speed * 1.5)
    scale = 1.0
    for a in ACTS:
        if 0 <= t - a["t0"] < 0.30 and tr is None:
            scale = 1.0 + 0.045 * (1.0 - ease((t - a["t0"]) / 0.30))
    if t < 0.45:                        # opening settle
        scale = 1.0 + 0.05 * (1.0 - ease(t / 0.45))
    tl = text_layer(str(yr), F_YEAR, 1.0 * S, "la", YEAR_STYLE, blur_y=blur)
    b = place(frame_img, tl, YEAR_XY[0], YEAR_XY[1], 1.0, scale)
    if b:
        boxes["year"] = b

    # ---- kicker + rule (crossfade at the transition midpoint)
    kick_alpha = 1.0
    kap = cap_alpha = src_alpha = 1.0
    act = act_at(t)
    if tr is not None:
        mid = (tr["t0"] + tr["t1"]) / 2
        kap = 1.0 - smoothstep(mid - 0.24, mid + 0.02, t) if t < mid else smoothstep(mid - 0.02, mid + 0.24, t)
        cap_alpha = src_alpha = kap
        if t < mid:
            act = [a for a in ACTS if a["year"] == tr["a"]][0]
        else:
            act = [a for a in ACTS if a["year"] == tr["b"]][0]
    kick_alpha = kap
    kt = cached(act["kicker"], F_KICK, 7.0 * S, KICK_STYLE)
    kb = place(frame_img, kt, 76 * S, KICK_Y, kick_alpha)
    if kb:
        boxes["kicker"] = kb
    # rule under the kicker: a short accent that grows with the type
    if kick_alpha > 0.01:
        d = ImageDraw.Draw(frame_img)
        kx1 = kb[2] if kb else 76 * S + 200 * S
        x0, x1 = 78 * S, 78 * S + (kx1 - 78 * S) * 0.34 * kick_alpha
        y = KICK_RULE_Y
        d.line([(x0, y), (x1, y)], fill=(255, 250, 238, int(215 * kick_alpha)), width=3 * S)
        d.line([(x0, y + 3 * S), (x1, y + 3 * S)], fill=(38, 30, 20, int(120 * kick_alpha)), width=S)

    # ---- city / state labels (fixed pixels; only their ink fades)
    for name, spec in LABELS.items():
        a = label_alpha(name, t)
        if a <= 0.01:
            continue
        st = CITY_STYLE if spec["style"] == "city" else STATE_STYLE
        f = F_LAB if spec["style"] == "city" else F_STATE
        trk = 3.0 * S if spec["style"] == "city" else 5.0 * S
        lt = cached(name, f, trk, st, spec["anchor"])
        lx = spec["x"] + spec["dx"] * S
        ly = spec["y"] + spec["dy"] * S
        rise = 8 * S * (1.0 - a)               # a short rise while it fades in
        lb = place(frame_img, lt, lx, ly + rise, a)
        if lb:
            boxes["label:" + name] = lb
        d = ImageDraw.Draw(frame_img)
        r = 5 * S if spec["style"] == "city" else 0
        if r:
            cx, cy = spec["x"], spec["y"]
            d.ellipse([cx - r - 3 * S, cy - r - 3 * S, cx + r + 3 * S, cy + r + 3 * S],
                      fill=(250, 245, 233, int(200 * a)))
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(28, 22, 15, int(255 * a)))
            d.ellipse([cx - r + 2 * S, cy - r + 2 * S, cx + r - 3 * S, cy + r - 3 * S],
                      fill=(240, 232, 214, int(70 * a)))

    # ---- caption (band: the ink's top edge is the same pixel on every frame)
    ct = cached(act["cap"], F_CAP, 0.4 * S, CAP_STYLE, "ma")
    dy = CAP_REF - (CAP_Y + 30 * S + ct["ink"][1])
    cb = place(frame_img, ct, CW / 2, CAP_Y + 30 * S, cap_alpha, dy=dy)
    if cb:
        boxes["caption"] = cb
    st = cached(act["src"], F_SM, 0.9 * S, SRC_STYLE, "ra")
    sb = place(frame_img, st, SRC_XY[0], SRC_XY[1] + 10 * S, src_alpha)
    if sb:
        boxes["source"] = sb

    # ---- scale bar (static)
    d = ImageDraw.Draw(frame_img)
    km = 200
    x0 = 74 * S
    y0 = CH + 196 * S
    x1 = x0 + km / (111.32 * math.cos(math.radians(51.5))) / (geo.LON1 - geo.LON0) * CW
    d.line([(x0, y0), (x1, y0)], fill=R.INK_SOFT + (230,), width=3 * S)
    for xx in (x0, x1):
        d.line([(xx, y0 - 7 * S), (xx, y0 + 7 * S)], fill=R.INK_SOFT + (230,), width=3 * S)
    d.text((x0, y0 - 34 * S), "200 KM", font=F_SM, fill=R.INK_SOFT + (215,))
    boxes["scale"] = (x0, y0 - 34 * S, x1, y0 + 7 * S)

    # ---- end fade (last 0.5 s to paper, so the loop stops cleanly)
    if t > DUR - 0.55:
        a = 1.0 - ease((t - (DUR - 0.55)) / 0.55)
        frame_img = Image.blend(Image.new("RGBA", frame_img.size, R.PAPER + (255,)), frame_img, a)
    return frame_img, boxes


def render_still(t, path):
    img, boxes = frame(t)
    out = img.resize((geo.W_PX, geo.H_PX), Image.LANCZOS)
    out.save(path)
    print(path, "boxes", {k: tuple(round(v, 1) for v in b) for k, b in boxes.items()})
    return out


def render_mp4(t0, t1, path, audio=None, crf=18):
    n = int(round((t1 - t0) * FPS))
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{geo.W_PX}x{geo.H_PX}", "-r", str(FPS), "-i", "-", "-an",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
           "-pix_fmt", "yuv420p", "-g", "60", str(path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    rows = []
    for i in range(n):
        t = t0 + i / FPS
        img, boxes = frame(t)
        small = img.resize((geo.W_PX, geo.H_PX), Image.LANCZOS)
        p.stdin.write(small.convert("RGB").tobytes())
        rows.append(dict(f=i, t=round(t, 3),
                         boxes={k: [round(v, 1) for v in b] for k, b in boxes.items()}))
        if i % 60 == 0:
            print("frame", i, "/", n, flush=True)
    p.stdin.close()
    p.wait()
    (OUT / f"boxes_{t0:05.2f}.json").write_text(json.dumps(rows))
    return path


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "still"
    if cmd == "still":
        t = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0
        out = sys.argv[3] if len(sys.argv) > 3 else str(OUT / f"still_{t:05.2f}.png")
        render_still(t, out)
    elif cmd == "mp4":
        a, b = float(sys.argv[2]), float(sys.argv[3])
        out = sys.argv[4]
        print(render_mp4(a, b, out, sys.argv[5] if len(sys.argv) > 5 else None))
