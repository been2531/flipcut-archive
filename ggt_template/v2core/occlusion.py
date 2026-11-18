"""One occlusion solver for type, arrows, props and the caption.

Every text box, number, arrow, prop and the caption band is an obstacle.
Anything that can move is repositioned or rerouted so text never shares pixels
with a stroke or a prop, and so a caption never covers a subject small enough
to frame around (an island, not a full-frame country fill). When no caption
band is clear, the camera looks slightly south and the subject rises.

`gate_occlusion` rasterises those masks. It fails on any real overlap between
text and graphics, or between the caption and a framable subject.
`gate_contrast` requires a solid plate behind a number that sits on a hatch,
at a contrast ratio of at least 4.5 against the ink.
"""
from __future__ import annotations

import math

import gv2
from PIL import Image, ImageDraw

W, H = gv2.W, gv2.H
S = 4                          # mask pixels; one cell is 4 screen px
TEXT = {"number", "label", "display", "chip", "capital", "wordmark"}
PROPS = {"prop", "beacon", "thumb", "flag_card", "emblem", "rider", "crowd", "magnifier"}
LINES = {"measure", "border", "route"}
PLATE = (12, 16, 22)           # the solid plate behind a number on a hatch
INK = (255, 255, 255)
# A full-frame country fill is the map itself. The caption may sit on it.
# A subject smaller than this share of the frame can be framed clear of the band.
SUBJECT_MAX = 0.62
# Mask pixels. 4 cells is 64 screen px²: a corner touch, not a real collision.
HIT_MIN = 4
CAP_YS = (0.714, 0.86, 0.92, 0.62, 0.52, 0.42, 0.32)


def _core(box, frac=0.5):
    """The visible heart of a prop box. The layout box is padded for the planner
    and is larger than the sprite, so using it whole reports a label beside a
    lighthouse as a collision."""
    cx = (box[0] + box[2]) / 2
    cy = (box[1] + box[3]) / 2
    w = (box[2] - box[0]) * frac / 2
    h = (box[3] - box[1]) * frac / 2
    return (cx - w, cy - h, cx + w, cy + h)


def _on(box):
    if not box or box[0] < -1e5:
        return False
    return box[2] > 8 and box[0] < W - 8 and box[3] > 8 and box[1] < H - 8


def _area(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    return ix * iy


def _inside(p, box, pad=0.0):
    return box[0] - pad <= p[0] <= box[2] + pad and box[1] - pad <= p[1] <= box[3] + pad


def _seg_hits(a, b, box, pad=10.0):
    n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 10))
    for i in range(n + 1):
        u = i / n
        if _inside((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u), box, pad):
            return True
    return False


def _hits_any(box, boxes):
    return any(_area(box, b) > 0 for b in boxes)


def _live(tb, ov, t):
    a = tb["t0"] + float(ov.get("a", 0))
    b = tb["t0"] + float(ov.get("b", tb["t1"] - tb["t0"]))
    return a - 1e-6 <= t <= b + 1e-6


def subject_rings(story, tl, t):
    """Rings of fills and splits that are on screen at t."""
    rings = []
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        for f in ((b.get("plate") or {}).get("fills") or []):
            if _live(tb, f, t) and f.get("region"):
                rings.extend(gv2.region_rings(f["region"]))
        for ov in b.get("overlays") or []:
            if ov.get("kind") == "split" and _live(tb, ov, t) and ov.get("region"):
                rings.extend(gv2.region_rings(ov["region"]))
    return rings


