"""Staged map devices: draw-on routes, riders, eased fills and numbers.

Factory behaviours that v2 used to flatten into one mesh or one pop:

* `modules/flow.py` `_ship_on` — a vessel rides the drawn head, then cruises
  the finished path. `route.rider` is that, for any 3D prop (airliner, warship).
* `modules/network.py` travellers — same motion, one icon per route.
* `modules/flow.py` `_seq_lightup` and the caliper — stations and the two ends
  light as the head reaches them, not all at once.
* A pipeline is a cased stroke (`style: "pipe"`) with marching chevrons
  (`flow: true`), not a single prop mesh.

Story fields (all optional, on an existing overlay):

    route.rider        icon name from assets/props3d (airliner, warship, ...)
    route.rider_h      height, share of frame H (default 0.09)
    route.ride         "head" stays on the draw tip; "cruise" (default) rides
                       the tip while the line draws, then loops the path
    route.ride_speed   loops per second after the line is drawn (default 0.07)
    route.sea          keep the rider on water (maritime clip)
    route.flow         marching chevrons on the drawn portion
    route.style        "pipe" — dark casing, light core, stations read as joints
    route.stations     [{lon, lat, label?}] light up when the head passes
    route.endpoints    discs at the first vertex once drawing starts and at the
                       last vertex when the line arrives
    route.reveal       seconds to draw the line (eased). 0 = already drawn
    route.persist      id shared with a later copy of the same device. The
                       later copy keeps the first one's clock: no redraw, no
                       second pop (see `pass_persist`)
    prop.sea           nudge a geo prop off land before it is pasted
    prop.persist       same clock as above
    prop.enter         "hold" skips the entrance bounce (set by pass_persist)
    number.count       ease the digits from 0 up to the authored value
    number.count_dur   seconds (default 0.7)
    fill.ease          seconds for the fill to reach its alpha (default 0.62,
                       ease-out). A fill no longer steps on in one frame.

`born` is an absolute time (seconds on the master timeline) written by
`pass_persist`. Drawing and QC both read it, so a carried device and the gate
agree.
"""
from __future__ import annotations

import math
import re

W = H = None  # filled on first use from gv2, so this module imports cheaply


def _wh():
    global W, H
    if W is None:
        import gv2
        W, H = gv2.W, gv2.H
    return W, H


def ease_out(u):
    u = min(1.0, max(0.0, u))
    return 1.0 - (1.0 - u) ** 3


def fill_alpha(f, t, base):
    """Alpha at time t for a region fill. Eases in and out.

    `ease` is the in-duration (default 0.62 s). Very short fills scale the
    ramp so they still reach the authored alpha before they leave.
    """
    a0 = float(f.get("a", 0))
    b0 = float(f.get("b", 1e9))
    dur = float(f.get("ease", 0.62))
    window = max(0.05, b0 - a0)
    dur = min(dur, window * 0.45)
    alpha = float(base)
    if t - a0 < dur:
        alpha *= ease_out((t - a0) / max(1e-3, dur))
    out = min(0.22, dur * 0.4)
    if b0 - t < out:
        alpha *= max(0.0, (b0 - t) / max(1e-3, out))
    return alpha


def envelope(ov, t, a, b, fade_in_fn, fade_out_fn):
    """Opacity for one overlay.

    A device that is carrying a previous beat (`enter: hold`, or `born` well
    before this window) is already on screen. Fading it again is the re-pop
    the reference does not do.
    """
    born = ov.get("born")
    carried = ov.get("enter") == "hold" or (
        born is not None and a - float(born) > 0.25 and t - float(born) > 0.4)
    if carried:
        al = 1.0
    else:
        origin = float(born) if born is not None else a
        al = fade_in_fn(t, origin, float(ov.get("fade_in", 0.15)))
    if b is not None:
        al *= fade_out_fn(t, b, 0.18)
    return al


def prop_scale(ov, t, a):
    """(scale, bob px). Held props stay at 1; a new prop still bounces in."""
    import premium_props
    born = float(ov["born"]) if ov.get("born") is not None else a
    phase = sum(map(ord, str(ov.get("icon") or ""))) % 7
    if ov.get("enter") == "hold" or t - born > 0.45:
        bob = math.sin(max(0.0, t - born) * 2.0 + phase) * 1.6
        return 1.0, bob
    return premium_props.entrance(t, born, phase)


_NUM = re.compile(r"^(\D*?)(\d[\d,]*)(.*)$")


