"""Stagecraft — enter, hold, exit, and motion for v2 overlays.

The factory modules already knew how to ride a ship on a drawn route
(`modules/flow.py` `_ship_on`), light a route in order, and settle a graphic
after the camera (`GraphicChain`, `ICON_MOTION`). v2 was painting the finished
picture on the first frame: fills at full alpha, numbers at their final
value, props re-popping after every cut, ships sitting on the beach.

Everything here is generic. A story opts in with fields (`transfer`, `count`,
`ride`, `sea`, `pid`, `stations`); episodes that leave them off render exactly
as before. QC in `qc_gates()` exercises the same functions the compositor
calls, so a regression fails on every episode, not only on a remake.

Silent timelines (no Supertonic): `silent_timeline(story)` writes the beat
clock from the clause text. `ggt.py render` then draws frames without a voice.
"""
from __future__ import annotations

import math
from collections import OrderedDict

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


# --------------------------------------------------------------------- easing
def smoother(u):
    """Ken Perlin's smootherstep. Flat at both ends, so nothing pops."""
    u = min(1.0, max(0.0, float(u)))
    return u * u * u * (u * (u * 6.0 - 15.0) + 10.0)


def transfer_u(elapsed, dur):
    """0 at the start of a transfer, 1 only once `dur` has elapsed."""
    return smoother(float(elapsed) / max(0.05, float(dur)))


def fill_fade(fill, t):
    """Alpha multiplier for a fill. Default stays the 0.18 s linear fade.

    `ease` (seconds) opts into smootherstep over that whole window, in and
    out. Existing stories that do not set it keep the original ramp.
    """
    a0 = float(fill.get("a", 0))
    b0 = float(fill.get("b", 1e9))
    if fill.get("ease"):
        fade = max(0.05, float(fill["ease"]))
        mul = 1.0
        if t - a0 < fade:
            mul *= smoother((t - a0) / fade)
        if b0 - t < fade:
            mul *= smoother((b0 - t) / fade)
        return mul
    mul = 1.0
    if t - a0 < 0.18:
        mul *= max(0.0, (t - a0) / 0.18)
    if b0 - t < 0.18:
        mul *= max(0.0, (b0 - t) / 0.18)
    return mul


def apply_sweep(img, u, direction="east", soft=0.05):
    """Reveal `img` along `direction` by progress `u` (0 hidden, 1 shown)."""
    arr = np.array(img)
    if arr.ndim != 3 or arr.shape[2] != 4:
        return img
    h, w = arr.shape[:2]
    d = (direction or "east").lower()
    if d == "west":
        axis = np.linspace(1.0, 0.0, w, dtype=np.float32)[None, :]
    elif d == "south":
        axis = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    elif d == "north":
        axis = np.linspace(1.0, 0.0, h, dtype=np.float32)[:, None]
    elif d == "radial":
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        axis = np.sqrt(((xx - w / 2) / max(1, w / 2)) ** 2
                       + ((yy - h / 2) / max(1, h / 2)) ** 2)
        m = float(axis.max()) or 1.0
        axis = axis / m
    else:
        axis = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    edge = np.clip((float(u) - axis) / max(1e-3, soft), 0.0, 1.0)
    if edge.ndim == 1:
        edge = edge.reshape(1, -1) if d in ("east", "west") else edge.reshape(-1, 1)
    out = arr.copy()
    out[:, :, 3] = (out[:, :, 3].astype(np.float32) * edge).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def paint_transfer(fr, cam, fill, t, fill_polygon, hex_of, rings_of):
    """Paint a region that changes hands.

    `from` is the colour already on the map (eased in). `col` sweeps over it
    along `transfer.dir` for `transfer.dur` seconds. With no `from`, `col`
    itself sweeps on, which is the eased entrance of a new fill.
    """
    spec = fill.get("transfer") or {}
    if not isinstance(spec, dict):
        spec = {}
    a0 = float(fill.get("a", 0))
    dur = float(spec.get("dur", fill.get("ease") or 1.1))
    u = transfer_u(t - a0, dur)
    direction = spec.get("dir", "east")
    alpha = float(fill.get("alpha", 0.72))
    rings = rings_of(fill["region"])
    W, H = fr.size

    def _paint(dest, col, al):
        if al <= 0.01:
            return
        for ring in rings:
            pts = [cam(x, y) for x, y in ring]
            if not pts:
                continue
            if max(p[0] for p in pts) < -50 or min(p[0] for p in pts) > W + 50:
                continue
            fill_polygon(dest, pts, col, al)

    src = fill.get("from")
    if src:
        inn = smoother(min(1.0, max(0.0, (t - a0) / 0.35)))
        _paint(fr, hex_of(src), alpha * inn)
    lay = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    _paint(lay, hex_of(fill["col"]), alpha)
    fr.alpha_composite(apply_sweep(lay, u, direction))
    return True