def _screen_rings(cam, rings):
    out = []
    for ring in rings:
        if len(ring) < 4:
            continue
        step = max(1, len(ring) // 180)
        pts = [cam(float(x), float(y)) for x, y in ring[::step]]
        if pts and pts[0] != pts[-1]:
            pts.append(pts[0])
        out.append(pts)
    return out


def _subject_small(screen_rings):
    """A subject we can frame around, rather than a country that fills the shot."""
    if not screen_rings:
        return False
    xs = [p[0] for r in screen_rings for p in r]
    ys = [p[1] for r in screen_rings for p in r]
    if not xs:
        return False
    share = (max(xs) - min(xs)) * (max(ys) - min(ys)) / (W * H)
    return share < SUBJECT_MAX


def _blank():
    return Image.new("L", (W // S, H // S), 0)


def _stamp_box(im, box):
    if not box:
        return
    ImageDraw.Draw(im).rectangle(
        [box[0] / S, box[1] / S, box[2] / S, box[3] / S], fill=255)


def _stamp_line(im, pts, width):
    if len(pts) < 2:
        return
    ImageDraw.Draw(im).line([(p[0] / S, p[1] / S) for p in pts], fill=255,
                            width=max(2, int(width / S)))


def _stamp_poly(im, pts):
    if len(pts) < 3:
        return
    ImageDraw.Draw(im).polygon([(p[0] / S, p[1] / S) for p in pts], fill=255)


def _count(a, b):
    import numpy as np
    return int(((np.asarray(a) > 0) & (np.asarray(b) > 0)).sum())


def caption_box_at(tl, t, y):
    import comp
    c = comp.active_caption(tl, t)
    if not c or not (c.get("cap") or "").strip():
        return None
    spr = comp.caption_spr(c["cap"].strip(), gv2.CAPTION_FS)
    hw, hh = spr.width / 2.0, spr.height / 2.0
    return (W / 2 - hw, y - hh, W / 2 + hw, y + hh)


def line_pts(it, cam):
    if it.get("screen_pts"):
        return list(it["screen_pts"])
    ov = it["ov"]
    raw = ov.get("pts") or []
    return [cam(float(p[0]), float(p[1])) for p in raw]


def _label_box(pts, text):
    """Rough box for a measure's riding label, beside the middle of the line."""
    if len(pts) < 2 or not text:
        return None
    a, b = pts[0], pts[-1]
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    mx = sum(p[0] for p in pts) / len(pts)
    my = sum(p[1] for p in pts) / len(pts)
    w, h = max(48.0, len(str(text)) * 22.0), 36.0
    off = h * 0.9
    cx = mx - math.sin(ang) * off
    cy = my + math.cos(ang) * off
    return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), (cx, cy), ang, (w, h)


def raster_hits(items, cam, cap_box, screen_rings, small):
    """Mask overlap. Returns a dict of counts; empty means the frame is clear."""
    text, graphic, subject = _blank(), _blank(), _blank()
    for it in items:
        kind = it["ov"].get("kind")
        if kind in TEXT and _on(it.get("box")):
            _stamp_box(text, it["box"])
        elif kind in PROPS and _on(it.get("box")):
            _stamp_box(graphic, it["box"] if kind == "magnifier" else _core(it["box"]))
        elif kind in LINES:
            _stamp_line(graphic, line_pts(it, cam), 10)
            if kind == "measure" and it["ov"].get("text"):
                # the riding word is part of the arrow: it may not land on
                # another text box. Stamp the cleared position when we have one.
                w = max(48.0, len(str(it["ov"]["text"])) * 22.0)
                h = 40.0
                if it.get("label_at"):
                    x, y = it["label_at"]
                    _stamp_box(graphic, (x - w / 2, y - h / 2, x + w / 2, y + h / 2))
                else:
                    lab = _label_box(line_pts(it, cam), it["ov"].get("text"))
                    if lab:
                        _stamp_box(graphic, lab[0])
    if cap_box:
        _stamp_box(text, cap_box)
    if small:
        for ring in screen_rings:
            _stamp_poly(subject, ring)
    hits = {}
    n_tg = _count(text, graphic)
    if n_tg >= HIT_MIN:
        hits["text_x_graphic"] = n_tg
    if cap_box and small:
        cap = _blank()
        _stamp_box(cap, cap_box)
        n_cs = _count(cap, subject)
        if n_cs >= HIT_MIN:
            hits["caption_x_subject"] = n_cs
        n_cg = _count(cap, graphic)
        if n_cg >= HIT_MIN:
            hits["caption_x_graphic"] = n_cg
    return hits


def _best_caption(tl, t, text_boxes, graphic_pts, screen_rings, small, prop_boxes=()):
    """The caption band with the least overlap. Default band wins ties."""
    best = None
    for frac in CAP_YS:
        y = frac * H
        box = caption_box_at(tl, t, y)
        if box is None:
            return gv2.CAPTION_Y, None
        if box[1] < 8 or box[3] > H - 8:
            continue
        score = 0
        for tb in list(text_boxes) + list(prop_boxes):
            score += _area(box, tb)
        if small:
            sub = _blank()
            _stamp_box(sub, box)
            field = _blank()
            for ring in screen_rings:
                _stamp_poly(field, ring)
            score += _count(sub, field) * 40
        for pts in graphic_pts:
            if any(_seg_hits(a, b, box, pad=6) for a, b in zip(pts, pts[1:])):
                score += 8000
        # prefer the authored band when nothing is wrong
        key = (score > 0, score, abs(y - gv2.CAPTION_Y))
        if best is None or key < best[0]:
            best = (key, y, box)
    if best is None:
        return gv2.CAPTION_Y, caption_box_at(tl, t, gv2.CAPTION_Y)
    return best[1], best[2]


def reframe(cam, screen_rings):
    """Look south so a subject that sinks into the caption band rises above it."""
    ys = [p[1] for r in screen_rings for p in r]
    if not ys:
        return None
    bottom = max(ys)
    target = 0.78 * H
    if bottom < target + 8:
        return None
    dy = bottom - target
    dlat = -dy * float(cam.hd) / H
    dlat = max(-0.40 * float(cam.hd), min(0.40 * float(cam.hd), dlat))
    if abs(dlat) < 0.004:
        return None
    return gv2.Cam(float(cam.lon), float(cam.lat) + dlat, float(cam.hd))


def _corner(a, b, box, boxes):
    """A point outside `box` such that both legs miss every obstacle."""
    pad = 22
    corners = [(box[0] - pad, box[1] - pad), (box[2] + pad, box[1] - pad),
               (box[0] - pad, box[3] + pad), (box[2] + pad, box[3] + pad)]
    best = None
    for c in corners:
        if any(_seg_hits(a, c, ob, pad=16) or _seg_hits(c, b, ob, pad=16) for ob in boxes):
            continue
        dist = math.hypot(c[0] - a[0], c[1] - a[1]) + math.hypot(b[0] - c[0], b[1] - c[1])
        if best is None or dist < best[0]:
            best = (dist, c)
    return None if best is None else best[1]


def _shorten(a, b, boxes):
    """The furthest point from `a` toward `b` whose segment still misses type."""
    n = max(8, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 14))
    last = a
    for i in range(1, n + 1):
        u = i / n
        cand = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
        if any(_inside(cand, box, 18) for box in boxes):
            return last
        last = cand
    return b


def reroute(pts, boxes):
    """A polyline that reaches toward the same ends without crossing `boxes`.

    It first tries to step around a box, then shortens the end that is buried
    in type so the arrow stops at the type instead of running through it.
    """
    if len(pts) < 2 or not boxes:
        return [tuple(p) for p in pts]
    pts = [tuple(p) for p in pts]
    # Drop vertices that sit inside type. A border vertex in the caption band
    # otherwise anchors a segment the shorten step cannot pull free.
    kept = [p for p in pts if not any(_inside(p, b, 8) for b in boxes)]
    if len(kept) >= 2:
        pts = kept
    for _ in range(8):
        changed = False
        out = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            hit = next((box for box in boxes if _seg_hits(a, b, box, pad=16)), None)
            if hit is None:
                out.append(b)
                continue
            changed = True
            mid = _corner(a, b, hit, boxes)
            if mid is not None:
                out.append(mid)
                out.append(b)
                continue
            # Stop the stroke where it meets the type, instead of running through it.
            clipped = _shorten(a, b, boxes)
            if math.hypot(clipped[0] - a[0], clipped[1] - a[1]) > 16:
                out.append(clipped)
            break
        pts = out
        if not changed or len(pts) < 2:
            break
    return pts if len(pts) >= 2 else [tuple(p) for p in pts]


def _clear_label(pts, text, boxes, size=None):
    """Put the riding label beside a part of the line that misses `boxes`.

    `size` is the footprint the reading is *painted* at. A vertical span rotates
    the reading 90°, so its box is ~50 x 200 px and not the 200 x 40 the old
    estimate assumed — chile's `4,270 km` was "clear" of everything by that
    estimate while it was printed straight through the `LOOOONG` glyphs.
    """
    if len(pts) < 2 or not text:
        return None
    a, b = pts[0], pts[-1]
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    if size:
        w, h = float(size[0]), float(size[1])
    else:
        w, h = max(48.0, len(str(text)) * 22.0), 40.0
    thin = min(w, h)
    best = None
    for u in (0.5, 0.42, 0.58, 0.34, 0.66, 0.26, 0.74):
        mx = a[0] + (b[0] - a[0]) * u
        my = a[1] + (b[1] - a[1]) * u
        for sgn in (1, -1):
            for off in (thin * 0.5 + 16.0, thin + 22.0, thin * 1.7):
                x = mx - math.sin(ang) * off * sgn
                y = my + math.cos(ang) * off * sgn
                box = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
                if box[0] < 4 or box[2] > W - 4 or box[1] < 4 or box[3] > H - 4:
                    continue
                if any(_area(box, ob) > 0 for ob in boxes):
                    continue
                key = abs(u - 0.45)
                if best is None or key < best[0]:
                    best = (key, (x, y))
    if best:
        return best[1]
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def _region_poly(region, cam):
    if not region:
        return None
    from shapely.geometry import Polygon
    best = None
    for ring in gv2.region_rings(region):
        if len(ring) < 4:
            continue
        pts = [cam(float(x), float(y)) for x, y in ring]
        try:
            g = Polygon(pts).buffer(0)
        except Exception:                                     # noqa: BLE001
            continue
        if best is None or g.area > best.area:
            best = g
    return best


def nudge(box, obstacles, poly, lines=()):
    """Nearest place the same-sized box misses `obstacles` and `lines`."""
    from shapely.geometry import Point
    w, h = box[2] - box[0], box[3] - box[1]
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2

    def on_line(nb):
        return any(_seg_hits(a, b, nb, pad=12) for pts in lines for a, b in zip(pts, pts[1:]))

    if not _hits_any(box, obstacles) and not on_line(box):
        return box

    def ok(nb):
        if nb[0] < 10 or nb[2] > W - 10 or nb[1] < 10 or nb[3] > H - 10:
            return False
        if poly is not None and not poly.contains(Point((nb[0] + nb[2]) / 2, (nb[1] + nb[3]) / 2)):
            return False
        return not _hits_any(nb, obstacles) and not on_line(nb)

    for rad in range(28, 340, 28):
        for k in range(16):
            ang = k / 16 * 2 * math.pi
            nx, ny = cx + math.cos(ang) * rad, cy + math.sin(ang) * rad
            nb = (nx - w / 2, ny - h / 2, nx + w / 2, ny + h / 2)
            if ok(nb):
                return nb
    return box


def _busy(story, tl, t):
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        for f in ((b.get("plate") or {}).get("fills") or []):
            if _live(tb, f, t):
                return True
        for ov in b.get("overlays") or []:
            if ov.get("kind") in ("split",) and _live(tb, ov, t):
                return True
    return False


def apply(items, cam, story, tl, t, allow_reframe=True):
    """Move what can move. Returns (cam, caption_y, reframed).

    `reframed` means the caller should rebuild the layout on the returned
    camera and call again with allow_reframe=False.
    """
    rings = subject_rings(story, tl, t)
    screen = _screen_rings(cam, rings)
    small = _subject_small(screen)
    texts = [it for it in items if it["ov"].get("kind") in TEXT and _on(it.get("box"))]
    lines = [it for it in items if it["ov"].get("kind") in LINES]
    props = [it for it in items if it["ov"].get("kind") in PROPS and _on(it.get("box"))]
    graphic_pts = [line_pts(it, cam) for it in lines]
    text_boxes = [it["box"] for it in texts]
    cap_y, cap_box = _best_caption(tl, t, text_boxes, graphic_pts, screen, small,
                                   [pr["box"] for pr in props])
    if allow_reframe and small and cap_box is not None:
        sub = _blank()
        _stamp_box(sub, cap_box)
        field = _blank()
        for ring in screen:
            _stamp_poly(field, ring)
        if _count(sub, field) >= HIT_MIN:
            moved = reframe(cam, screen)
            if moved is not None:
                return moved, None, True
    obstacles = list(text_boxes)
    if cap_box:
        obstacles.append(cap_box)
    # bent type (`LOOOONG`) is ink on the frame even though it is not a placed
    # text box; the measure's reading has to step around it too
    glyphs = []
    for it in items:
        if (it["ov"].get("kind") == "pathtext"):
            try:
                import craft
                glyphs.extend(craft.pathtext_boxes(it["ov"], cam))
            except Exception:                                     # noqa: BLE001
                pass
    for it in lines:
        raw = line_pts(it, cam)
        sp = reroute(raw, obstacles)
        # a reroute that clipped the stroke down to one vertex is not a line any
        # more: the painter ignores it (draw_measure needs two points) and the
        # reading was then placed against nothing (chile's vertical 4,270 km
        # span crosses the caption band, so its reroute collapsed and the
        # reading fell back to the midpoint, on top of the LOOOONG glyphs)
        it["screen_pts"] = sp
        # what the painter will actually stroke (`draw_measure` ignores a
        # reroute shorter than two points); the reading is placed against that
        drawn = sp if len(sp) >= 2 else [tuple(p) for p in raw]
        it["_drawn"] = [tuple(p) for p in drawn]
        if it["ov"].get("kind") == "measure" and it["ov"].get("text"):
            if it.get("label_lock"):
                # one seat for the whole life (comp._MEASURE_LOCK): this pass
                # must not move the reading to another slot for a single frame
                try:
                    import comp as _comp
                    lock = it["label_lock"]
                    _rot, _cx, _cy = _comp._lock_center(
                        it["ov"], cam, lock, _comp._measure_rot(it["ov"], float(lock.get("ang") or 0.0)))
                    it["label_at"] = (_cx, _cy)
                except Exception:                                 # noqa: BLE001
                    it["label_at"] = None
                continue
            size = None
            try:
                import comp as _comp
                rot, _cx, _cy = _comp._measure_label(it["ov"], drawn)
                size = (rot.width, rot.height)
            except Exception:                                     # noqa: BLE001
                size = None
            it["label_at"] = _clear_label(drawn, it["ov"].get("text"),
                                          list(text_boxes) + list(glyphs), size=size)
    # text that a reroute could not clear (a line with nowhere to go)
    fresh_lines = [it["screen_pts"] for it in lines]
    for it in texts:
        blockers = []
        if cap_box:
            blockers.append(cap_box)
        crossed = False
        for pts in fresh_lines:
            # 8 px of air, the same margin the planner and the OCCLUSION gate
            # give a stroke (hw + box): a name 2 px off the hero line reads as
            # sitting on it, and the runtime nudge used to leave it there
            if any(_seg_hits(a, b, it["box"], pad=8.0) for a, b in zip(pts, pts[1:])):
                crossed = True
                break
        for other in texts:
            if other is not it:
                blockers.append(other["box"])
        for pr in props:
            box = pr["box"] if pr["ov"].get("kind") == "magnifier" else _core(pr["box"])
            blockers.append(box)
        if crossed:
            blockers.append(it["box"])
        if blockers and _hits_any(it["box"], blockers):
            poly = _region_poly(it["ov"].get("region"), cam) if it["ov"].get("kind") == "number" else None
            nb = nudge(it["box"], blockers, poly, fresh_lines)
            it["box"] = nb
            it["anchor"] = ((nb[0] + nb[2]) / 2, (nb[1] + nb[3]) / 2)
    # props off the (possibly moved) text and the caption
    settled = [it["box"] for it in texts]
    if cap_box:
        settled.append(cap_box)
    for pr in props:
        if _hits_any(pr["box"], settled):
            nb = nudge(pr["box"], settled, None)
            pr["box"] = nb
            pr["anchor"] = ((nb[0] + nb[2]) / 2, (nb[1] + nb[3]) / 2)
    moved_boxes = [it["box"] for it in texts]
    if cap_box:
        moved_boxes.append(cap_box)
    for it in lines:
        if it["ov"].get("kind") == "measure" and it["ov"].get("text"):
            # the reading is re-cleared once the type has settled, against the
            # same obstacles (moved type, bent glyphs) and at the footprint it
            # is painted at; the old call re-placed it with the 200x40 estimate
            # and no glyph boxes, which is how it went back onto `LOOOONG`
            drawn2 = it.get("_drawn") or []
            size2 = None
            try:
                import comp as _comp2
                rot2, _x2, _y2 = _comp2._measure_label(it["ov"], drawn2)
                size2 = (rot2.width, rot2.height)
            except Exception:                                     # noqa: BLE001
                size2 = None
            it["label_at"] = _clear_label(drawn2, it["ov"].get("text"),
                                          list(moved_boxes) + list(glyphs), size=size2)
    if _busy(story, tl, t):
        for it in items:
            if it["ov"].get("kind") == "number":
                it["plate"] = True
    return cam, cap_y, False


def resolve(story, tl, cam_obj, t, solve=True):
    """Layout one frame and, when `solve` is set, clear it. Returns the pieces
    the gate and the renderer both use."""
    import comp
    comp.ensure_plan(story, tl, cam_obj)
    cam = cam_obj.at(t)
    items = comp.collect(story, tl, cam, t)
    comp.layout(items, cam, t)
    cap_y = gv2.CAPTION_Y
    if solve:
        cam2, cap_y, again = apply(items, cam, story, tl, t, allow_reframe=True)
        if again:
            cam = cam2
            items = comp.collect(story, tl, cam, t)
            comp.layout(items, cam, t)
            cam, cap_y, _ = apply(items, cam, story, tl, t, allow_reframe=False)
        if cap_y is None:
            cap_y = gv2.CAPTION_Y
    rings = subject_rings(story, tl, t)
    screen = _screen_rings(cam, rings)
    cap_box = caption_box_at(tl, t, cap_y)
    hits = raster_hits(items, cam, cap_box, screen, _subject_small(screen))
    return cam, items, cap_y, hits


def rel_lum(rgb):
    def f(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (f(rgb[0]), f(rgb[1]), f(rgb[2]))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a, b):
    L1, L2 = rel_lum(a), rel_lum(b)
    return (max(L1, L2) + 0.05) / (min(L1, L2) + 0.05)


def paint_plate(fr, x, y, w, h, al=1.0):
    """Solid dark plate behind a numeral so a hatch cannot show through it."""
    pad = 10
    d = ImageDraw.Draw(fr)
    box = [x - w / 2 - pad, y - h / 2 - pad * 0.45, x + w / 2 + pad, y + h / 2 + pad * 0.45]
    d.rounded_rectangle(box, radius=18, fill=PLATE + (int(242 * al),))
    return box


def _swatch():
    """White ink on a red hatch, then the same ink on the plate. Ratios."""
    # The Cyprus south fill is a bright blue. White type on it is under 4.5:1.
    im = Image.new("RGBA", (220, 140), (210, 220, 235, 255))
    bare_px = im.getpixel((8, 8))[:3]
    d = ImageDraw.Draw(im)
    for i in range(-8, 28):
        d.line([(0, i * 10), (220, i * 10 + 70)], fill=(196, 69, 60, 255), width=4)
    paint_plate(im, 110, 70, 70, 48, al=1.0)
    plated_px = im.getpixel((110, 70))[:3]
    return contrast_ratio(INK, bare_px), contrast_ratio(INK, plated_px)


def mask_audit(story, tl, cam_obj):
    """Raster check used by the solver. The registered gate is qc_stage.OCCLUSION."""
    bad = []
    t = 0.5
    total = float(tl.get("total") or 0)
    while t < total - 0.05:
        _cam, _items, _y, hits = resolve(story, tl, cam_obj, t, solve=True)
        if hits:
            bad.append({"t": round(t, 1), **hits})
        t += 1.0
    return bad


def gate_contrast(story, tl, cam_obj):
    """A number on a hatch sits on a plate whose contrast against the ink is >= 4.5."""
    bare, plated = _swatch()
    misses = []
    t = 0.8
    total = float(tl.get("total") or 0)
    while t < total - 0.05 and len(misses) < 4:
        if _busy(story, tl, t):
            _cam, items, _y, _hits = resolve(story, tl, cam_obj, t, solve=True)
            for it in items:
                if it["ov"].get("kind") == "number" and not it.get("plate"):
                    misses.append(round(t, 1))
                    break
        t += 2.0
    ok = bare < 4.5 and plated >= 4.5 and not misses
    return {"gate": "CONTRAST_RATIO", "ok": bool(ok),
            "bare_on_hatch": round(bare, 2), "on_plate": round(plated, 2),
            "unplated": misses,
            "limit": "white ink on the number plate is >= 4.5:1, and the hatch alone is not"}


def unsolved_hits(story, tl, cam_obj, times):
    """The overlap the gate would report with the solver turned off."""
    out = []
    for t in times:
        _cam, _items, _y, hits = resolve(story, tl, cam_obj, t, solve=False)
        out.append({"t": t, "hits": hits})
    return out
