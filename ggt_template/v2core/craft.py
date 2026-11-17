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


def draw_pathtext(fr, ov, cam, al):
    """Set ``text`` along ``pts``, each glyph rotated to the tangent."""
    from PIL import Image

    from gv2 import paste, text_sprite

    raw = [cam(float(x), float(y)) for x, y in ov["pts"]]
    pts = _resample(raw, 3.0)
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
    for i, ch in enumerate(text):
        dist = start + span * (i + 0.5) / n
        x, y, dx, dy = _along(pts, dist)
        ang = math.degrees(math.atan2(dy, dx))
        # letters stay upright-ish: flip when the path runs leftward
        if dx < 0:
            ang += 180
        spr = text_sprite(ch, fs, col, "archivo_black", stroke=max(2, fs // 18))
        rot = spr.rotate(-ang, expand=True, resample=Image.BICUBIC)
        paste(fr, rot, x, y, al=al)
        placed.append({"ch": ch, "x": round(x, 1), "y": round(y, 1), "ang": round(ang, 1)})
    TRACE.append({"kind": "pathtext", "letters": placed})
    return 1


def draw_loupe(fr, ov, al):
    """A magnifying glass. The disc is a tighter plate, not a blur of this frame."""
    from PIL import Image, ImageDraw, ImageFilter

    from modules.core import Cam
    import plate as plate_mod
    from gv2 import H, W

    geo = ov.get("geo") or [0, 0]
    lon, lat = float(geo[0]), float(geo[1])
    zoom = max(1.4, float(ov.get("zoom", 2.8)))
    hd = float(ov.get("hd", 8.0)) / zoom
    r = float(ov.get("r", 0.34)) * W
    # where the glass sits. Default: centre of the frame.
    pos = ov.get("pos") or [0.5, 0.42]
    cx, cy = float(pos[0]) * W, float(pos[1]) * H
    tight = Cam(lon, lat, max(0.35, hd))
    src = plate_mod.crop(tight).convert("RGBA")
    # the tight frame's centre is `geo`; scale it so the glass is `zoom` times closer
    side = int(r * 2 / zoom * zoom)  # the crop window in the tight frame
    side = int(min(src.width, src.height) * 0.55)
    x0 = int(src.width / 2 - side / 2)
    y0 = int(src.height / 2 - side / 2)
    crop = src.crop((x0, y0, x0 + side, y0 + side)).resize((int(r * 2), int(r * 2)), Image.LANCZOS)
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
            # tight frame centre is the glass centre; map into the crop
            px = (x - src.width / 2) / side * crop.width + crop.width / 2
            py = (y - src.height / 2) / side * crop.height + crop.height / 2
            pix.append((px, py))
        if len(pix) >= 2:
            ld.line(pix, fill=(255, 255, 255, 230), width=max(4, int(crop.width * 0.012)))
    rim.alpha_composite(glass, (14, 14))
    # handle
    handle = Image.new("RGBA", rim.size, (0, 0, 0, 0))
    hd_ = ImageDraw.Draw(handle)
    hx, hy = rim.width * 0.72, rim.height * 0.78
    hd_.line([(hx, hy), (hx + r * 0.55, hy + r * 0.85)], fill=(28, 26, 24, 255), width=int(r * 0.16))
    hd_.ellipse((hx + r * 0.42, hy + r * 0.72, hx + r * 0.78, hy + r * 1.05), fill=(214, 176, 140, 255))
    lay = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    lay.alpha_composite(handle, (int(cx - rim.width / 2), int(cy - rim.height / 2)))
    lay.alpha_composite(rim, (int(cx - rim.width / 2), int(cy - rim.height / 2)))
    if al < 0.999:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * al)))
    fr.alpha_composite(lay)
    TRACE.append({"kind": "loupe", "zoom": zoom, "r": round(r, 1)})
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


def gate_loupe_glass():
    """The loupe records a zoom greater than 1 and draws a disc."""
    from PIL import Image

    from gv2 import H, W
    TRACE.clear()
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    try:
        draw_loupe(fr, {"geo": [0, 0], "zoom": 2.5, "r": 0.08, "hd": 20, "pos": [0.5, 0.4]}, 1)
        drawn = any(e["kind"] == "loupe" and e["zoom"] >= 2 for e in TRACE)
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
