"""Drawn infrastructure, path riders, eased fills and staged props.

Factory code already did this and v2 never ported it:

* ``modules/flow.py`` rides a ship on the drawn head (``_ship_on``), marches
  chevrons down the stroke, and lights regions as the head arrives.
* ``anim.py`` ``ICON_MOTION`` refuses an icon that only idles: the prop has to
  act out the path.
* ``director.GraphicChain`` spaces entrances so a device enters, holds, then
  leaves instead of popping on every cut.

A pipeline, fence, railway or sea lane is not one mesh. It is a polyline that
draws on (``reveal``), carries flow, lights ``stations`` when the head reaches
them, caps both ``ends``, and can carry a ``rider`` from ``assets/props3d``.
Fills and numbers ease. A prop with the same ``persist`` id is born once.
Maritime hulls are nudged off land.

``dress`` is called from ``comp.draw_route``. The QC gates render through that
function, so deleting the call fails the gate.
"""
from __future__ import annotations

import math

# Hulls that must sit in water. Landing craft are allowed on a beach.
SEA_ICONS = frozenset({
    "container_ship", "cruise_ship", "tanker", "warship", "carrier",
    "submarine", "dinghy", "galleon",
})

# Filled by dress(); the gates read it after a real draw_route call.
TRACE: list = []
# persist id -> absolute birth time, filled by bind_persist.
PROP_BIRTH: dict = {}


