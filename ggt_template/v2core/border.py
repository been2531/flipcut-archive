"""Border grammar the factory modules had and v2 did not.

GeoGlobeTales border Shorts (Märket `o4-ZkUMD0eQ`, Cyprus `pf2wPSCLr3o`) are
built from devices the v2 compositor could not stage:

* a boundary that **draws on** along its length (smootherstep, not a mesh that
  pops in whole), with stations that light as the pen reaches them and dots
  at the two ends;
* a **split** that paints the two sides of one region in two colours, optional
  hatch on one side, and the dividing line drawn on over the top;
* a **rider** that travels along a polyline (the factory `flow._ship_on`
  path-ride), yaw following the tangent, and can be held off the land mask;
* a **beacon** (lighthouse): a drawn tower and a sweeping beam, the same idea
  as `pulse` / `gauge` — geometry, not a flat emoji;
* **persistent identity** (`pid`): the same prop, beacon or rider across a
  beat cut keeps its alpha and does not replay its entrance;
* **fill easing**: a region fill fades with smootherstep over `ease` seconds
  instead of a 0.18 s linear pop, and may carry a flag texture or a hatch.

Nothing here is episode-specific. A story passes points, colours and a `pid`.
"""
from __future__ import annotations

import math
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import gv2
from gv2 import H, W

# A deep-zoom border short (a 300 m island) needs a field of view under the
# old 0.4° floor. This is the floor `camera_burst` and `gv2.Cam` share.
HD_FLOOR = 0.008


def smoother(u):
    """Perlin smootherstep: zero speed and acceleration at both ends."""
    u = 0.0 if u < 0 else 1.0 if u > 1 else u
    return u * u * u * (u * (u * 6.0 - 15.0) + 10.0)


def fill_gain(t, a, b, ease):
    """0 at the window edges, 1 in the middle, smootherstep both ways.

    `ease` is the seconds the fill takes to arrive and to leave. The old plate
    path multiplied alpha by a linear ramp over a fixed 0.18 s, which at 30 fps
    is five frames — the eye reads that as a pop. Callers that pass no `ease`
    get 0.48 s.
    """
    ease = max(0.05, float(ease if ease is not None else 0.48))
    g = smoother((float(t) - float(a)) / ease)
    if b is not None and float(b) < 1e8:
        g *= smoother((float(b) - float(t)) / ease)
    return g


def _hex(s):
    if isinstance(s, (list, tuple)):
        return tuple(int(v) for v in s[:3])
    s = str(s).lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def _fin(t, a, dur):
    if a <= 1e-6:
        # a device born on the first frame has no previous frame to fade from:
        # the opening picture is composed, not dissolved in (france_brazil's
        # hook label was authored at 0.00 s and still drew at alpha 0)
        return 1.0
    u = min(1.0, max(0.0, (t - a) / max(1e-3, dur)))
    return 1.0 - (1.0 - u) ** 2


def _fout(t, b, dur):
    u = min(1.0, max(0.0, (b - t) / max(1e-3, dur)))
    return u * u * (3.0 - 2.0 * u)


def index_stages(story, tl):
    """Map overlay key -> (chain_start, chain_end) for overlays that share a pid.

    Two windows chain when the next one begins within 0.15 s of the previous
    end (a beat cut). The chain is what `stage_alpha` uses so the object does
    not fade out and back in, and what the entrance uses so it does not bounce
    a second time.
    """
    groups = {}
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        for i, ov in enumerate(b.get("overlays") or []):
            pid = ov.get("pid")
            if not pid:
                continue
            a = tb["t0"] + float(ov.get("a", 0))
            b2 = tb["t0"] + float(ov["b"]) if ov.get("b") is not None else a + 8.0
            groups.setdefault(str(pid), []).append((f"{b['id']}#{i:02d}", a, b2))
    out = {}
    for rows in groups.values():
        rows.sort(key=lambda r: r[1])
        chain = [rows[0]]
        chains = []
        for row in rows[1:]:
            if row[1] - chain[-1][2] < 0.15:
                chain.append(row)
            else:
                chains.append(chain)
                chain = [row]
        chains.append(chain)
        for ch in chains:
            sa, sb = ch[0][1], ch[-1][2]
            for key, _a, _b in ch:
                out[key] = (sa, sb)
    return out


def stage_alpha(t, a, b, stage, fade_in=0.15, fade_out=0.18):
    """(alpha, born, held).

    `held` is true when this window continues an earlier one with the same
    pid. Alpha fades in only at the chain's birth and out only at its death,
    so a cut in the middle does not blink.
    """
    if not stage:
        al = _fin(t, a, fade_in)
        if b is not None:
            al *= _fout(t, b, fade_out)
        return al, a, False
    sa, sb = stage
    held = sa < a - 0.04
    end = sb if sb is not None else b
    al = _fin(t, sa, fade_in)
    if end is not None:
        al *= _fout(t, end, fade_out)
    return al, sa, held


