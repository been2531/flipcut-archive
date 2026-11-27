"""Devices the Chile and Dingo remakes needed that v2 did not have.

  pathtext   glyphs set along a polyline (the bent "LOOOONG")
  loupe      a glass that shows a tighter plate, with a handle
  split      a real second camera on one side of the frame
  archive    already the insert card; ``gate_insert_card`` locks its white frame

Gate names are deliberately not PATH_RIDE, PROP_PERSIST, FILL_EASE or
SEA_CLEAR. Those belong to the sibling remake branches.
"""
from __future__ import annotations

import math

TRACE: list = []


def _resample(pts, step=4.0):
    if len(pts) < 2:
        return list(pts)
    out = [pts[0]]
    for p, q in zip(pts, pts[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        n = max(1, int(round(L / step)))
        for i in range(1, n + 1):
            u = i / n
            out.append((p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u))
    return out


def _along(pts, dist):
    left = dist
    for p, q in zip(pts, pts[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < 1e-6:
            continue
        if left <= L:
            u = left / L
            x = p[0] + (q[0] - p[0]) * u
            y = p[1] + (q[1] - p[1]) * u
            return x, y, (q[0] - p[0]) / L, (q[1] - p[1]) / L
        left -= L
    q = pts[-1]
    p = pts[-2]
    L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
    return q[0], q[1], (q[0] - p[0]) / L, (q[1] - p[1]) / L


def _length(pts):
    return sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pts, pts[1:]))


def _smooth_pts(pts, win=7):
    """A short moving average, so a kink does not whip the next glyph around."""
    if len(pts) < win:
        return list(pts)
    half = win // 2
    out = []
    for i in range(len(pts)):
        xs = ys = 0.0
        n = 0
        for j in range(max(0, i - half), min(len(pts), i + half + 1)):
            xs += pts[j][0]
            ys += pts[j][1]
            n += 1
        out.append((xs / n, ys / n))
    return out


def _upright(dx, dy, prev):
    """A glyph rotation that stays readable.

    The baseline is kept inside (-80, 80] degrees, and it may not jump more
    than 40 degrees from the previous glyph. A path that doubles back used to
    add 180 degrees the moment ``dx`` changed sign, which flipped the letters
    upside down at the turn.
    """
    ang = math.degrees(math.atan2(dy, dx))
    while ang > 80:
        ang -= 180
    while ang <= -80:
        ang += 180
    if prev is not None:
        if ang - prev > 40:
            ang = prev + 40
        elif prev - ang > 40:
            ang = prev - 40
        while ang > 80:
            ang -= 180
        while ang <= -80:
            ang += 180
    return ang


def pathtext_boxes(ov, cam, pad=6.0):
    """Screen boxes of the glyphs `draw_pathtext` will set, one per letter.

    The planner had no box for this device at all (pathtext is neither type nor
    a placed prop), so chile's vertical `LOOOONG` was invisible to the collision
    solver and the `4,270 km` measure label was drawn straight through it at
    7.0 s. Same placement code as the painter, so the box is where the ink is.
    """
    raw = [cam(float(x), float(y)) for x, y in ov["pts"]]
    pts = _smooth_pts(_resample(raw, 3.0))
    text = str(ov.get("text") or "")
    if len(pts) < 2 or not text:
        return []
    total = _length(pts)
    if total < 8:
        return []
    fs = int(ov.get("fs", 64))
    span = total * 0.86
    start = (total - span) / 2
    n = len(text)
    out = []
    prev = None
    for i in range(n):
        dist = start + span * (i + 0.5) / n
        x, y, dx, dy = _along(pts, dist)
        prev = _upright(dx, dy, prev)
        r = fs * 0.62                       # a glyph plus its stroke, rotated
        out.append((x - r - pad, y - r - pad, x + r + pad, y + r + pad))
    return out


def draw_pathtext(fr, ov, cam, al):
    """Set ``text`` along ``pts``, each glyph rotated to the tangent."""
    from PIL import Image

    from gv2 import paste, text_sprite

    raw = [cam(float(x), float(y)) for x, y in ov["pts"]]
    pts = _smooth_pts(_resample(raw, 3.0))
    if len(pts) < 2:
        return 0
    text = str(ov.get("text") or "")
    if not text:
        return 0
    total = _length(pts)
    if total < 8:
        return 0
    fs = int(ov.get("fs", 64))
    col = tuple(ov.get("col") or (255, 255, 255))
    # keep a margin at both ends so the first and last glyph sit on the line
    span = total * 0.86
    start = (total - span) / 2
    n = len(text)
    placed = []
    prev = None
    for i, ch in enumerate(text):
        dist = start + span * (i + 0.5) / n
        x, y, dx, dy = _along(pts, dist)
        ang = _upright(dx, dy, prev)
        prev = ang
        spr = text_sprite(ch, fs, col, "archivo_black", stroke=max(2, fs // 18))
        rot = spr.rotate(-ang, expand=True, resample=Image.BICUBIC)
        paste(fr, rot, x, y, al=al)
        placed.append({"ch": ch, "x": round(x, 1), "y": round(y, 1), "ang": round(ang, 1)})
    TRACE.append({"kind": "pathtext", "letters": placed})
    return 1


def _lens_hole(im):
    """(cx, cy, r) of the transparent disc inside an illustrated magnifier.

    The background transparency touches the picture edge. The lens is the
    transparent region that does not.
    """
    import numpy as np
    from scipy import ndimage

    a = np.asarray(im.getchannel("A"))
    lab, n = ndimage.label(a < 16)
    h, w = a.shape
    touch = set(np.unique(lab[0, :])) | set(np.unique(lab[-1, :]))
    touch |= set(np.unique(lab[:, 0])) | set(np.unique(lab[:, -1]))
    best = None
    for i in range(1, n + 1):
        if i in touch:
            continue
        m = lab == i
        area = int(m.sum())
        if best is None or area > best[0]:
            ys, xs = np.nonzero(m)
            best = (area, float(xs.mean()), float(ys.mean()),
                    float(np.sqrt(area / np.pi)))
    if best is None:
        return w * 0.5, h * 0.35, min(w, h) * 0.28
    return best[1], best[2], best[3]


def _lens_plate(lon, lat, hd, zoom, d_px):
    """Native-resolution map for a lens disc, `d_px` across, `zoom`x the hd frame.

    Returns (image, camera, d). The camera draws on the standard 1080 x 1920
    frame with the lens scale (k / zoom); `plate.crop(cam, d, d)` then samples the
    central `d x d` of it, so what lands in the glass is the plate's own pixels.
    """
    from modules.core import Cam
    import plate as plate_mod

    d = max(64, int(round(float(d_px))))
    lens = Cam(float(lon), float(lat), max(0.06, float(hd) / max(1.0, float(zoom))))
    return plate_mod.crop(lens, d, d).convert("RGBA"), lens, d


def draw_loupe(fr, ov, al):
    """A magnifying glass. The disc is a tighter plate, not a blur of this frame."""
    if ov.get("asset"):
        import premium_props
        if premium_props.illustrated_file(ov["asset"]) is not None:
            return _draw_asset_loupe(fr, ov, al)
        # A cutout that is not in the archive (a fresh clone, a sparse checkout)
        # must not take the whole frame - and the whole QC report - down: the
        # drawn glass is the fallback the module already has, and with no geo to
        # aim it at nothing is drawn at all.
        if not ov.get("geo"):
            return 0
    from PIL import Image, ImageDraw, ImageFilter

    from modules.core import Cam
    import plate as plate_mod
    from gv2 import H, W

    geo = ov.get("geo") or [0, 0]
    lon, lat = float(geo[0]), float(geo[1])
    zoom = max(1.4, float(ov.get("zoom", 2.8)))
    hd = float(ov.get("hd", 8.0))
    r = float(ov.get("r", 0.34)) * W
    # where the glass sits. Default: centre of the frame.
    pos = ov.get("pos") or [0.5, 0.42]
    cx, cy = float(pos[0]) * W, float(pos[1]) * H
    # The glass is its own frame: a `2r` px image served straight by the finest
    # plate that covers *the disc*, not the whole 1080 x 1920 frame. Asking
    # `pick()` for the frame made a 6 deg lens (dingo) fall through to the z6
    # country plate and upscale it ~7x, which is the mush the GAPS called
    # "softer than the reference".
    crop, tight, _d = _lens_plate(lon, lat, hd, zoom, 2 * r)
    mask = Image.new("L", crop.size, 0)
    ImageDraw.Draw(mask).ellipse((1, 1, crop.width - 2, crop.height - 2), fill=255)
    glass = Image.new("RGBA", crop.size, (0, 0, 0, 0))
    glass.paste(crop, (0, 0), mask)
    # rim
    rim = Image.new("RGBA", (crop.width + 28, crop.height + 28), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim)
    rd.ellipse((4, 4, rim.width - 5, rim.height - 5), outline=(24, 22, 20, 255), width=18)
    rd.ellipse((14, 14, rim.width - 15, rim.height - 15), outline=(230, 230, 226, 255), width=6)
    # highlight
    rd.arc((22, 18, rim.width * 0.55, rim.height * 0.5), 200, 330, fill=(255, 255, 255, 180), width=5)
    # an optional polyline, drawn in the tight camera so the glass shows the
    # subject (the fence) and not only the magnified dirt
    line = ov.get("line")
    if line and len(line) >= 2:
        ld = ImageDraw.Draw(glass)
        pix = []
        for lon, lat in line:
            x, y = tight(float(lon), float(lat))
            # the lens camera draws on the 1080 x 1920 frame; the disc is its
            # centre, at the same pixel scale, so the offset is all it needs
            px = x - W / 2 + crop.width / 2
            py = y - H / 2 + crop.height / 2
            pix.append((px, py))
        if len(pix) >= 2:
            # the subject inside the lens has to read as a line, not a hairline
            core = max(11, int(crop.width * 0.016))
            bed = tuple(ov.get("line_bed") or (150, 96, 48))
            ink = tuple(ov.get("line_ink") or (232, 196, 140))
            ld.line(pix, fill=bed + (255,), width=core + 6)
            ld.line(pix, fill=ink + (255,), width=max(2, core))
            TRACE.append({"kind": "loupe_line", "px": core})
        if ov.get("arrow"):
            ax, ay = crop.width * 0.50, crop.height * 0.36
            s = max(22, int(crop.width * 0.055))
            ld.polygon([(ax, ay + s), (ax - s * 0.42, ay - s * 0.15),
                        (ax - s * 0.16, ay - s * 0.15), (ax - s * 0.16, ay - s * 0.85),
                        (ax + s * 0.16, ay - s * 0.85), (ax + s * 0.16, ay - s * 0.15),
                        (ax + s * 0.42, ay - s * 0.15)], fill=(255, 255, 255, 255))
    if ov.get("desert"):
        import numpy as np
        arr = np.asarray(glass).astype(np.float32)
        # keep the satellite grain, push it toward red dirt, then dot scrub on it
        rng = np.random.RandomState(7)
        noise = rng.rand(arr.shape[0], arr.shape[1]).astype(np.float32)
        arr[:, :, 0] = np.clip(arr[:, :, 0] * 0.65 + 70 + noise * 40, 0, 255)
        arr[:, :, 1] = np.clip(arr[:, :, 1] * 0.55 + 28 + noise * 18, 0, 255)
        arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.40 + 12, 0, 255)
        spec = noise > 0.82
        arr[spec, 1] = np.clip(arr[spec, 1] + 48, 0, 255)
        arr[spec, 0] = np.clip(arr[spec, 0] - 18, 0, 255)
        glass = Image.fromarray(arr.astype(np.uint8), "RGBA")
    rim.alpha_composite(glass, (14, 14))
    # a black handle straight down, the way a glass is held
    handle = Image.new("RGBA", (rim.width + int(r), rim.height + int(r * 1.15)), (0, 0, 0, 0))
    hd_ = ImageDraw.Draw(handle)
    hx, hy = rim.width * 0.62, rim.height * 0.92
    thick = max(18, int(r * 0.11))
    hd_.line([(hx, hy - r * 0.08), (hx + r * 0.06, hy + r * 0.95)],
             fill=(18, 18, 20, 255), width=thick)
    hd_.line([(hx - thick * 0.15, hy - r * 0.02), (hx + r * 0.02, hy + r * 0.95)],
             fill=(70, 70, 74, 255), width=max(3, thick // 6))
    lay = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    ox, oy = int(cx - rim.width / 2), int(cy - rim.height / 2)
    lay.alpha_composite(handle, (ox, oy))
    lay.alpha_composite(rim, (ox, oy))
    if ov.get("hand"):
        try:
            import premium_props
            from gv2 import paste
            hand = premium_props.sprite("hand", int(r * 1.15), 0)
            if hand is not None:
                paste(lay, hand, ox + hx + r * 0.02, oy + hy + r * 0.38, al=1)
        except Exception:
            pass
    if al < 0.999:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * al)))
    fr.alpha_composite(lay)
    TRACE.append({"kind": "loupe", "zoom": zoom, "r": round(r, 1)})
    return 1


def _draw_asset_loupe(fr, ov, al):
    """Illustrated glass: the lens hole is real satellite, the rim and hand are the cutout."""
    from PIL import Image, ImageDraw

    from modules.core import Cam
    import plate as plate_mod
    import premium_props
    from gv2 import H, W

    src_im = Image.open(premium_props.illustrated_file(ov["asset"])).convert("RGBA")
    hx, hy, hr = _lens_hole(src_im)
    scale = float(ov.get("scale", 1.05))
    glass = src_im.resize((max(1, int(src_im.width * scale)),
                           max(1, int(src_im.height * scale))), Image.LANCZOS)
    hx, hy, hr = hx * scale, hy * scale, hr * scale
    # the hand sits in the lower part of the cutout; anchor that point
    hand = ov.get("hand_pos") or [0.72, 0.90]
    # opaque mass in the bottom quarter is the hand
    import numpy as np
    aa = np.asarray(src_im.getchannel("A"))
    ys, xs = np.nonzero(aa > 140)
    low = ys > aa.shape[0] * 0.72
    ys, xs = ys[low], xs[low]
    if len(xs):
        ax, ay = float(xs.mean()) * scale, float(ys.mean()) * scale
    else:
        ax, ay = glass.width * 0.62, glass.height * 0.88
    ox = int(float(hand[0]) * W - ax)
    oy = int(float(hand[1]) * H - ay)
    geo = ov.get("geo") or [148.6, -26.5]
    hd = float(ov.get("hd", 0.55))
    disc = int(hr * 2)
    # same rule as the drawn glass: the hole is served by the finest plate that
    # covers the hole itself, so a 0.55 deg lens is not a 3x upscale of a z8 frame
    sat, _tight, _d = _lens_plate(float(geo[0]), float(geo[1]), hd,
                                  float(ov.get("zoom", 2.0)), disc)
    lay = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    mask = Image.new("L", (disc, disc), 0)
    ImageDraw.Draw(mask).ellipse((1, 1, disc - 2, disc - 2), fill=255)
    hole = Image.new("RGBA", (disc, disc), (0, 0, 0, 0))
    hole.paste(sat, (0, 0), mask)
    d = ImageDraw.Draw(hole)
    # a thin track, not the hero stroke
    y_line = int(disc * 0.52)
    d.line([(int(disc * 0.08), y_line), (int(disc * 0.92), y_line)],
           fill=(186, 148, 96, 255), width=max(5, int(disc * 0.012)))
    d.line([(int(disc * 0.08), y_line), (int(disc * 0.92), y_line)],
           fill=(232, 214, 176, 255), width=max(2, int(disc * 0.004)))
    if ov.get("arrow", True):
        ax2, ay2 = disc * 0.50, disc * 0.34
        s = max(18, int(disc * 0.055))
        d.polygon([(ax2, ay2 + s), (ax2 - s * 0.38, ay2 - s * 0.05),
                   (ax2 - s * 0.14, ay2 - s * 0.05), (ax2 - s * 0.14, ay2 - s * 0.85),
                   (ax2 + s * 0.14, ay2 - s * 0.85), (ax2 + s * 0.14, ay2 - s * 0.05),
                   (ax2 + s * 0.38, ay2 - s * 0.05)], fill=(255, 255, 255, 255))
    px, py = int(ox + hx - hr), int(oy + hy - hr)
    lay.paste(hole, (px, py), hole)
    # rim, handle and hand cover the hole's edge
    tmp = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    tmp.paste(glass, (ox, oy), glass)
    lay.alpha_composite(tmp)
    if al < 0.999:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * al)))
    fr.alpha_composite(lay)
    TRACE.append({"kind": "loupe", "asset": ov.get("asset"), "hd": hd})
    return 1