# --------------------------------------------------------------------- numbers
def count_text(ov, t, a):
    """The string a `count` number shows at time t. The final frame is `text`."""
    spec = ov.get("count") or {}
    v0 = float(spec.get("from", 0))
    v1 = float(spec["to"])
    dur = float(spec.get("dur", 0.9))
    u = smoother((t - a) / dur) if dur > 0 else 1.0
    if u >= 0.995 and ov.get("text"):
        return str(ov["text"])
    v = v0 + (v1 - v0) * u
    fmt = spec.get("fmt", "group")
    prefix = str(spec.get("prefix", ""))
    if fmt == "money":
        return f"${int(round(v)):,}"
    if fmt == "cents":
        return f"{v:.1f}¢"
    if fmt == "year":
        return str(int(round(v)))
    if fmt == "tenth":
        return f"{v:.1f}"
    if fmt == "compact":
        n = abs(v)
        if n >= 1e9:
            s = f"{v / 1e9:.1f}B"
        elif n >= 1e6:
            s = f"{v / 1e6:.1f}M"
        else:
            s = f"{int(round(v)):,}"
        return prefix + s
    return prefix + f"{int(round(v)):,}"


def count_progress(ov, t, a):
    spec = ov.get("count") or {}
    dur = float(spec.get("dur", 0.9))
    return smoother((t - a) / dur) if dur > 0 else 1.0


# --------------------------------------------------------------------- medallion
_MED = OrderedDict()


