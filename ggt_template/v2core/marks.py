"""Map marks the reference shorts use and v2 did not have.

Each one is a story field, not an episode hack:

* `plate.fills[].hatch` — diagonal stripes inside the region, plus an optional
  `rim` colour that glows around the coast (Spain's orange hatch).
* `timer` — a stopwatch chip. `to` / `frm` count with the same ease as a
  number, `unit` is the suffix (`H`, ` sec`). `geo` grows a stem from the chip
  down to that point (the green `19H` over the airliner).
* `pin` — a map pin at `geo`, with an optional `text` under it.
* `measure.caliper` — a bracket across a channel, `text` over `sub`
  (1.16 mi over 1.87 km), not a label rotated onto the span.
* `ban` — an icon (a bridge) with a red circle-slash drawn over it.
* `ring` — a dashed circle around `geo`. `r` is degrees of latitude.
  `text` is set along the lower arc.
* `flag_ring` — `flags` spaced around `geo` at `r` degrees. They light in
  order. `center` is a flag drawn on the middle.
* `ballot` — rows `{text, check}` reveal, the tick drawing on after the box.
* `prop.icon = "sail"` — a drawn sailing ship (hull, masts, sails). There is
  no galleon bake in the prop catalogue, and a Fluent sailboat is not a map
  prop. This sprite is ours.

`draw_mark` is what the compositor calls. The QC gates paint through that
same function.
"""
from __future__ import annotations

import math

KINDS = {"pin", "timer", "ban", "ring", "flag_ring", "ballot", "card"}

_SAIL = {}
_FLAG = {}


def _ease(u):
    u = min(1.0, max(0.0, u))
    return 1.0 - (1.0 - u) ** 3


def timer_text(ov, t, a):
    """The chip's reading at t. Climbs from `frm` to `to`."""
    frm = float(ov.get("frm", 0))
    to = float(ov.get("to", frm))
    dur = float(ov.get("dur", 0.9))
    born = float(ov["born"]) if ov.get("born") is not None else a
    u = _ease((t - born) / max(0.05, dur))
    v = frm + (to - frm) * u
    unit = str(ov.get("unit", ""))
    if ov.get("decimals"):
        body = f"{v:.1f}"
    else:
        body = str(int(round(v)))
    return body + unit


def ballot_checked(ov, t, a):
    """True once the tick has drawn. The box is up earlier."""
    dur = float(ov.get("dur", 0.8))
    u = _ease((t - a) / max(0.05, dur))
    return u > 0.62


def flag_ring_xy(ov, cam):
    """Screen centres of the surrounding flags, in order."""
    flags = ov.get("flags") or []
    lon, lat = [float(v) for v in ov["geo"]]
    r = float(ov.get("r", 0.15))
    out = []
    n = max(1, len(flags))
    for i in range(n):
        ang = -math.pi / 2 + i * (2 * math.pi / n)
        # latitude radius, longitude squeezed by cos(lat)
        dlat = r * math.sin(ang)
        dlon = r * math.cos(ang) / max(0.3, math.cos(math.radians(lat)))
        out.append(cam(lon + dlon, lat + dlat))
    return out