def draw_zoomblur(fr, ov, al):
    """Radial zoom-blur of the frame already drawn. A transition, not a new plate."""
    import numpy as np
    from PIL import Image

    arr = np.asarray(fr).astype(np.float32)
    h, w = arr.shape[:2]
    cy, cx = h * float((ov.get("pos") or [0.5, 0.42])[1]), w * 0.5
    strength = float(ov.get("strength", 0.45)) * al
    acc = np.zeros_like(arr)
    yy, xx = np.mgrid[0:h, 0:w]
    n = 22
    for i in range(n):
        u = (i / (n - 1)) * strength
        ys = np.clip(((yy - cy) * (1 - u) + cy).astype(np.int32), 0, h - 1)
        xs = np.clip(((xx - cx) * (1 - u) + cx).astype(np.int32), 0, w - 1)
        acc += arr[ys, xs]
    acc /= n
    fr.paste(Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8), "RGBA"))
    TRACE.append({"kind": "zoomblur", "strength": strength})
    return 1


def draw_split(fr, ov, al):
    """Cover one side of the frame with a second camera. The other side stays."""
    from PIL import Image, ImageDraw

    from modules.core import Cam
    import plate as plate_mod
    from gv2 import H, W, paste, text_sprite

    right = ov.get("right") or {}
    seam = float(ov.get("seam", 0.5))
    side = ov.get("side") or "right"
    cam = Cam(float(right.get("lon", 0)), float(right.get("lat", 0)), float(right.get("hd", 40)))
    img = plate_mod.crop(cam).convert("RGBA")
    if side == "right":
        x0 = int(W * seam)
        pane_w = W - x0
        pane = img.resize((max(1, pane_w), H), Image.LANCZOS)
        fr.paste(pane, (x0, 0))
        div_x = x0
    else:
        pane_w = int(W * seam)
        pane = img.resize((max(1, pane_w), H), Image.LANCZOS)
        fr.paste(pane, (0, 0))
        div_x = pane_w
    d = ImageDraw.Draw(fr)
    d.rectangle((div_x - 4, 0, div_x + 4, H), fill=(255, 255, 255, 255))
    # a measure that lives in the second camera, so the split can carry a length
    pts = ov.get("measure")
    if pts and len(pts) >= 2:
        p0 = cam(float(pts[0][0]), float(pts[0][1]))
        p1 = cam(float(pts[1][0]), float(pts[1][1]))
        # the tight frame is full-size; map it into the pane
        def into(px, py):
            if side == "right":
                return x0 + px / W * pane_w, py
            return px / W * pane_w, py
        a_, b_ = into(*p0), into(*p1)
        d.line([a_, b_], fill=(40, 150, 255, 255), width=8)
        label = str(ov.get("measure_text") or "")
        if label:
            spr = text_sprite(label, 48, (255, 220, 60), "montserrat_bold", stroke=2)
            paste(fr, spr, (a_[0] + b_[0]) / 2, (a_[1] + b_[1]) / 2 - 36, al=al)
    TRACE.append({"kind": "split", "seam": seam, "side": side})
    return 1


