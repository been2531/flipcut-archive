#!/usr/bin/env python3
"""Shared drawing kit for the episode renderer: captions, ship sprites, wakes, ocean, screen mapping.

Everything here is pure (input -> pixels); nothing decides *when* a shot is used. That decision
lives in the episode spec + selector (episode_stage.py), and the frame loop lives in
episode_render.py. render_full_episode.py keeps its CLI as a thin wrapper over the same code.
"""
from __future__ import annotations

import math

import cv2
import numpy as np
import yaml
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS_DIR = HERE / "assets"
import ggt_env as GE  # noqa: E402,F401
import camera_planner as CP  # noqa: E402
import multi_plate as MP  # noqa: E402
import render_event_test as R  # noqa: E402

W, H, FPS = R.W, R.H, R.FPS
YELLOW, WHITE, RED = R.YELLOW, R.WHITE, (228, 68, 52, 245)
RULES = yaml.safe_load((HERE / "rules.yaml").read_text())
SUB_MAX_W = float(RULES["motion_strip_qc"]["subtitle_max_width_px"])


# Caption outline is 4 px. The width budget includes both sides plus a little
# of the drop shadow, so a line that fits here still fits the 848 px gate.
CAPTION_STROKE_PX = 4
CAPTION_STROKE_PAD = 10.0

# Particles that glue a geographic name together ("Strait of Hormuz", "el-Mandeb").
# A general tokenization rule: nothing here is an episode's place list.
_NAME_PARTICLES = frozenset({
    "of", "de", "da", "di", "du", "del", "della", "van", "von", "bin", "ibn",
    "el", "al", "la", "le", "st", "saint", "das", "dos", "der", "den", "ten", "ter",
})
_HYPHEN_PARTICLES = ("el-", "al-", "de-", "da-", "di-", "du-", "van-", "von-",
                     "bin-", "ibn-", "st-")
# Capitalized only because they open a sentence. They are not a name token.
_FUNCTION_WORDS = frozenset({
    "a", "an", "the", "at", "in", "on", "to", "for", "from", "by", "but", "and",
    "or", "so", "then", "with", "as", "if", "when", "after", "before", "into",
    "over", "under", "through", "around", "about", "just", "its", "their", "his",
    "her", "was", "were", "is", "are", "been", "one", "that", "this", "it", "of",
})


def _caption_core(text: str) -> str:
    return str(text or "").strip(".,;:!?\"'“”()[]")


def _caption_title(text: str) -> bool:
    """Title Case, an internal capital, or a short all-caps token. Not a function word."""
    c = _caption_core(text)
    if len(c) < 2 or not c[0].isupper():
        return False
    if c.lower() in _FUNCTION_WORDS:
        return False
    rest = c[1:]
    if any(ch.islower() for ch in rest):
        return True
    return c.isalpha() and c.isupper()


def _caption_hyphen_name(text: str) -> bool:
    """``el-Mandeb``, ``al-Basra``, ``Jean-Paul``: a hyphenated name piece."""
    c = _caption_core(text)
    if "-" not in c:
        return False
    low = c.lower()
    if any(low.startswith(p) for p in _HYPHEN_PARTICLES):
        return True
    parts = [p for p in c.split("-") if p]
    return any(p[:1].isupper() for p in parts)


def _caption_particle(text: str) -> bool:
    c = _caption_core(text).lower()
    if c in _NAME_PARTICLES:
        return True
    return any(c.startswith(p) for p in _HYPHEN_PARTICLES)


def _caption_name_token(text: str) -> bool:
    return _caption_title(text) or _caption_hyphen_name(text)


def caption_atoms(words: list[dict]) -> list[list[dict]]:
    """Group a proper name into one atom so the chunker cannot split it.

    A name is a run of Title-Case / hyphenated tokens, with a particle
    (``of``, ``de``, ``el-``) allowed between them. ``Bab el-Mandeb``,
    ``Suez Canal``, ``Red Sea``, ``Strait of Hormuz`` and ``Panama Canal``
    stay together. A capitalized function word that only opens the sentence
    does not start a name.
    """
    atoms: list[list[dict]] = []
    i, n = 0, len(words)
    while i < n:
        if not _caption_name_token(words[i]["text"]):
            atoms.append([words[i]])
            i += 1
            continue
        j = i + 1
        while j < n:
            if _caption_name_token(words[j]["text"]):
                j += 1
                continue
            if (j + 1 < n and _caption_particle(words[j]["text"])
                    and _caption_name_token(words[j + 1]["text"])):
                j += 2
                continue
            break
        atoms.append(words[i:j])
        i = j
    return atoms


