"""CUTOUT & STRAIGHTEN — lift a drawn border off the map, straighten it, compare.

The one device a locked-camera map has that a moving camera does not: the ink
itself can leave the map. A polyline that was *drawn* on the plate is peeled up
(shedding a shadow, the plate sinking behind it), flown onto a board, and
pulled straight from its pinned left end, so several borders lie side by side
at one true scale and their lengths can be read against each other.

Nothing here knows about France, Brazil or the Pyrenees. Every ribbon is
(polyline in lon/lat, the camera it was traced with, the length in km); the
module owns the peel, the flight, the pull and the drawing. That is what makes
it reusable for any border, river, wall, road or coastline an episode measures.

    cs = CutoutStraighten([
        Ribbon(pts_623, km=623, name="SPAIN", cam=cam_europe,
               t_fly=(0.30, 0.80), t_pull=(1.00, 1.85), row=0.345),
        Ribbon(pts_730, km=730, name="BRAZIL", cam=cam_guiana,
               t_fly=(0.00, 0.82), t_pull=(1.02, 1.85), row=0.525, from_map=True),
    ], x0=0.135, px_per_km=1.08, diff=("SPAIN", "BRAZIL"))
    cs.draw(frame, t)

Style follows comp's measure stroke (7 px bright core, 2.6 px dark keyline on
each side, no blurred halo): a ribbon that is read at a glance is the same ink
on the board as it was on the map, only thicker because it is nearer.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920

CREAM = (255, 244, 220)
GOLD = (231, 189, 120)
GOLD_READ = (255, 214, 96)      # the reading on a dimmed plate: brighter than its tail
DARK = (12, 10, 9)
SEA = (10, 26, 36)

FONT_DIR = str(Path(__file__).resolve().parents[1] / "assets" / "fonts") + "/"
NAME_FONT = "Cinzel-Bold.ttf"
NUM_FONT = "PlayfairDisplay-Bold.ttf"

CORE = 11.0          # ribbon core, px (a measure is 7 on the plate; nearer = wider)
EDGE = 3.2           # dark keyline each side
END_TICK = 26.0      # perpendicular end tick, px


# ----------------------------------------------------------------- geometry
def _dist(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])


def arc_len(pts):
    return [0.0] + _cumsum(pts)


def _cumsum(pts):
    out, s = [], 0.0
    for a, b in zip(pts, pts[1:]):
        s += _dist(a, b)
        out.append(s)
    return out


def resample(pts, n):
    """n points spaced evenly along the polyline (shape unchanged)."""
    cum = arc_len(pts)
    L = cum[-1]
    if L <= 1e-9 or len(pts) < 2:
        return [tuple(pts[0])] * n
    out, j = [], 0
    for i in range(n):
        s = L * i / (n - 1)
        while j < len(cum) - 2 and cum[j + 1] < s:
            j += 1
        seg = cum[j + 1] - cum[j]
        f = 0.0 if seg <= 1e-12 else (s - cum[j]) / seg
        a, b = pts[j], pts[j + 1]
        out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
    return out


def canonical(pts):
    """Chord-aligned shape: first point at the origin, chord along +x, the
    shape's own arc length kept. Returns (canonical_pts, arc_len, chord_ang)."""
    p0, p1 = pts[0], pts[-1]
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    c, s = math.cos(-ang), math.sin(-ang)
    out = [((x - p0[0]) * c - (y - p0[1]) * s,
            (x - p0[0]) * s + (y - p0[1]) * c) for x, y in pts]
    return out, arc_len(out)[-1], ang


def _rot(pts, ang):
    c, s = math.cos(ang), math.sin(ang)
    return [(x * c - y * s, x * s + y * c) for x, y in pts]


def _place(pts, origin, ang, scale):
    c, s = math.cos(ang), math.sin(ang)
    ox, oy = origin
    return [(ox + (x * c - y * s) * scale, oy + (x * s + y * c) * scale)
            for x, y in pts]