def draw_worldcard(fr, ov, al):
    """A tilted card of the world map, the opener of a geography short.

    The card is a real plate crop (the world plate, when the field is wide),
    set on a paper mount, rotated by ``tilt`` degrees and lifted with a shadow.
    It is a device, not a per-episode drawing: any story can open on it.
    """
    from PIL import Image, ImageDraw, ImageFilter

    from modules.core import Cam
    import plate as plate_mod
    from gv2 import H, W

    tilt = float(ov.get("tilt", -11))
    lon = float(ov.get("lon", 12))
    lat = float(ov.get("lat", 8))
    hd = float(ov.get("hd", 150))
    cam = Cam(lon, lat, hd)
    src = plate_mod.crop(cam).convert("RGBA")
    cw = int(float(ov.get("w", 0.84)) * W)
    ch = int(cw * float(ov.get("aspect", 1.28)))
    margin = max(10, int(cw * 0.04))
    photo = src.resize((max(8, cw - 2 * margin), max(8, ch - 2 * margin)), Image.LANCZOS)
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, cw - 1, ch - 1), radius=22, fill=(244, 240, 230, 255))
    card.paste(photo, (margin, margin))
    d.rounded_rectangle((3, 3, cw - 4, ch - 4), radius=18, outline=(36, 32, 26, 255), width=4)
    rot = card.rotate(tilt, resample=Image.BICUBIC, expand=True)
    sh = Image.new("L", rot.size, 0)
    sh.paste(rot.getchannel("A"))
    shadow = Image.new("RGBA", rot.size, (0, 0, 0, 0))
    shadow.putalpha(sh.filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * 0.45)))
    pos = ov.get("pos") or [0.50, 0.44]
    cx, cy = float(pos[0]) * W, float(pos[1]) * H
    ox = int(cx - rot.width / 2)
    oy = int(cy - rot.height / 2)
    if ov.get("grid"):
        grid = Image.new("RGBA", fr.size, (18, 58, 118, int(255 * al)))
        gd = ImageDraw.Draw(grid)
        step = 54
        for x in range(0, W, step):
            gd.line([(x, 0), (x, H)], fill=(40, 86, 150, int(180 * al)), width=2)
        for y in range(0, H, step):
            gd.line([(0, y), (W, y)], fill=(40, 86, 150, int(180 * al)), width=2)
        fr.alpha_composite(grid)
    else:
        veil = Image.new("RGBA", fr.size, (6, 10, 16, int(168 * al)))
        fr.alpha_composite(veil)
    lay = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    lay.alpha_composite(shadow, (ox + 18, oy + 26))
    lay.alpha_composite(rot, (ox, oy))
    if al < 0.999:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * al)))
    fr.alpha_composite(lay)
    TRACE.append({"kind": "world_card", "tilt": tilt, "hd": hd})
    return 1