def counted_text(ov, t, a):
    """The string a `count` number shows at t. Full text once the ramp ends."""
    text = str(ov.get("text") or "")
    if not ov.get("count"):
        return text
    m = _NUM.match(text.strip())
    if not m:
        return text
    dur = float(ov.get("count_dur", 0.7))
    born = float(ov["born"]) if ov.get("born") is not None else a
    u = ease_out((t - born) / max(0.05, dur))
    n = int(m.group(2).replace(",", ""))
    shown = int(round(n * u))
    body = f"{shown:,}" if "," in m.group(2) else str(shown)
    return f"{m.group(1)}{body}{m.group(3)}"


def progress(ov, t, a):
    """0..1 of the line that has been drawn, ease-out. `born` continues a
    carried route instead of starting the draw again."""
    reveal = float(ov.get("reveal") or 0.0)
    if reveal <= 0:
        return 1.0
    origin = float(ov["born"]) if ov.get("born") is not None else a
    return ease_out((t - origin) / reveal)


def _path_len(pts):
    lens = []
    total = 0.0
    for p, q in zip(pts, pts[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        lens.append(L)
        total += L
    return lens, total


def point_along(pts, frac):
    """(x, y, dx, dy) at fraction 0..1 along a polyline."""
    if len(pts) < 2:
        x, y = pts[0] if pts else (0.0, 0.0)
        return x, y, 1.0, 0.0
    frac = min(1.0, max(0.0, frac))
    lens, total = _path_len(pts)
    if total < 1e-6:
        return pts[0][0], pts[0][1], 1.0, 0.0
    target = frac * total
    acc = 0.0
    for (p, q), L in zip(zip(pts, pts[1:]), lens):
        if acc + L >= target and L > 0:
            u = (target - acc) / L
            return (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u,
                    q[0] - p[0], q[1] - p[1])
        acc += L
    return pts[-1][0], pts[-1][1], pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1]


def ride_frac(ov, t, a):
    """Where the rider sits, 0..1 along the full path."""
    u = progress(ov, t, a)
    if str(ov.get("ride") or "cruise") == "head" or u < 0.995:
        return max(0.02, u)
    origin = float(ov["born"]) if ov.get("born") is not None else a
    speed = float(ov.get("ride_speed", 0.07))
    # start the cruise at the tip, so the handoff does not jump to the start
    return (1.0 + (t - origin) * speed) % 1.0


# ---------------------------------------------------------------- land mask
_MASK = None


def _mask():
    global _MASK
    if _MASK is None:
        import plate
        p = plate.world()
        _MASK = (plate._mask(p), p)
    return _MASK


def is_land(lon, lat):
    """True when this lon/lat falls on the world plate's land mask."""
    import plate
    im, p = _mask()
    x = (float(lon) + 180.0) / 360.0 * p["wp"] - p["ox"]
    y = plate._f(float(lat)) * p["wp"] - p["oy"]
    if p.get("wrap"):
        x = x % p["w"]
    if not (0 <= x < im.width and 0 <= y < im.height):
        return False
    return im.getpixel((int(x), int(y))) > 110


def _near_land(lon, lat, rad):
    for k in range(8):
        ang = k / 8.0 * math.tau
        if is_land(lon + math.cos(ang) * rad, lat + math.sin(ang) * rad * 0.75):
            return True
    return False


def sea_point(lon, lat, clearance=0.06):
    """A nearby water point. Land and the coastal fringe are pushed seaward.

    Ships authored on a cape, or a rider sample that clips a headland, land
    here instead of inside the coastline. A point already offshore is unchanged.
    """
    lon, lat = float(lon), float(lat)
    if not is_land(lon, lat) and not _near_land(lon, lat, clearance):
        return lon, lat
    for rad in (0.08, 0.16, 0.30, 0.50, 0.85, 1.3, 2.0):
        for k in range(16):
            ang = k / 16.0 * math.tau
            lo = lon + math.cos(ang) * rad
            la = max(-80.0, min(80.0, lat + math.sin(ang) * rad * 0.7))
            if not is_land(lo, la) and not _near_land(lo, la, clearance * 0.7):
                return lo, la
    return lon, lat


def _geo_path(ov):
    pts = [(float(p[0]), float(p[1])) for p in ov.get("pts") or []]
    if ov.get("sea") and len(pts) >= 2:
        # keep the authored shape; only vertices that sit on land move
        pts = [sea_point(x, y, 0.04) if is_land(x, y) else (x, y) for x, y in pts]
    return pts


def screen_path(ov, cam):
    return [cam(x, y) for x, y in _geo_path(ov)]


def lit_stations(ov, t, a):
    """How many stations the draw head has reached (sequential light-up)."""
    stations = ov.get("stations") or []
    if not stations:
        return 0
    u = progress(ov, t, a)
    # station i lights when the head passes its own fraction along the route
    n = len(stations)
    lit = 0
    for i in range(n):
        at = (i + 0.5) / n if n > 1 else 0.5
        # endpoints-style: first lights as soon as the line moves, last at the tip
        at = i / max(1, n - 1) if n > 1 else 0.15
        if u + 1e-6 >= at:
            lit += 1
    return lit


def _chevron(d, pts, col, width, t, spacing=78):
    if len(pts) < 2:
        return
    lens, total = _path_len(pts)
    if total < 12:
        return
    pos = (t * 70) % spacing
    while pos < total:
        acc = 0.0
        for (p, q), L in zip(zip(pts, pts[1:]), lens):
            if acc + L >= pos and L > 0:
                u = (pos - acc) / L
                x = p[0] + (q[0] - p[0]) * u
                y = p[1] + (q[1] - p[1]) * u
                dx, dy = q[0] - p[0], q[1] - p[1]
                Lh = math.hypot(dx, dy) or 1.0
                nx, ny = dx / Lh, dy / Lh
                px, py = -ny, nx
                ah = max(8.0, width * 0.9)
                d.line([(x - ah * nx + 5 * px, y - ah * ny + 5 * py), (x, y),
                        (x - ah * nx - 5 * px, y - ah * ny - 5 * py)],
                       fill=col, width=max(2, int(width * 0.45)), joint="curve")
                break
            acc += L
        pos += spacing


def decorate(fr, ov, rec, full, t, a, al, cam):
    """Stations, endpoints and flow on a route that is already stroked.

    `rec` is the revealed screen polyline, `full` the whole path. Stations
    whose fraction is past the head stay dark.
    """
    from PIL import Image, ImageDraw, ImageFilter
    W_, H_ = _wh()
    if al <= 0.02 or len(full) < 2:
        return 0
    drawn = 0
    lay = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    col = ov.get("col") or [250, 214, 16]
    if isinstance(col, str):
        col = tuple(int(col.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    col = tuple(int(c) for c in col[:3])
    u = progress(ov, t, a)
    if ov.get("flow") and len(rec) > 2:
        _chevron(d, rec, (255, 255, 255, int(210 * al)), 10, t)
        drawn += 1
    if ov.get("endpoints"):
        r0 = 11
        x, y = full[0]
        if 0 <= x <= W_ and 0 <= y <= H_ and u > 0.02:
            d.ellipse([x - r0, y - r0, x + r0, y + r0], fill=col + (int(240 * al),))
            d.ellipse([x - r0 - 3, y - r0 - 3, x + r0 + 3, y + r0 + 3],
                      outline=(255, 255, 255, int(230 * al)), width=3)
            drawn += 1
        if u > 0.92:
            x, y = full[-1]
            if 0 <= x <= W_ and 0 <= y <= H_:
                d.ellipse([x - r0, y - r0, x + r0, y + r0], fill=(255, 255, 255, int(240 * al),))
                d.ellipse([x - r0 - 4, y - r0 - 4, x + r0 + 4, y + r0 + 4],
                          outline=col + (int(240 * al),), width=4)
                drawn += 1
    stations = ov.get("stations") or []
    nlit = lit_stations(ov, t, a)
    for i, st in enumerate(stations):
        if i >= nlit:
            break
        x, y = cam(float(st["lon"]), float(st["lat"]))
        if not (-20 <= x <= W_ + 20 and -20 <= y <= H_ + 20):
            continue
        r = 9 + (2 if i == nlit - 1 else 0)
        d.ellipse([x - r - 5, y - r - 5, x + r + 5, y + r + 5],
                  fill=col + (int(90 * al),))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(245 * al),))
        drawn += 1
    if drawn:
        fr.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.6)))
    return drawn