def hatch_overlay(size, polygon, spec, alpha):
    """Diagonal stripes clipped to `polygon`, as an RGBA image of `size`."""
    from PIL import Image, ImageDraw
    w, h = size
    gap = int(spec.get("gap", 14) if isinstance(spec, dict) else 14)
    ang = float(spec.get("ang", -32) if isinstance(spec, dict) else -32)
    width = int(spec.get("w", 3) if isinstance(spec, dict) else 3)
    col = spec.get("col", (255, 236, 210)) if isinstance(spec, dict) else (255, 236, 210)
    if isinstance(col, str):
        col = tuple(int(col.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(polygon, fill=255)
    stripes = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(stripes)
    rad = math.radians(ang)
    dx, dy = math.cos(rad), math.sin(rad)
    # lines across the box, spaced along the perpendicular
    px, py = -dy, dx
    span = w + h
    n = int(span / max(4, gap)) + 4
    a = int(min(255, 210 * alpha))
    for i in range(-2, n):
        cx = (i * gap)
        x0 = cx - px * span
        y0 = -py * span
        x1 = cx + px * span
        y1 = py * span
        # shift so the family covers the rect
        x0 += dy * h * 0.5
        y0 += -dx * h * 0.5
        x1 += dy * h * 0.5
        y1 += -dx * h * 0.5
        d.line([(x0, y0), (x1, y1)], fill=tuple(col) + (a,), width=width)
    from PIL import ImageChops
    stripes.putalpha(ImageChops.multiply(stripes.getchannel("A"), mask))
    return stripes


def sail_sprite(h_px):
    """A side-on sailing ship: hull, two masts, sails. Cached by height."""
    from PIL import Image, ImageDraw
    h = max(48, int(h_px))
    hit = _SAIL.get(h)
    if hit is not None:
        return hit
    w = int(h * 1.55)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # hull
    d.polygon([(int(w * 0.08), int(h * 0.72)), (int(w * 0.88), int(h * 0.70)),
               (int(w * 0.78), int(h * 0.88)), (int(w * 0.16), int(h * 0.90))],
              fill=(92, 58, 36, 255))
    d.polygon([(int(w * 0.16), int(h * 0.74)), (int(w * 0.80), int(h * 0.73)),
               (int(w * 0.74), int(h * 0.80)), (int(w * 0.20), int(h * 0.81))],
              fill=(140, 92, 52, 255))
    # masts
    for mx in (0.38, 0.62):
        d.line([(int(w * mx), int(h * 0.78)), (int(w * mx), int(h * 0.10))],
               fill=(70, 48, 32, 255), width=max(2, h // 40))
    # sails
    d.polygon([(int(w * 0.40), int(h * 0.16)), (int(w * 0.72), int(h * 0.30)),
               (int(w * 0.40), int(h * 0.46))], fill=(236, 228, 208, 255))
    d.polygon([(int(w * 0.16), int(h * 0.28)), (int(w * 0.36), int(h * 0.22)),
               (int(w * 0.36), int(h * 0.52))], fill=(214, 206, 186, 255))
    d.polygon([(int(w * 0.64), int(h * 0.18)), (int(w * 0.86), int(h * 0.34)),
               (int(w * 0.64), int(h * 0.42))], fill=(244, 240, 228, 255))
    # pennant
    d.polygon([(int(w * 0.62), int(h * 0.10)), (int(w * 0.74), int(h * 0.14)),
               (int(w * 0.62), int(h * 0.18))], fill=(190, 40, 36, 255))
    _SAIL[h] = im
    return im


def _flag(code, h):
    from PIL import Image
    key = (code, int(h))
    hit = _FLAG.get(key)
    if hit is not None:
        return hit
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "assets" / "flags3d" / f"{code.upper()}.png"
    if not root.is_file():
        im = Image.new("RGBA", (int(h * 1.5), int(h)), (180, 40, 40, 255))
    else:
        im = Image.open(root).convert("RGBA")
        im = im.resize((max(1, int(h * im.width / im.height)), int(h)), Image.LANCZOS)
    # white rim, like the reference flag cards
    pad = max(3, int(h * 0.06))
    out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    from PIL import ImageDraw, ImageFilter
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([pad, pad + 3, pad + im.width, pad + im.height + 3], fill=(0, 0, 0, 110))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3)))
    ImageDraw.Draw(out).rectangle([pad - 2, pad - 2, pad + im.width + 2, pad + im.height + 2],
                                  fill=(255, 255, 255, 255))
    out.alpha_composite(im, (pad, pad))
    _FLAG[key] = out
    return out


def _paste(fr, spr, x, y, al=1.0):
    import comp
    comp.paste(fr, spr, x, y, al=al)


def draw_mark(fr, ov, cam, t, a, b, al):
    """Paint one mark. Returns how many layers it added."""
    kind = ov.get("kind")
    if kind == "pin":
        return _pin(fr, ov, cam, al)
    if kind == "timer":
        return _timer(fr, ov, cam, t, a, al)
    if kind == "ban":
        return _ban(fr, ov, cam, t, a, al)
    if kind == "ring":
        return _ring(fr, ov, cam, t, a, al)
    if kind == "flag_ring":
        return _flag_ring(fr, ov, cam, t, a, al)
    if kind == "ballot":
        return _ballot(fr, ov, cam, t, a, al)
    if kind == "card":
        return _card(fr, ov, t, a, al)
    return 0


def _anchor(ov, cam):
    import comp
    return comp._anchor(ov, cam)


def _pin(fr, ov, cam, al):
    from PIL import Image, ImageDraw
    import comp
    x, y = _anchor(ov, cam)
    col = comp._hex(ov.get("col", (220, 40, 36)))
    h = float(ov.get("h", 0.055)) * comp.H
    lay = Image.new("RGBA", (comp.W, comp.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    r = h * 0.28
    d.ellipse([x - r, y - h * 0.55 - r, x + r, y - h * 0.55 + r], fill=col + (int(250 * al),))
    d.polygon([(x, y), (x - r * 0.7, y - h * 0.55), (x + r * 0.7, y - h * 0.55)],
              fill=col + (int(250 * al),))
    d.ellipse([x - r * 0.38, y - h * 0.55 - r * 0.38, x + r * 0.38, y - h * 0.55 + r * 0.38],
              fill=(255, 255, 255, int(240 * al)))
    fr.alpha_composite(lay)
    if ov.get("text"):
        spr = comp._sprite(str(ov["text"]), int(h * 0.55), (255, 255, 255), "montserrat_bold",
                           0, comp.TWO_TIER, 0.01)
        _paste(fr, spr, x, y + spr.height * 0.35, al)
    return 1


def _timer(fr, ov, cam, t, a, al):
    from PIL import Image, ImageDraw
    import comp
    text = timer_text(ov, t, a)
    fs = int(float(ov.get("size_h", 0.055)) * comp.H)
    col = comp._hex(ov.get("col", (80, 255, 120)))
    spr = comp._sprite(text, fs, (255, 255, 255), "archivo_black", 0, comp.TWO_TIER, -0.02)
    x, y = _anchor(ov, cam)
    # glow chip behind the reading
    pad_x, pad_y = fs * 0.45, fs * 0.28
    lay = Image.new("RGBA", (comp.W, comp.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    box = [x - spr.width / 2 - pad_x, y - spr.height / 2 - pad_y,
           x + spr.width / 2 + pad_x, y + spr.height / 2 + pad_y]
    d.rounded_rectangle(box, radius=int(fs * 0.2), fill=col + (int(70 * al),))
    if ov.get("geo"):
        gx, gy = cam(float(ov["geo"][0]), float(ov["geo"][1]))
        d.line([(x, box[3]), (gx, gy)], fill=col + (int(230 * al),), width=max(3, fs // 14))
    fr.alpha_composite(lay.filter(__import__("PIL").ImageFilter.GaussianBlur(1.2)))
    _paste(fr, spr, x, y, al)
    return 1


def _ban(fr, ov, cam, t, a, al):
    from PIL import Image, ImageDraw
    import comp
    x, y = _anchor(ov, cam)
    R = float(ov.get("r", 0.16)) * comp.W
    # the thing being forbidden, under the slash
    ic = ov.get("icon")
    if ic == "sail":
        spr = sail_sprite(int(R * 1.1))
        _paste(fr, spr, x, y, al)
    elif ic:
        import premium_props
        spr = premium_props.sprite(str(ic), int(R * 1.15), 0)
        if spr is not None:
            _paste(fr, spr, x, y, al)
    # the slash grows across the circle
    u = _ease((t - a) / float(ov.get("dur", 0.35)))
    lay = Image.new("RGBA", (comp.W, comp.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse([x - R, y - R, x + R, y + R], outline=(210, 24, 24, int(240 * al)), width=max(10, int(R * 0.14)))
    if u > 0.05:
        x2 = x - R * 0.72 + (R * 1.44) * u
        y2 = y - R * 0.72 + (R * 1.44) * u
        d.line([(x - R * 0.72, y - R * 0.72), (x2, y2)], fill=(210, 24, 24, int(245 * al)),
               width=max(12, int(R * 0.16)))
    fr.alpha_composite(lay)
    return 1


def _ring_pts(ov, cam, n=72):
    lon, lat = [float(v) for v in ov["geo"]]
    r = float(ov.get("r", 0.08))
    pts = []
    for i in range(n):
        ang = i / n * math.tau
        dlat = r * math.sin(ang)
        dlon = r * math.cos(ang) / max(0.3, math.cos(math.radians(lat)))
        pts.append(cam(lon + dlon, lat + dlat))
    return pts


def _ring(fr, ov, cam, t, a, al):
    from PIL import Image, ImageDraw
    import comp
    pts = _ring_pts(ov, cam)
    u = _ease((t - a) / float(ov.get("dur", 0.8)))
    n = max(8, int(len(pts) * u))
    pts = pts[:n]
    if len(pts) < 4:
        return 0
    col = comp._hex(ov.get("col", (255, 255, 255)))
    lay = Image.new("RGBA", (comp.W, comp.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    dash = ov.get("dash", (14, 10))
    if dash:
        acc = 0.0
        on, off = float(dash[0]), float(dash[1])
        draw = True
        seg = [pts[0]]
        for p, q in zip(pts, pts[1:] + pts[:1]):
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            if draw:
                seg.append(q)
            acc += L
            period = on if draw else off
            if acc >= period:
                if draw and len(seg) > 1:
                    d.line(seg, fill=col + (int(240 * al),), width=5)
                draw = not draw
                acc = 0.0
                seg = [q]
        if draw and len(seg) > 1:
            d.line(seg, fill=col + (int(240 * al),), width=5)
    else:
        d.line(pts + [pts[0]], fill=col + (int(240 * al),), width=5)
    fr.alpha_composite(lay)
    if ov.get("text") and u > 0.7:
        spr = comp._sprite(str(ov["text"]), int(float(ov.get("fs", 36))),
                           comp._hex(ov.get("text_col", (210, 214, 220))),
                           "montserrat_bold", 0, comp.TWO_TIER, 0.02)
        # sit the words on the lower arc
        lon, lat = [float(v) for v in ov["geo"]]
        r = float(ov.get("r", 0.08))
        x, y = cam(lon, lat - r * 0.15)
        _paste(fr, spr, x, y + spr.height * 0.2, al)
    return 1


def _flag_ring(fr, ov, cam, t, a, al):
    import comp
    flags = list(ov.get("flags") or [])
    pts = flag_ring_xy(ov, cam)
    dur = float(ov.get("dur", 1.1))
    u = _ease((t - a) / max(0.05, dur))
    n_on = max(0, int(round(u * len(flags))))
    h = float(ov.get("h", 0.07)) * comp.H
    drawn = 0
    for i, (code, (x, y)) in enumerate(zip(flags, pts)):
        if i >= n_on:
            break
        _paste(fr, _flag(str(code), h), x, y, al)
        drawn += 1
    center = ov.get("center")
    if center and u > 0.35:
        x, y = cam(float(ov["geo"][0]), float(ov["geo"][1]))
        _paste(fr, _flag(str(center), h * 1.25), x, y, al)
        drawn += 1
    if ov.get("text") and u > 0.5:
        spr = comp._sprite(str(ov["text"]), int(float(ov.get("fs", 40))), (255, 255, 255),
                           "playfair_bold", 0, comp.TWO_TIER, -0.01)
        x, y = cam(float(ov["geo"][0]), float(ov["geo"][1]) + float(ov.get("r", 0.15)) * 1.15)
        _paste(fr, spr, x, y - spr.height, al)
    return drawn


def _ballot(fr, ov, cam, t, a, al):
    from PIL import Image, ImageDraw
    import comp
    x, y = _anchor(ov, cam)
    rows = ov.get("rows") or []
    dur = float(ov.get("dur", 0.9))
    u = _ease((t - a) / max(0.05, dur))
    fs = int(float(ov.get("size_h", 0.04)) * comp.H)
    box = fs * 1.15
    gap = fs * 1.7
    top = y - gap * (len(rows) - 1) / 2
    lay = Image.new("RGBA", (comp.W, comp.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    shown = max(1, int(math.ceil(u * len(rows)))) if rows else 0
    for i, row in enumerate(rows[:shown]):
        by = top + i * gap
        bx = x - fs * 3.2
        d.rounded_rectangle([bx, by - box / 2, bx + box, by + box / 2], radius=4,
                            outline=(255, 255, 255, int(240 * al)), width=4)
        if row.get("check") and ballot_checked(ov, t, a):
            # a green tick, not a pre-printed mark
            d.line([(bx + box * 0.18, by), (bx + box * 0.42, by + box * 0.32),
                    (bx + box * 0.86, by - box * 0.28)],
                   fill=(70, 220, 90, int(255 * al)), width=max(4, int(box * 0.16)))
        spr = comp._sprite(str(row.get("text", "")), fs, (255, 255, 255), "montserrat_bold",
                           0, comp.TWO_TIER, 0.02)
        lay.alpha_composite(spr, (int(bx + box + fs * 0.35), int(by - spr.height / 2)))
    fr.alpha_composite(lay)
    if ov.get("text"):
        # the big percentage eases with the same clock
        import stage
        shown_txt = stage.counted_text(dict(ov, count=True, count_dur=dur), t, a) if ov.get("count") else str(ov["text"])
        big = comp._sprite(shown_txt, int(fs * 2.1), (255, 255, 255), "archivo_black", 0, comp.TWO_TIER, -0.02)
        _paste(fr, big, x, top + len(rows) * gap * 0.55 + big.height, al)
    if ov.get("hand"):
        # drops onto the boxes, to the left of the row labels
        hy = (top - fs * 2.2) - (1 - min(1.0, u * 1.3)) * comp.H * 0.38
        _paste(fr, hand_sprite(int(fs * 3.2)), x - fs * 2.4, hy, al)
    return 1


_PLANE = None
_CABIN = None
_HAND = {}


def hand_sprite(h):
    """A shaded hand, palm and four fingers, lit from the upper left."""
    from PIL import Image, ImageDraw
    h = max(80, int(h))
    hit = _HAND.get(h)
    if hit is not None:
        return hit
    w = int(h * 0.72)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    skin = (224, 176, 140, 255)
    shade = (186, 132, 100, 255)
    # palm
    d.rounded_rectangle([int(w * 0.18), int(h * 0.38), int(w * 0.82), int(h * 0.92)],
                        radius=int(w * 0.18), fill=skin)
    d.polygon([(int(w * 0.22), int(h * 0.55)), (int(w * 0.78), int(h * 0.50)),
               (int(w * 0.70), int(h * 0.88))], fill=shade)
    # fingers
    for i, fx in enumerate((0.22, 0.38, 0.54, 0.68)):
        fh = int(h * (0.42 - i * 0.03))
        d.rounded_rectangle([int(w * fx), int(h * 0.08), int(w * fx + w * 0.12), int(h * 0.08) + fh],
                            radius=int(w * 0.05), fill=skin)
        d.rectangle([int(w * fx), int(h * 0.22), int(w * fx + w * 0.12), int(h * 0.22) + 6], fill=shade)
    # thumb
    d.polygon([(int(w * 0.08), int(h * 0.48)), (int(w * 0.28), int(h * 0.40)),
               (int(w * 0.22), int(h * 0.62))], fill=(210, 160, 124, 255))
    # a small white ballot pinched in the fingers
    d.rounded_rectangle([int(w * 0.40), int(h * 0.02), int(w * 0.78), int(h * 0.22)],
                        radius=4, fill=(248, 248, 252, 255))
    d.line([(int(w * 0.48), int(h * 0.08)), (int(w * 0.70), int(h * 0.08))], fill=(180, 60, 50, 255), width=3)
    _HAND[h] = im
    return im


def plane_top(h):
    """Top-down airliner, lit: white fuselage, blue tail, four engines."""
    global _PLANE
    from PIL import Image, ImageDraw
    h = max(200, int(h))
    if _PLANE is not None and _PLANE[0] == h:
        return _PLANE[1]
    w = int(h * 0.92)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w // 2
    # soft shadow under the wing
    d.ellipse([int(w * 0.08), int(h * 0.46), int(w * 0.92), int(h * 0.66)], fill=(0, 0, 0, 40))
    # swept wings, lighter on the left (the lit side)
    d.polygon([(cx, int(h * 0.40)), (int(w * 0.02), int(h * 0.56)),
               (int(w * 0.08), int(h * 0.64)), (cx, int(h * 0.50))], fill=(232, 236, 240, 255))
    d.polygon([(cx, int(h * 0.40)), (int(w * 0.98), int(h * 0.56)),
               (int(w * 0.92), int(h * 0.64)), (cx, int(h * 0.50))], fill=(206, 212, 220, 255))
    # four engine nacelles
    for side, ex in ((-1, 0.16), (-1, 0.30), (1, 0.16), (1, 0.30)):
        x0 = cx + side * int(w * ex)
        d.rounded_rectangle([x0 - 14, int(h * 0.50), x0 + 14, int(h * 0.64)], radius=10,
                            fill=(214, 220, 226, 255))
        d.ellipse([x0 - 12, int(h * 0.49), x0 + 12, int(h * 0.545)], fill=(90, 98, 108, 255))
        d.rectangle([x0 - 8, int(h * 0.56), x0 - 2, int(h * 0.63)], fill=(255, 255, 255, 90))
    # fuselage
    d.rounded_rectangle([cx - int(w * 0.055), int(h * 0.14), cx + int(w * 0.055), int(h * 0.86)],
                        radius=int(w * 0.055), fill=(242, 244, 246, 255))
    d.polygon([(cx - int(w * 0.02), int(h * 0.20)), (cx + int(w * 0.01), int(h * 0.20)),
               (cx + int(w * 0.01), int(h * 0.82))], fill=(255, 255, 255, 70))
    # blue cheatline and tail, the way a top-down jet reads
    d.rectangle([cx - int(w * 0.055), int(h * 0.70), cx + int(w * 0.055), int(h * 0.86)],
                fill=(32, 112, 204, 255))
    d.polygon([(cx - int(w * 0.16), int(h * 0.78)), (cx, int(h * 0.70)),
               (cx, int(h * 0.84)), (cx - int(w * 0.12), int(h * 0.86))], fill=(214, 220, 228, 255))
    d.polygon([(cx + int(w * 0.16), int(h * 0.78)), (cx, int(h * 0.70)),
               (cx, int(h * 0.84)), (cx + int(w * 0.12), int(h * 0.86))], fill=(186, 194, 204, 255))
    # nose
    d.ellipse([cx - int(w * 0.05), int(h * 0.10), cx + int(w * 0.05), int(h * 0.22)],
              fill=(220, 226, 232, 255))
    _PLANE = (h, im)
    return im


def cabin_card():
    """A lit cabin card: seats, windows, two figures. Our own drawing."""
    global _CABIN
    from PIL import Image, ImageDraw
    if _CABIN is not None:
        return _CABIN
    import comp
    W, H = comp.W, comp.H
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # walls, lighter at the top
    for y in range(H):
        u = y / H
        col = (int(236 - 30 * u), int(214 - 24 * u), int(196 - 16 * u), 255)
        d.line([(0, y), (W, y)], fill=col)
    # windows
    for wx in (int(W * 0.08), int(W * 0.78)):
        d.rounded_rectangle([wx, int(H * 0.18), wx + int(W * 0.14), int(H * 0.42)],
                            radius=18, fill=(150, 196, 220, 255))
        d.rounded_rectangle([wx + 8, int(H * 0.20), wx + int(W * 0.14) - 8, int(H * 0.30)],
                            radius=10, fill=(210, 230, 240, 255))
    # seats
    for sx, shade in ((int(W * 0.18), (48, 62, 110)), (int(W * 0.52), (40, 52, 96))):
        d.rounded_rectangle([sx, int(H * 0.48), sx + int(W * 0.30), int(H * 0.86)],
                            radius=22, fill=shade + (255,))
        d.polygon([(sx + 20, int(H * 0.55)), (sx + int(W * 0.26), int(H * 0.52)),
                   (sx + int(W * 0.24), int(H * 0.78))], fill=(30, 40, 78, 255))
    # two figures sitting in the seats. Heads are large enough to read.
    def fig(cx, shirt, vest=None):
        hy = int(H * 0.40)
        d.rounded_rectangle([cx - 100, hy + 130, cx + 100, hy + 460], radius=28, fill=shirt + (255,))
        if vest:
            d.polygon([(cx - 48, hy + 150), (cx + 48, hy + 150),
                       (cx + 36, hy + 400), (cx - 36, hy + 400)], fill=vest + (255,))
        d.ellipse([cx - 78, hy, cx + 78, hy + 156], fill=(236, 198, 164, 255))
        d.pieslice([cx - 78, hy - 6, cx + 78, hy + 120], 200, 340, fill=(70, 48, 36, 255))
        d.ellipse([cx - 28, hy + 62, cx - 8, hy + 84], fill=(40, 36, 32, 255))
        d.ellipse([cx + 10, hy + 62, cx + 30, hy + 84], fill=(40, 36, 32, 255))
        d.arc([cx - 24, hy + 88, cx + 24, hy + 120], 20, 160, fill=(160, 90, 80, 255), width=4)
    fig(int(W * 0.33), (36, 58, 110), (22, 36, 72))
    fig(int(W * 0.66), (224, 146, 58))
    d.rounded_rectangle([int(W * 0.60), int(H * 0.62), int(W * 0.73), int(H * 0.70)],
                        radius=6, fill=(36, 36, 40, 255))
    d.ellipse([int(W * 0.635), int(H * 0.635), int(W * 0.695), int(H * 0.685)], fill=(190, 198, 206, 255))
    _CABIN = im
    return im


def _card(fr, ov, t, a, al):
    import comp
    u = _ease((t - a) / float(ov.get("dur", 0.45)))
    look = str(ov.get("look") or "plane")
    if look == "cabin":
        spr = cabin_card()
        _paste(fr, spr, comp.W / 2, comp.H / 2 + (1 - u) * 40, al * min(1.0, u * 1.4))
        return 1
    h = int(float(ov.get("h", 0.72)) * comp.H)
    spr = plane_top(h)
    y = comp.H * 0.46 + (1 - u) * 30
    _paste(fr, spr, comp.W / 2, y, al)
    return 1