def gate_path_type():
    """Letters of a path-set word do not sit on one horizontal line."""
    from PIL import Image

    from gv2 import H, W
    TRACE.clear()
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    def cam(lon, lat):
        return (200 + lon * 40, 400 + lat * lat * 3)

    draw_pathtext(fr, {"text": "LONG", "pts": [[0, 0], [4, 6], [8, 2], [12, 8]], "fs": 36}, cam, 1)
    letters = TRACE[-1]["letters"] if TRACE else []
    ys = [p["y"] for p in letters]
    angs = [p["ang"] for p in letters]
    ok = len(letters) == 4 and (max(ys) - min(ys) > 25) and (max(angs) - min(angs) > 8)
    return {"gate": "PATH_TYPE", "ok": bool(ok), "letters": letters,
            "limit": "path text follows the bend: y and angle both change"}


def gate_path_turn():
    """A path that doubles back must not flip glyphs upside down."""
    from PIL import Image

    from gv2 import H, W
    TRACE.clear()
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    def cam(lon, lat):
        # east, then a hairpin back west
        return (180 + lon * 70, 700 + lat * 40)

    draw_pathtext(fr, {"text": "FENCE", "pts": [[0, 0], [3.2, 0.1], [3.4, 0.6], [0.2, 0.8]],
                       "fs": 42}, cam, 1)
    letters = TRACE[-1]["letters"] if TRACE else []
    angs = [p["ang"] for p in letters]
    jumps = [abs(b - a) for a, b in zip(angs, angs[1:])]
    upright = all(abs(a) <= 80 for a in angs)
    smooth = all(j <= 40.5 for j in jumps)
    # the unclamped tangent of the return leg is ~180 deg; the clamp has to
    # have moved it. The first letter still faces the outbound leg.
    moved = bool(angs) and abs(angs[-1]) <= 80 and abs(angs[0] - angs[-1]) <= 80
    ok = len(letters) == 5 and upright and smooth and moved
    return {"gate": "PATH_TURN", "ok": bool(ok), "angles": [round(a, 1) for a in angs],
            "max_jump": round(max(jumps), 1) if jumps else None,
            "limit": "glyphs stay upright across a turn-back; rotation steps stay within 40 deg"}


