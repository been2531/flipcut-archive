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
def _pinned_timeline(story, clause_gap=0.28, first=0.08):
    """Beats carry absolute `t: [t0, t1]` matching a reference shot list.

    Clauses fill each window with a breath before the next shot, and no clause
    runs past 3.3 s. The visual window is the beat; the speech ends slightly
    before it so the pauses stay inside the band.
    """
    beats = []
    for i, b in enumerate(story["beats"]):
        t0, t1 = float(b["t"][0]), float(b["t"][1])
        clauses_in = b.get("clauses") or [{"say": b.get("say") or "", "cap": ""}]
        # leave 0.28 s before the next shot so every pause sits in the band
        span = max(0.6, t1 - t0 - (first if i == 0 else 0.0) - 0.28)
        gaps = clause_gap * (len(clauses_in) - 1)
        each = (span - gaps) / len(clauses_in)
        # split any clause that would run past 3.3 s
        built_src = []
        for c in clauses_in:
            words = [w for w in str(c.get("say") or "").split() if w] or ["…"]
            n = max(1, int(math.ceil(each / 3.2)))
            if n == 1:
                built_src.append((c, words))
            else:
                step = max(1, len(words) // n)
                for k in range(n):
                    chunk = words[k * step:(k + 1) * step] or words[-1:]
                    built_src.append(({"say": " ".join(chunk), "cap": c.get("cap") if k == 0 else ""}, chunk))
        # recompute each now that the count may have grown
        gaps = clause_gap * (len(built_src) - 1)
        each = max(0.5, (span - gaps) / len(built_src))
        t = t0 + (first if i == 0 else 0.0)
        built = []
        for k, (c, words) in enumerate(built_src):
            c0, c1 = t, t + each
            step = each / len(words)
            ww = [{"w": w, "a": round(c0 + j * step, 3), "b": round(c0 + (j + 1) * step, 3)}
                  for j, w in enumerate(words)]
            built.append({"i": k, "say": c.get("say") or "", "cap": c.get("cap") or "",
                          "t0": round(c0, 3), "t1": round(c1, 3), "words": ww})
            t = c1 + (clause_gap if k < len(built_src) - 1 else 0.0)
        beats.append({"id": b["id"], "role": b.get("role") or "", "say": b.get("say") or "",
                      "t0": round(t0, 3), "t1": round(t1, 3), "clauses": built, "words": []})
    total = beats[-1]["t1"]
    nwords = sum(len(c["words"]) for b in beats for c in b["clauses"])
    return {"total": round(total, 3), "beats": beats,
            "alignment": {"method": "pinned_shots", "note": "windows taken from the reference shot list"},
            "wpm": round(nwords / max(0.1, total) * 60, 1),
            "spoken_wpm": round(nwords / max(0.1, total) * 60, 1),
            "first_word_s": first}


def silent_timeline(story, wps=2.55, gap=0.30, clause_gap=0.28, first=0.08):
    if story.get("beats") and all(isinstance(b.get("t"), (list, tuple)) and len(b["t"]) == 2
                                  for b in story["beats"]):
        return _pinned_timeline(story, clause_gap=clause_gap, first=first)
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


# --------------------------------------------------------------------- bolt
def _resample(raw, step=26.0):
    if len(raw) < 2:
        return list(raw)
    pts = [raw[0]]
    for p, q in zip(raw, raw[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        n = max(1, int(L / step))
        for i in range(1, n + 1):
            u = i / n
            pts.append((p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u))
    return pts


def _jagged(pts, t, amp, phase=0.0):
    out = []
    for i, (x, y) in enumerate(pts):
        if i == 0 or i == len(pts) - 1:
            out.append((x, y))
            continue
        p, q = pts[i - 1], pts[min(i + 1, len(pts) - 1)]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        s = math.sin(i * 1.7 + phase + t * 22.0) * amp
        if i % 2 == 0:
            s *= -1
        out.append((x + nx * s, y + ny * s))
    return out


def bolt_polylines(raw, t, u=1.0, amp=16.0):
    """Main lightning stroke plus side branches, drawn on up to fraction `u`.

    Branches leave the trunk and die out. The trunk flickers with `t`.
    """
    pts = _resample(raw)
    if len(pts) < 2:
        return []
    u = min(1.0, max(0.0, u))
    n = max(2, int(round((len(pts) - 1) * u)) + 1)
    trunk = _jagged(pts[:n], t, amp)
    branches = []
    for i in range(2, len(trunk) - 1, 3):
        x, y = trunk[i]
        p, q = trunk[i - 1], trunk[min(i + 1, len(trunk) - 1)]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        sign = 1.0 if (i // 3) % 2 == 0 else -1.0
        reach = amp * (1.6 + 0.6 * math.sin(i + t))
        fork = [(x, y)]
        for k in range(1, 4):
            fork.append((x + nx * sign * reach * k / 3.0 + dx / L * k * 4,
                         y + ny * sign * reach * k / 3.0 + dy / L * k * 4))
        branches.append(_jagged(fork, t, amp * 0.35, phase=i))
    return [trunk, *branches]


def draw_bolt(fr, ov, cam, t, a, al):
    """A branching lightning stroke along a route, with a glow and a draw-on.

    Not a hero road: HERO_LINE skips `look: "bolt"`.
    """
    raw = [cam(float(p[0]), float(p[1])) for p in ov.get("pts") or []]
    if len(raw) < 2:
        return 0
    reveal = float(ov.get("reveal", 0.9))
    u = min(1.0, max(0.0, (t - a) / max(0.05, reveal)))
    u = 1 - (1 - u) ** 2
    lines = bolt_polylines(raw, t, u, amp=float(ov.get("amp", 18)))
    if not lines:
        return 0
    W, H = fr.size
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    for i, ln in enumerate(lines):
        if len(ln) < 2:
            continue
        w = 18 if i == 0 else 8
        dg.line(ln, fill=(150, 196, 255, int((150 if i == 0 else 110) * al)), width=w, joint="curve")
    fr.alpha_composite(glow.filter(ImageFilter.GaussianBlur(8)))
    core = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dc = ImageDraw.Draw(core)
    for i, ln in enumerate(lines):
        if len(ln) < 2:
            continue
        dc.line(ln, fill=(244, 248, 255, int(245 * al)), width=(5 if i == 0 else 2), joint="curve")
    fr.alpha_composite(core)
    return 1


def bolt_is_jagged(pts):
    """True when a polyline is not a single straight segment."""
    if len(pts) < 4:
        return False
    x0, y0 = pts[0]
    x1, y1 = pts[-1]
    L = math.hypot(x1 - x0, y1 - y0) or 1.0
    off = 0.0
    for x, y in pts[1:-1]:
        off = max(off, abs((y1 - y0) * x - (x1 - x0) * y + x1 * y0 - y1 * x0) / L)
    return off > 6


# --------------------------------------------------------------------- cards
CARD_FACES = ("insert", "board", "title", "sold", "compass")


def _person(d, x, y, h, coat):
    d.ellipse([x - h * 0.16, y - h * 0.42, x + h * 0.16, y - h * 0.12], fill=(224, 186, 150, 255))
    d.polygon([(x - h * 0.22, y - h * 0.12), (x + h * 0.22, y - h * 0.12),
               (x + h * 0.28, y + h * 0.48), (x - h * 0.28, y + h * 0.48)], fill=coat)


def _insert_scene(scene, w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if scene == "snow":
        d.rectangle([0, 0, w, h], fill=(186, 198, 206, 255))
        d.polygon([(0, int(h * 0.55)), (int(w * 0.35), int(h * 0.28)),
                   (int(w * 0.55), int(h * 0.48)), (w, int(h * 0.22)), (w, h), (0, h)],
                  fill=(120, 132, 140, 255))
        d.rectangle([0, int(h * 0.62), w, h], fill=(230, 234, 236, 255))
        _person(d, int(w * 0.38), int(h * 0.62), int(h * 0.28), (70, 78, 86, 255))
        _person(d, int(w * 0.58), int(h * 0.64), int(h * 0.26), (90, 62, 48, 255))
    elif scene == "camp":
        d.rectangle([0, 0, w, int(h * 0.62)], fill=(150, 190, 214, 255))
        d.rectangle([0, int(h * 0.55), w, h], fill=(86, 120, 64, 255))
        for px, ph in ((0.18, 0.42), (0.78, 0.5), (0.88, 0.36)):
            cx, top = int(w * px), int(h * (0.7 - ph))
            d.polygon([(cx, top), (cx - 40, int(h * 0.72)), (cx + 40, int(h * 0.72))],
                      fill=(24, 90, 40, 255))
            d.line([(cx, top), (cx, int(h * 0.78))], fill=(90, 60, 30, 255), width=6)
        for i, x in enumerate((0.32, 0.46, 0.58)):
            _person(d, int(w * x), int(h * 0.62), int(h * 0.22),
                    (40 + i * 30, 50, 90, 255))
    else:  # field
        d.rectangle([0, 0, w, int(h * 0.58)], fill=(168, 206, 228, 255))
        d.ellipse([int(w * 0.7), int(h * 0.08), int(w * 0.88), int(h * 0.22)], fill=(255, 236, 170, 255))
        d.rectangle([0, int(h * 0.52), w, h], fill=(196, 168, 90, 255))
        for i in range(8):
            y = int(h * 0.58) + i * int(h * 0.05)
            d.line([(0, y), (w, y + 12)], fill=(150, 120, 50, 255), width=3)
        _person(d, int(w * 0.42), int(h * 0.58), int(h * 0.32), (210, 196, 160, 255))
        _person(d, int(w * 0.62), int(h * 0.62), int(h * 0.24), (120, 72, 48, 255))
    return im


def draw_card(fr, ov, cam, t, a, al):
    """Illustrated insert, map-board, title plate, sold placard, or compass.

    `face` picks the device. `insert` covers the frame (the reference's
    non-map cuts). `board` is the easel map. `title` is a centred plate.
    `sold` is a placard on a post. `compass` is a small rose.
    """
    face = str(ov.get("face") or "title")
    W, H = fr.size
    p = smoother(min(1.0, max(0.0, (t - a) / 0.28)))
    if face == "insert":
        scene = str(ov.get("scene") or "field")
        key = (scene, W, H)
        im = _CARD.get(key)
        if im is None:
            im = _insert_scene(scene, W, H)
            _CARD[key] = im
        if al < 0.999:
            im = im.copy()
            im.putalpha(im.getchannel("A").point(lambda v, al=al: int(v * al)))
        fr.alpha_composite(im)
        return 1
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if face == "title":
        title = str(ov.get("text") or "")
        sub = str(ov.get("sub") or "")
        import gv2
        tspr = gv2.text_sprite(title, int(H * float(ov.get("size_h", 0.06))), (255, 248, 230),
                               "playfair_black", 0, None, -0.01)
        sspr = gv2.text_sprite(sub, int(H * 0.028), (255, 214, 120), "montserrat_bold", 0, None, 0.08) if sub else None
        bw = max(tspr.width, sspr.width if sspr else 0) + 120
        bh = tspr.height + (sspr.height + 16 if sspr else 0) + 70
        x = int(W * float((ov.get("pos") or [0.5, 0.42])[0]) - bw / 2)
        y = int(H * float((ov.get("pos") or [0.5, 0.42])[1]) - bh / 2)
        d.rounded_rectangle([x, y, x + bw, y + bh], radius=18, fill=(16, 22, 32, int(210 * al)))
        lay.alpha_composite(tspr, (x + (bw - tspr.width) // 2, y + 28))
        if sspr:
            lay.alpha_composite(sspr, (x + (bw - sspr.width) // 2, y + 36 + tspr.height))
        fr.alpha_composite(lay)
        return 1
    if face == "board":
        px, py = ov.get("pos") or [0.5, 0.42]
        x, y = int(W * float(px)), int(H * float(py))
        bw, bh = int(W * 0.42), int(H * 0.22)
        # easel legs
        d.line([(x, y + bh // 2), (x - 30, y + bh)], fill=(90, 60, 36, int(255 * al)), width=8)
        d.line([(x, y + bh // 2), (x + 30, y + bh)], fill=(90, 60, 36, int(255 * al)), width=8)
        d.rounded_rectangle([x - bw // 2, y - bh // 2, x + bw // 2, y + bh // 2],
                            radius=6, fill=(92, 58, 36, int(255 * al)))
        d.rounded_rectangle([x - bw // 2 + 14, y - bh // 2 + 14, x + bw // 2 - 14, y + bh // 2 - 14],
                            radius=4, fill=(214, 196, 156, int(255 * al)))
        # a small blue territory and a red dot, the "one city"
        d.polygon([(x - 40, y + 10), (x + 10, y - 20), (x + 50, y + 6), (x + 4, y + 28)],
                  fill=(46, 95, 214, int(230 * al)))
        d.ellipse([x + 18, y - 8, x + 34, y + 8], fill=(200, 40, 36, int(255 * al)))
        fr.alpha_composite(lay)
        return 1
    if face == "sold":
        if ov.get("geo") and cam is not None:
            x, y = cam(float(ov["geo"][0]), float(ov["geo"][1]))
        else:
            px, py = ov.get("pos") or [0.42, 0.46]
            x, y = W * float(px), H * float(py)
        x, y = int(x), int(y)
        sc = 0.86 + 0.14 * p
        bw, bh = int(150 * sc), int(64 * sc)
        d.rectangle([x - 4, y, x + 4, y + 90], fill=(230, 230, 226, int(255 * al)))
        d.rounded_rectangle([x - bw // 2, y - bh, x + bw // 2, y], radius=6,
                            fill=(196, 32, 36, int(255 * al)))
        import gv2
        word = gv2.text_sprite(str(ov.get("text") or "SOLD"), 36, (255, 255, 255),
                               "montserrat_black", 0, None, 0.06)
        lay.alpha_composite(word, (x - word.width // 2, y - bh // 2 - word.height // 2))
        fr.alpha_composite(lay)
        return 1
    if face == "compass":
        if ov.get("geo") and cam is not None:
            x, y = cam(float(ov["geo"][0]), float(ov["geo"][1]))
        else:
            px, py = ov.get("pos") or [0.62, 0.4]
            x, y = W * float(px), H * float(py)
        r = int(float(ov.get("r", 0.06)) * W)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(230 * al)),
                  outline=(20, 24, 28, int(255 * al)), width=4)
        d.polygon([(x, y - r + 8), (x + 14, y + 8), (x - 14, y + 8)], fill=(196, 40, 36, int(255 * al)))
        d.polygon([(x, y + r - 8), (x + 12, y - 4), (x - 12, y - 4)], fill=(40, 48, 56, int(255 * al)))
        fr.alpha_composite(lay)
        return 1
    return 0


_CARD = {}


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
            if ov.get("kind") == "card":
                staged = True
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


def gate_bolt():
    """A bolt branches, glows as more than one stroke, and draws on."""
    raw = [(0, 0), (40, 80), (20, 180), (60, 280)]
    early = bolt_polylines(raw, 0.2, u=0.45)
    full = bolt_polylines(raw, 0.2, u=1.0)
    later = bolt_polylines(raw, 0.9, u=1.0)
    grew = len(full[0]) > len(early[0]) + 2
    branched = len(full) >= 3
    # a branch tip leaves the trunk
    tip = full[1][-1]
    trunk = full[0]
    off = min(math.hypot(tip[0] - p[0], tip[1] - p[1]) for p in trunk)
    flickers = any(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 4
                   for p, q in zip(full[0], later[0]))
    return _ok("BOLT_STROKE", grew and branched and off > 8 and flickers and bolt_is_jagged(full[0]),
               strokes=len(full), branch_off=round(off, 1),
               limit="a bolt draws on, branches away from the trunk, and flickers")


def gate_card_faces():
    """Every card face paints something. An insert covers the frame."""
    from PIL import Image as _I
    faces = []
    for face in CARD_FACES:
        fr = _I.new("RGBA", (320, 480), (0, 0, 0, 0))
        ov = {"face": face, "text": "SOLD" if face == "sold" else "TITLE",
              "sub": "1803–1815", "scene": "field", "pos": [0.5, 0.4]}
        n = draw_card(fr, ov, None, 1.0, 0.0, 1.0)
        ink = int((np.asarray(fr.getchannel("A")) > 20).sum())
        faces.append((face, n, ink))
    ok = all(n and ink > 80 for _, n, ink in faces)
    return _ok("CARD_FACE", ok, faces=[(f, i) for f, _, i in faces],
               limit="insert, board, title, sold and compass each paint ink")


def gate_bleed_type():
    """bleed type is allowed to be wider than the frame."""
    import gv2
    spr = gv2.text_sprite("1261", 780, (255, 255, 255), "playfair_black", 0, None, 0.0)
    return _ok("BLEED_TYPE", spr.width > 1080, width=spr.width,
               limit="an oversized numeral at display size is wider than the frame")


_TEXT = {"label", "number", "display", "wordmark", "capital"}


def _hit(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    if ix <= 0 or iy <= 0:
        return 0.0
    small = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))
    return ix * iy / max(1.0, small)


def pass_occlusion(story, tl, log):
    """Slide screen-anchored type off other elements and off the caption band.

    Geo labels are left to the layout planner. A number or a title that was
    given a fixed `pos` is the one that used to sit on a portrait or a caption.
    """
    import gv2
    import comp
    cam_obj = gv2.build_camera(story, tl)
    band = (0, gv2.CAPTION_Y - 0.02 * gv2.H, gv2.W, gv2.H)
    cands = [(x, y) for y in (0.12, 0.16, 0.22, 0.30, 0.38, 0.46)
             for x in (0.50, 0.32, 0.68)]
    # An editorial header (a figure with its rule and kicker, top of frame) is
    # centred by design: it may step down out of the caption band or off a
    # label, but moving it sideways reads as a misregistration, not a fix.
    top_cands = [(0.50, y) for y in (0.12, 0.10, 0.08, 0.14, 0.16, 0.19, 0.22, 0.26, 0.30)]
    comp.ensure_plan(story, tl, cam_obj)
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        t = (tb["t0"] + tb["t1"]) / 2
        cam = cam_obj.at(t)
        items = comp.collect(story, tl, cam, t)
        comp.layout(items, cam, t)
        boxes = []
        for it in items:
            if not it.get("box") or it["box"][0] < -1e5:
                continue
            if it["ov"].get("kind") == "card" and it["ov"].get("face") == "insert":
                continue
            boxes.append(it)
        for it in list(boxes):
            ov = it["ov"]
            if ov.get("kind") not in _TEXT or ov.get("bleed") or not ov.get("pos"):
                continue
            others = [o["box"] for o in boxes if o is not it]

            def bad(box, others=others):
                return _hit(box, band) > 0.02 or any(_hit(box, o) > 0.08 for o in others)

            if not bad(it["box"]):
                continue
            w = it["box"][2] - it["box"][0]
            h = it["box"][3] - it["box"][1]
            header = (ov.get("kind") == "number" and ov.get("sub")
                      and float((ov.get("pos") or [0.5, 1.0])[1]) < 0.34)
            for x, y in (top_cands if header else cands):
                cx, cy = x * gv2.W, y * gv2.H
                nb = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
                if not bad(nb):
                    ov["pos"] = [x, y]
                    it["box"] = nb
                    log.append({"rule": "occlusion", "text": ov.get("text"), "pos": [x, y]})
                    break
    comp._PLAN_FOR = None


def qc_gates(story=None):
    gates = [gate_transfer_ease(), gate_count_ease(), gate_medallion_ring(),
             gate_compare_slide(), gate_ride_along(), gate_sea_berth(),
             gate_prop_persist(), gate_route_stations(),
             gate_bolt(), gate_card_faces(), gate_bleed_type()]
    if story is not None:
        gates.append(gate_stage_exit(story))
    return gates