def caption_chunks(words: list[dict], f_cap, max_w: float, max_words: int = 4, space: float = 14.0) -> list[list[dict]]:
    """Greedy 1-line chunks: <= max_words and ink width (incl. the stroke) <= max_w.

    A multi-word proper name is one atom. It moves to the next line rather than
    breaking, and it may pass the word cap when the whole name still fits the
    width. A name wider than the line on its own falls back to word splits.
    """
    d = ImageDraw.Draw(Image.new("L", (8, 8)))

    def width_of(token: dict) -> float:
        return float(d.textlength(token["text"], font=f_cap))

    chunks, cur, cur_w = [], [], 0.0

    def flush():
        nonlocal cur, cur_w
        if cur:
            chunks.append(cur)
        cur, cur_w = [], 0.0

    def append_token(token: dict, ww: float):
        nonlocal cur_w
        add = ww + (space if cur else 0.0)
        cur.append(token)
        cur_w += add

    for atom in caption_atoms(words):
        widths = [width_of(w) for w in atom]
        atom_w = sum(widths) + space * (len(atom) - 1)
        multi = len(atom) > 1
        fits_line = atom_w + CAPTION_STROKE_PAD <= max_w
        if multi and fits_line:
            need = atom_w + (space if cur else 0.0)
            if cur and (len(cur) + len(atom) > max_words or cur_w + need + CAPTION_STROKE_PAD > max_w):
                flush()
            for token, ww in zip(atom, widths):
                append_token(token, ww)
            continue
        for token, ww in zip(atom, widths):
            add = ww + (space if cur else 0.0)
            if cur and (len(cur) >= max_words or cur_w + add + CAPTION_STROKE_PAD > max_w):
                flush()
            append_token(token, ww)
    flush()
    return chunks


def draw_captions(ov, chunks, t_local, f_cap, space=14.0):
    if not chunks:
        return
    active = chunks[-1]
    for ch in chunks:
        if t_local <= ch[-1]["t0"] + ch[-1]["dur"] + 0.18:
            active = ch
            break
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    widths = [d.textlength(w["text"], font=f_cap) for w in active]
    total = sum(widths) + space * (len(active) - 1)
    asc, _ = f_cap.getmetrics()
    y_base = float(R.CAPTION_CENTER_Y) + asc * 0.42
    x = (W - total) * 0.5
    for w, ww in zip(active, widths):
        on = w["t0"] <= t_local <= w["t0"] + w["dur"] + 0.14
        # Heavier outline and a denser drop shadow, so the line stays readable
        # on photographic land. The shadow sits on the glyph; it does not open
        # a second caption band.
        R.draw_stroked_text(ov, (x, y_base), w["text"], f_cap, fill=YELLOW if on else WHITE,
                            stroke_px=CAPTION_STROKE_PX, shadow_r=6, shadow_off=(2, 3),
                            anchor="ls", shadow_alpha=220)
        x += ww + space


def load_country(gj: dict, name: str):
    return [shape(f["geometry"]) for f in gj["features"] if (f["properties"].get("name") or "") == name]


def rings_of(geom) -> list[list[tuple[float, float]]]:
    polys = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
    return [list(p.exterior.coords) for p in polys if not p.is_empty]


def dashed(d, pts, on=24.0, off=16.0, fill=(255, 201, 60, 235), width=7):
    """Screen-space dashes: constant dash length at any zoom (no dash 'scale pop')."""
    carry, drawing = 0.0, True
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg < 1e-4:
            continue
        pos = 0.0
        while pos < seg:
            lim = (on if drawing else off) - carry
            step = min(lim, seg - pos)
            if drawing and step > 0:
                a, b = pos / seg, (pos + step) / seg
                d.line([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)], fill=fill, width=width)
            pos += step
            carry += step
            if carry >= (on if drawing else off) - 1e-6:
                carry, drawing = 0.0, not drawing


def _clip_box(pts, pad: float, w: int, h: int) -> tuple[int, int, int, int] | None:
    if not pts:
        return None
    xs = [float(p[0]) for p in pts]
    ys = [float(p[1]) for p in pts]
    x0 = max(0, int(math.floor(min(xs) - pad)))
    y0 = max(0, int(math.floor(min(ys) - pad)))
    x1 = min(int(w), int(math.ceil(max(xs) + pad)))
    y1 = min(int(h), int(math.ceil(max(ys) + pad)))
    if x1 - x0 < 2 or y1 - y0 < 2:
        return None
    return x0, y0, x1, y1


def _decimate_screen(pts: list[tuple[float, float]], min_px: float = 0.75) -> list[tuple[float, float]]:
    """Drop sub-pixel stairs. The kept line stays within ``min_px`` of the original."""
    if len(pts) < 3:
        return list(pts)
    out = [pts[0]]
    for p in pts[1:-1]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) >= min_px:
            out.append(p)
    if out[-1] != pts[-1]:
        out.append(pts[-1])
    return out


def _dash_runs(pts: list[tuple[float, float]], on: float, off: float) -> list[list[tuple[float, float]]]:
    runs: list[list[tuple[float, float]]] = []
    carry, drawing = 0.0, True
    cur: list[tuple[float, float]] = []
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg < 1e-4:
            continue
        pos = 0.0
        while pos < seg:
            lim = (on if drawing else off) - carry
            step = min(lim, seg - pos)
            a, b = pos / seg, (pos + step) / seg
            p0 = (x0 + (x1 - x0) * a, y0 + (y1 - y0) * a)
            p1 = (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)
            if drawing and step > 0.4:
                if not cur:
                    cur = [p0]
                cur.append(p1)
            pos += step
            carry += step
            if carry >= (on if drawing else off) - 1e-6:
                if drawing and cur:
                    runs.append(cur)
                    cur = []
                carry, drawing = 0.0, not drawing
    if cur:
        runs.append(cur)
    return runs