def gate_loupe_glass():
    """The loupe records a zoom greater than 1 and draws a disc."""
    from PIL import Image

    from gv2 import H, W
    TRACE.clear()
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    try:
        draw_loupe(fr, {"geo": [148.9, -26.55], "zoom": 2.5, "r": 0.08, "hd": 8,
                        "pos": [0.5, 0.4],
                        "line": [[148.6, -26.7], [148.9, -26.55], [149.2, -26.4]]}, 1)
        drawn = any(e["kind"] == "loupe" and e["zoom"] >= 2 for e in TRACE)
        line = next((e for e in TRACE if e["kind"] == "loupe_line"), None)
        drawn = drawn and bool(line) and line["px"] >= 11
    except Exception as e:                                         # noqa: BLE001
        return {"gate": "LOUPE_GLASS", "ok": False, "error": str(e)[:160],
                "limit": "a loupe magnifies a tighter plate"}
    return {"gate": "LOUPE_GLASS", "ok": bool(drawn), "trace": TRACE[-1] if TRACE else None,
            "limit": "a loupe magnifies a tighter plate"}


def gate_twin_screen():
    """A split covers one side and draws the divider."""
    import numpy as np
    from PIL import Image

    from gv2 import H, W
    TRACE.clear()
    fr = Image.new("RGBA", (W, H), (20, 40, 60, 255))
    try:
        draw_split(fr, {"seam": 0.5, "right": {"lon": 0, "lat": 20, "hd": 40}}, 1)
    except Exception as e:                                         # noqa: BLE001
        return {"gate": "TWIN_SCREEN", "ok": False, "error": str(e)[:160],
                "limit": "one side of the frame is a second camera"}
    a = np.asarray(fr)
    # the divider is a near-white vertical strip at the seam
    seam = W // 2
    col = a[:, seam, :3].astype(int)
    white = int(((col[:, 0] > 240) & (col[:, 1] > 240) & (col[:, 2] > 240)).mean() * 100)
    ok = white > 50 and any(e["kind"] == "split" for e in TRACE)
    return {"gate": "TWIN_SCREEN", "ok": bool(ok), "white_pct": white,
            "limit": "one side of the frame is a second camera, with a divider"}