def _cover_square(im, side, crop=None):
    im = im.convert("RGBA")
    if crop and len(crop) == 4:
        w, h = im.size
        x, y, cw, ch = [float(v) for v in crop]
        im = im.crop((int(x * w), int(y * h), int((x + cw) * w), int((y + ch) * h)))
    w, h = im.size
    s = min(w, h)
    im = im.crop(((w - s) // 2, (h - s) // 2, (w + s) // 2, (h + s) // 2))
    return im.resize((side, side), Image.LANCZOS)


def medallion_sprite(im, diameter, name=None, ring=None, crop=None):
    """Circular portrait: white ring, soft shadow, optional name pill.

    `diameter` is the face, in pixels. The returned canvas is taller when a
    name is set, and wider by the shadow pad.
    """
    d = max(48, int(diameter))
    ring_px = int(ring if ring is not None else max(4, round(d * 0.045)))
    face = _cover_square(im, d, crop)
    mask = Image.new("L", (d, d), 0)
    ImageDraw.Draw(mask).ellipse([1, 1, d - 2, d - 2], fill=255)
    circ = Image.new("RGBA", (d, d), (0, 0, 0, 0))
    circ.paste(face, (0, 0), mask)
    disc = Image.new("RGBA", (d, d), (0, 0, 0, 0))
    ImageDraw.Draw(disc).ellipse([0, 0, d - 1, d - 1], fill=(255, 255, 255, 255))
    disc.alpha_composite(circ)
    # ring sits on top of the photo, inset so the outer edge stays white
    rim = Image.new("RGBA", (d, d), (0, 0, 0, 0))
    ImageDraw.Draw(rim).ellipse([ring_px // 2, ring_px // 2, d - 1 - ring_px // 2,
                                 d - 1 - ring_px // 2],
                                outline=(255, 255, 255, 255), width=ring_px)
    disc.alpha_composite(rim)
    pad = max(10, d // 10)
    name_h = 0
    pill = None
    if name:
        import gv2
        pill = gv2.text_sprite(str(name), max(22, int(d * 0.16)), (255, 255, 255),
                               "montserrat_bold", 0,
                               [{"dx": 0, "dy": 2, "blur": 2, "col": (0, 0, 0), "alpha": 200},
                                {"dx": 0, "dy": 5, "blur": 8, "col": (0, 0, 0), "alpha": 140}],
                               0.08)
        name_h = pill.height + int(d * 0.08)
    canvas = Image.new("RGBA", (d + pad * 2, d + pad * 2 + name_h), (0, 0, 0, 0))
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([pad + 2, pad + 8, pad + d + 2, pad + d + 8],
                               fill=(0, 0, 0, 140))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(4, d * 0.06))))
    canvas.alpha_composite(disc, (pad, pad))
    if pill is not None:
        canvas.alpha_composite(pill, ((canvas.width - pill.width) // 2, pad + d + 4))
    canvas._ring = ring_px
    canvas._face = d
    canvas._pad = pad
    return canvas


def medallion_from(ov, diameter=None):
    """Load `ov['src']` (assets-relative) and build the medallion sprite."""
    import assets_bridge
    src = str(ov.get("src") or "")
    d = int(diameter or float(ov.get("size", 0.24)) * 1080)
    key = (src, d, str(ov.get("name") or ""), tuple(ov.get("crop") or ()))
    hit = _MED.get(key)
    if hit is not None:
        return hit
    im = assets_bridge.load_image(src)
    if im is None:
        return None
    spr = medallion_sprite(im, d, ov.get("name"), ov.get("ring"), ov.get("crop"))
    _MED[key] = spr
    while len(_MED) > 24:
        _MED.popitem(last=False)
    return spr


# --------------------------------------------------------------------- compare
def _shoelace(ring):
    a = 0.0
    for i, (x, y) in enumerate(ring):
        x2, y2 = ring[(i + 1) % len(ring)]
        a += x * y2 - x2 * y
    return abs(a) * 0.5


def largest_ring(rings):
    rings = [r for r in rings if len(r) >= 3]
    if not rings:
        return []
    return max(rings, key=_shoelace)


def centroid(rings):
    """Area-weighted centroid of one or more rings (screen or geo)."""
    tot = 0.0
    sx = sy = 0.0
    for ring in rings:
        if len(ring) < 3:
            continue
        a = 0.0
        cx = cy = 0.0
        for i, (x, y) in enumerate(ring):
            x2, y2 = ring[(i + 1) % len(ring)]
            cross = x * y2 - x2 * y
            a += cross
            cx += (x + x2) * cross
            cy += (y + y2) * cross
        a *= 0.5
        if abs(a) < 1e-6:
            continue
        sx += cx / (6.0 * a) * abs(a)
        sy += cy / (6.0 * a) * abs(a)
        tot += abs(a)
    if tot <= 0:
        pts = [p for r in rings for p in r]
        if not pts:
            return 0.0, 0.0
        return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    return sx / tot, sy / tot


def _scale_about(rings, cx, cy, k):
    return [[(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in ring] for ring in rings]


def slide_rings(src, onto, u, fit_px=None):
    """Translate `src` toward `onto`.

    Scale stays 1 unless `fit_px` is set (a symbolic cutout sized to the frame,
    not a true-size compare). True-size is the default: Greenland on Africa
    keeps its map area.
    """
    if not src:
        return []
    u = min(1.0, max(0.0, float(u)))
    if fit_px:
        sc0 = centroid(src)
        ys = [p[1] for ring in src for p in ring]
        h = (max(ys) - min(ys)) or 1.0
        src = _scale_about(src, sc0[0], sc0[1], float(fit_px) / h)
    sc = centroid(src)
    oc = centroid(onto) if onto else sc
    dx, dy = (oc[0] - sc[0]) * u, (oc[1] - sc[1]) * u
    return [[(x + dx, y + dy) for x, y in ring] for ring in src]


AFRICA = (
    "Morocco", "Algeria", "Tunisia", "Libya", "Egypt", "Western Sahara",
    "Mauritania", "Mali", "Niger", "Chad", "Sudan", "Eritrea", "Ethiopia",
    "Somalia", "Senegal", "Guinea", "Sierra Leone", "Liberia", "Ivory Coast",
    "Ghana", "Togo", "Benin", "Nigeria", "Cameroon", "Central African Republic",
    "South Sudan", "Gabon", "Angola", "Zambia", "Namibia", "Botswana",
    "Zimbabwe", "Mozambique", "United Republic of Tanzania", "Kenya", "Uganda",
    "South Africa", "Madagascar", "Republic of the Congo",
    "Democratic Republic of the Congo",
)


def rings_of(name):
    """Natural Earth rings, plus the continent name `Africa` and inline rings."""
    import gv2
    if isinstance(name, (list, tuple)):
        return gv2.region_rings(name)
    if str(name) == "Africa":
        out = []
        for c in AFRICA:
            try:
                out.extend(gv2.region_rings(c))
            except Exception:                                  # noqa: BLE001
                continue
        return out
    return gv2.region_rings(name)


def compare_pose(ov, cam, t, a):
    """(moved screen rings, progress). Progress stays 0 during `detach`."""
    src = largest_ring(rings_of(ov.get("src")))
    onto = rings_of(ov.get("onto"))
    if not src:
        return [], 0.0
    src_px = [[cam(x, y) for x, y in src]]
    onto_px = [[cam(x, y) for x, y in ring] for ring in onto]
    # Mercator inflates high latitudes. `area` rescales by cos(lat) so a
    # shape moved toward the equator shows its true size, not its stretched one.
    if ov.get("area"):
        slat = centroid([[(x, y) for x, y in src]])[1]
        olat = centroid(onto)[1] if onto else slat
        k = math.cos(math.radians(slat)) / max(0.25, math.cos(math.radians(olat)))
        c = centroid(src_px)
        src_px = _scale_about(src_px, c[0], c[1], k)
    detach = float(ov.get("detach", 0.28))
    slide = float(ov.get("slide", 1.2))
    elapsed = t - a
    if elapsed < detach:
        u = 0.0
    else:
        u = smoother((elapsed - detach) / max(0.05, slide))
    fit_px = float(ov["fit"]) * 1920.0 if ov.get("fit") else None
    return slide_rings(src_px, onto_px, u, fit_px), u


def draw_compare(fr, ov, cam, t, a, al):
    """Detached territory cutout: white rim, drop shadow, slides at map scale."""
    rings, _u = compare_pose(ov, cam, t, a)
    if not rings or not rings[0]:
        return 0
    col = ov.get("col") or (242, 196, 70)
    if isinstance(col, str):
        col = tuple(int(col.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    col = tuple(int(v) for v in col[:3])
    W, H = fr.size
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    ds = ImageDraw.Draw(sh)
    for ring in rings:
        if len(ring) < 3:
            continue
        pts = [(p[0], p[1]) for p in ring]
        shadow = [(p[0] + 8, p[1] + 14) for p in pts]
        ds.polygon(shadow, fill=(0, 0, 0, int(120 * al)))
        d.polygon(pts, fill=col + (int(210 * al),))
        d.line(pts + [pts[0]], fill=(255, 255, 255, int(245 * al)), width=4, joint="curve")
    fr.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
    fr.alpha_composite(lay)
    return 1


# --------------------------------------------------------------------- routes
def path_fraction(pts, xy):
    """0–1 position of the point on `pts` nearest to `xy` (any 2D space)."""
    if len(pts) < 2:
        return 0.0
    best = (1e18, 0.0)
    acc = 0.0
    total = 0.0
    seg = []
    for p, q in zip(pts, pts[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        seg.append(L)
        total += L
    if total < 1e-6:
        return 0.0
    walked = 0.0
    for (p, q), L in zip(zip(pts, pts[1:]), seg):
        if L <= 1e-9:
            walked += L
            continue
        vx, vy = q[0] - p[0], q[1] - p[1]
        t = ((xy[0] - p[0]) * vx + (xy[1] - p[1]) * vy) / (L * L)
        t = min(1.0, max(0.0, t))
        cx, cy = p[0] + vx * t, p[1] + vy * t
        dist = math.hypot(xy[0] - cx, xy[1] - cy)
        at = (walked + L * t) / total
        if dist < best[0]:
            best = (dist, at)
        walked += L
    return best[1]


def station_lit(reveal_u, frac, lead=0.02):
    """A station lights when the drawn head reaches it."""
    return float(reveal_u) + 1e-9 >= max(0.0, float(frac) - lead)


def point_along(pts, u):
    """Point and compass heading (degrees, 0 = +x) at fraction `u`."""
    if not pts:
        return 0.0, 0.0, 0.0
    if len(pts) == 1:
        return float(pts[0][0]), float(pts[0][1]), 0.0
    u = min(1.0, max(0.0, float(u)))
    lens = [math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pts, pts[1:])]
    total = sum(lens) or 1.0
    want = u * total
    acc = 0.0
    for (p, q), L in zip(zip(pts, pts[1:]), lens):
        if acc + L >= want and L > 0:
            f = (want - acc) / L
            x = p[0] + (q[0] - p[0]) * f
            y = p[1] + (q[1] - p[1]) * f
            return x, y, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        acc += L
    p, q = pts[-2], pts[-1]
    return float(q[0]), float(q[1]), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))


def ride_frac(t, a, spec):
    """Fraction along a ride. `ease` is `linear` (default) or `smooth`.

    Linear keeps a hull where a tracking camera can follow it. The first 15%
    eases in so the prop does not jerk, then distance is uniform. `smooth`
    is smootherstep, for a count-up style arrival.
    """
    delay = float(spec.get("delay", 0))
    dur = float(spec.get("dur", 2.0))
    u = (t - a - delay) / max(0.05, dur)
    u = min(1.0, max(0.0, u))
    if spec.get("ease") == "smooth":
        return smoother(u)
    if u < 0.15:
        return smoother(u / 0.15) * 0.15
    return u


def ride_screen(spec, cam, t, a):
    pts = [cam(float(p[0]), float(p[1])) for p in spec.get("pts") or []]
    return point_along(pts, ride_frac(t, a, spec))


def yaw_bin(heading_deg):
    """Nearest baked yaw (0 / 45 / 90) for a screen heading."""
    a = abs(float(heading_deg)) % 180.0
    if a < 22 or a > 158:
        return 0
    if a < 67 or a >= 113:
        return 45
    return 90


def dress_route(fr, ov, cam, t, a, rec, col, width, al, reveal_f):
    """Flow chevrons, endpoint caps and stations that light as the line draws.

    `rec` is the already-revealed screen polyline. Stations are authored in
    lon/lat; a station stays dark until `reveal_f` passes its path fraction.
    """
    n = 0
    W, H = fr.size
    if ov.get("flow") and len(rec) > 2:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        spacing = max(36.0, width * 3.2)
        phase = (t * 70.0) % spacing
        lens = [math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(rec, rec[1:])]
        total = sum(lens)
        pos = phase
        while total > 8 and pos < total:
            acc = 0.0
            for (p, q), L in zip(zip(rec, rec[1:]), lens):
                if L > 0 and acc + L >= pos:
                    f = (pos - acc) / L
                    x = p[0] + (q[0] - p[0]) * f
                    y = p[1] + (q[1] - p[1]) * f
                    ang = math.atan2(q[1] - p[1], q[0] - p[0])
                    nx, ny = math.cos(ang), math.sin(ang)
                    px, py = -ny, nx
                    ah = max(8.0, width * 0.55)
                    d.line([(x - ah * nx + 5 * px, y - ah * ny + 5 * py), (x, y),
                            (x - ah * nx - 5 * px, y - ah * ny - 5 * py)],
                           fill=(255, 255, 255, int(230 * al)), width=max(3, int(width * 0.28)))
                    break
                acc += L
            pos += spacing
        fr.alpha_composite(lay)
        n += 1
    pts = ov.get("pts") or []
    stations = list(ov.get("stations") or [])
    if ov.get("caps") and len(pts) >= 2:
        stations = [{"geo": pts[0], "label": (ov.get("caps_labels") or ["", ""])[0], "_end": 0}] \
            + stations + [{"geo": pts[-1], "label": (ov.get("caps_labels") or ["", ""])[-1], "_end": 1}]
    if not stations:
        return n
    import gv2
    d2 = ImageDraw.Draw(fr)
    for i, st in enumerate(stations):
        geo = st.get("geo") or st.get("lonlat")
        if not geo:
            continue
        frac = path_fraction(pts, (float(geo[0]), float(geo[1])))
        if ov.get("reveal"):
            lit = station_lit(reveal_f, frac)
        else:
            lit = (t - a) >= i * float(ov.get("stagger", 0.22))
        x, y = cam(float(geo[0]), float(geo[1]))
        if not (-40 <= x <= W + 40 and -40 <= y <= H + 40):
            continue
        r = max(7.0, width * 0.55)
        if lit:
            d2.ellipse([x - r - 3, y - r - 3, x + r + 3, y + r + 3],
                       fill=(255, 255, 255, int(230 * al)))
            d2.ellipse([x - r, y - r, x + r, y + r], fill=tuple(col) + (int(255 * al),))
            label = str(st.get("label") or "")
            if label:
                spr = gv2.text_sprite(label, 36, (255, 255, 255), "montserrat_bold", 0,
                                      [{"dx": 0, "dy": 2, "blur": 2, "col": (0, 0, 0), "alpha": 180}],
                                      0.04)
                fr.alpha_composite(spr, (int(x + r + 8), int(y - spr.height / 2)))
            n += 1
        else:
            d2.ellipse([x - r * 0.55, y - r * 0.55, x + r * 0.55, y + r * 0.55],
                       outline=(255, 255, 255, int(140 * al)), width=3)
    return n


# --------------------------------------------------------------------- sea berth
_LAND = OrderedDict()


def land_mask(cam):
    import plate
    key = (round(float(cam.lon), 3), round(float(cam.lat), 3),
           round(float(getattr(cam, "hd", 0)), 3))
    hit = _LAND.get(key)
    if hit is not None:
        return hit
    m = plate.land(cam)
    _LAND[key] = m
    while len(_LAND) > 6:
        _LAND.popitem(last=False)
    return m


def berth(x, y, land, radius=36):
    """Move a maritime prop off land. A point already at sea stays put.

    `land` is a boolean array, True on land, row 0 at the top of the frame.
    Off-frame anchors are left alone (the prop is not in this shot).
    """
    if land is None:
        return float(x), float(y)
    h, w = land.shape[:2]
    xi, yi = int(round(x)), int(round(y))

    def sea(px, py):
        if px < 0 or py < 0 or px >= w or py >= h:
            return None
        return not bool(land[py, px])

    here = sea(xi, yi)
    if here is None or here:
        return float(x), float(y)
    for r in range(4, int(radius) + 1, 3):
        for k in range(16):
            ang = k * math.pi / 8.0
            px = int(round(x + math.cos(ang) * r))
            py = int(round(y + math.sin(ang) * r))
            if sea(px, py):
                return float(px), float(py)
    return float(x), float(y)


# --------------------------------------------------------------------- persist
_CHAIN = {}


def _chain_ids(story, tl):
    key = (id(story), id(tl))
    hit = _CHAIN.get(key)
    if hit is not None:
        return hit
    groups = {}
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        for ov in b.get("overlays") or []:
            pid = ov.get("pid")
            if not pid:
                continue
            a = tb["t0"] + float(ov.get("a", 0))
            z = tb["t0"] + float(ov["b"]) if ov.get("b") is not None else tb["t1"] + 4.0
            groups.setdefault(str(pid), []).append((a, z, ov))
    cont = set()
    for rows in groups.values():
        rows.sort(key=lambda r: r[0])
        for (_a0, z0, _o0), (a1, _z1, ov) in zip(rows, rows[1:]):
            if a1 - z0 <= 0.35:
                cont.add(id(ov))
    _CHAIN[key] = cont
    if len(_CHAIN) > 6:
        _CHAIN.pop(next(iter(_CHAIN)))
    return cont


def continuing(story, tl, ov):
    """True when this overlay carries a `pid` that was already on screen."""
    if not ov.get("pid"):
        return False
    return id(ov) in _chain_ids(story, tl)


def drop_superseded(items):
    """One body per `pid`: the later window wins, so a cut does not draw two."""
    best = {}
    for it in items:
        pid = it["ov"].get("pid")
        if not pid:
            continue
        cur = best.get(pid)
        if cur is None or it["win"][0] >= cur["win"][0]:
            best[pid] = it
    if not best:
        return items
    keep = {id(it["ov"]) for it in best.values()}
    return [it for it in items if not it["ov"].get("pid") or id(it["ov"]) in keep]


def pass_persist(story, tl, log):
    """Mark a continued `pid` as `enter: hold` so the renderer does not re-pop it."""
    _CHAIN.pop((id(story), id(tl)), None)
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        for ov in b.get("overlays") or []:
            if continuing(story, tl, ov) and ov.get("enter") != "hold":
                ov["enter"] = "hold"
                log.append({"rule": "stage:persist", "pid": ov.get("pid"),
                            "beat": b.get("id"), "kind": ov.get("kind")})


# --------------------------------------------------------------------- timeline
def silent_timeline(story, wps=2.55, gap=0.30, clause_gap=0.28, first=0.08):
    """A master timeline from the written clauses, when TTS cannot run.

    Gaps sit at 0.28–0.30 s so PAUSE_BAND's short-gap share stays low, and no
    clause runs past 3.3 s. Word times are spread evenly inside the clause.
    """
    t = first
    beats = []
    for b in story["beats"]:
        clauses_in = b.get("clauses") or [{"say": b.get("say") or "", "cap": ""}]
        built = []
        t0 = t
        for i, c in enumerate(clauses_in):
            words = [w for w in str(c.get("say") or "").split() if w]
            if not words:
                words = ["…"]
            dur = min(3.3, max(0.9, len(words) / wps))
            c0, c1 = t, t + dur
            step = dur / len(words)
            ww = [{"w": w, "a": round(c0 + i * step, 3),
                   "b": round(c0 + (i + 1) * step, 3)} for i, w in enumerate(words)]
            built.append({"i": i, "say": c.get("say") or "", "cap": c.get("cap") or "",
                          "t0": round(c0, 3), "t1": round(c1, 3), "words": ww})
            t = c1 + (clause_gap if i < len(clauses_in) - 1 else 0.0)
        t1 = built[-1]["t1"]
        beats.append({"id": b["id"], "role": b.get("role") or "", "say": b.get("say") or "",
                      "t0": round(t0, 3), "t1": round(t1, 3), "clauses": built, "words": []})
        t = t1 + gap
    total = beats[-1]["t1"] + 0.35
    nwords = sum(len(c["words"]) for b in beats for c in b["clauses"])
    return {"total": round(total, 3), "beats": beats,
            "alignment": {"method": "silent_timeline", "note": "authored, no TTS"},
            "wpm": round(nwords / max(0.1, total) * 60, 1),
            "spoken_wpm": round(nwords / max(0.1, total) * 60, 1),
            "first_word_s": first}


# --------------------------------------------------------------------- QC
def _ok(name, ok, **extra):
    extra.update(gate=name, ok=bool(ok))
    return extra


def gate_transfer_ease():
    early = transfer_u(0.05, 1.0)
    late = transfer_u(1.0, 1.0)
    return _ok("TRANSFER_EASE", early < 0.25 and late > 0.98,
               at_5pct=round(early, 4), at_end=round(late, 4),
               limit="a transfer is under 0.25 at 5% of its duration and full at the end")


def gate_count_ease():
    ov = {"text": "$15,000,000", "count": {"from": 0, "to": 15000000, "dur": 1.0, "fmt": "money"}}
    early = count_text(ov, 0.05, 0.0)
    end = count_text(ov, 1.0, 0.0)
    prog = count_progress(ov, 0.05, 0.0)
    ok = early != "$15,000,000" and prog < 0.2 and end == "$15,000,000"
    return _ok("COUNT_EASE", ok, early=early, end=end, progress_at_5pct=round(prog, 4),
               limit="a counted number is not its final text at 5% and matches text at the end")


def gate_medallion_ring():
    im = Image.new("RGBA", (80, 120), (40, 80, 160, 255))
    ImageDraw.Draw(im).rectangle([20, 10, 60, 50], fill=(220, 180, 140, 255))
    spr = medallion_sprite(im, 90, "TEST")
    d = spr._face
    pad = spr._pad
    arr = np.array(spr)
    # outer ring of the disc (just inside the shadow pad) should be white
    cx, cy = pad + d // 2, pad + d // 2
    h, w = arr.shape[:2]

    def white_at(px, py):
        if px < 0 or py < 0 or px >= w or py >= h:
            return False
        p = arr[py, px]
        return p[0] > 230 and p[1] > 230 and p[2] > 230 and p[3] > 200

    # the ring is a few pixels inside the disc edge; sample a band, not one radius
    white = 0
    for ang in (0.0, 1.2, 2.4, 3.6, 4.7):
        if any(white_at(cx + int(r * math.cos(ang)), cy + int(r * math.sin(ang)))
               for r in range(d // 2 - 8, d // 2)):
            white += 1
    named = spr.height > d + pad
    return _ok("MEDALLION_RING", white >= 3 and named,
               white_samples=white, has_name=named,
               limit="a medallion has a white ring and draws its name")


def gate_compare_slide():
    src = [[(0, 0), (4, 0), (4, 2), (0, 2)]]
    onto = [[(10, 10), (16, 10), (16, 18), (10, 18)]]
    a0 = _shoelace(src[0])
    moved0 = slide_rings(src, onto, 0.0)
    moved1 = slide_rings(src, onto, 1.0)
    c0 = centroid(moved0)
    c1 = centroid(moved1)
    onto_c = centroid(onto)
    src_c = centroid(src)
    area_same = abs(_shoelace(moved1[0]) - a0) < 1e-6
    ok = (abs(c0[0] - src_c[0]) < 1e-6 and abs(c1[0] - onto_c[0]) < 0.2
          and abs(c1[1] - onto_c[1]) < 0.2 and area_same)
    return _ok("COMPARE_SLIDE", ok, start=tuple(round(v, 2) for v in c0),
               end=tuple(round(v, 2) for v in c1), area_unchanged=area_same,
               limit="a compare cutout starts on its own centroid, ends on the target, same area")


def gate_ride_along():
    pts = [(0, 0), (100, 0), (100, 50)]
    p0 = point_along(pts, 0.2)
    p1 = point_along(pts, 0.8)
    # 0.2 of length 150 = 30 along the first leg; 0.8 = 120, which is 20 down the second
    on0 = abs(p0[1]) < 1 and 25 < p0[0] < 35
    on1 = abs(p1[0] - 100) < 1 and 15 < p1[1] < 25
    moved = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 40
    return _ok("RIDE_ALONG", on0 and on1 and moved,
               at_20=tuple(round(v, 1) for v in p0[:2]),
               at_80=tuple(round(v, 1) for v in p1[:2]),
               limit="a rider at 20% and 80% sits on the polyline and has travelled")


def gate_sea_berth():
    land = np.zeros((40, 40), dtype=bool)
    land[:, :20] = True
    x0, y0 = berth(10, 20, land, radius=24)
    x1, y1 = berth(30, 20, land, radius=24)
    ok = x0 >= 20 and abs(y0 - 20) < 8 and abs(x1 - 30) < 1 and abs(y1 - 20) < 1
    return _ok("SEA_BERTH", ok, from_land=(x0, y0), from_sea=(x1, y1),
               limit="a point on land is stepped to sea; a point at sea does not move")


def gate_prop_persist():
    story = {"beats": [
        {"id": "a", "overlays": [{"kind": "prop", "pid": "ship", "a": 0.0, "b": 2.0}]},
        {"id": "b", "overlays": [{"kind": "prop", "pid": "ship", "a": 0.1, "b": 2.0}]},
    ]}
    tl = {"beats": [{"t0": 0.0, "t1": 2.0}, {"t0": 2.0, "t1": 4.0}]}
    _CHAIN.pop((id(story), id(tl)), None)
    second = story["beats"][1]["overlays"][0]
    first = story["beats"][0]["overlays"][0]
    ok = continuing(story, tl, second) and not continuing(story, tl, first)
    # a fresh entrance after a long gap must pop again
    story2 = {"beats": [
        {"id": "a", "overlays": [{"kind": "prop", "pid": "ship", "a": 0.0, "b": 1.0}]},
        {"id": "b", "overlays": [{"kind": "prop", "pid": "ship", "a": 0.0, "b": 1.0}]},
    ]}
    tl2 = {"beats": [{"t0": 0.0, "t1": 1.0}, {"t0": 5.0, "t1": 6.0}]}
    _CHAIN.pop((id(story2), id(tl2)), None)
    gap = not continuing(story2, tl2, story2["beats"][1]["overlays"][0])
    return _ok("PROP_PERSIST", ok and gap,
               continued=ok, gap_reenters=gap,
               limit="a pid that abuts the previous window continues; a long gap re-enters")


def gate_route_stations():
    early = station_lit(0.25, 0.80)
    late = station_lit(0.90, 0.80)
    return _ok("ROUTE_STATIONS", (not early) and late,
               lit_before=early, lit_after=late,
               limit="a station stays dark until the drawn head reaches its fraction")


def gate_stage_exit(story):
    """Opt-in devices name their exit. Stories that use none of them pass."""
    bad = []
    for b in story.get("beats") or []:
        for ov in b.get("overlays") or []:
            staged = (ov.get("kind") in ("medallion", "compare") or ov.get("ride")
                      or ov.get("count") or ov.get("pid"))
            if not staged:
                continue
            if ov.get("b") is None or float(ov.get("b")) <= float(ov.get("a", 0)):
                bad.append((b.get("id"), ov.get("kind"), ov.get("pid")))
        for f in (b.get("plate") or {}).get("fills") or []:
            if not (f.get("transfer") or f.get("ease")):
                continue
            if f.get("b") is None:
                bad.append((b.get("id"), "fill", f.get("name") or f.get("region")))
    return _ok("STAGE_EXIT", not bad, open_ended=bad[:6],
               limit="transfer, count, ride, medallion, compare and pid devices set b after a")


def qc_gates(story=None):
    gates = [gate_transfer_ease(), gate_count_ease(), gate_medallion_ring(),
             gate_compare_slide(), gate_ride_along(), gate_sea_berth(),
             gate_prop_persist(), gate_route_stations()]
    if story is not None:
        gates.append(gate_stage_exit(story))
    return gates