def _yaw_bin(heading):
    a = abs(heading) % 180
    if a < 25 or a > 155:
        return 0
    if 25 <= a <= 70 or 110 <= a <= 155:
        return 45
    return 90


_RIDER = {}


def rider_sprite(icon, h_px, heading_deg):
    """3D prop turned to face `heading_deg` (screen atan2, y down)."""
    from PIL import Image
    import premium_props
    yaw = _yaw_bin(heading_deg)
    # nose of the baked airliner / ship points to +x. PIL's positive rotate
    # turns that nose downward on this canvas, which is the +atan2 direction
    # (screen y grows downward), so the angle is applied as-is.
    hbin = int(round(heading_deg / 8.0)) * 8
    key = (icon, int(h_px), yaw, hbin)
    hit = _RIDER.get(key)
    if hit is not None:
        return hit
    spr = premium_props.sprite(icon, int(h_px), yaw)
    if spr is None:
        return None
    spr = spr.rotate(hbin, expand=True, resample=Image.BICUBIC)
    _RIDER[key] = spr
    if len(_RIDER) > 64:
        _RIDER.pop(next(iter(_RIDER)))
    return spr


def _in_frame(x, y, pad=70.0):
    W_, H_ = _wh()
    return pad <= x <= W_ - pad and pad <= y <= H_ - pad - 80.0