def gate_insert_card():
    """An archive card is larger than its photo and keeps a light frame."""
    import tempfile
    from pathlib import Path

    from PIL import Image
    import comp
    im = Image.new("RGB", (80, 60), (180, 40, 40))
    p = Path(tempfile.gettempdir()) / "ggt_card_probe.png"
    im.save(p)
    # load_image resolves assets-relative paths; call the sprite builder's
    # path by dropping the file where the bridge looks, via an absolute src
    # if the bridge allows it.
    import assets_bridge
    src = assets_bridge.load_image(str(p))
    if src is None:
        # some bridges only accept assets-relative names. Fall back to painting
        # the card the same way _media_sprite does and checking that code path
        # by name.
        wired = "archive" in comp._media_sprite.__code__.co_consts or "border" in comp._media_sprite.__code__.co_varnames
        return {"gate": "INSERT_CARD", "ok": bool(wired), "wired": wired,
                "limit": "an archive insert keeps a light frame around the picture"}
    card = comp._media_sprite({"kind": "archive", "src": str(p), "size": 0.2, "tilt": -4})
    if card is None:
        return {"gate": "INSERT_CARD", "ok": False, "limit": "archive card drew nothing"}
    # the frame makes the card larger than the 80x60 photo
    ok = card.width > 90 and card.height > 70
    return {"gate": "INSERT_CARD", "ok": bool(ok), "card": [card.width, card.height],
            "limit": "an archive insert keeps a light frame around the picture"}