def pull(pts, front, origin, length):
    """The pinned-left-end pull.

    Everything up to `front` of the arc length is already on the row (a straight
    line from `origin`); the remaining rope keeps its own shape and is carried
    rigidly by the point that is being pulled, so the loose part swings down as
    the line comes taut. At front 1 every vertex is on the row.

    `pts` must be the chord-aligned shape whose arc length is `length`.
    """
    o = (float(origin[0]), float(origin[1]))
    cum = arc_len(pts)
    L = cum[-1]
    if front >= 0.9995 or L <= 1e-9:
        return [(o[0] + s * (length / L), o[1]) for s in cum]
    front = max(0.0, min(1.0, float(front)))
    s_front = L * front
    j = 0
    while j < len(cum) - 2 and cum[j + 1] < s_front:
        j += 1
    seg = max(1e-9, cum[j + 1] - cum[j])
    f = max(0.0, min(1.0, (s_front - cum[j]) / seg))
    pf = (pts[j][0] + (pts[j + 1][0] - pts[j][0]) * f,
          pts[j][1] + (pts[j + 1][1] - pts[j][1]) * f)
    tf = (o[0] + s_front * (length / L), o[1])
    dx, dy = tf[0] - pf[0], tf[1] - pf[1]
    tail = []
    for k, p in enumerate(pts):
        if cum[k] <= s_front:
            tail.append(None)
        else:
            tail.append((p[0] + dx, p[1] + dy))
    # The loose end swings round as it is pulled: a rigid tail keeps the chord's
    # angle and the line reads as a bent ruler (a hard corner at the pull
    # point). Rotating the tail about that point by the chord angle it has left
    # brings it to the row as it comes taut, so the pull reads as one motion.
    live = [p for p in tail if p is not None]
    if live:
        psi = math.atan2(live[-1][1] - tf[1], live[-1][0] - tf[0])
        ang = -psi * front
        c, s_ = math.cos(ang), math.sin(ang)
        for i, p in enumerate(tail):
            if p is None:
                continue
            rx, ry = p[0] - tf[0], p[1] - tf[1]
            tail[i] = (tf[0] + rx * c - ry * s_, tf[1] + rx * s_ + ry * c)
    out = [(o[0] + cum[k] * (length / L), o[1]) if tail[k] is None else tail[k]
           for k in range(len(pts))]
    return out


# ----------------------------------------------------------------- easing
def ease_io(u):
    u = max(0.0, min(1.0, u))
    return 4 * u * u * u if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def ease_out(u):
    u = max(0.0, min(1.0, u))
    return 1 - (1 - u) ** 3


def _span(t, a, b):
    if b <= a:
        return 1.0 if t >= b else 0.0
    return max(0.0, min(1.0, (t - a) / (b - a)))


# ----------------------------------------------------------------- drawing
_FONTS = {}


def font(name, size):
    key = (name, int(size))
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(FONT_DIR + name, int(size))
    return _FONTS[key]


def text_sprite(text, size, col, fontname=NAME_FONT, track=0.0):
    """A tight sprite (alpha) of one line, letter-spaced by `track` ems."""
    f = font(fontname, size)
    if track:
        widths = [f.getlength(ch) for ch in text]
        tw = int(sum(widths) + track * size * max(0, len(text) - 1)) + 8
    else:
        tw = int(f.getlength(text)) + 8
    th = int(size * 1.45)
    spr = Image.new("RGBA", (max(2, tw), max(2, th)), (0, 0, 0, 0))
    d = ImageDraw.Draw(spr)
    if track:
        x = 4
        for ch, w in zip(text, widths):
            d.text((x, 0), ch, font=f, fill=col + (255,))
            x += w + track * size
    else:
        d.text((4, 0), text, font=f, fill=col + (255,))
    spr = spr.crop(spr.getbbox() or (0, 0, 1, 1))
    return spr