def visible_span(ov, cam, t, a, n=28):
    """Fractions along the *drawn* path that currently project inside the frame.

    A globe-scale route draws its head thousands of pixels off screen while the
    camera is still on the first countries. The rider belongs on the part the
    viewer can see, not at that off-screen head.
    """
    geo = _geo_path(ov)
    if len(geo) < 2:
        return []
    u = max(0.04, progress(ov, t, a))
    inside = []
    for i in range(n + 1):
        f = u * i / n
        lon, lat, _, _ = point_along(geo, f)
        if ov.get("sea") and is_land(lon, lat):
            lon, lat = sea_point(lon, lat, 0.04)
        x, y = cam(lon, lat)
        if _in_frame(x, y):
            inside.append(f)
    return inside


def rider_pose(ov, cam, t, a):
    """(x, y, heading_deg, lon, lat) of the rider, or None when it is off.

    The sample is taken in lon/lat along the authored path, then pushed to
    water when `sea` is set, then projected. Heading follows the screen tangent
    so the nose points the way the line is going.

    If the authored fraction (the draw head, or the cruise loop) falls outside
    the frame, the rider moves along the visible span instead. That is what
    keeps a plane on the piece of route the shot is actually about.
    """
    geo = _geo_path(ov)
    if len(geo) < 2 or not ov.get("rider"):
        return None
    frac = ride_frac(ov, t, a)
    span = visible_span(ov, cam, t, a)
    if span:
        lon_h, lat_h, _, _ = point_along(geo, frac)
        xh, yh = cam(lon_h, lat_h)
        if not _in_frame(xh, yh):
            origin = float(ov["born"]) if ov.get("born") is not None else a
            speed = float(ov.get("ride_speed", 0.12))
            k = ((t - origin) * max(0.15, speed * 4)) % 1.0
            # ease so it doesn't snap from one end of the span to the other
            k = 0.5 - 0.5 * math.cos(k * math.tau)
            frac = span[0] + (span[-1] - span[0]) * k
    elif not span:
        return None
    lon, lat, _, _ = point_along(geo, frac)
    if ov.get("sea"):
        lon, lat = sea_point(lon, lat, 0.05)
    x, y = cam(lon, lat)
    # A fixed geographic step on a globe-scale route points at a city that is
    # off screen, so the nose aims at that city instead of along the local
    # line. Grow the step until the screen tangent is a few dozen pixels.
    heading = 0.0
    step = 0.003
    for _ in range(7):
        lon2, lat2, _, _ = point_along(geo, min(0.995, frac + step))
        if ov.get("sea"):
            lon2, lat2 = sea_point(lon2, lat2, 0.04)
        x2, y2 = cam(lon2, lat2)
        dist = math.hypot(x2 - x, y2 - y)
        if 12.0 <= dist <= 220.0:
            heading = math.degrees(math.atan2(y2 - y, x2 - x))
            break
        step *= 2.2
    else:
        heading = math.degrees(math.atan2(y2 - y, x2 - x))
    return x, y, heading, lon, lat