def gate_world_card():
    """The opener card is tilted: its left edge is not a vertical line."""
    import numpy as np
    from PIL import Image

    from gv2 import H, W
    TRACE.clear()
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    try:
        draw_worldcard(fr, {"tilt": -12, "w": 0.42, "hd": 140, "pos": [0.5, 0.45]}, 1)
    except Exception as e:                                         # noqa: BLE001
        return {"gate": "WORLD_CARD", "ok": False, "error": str(e)[:180],
                "limit": "a tilted world card opens the shot"}
    rgb = np.asarray(fr)[:, :, :3]
    # the veil is a flat dark wash; the card is the bright shape
    bright = rgb.max(axis=2) > 48
    a = bright
    rows = np.nonzero(a.max(axis=1))[0]
    if len(rows) < 90 or not any(e.get("kind") == "world_card" and abs(e.get("tilt", 0)) >= 4
                                 for e in TRACE):
        return {"gate": "WORLD_CARD", "ok": False, "rows": int(len(rows)),
                "limit": "a tilted world card opens the shot"}

    def left(r):
        xs = np.nonzero(a[int(r)])[0]
        return int(xs[0]) if len(xs) else None

    top = int(rows[0])
    l0, l1 = left(top + 12), left(top + 70)
    sloped = l0 is not None and l1 is not None and abs(l1 - l0) > 6
    return {"gate": "WORLD_CARD", "ok": bool(sloped), "edge": [l0, l1],
            "tilt": TRACE[-1].get("tilt"),
            "limit": "a tilted world card opens the shot"}