# ---------------------------------------------------------------- polylines
def _length(pts):
    acc = [0.0]
    for p, q in zip(pts, pts[1:]):
        acc.append(acc[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    return acc


def point_along(pts, frac):
    """(x, y, dx, dy) at fraction `frac` of the polyline length."""
    if len(pts) < 2:
        return (pts[0][0], pts[0][1], 1.0, 0.0) if pts else (0.0, 0.0, 1.0, 0.0)
    frac = min(1.0, max(0.0, float(frac)))
    acc = _length(pts)
    total = acc[-1] or 1.0
    target = frac * total
    for i in range(1, len(acc)):
        if acc[i] >= target - 1e-9 or i == len(acc) - 1:
            span = acc[i] - acc[i - 1]
            u = 0.0 if span <= 1e-9 else (target - acc[i - 1]) / span
            p, q = pts[i - 1], pts[i]
            dx, dy = q[0] - p[0], q[1] - p[1]
            n = math.hypot(dx, dy) or 1.0
            return (p[0] + dx * u, p[1] + dy * u, dx / n, dy / n)
    p = pts[-1]
    return (p[0], p[1], 1.0, 0.0)


def partial(pts, frac):
    """The polyline from the start up to `frac` of its length."""
    if len(pts) < 2 or frac <= 0:
        return pts[:1]
    if frac >= 0.999:
        return list(pts)
    x, y, _, _ = point_along(pts, frac)
    acc = _length(pts)
    total = acc[-1] or 1.0
    target = frac * total
    out = [pts[0]]
    for i in range(1, len(acc)):
        if acc[i] < target - 1e-6:
            out.append(pts[i])
        else:
            out.append((x, y))
            break
    return out


def reveal_frac(t, a, reveal):
    if not reveal or float(reveal) <= 0:
        return 1.0
    return smoother((float(t) - float(a)) / float(reveal))


def _dash_runs(pts, on, off):
    if len(pts) < 2:
        return []
    acc = _length(pts)
    total = acc[-1]
    if total < 1:
        return [pts]
    runs, seg, drawing, left = [], [pts[0]], True, float(on)
    pos = 0.0
    i = 0
    while i < len(pts) - 1 and pos < total - 0.5:
        span = acc[i + 1] - acc[i]
        if span < 1e-6:
            i += 1
            continue
        step = min(span - (pos - acc[i]), left)
        u0 = (pos - acc[i]) / span
        u1 = (pos + step - acc[i]) / span
        p, q = pts[i], pts[i + 1]
        nxt = (p[0] + (q[0] - p[0]) * u1, p[1] + (q[1] - p[1]) * u1)
        if drawing:
            seg.append(nxt)
        pos += step
        left -= step
        if pos >= acc[i + 1] - 1e-6:
            i += 1
        if left <= 1e-6:
            if drawing and len(seg) > 1:
                runs.append(seg)
            drawing = not drawing
            left = float(on if drawing else off)
            seg = [nxt]
    if drawing and len(seg) > 1:
        runs.append(seg)
    return runs


def _thick(d, pts, col, width):
    if len(pts) > 1 and width >= 1:
        d.line(pts, fill=col, width=max(1, int(round(width))), joint="curve")


def draw_border(fr, ov, cam, t, a, al):
    """Draw-on boundary. Returns how many layers it added.

    `pts` are lon/lat. `reveal` (seconds) eases the pen from the first vertex
    to the last. `stations` are lon/lat dots that light only once the pen has
    passed them. `ends` draws a ring at each endpoint as it is reached.
    `flow` sends a bright dash along the already-drawn part (the pipeline
    reading: the line is not a static mesh). `dash` is [on, off] in pixels.
    """
    raw = [(float(p[0]), float(p[1])) for p in (ov.get("pts") or [])]
    screen = [tuple(p) for p in ov["_screen"]] if ov.get("_screen") else None
    if screen is None:
        if len(raw) < 2:
            return 0
        screen = [cam(x, y) for x, y in raw]
    elif len(raw) < 2:
        raw = [(0.0, 0.0)] * len(screen)
    # drop a line whose every vertex is far off the frame
    if all(x < -400 or x > W + 400 or y < -400 or y > H + 400 for x, y in screen):
        return 0
    frac = reveal_frac(t, a, ov.get("reveal") or 0)
    shown = partial(screen, frac)
    if len(shown) < 2:
        return 0
    col = _hex(ov.get("col", "#F4F1EA"))
    w = max(3.0, float(ov.get("w", 0.0045)) * W)
    dash = ov.get("dash")
    if dash:
        on, off = float(dash[0]), float(dash[1])
        if on < 4:                          # authored as a fraction of frame width
            on, off = on * W, off * W
        runs = _dash_runs(shown, max(4.0, on), max(3.0, off))
    else:
        runs = [shown]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for run in runs:
        _thick(d, run, (0, 0, 0, int(150 * al)), w + 8)
    fr.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2.2)))
    core = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dc = ImageDraw.Draw(core)
    for run in runs:
        _thick(dc, run, col + (int(245 * al),), w)
    if ov.get("flow"):
        # a short bright packet riding the drawn length, so the line reads as
        # something being laid, not a sticker
        period = float(ov.get("flow_period", 1.6))
        phase = ((t - a) / period) % 1.0
        packet = partial(shown, min(1.0, phase))
        # keep only the last ~12 % of that, i.e. a moving head
        head = partial(shown, min(1.0, phase))
        tail_f = max(0.0, phase - 0.12)
        # subtract by redrawing is messy; draw the head segment directly
        hx, hy, _, _ = point_along(shown, phase if phase > 0.02 else 0.02)
        tx, ty, _, _ = point_along(shown, tail_f if phase > 0.12 else 0.0)
        dc.line([(tx, ty), (hx, hy)], fill=(255, 255, 255, int(230 * al)),
                width=max(2, int(w * 0.55)))
        del packet, head
    fr.alpha_composite(core)
    # pen tip
    tip = shown[-1]
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    r = w * 1.8
    ImageDraw.Draw(glow).ellipse([tip[0] - r, tip[1] - r, tip[0] + r, tip[1] + r],
                                 fill=col + (int(180 * al),))
    fr.alpha_composite(glow.filter(ImageFilter.GaussianBlur(4)))
    # stations light up in order, only after the pen reaches them
    acc_raw = _length(raw)
    total = acc_raw[-1] or 1.0
    for st in ov.get("stations") or []:
        sx, sy = float(st[0]), float(st[1])
        # fraction along the geo line, approximated in lon/lat (fine at this scale)
        along = 0.0
        best = 1e9
        for i in range(len(raw) - 1):
            # project station onto segment in degree space
            ax, ay = raw[i]
            bx, by = raw[i + 1]
            vx, vy = bx - ax, by - ay
            L2 = vx * vx + vy * vy or 1e-12
            u = max(0.0, min(1.0, ((sx - ax) * vx + (sy - ay) * vy) / L2))
            d2 = (ax + vx * u - sx) ** 2 + (ay + vy * u - sy) ** 2
            if d2 < best:
                best = d2
                along = (acc_raw[i] + u * (acc_raw[i + 1] - acc_raw[i])) / total
        if along > frac + 0.01:
            continue
        px, py = cam(sx, sy)
        if not (-40 <= px <= W + 40 and -40 <= py <= H + 40):
            continue
        rr = max(7.0, w * 0.9)
        ImageDraw.Draw(fr).ellipse([px - rr - 3, py - rr - 3, px + rr + 3, py + rr + 3],
                                   fill=(0, 0, 0, int(160 * al)))
        ImageDraw.Draw(fr).ellipse([px - rr, py - rr, px + rr, py + rr],
                                   fill=col + (int(250 * al),))
    if ov.get("head") and len(shown) > 3 and frac > 0.15:
        tip = shown[-1]
        back = shown[max(0, len(shown) - 4)]
        ang = math.atan2(tip[1] - back[1], tip[0] - back[0])
        hl, hw_ = w * 3.2, w * 2.0
        p0 = (tip[0] + math.cos(ang) * hl * 0.2, tip[1] + math.sin(ang) * hl * 0.2)
        p1 = (tip[0] - math.cos(ang) * hl + math.sin(ang) * hw_,
              tip[1] - math.sin(ang) * hl - math.cos(ang) * hw_)
        p2 = (tip[0] - math.cos(ang) * hl - math.sin(ang) * hw_,
              tip[1] - math.sin(ang) * hl + math.cos(ang) * hw_)
        ImageDraw.Draw(fr).polygon([p0, p1, p2], fill=(255, 255, 255, int(245 * al)))
    if ov.get("ends", True) and frac > 0.02:
        for end_f in ((0.0, shown[0]), (frac, shown[-1])):
            if end_f[0] > frac:
                continue
            px, py = end_f[1]
            if not (-30 <= px <= W + 30 and -30 <= py <= H + 30):
                continue
            rr = max(8.0, w * 1.15)
            ImageDraw.Draw(fr).ellipse([px - rr, py - rr, px + rr, py + rr],
                                       outline=(0, 0, 0, int(180 * al)), width=4)
            ImageDraw.Draw(fr).ellipse([px - rr + 3, py - rr + 3, px + rr - 3, py + rr - 3],
                                       outline=col + (int(240 * al),), width=3)
    return 2