def _over_rgba(dst: np.ndarray, rgb: tuple, alpha: np.ndarray) -> None:
    a = np.clip(alpha, 0.0, 1.0)[..., None]
    src = np.array(rgb[:3], np.float32)
    dst[..., :3] = src * a + dst[..., :3] * (1.0 - a)
    dst[..., 3] = dst[..., 3] * (1.0 - a[..., 0]) + 255.0 * a[..., 0]


def paint_aa_route(ov: Image.Image, pts: list, *, core: tuple, halo: tuple,
                   core_w: float, halo_w: float, dashed: bool = False,
                   dash: tuple = (24.0, 15.0), arrow: bool = False,
                   arrow_size: float = 14.0, scale: int = 3) -> None:
    """Anti-aliased route stroke: dark halo, then the measured core width.

    Drawn into a 3x mask with ``LINE_AA`` and downsampled. The halo is a soft
    blur of the outline (``path_line.outline_px``) under a crisp core
    (``path_line.width_px``). Endpoints are the caller's; this only paints.
    """
    pts = _decimate_screen([(float(p[0]), float(p[1])) for p in pts])
    if len(pts) < 2 or core_w <= 0:
        return
    pad = float(halo_w) + float(arrow_size) + 8.0
    box = _clip_box(pts, pad, ov.width, ov.height)
    if box is None:
        return
    x0, y0, x1, y1 = box
    s = max(2, int(scale))
    # A route that fills the frame does not need a 3x buffer the size of the plate.
    if (y1 - y0) * (x1 - x0) * s * s > 6_000_000:
        s = 2
    th, tw = (y1 - y0) * s, (x1 - x0) * s

    def cv_pts(run):
        arr = np.array([[(p[0] - x0) * s, (p[1] - y0) * s] for p in run], np.int32)
        return arr.reshape(-1, 1, 2)

    runs = _dash_runs(pts, float(dash[0]), float(dash[1])) if dashed else [pts]
    halo_m = np.zeros((th, tw), np.uint8)
    core_m = np.zeros((th, tw), np.uint8)
    hw = max(1, int(round(float(halo_w) * s)))
    cw = max(1, int(round(float(core_w) * s)))
    for run in runs:
        if len(run) < 2:
            continue
        poly = cv_pts(run)
        cv2.polylines(halo_m, [poly], False, 255, thickness=hw, lineType=cv2.LINE_AA)
        cv2.polylines(core_m, [poly], False, 255, thickness=cw, lineType=cv2.LINE_AA)
    if arrow and len(pts) >= 2:
        p0, p1 = pts[-2], pts[-1]
        ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        ca, sa = math.cos(ang), math.sin(ang)
        size = float(arrow_size)
        tip = (p1[0] + ca * size * 0.55, p1[1] + sa * size * 0.55)
        b1 = (p1[0] - ca * size * 0.70 - sa * size * 0.55, p1[1] - sa * size * 0.70 + ca * size * 0.55)
        b2 = (p1[0] - ca * size * 0.70 + sa * size * 0.55, p1[1] - sa * size * 0.70 - ca * size * 0.55)
        head = cv_pts([tip, b1, b2])
        cv2.fillConvexPoly(halo_m, head.reshape(-1, 2), 255, lineType=cv2.LINE_AA)
        cv2.fillConvexPoly(core_m, head.reshape(-1, 2), 255, lineType=cv2.LINE_AA)
    glow = cv2.GaussianBlur(halo_m, (0, 0), sigmaX=max(0.8, 1.4 * s))
    halo_s = cv2.resize(halo_m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    glow_s = cv2.resize(glow, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    core_s = cv2.resize(core_m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    tile = np.zeros((y1 - y0, x1 - x0, 4), np.float32)
    h_a = (halo[3] if len(halo) > 3 else 200) / 255.0
    c_a = (core[3] if len(core) > 3 else 235) / 255.0
    _over_rgba(tile, halo, np.maximum(halo_s, glow_s * 0.55) * h_a)
    _over_rgba(tile, core, core_s * c_a)
    ov.alpha_composite(Image.fromarray(np.clip(tile, 0, 255).astype(np.uint8), "RGBA"), (x0, y0))


def _composite_tile(ov: Image.Image, tile: Image.Image, origin: tuple[int, int], scale: int) -> None:
    if tile.width < 2 or tile.height < 2:
        return
    out = tile.resize((max(1, tile.width // scale), max(1, tile.height // scale)), Image.Resampling.LANCZOS)
    ov.alpha_composite(out, origin)


def draw_map_target(ov: Image.Image, x: float, y: float, *, t: float = 0.0, radius: float = 18.0,
                    alpha: float = 1.0, color: tuple = (255, 236, 168), scale: int = 3) -> None:
    """Editorial place mark: a soft halo, a pulsing ring, and a high-contrast dot.

    Supersampled. Not a teardrop pin.
    """
    a = max(0.0, min(1.0, float(alpha)))
    if a <= 0:
        return
    pulse = 0.5 + 0.5 * math.sin(float(t) * 4.2)
    r = float(radius) * (0.92 + 0.14 * pulse)
    pad = r * 1.8 + 8.0
    box = _clip_box([(x, y)], pad, ov.width, ov.height)
    if box is None:
        return
    x0, y0, x1, y1 = box
    s = max(2, int(scale))
    tile = Image.new("RGBA", ((x1 - x0) * s, (y1 - y0) * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)

    def P(px, py, rad):
        return ((px - x0) * s - rad, (py - y0) * s - rad, (px - x0) * s + rad, (py - y0) * s + rad)

    halo_r = r * 1.15 * s
    d.ellipse(P(x, y, halo_r), outline=(8, 10, 14, int(170 * a)), width=max(2, int(round(7.0 * s))))
    tile = tile.filter(ImageFilter.GaussianBlur(radius=1.5 * s))
    d = ImageDraw.Draw(tile)
    ring = r * s
    d.ellipse(P(x, y, ring), outline=(8, 10, 14, int(210 * a)), width=max(2, int(round(4.5 * s))))
    d.ellipse(P(x, y, ring), outline=tuple(color[:3]) + (int(235 * a),), width=max(2, int(round(2.4 * s))))
    inner = r * 0.62 * s
    d.ellipse(P(x, y, inner), outline=(8, 10, 14, int(160 * a * (0.45 + 0.55 * pulse))),
              width=max(1, int(round(1.6 * s))))
    dot = max(2.0, 3.4 * s)
    d.ellipse(P(x, y, dot + 1.6 * s), fill=(8, 10, 14, int(230 * a)))
    d.ellipse(P(x, y, dot), fill=(255, 250, 242, int(245 * a)))
    _composite_tile(ov, tile, (x0, y0), s)


def draw_vector_arrow(ov: Image.Image, p0: tuple[float, float], p1: tuple[float, float], *,
                      fill: tuple, width: float = 5.0, head: float = 16.0, scale: int = 3) -> None:
    """Supersampled arrow: dark halo under a crisp shaft and head."""
    paint_aa_route(ov, [p0, p1], core=fill, halo=(8, 10, 14, 200),
                   core_w=width, halo_w=width + 5.0, arrow=True, arrow_size=head, scale=scale)


def draw_reticle(ov: Image.Image, x: float, y: float, r: float, *, fill: tuple,
                 width: float = 3.0, ticks: bool = True, scale: int = 3) -> None:
    """Supersampled ring with a dark halo and optional cardinal ticks."""
    if r < 1.5:
        return
    pad = r * 1.5 + 10.0
    box = _clip_box([(x, y)], pad, ov.width, ov.height)
    if box is None:
        return
    x0, y0, x1, y1 = box
    s = max(2, int(scale))
    th, tw = (y1 - y0) * s, (x1 - x0) * s
    halo_m = np.zeros((th, tw), np.uint8)
    core_m = np.zeros((th, tw), np.uint8)
    cx, cy = int(round((x - x0) * s)), int(round((y - y0) * s))
    rad = int(round(r * s))
    hw = max(2, int(round((width + 4.0) * s)))
    cw = max(2, int(round(width * s)))
    cv2.circle(halo_m, (cx, cy), rad, 255, hw, lineType=cv2.LINE_AA)
    cv2.circle(core_m, (cx, cy), rad, 255, cw, lineType=cv2.LINE_AA)
    if ticks:
        gap, tip = int(round(r * 0.72 * s)), int(round(r * 1.22 * s))
        for ang in (0, 90, 180, 270):
            c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            p_a = (int(round(cx + c * gap)), int(round(cy + sn * gap)))
            p_b = (int(round(cx + c * tip)), int(round(cy + sn * tip)))
            cv2.line(halo_m, p_a, p_b, 255, hw, lineType=cv2.LINE_AA)
            cv2.line(core_m, p_a, p_b, 255, cw, lineType=cv2.LINE_AA)
    glow = cv2.GaussianBlur(halo_m, (0, 0), sigmaX=1.3 * s)
    halo_s = cv2.resize(halo_m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    glow_s = cv2.resize(glow, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    core_s = cv2.resize(core_m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    tile = np.zeros((y1 - y0, x1 - x0, 4), np.float32)
    fa = (fill[3] if len(fill) > 3 else 235) / 255.0
    _over_rgba(tile, (8, 10, 14, 210), np.maximum(halo_s, glow_s * 0.6) * 0.85)
    _over_rgba(tile, fill, core_s * fa)
    ov.alpha_composite(Image.fromarray(np.clip(tile, 0, 255).astype(np.uint8), "RGBA"), (x0, y0))


def draw_arrowhead(d: ImageDraw.ImageDraw, pts: list[tuple[float, float]], fill: tuple, outline: tuple, size: float = 16.0):
    if len(pts) < 2:
        return
    p0, p1 = pts[-2], pts[-1]
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    if dx * dx + dy * dy < 1e-4 and len(pts) >= 3:
        p0 = pts[-3]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ang = math.atan2(dy, dx)
    ca, sa = math.cos(ang), math.sin(ang)
    tip = (p1[0] + ca * size * 0.55, p1[1] + sa * size * 0.55)
    b1 = (p1[0] - ca * size * 0.7 - sa * size * 0.55, p1[1] - sa * size * 0.7 + ca * size * 0.55)
    b2 = (p1[0] - ca * size * 0.7 + sa * size * 0.55, p1[1] - sa * size * 0.7 - ca * size * 0.55)
    d.polygon([tip, b1, b2], fill=fill, outline=outline)


def load_ship_sprites() -> dict[str, Image.Image]:
    """Load vendored top-down photoreal ship & wake RGBA assets (+X bow convention)."""
    def prep(fn: str) -> Image.Image:
        im = Image.open(ASSETS_DIR / fn).convert("RGBA")
        # Gently calm saturation toward documentary tone
        arr = np.asarray(im, dtype=np.float32)
        hsv = cv2.cvtColor(arr[:, :, :3].astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
        hsv[:, :, 1] *= 0.88
        arr[:, :, :3] = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2RGB)
        return Image.fromarray(arr.astype(np.uint8), "RGBA")

    return {
        "container": prep("container_neopanamax_photoreal_3d.png"),
        "tanker": prep("tanker_vlcc_photoreal_3d.png"),
        "wake": Image.open(ASSETS_DIR / "wake_photoreal_matte.png").convert("RGBA"),
    }


def _wake_apex(im: Image.Image) -> tuple[float, float]:
    a = np.asarray(im)[:, :, 3]
    cols = np.where(a.max(axis=0) > 12)[0]
    if cols.size == 0:
        return im.width * 0.92, im.height * 0.5
    x = int(cols[-1])
    ys = np.where(a[:, x] > 12)[0]
    y = float(ys.mean()) if ys.size else im.height * 0.5
    return float(x), y


def _soften_wake(wk: Image.Image, energy: float, base_alpha: float) -> Image.Image:
    arr = np.asarray(wk, dtype=np.float32)
    h, w = arr.shape[:2]
    xs = np.linspace(0.08, 1.0, w, dtype=np.float32)  # tail -> apex (+X)
    fade = np.clip(xs ** 1.15, 0.0, 1.0)
    ys = np.abs(np.linspace(-1.0, 1.0, h, dtype=np.float32))
    lat = np.clip(1.0 - 0.25 * ys ** 2, 0.55, 1.0)
    alpha = arr[:, :, 3] * fade[None, :] * lat[:, None] * base_alpha * (0.25 + 0.75 * energy)
    rgb = arr[:, :, :3]
    luma = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    crush = np.clip((luma - 200.0) / 55.0, 0.0, 1.0)[..., None]
    rgb = rgb * (1.0 - 0.45 * crush) + np.array([168.0, 198.0, 204.0], np.float32) * (0.45 * crush)
    arr[:, :, :3] = rgb
    arr[:, :, 3] = alpha
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    return out.filter(ImageFilter.GaussianBlur(radius=1.15))


def _tile_score(wk: Image.Image) -> float:
    """Periodicity of residual foam after removing the longitudinal fade envelope.

    A smooth Kelvin V with a tail fade must not be flagged just because the fade
    itself correlates at lag W/4 (that is the defect the raw mid-row corr had).
    """
    mid = np.asarray(wk)[wk.height // 2, :, 3].astype(np.float32)
    if mid.size < 32:
        return 0.0
    k = max(9, (mid.size // 8) | 1)
    env = np.convolve(mid, np.ones(k, dtype=np.float32) / k, mode="same")
    r = mid - env
    r = r - r.mean()
    if float(r.std()) < 1e-3:
        return 0.0
    lag = max(8, mid.size // 4)
    c = np.corrcoef(r[:-lag], r[lag:])[0, 1]
    return float(abs(c)) if np.isfinite(c) else 0.0


class WakeTracker:
    def __init__(self, fps: int = FPS):
        self.fps = fps
        self.energy: dict[str, float] = {}
        self.stopped_for: dict[str, float] = {}
        self.seen: set[str] = set()

    def step(self, sid: str, inst_speed_px_s: float, length_px: float) -> float:
        cruise = max(40.0, length_px * 0.55)
        speed_n = max(0.0, min(1.0, inst_speed_px_s / cruise))
        if sid not in self.seen:
            self.seen.add(sid)
            e = speed_n
        else:
            e = self.energy.get(sid, 0.0)
            if speed_n > e:
                e = e + (speed_n - e) * 0.40
            else:
                e *= 0.96
        if e < 0.02:
            e = 0.0
        self.energy[sid] = e
        if inst_speed_px_s < 8.0:
            self.stopped_for[sid] = self.stopped_for.get(sid, 0.0) + 1.0 / self.fps
        else:
            self.stopped_for[sid] = 0.0
        return e


def _hex_rgba(s: str, a: int) -> tuple[int, int, int, int]:
    s = str(s or "").lstrip("#")
    if len(s) != 6:
        s = "EAF2F6"
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), int(a))


def hull_layers(spr: Image.Image, sep: dict | None
                ) -> tuple[list[Image.Image], int]:
    """Halo + rim overlays that lift a hull off dark water and bright sand alike.

    ``spr`` is the already rotated sprite. Returns (layers, offset): every layer is
    pasted at (x - offset, y - offset) relative to the sprite's own paste point, because
    the canvas is padded so the rim is not clipped (``offset`` = the pad).

    Two tones, both from ``visibility.separate``: a soft dark halo outside the
    silhouette (separation on bright land) and a thin light rim riding the silhouette
    (separation on dark ocean) — the GGT Midway hulls carry the same pair.
    """
    sep = sep or {}
    rim_px = float(sep.get("rim_px") or 0.0)
    halo_px = float(sep.get("halo_px") or 0.0)
    if rim_px <= 0.0 and halo_px <= 0.0:
        return [], 0
    m = int(round(max(rim_px, halo_px))) + 1
    big = Image.new("RGBA", (spr.width + 2 * m, spr.height + 2 * m), (0, 0, 0, 0))
    big.paste(spr, (m, m))
    a = big.getchannel("A")
    layers: list[Image.Image] = []
    if rim_px > 0.0:
        size = max(3, 2 * int(round(rim_px)) + 1)
        ring = ImageChops.subtract(a.filter(ImageFilter.MaxFilter(size)), a)
        if halo_px > 0.0:
            halo = Image.new("RGBA", big.size, _hex_rgba(sep.get("halo_hex"), 0))
            blur = ring.filter(ImageFilter.GaussianBlur(radius=max(1.0, halo_px * 0.8)))
            halo.putalpha(blur.point(lambda v, k=float(sep.get("halo_alpha") or 0.0): int(v * k)))
            layers.append(halo)
        rim = Image.new("RGBA", big.size, _hex_rgba(sep.get("rim_hex"), 0))
        rim.putalpha(ring.point(lambda v, k=float(sep.get("rim_alpha") or 0.0): int(v * k)))
        layers.append(rim)
    return layers, m


def _separation_lift(spr: Image.Image, bg_luma: float, sep: dict | None = None) -> Image.Image:
    """Lift a hull off a dark plate until it separates from the water it sits on.

    G-ASSET-CONTRAST measures the hull's own pixels against the water ring around it, and a
    grey container on a dark-navy 2.5D sea measured dL 9.2 (threshold 30.8): the rim and halo
    sit *outside* the silhouette, so they cannot help a hull that is the same value as the
    water. This raises the hull toward the reference's light grey "ship on a dark chart" and
    adds a cream top edge inside the silhouette, which is what moves the 90th-percentile
    deviation the gate reads.

    A hull already separated from its plate (or one on a bright plate) is returned untouched.
    """
    if bg_luma is None:
        return spr
    sep = sep or {}
    a = spr.getchannel("A")
    px = np.asarray(spr.convert("RGB"), dtype=np.float32)
    m = np.asarray(a) > 96
    if not m.any():
        return spr
    lum = 0.299 * px[..., 0] + 0.587 * px[..., 1] + 0.114 * px[..., 2]
    hull_l = float(np.median(lum[m]))
    if float(bg_luma) > 150.0 or abs(hull_l - float(bg_luma)) >= 30.0:
        return spr
    add = float(np.clip((float(bg_luma) + 40.0) - hull_l, 0.0, 46.0))
    if add < 2.0:
        return spr
    out = spr.copy()
    rgb = np.clip(px + add, 0, 255).astype(np.uint8)
    out.paste(Image.fromarray(rgb), (0, 0), spr)
    # inner top edge: a cream hairline on the silhouette's own edge, inside the hull
    edge = np.asarray(a) - np.asarray(a.filter(ImageFilter.MinFilter(3)))
    if edge.any():
        e = np.clip(edge.astype(np.float32) / 255.0 * 0.55, 0, 1)[..., None]
        base = np.asarray(out.convert("RGB"), dtype=np.float32)
        base = base * (1 - e) + np.array([236, 242, 246], np.float32)[None, None, :] * e
        out.paste(Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)), (0, 0), spr)
    return out


def paste_hull(ov: Image.Image, spr: Image.Image, x: float, y: float, sep: dict | None,
               shadow: bool = True, bg_luma: float | None = None) -> tuple[int, int, int, int]:
    """Drop shadow + halo + rim + sprite, centred on (x, y)."""
    sep = sep or {}
    spr = _separation_lift(spr, bg_luma, sep) if bg_luma is not None else spr
    L = float(max(1, spr.width))
    if shadow:
        sh_alpha = float(sep.get("shadow_alpha") or 0.42)
        blur = max(2.0, float(sep.get("shadow_blur_frac") or 0.05) * L)
        off = sep.get("shadow_offset_frac") or [0.05, 0.08]
        dx, dy = float(off[0]) * L, float(off[1]) * L
        # A short hull on a photograph needs a slightly deeper contact shadow
        # or it reads as a flat decal. Hero-scale hulls keep the learned values.
        if L < 140.0:
            sh_alpha = min(0.62, sh_alpha * 1.35)
            blur = max(blur, 3.6)
            dy = max(dy, 0.07 * L)
        sh = Image.new("RGBA", spr.size, (8, 12, 16, 0))
        sh.putalpha(spr.getchannel("A").point(lambda v, k=sh_alpha: int(v * k)))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=blur))
        ov.alpha_composite(sh, (int(round(x - spr.width * 0.5 + dx)),
                                int(round(y - spr.height * 0.5 + dy))))
    layers, m = hull_layers(spr, sep)
    px = int(round(x - spr.width * 0.5))
    py = int(round(y - spr.height * 0.5))
    for lay in layers:
        ov.alpha_composite(lay, (px - m, py - m))
    ov.alpha_composite(spr, (px, py))
    pad = int(round(max(4.0, 0.08 * L)))
    return (px - pad, py - pad, px + spr.width + pad, py + spr.height + pad)


def _paint_soft_wake(ov: Image.Image, x: float, y: float, angle_rad: float,
                      length_px: float, energy: float) -> None:
    """A short translucent trail behind the stern. Not the hero Kelvin texture.

    The trail is one soft polygon, so it has no repeating foam for the wake
    tile gate to measure. It is not returned as an obstacle box.
    """
    e = max(0.0, min(1.0, float(energy)))
    if e <= 0.0:
        return
    L = float(length_px)
    trail = L * (0.55 + 0.85 * e)
    half = max(2.5, L * 0.16)
    ca, sa = math.cos(angle_rad), math.sin(angle_rad)
    # Bow is +angle; the trail runs astern.
    stern = (x - ca * L * 0.42, y - sa * L * 0.42)
    tail = (stern[0] - ca * trail, stern[1] - sa * trail)
    px, py = -sa, ca
    poly = [
        (stern[0] + px * half * 0.35, stern[1] + py * half * 0.35),
        (stern[0] - px * half * 0.35, stern[1] - py * half * 0.35),
        (tail[0] - px * half * 1.15, tail[1] - py * half * 1.15),
        (tail[0] + px * half * 1.15, tail[1] + py * half * 1.15),
    ]
    pad = 6.0
    box = _clip_box(poly, pad, ov.width, ov.height)
    if box is None:
        return
    x0, y0, x1, y1 = box
    s = 3
    tile = Image.new("RGBA", ((x1 - x0) * s, (y1 - y0) * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    pts = [((p[0] - x0) * s, (p[1] - y0) * s) for p in poly]
    d.polygon(pts, fill=(214, 228, 232, int(78 * e)))
    tile = tile.filter(ImageFilter.GaussianBlur(radius=1.8 * s))
    _composite_tile(ov, tile, (x0, y0), s)


def paste_ship_with_wake(
    ov: Image.Image,
    x: float,
    y: float,
    angle_rad: float,
    length_px: float,
    ship_im: Image.Image,
    wake_im: Image.Image | None = None,
    with_wake: bool = True,
    wake_alpha: float = 0.62,
    sid: str = "ship",
    inst_speed_px_s: float = 80.0,
    tracker: WakeTracker | None = None,
    t_s: float = 0.0,
    samples: list | None = None,
    scale_mul: float = 1.0,
    separate: dict | None = None,
    bg_luma: float | None = None,
) -> list[tuple[int, int, int, int]]:
    """Photoreal ship + Kelvin V-wake. Length/alpha follow speed; fade when stopped.

    Wake apex (the +X tip of the V) is pinned to the stern. Returns wake+ship
    bboxes for label layout and occlusion QC.
    """
    length_px = float(length_px) * float(scale_mul)
    deg = -math.degrees(angle_rad)
    ca, sa = math.cos(angle_rad), math.sin(angle_rad)
    energy = tracker.step(sid, inst_speed_px_s, length_px) if tracker is not None else min(1.0, inst_speed_px_s / 80.0)
    boxes: list[tuple[int, int, int, int]] = []
    w_len = 0
    tile = 0.0

    if not with_wake and energy > 0.08 and length_px >= 28.0:
        # Below the hero Kelvin wake: a short translucent trail, not a second texture.
        _paint_soft_wake(ov, x, y, angle_rad, length_px, energy)
    if with_wake and wake_im is not None and energy > 0.04:
        w_len = max(20, int(round(length_px * (0.50 + 1.90 * energy))))
        w_h = max(10, int(round(w_len * (wake_im.height / wake_im.width) * 0.92)))
        wk = wake_im.resize((w_len, w_h), Image.Resampling.LANCZOS)
        wk = _soften_wake(wk, energy, wake_alpha)
        tile = _tile_score(wk)
        ax, ay = _wake_apex(wk)
        wk_rot = wk.rotate(deg, expand=True, resample=Image.Resampling.BICUBIC)
        rad = math.radians(deg)
        cc, ss = math.cos(rad), math.sin(rad)
        ox, oy = ax - wk.width * 0.5, ay - wk.height * 0.5
        rx, ry = cc * ox - ss * oy, ss * ox + cc * oy
        apex_x = wk_rot.width * 0.5 + rx
        apex_y = wk_rot.height * 0.5 + ry
        stern_x = x - ca * length_px * 0.48
        stern_y = y - sa * length_px * 0.48
        px_w = int(round(stern_x - apex_x))
        py_w = int(round(stern_y - apex_y))
        ov.alpha_composite(wk_rot, (px_w, py_w))
        boxes.append((px_w, py_w, px_w + wk_rot.width, py_w + wk_rot.height))

    s_len = max(16, int(round(length_px)))
    s_h = max(8, int(round(s_len * (ship_im.height / ship_im.width))))
    sh = ship_im.resize((s_len, s_h), Image.Resampling.LANCZOS)
    sh_rot = sh.rotate(deg, expand=True, resample=Image.Resampling.BICUBIC)
    boxes.append(paste_hull(ov, sh_rot, x, y, separate, shadow=not separate or
                            float((separate or {}).get("shadow_alpha") or 0) > 0,
                            bg_luma=bg_luma))

    if samples is not None:
        samples.append({
            "t_s": round(float(t_s), 3), "sid": sid,
            "speed_px_s": round(float(inst_speed_px_s), 2),
            "energy": round(float(energy), 3),
            "wake_len_px": w_len,
            "length_over_speed": round(w_len / max(8.0, float(inst_speed_px_s)), 3) if w_len else 0.0,
            "heading_err_deg": 0.0,
            "tile_score": round(float(tile), 3),
            "stopped_for_s": round(tracker.stopped_for.get(sid, 0.0), 3) if tracker else 0.0,
        })
    return boxes

def draw_attack_burst(ov: Image.Image, d: ImageDraw.ImageDraw, ax: float, ay: float, age: float):
    """Calm documentary smoke plume + warm ember core + crisp shockwave ring (no cartoon blobs)."""
    # Expanding red-orange shockwave ring
    if age < 0.85:
        rr = 14 + 58 * min(1.0, age / 0.55)
        al = int(220 * max(0.0, 1.0 - age / 0.85))
        if al > 0:
            d.ellipse((ax - rr, ay - rr, ax + rr, ay + rr), outline=(228, 76, 52, al), width=4)
    # Soft dark smoke plume drifting slightly NE
    smoke_al = int(155 * max(0.35, 1.0 - age / 5.0))
    for k, (ox, oy, r) in enumerate([(-4, -5, 15), (5, -10, 13), (-2, -14, 11)]):
        drift = min(14.0, age * 4.5)
        sx, sy = ax + ox + drift * 0.35, ay + oy - drift * 0.5
        d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(28, 28, 30, int(smoke_al * (0.85 - 0.15 * k))))
    # Warm ember center
    core_al = int(235 * max(0.55, 1.0 - age / 4.0))
    d.ellipse((ax - 8, ay - 8, ax + 8, ay + 8), fill=(224, 72, 46, core_al), outline=(14, 16, 20, 230), width=2)
    d.ellipse((ax - 3.5, ay - 3.5, ax + 3.5, ay + 3.5), fill=(252, 182, 86, core_al))


def blend_ocean_texture(frame_bgr: np.ndarray, ocean_tile_bgr: np.ndarray, lon: float, lat: float, span: float) -> np.ndarray:
    """Subtle world-anchored aerial ocean texture blended lightly onto sea pixels only."""
    # Sea detection on pure borderless DEM frame (blue/teal dominant over red)
    b = frame_bgr[:, :, 0].astype(np.int16)
    g = frame_bgr[:, :, 1].astype(np.int16)
    r = frame_bgr[:, :, 2].astype(np.int16)
    sea = ((b - r) >= 12) & ((g - r) >= 3)
    if not np.any(sea):
        return frame_bgr
    # World-Mercator-locked seamless ocean texture via subpixel remap (scales & pans cleanly, zero swim)
    th, tw = ocean_tile_bgr.shape[:2]
    alpha_zoom = 0.22 - 0.14 * max(0.0, min(1.0, (span - 10.0) / 55.0))
    if alpha_zoom <= 0.02:
        return frame_bgr
    cx = (lon + 180.0) / 360.0
    cy = MP.lat_to_merc_y(lat)
    s_norm = W / max(1e-6, span / 360.0)
    tile_merc = 14.0 / 360.0
    xs_m = np.mod((cx + (np.arange(W, dtype=np.float32) - W * 0.5) / s_norm) / tile_merc * tw, tw).astype(np.float32)
    ys_m = np.mod((cy + (np.arange(H, dtype=np.float32) - H * 0.5) / s_norm) / tile_merc * th, th).astype(np.float32)
    map_x = np.broadcast_to(xs_m[None, :], (H, W))
    map_y = np.broadcast_to(ys_m[:, None], (H, W))
    tex = cv2.remap(ocean_tile_bgr, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32)
    # High-pass detail around tile mean so base bathymetry hue/luma stays intact
    delta = (tex - tex.mean(axis=(0, 1), keepdims=True)) * 0.75
    out = frame_bgr.astype(np.float32)
    sea_f = cv2.GaussianBlur(sea.astype(np.float32), (5, 5), 0)[..., None] * alpha_zoom
    out = out + delta * sea_f
    return np.clip(out, 0, 255).astype(np.uint8)


def caption_band_alpha() -> np.ndarray:
    """Per-row alpha factor for map overlays: 0.3 inside the caption band (feathered), else 1."""
    import label_layout as LL
    y = np.arange(H, dtype=np.float32)
    c0, c1, fe = (float(LL.CAPTION_BAND_TOP), float(LL.CAPTION_BAND_BOTTOM),
                  float(LL.CAPTION_BAND_FEATHER))
    inside = np.clip(np.minimum(y - (c0 - fe), (c1 + fe) - y) / fe, 0.0, 1.0)
    return (1.0 - 0.7 * inside)[:, None]


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


_REF = {"wp": 256 * 2 ** 6, "ox": 0.0, "oy": 0.0}


def MP_screen(p, cam_lon, cam_lat, span):
    """Geo -> screen px (plate-independent Web Mercator)."""
    wp = _REF["wp"]
    px = (p[0] + 180.0) / 360.0 * wp
    py = CP.lat_to_merc_y(p[1]) * wp
    cx = (cam_lon + 180.0) / 360.0 * wp
    cy = CP.lat_to_merc_y(cam_lat) * wp
    s = W / (span / 360.0 * wp)
    return ((px - cx) * s + W / 2, (py - cy) * s + H / 2)