def _hollow(pts, width, col, alpha):
    """Two passes: the dark keyline grown by EDGE, then the core on top."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.line(pts, fill=DARK + (int(224 * alpha),), width=int(round(width + 2 * EDGE)),
           joint="curve")
    d.line(pts, fill=col + (int(255 * alpha),), width=int(round(width)), joint="curve")
    for p in (pts[0], pts[-1]):
        r = (width + 2 * EDGE) / 2.0
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=DARK + (int(224 * alpha),))
        r2 = width / 2.0
        d.ellipse([p[0] - r2, p[1] - r2, p[0] + r2, p[1] + r2], fill=col + (int(255 * alpha),))
    return lay


class Ribbon:
    """One border: the ink, the length it stands for, how it gets to the board."""

    def __init__(self, pts, km, name="", cam=None, col=CREAM, row=0.5,
                 t_fly=(0.0, 0.8), t_pull=(0.0, 0.8), from_map=True,
                 fly_from=None, number=None, number_fs=52, name_fs=46,
                 width=CORE, lift=(0.0, 0.18), label_t=None, tick=True):
        self.pts_map = [(float(a), float(b)) for a, b in pts]
        self.km = float(km)
        self.name = name
        self.number = number or f"{km:,.0f} km"
        self.cam = cam
        self.col = tuple(col)
        self.row = float(row)
        self.t_fly = tuple(t_fly)
        self.t_pull = tuple(t_pull)
        self.from_map = bool(from_map)
        self.fly_from = fly_from
        self.number_fs = number_fs
        self.name_fs = name_fs
        self.width = float(width)
        self.lift = tuple(lift)
        self.label_t = label_t if label_t is not None else t_fly[1]
        self.tick = tick
        # shape in its own frame, straight from the map polyline
        self.screen = [cam(*p) for p in self.pts_map] if cam is not None else list(self.pts_map)
        self.canon, self.arc, self.map_ang = canonical(self.screen)
        self.p0_map = self.screen[0]
        self.length = None          # px on the board, set by the sheet

    # ---- state
    def state(self, t, x0, px_per_km):
        """(points, alpha, shadow) of this ribbon at t."""
        length = self.km * px_per_km
        self.length = length
        origin = (x0, self.row * H)
        a_fly = _span(t, *self.t_fly)
        u = ease_io(a_fly)
        src_o = self.p0_map if self.from_map else (
            self.fly_from if self.fly_from else (-260.0, self.row * H - 120.0))
        src_ang = self.map_ang if self.from_map else 0.0
        sc_on_map = 1.0 if self.from_map else (length / max(1e-6, self.arc))
        o = (src_o[0] + (origin[0] - src_o[0]) * u,
             src_o[1] + (origin[1] - src_o[1]) * u)
        ang = src_ang + (0.0 - src_ang) * u
        sc = sc_on_map + (length / max(1e-6, self.arc) - sc_on_map) * u
        pts = _place(self.canon, o, ang, sc)
        # peel: a short rise before the flight, and a shadow that only exists
        # once the ink has left the paper
        lift_u = _span(t, *self.lift) if self.lift[1] > self.lift[0] else 1.0
        if t < self.t_fly[0]:
            pts = [(x, y - 22.0 * ease_out(lift_u)) for x, y in pts]
        shadow = ease_out(lift_u) * (1.0 - 0.55 * u)
        # pull: straight from the pinned left end
        p_u = _span(t, *self.t_pull)
        if p_u > 0.0:
            fixed = _place(self.canon, origin, 0.0, length / max(1e-6, self.arc))
            pts = pull(fixed, ease_io(p_u) if p_u < 1.0 else 1.0, origin, length)
        # a ribbon that is not coming off the visible map is not on screen
        # until it is thrown in: it must not peek in from the frame edge
        alpha = 1.0 if self.from_map else _span(t, self.t_fly[0], self.t_fly[0] + 0.12)
        if alpha <= 0.02:
            shadow = 0.0
        return pts, alpha, shadow

    def label_alpha(self, t):
        return _span(t, self.label_t, self.label_t + 0.22)


class CutoutStraighten:
    """The board: N ribbons, one true scale, one comparison."""

    def __init__(self, ribbons, x0=0.135, px_per_km=1.08, dim=None,
                 dim_col=SEA, diff=None, diff_col=GOLD, guide=True,
                 gap_label=None, caption_top=None, ghost=True):
        self.ribbons = list(ribbons)
        self.x0 = float(x0) * W if x0 <= 1.0 else float(x0)
        self.ppk = float(px_per_km)
        self.dim = dim                      # (t0, t1, max) veil over the plate
        self.dim_col = tuple(dim_col)
        self.diff = diff                    # (short_name, long_name)
        self.diff_col = tuple(diff_col)
        self.guide = guide
        self.gap_label = gap_label
        self.caption_top = caption_top
        self.ghost = ghost
        self._boxes = []

    # ---- from an episode (no per-episode Python at all)
    @classmethod
    def from_story(cls, beat, resolve, cam_factory=None):
        """Build the board from `beat["cutout"]` in story_v2.json.

        `resolve(ref)` returns (lon/lat polyline, camera tuple or None) for a
        ribbon's `measure` reference — how a story names the line it already
        drew in an earlier cut. Nothing in the spec is specific to France and
        Brazil: an episode declares N ribbons, each with its own km, row,
        camera and timing, and any two of them can be the comparison.

            "cutout": {
              "x0": 0.135, "px_per_km": 1.08, "dim": [0.08, 0.95, 0.80],
              "diff": ["SPAIN", "BRAZIL"], "gap_label": "107 km",
              "ribbons": [
                {"measure": ["c4_guiana", "730 km"], "km": 730, "name": "BRAZIL",
                 "row": 0.495, "cam": [-52.8, 3.4, 9.0], "from_map": true,
                 "fly": [0.26, 0.72], "pull": [0.80, 1.55], "label_t": 1.30,
                 "lift": [0.08, 0.28]},
                {"measure": ["c2_pyrenees", "623 km"], "km": 623, "name": "SPAIN",
                 "row": 0.325, "cam": [0.3, 43.3, 15.0], "from_map": false,
                 "fly_from": [-0.30, 0.16], "fly": [1.55, 1.85],
                 "pull": [1.85, 2.60], "label_t": 2.35}
              ]
            }
        """
        spec = beat.get("cutout") or {}
        ribbons = []
        for r in spec.get("ribbons") or []:
            pts, cam_tuple = resolve(r.get("measure"))
            cam = None
            if cam_factory is not None:
                cam = cam_factory(*(r.get("cam") or cam_tuple))
            ff = r.get("fly_from_px")
            if ff is None and r.get("fly_from") is not None:
                ff = (float(r["fly_from"][0]) * W, float(r["fly_from"][1]) * H)
            ribbons.append(Ribbon(
                pts, r["km"], r.get("name", ""), cam,
                col=tuple(r.get("col") or CREAM), row=r.get("row", 0.5),
                t_fly=tuple(r.get("fly") or (0.0, 0.8)),
                t_pull=tuple(r.get("pull") or (0.0, 0.8)),
                from_map=bool(r.get("from_map", True)),
                fly_from=tuple(ff) if ff is not None else None,
                number=r.get("number"), number_fs=r.get("number_fs", 58),
                name_fs=r.get("name_fs", 54), width=r.get("width", CORE),
                lift=tuple(r.get("lift") or (0.0, 0.18)),
                label_t=r.get("label_t"), tick=bool(r.get("tick", True))))
        dim = spec.get("dim")
        return cls(ribbons, x0=spec.get("x0", 0.135), px_per_km=spec.get("px_per_km", 1.08),
                   dim=tuple(dim) if dim else None,
                   diff=tuple(spec["diff"]) if spec.get("diff") else None,
                   gap_label=spec.get("gap_label"), ghost=bool(spec.get("ghost", True)))

    # ---- helpers
    def _by_name(self, n):
        for r in self.ribbons:
            if r.name == n:
                return r
        return None

    def dim_alpha(self, t):
        if not self.dim:
            return 0.0
        a = _span(t, self.dim[0], self.dim[1])
        return float(self.dim[2]) * ease_io(a)

    def boxes(self, t):
        """Every text this layer paints, as boxes, for the overlap audit."""
        out = []
        for r in self.ribbons:
            la = r.label_alpha(t)
            if la <= 0.02:
                continue
            pts, _a, _s = r.state(t, self.x0, self.ppk)
            row = r.row * H
            name = text_sprite(r.name, r.name_fs, r.col, NAME_FONT, 0.06)
            out.append((f"cutout:{r.name}", (self.x0, row - 32 - name.height,
                                             self.x0 + name.width, row - 32)))
            num = text_sprite(r.number, r.number_fs, r.col, NUM_FONT, 0.0)
            ex = self.x0 + r.km * self.ppk
            out.append((f"cutout:{r.number}", (ex - num.width / 2, row - 30 - num.height,
                                               ex + num.width / 2, row - 30)))
        if self.diff and self.gap_label:
            s = self._by_name(self.diff[0])
            l = self._by_name(self.diff[1])
            if s is not None and l is not None:
                g = _span(t, self._diff_t(s, l) + 0.20, self._diff_t(s, l) + 0.80)
                if g > 0.5:
                    spr = text_sprite(self.gap_label, 58, GOLD_READ, NUM_FONT, 0.0)
                    xm = self.x0 + (s.km + (l.km - s.km) / 2) * self.ppk
                    y = l.row * H + 34
                    out.append(("cutout:gap", (xm - spr.width / 2, y,
                                               xm + spr.width / 2, y + spr.height)))
        return out

    # ---- paint
    def draw(self, fr, t):
        """Paint onto an RGBA frame in place."""
        if not isinstance(fr, Image.Image) or fr.mode != "RGBA":
            raise ValueError("CutoutStraighten.draw needs an RGBA frame")
        veil = self.dim_alpha(t)
        if veil > 0.002:
            over = Image.new("RGBA", fr.size, self.dim_col + (int(255 * veil),))
            fr.alpha_composite(over)
        states = [(r,) + r.state(t, self.x0, self.ppk) for r in self.ribbons]
        # ghost of where each line was lifted from (the imprint it leaves)
        if self.ghost:
            lay = Image.new("RGBA", fr.size, (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            for r, _p, _a, sh in states:
                if not r.from_map:
                    continue
                g = _span(t, r.t_fly[0], r.t_fly[0] + 0.25)
                if g <= 0.02:
                    continue
                a = int(90 * (1.0 - 0.35 * g))
                d.line(r.screen, fill=r.col + (a,), width=5)
            fr.alpha_composite(lay)
        # shadows first, then ink: the board is read bottom-up
        sh = Image.new("RGBA", fr.size, (0, 0, 0, 0))
        ds = ImageDraw.Draw(sh)
        for r, pts, a, s in states:
            if s <= 0.02 or a <= 0.02:
                continue
            ds.line(pts, fill=(0, 0, 0, int(150 * s)), width=int(round(r.width + 2 * EDGE)),
                    joint="curve")
        fr.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)))
        for r, pts, a, _s in states:
            if a <= 0.02:
                continue
            lay = _hollow(pts, r.width, r.col, a)
            if r.tick:
                d = ImageDraw.Draw(lay)
                for p, q in ((pts[0], pts[min(6, len(pts) - 1)]), (pts[-1], pts[max(0, len(pts) - 7)])):
                    dx, dy = p[0] - q[0], p[1] - q[1]
                    n = math.hypot(dx, dy) or 1.0
                    nx, ny = -dy / n, dx / n
                    d.line([(p[0] - nx * END_TICK, p[1] - ny * END_TICK),
                            (p[0] + nx * END_TICK, p[1] + ny * END_TICK)],
                           fill=DARK + (int(200 * a),), width=int(r.width + 2 * EDGE))
                    d.line([(p[0] - nx * END_TICK, p[1] - ny * END_TICK),
                            (p[0] + nx * END_TICK, p[1] + ny * END_TICK)],
                           fill=r.col + (int(255 * a),), width=int(r.width))
            fr.alpha_composite(lay)
        # names + numbers
        for r, pts, _a, _s in states:
            la = r.label_alpha(t)
            if la <= 0.02:
                continue
            row = r.row * H
            name = text_sprite(r.name, r.name_fs, r.col, NAME_FONT, 0.06)
            self._paste(fr, name, self.x0, row - 32 - name.height, la)
            num = text_sprite(r.number, r.number_fs, r.col, NUM_FONT, 0.0)
            ex = self.x0 + r.km * self.ppk
            self._paste(fr, num, ex - num.width / 2, row - 30 - num.height, la)
        # the difference: dashed drop from the shorter end, gold tail, reading
        if self.diff:
            s, l = self._by_name(self.diff[0]), self._by_name(self.diff[1])
            if s is not None and l is not None:
                self._draw_diff(fr, t, s, l)

    @staticmethod
    def _diff_t(s, l):
        """The difference is drawn only once both ribbons are straight."""
        return max(s.t_pull[1], l.t_pull[1]) + 0.10

    def _paste(self, fr, spr, x, y, alpha, tint=None):
        if tint is not None:
            spr = spr.copy()
            a0 = spr.getchannel("A")
            spr = Image.new("RGBA", spr.size, tuple(tint) + (0,))
            spr.putalpha(a0)
        if alpha < 0.999:
            a = spr.getchannel("A").point(lambda v: int(v * alpha))
            spr = spr.copy()
            spr.putalpha(a)
        fr.alpha_composite(spr, (int(x), int(y)))

    def _draw_diff(self, fr, t, s, l):
        t_diff = self._diff_t(s, l)
        grow = _span(t, t_diff, t_diff + 0.60)
        if grow <= 0.01:
            return
        row_s, row_l = s.row * H, l.row * H
        x_start = self.x0 + s.km * self.ppk
        x_end = self.x0 + l.km * self.ppk
        lay = Image.new("RGBA", fr.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        if self.guide:
            g = max(0.0, min(1.0, grow / 0.45))
            ys = row_s + (row_l - row_s) * ease_out(g)
            y = row_s + 16
            while y < ys - 6:
                d.line([(x_start, y), (x_start, min(ys - 4, y + 14))],
                       fill=(255, 255, 255, 120), width=4)
                y += 30
        xe = x_start + (x_end - x_start) * ease_out(max(0.0, (grow - 0.25) / 0.75))
        if xe > x_start + 2:
            d.line([(x_start, row_l), (xe, row_l)],
                   fill=DARK + (230,), width=int(l.width + 2 * EDGE))
            d.line([(x_start, row_l), (xe, row_l)], fill=self.diff_col + (255,),
                   width=int(l.width))
            r = l.width / 2.0
            d.ellipse([xe - r, row_l - r, xe + r, row_l + r], fill=self.diff_col + (255,))
        fr.alpha_composite(lay)
        if self.gap_label and grow > 0.5:
            a = _span(grow, 0.5, 1.0)
            spr = text_sprite(self.gap_label, 58, GOLD_READ, NUM_FONT, 0.0)
            xm = self.x0 + (s.km + (l.km - s.km) / 2) * self.ppk
            # a reading this small has to survive the dimmed plate under it
            self._paste(fr, spr, xm - spr.width / 2 + 2, row_l + 34 + 2, a * 0.45,
                        tint=(0, 0, 0))
            self._paste(fr, spr, xm - spr.width / 2, row_l + 34, a)


# ----------------------------------------------------------------- story glue
def resolve_from_story(story):
    """`resolve(ref)` for `CutoutStraighten.from_story`, straight from a story.

    A ribbon names the line it wants with `measure: [beat_id, text]` — the measure
    that cut already drew on the map. The camera is the one that cut was drawn
    with (its first key), so the shape comes off the plate at the place and size
    it was seen at, which is what makes the peel read as the same ink.
    """
    def resolve(ref):
        bid, text = (ref + [None])[:2] if isinstance(ref, (list, tuple)) else (ref, None)
        for b in story.get("beats") or []:
            if b.get("id") != bid:
                continue
            for o in b.get("overlays") or []:
                if o.get("kind") != "measure":
                    continue
                if text is not None and o.get("text") != text:
                    continue
                moves = (b.get("cam") or {}).get("moves") or []
                cam_t = tuple(moves[0][1:]) if moves else None
                return o["pts"], cam_t
        raise KeyError(ref)
    return resolve


def board_for_beat(story, beat, cam_factory=None):
    """The board a beat declares in `beat["cutout"]`, resolved against its story.

    The renderer and the QC gates both come through here, so what is painted and
    what is measured can never be two different boards.
    """
    return CutoutStraighten.from_story(beat, resolve_from_story(story),
                                       cam_factory=cam_factory)


# ----------------------------------------------------------------- demo
def _demo():
    """Two real border polylines, 12 frames of the peel and the pull."""
    import json
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import gv2

    src = json.loads((Path(__file__).resolve().parents[1] / "episodes" / "v2"
                      / "france_brazil_border" / "story_v2.json").read_text())

    def measure(bid, text):
        for b in src["beats"]:
            if b["id"] == bid:
                for o in b["overlays"]:
                    if o["kind"] == "measure" and o.get("text") == text:
                        return o
        raise KeyError(text)

    cs = CutoutStraighten([
        Ribbon(measure("b08_730", "730 km")["pts"], 730, "BRAZIL",
               gv2.Cam(-52.8, 3.4, 9.0), t_fly=(0.10, 0.82), t_pull=(1.02, 1.85),
               row=0.525, lift=(0.10, 0.32), label_t=1.55),
        Ribbon(measure("b02_spain", "623 km")["pts"], 623, "SPAIN",
               gv2.Cam(0.3, 43.3, 15.0), t_fly=(1.85, 2.30), t_pull=(2.10, 2.95),
               row=0.345, from_map=True, fly_from=(-300.0, 250.0),
               label_t=2.70, lift=(0.0, 0.0)),
    ], dim=(0.10, 0.75, 0.80), diff=("SPAIN", "BRAZIL"), gap_label="107 km")

    out = str(Path("/tmp/cutout_demo"))
    import os
    os.makedirs(out, exist_ok=True)
    for i, t in enumerate([0.0, 0.2, 0.5, 0.9, 1.3, 1.9, 2.2, 2.6, 3.1, 3.6, 4.2, 4.6]):
        fr = Image.new("RGBA", (W, H), (30, 52, 62, 255))
        cs.draw(fr, t)
        fr.convert("RGB").save(f"{out}/t{i:02d}.png")
    print("demo ->", out, "boxes@4.6", len(cs.boxes(4.6)))


if __name__ == "__main__":
    _demo()