def shove_sprite(cam, x, y, spr, tries=10):
    """Move a sprite's centre until most of its footprint is water.

    `sea_point` keeps the anchor off the coastline. A ship that is taller than
    the strait still paints across the land. This walks the centre toward open
    water using the same land mask the plate is graded with.
    """
    import plate
    if spr is None:
        return x, y
    land = plate.land(cam)
    H_, W_ = land.shape
    bw, bh = spr.width * 0.72, spr.height * 0.72

    def frac(cx, cy):
        x0 = int(max(0, cx - bw / 2)); x1 = int(min(W_, cx + bw / 2))
        y0 = int(max(0, cy - bh / 2)); y1 = int(min(H_, cy + bh / 2))
        if x1 <= x0 or y1 <= y0:
            return 1.0
        return float(land[y0:y1, x0:x1].mean())

    best = (frac(x, y), x, y)
    if best[0] < 0.12:
        return x, y
    step = max(8.0, min(bw, bh) * 0.35)
    cx, cy = x, y
    for _ in range(tries):
        moved = False
        for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step),
                       (step, step), (-step, step), (step, -step), (-step, -step)):
            f = frac(cx + dx, cy + dy)
            if f < best[0] - 0.01:
                best = (f, cx + dx, cy + dy)
                moved = True
        cx, cy = best[1], best[2]
        if best[0] < 0.12 or not moved:
            break
        step *= 0.72
    return best[1], best[2]


def paint_riders(items, fr, cam, t):
    """Draw every live route rider above the line and below type."""
    import comp
    W_, H_ = _wh()
    n = 0
    for it in items:
        ov = it["ov"]
        if ov.get("kind") != "route" or not ov.get("rider") or "box" not in it:
            continue
        a, b = it["win"]
        al = envelope(ov, t, a, b, comp._fade_in, comp._fade_out)
        if al <= 0.02:
            continue
        pose = rider_pose(ov, cam, t, a)
        if pose is None:
            continue
        x, y, heading, _lon, _lat = pose
        if not (-80 <= x <= W_ + 80 and -80 <= y <= H_ + 80):
            continue
        h_px = float(ov.get("rider_h", 0.09)) * H_
        spr = rider_sprite(str(ov["rider"]), h_px, heading)
        if spr is None:
            continue
        if ov.get("sea"):
            x, y = shove_sprite(cam, x, y, spr)
        # on the path, not clamped onto the frame edge (that clamp is what
        # parked ships on the coastline)
        comp.paste(fr, spr, x, y, al=al, sc=1.0)
        n += 1
    return n


def separate_from_text(x, y, spr, text_boxes, limit=72.0):
    """Nudge a screen-anchored prop off a text box, a short distance only.

    Geo props are not passed here: they have to stay on their coordinate.
    """
    if spr is None or not text_boxes:
        return x, y
    bw, bh = spr.width, spr.height
    box = (x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2)
    for tb in text_boxes:
        ix = min(box[2], tb[2]) - max(box[0], tb[0])
        iy = min(box[3], tb[3]) - max(box[1], tb[1])
        if ix <= 2 or iy <= 2:
            continue
        # push along the smaller overlap
        if ix < iy:
            sgn = -1 if (box[0] + box[2]) / 2 < (tb[0] + tb[2]) / 2 else 1
            x += sgn * min(limit, ix + 8)
        else:
            sgn = -1 if (box[1] + box[3]) / 2 < (tb[1] + tb[3]) / 2 else 1
            y += sgn * min(limit, iy + 8)
        box = (x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2)
    return x, y


def pass_persist(story, tl, log):
    """Same `persist` id keeps one clock across beats.

    The second copy would otherwise fade and bounce again at its own `a`,
    which is the re-pop after a cut. `born` is the first copy's absolute
    start; `enter: hold` tells the envelope and the prop scale to stay put.
    """
    first = {}
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        for ov in b.get("overlays") or []:
            pid = ov.get("persist")
            if not pid:
                continue
            a = tb["t0"] + float(ov.get("a", 0) or 0)
            if pid not in first:
                first[pid] = a
                ov["born"] = round(a, 3)
            else:
                ov["born"] = round(first[pid], 3)
                ov["enter"] = "hold"
                log.append({"rule": "stage:persist", "id": pid, "beat": b.get("id"),
                            "born": ov["born"]})


# ship-like icons that must not be drawn on land even without an explicit sea flag
SEA_ICONS = {"warship", "container_ship", "cruise_ship", "tanker", "carrier",
             "submarine", "landing_craft", "sail"}


def wants_sea(ov):
    icon = str(ov.get("icon") or ov.get("rider") or "")
    base = icon.split(":")[-1]
    return bool(ov.get("sea")) or base in SEA_ICONS and ov.get("kind") == "prop"