def ease_out(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return 1.0 - (1.0 - u) ** 3


def reveal_frac(t, a, reveal) -> float:
    """Same head as ``comp.draw_route``: quadratic ease across ``reveal`` seconds."""
    reveal = float(reveal or 0)
    if reveal <= 0:
        return 1.0
    f = min(1.0, max(0.0, (float(t) - float(a)) / reveal))
    return 1.0 - (1.0 - f) ** 2


def fill_alpha(f, t) -> float:
    """Region-fill opacity. ``ease`` (seconds) is a cubic ramp; without it the
    historical 0.18 s linear fade is kept so older episodes do not change."""
    alpha = float(f.get("alpha", 0.78))
    a0 = float(f.get("a", 0))
    b0 = float(f.get("b", 1e9))
    if f.get("ease") is not None:
        ramp = float(f.get("ease") or 0)
        if ramp > 0 and t < a0 + ramp:
            alpha *= ease_out((t - a0) / ramp)
    elif t - a0 < 0.18:
        alpha *= max(0.0, (t - a0) / 0.18)
    if b0 - t < 0.18:
        alpha *= max(0.0, (b0 - t) / 0.18)
    return max(0.0, alpha)


def count_text(ov, t, a) -> str:
    """Live numeral. ``count: [from, to]`` runs across ``dur`` seconds.

    The default is a cubic ease-out. ``count_ease: "linear"`` tracks a line
    that is still being drawn, so the number at halfway is halfway.
    """
    c0, c1 = float(ov["count"][0]), float(ov["count"][1])
    dur = float(ov.get("dur") or ov.get("ease") or 1.2)
    u = min(1.0, max(0.0, (float(t) - float(a)) / max(1e-3, dur)))
    if str(ov.get("count_ease") or "") == "linear":
        k = u
    else:
        k = ease_out(u)
    v = c0 + (c1 - c0) * k
    fmt = ov.get("fmt") or "{:,.0f}"
    body = fmt.format(v)
    unit = str(ov.get("unit") or "").strip()
    if unit and unit.lower() not in body.lower():
        body = f"{body} {unit}"
    return body


def bind_persist(story, tl) -> None:
    """Earliest absolute start of each ``persist`` id. Later windows hold."""
    PROP_BIRTH.clear()
    beats = list(zip(story.get("beats") or [], tl.get("beats") or []))
    for b, tb in beats:
        for ov in b.get("overlays") or []:
            pid = ov.get("persist")
            if not pid:
                continue
            birth = float(tb["t0"]) + float(ov.get("a", 0))
            prev = PROP_BIRTH.get(pid)
            if prev is None or birth < prev:
                PROP_BIRTH[pid] = birth


def prop_pose(t, a, persist, stage, phase=0):
    """(scale, bob). A persisted prop pops once, at its first birth.

    ``stage`` ``hold`` skips the pop. ``exit`` is applied by the caller on the
    way out (scale stays full until the window's last 0.4 s).
    """
    import premium_props
    birth = PROP_BIRTH.get(persist) if persist else None
    origin = birth if birth is not None else a
    held = stage == "hold" or (birth is not None and t > origin + 0.45)
    if held:
        bob = math.sin(max(0.0, t - origin) * 2.0 + phase) * 1.6
        return 1.0, bob
    return premium_props.entrance(t, origin, phase)


def _lengths(pts):
    lens, total = [], 0.0
    for p, q in zip(pts, pts[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        lens.append(L)
        total += L
    return lens, total


def point_along(pts, frac):
    """(x, y, dx, dy) at ``frac`` along a pixel polyline. Direction is a unit."""
    frac = min(1.0, max(0.0, float(frac)))
    if not pts:
        return 0.0, 0.0, 1.0, 0.0
    if len(pts) == 1:
        return pts[0][0], pts[0][1], 1.0, 0.0
    lens, total = _lengths(pts)
    if total < 1e-6:
        return pts[0][0], pts[0][1], 1.0, 0.0
    target = frac * total
    acc = 0.0
    for (p, q), L in zip(zip(pts, pts[1:]), lens):
        if L > 0 and acc + L >= target - 1e-6:
            u = (target - acc) / L
            x = p[0] + (q[0] - p[0]) * u
            y = p[1] + (q[1] - p[1]) * u
            return x, y, (q[0] - p[0]) / L, (q[1] - p[1]) / L
        acc += L
    p, q = pts[-2], pts[-1]
    L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
    return q[0], q[1], (q[0] - p[0]) / L, (q[1] - p[1]) / L


def frac_at(pts, xy) -> float:
    """Path fraction of the closest point to a pixel."""
    lens, total = _lengths(pts)
    if total < 1e-6:
        return 0.0
    best = (1e18, 0.0)
    acc = 0.0
    for (p, q), L in zip(zip(pts, pts[1:]), lens):
        if L <= 0:
            acc += L
            continue
        vx, vy = q[0] - p[0], q[1] - p[1]
        u = ((xy[0] - p[0]) * vx + (xy[1] - p[1]) * vy) / (L * L)
        u = min(1.0, max(0.0, u))
        x, y = p[0] + vx * u, p[1] + vy * u
        d = (x - xy[0]) ** 2 + (y - xy[1]) ** 2
        if d < best[0]:
            best = (d, (acc + L * u) / total)
        acc += L
    return best[1]


def rider_frac(t, a, reveal, cruise=0.12) -> float:
    """On the drawing head, then a loop of the finished path."""
    u = reveal_frac(t, a, reveal)
    if float(reveal or 0) <= 0 or u < 0.995 or float(cruise) <= 0:
        # cruise 0 holds the vehicle on the head instead of looping to the start
        return u
    return ((float(t) - float(a) - float(reveal)) * float(cruise)) % 1.0


def _overlap(box, other) -> float:
    ix = max(0.0, min(box[2], other[2]) - max(box[0], other[0]))
    iy = max(0.0, min(box[3], other[3]) - max(box[1], other[1]))
    if ix <= 0 or iy <= 0:
        return 0.0
    inter = ix * iy
    aa = max(1.0, (box[2] - box[0]) * (box[3] - box[1]))
    return inter / aa


def place_off_line(x, y, nx, ny, tw, th, avoid, gap=22, frame=None, max_step=5):
    """Center a label off a stroke, on the side that clears ``avoid`` boxes.

    ``(nx, ny)`` is a unit normal. Returns ``(cx, cy)``.
    """
    from gv2 import H, W
    fw, fh = frame or (W, H)
    best = None
    for sgn in (1.0, -1.0):
        for step in range(1, max_step + 1):
            dist = (gap + max(tw, th) * 0.45) * step
            cx = x + nx * dist * sgn
            cy = y + ny * dist * sgn
            box = (cx - tw / 2, cy - th / 2, cx + tw / 2, cy + th / 2)
            ov = max((_overlap(box, b) for b in avoid), default=0.0)
            off = 0.0
            if box[0] < 12 or box[2] > fw - 12 or box[1] < 12 or box[3] > fh * 0.68:
                off = 0.65
            key = (round(ov + off, 3), step, sgn)
            if best is None or key < best[0]:
                best = (key, (cx, cy))
            if ov < 0.04 and off == 0.0:
                return _clamp_label(cx, cy, tw, th, fw, fh)
    cx, cy = best[1]
    return _clamp_label(cx, cy, tw, th, fw, fh)


def _seat_label(anchor, tw, th, normal, avoid, gap=22):
    """Place a station or end label on the shared occlusion board.

    Falls back to ``place_off_line`` when no frame board is armed (the unit
    gates draw a route on their own). Returns ``(cx, cy, leader, thinned)``.
    """
    import occlusion
    board = occlusion.CURRENT
    if board is None:
        cx, cy = place_off_line(anchor[0], anchor[1], normal[0], normal[1],
                                tw, th, avoid, gap=gap)
        box = (cx - tw / 2, cy - th / 2, cx + tw / 2, cy + th / 2)
        hit = max((_overlap(box, b) for b in avoid), default=0.0)
        return cx, cy, False, hit > 0.45
    for b in avoid:
        board.add("taken", b, graphic=False)
    return board.place_near(anchor, tw, th, normal, gap=gap)


def _leader(fr, anchor, centre, tw, th, al):
    """A thin line from the named point to the edge of the offset label."""
    from PIL import ImageDraw
    ax, ay = anchor
    cx, cy = centre
    dx, dy = ax - cx, ay - cy
    if abs(dx) < 1 and abs(dy) < 1:
        return
    sx = tw / 2 + 4
    sy = th / 2 + 4
    t = min(sx / abs(dx) if dx else 1e9, sy / abs(dy) if dy else 1e9)
    x1, y1 = cx + dx * t, cy + dy * t
    ImageDraw.Draw(fr).line([(ax, ay), (x1, y1)], fill=(255, 255, 255, int(210 * al)), width=3)


def _clamp_label(cx, cy, tw, th, fw, fh):
    """Keep a station or measure label inside the frame, above the caption band."""
    cx = min(max(cx, 14 + tw / 2), fw - 14 - tw / 2)
    cy = min(max(cy, 14 + th / 2), fh * 0.66 - th / 2)
    return cx, cy


def transplant_rings(rings, src_a, dst_a, src_b, dst_b, lat0=None):
    """Lay a shape onto another place, matching two control points.

    ``src_a`` lands on ``dst_a`` and ``src_b`` on ``dst_b`` (translation,
    rotation and one scale, in an equirectangular plane). Used to drop one
    country's outline onto another map, the way a length comparison picks
    Chile up and sets it between London and Baghdad. Returns new rings;
    the caller simplifies first so the story does not carry the raw 10 m coast.
    """
    lat0 = (src_a[1] + src_b[1]) / 2 if lat0 is None else lat0
    cos = math.cos(math.radians(lat0)) or 0.2

    def xy(ll):
        return (float(ll[0]) * cos, float(ll[1]))

    def ll_of(x, y):
        return (x / cos, y)

    ax, ay = xy(src_a)
    bx, by = xy(src_b)
    cx, cy = xy(dst_a)
    dx, dy = xy(dst_b)
    vx, vy = bx - ax, by - ay
    wx, wy = dx - cx, dy - cy
    scale = (math.hypot(wx, wy) or 1.0) / (math.hypot(vx, vy) or 1.0)
    ang = math.atan2(wy, wx) - math.atan2(vy, vx)
    ca, sa = math.cos(ang), math.sin(ang)
    out = []
    for ring in rings:
        nr = []
        for p in ring:
            x, y = xy(p)
            x, y = x - ax, y - ay
            x, y = scale * (ca * x - sa * y), scale * (sa * x + ca * y)
            lon, lat = ll_of(x + cx, y + cy)
            nr.append([round(lon, 3), round(lat, 3)])
        if len(nr) >= 4:
            out.append(nr)
    return out


def wants_sea(ov) -> bool:
    if ov.get("sea") is False:
        return False
    if ov.get("sea") is True:
        return True
    icon = str(ov.get("icon") or "").split(":")[-1]
    return icon in SEA_ICONS


_LAND = None


def _land_index():
    """Prepared admin-0 geometry. The same coast the fills draw."""
    global _LAND
    if _LAND is not None:
        return _LAND
    import shapefile
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree
    import gv2
    reader = shapefile.Reader(gv2.NE_ADM0)
    geoms = []
    for shp in reader.iterShapes():
        g = shape(shp.__geo_interface__)
        if g.is_empty:
            continue
        geoms.append(g)
    _LAND = (STRtree(geoms), geoms, Point)
    return _LAND


def on_land(lon, lat) -> bool:
    tree, geoms, Point = _land_index()
    p = Point(float(lon), float(lat))
    for i in tree.query(p):
        g = geoms[int(i)]
        try:
            if g.covers(p):
                return True
        except Exception:                                          # noqa: BLE001
            continue
    return False


def nudge_sea(lon, lat, reaches=(0.18, 0.4, 0.8, 1.4, 2.2)):
    """Move a point that sits on land to the nearest water sample.

    Bearings are fixed, so the same geo always lands in the same place and a
    held prop does not swim between frames. A point already at sea is unchanged.
    """
    lon, lat = float(lon), float(lat)
    if not on_land(lon, lat):
        return lon, lat
    cos = max(0.25, math.cos(math.radians(lat)))
    best = None
    for dist in reaches:
        for k in range(16):
            ang = k * math.pi / 8.0
            x = lon + math.cos(ang) * dist / cos
            y = lat + math.sin(ang) * dist
            if y > 84 or y < -84 or x < -180 or x > 180:
                continue
            if on_land(x, y):
                continue
            d2 = (x - lon) ** 2 * cos * cos + (y - lat) ** 2
            if best is None or d2 < best[0]:
                best = (d2, x, y)
        if best is not None:
            break
    if best is None:
        return lon, lat
    return best[1], best[2]


def _screen_ll(cam, x, y):
    try:
        import labels_v2
        return labels_v2.unproject(cam, x, y)
    except Exception:                                              # noqa: BLE001
        return None


def _water_frac(cam, pts, frac, sea) -> float:
    if not sea:
        return frac
    for step in (0.0, 0.012, 0.03, 0.06, 0.1, 0.16):
        f = min(1.0, max(0.0, frac - step))
        x, y, _dx, _dy = point_along(pts, f)
        ll = _screen_ll(cam, x, y)
        if ll is None or not on_land(*ll):
            return f
    return frac


def _chevrons(draw, pts, col, width, t, al, spacing=78):
    """Marching ticks, ported from ``modules/flow.py`` ``_chevrons``."""
    if len(pts) < 2:
        return 0
    lens, total = _lengths(pts)
    if total < 24:
        return 0
    phase = (t * 70.0) % spacing
    pos = phase
    n = 0
    ah = max(8.0, width * 0.85)
    while pos < total:
        acc = 0.0
        for (p, q), L in zip(zip(pts, pts[1:]), lens):
            if L > 0 and acc + L >= pos:
                u = (pos - acc) / L
                x = p[0] + (q[0] - p[0]) * u
                y = p[1] + (q[1] - p[1]) * u
                nx, ny = (q[0] - p[0]) / L, (q[1] - p[1]) / L
                px, py = -ny, nx
                draw.line([(x - ah * nx + 5 * px, y - ah * ny + 5 * py),
                           (x, y),
                           (x - ah * nx - 5 * px, y - ah * ny - 5 * py)],
                          fill=col + (int(210 * al),), width=max(3, int(width * 0.28)))
                n += 1
                break
            acc += L
        pos += spacing
    return n


def _disc(draw, x, y, r, fill, outline, al):
    draw.ellipse([x - r, y - r, x + r, y + r], fill=fill + (int(235 * al),),
                 outline=outline + (int(255 * al),), width=max(3, int(r * 0.22)))


def dress(fr, ov, cam, full, shown, t, a, al, width, col, avoid=()):
    """Stations, endpoint caps, flow ticks and the path rider.

    ``full`` is the resampled polyline; ``shown`` is the revealed prefix.
    Returns the number of extra layers drawn.
    """
    from PIL import Image, ImageDraw

    from gv2 import H, paste, text_sprite

    n = 0
    avoid = list(avoid)
    if len(full) < 2:
        return 0
    frac = reveal_frac(t, a, ov.get("reveal", 0))
    # flow
    if ov.get("flow") and len(shown) > 1:
        lay = Image.new("RGBA", fr.size, (0, 0, 0, 0))
        ticks = _chevrons(ImageDraw.Draw(lay), shown, (255, 255, 255), width, t, al)
        fr.alpha_composite(lay)
        TRACE.append({"kind": "flow", "n": ticks, "frac": round(frac, 3)})
        if ticks:
            n += 1
    # stations light up in path order
    for st in ov.get("stations") or []:
        geo = st.get("geo") or st.get("lonlat")
        if not geo:
            continue
        xy = cam(float(geo[0]), float(geo[1]))
        sf = frac_at(full, xy)
        lit = sf <= frac + 0.02
        on_screen = -40 <= xy[0] <= fr.size[0] + 40 and -40 <= xy[1] <= fr.size[1] + 40
        TRACE.append({"kind": "station", "label": st.get("label") or "",
                      "frac": round(sf, 3), "lit": bool(lit)})
        if not lit or not on_screen:
            continue
        # fade the disc in just after the head arrives
        arrive = a
        if ov.get("reveal"):
            # invert the quadratic ease approximately: sf ≈ 1-(1-u)^2
            u = 1.0 - math.sqrt(max(0.0, 1.0 - min(1.0, sf)))
            arrive = a + float(ov["reveal"]) * u
        pop = ease_out((t - arrive) / 0.28) if t >= arrive else 0.0
        if pop <= 0.02:
            continue
        d = ImageDraw.Draw(fr)
        _disc(d, xy[0], xy[1], max(11.0, width * 0.72) * (0.7 + 0.3 * pop),
              tuple(col), (255, 255, 255), al * pop)
        label = str(st.get("label") or "").strip()
        if label:
            try:
                spr = text_sprite(label, int(st.get("fs", 36)), (255, 255, 255),
                                  "montserrat_bold", stroke=2)
            except Exception:                                      # noqa: BLE001
                spr = None
            if spr is not None:
                _dx, _dy = point_along(full, sf)[2:]
                cx, cy, leader, thin = _seat_label(
                    xy, spr.width, spr.height, (-_dy, _dx), avoid)
                if thin:
                    TRACE.append({"kind": "thinned", "label": label})
                else:
                    if leader:
                        _leader(fr, xy, (cx, cy), spr.width, spr.height, al * pop)
                    paste(fr, spr, cx, cy, al=al * pop)
                    avoid.append((cx - spr.width / 2, cy - spr.height / 2,
                                  cx + spr.width / 2, cy + spr.height / 2))
        n += 1
    # endpoint caps
    ends = ov.get("ends") or []
    if ends and len(shown) > 1:
        for i, end in enumerate(ends):
            which = "start" if i == 0 else "end"
            geo = end.get("geo")
            if geo:
                x, y = cam(float(geo[0]), float(geo[1]))
            else:
                x, y = (shown[0] if which == "start" else shown[-1])
            show = frac > 0.04 if which == "start" else frac > 0.97
            on_screen = -40 <= x <= fr.size[0] + 40 and -40 <= y <= fr.size[1] + 40
            TRACE.append({"kind": "end", "which": which, "show": bool(show),
                          "x": round(x, 1), "y": round(y, 1)})
            if not show or not on_screen:
                continue
            d = ImageDraw.Draw(fr)
            r = max(13.0, width * 0.8)
            _disc(d, x, y, r, (255, 255, 255), tuple(col), al)
            label = str(end.get("label") or "").strip()
            if label:
                try:
                    spr = text_sprite(label, int(end.get("fs", 34)), (255, 248, 230),
                                      "montserrat_bold", stroke=2)
                except Exception:                                  # noqa: BLE001
                    spr = None
                if spr is not None:
                    cx, cy, leader, thin = _seat_label(
                        (x, y), spr.width, spr.height, (0.0, -1.0), avoid, gap=28)
                    if thin:
                        TRACE.append({"kind": "thinned", "label": label})
                    else:
                        if leader:
                            _leader(fr, (x, y), (cx, cy), spr.width, spr.height, al)
                        avoid.append((cx - spr.width / 2, cy - spr.height / 2,
                                      cx + spr.width / 2, cy + spr.height / 2))
                        paste(fr, spr, cx, cy, al=al)
            n += 1
    # rider
    rider = ov.get("rider")
    if rider and len(shown) > 1:
        icon = str(rider.get("icon") or "truck").split(":")[-1]
        cruise = float(rider.get("cruise", 0.12))
        rf = rider_frac(t, a, ov.get("reveal", 0), cruise)
        sea = wants_sea(rider) or (rider.get("sea") is not False and icon in SEA_ICONS)
        if rider.get("sea") is False:
            sea = False
        # while the line is still drawing, the vehicle stays on the head
        path = shown if frac < 0.995 else full
        if frac < 0.995:
            rf = 1.0
        rf = _water_frac(cam, path, rf, sea)
        x, y, dx, dy = point_along(path, rf)
        heading = math.degrees(math.atan2(dy, dx))
        h_px = int(float(rider.get("h", 0.07)) * H)
        import assets_bridge
        from PIL import Image as _Im
        key = (icon, h_px, int(round(heading / 8.0) * 8))
        cache = ov.setdefault("_rider_cache", {})
        spr = cache.get(key)
        if spr is None:
            base = assets_bridge.prop_sprite(icon, h_px, None, 0)
            if base is not None:
                spr = base.rotate(-key[2], expand=True, resample=_Im.BICUBIC)
            cache[key] = spr
        TRACE.append({"kind": "rider", "icon": icon, "frac": round(rf, 3),
                      "x": round(x, 1), "y": round(y, 1), "drawn": spr is not None})
        if spr is not None:
            paste(fr, spr, x, y, al=al)
            n += 1
    return n


# ---------------------------------------------------------------- gates
def _blank():
    from PIL import Image
    from gv2 import H, W
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def _flat_cam(lon, lat, _s=None):
    return (140.0 + float(lon) * 26.0, 780.0 - float(lat) * 4.0)


def gate_head_rider():
    """A rider is painted on the revealed head and has moved by the next sample."""
    import comp
    TRACE.clear()
    ov = {"pts": [[0, 0], [8, 0], [16, 0], [26, 0]], "reveal": 2.0, "w": 0.004,
          "col": [40, 170, 255], "rider": {"icon": "truck", "h": 0.075, "sea": False},
          "flow": True}
    comp.draw_route(_blank(), ov, _flat_cam, 0.35, 0.0, 4.0, 1.0)
    early = [e for e in TRACE if e["kind"] == "rider"]
    TRACE.clear()
    comp.draw_route(_blank(), dict(ov), _flat_cam, 1.35, 0.0, 4.0, 1.0)
    late = [e for e in TRACE if e["kind"] == "rider"]
    ok = bool(early and late and early[0]["drawn"] and late[0]["drawn"])
    moved = abs(late[0]["x"] - early[0]["x"]) > 40 if ok else 0
    ordered = late[0]["x"] > early[0]["x"] + 40 if ok else False
    return {"gate": "HEAD_RIDER", "ok": bool(ok and ordered),
            "early": early[:1], "late": late[:1], "moved_px": round(moved or 0, 1),
            "limit": "rider sits on the drawn head and advances along the path"}


def gate_built_line():
    """Stations light in order, both ends cap, flow ticks march on the stroke."""
    import comp
    TRACE.clear()
    ov = {"pts": [[0, 0], [10, 0], [20, 0], [30, 0]], "reveal": 2.2, "w": 0.004,
          "col": [255, 196, 40], "flow": True,
          "stations": [{"geo": [4, 0], "label": "EAST"},
                       {"geo": [26, 0], "label": "WEST"}],
          "ends": [{"geo": [0, 0], "label": "START"},
                   {"geo": [30, 0], "label": "END"}]}
    comp.draw_route(_blank(), ov, _flat_cam, 0.40, 0.0, 5.0, 1.0)
    early_st = [e for e in TRACE if e["kind"] == "station"]
    early_end = [e for e in TRACE if e["kind"] == "end"]
    early_flow = [e for e in TRACE if e["kind"] == "flow"]
    TRACE.clear()
    comp.draw_route(_blank(), dict(ov, _rider_cache={}), _flat_cam, 2.4, 0.0, 5.0, 1.0)
    late_st = [e for e in TRACE if e["kind"] == "station"]
    late_end = [e for e in TRACE if e["kind"] == "end"]
    # the western station is further along the path, so it is still dark early
    west_early = next((s for s in early_st if s["label"] == "WEST"), None)
    east_early = next((s for s in early_st if s["label"] == "EAST"), None)
    both_late = late_st and all(s["lit"] for s in late_st)
    ends_ok = any(e["which"] == "start" and e["show"] for e in early_end) \
        and any(e["which"] == "end" and e["show"] for e in late_end) \
        and not any(e["which"] == "end" and e["show"] for e in early_end)
    flow_ok = bool(early_flow and early_flow[0]["n"] > 0)
    ok = bool(east_early and east_early["lit"] and west_early and not west_early["lit"]
              and both_late and ends_ok and flow_ok)
    return {"gate": "BUILT_LINE", "ok": ok,
            "early": early_st, "late_lit": [s["lit"] for s in late_st],
            "ends": ends_ok, "flow": flow_ok,
            "limit": "draw-on lights stations in order, caps both ends, flow ticks"}


def _ink_h(fr):
    import numpy as np
    a = np.asarray(fr.split()[-1])
    rows = np.where(a.max(axis=1) > 20)[0]
    if len(rows) == 0:
        return 0
    return int(rows[-1] - rows[0])


def gate_born_once():
    """A persisted prop does not replay its pop at the next window."""
    import comp
    PROP_BIRTH.clear()
    PROP_BIRTH["hull"] = 0.0
    held = {"ov": {"kind": "prop", "icon": "truck", "h": 0.09, "persist": "hull",
                   "stage": "hold"},
            "win": (3.0, 6.0), "anchor": (540.0, 900.0),
            "box": (400.0, 760.0, 680.0, 1040.0)}
    fresh = {"ov": {"kind": "prop", "icon": "truck", "h": 0.09},
             "win": (3.0, 6.0), "anchor": (540.0, 900.0),
             "box": (400.0, 760.0, 680.0, 1040.0)}
    cam = lambda lon, lat: (540.0, 900.0)                          # noqa: E731
    fr_h = _blank()
    comp.draw_overlays([held], fr_h, cam, 3.06)
    fr_f = _blank()
    comp.draw_overlays([fresh], fr_f, cam, 3.06)
    hh, hf = _ink_h(fr_h), _ink_h(fr_f)
    # exit scales down at the end of the window
    fr_x = _blank()
    exiting = {"ov": {"kind": "prop", "icon": "truck", "h": 0.09, "persist": "hull",
                      "stage": "exit"},
               "win": (3.0, 3.25), "anchor": (540.0, 900.0),
               "box": (400.0, 760.0, 680.0, 1040.0)}
    comp.draw_overlays([exiting], fr_x, cam, 3.20)
    hx = _ink_h(fr_x)
    ok = hh > hf * 1.12 and hx < hh * 0.95 and hh > 40
    return {"gate": "BORN_ONCE", "ok": bool(ok),
            "held_px": hh, "fresh_pop_px": hf, "exit_px": hx,
            "limit": "persist holds full size; a new prop pops; exit shrinks"}


def gate_fill_ramp():
    """An eased fill is mid-ramp at 25 % of its ease, and frame_plate uses it."""
    import comp
    mid = fill_alpha({"alpha": 1.0, "a": 0.0, "b": 5.0, "ease": 1.0}, 0.25)
    full = fill_alpha({"alpha": 1.0, "a": 0.0, "b": 5.0, "ease": 1.0}, 1.2)
    legacy = fill_alpha({"alpha": 1.0, "a": 0.0, "b": 5.0}, 0.25)
    wired = "fill_alpha" in comp.frame_plate.__code__.co_names
    ok = wired and 0.45 < mid < 0.72 and full > 0.95 and legacy > 0.95
    return {"gate": "FILL_RAMP", "ok": bool(ok), "mid": round(mid, 3),
            "full": round(full, 3), "legacy_at_0.25": round(legacy, 3), "wired": wired,
            "limit": "ease ramps with a cubic; the 0.18 s fade stays the default"}


def gate_number_ease():
    """A counted number is between its ends halfway through, and the draw uses it."""
    import comp
    ov = {"count": [0, 1000], "dur": 1.0, "unit": "km"}
    early = count_text(ov, 0.0, 0.0)
    mid = count_text(ov, 0.2, 0.0)     # cubic ease-out is about halfway here
    late = count_text(ov, 1.2, 0.0)
    wired = "count_text" in comp.draw_overlays.__code__.co_names

    def _n(s):
        return int("".join(ch for ch in s if ch.isdigit()) or 0)

    ok = wired and _n(early) < 50 and 400 < _n(mid) < 650 and _n(late) >= 990
    return {"gate": "NUMBER_EASE", "ok": bool(ok), "early": early, "mid": mid,
            "late": late, "wired": wired,
            "limit": "count eases from the start value to the end value"}


def gate_hull_offshore():
    """A hull dropped inland is moved to water; a mid-ocean point stays put."""
    inland = nudge_sea(-70.65, -33.45)          # Santiago
    ocean = nudge_sea(-90.0, -33.0)             # Pacific
    ok = (not on_land(*inland)) and (not on_land(-90.0, -33.0)) \
        and abs(ocean[0] + 90.0) < 0.05 and abs(ocean[1] + 33.0) < 0.05 \
        and on_land(-70.65, -33.45)
    return {"gate": "HULL_OFFSHORE", "ok": bool(ok),
            "santiago_to": [round(inland[0], 3), round(inland[1], 3)],
            "ocean_stays": [round(ocean[0], 3), round(ocean[1], 3)],
            "limit": "maritime props leave land; open water is not moved"}


def gate_transplant():
    """The two control points of a transplanted ring land on their targets."""
    ring = [[0.0, 0.0], [10.0, 0.0], [10.0, 4.0], [0.0, 4.0], [0.0, 0.0]]
    src_a, src_b = [0.0, 0.0], [10.0, 0.0]
    dst_a, dst_b = [-0.12, 51.5], [44.4, 33.3]
    out = transplant_rings([ring], src_a, dst_a, src_b, dst_b)
    a, b = out[0][0], out[0][1]
    ok = abs(a[0] - dst_a[0]) < 0.15 and abs(a[1] - dst_a[1]) < 0.15 \
        and abs(b[0] - dst_b[0]) < 0.2 and abs(b[1] - dst_b[1]) < 0.2
    return {"gate": "TRANSPLANT", "ok": bool(ok and len(out[0]) == 5),
            "a": a, "b": b,
            "limit": "a transplanted shape's control points land on the targets"}


def gate_line_clear():
    """A station label steps off a box that already owns that spot."""
    blocked = (80.0, 40.0, 220.0, 120.0)
    cx, cy = place_off_line(150.0, 80.0, 0.0, -1.0, 90.0, 36.0, [blocked], gap=8,
                            frame=(1080, 1920))
    box = (cx - 45, cy - 18, cx + 45, cy + 18)
    ov = _overlap(box, blocked)
    ok = ov < 0.08
    return {"gate": "LINE_CLEAR", "ok": bool(ok), "overlap": round(ov, 3),
            "at": [round(cx, 1), round(cy, 1)],
            "limit": "line labels clear boxes already claimed by type"}
