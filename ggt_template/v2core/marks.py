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

KINDS = {"pin", "timer", "ban", "ring", "flag_ring", "ballot", "card", "elev"}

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
    if kind == "elev":
        return _elev(fr, ov, cam, al)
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
    if ov.get("chip", True):
        d.rounded_rectangle(box, radius=int(fs * 0.2), fill=col + (int(90 * al),))
    if ov.get("to_pos"):
        gx, gy = comp.W * float(ov["to_pos"][0]), comp.H * float(ov["to_pos"][1])
        d.line([(x, y + spr.height * 0.45), (gx, gy)], fill=col + (int(255 * al),), width=max(4, fs // 10))
    elif ov.get("geo"):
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
        shown_txt = str(ov["text"])
        if ov.get("count"):
            import comp
            shown_txt = comp._count_text(dict(ov, count=True, count_dur=dur), t, a)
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
    """Lit 3D hand bake (the tank sun rig), scaled to h."""
    from PIL import Image
    from pathlib import Path
    h = max(80, int(h))
    hit = _HAND.get(h)
    if hit is not None:
        return hit
    src = Image.open(Path(__file__).resolve().parents[1] / "assets" / "props3d" / "hand.png").convert("RGBA")
    w = max(1, int(h * src.width / src.height))
    im = src.resize((w, h), Image.LANCZOS)
    _HAND[h] = im
    return im


def sail_bake(h):
    """Lit 3D sailing ship. Flat sail_sprite is not used on the map."""
    from PIL import Image
    from pathlib import Path
    h = max(48, int(h))
    src = Image.open(Path(__file__).resolve().parents[1] / "assets" / "props3d" / "sail_ship.png").convert("RGBA")
    w = max(1, int(h * src.width / src.height))
    return src.resize((w, h), Image.LANCZOS)


def _illustrated(name):
    """A supplied drawing in assets/illustrated/, or None."""
    from PIL import Image
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "assets" / "illustrated" / name
    if path.is_file():
        return Image.open(path).convert("RGBA")
    return None


def plane_top(h, mark=None):
    """Oblique 3/4 jet for the long-haul opening. The Islander is `islander()`."""
    global _PLANE
    from PIL import Image, ImageDraw, ImageFont
    from pathlib import Path
    h = max(200, int(h))
    key = ("obl", h, mark or "")
    if _PLANE is not None and _PLANE[0] == key:
        return _PLANE[1]
    drawn = Image.open(Path(__file__).resolve().parents[1] / "assets" / "props3d" / "airliner_obl.png").convert("RGBA")
    im = drawn.copy()
    if mark:
        font_path = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "ArchivoBlack-Regular.ttf"
        font = ImageFont.truetype(str(font_path), max(18, im.width // 18))
        word = Image.new("RGBA", im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(word)
        d.text((im.width * 0.42, im.height * 0.48), str(mark), font=font, fill=(220, 32, 36, 255))
        word = word.rotate(18, resample=Image.BICUBIC, center=(im.width * 0.55, im.height * 0.55))
        im = Image.alpha_composite(im, word)
    s = h / im.height
    im = im.resize((max(1, int(im.width * s)), h), Image.LANCZOS)
    _PLANE = (key, im)
    return im


# Nose of airliner_oblique.png, degrees clockwise from +x in image space (y down).
_ISLANDER_NOSE = 27.0


def islander(h, heading=0.0):
    """The illustrated Islander, nose turned onto the path heading.

    `heading` is atan2(dy, dx) in screen space, 0 pointing right.
    """
    from PIL import Image
    drawn = _illustrated("airliner_oblique.png")
    if drawn is None:
        return plane_top(h)
    h = max(48, int(h))
    scale = h / drawn.height
    im = drawn.resize((max(1, int(drawn.width * scale)), h), Image.LANCZOS)
    turn = _ISLANDER_NOSE - float(heading)
    if abs(turn) > 0.4:
        im = im.rotate(turn, resample=Image.BICUBIC, expand=True)
    return im


def cabin_card():
    """Two chibis in the cockpit seats. The seat fronts are painted back over their legs."""
    global _CABIN
    from PIL import Image, ImageFilter
    from pathlib import Path
    import numpy as np
    if _CABIN is not None:
        return _CABIN
    plate = _illustrated("cabin_plate.png")
    if plate is None:
        plate = Image.open(Path(__file__).resolve().parents[1] / "assets" / "props3d" / "cabin.png").convert("RGBA")
    import comp
    # Drop the sky so the two seats sit in the lower half, as in the reference cabin.
    w, h = plate.size
    plate = plate.crop((0, int(h * 0.28), w, h)).resize((comp.W, comp.H), Image.LANCZOS)
    im = plate.copy()
    # Pilot on the left seat, tourist on the right. Feet land in the cushion.
    for name, cx, foot in (("cabin_pilot.png", 0.30, 0.86), ("cabin_tourist.png", 0.72, 0.84)):
        fig = _illustrated(name)
        if fig is None:
            continue
        fh = int(comp.H * 0.48)
        fw = max(1, int(fh * fig.width / fig.height))
        fig = fig.resize((fw, fh), Image.LANCZOS)
        im.alpha_composite(fig, (int(comp.W * cx - fw / 2), int(comp.H * foot - fh)))
    # Seat cushions and armrests in front of the folded legs.
    band_y = int(comp.H * 0.74)
    src = np.asarray(plate.crop((0, band_y, comp.W, comp.H)).convert("RGB")).astype(np.int16)
    r, g, b = src[:, :, 0], src[:, :, 1], src[:, :, 2]
    seat = (r > 78) & (g > 64) & (b > 48) & ((r + g) > (b + 36)) & (r < 220) & (g < 210)
    mask = Image.fromarray((seat.astype(np.uint8) * 255), "L").filter(ImageFilter.GaussianBlur(1.4))
    layer = plate.crop((0, band_y, comp.W, comp.H)).convert("RGBA")
    layer.putalpha(mask)
    im.alpha_composite(layer, (0, band_y))
    _CABIN = im
    return _CABIN


def _elev(fr, ov, cam, al):
    """A height tag with a stem. `text` is the reading, `geo` is the summit."""
    from PIL import Image, ImageDraw
    import comp
    x, y = _anchor(ov, cam)
    fs = int(float(ov.get("size_h", 0.032)) * comp.H)
    spr = comp._sprite(str(ov.get("text") or ""), fs, (255, 255, 255), "archivo_black",
                       0, comp.TWO_TIER, -0.02)
    lay = Image.new("RGBA", (comp.W, comp.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.line([(x, y), (x, y - fs * 1.6)], fill=(255, 150, 40, int(230 * al)), width=4)
    box = [x - spr.width / 2 - 10, y - fs * 1.6 - spr.height - 8,
           x + spr.width / 2 + 10, y - fs * 1.6 + 4]
    d.rounded_rectangle(box, radius=6, fill=(210, 90, 20, int(230 * al)))
    fr.alpha_composite(lay)
    _paste(fr, spr, x, (box[1] + box[3]) / 2, al)
    return 1


def _card(fr, ov, t, a, al):
    from PIL import Image
    import comp
    u = _ease((t - a) / float(ov.get("dur", 0.45)))
    look = str(ov.get("look") or "plane")
    if look == "cabin":
        spr = cabin_card().resize((comp.W, comp.H), Image.LANCZOS)
        _paste(fr, spr, comp.W / 2, comp.H / 2, al)
        return 1
    h = int(float(ov.get("h", 0.92)) * comp.H)
    spr = plane_top(h, ov.get("mark"))
    rot = float(ov.get("rot", 0) or 0)
    if abs(rot) > 0.5:
        spr = spr.rotate(rot, resample=Image.BICUBIC, expand=True)
    y = comp.H * float(ov.get("cy", 0.50))
    _paste(fr, spr, comp.W / 2, y, al)
    return 1