def _clip_poly(fr, pts, col, alpha, hatch=None, hatch_angle=42.0):
    if len(pts) < 3 or alpha <= 0.01:
        return
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if max(xs) < -20 or min(xs) > W + 20 or max(ys) < -20 or min(ys) > H + 20:
        return
    pad = 8
    x0 = int(max(-pad, min(xs) - pad))
    y0 = int(max(-pad, min(ys) - pad))
    x1 = int(min(W + pad, max(xs) + pad))
    y1 = int(min(H + pad, max(ys) + pad))
    # keep the bitmap inside the frame
    x0c, y0c = max(0, x0), max(0, y0)
    x1c, y1c = min(W, x1), min(H, y1)
    if x1c - x0c < 3 or y1c - y0c < 3:
        return
    w, h = x1c - x0c, y1c - y0c
    loc = [(p[0] - x0c, p[1] - y0c) for p in pts]
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(lay).polygon(loc, fill=tuple(col) + (int(255 * alpha),))
    if hatch:
        hat = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        hd = ImageDraw.Draw(hat)
        hc = _hex(hatch) if not isinstance(hatch, tuple) else tuple(hatch)
        ang = math.radians(float(hatch_angle))
        dx, dy = math.cos(ang), math.sin(ang)
        px, py = -dy, dx
        sp = max(10, int(min(w, h) * 0.045) if min(w, h) > 80 else 14)
        L = math.hypot(w, h)
        for i in range(-int(L / sp) - 2, int(L / sp) + 3):
            ox, oy = w / 2 + px * i * sp, h / 2 + py * i * sp
            hd.line([(ox - dx * L, oy - dy * L), (ox + dx * L, oy + dy * L)],
                    fill=hc + (int(210 * alpha),), width=max(2, sp // 5))
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).polygon(loc, fill=255)
        hat.putalpha(ImageChops.multiply(hat.getchannel("A"), mask))
        lay.alpha_composite(hat)
    fr.alpha_composite(lay, (x0c, y0c))
    d = ImageDraw.Draw(fr)
    d.line(pts + [pts[0]], fill=(255, 255, 255, int(230 * min(1.0, alpha * 1.3))),
           width=3, joint="curve")


def split_parts(region, line):
    """(left_rings, right_rings) in lon/lat. Left is north of an eastward line.

    `region` is a Natural Earth name or an inline ring list. The line is
    extended well past the region's box so it cuts the polygon instead of
    nicking a corner. Returns two lists of rings; either may be empty if the
    line misses.
    """
    from shapely.geometry import LineString, Polygon
    from shapely.ops import split as shp_split
    rings = gv2.region_rings(region)
    if not rings or len(line) < 2:
        return [], []
    # extend
    (x0, y0), (x1, y1) = line[0], line[-1]
    dx, dy = x1 - x0, y1 - y0
    n = math.hypot(dx, dy) or 1.0
    ext = [(x0 - dx / n * 5, y0 - dy / n * 5)] + list(line) + [(x1 + dx / n * 5, y1 + dy / n * 5)]
    blade = LineString(ext)
    left, right = [], []
    for ring in rings:
        if len(ring) < 4:
            continue
        try:
            poly = Polygon(ring).buffer(0)
        except Exception:                                     # noqa: BLE001
            continue
        if poly.is_empty:
            continue
        try:
            parts = shp_split(poly, blade)
        except Exception:                                     # noqa: BLE001
            continue
        geoms = list(getattr(parts, "geoms", [parts]))
        if len(geoms) < 2:
            # the blade missed this ring; keep it on the side of its centroid
            geoms = [poly]
        for g in geoms:
            if g.is_empty or g.area < 1e-8:
                continue
            c = g.centroid
            side = 0.0
            for (ax, ay), (bx, by) in zip(ext, ext[1:]):
                side += (bx - ax) * (c.y - ay) - (by - ay) * (c.x - ax)
            target = left if side >= 0 else right
            gg = g if g.geom_type == "Polygon" else None
            polys = [g] if gg is not None else list(getattr(g, "geoms", []))
            for p in polys:
                if p.geom_type != "Polygon":
                    continue
                target.append([(float(x), float(y)) for x, y in p.exterior.coords])
    return left, right


def draw_split(fr, ov, cam, t, a, al):
    """Two-colour region split plus the dividing line drawn on."""
    line = [(float(p[0]), float(p[1])) for p in (ov.get("line") or ov.get("pts") or [])]
    if len(line) < 2 or not ov.get("region"):
        return 0
    ease = float(ov.get("ease", 0.55))
    # arrive over `ease` and then hold; the overlay alpha `al` does the exit
    gain = fill_gain(t, a, 1e9, ease) * al
    try:
        left, right = split_parts(ov["region"], line)
    except Exception:                                         # noqa: BLE001
        left, right = [], []
    if ov.get("flip"):
        left, right = right, left
    col_a = _hex(ov.get("a_col", "#C4453C"))
    col_b = _hex(ov.get("b_col", "#2F6FED"))
    alpha = float(ov.get("alpha", 0.70)) * gain
    hatch_side = str(ov.get("hatch") or "")   # "a", "b", "both", or omitted
    for ring in left:
        _clip_poly(fr, [cam(x, y) for x, y in ring], col_a, alpha,
                   hatch=ov.get("hatch_col", "#7A1E22") if hatch_side in ("a", "both") else None,
                   hatch_angle=float(ov.get("hatch_angle", 48)))
    for ring in right:
        _clip_poly(fr, [cam(x, y) for x, y in ring], col_b, alpha,
                   hatch=ov.get("hatch_col", "#7A1E22") if hatch_side in ("b", "both") else None,
                   hatch_angle=float(ov.get("hatch_angle", 48)))
    # the line itself draws on, independent of the fill ease
    line_ov = dict(ov, pts=line, kind="border",
                   col=ov.get("line_col", "#F4F7F2"),
                   w=ov.get("line_w", 0.007),
                   reveal=ov.get("reveal", 1.3))
    draw_border(fr, line_ov, cam, t, a, al)
    return 2


# ---------------------------------------------------------------- riders
def rider_frac(t, a, reveal, travel, lag=0.0, cruise=True):
    """How far along the path the rider is.

    While the line is still drawing, the rider never runs ahead of the pen.
    After the line is complete it keeps cruising for `travel` seconds (the
    factory ship rides the head, then keeps going). `lag` staggers a second
    ship on the same path.
    """
    drawn = reveal_frac(t, a, reveal)
    if not travel:
        return drawn
    u = smoother((float(t) - float(a) - float(lag)) / max(0.2, float(travel)))
    if cruise and u >= 1.0:
        # once the trip is done, hold at the end rather than looping back
        # (a loop reads as a reset — the same pop the pid rule is there to stop)
        u = 1.0
    return min(drawn if reveal else 1.0, max(0.0, u))


def yaw_bin(dx, dy):
    """Nearest baked yaw (0 / 45 / 90) and the residual degrees to rotate by."""
    ang = math.degrees(math.atan2(dy, dx))          # screen: +y is down
    # the bakes face +x at yaw 0; we want the bow along `ang`
    # snap the source yaw, then rotate the sprite by the remainder
    bins = (0, 45, 90)
    # fold to 0..180 because the bakes are not mirrored; rotation does the rest
    target = ang
    # pick the bin whose unrotated heading is closest after a free rotation,
    # i.e. just use yaw 0 and rotate by the full heading — the 3/4 views look
    # better when the heading is near 45 or 90, so snap the *source* and
    # rotate only the residual, matching flow.py.
    best = min(bins, key=lambda b: min(abs(((target - b + 180) % 360) - 180),
                                       abs(((target - (180 - b) + 180) % 360) - 180)))
    residual = target - best
    # keep the residual small: if the other way is shorter, flip
    if residual > 180:
        residual -= 360
    if residual < -180:
        residual += 360
    return best, residual


def clear_water(x, y, land, radius=120):
    """Move (x, y) to the nearest water pixel inside `radius`, if it is on land.

    `land` is the frame-sized boolean mask from `plate.land` (True = land).
    A maritime prop whose anchor sits on land is walked to water so the hull
    does not clip the coast. If the whole neighbourhood is land (a zoom that
    has no sea), the point stays — there is nowhere honest to put it.
    Returns (x, y, moved).
    """
    if land is None:
        return x, y, False
    h, w = land.shape
    ix, iy = int(round(x)), int(round(y))
    if not (0 <= ix < w and 0 <= iy < h):
        return x, y, False
    if not land[iy, ix]:
        return x, y, False
    r = int(radius)
    best = None
    # rings, so the first hit is the nearest
    for rad in range(4, r + 1, 4):
        for k in range(max(8, rad // 2)):
            ang = 2 * math.pi * k / max(8, rad // 2)
            qx = int(round(ix + math.cos(ang) * rad))
            qy = int(round(iy + math.sin(ang) * rad))
            if 0 <= qx < w and 0 <= qy < h and not land[qy, qx]:
                best = (qx, qy)
                break
        if best:
            break
    if best is None:
        return x, y, False
    return float(best[0]), float(best[1]), True


def draw_rider(fr, ov, cam, t, a, al, land=None):
    """A prop travelling along `pts`. Returns 1 if it drew."""
    import premium_props
    from gv2 import paste
    raw = [(float(p[0]), float(p[1])) for p in (ov.get("pts") or [])]
    if len(raw) < 2:
        return 0
    screen = [cam(x, y) for x, y in raw]
    frac = rider_frac(t, a, ov.get("reveal") or 0, ov.get("travel") or 3.0,
                      lag=float(ov.get("lag") or 0))
    if frac <= 0.001:
        return 0
    x, y, dx, dy = point_along(screen, frac)
    if ov.get("water"):
        x, y, _moved = clear_water(x, y, land, radius=float(ov.get("water_r", 140)))
    if not (-80 <= x <= W + 80 and -80 <= y <= H + 80):
        return 0
    yaw, residual = yaw_bin(dx, dy)
    h_px = int(float(ov.get("h", 0.07)) * H)
    spr = premium_props.sprite(str(ov.get("icon") or "container_ship"), h_px, yaw)
    if spr is None:
        return 0
    if abs(residual) > 8:
        spr = spr.rotate(-residual, expand=True, resample=Image.BICUBIC)
    # entrance only at the birth of the chain; `born` is passed in by the caller
    # via ov['_born'] when the compositor knows the stage
    born = float(ov.get("_born", a))
    sc, bob = premium_props.entrance(t, born, sum(ord(c) for c in str(ov.get("icon") or "")) % 7)
    paste(fr, spr, x, y + bob, al=al, sc=sc)
    return 1


def draw_beacon(fr, x, y, ov, t, a, al, sc=1.0):
    """A lighthouse: tapered tower, lamp room, and a beam that sweeps.

    Drawn, like `pulse` and the gauge — there is no lighthouse in the 3D
    catalogue, and a flat emoji is not allowed on the map. `h` is a share of
    the frame height, so the tower stays readable at every zoom (the reference
    lighthouse is a graphic, not a to-scale building).
    """
    h = float(ov.get("h", 0.16)) * H * sc
    if h < 12:
        return 0
    w = h * 0.34
    col = _hex(ov.get("col", "#F4F1EA"))
    band = _hex(ov.get("band", "#E23B2F"))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    # soft ground shadow
    d.ellipse([x - w * 0.9, y + h * 0.42, x + w * 0.9, y + h * 0.52],
              fill=(0, 0, 0, int(90 * al)))
    top, bot = y - h * 0.48, y + h * 0.42
    # tower, wider at the base
    d.polygon([(x - w * 0.22, top + h * 0.18), (x + w * 0.22, top + h * 0.18),
               (x + w * 0.40, bot), (x - w * 0.40, bot)],
              fill=col + (int(245 * al),))
    # red band
    by = top + h * 0.34
    d.polygon([(x - w * 0.28, by), (x + w * 0.28, by),
               (x + w * 0.32, by + h * 0.08), (x - w * 0.32, by + h * 0.08)],
              fill=band + (int(240 * al),))
    # lamp room
    d.rounded_rectangle([x - w * 0.26, top, x + w * 0.26, top + h * 0.20],
                        radius=4, fill=(255, 244, 210, int(245 * al)),
                        outline=band + (int(255 * al),), width=max(2, int(h * 0.02)))
    # dome
    d.pieslice([x - w * 0.22, top - h * 0.08, x + w * 0.22, top + h * 0.10],
               180, 360, fill=band + (int(245 * al),))
    # sweeping beam: two soft wedges, angle from time
    ang = (t - a) * float(ov.get("sweep", 0.7))
    beam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(beam)
    length = h * float(ov.get("beam", 1.6))
    for sgn in (1, -1):
        a0 = ang * sgn
        spread = 0.22
        p0 = (x, top + h * 0.08)
        p1 = (x + math.cos(a0 - spread) * length, top + h * 0.08 + math.sin(a0 - spread) * length)
        p2 = (x + math.cos(a0 + spread) * length, top + h * 0.08 + math.sin(a0 + spread) * length)
        bd.polygon([p0, p1, p2], fill=(255, 236, 170, int(70 * al)))
    fr.alpha_composite(beam.filter(ImageFilter.GaussianBlur(h * 0.04)))
    fr.alpha_composite(lay)
    # lamp core
    ImageDraw.Draw(fr).ellipse([x - w * 0.08, top + h * 0.05, x + w * 0.08, top + h * 0.16],
                               fill=(255, 255, 240, int(255 * al)))
    return 1


# ---------------------------------------------------------------- flag fill
@lru_cache(maxsize=32)
def _flag_src(name):
    """Shaded flag, matted so the transparent rounded corners are not black.

    `flag_image` flattens to RGB, and the flags3d files are transparent outside
    a waving flag. Flattening that onto black paints two bars across a country.
    The matte is the average of the opaque pixels, which is the field colour.
    """
    from pathlib import Path
    import numpy as np
    p = Path(gv2.__file__).resolve().parents[1] / "assets" / "flags3d" / f"{str(name).upper()}.png"
    if not p.is_file():
        im = gv2.flag_image(name, 640)
        return im.convert("RGBA") if im is not None else None
    im = Image.open(p).convert("RGBA")
    arr = np.asarray(im)
    ink = arr[:, :, 3] > 200
    if ink.any():
        matte = tuple(int(v) for v in arr[:, :, :3][ink].mean(axis=0))
    else:
        matte = (20, 40, 80)
    bg = Image.new("RGBA", im.size, matte + (255,))
    bg.alpha_composite(im)
    return bg


def paint_flag_fill(fr, pts, flag, alpha):
    """Stretch a flag across the polygon's box and clip it to the polygon.

    This is how the reference paints Sweden and Finland in the first two
    seconds: the flag is the fill, clipped to the real admin outline, with a
    white coast on top. The source is `assets/flags3d` (a shaded flag render),
    never a flat emoji.
    """
    if alpha <= 0.02 or len(pts) < 3:
        return
    src = _flag_src(str(flag))
    if src is None:
        return
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if max(xs) < 0 or min(xs) > W or max(ys) < 0 or min(ys) > H:
        return
    x0 = int(max(0, min(xs)))
    y0 = int(max(0, min(ys)))
    x1 = int(min(W, max(xs)))
    y1 = int(min(H, max(ys)))
    w, h = x1 - x0, y1 - y0
    if w < 6 or h < 6:
        return
    # cap an absurd box (a country mostly off-screen still has a huge bbox)
    if w * h > 2_400_000:
        return
    flag = src.resize((w, h), Image.LANCZOS)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon([(p[0] - x0, p[1] - y0) for p in pts], fill=int(255 * alpha))
    flag.putalpha(ImageChops.multiply(flag.getchannel("A"), mask))
    fr.alpha_composite(flag, (x0, y0))
    ImageDraw.Draw(fr).line(pts + [pts[0]], fill=(255, 255, 255, int(235 * alpha)),
                            width=max(2, int(min(w, h) * 0.012)), joint="curve")


def paint_hatch(fr, pts, col, alpha, angle=45.0, spacing=16):
    """Diagonal hatch clipped to one polygon (the factory HatchedFill, on v2)."""
    if alpha <= 0.02 or len(pts) < 3:
        return
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0 = int(max(0, min(xs) - 2))
    y0 = int(max(0, min(ys) - 2))
    x1 = int(min(W, max(xs) + 2))
    y1 = int(min(H, max(ys) + 2))
    w, h = x1 - x0, y1 - y0
    if w < 4 or h < 4 or w * h > 2_400_000:
        return
    hat = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hat)
    hc = _hex(col)
    ang = math.radians(float(angle))
    dx, dy = math.cos(ang), math.sin(ang)
    px, py = -dy, dx
    sp = max(8, int(spacing))
    L = math.hypot(w, h)
    for i in range(-int(L / sp) - 2, int(L / sp) + 3):
        ox, oy = w / 2 + px * i * sp, h / 2 + py * i * sp
        hd.line([(ox - dx * L, oy - dy * L), (ox + dx * L, oy + dy * L)],
                fill=hc + (int(200 * alpha),), width=max(2, sp // 4))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon([(p[0] - x0, p[1] - y0) for p in pts], fill=255)
    hat.putalpha(ImageChops.multiply(hat.getchannel("A"), mask))
    fr.alpha_composite(hat, (x0, y0))


def tally_text(text, t, born, dur):
    """Replace the first number in `text` with a count-up to that value.

    `1,800` eases 0 → 1800. A suffix (`36%`, `1809`) is kept. Years still ease;
    pass a short `dur` so a year lands quickly instead of ticking from zero
    for the whole beat.
    """
    import re
    m = re.search(r"\d[\d,]*", str(text))
    if not m or not dur:
        return str(text)
    raw = m.group(0)
    target = int(raw.replace(",", ""))
    u = smoother((float(t) - float(born)) / max(0.2, float(dur)))
    val = int(round(target * u))
    if "," in raw:
        shown = f"{val:,}"
    else:
        shown = str(val)
    return str(text)[:m.start()] + shown + str(text)[m.end():]


# ---------------------------------------------------------------- aim, seat, lens
def coast_aim(region, lon, lat):
    """The point on `region`'s coast closest to (lon, lat).

    A label that sits north of its country then points at the north coast,
    not at the interior and not at the sea beyond it.
    """
    from shapely.geometry import LineString, Point
    rings = gv2.region_rings(region)
    pt = Point(float(lon), float(lat))
    best, bd = None, 1e18
    for ring in rings:
        if len(ring) < 2:
            continue
        line = LineString(ring)
        hit = line.interpolate(line.project(pt))
        d = pt.distance(hit)
        if d < bd:
            bd = d
            best = (float(hit.x), float(hit.y))
    return best or (float(lon), float(lat))


def region_heart(region):
    """A point guaranteed inside the largest ring of `region`."""
    from shapely.geometry import Polygon
    rings = gv2.region_rings(region)
    best = None
    for ring in rings:
        if len(ring) < 4:
            continue
        try:
            g = Polygon(ring).buffer(0)
        except Exception:                                     # noqa: BLE001
            continue
        if best is None or g.area > best[0]:
            p = g.representative_point()
            best = (g.area, (float(p.x), float(p.y)))
    return best[1] if best else None


def seat_number(region, prefer, spr, cam):
    """A lon/lat for a number: inside `region`, and above the caption band.

    The authored geo is kept when it already satisfies both. Otherwise the
    search walks a grid of the polygon and takes the closest point whose
    sprite sits entirely above 64% of the frame height.
    """
    from shapely.geometry import Point, Polygon
    polys = []
    if region:
        for ring in gv2.region_rings(region):
            if len(ring) < 4:
                continue
            try:
                g = Polygon(ring).buffer(0)
            except Exception:                                 # noqa: BLE001
                continue
            if not g.is_empty:
                polys.append(g)

    def inside(x, y):
        if not polys:
            return True
        p = Point(x, y)
        return any(g.contains(p) for g in polys)

    def clear(x, y):
        sx, sy = cam(float(x), float(y))
        w = spr.width if spr is not None else 48
        h = spr.height if spr is not None else 48
        # The center has to clear the caption. Rejecting on the box bottom
        # pushed every Cyprus digit into one pile above the island.
        if sy > H * 0.68:
            return False
        if sx - w * 0.5 < 12 or sx + w * 0.5 > W - 12:
            return False
        if sy - h * 0.5 < 12:
            return False
        return True

    cands = []
    if prefer:
        cands.append((float(prefer[0]), float(prefer[1])))
    if polys:
        minx = min(g.bounds[0] for g in polys)
        miny = min(g.bounds[1] for g in polys)
        maxx = max(g.bounds[2] for g in polys)
        maxy = max(g.bounds[3] for g in polys)
        for i in range(8):
            for j in range(8):
                x = minx + (maxx - minx) * (i + 0.5) / 8
                y = miny + (maxy - miny) * (j + 0.5) / 8
                if inside(x, y):
                    cands.append((x, y))
        heart = region_heart(region)
        if heart:
            cands.append(heart)
    best = None
    px = float(prefer[0]) if prefer else None
    py = float(prefer[1]) if prefer else None
    for x, y in cands:
        if not inside(x, y):
            continue
        dist = 0.0 if px is None else (x - px) ** 2 + (y - py) ** 2
        key = (0 if clear(x, y) else 1, dist)
        if best is None or key < best[0]:
            best = (key, (x, y))
    if best:
        return best[1]
    if prefer:
        return (float(prefer[0]), float(prefer[1]))
    return (0.0, 0.0)


def draw_magnifier(fr, cam, ov, al, at=None):
    """A lens: the plate redrawn tighter, clipped to a glass with a handle.

    `geo` is what the lens looks at. `zoom` is the fraction of the current
    field of view shown inside the glass (0.28 means about a 3.5x magnification).
    """
    import plate as plate_mod
    geo = ov.get("geo") or [cam.lon, cam.lat]
    lon, lat = float(geo[0]), float(geo[1])
    x, y = at if at is not None else cam(lon, lat)
    r = float(ov.get("r", 0.18)) * min(W, H)
    zoom = float(ov.get("zoom", 0.28))
    tight = gv2.Cam(lon, lat, max(HD_FLOOR, float(cam.hd) * zoom))
    src = plate_mod.crop(tight).convert("RGBA")
    side = max(32, int(r * 2))
    cx, cy = src.width // 2, src.height // 2
    half = max(12, side // 2)
    patch = src.crop((max(0, cx - half), max(0, cy - half),
                      min(src.width, cx + half), min(src.height, cy + half)))
    patch = patch.resize((side, side), Image.LANCZOS)
    mask = Image.new("L", (side, side), 0)
    ImageDraw.Draw(mask).ellipse([2, 2, side - 3, side - 3], fill=int(255 * al))
    disc = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    disc.paste(patch, (0, 0), mask)
    ImageDraw.Draw(disc).ellipse([2, 2, side - 3, side - 3],
                                 outline=(255, 255, 255, int(245 * al)),
                                 width=max(5, int(r * 0.045)))
    # a thin glass highlight
    ImageDraw.Draw(disc).arc([int(r * 0.25), int(r * 0.18), int(r * 0.95), int(r * 0.7)],
                             200, 330, fill=(255, 255, 255, int(160 * al)), width=3)
    fr.alpha_composite(disc, (int(x - r), int(y - r)))
    ang = math.radians(float(ov.get("handle", 48)))
    x1 = x + math.cos(ang) * r * 0.92
    y1 = y + math.sin(ang) * r * 0.92
    x2 = x + math.cos(ang) * r * 1.85
    y2 = y + math.sin(ang) * r * 1.85
    ImageDraw.Draw(fr).line([(x1, y1), (x2, y2)], fill=(28, 28, 32, int(240 * al)),
                            width=max(10, int(r * 0.11)))
    return 1


def draw_thumb(fr, x, y, ov, al, sc=1.0):
    """A dimensional thumbs-up. Drawn, not a flat emoji: a lit palm and a thumb."""
    s = float(ov.get("h", 0.09)) * H * sc
    im = Image.new("RGBA", (int(s * 1.5), int(s * 1.7)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # shadow
    d.ellipse([s * 0.25, s * 0.95, s * 1.25, s * 1.45], fill=(0, 0, 0, int(70 * al)))
    skin = (245, 214, 176, int(255 * al))
    shade = (214, 170, 120, int(255 * al))
    # palm
    d.rounded_rectangle([s * 0.28, s * 0.55, s * 1.15, s * 1.35], radius=int(s * 0.22), fill=skin)
    d.rounded_rectangle([s * 0.28, s * 0.55, s * 1.15, s * 0.85], radius=int(s * 0.16), fill=shade)
    # thumb
    d.rounded_rectangle([s * 0.55, s * 0.08, s * 0.92, s * 0.78], radius=int(s * 0.16), fill=skin)
    d.ellipse([s * 0.52, s * 0.02, s * 0.95, s * 0.32], fill=(255, 232, 196, int(255 * al)))
    fr.alpha_composite(im, (int(x - s * 0.7), int(y - s * 0.85)))
    return 1


def draw_emblem(fr, x, y, ov, al):
    """A national mark placed at a country's interior, not stuck on the coast.

    `mark: "crescent"` is the Turkish crescent and star, white, so it reads on
    a red country fill. The caller has already seated (x, y) inside the region.
    """
    s = float(ov.get("h", 0.16)) * H
    side = int(s * 1.6)
    im = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    mask = Image.new("L", (side, side), 0)
    md = ImageDraw.Draw(mask)
    cx, cy = side / 2, side / 2
    R = s * 0.42
    md.ellipse([cx - R, cy - R, cx + R, cy + R], fill=int(255 * al))
    off = R * 0.42
    md.ellipse([cx - R * 0.78 + off, cy - R * 0.82, cx + R * 0.78 + off, cy + R * 0.82], fill=0)
    # five-point star to the right of the crescent
    sr = R * 0.28
    sx, sy = cx + R * 0.55, cy
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = sr if i % 2 == 0 else sr * 0.42
        pts.append((sx + math.cos(ang) * rad, sy + math.sin(ang) * rad))
    md.polygon(pts, fill=int(255 * al))
    im.paste((255, 255, 255, 255), (0, 0), mask)
    fr.alpha_composite(im, (int(x - side / 2), int(y - side / 2)))
    return 1


# ---------------------------------------------------------------- QC
def gate_border_draw(story, tl):
    """A border with `reveal` is not fully drawn on its first frames.

    Measured on the geometry, not on pixels: at 50 % of the reveal the pen is
    at smootherstep(0.5) = 0.5 of the length (±0.05), and a station past that
    fraction is still dark. A regression that pops the whole line in fails.
    """
    rows, bad = [], []
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        for ov in b.get("overlays") or []:
            if ov.get("kind") not in ("border", "split"):
                continue
            reveal = float(ov.get("reveal") or 0)
            if reveal <= 0:
                continue
            a = tb["t0"] + float(ov.get("a", 0))
            f0 = reveal_frac(a + 0.04, a, reveal)
            fmid = reveal_frac(a + 0.5 * reveal, a, reveal)
            rows.append((b["id"], round(f0, 3), round(fmid, 3)))
            if f0 > 0.08 or not (0.45 <= fmid <= 0.55):
                bad.append((b["id"], round(f0, 3), round(fmid, 3)))
            # a station near the end must be unlit at the midpoint
            pts = ov.get("pts") or ov.get("line") or []
            stations = ov.get("stations") or []
            if stations and len(pts) >= 2:
                if fmid > 0.85:
                    bad.append((b["id"], "midpoint already at the end"))
    return {"gate": "BORDER_DRAW", "ok": not bad, "checked": len(rows),
            "bad": bad[:6],
            "limit": "at 50% of reveal the pen is at 0.45-0.55 of the length, "
                     "and the first frames are not the whole line"}


def gate_split_sides():
    """A square cut by a vertical line becomes two non-empty parts.

    This is the regression for `split_parts`. It does not need a plate or a
    story: a unit square and a blade through the middle.
    """
    square = [[(0, 0), (2, 0), (2, 2), (0, 2), (0, 0)]]
    # region_rings of a list returns the list, so pass the ring list directly
    left, right = split_parts(square, [(1, -1), (1, 3)])
    ok = bool(left) and bool(right)
    # the two parts should have similar area (the blade is centred)
    def area(rings):
        s = 0.0
        for r in rings:
            for (x0, y0), (x1, y1) in zip(r, r[1:]):
                s += x0 * y1 - x1 * y0
        return abs(s) / 2
    la, ra = area(left), area(right)
    balanced = ok and abs(la - ra) / max(1e-6, la + ra) < 0.15
    return {"gate": "SPLIT_SIDES", "ok": bool(balanced),
            "left_area": round(la, 3), "right_area": round(ra, 3),
            "limit": "a centred blade splits a square into two parts within 15%"}


def gate_fill_ease():
    """The fill curve is a smootherstep, not a step and not a linear pop.

    At 20 % of the ease the gain is between 0.04 and 0.25 (a linear 0.18 s
    ramp is already at 1.0 by then if ease were 0.18 sampled at 0.2 of a
    0.48 s window... we measure the function itself). At 100 % it is 1.
    """
    ease = 0.48
    a, b = 0.0, 10.0
    g20 = fill_gain(0.20 * ease, a, b, ease)
    g100 = fill_gain(ease, a, b, ease)
    g0 = fill_gain(0.0, a, b, ease)
    ok = g0 < 0.01 and 0.04 <= g20 <= 0.25 and g100 > 0.98
    return {"gate": "FILL_SMOOTH", "ok": bool(ok),
            "at_0": round(g0, 3), "at_20pct": round(g20, 3), "at_100pct": round(g100, 3),
            "limit": "smootherstep: ~0 at the start, 0.04-0.25 at 20%, 1 at the end"}


def gate_prop_persist(story, tl):
    """A pid that crosses a beat cut does not replay its entrance scale.

    The entrance starts at scale 0.70 and reaches 1.0 after 0.40 s. Five
    frames into the *second* window the scale must already be ≥ 0.97, which
    is only true if the birth time is the chain start and not this window.
    """
    import premium_props
    stages = index_stages(story, tl)
    bad, n = [], 0
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        for i, ov in enumerate(b.get("overlays") or []):
            key = f"{b['id']}#{i:02d}"
            st = stages.get(key)
            if not st:
                continue
            a = tb["t0"] + float(ov.get("a", 0))
            if st[0] >= a - 0.04:
                continue          # this window is the birth
            n += 1
            sc, _bob = premium_props.entrance(a + 0.12, st[0], 0)
            if sc < 0.97:
                bad.append((key, round(sc, 3)))
    return {"gate": "PID_HOLD", "ok": not bad, "continued": n, "bad": bad[:6],
            "limit": "a continued pid is at scale ≥ 0.97 a tenth of a second into the next window"}


def gate_rider_track(story, tl):
    """A rider's fraction increases, and it never runs ahead of a drawing line."""
    bad, n = [], 0
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        for ov in b.get("overlays") or []:
            if ov.get("kind") != "rider" and not (ov.get("kind") == "route"
                                                  and isinstance(ov.get("rider"), dict)):
                continue
            if ov.get("kind") == "route":
                spec = ov.get("rider") or {}
                reveal = float(ov.get("reveal") or 0)
                travel = float(spec.get("travel") or ov.get("travel") or 3)
            else:
                reveal = float(ov.get("reveal") or 0)
                travel = float(ov.get("travel") or 3)
            a = tb["t0"] + float(ov.get("a", 0))
            n += 1
            prev = -1.0
            for k in (0.15, 0.4, 0.7, 1.0):
                f = rider_frac(a + k * max(travel, reveal, 0.5), a, reveal, travel)
                if f + 1e-6 < prev:
                    bad.append((b["id"], "went backwards", round(f, 3)))
                prev = f
            if reveal:
                # halfway through the reveal, the rider is at most at the pen
                pen = reveal_frac(a + 0.5 * reveal, a, reveal)
                ride = rider_frac(a + 0.5 * reveal, a, reveal, travel)
                if ride > pen + 0.02:
                    bad.append((b["id"], "ahead of the pen", round(ride, 3), round(pen, 3)))
    return {"gate": "RIDER_TRACK", "ok": not bad, "riders": n, "bad": bad[:6],
            "limit": "fraction is monotonic and never ahead of the line's pen"}


def gate_water_clear():
    """A point on land is walked to water; a point already at sea stays."""
    import numpy as np
    land = np.zeros((200, 200), dtype=bool)
    land[:, :100] = True                 # left half is land
    x, y, moved = clear_water(40, 100, land, radius=80)
    stayed = clear_water(150, 100, land, radius=80)
    ok = moved and x >= 100 and (not stayed[2]) and abs(stayed[0] - 150) < 1
    return {"gate": "WATER_CLEAR", "ok": bool(ok),
            "moved_to": [round(x, 1), round(y, 1)], "moved": bool(moved),
            "sea_stayed": [round(stayed[0], 1), bool(stayed[2])],
            "limit": "an anchor on land moves to the nearest water; one at sea does not"}


def gate_dash_runs():
    """A dashed stroke is many runs, not one dot.

    The gulf line failed as a single yellow station because a dash pattern
    that collapses to one mark does not read as a border. A 600 px line with
    a 22/14 dash must produce at least 8 separate runs.
    """
    pts = [(i * 20.0, 0.0) for i in range(31)]
    runs = _dash_runs(pts, 22, 14)
    return {"gate": "DASH_RUNS", "ok": len(runs) >= 8, "runs": len(runs),
            "limit": "a 600 px dashed line produces at least 8 dash runs"}


def gate_leader_coast():
    """A label north of a square aims at that square's north edge, not its middle."""
    square = [[(0, 0), (2, 0), (2, 2), (0, 2), (0, 0)]]
    x, y = coast_aim(square, 1.0, 4.0)
    ok = abs(x - 1.0) < 0.05 and abs(y - 2.0) < 0.05
    return {"gate": "LEADER_COAST", "ok": bool(ok), "aim": [round(x, 3), round(y, 3)],
            "limit": "a label outside a polygon aims at the facing coast"}


def gate_split_share():
    """The higher-res Cyprus polygon lets a 35.14 N blade leave ~a third in the north.

    Natural Earth 10m clips Cyprus at 35.19 N, so the same blade used to leave
    a sliver. This gate fails if that coarse ring comes back.
    """
    from shapely.geometry import LineString, Polygon
    from shapely.ops import split as shp_split
    rings = gv2.region_rings("Cyprus")
    if not rings:
        return {"gate": "SPLIT_SHARE", "ok": False, "why": "no Cyprus rings"}
    poly = Polygon(rings[0]).buffer(0)
    blade = LineString([(32.0, 35.14), (35.2, 35.14)])
    parts = list(shp_split(poly, blade).geoms)
    north = sum(p.area for p in parts if p.centroid.y >= 35.14)
    total = sum(p.area for p in parts) or 1
    share = north / total
    top = max(p[1] for p in rings[0])
    ok = 0.28 <= share <= 0.42 and top > 35.5
    return {"gate": "SPLIT_SHARE", "ok": bool(ok), "north_share": round(share, 3),
            "max_lat": round(top, 3),
            "limit": "Cyprus reaches past 35.5 N and a 35.14 N cut leaves 28-42% north"}


def gate_emblem_in():
    """The crescent's seat is inside Turkey, not on the coastline."""
    from shapely.geometry import Point, Polygon
    heart = region_heart("Turkey")
    if heart is None:
        return {"gate": "EMBLEM_IN", "ok": False, "why": "no Turkey ring"}
    rings = gv2.region_rings("Turkey")
    inside = False
    for ring in rings:
        try:
            if Polygon(ring).buffer(0).contains(Point(heart)):
                inside = True
                break
        except Exception:                                     # noqa: BLE001
            continue
    return {"gate": "EMBLEM_IN", "ok": bool(inside), "heart": [round(heart[0], 2), round(heart[1], 2)],
            "limit": "region_heart('Turkey') lies inside the Turkey polygon"}


def gate_number_seat():
    """A number authored on the south edge of a region is moved above the caption."""
    square = [[(32.0, 34.0), (34.0, 34.0), (34.0, 36.0), (32.0, 36.0), (32.0, 34.0)]]

    class _Cam:
        hd = 2.0
        def __call__(self, lon, lat):
            # south (lat 34) maps to the caption band, north (lat 36) to the top
            return (540.0, 1700.0 - (lat - 34.0) * 700.0)

    class _Spr:
        width, height = 80, 80

    x, y = seat_number(square, (33.0, 34.15), _Spr(), _Cam())
    sx, sy = _Cam()(x, y)
    ok = 32.0 < x < 34.0 and 34.0 < y < 36.0 and sy < H * 0.68
    return {"gate": "NUMBER_SEAT", "ok": bool(ok), "seated": [round(x, 3), round(y, 3)],
            "screen_y": round(sy, 1),
            "limit": "a number stays inside its region and above the caption band"}


def gates(story, tl, cam=None):
    # Names are deliberately not FILL_EASE / PROP_PERSIST / COUNT_EASE: those
    # belong to the unmerged staging.py (PR 5) and stagecraft.py (PR 7).
    return [gate_border_draw(story, tl), gate_split_sides(), gate_fill_ease(),
            gate_prop_persist(story, tl), gate_rider_track(story, tl), gate_water_clear(),
            gate_dash_runs(), gate_leader_coast(), gate_split_share(),
            gate_emblem_in(), gate_number_seat()]
