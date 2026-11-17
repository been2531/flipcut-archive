"""One board for type and graphics.

Labels, numbers, the caption band, props and the route stroke all register
boxes. A label that would share pixels with any of them is slid aside and a
leader is drawn back to the point it names. If no free slot is left the word
is thinned (not drawn) rather than printed on top of a line or another word.

``CURRENT`` is the board for the frame being drawn. ``gate_occlusion`` records
the unsolved fence frame (the labels sit on the stroke and on each other) and
passes only once that same frame is clean.
"""
from __future__ import annotations

import math

CURRENT = None


def _overlap(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    if ix <= 0 or iy <= 0:
        return 0.0
    inter = ix * iy
    aa = max(1.0, (a[2] - a[0]) * (a[3] - a[1]))
    bb = max(1.0, (b[2] - b[0]) * (b[3] - b[1]))
    return inter / min(aa, bb)


def caption_band():
    from gv2 import CAPTION_Y, H, W
    return (0.0, CAPTION_Y - 10.0, float(W), float(H))


def stroke_boxes(pts, width, step=34.0):
    """Small boxes along a polyline, so type cannot sit on the stroke."""
    if len(pts) < 2:
        return []
    r = max(8.0, float(width) * 0.55)
    boxes = []
    acc = 0.0
    nxt = 0.0
    boxes.append((pts[0][0] - r, pts[0][1] - r, pts[0][0] + r, pts[0][1] + r))
    for p, q in zip(pts, pts[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < 1e-3:
            continue
        while acc + L >= nxt:
            u = (nxt - acc) / L
            x = p[0] + (q[0] - p[0]) * u
            y = p[1] + (q[1] - p[1]) * u
            boxes.append((x - r, y - r, x + r, y + r))
            nxt += step
        acc += L
    return boxes


class Board:
    def __init__(self):
        self.masks = []          # {kind, box, graphic}

    def add(self, kind, box, graphic=False):
        if not box or box[2] <= box[0] or box[3] <= box[1]:
            return None
        rec = {"kind": kind, "box": tuple(box), "graphic": bool(graphic)}
        self.masks.append(rec)
        return rec

    def hits(self, box, frac=0.06, ignore=()):
        bad = []
        for m in self.masks:
            if m in ignore:
                continue
            if _overlap(box, m["box"]) > frac:
                bad.append(m)
        return bad

    def place_near(self, anchor, tw, th, normal=(1.0, 0.0), gap=28.0):
        """A free centre for a label that names ``anchor``.

        Returns ``(cx, cy, leader, thinned)``. ``thinned`` means no slot was
        clear, so the caller skips the word.
        """
        from gv2 import H, W
        ax, ay = float(anchor[0]), float(anchor[1])
        nx, ny = float(normal[0]), float(normal[1])
        L = math.hypot(nx, ny) or 1.0
        nx, ny = nx / L, ny / L
        # the four compass directions, starting with the side the line offers
        dirs = [(nx, ny), (-nx, -ny), (-ny, nx), (ny, -nx),
                (0.7, -0.7), (-0.7, -0.7), (0.7, 0.7), (-0.7, 0.7)]
        best = None
        for dist in (gap + max(tw, th) * 0.35, 72, 118, 170, 230, 300, 380):
            for dx, dy in dirs:
                nrm = math.hypot(dx, dy) or 1.0
                cx = ax + dx / nrm * dist
                cy = ay + dy / nrm * dist
                box = (cx - tw / 2, cy - th / 2, cx + tw / 2, cy + th / 2)
                if box[0] < 12 or box[2] > W - 12 or box[1] < 12 or box[3] > H - 12:
                    continue
                bad = self.hits(box)
                key = (len(bad), 0 if not bad else 1, dist)
                if best is None or key < best[0]:
                    best = (key, cx, cy, box)
                if not bad:
                    self.add("label", box, graphic=False)
                    moved = math.hypot(cx - ax, cy - ay) > 26
                    return cx, cy, moved, False
        if best is None or best[0][0] > 0:
            return ax, ay, False, True
        cx, cy, box = best[1], best[2], best[3]
        self.add("label", box, graphic=False)
        return cx, cy, True, False

    def blocked(self, box):
        """A graphic (stroke, prop, caption) at 4%, or another word at 22%."""
        own = tuple(box)
        for m in self.masks:
            if m["box"] == own:
                continue
            ov = _overlap(box, m["box"])
            if m["graphic"] and ov > 0.04:
                return True
            if not m["graphic"] and ov > 0.22:
                return True
        return False

    def resolve(self, box, anchor=None):
        """Slide ``box`` off a graphic or a hard text collision.

        A title that cannot find a free slot stays where it was: thinning is
        for station words, which have a dot left behind them.
        """
        if not self.blocked(box):
            return box
        ax = (box[0] + box[2]) / 2 if anchor is None else anchor[0]
        ay = (box[1] + box[3]) / 2 if anchor is None else anchor[1]
        tw, th = box[2] - box[0], box[3] - box[1]
        self.masks = [m for m in self.masks if m["box"] != tuple(box)]
        cx, cy, _leader, thin = self.place_near((ax, ay), tw, th, normal=(0.0, -1.0))
        if thin:
            self.add("label", box, graphic=False)
            return box
        return (cx - tw / 2, cy - th / 2, cx + tw / 2, cy + th / 2)


def arm(items, cam):
    """Register the frame: caption band, props, numbers, labels, route strokes."""
    from gv2 import W
    board = Board()
    board.add("caption", caption_band(), graphic=True)
    for it in items:
        ov = it.get("ov") or {}
        kind = ov.get("kind")
        box = it.get("box")
        if kind == "prop" and box and box[0] > -1e5:
            board.add("prop", box, graphic=True)
        elif kind in ("number", "label", "capital", "display", "chip", "wordmark") \
                and box and box[0] > -1e5:
            board.add(kind, box, graphic=False)
        elif kind == "route":
            try:
                pts = [cam(float(p[0]), float(p[1])) for p in ov.get("pts") or []]
            except Exception:                                          # noqa: BLE001
                pts = []
            width = max(16.0, float(ov.get("w", 0.006)) * W)
            for b in stroke_boxes(pts, width):
                board.add("stroke", b, graphic=True)
    return board


def _fence_screen():
    """The crowded fence frame: a near-vertical stroke, four station words,
    a number and a prop, in the same arrangement as the 32 s shot."""
    from modules.core import Cam
    cam = Cam(138.0, -27.0, 26.0)
    fence = [
        [140.9, -32.6], [141.7, -31.2], [143.2, -29.4], [145.0, -27.6],
        [146.6, -26.4], [148.4, -26.2], [150.2, -26.5], [151.4, -27.4],
    ]
    words = [
        ("THE BIGHT", fence[0]),
        ("CHARLEVILLE", [146.24, -26.40]),
        ("CAMERON CORNER", [141.00, -29.00]),
        ("DARLING DOWNS", fence[-1]),
    ]
    pts = [cam(lon, lat) for lon, lat in fence]
    labels = []
    for name, geo in words:
        labels.append((name, cam(geo[0], geo[1])))
    number = (0.5 * 1080 - 160, 0.22 * 1920 - 40, 0.5 * 1080 + 160, 0.22 * 1920 + 70)
    prop = (0.30 * 1080 - 90, 0.48 * 1920 - 140, 0.30 * 1080 + 90, 0.48 * 1920 + 40)
    return pts, labels, number, prop


def _naive_boxes(labels):
    """What the frame did before the solver: every word parked on the same
    side of its point, so the long names share pixels with the stroke."""
    out = []
    for name, (x, y) in labels:
        if not (-20 <= x <= 1100 and -20 <= y <= 1940):
            continue
        tw = 22 * len(name)
        th = 52
        out.append((name, (x - 10, y - th / 2, x - 10 + tw, y + th / 2)))
    return out


def audit_fence(solve: bool):
    """Overlap pairs on the fence frame, with the solver on or off."""
    pts, labels, number, prop = _fence_screen()
    if not solve:
        board = Board()
        board.add("caption", caption_band(), graphic=True)
        board.add("number", number, graphic=False)
        board.add("prop", prop, graphic=True)
        for b in stroke_boxes(pts, 22):
            board.add("stroke", b, graphic=True)
        bad = []
        for name, box in _naive_boxes(labels):
            hits = board.hits(box, frac=0.02)
            if hits:
                bad.append({"label": name, "on": sorted({h["kind"] for h in hits})})
            board.add("label", box, graphic=False)
        return bad
    board = Board()
    board.add("caption", caption_band(), graphic=True)
    board.add("number", number, graphic=False)
    board.add("prop", prop, graphic=True)
    for b in stroke_boxes(pts, 22):
        board.add("stroke", b, graphic=True)
    bad = []
    for name, xy in labels:
        # an end that is off the frame is not drawn (dress skips it)
        if not (-20 <= xy[0] <= 1100 and -20 <= xy[1] <= 1940):
            continue
        tw, th = 22 * len(name), 52
        cx, cy, _lead, thin = board.place_near(xy, tw, th, normal=(1.0, 0.0))
        if thin:
            bad.append({"label": name, "on": ["thinned"]})
            continue
        box = (cx - tw / 2, cy - th / 2, cx + tw / 2, cy + th / 2)
        hits = [h for h in board.hits(box, frac=0.02) if h["box"] != box]
        if hits:
            bad.append({"label": name, "on": sorted({h["kind"] for h in hits})})
    return bad


def gate_occlusion():
    """The unsolved fence frame overlaps. The solved one does not."""
    raw = audit_fence(False)
    solved = audit_fence(True)
    return {
        "gate": "OCCLUSION",
        "ok": bool(raw) and not solved,
        "fence_frame": "dingo 32s: stations on a near-vertical fence, number and prop",
        "raw_overlap": raw,
        "solved_overlap": solved,
        "limit": "text never shares pixels with a stroke, a prop, a number, another label, or the caption band",
    }
