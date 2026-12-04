"""3-Second Quiz — frame renderer.

One vertical frame grammar for all three pilots (flags / logos / country
shapes):

    header  (series label, question counter, 6-segment progress rail)
    title   (FLAG QUIZ / LOGO QUIZ / SHAPE QUIZ, difficulty tier on the right)
    card    (the asset, 1 px hairline, house drop shadow)
    gauge   (3 s, three segments + a 3-2-1 numeral)
    answer  (ANSWER · name · one-line detail)

The reference (@CyanQuizz, 9.74 M on a flag quiz) proves the loop: one image,
three seconds, an answer that accumulates, and a score question that turns
viewers into commenters. This renderer keeps that loop and removes the visual
noise (rainbow difficulty colours, stacked labels): one accent, one hairline,
nothing that does not carry information.

Nothing here imports the map camera. The only factory input is the Blue Marble
plate, projected with ggt_template/modules/globe_proj.py to make the dark Earth
backdrop the reference uses (space + planet), so the quiz line stays visually
apart from @globeflipx's flat-map identity.
"""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from . import paths as P

W, H = 1080, 1920
FPS = 30

# ---- palette ---------------------------------------------------------------
BG0 = (5, 7, 11)
BG1 = (9, 13, 20)
BONE = (244, 241, 233)
MUTED = (152, 162, 179)
DIM = (86, 95, 110)
GOLD = (232, 179, 58)
GOLD_DIM = (150, 116, 40)
PAPER = (243, 240, 231)
INKCARD = (13, 17, 24)
HAIR = (255, 255, 255, 40)
HAIR_CARD = (255, 255, 255, 46)

# ---- safe area -------------------------------------------------------------
SAFE_L, SAFE_R = 60, 1020
SAFE_T, SAFE_B = 60, 1640
HEAD_RULE_Y = 136
TITLE_BASE = 238
CARD_CX = 540
CARD_CY = 806
GAUGE_Y = 1198
ANSWER_LABEL_Y = 1200
ANSWER_NAME_Y = 1318
ANSWER_DETAIL_Y = 1392


# ---- fonts -----------------------------------------------------------------
@lru_cache(maxsize=64)
def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), int(size))


@lru_cache(maxsize=512)
def _text_w(text: str, path: str, size: int, tracking: float) -> float:
    f = font(path, size)
    d = ImageDraw.Draw(Image.new('L', (4, 4)))
    w = sum(d.textlength(ch, font=f) for ch in text)
    return w + tracking * max(0, len(text) - 1)


def text_width(text: str, path: str, size: int, tracking: float = 0.0) -> float:
    return _text_w(text, str(path), int(size), float(tracking))


@lru_cache(maxsize=512)
def sprite(text: str, path: str, size: int, color: tuple, tracking: float = 0.0,
           stroke: int = 0, stroke_color: tuple | None = None) -> Image.Image:
    """One cached RGBA text sprite, drawn with optional letter tracking."""
    f = font(path, size)
    tw = int(math.ceil(_text_w(text, path, size, tracking))) + stroke * 2 + 8
    asc, desc = f.getmetrics()
    th = asc + desc + stroke * 2 + 8
    im = Image.new('RGBA', (max(1, tw), max(1, th)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x, y = stroke + 4, stroke + 4
    for ch in text:
        if stroke:
            d.text((x, y), ch, font=f, fill=color + (255,), stroke_width=stroke,
                   stroke_fill=(stroke_color or (0, 0, 0)) + (255,))
        else:
            d.text((x, y), ch, font=f, fill=color + (255,))
        x += d.textlength(ch, font=f) + tracking
    return im


def blit(fr: Image.Image, spr: Image.Image, xy, alpha: float = 1.0,
         anchor: str = 'la', scale: float = 1.0):
    """Composite a sprite. anchor: l/c/r + a/m/s/b (x,y treated as that point)."""
    if alpha <= 0.004 or spr is None:
        return
    s = spr
    if abs(scale - 1.0) > 0.002:
        s = spr.resize((max(1, round(spr.width * scale)),
                        max(1, round(spr.height * scale))), Image.LANCZOS)
    if alpha < 0.996:
        s = s.copy()
        s.putalpha(s.getchannel('A').point(lambda v: int(v * alpha)))
    x, y = xy
    ax, ay = anchor[0], anchor[1]
    ox = 0 if ax == 'l' else (-s.width // 2 if ax in ('c', 'm') else -s.width)
    oy = 0 if ay == 'a' else (-s.height // 2 if ay == 'm' else -s.height)
    fr.alpha_composite(s, (int(round(x + ox)), int(round(y + oy))))


def tracked(fr, xy, text, path, size, color, alpha=1.0, tracking=0.0,
            anchor='la', scale=1.0):
    spr = sprite(text, str(path), int(size), tuple(color), float(tracking))
    x, y = xy
    if anchor[1] == 's':
        # 's' means the text baseline, not the sprite's bottom edge
        _asc, desc = font(path, int(size)).getmetrics()
        y = y + (desc + 4) * scale
    blit(fr, spr, (x, y), alpha, anchor, scale)


# ---- easing ----------------------------------------------------------------
def ease_out(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 3


def ease(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * u * (u * (6 * u - 15) + 10)


def spring(u: float, peak: float = 1.045) -> float:
    u = min(1.0, max(0.0, u))
    if u < 0.55:
        return peak * ease_out(u / 0.55)
    return peak + (1 - peak) * ease((u - 0.55) / 0.45)


# ---- backdrop --------------------------------------------------------------
def _space_gradient(w=W, h=H) -> np.ndarray:
    """Deep space: nearly black at the top, a touch of blue at the horizon."""
    y = np.linspace(0, 1, h)[:, None]
    c0 = np.array(BG0, dtype=np.float64)
    c1 = np.array((7, 11, 18), dtype=np.float64)
    col = c0[None, None, :] * (1 - y[..., None]) + c1[None, None, :] * y[..., None]
    return np.repeat(col, w, axis=1)


def build_backdrop(dest: Path | None = None) -> Path:
    """Render the Earth backdrop from the repo's Blue Marble plate."""
    from ggt_template.modules import globe_proj as gp

    eq = np.asarray(Image.open(P.EARTH_EQ).convert('RGB'))
    lon0, lat0 = -34.0, 12.0
    scale, cx, cy = 1180.0, 540.0, 1520.0
    lon, lat, valid = gp.invert_ortho(H, W, lon0, lat0, scale, 0.0, cx, cy)
    rgb = gp.sample_eq(eq, lon, lat).astype(np.float64)

    img = _space_gradient()
    # Earth, darkened and cooled so the card never fights the planet
    earth = rgb * np.array((0.30, 0.33, 0.38))
    img[valid] = earth[valid]

    # soft atmosphere at the limb
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.hypot((xx - cx) / scale, (cy - yy) / scale)
    limb = np.exp(-((1.0 - r) / 0.030) ** 2) * valid
    img += limb[..., None] * np.array((58, 96, 132))

    # vignette toward the corners
    vx = (xx - 540) / 540.0
    vy = (yy - 900) / 960.0
    vig = np.clip(1.0 - 0.46 * (vx ** 2 * 0.65 + vy ** 2 * 0.55), 0.35, 1.0)
    img *= vig[..., None]

    # header band: keep type quiet at the top
    top = np.clip(1.0 - yy / 640.0, 0.0, 1.0)[..., None] ** 1.4
    img = img * (1 - 0.72 * top) + np.array(BG0, dtype=np.float64) * (0.72 * top)

    # footer band
    bot = np.clip((yy - 1500) / 420.0, 0.0, 1.0)[..., None] ** 1.2
    img = img * (1 - 0.65 * bot) + np.array(BG0, dtype=np.float64) * (0.65 * bot)

    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert('RGB')
    dest = Path(dest) if dest else P.BACKDROP
    dest.parent.mkdir(parents=True, exist_ok=True)
    out.save(dest)
    return dest


@lru_cache(maxsize=4)
def backdrop(path: str | None = None) -> Image.Image:
    p = Path(path) if path else P.BACKDROP
    if not p.is_file():
        build_backdrop(p)
    return Image.open(p).convert('RGB')


# ---- spec / timing ---------------------------------------------------------
def _timing(spec) -> dict:
    t = dict(intro=1.80, count=3.00, reveal=1.05, gap=0.00, outro=2.60)
    t.update(spec.get('timing') or {})
    return t


def plan(spec) -> dict:
    """Absolute segment times for a spec."""
    t = _timing(spec)
    n = len(spec['questions'])
    q_len = t['count'] + t['reveal'] + t['gap']
    intro_a, intro_b = 0.0, t['intro']
    qs = []
    for i in range(n):
        a = intro_b + i * q_len
        qs.append(dict(i=i, a=a, b=a + q_len,
                       count_b=a + t['count'],
                       reveal_b=a + t['count'] + t['reveal']))
    outro_a = intro_b + n * q_len
    total = outro_a + t['outro']
    return dict(timing=t, n=n, q_len=q_len, intro=(intro_a, intro_b),
                qs=qs, outro=(outro_a, total), total=total)


def validate(spec) -> list[str]:
    """Static spec checks. Returns a list of human-readable problems."""
    errs = []
    if spec.get('kind') not in ('flag', 'logo', 'shape'):
        errs.append(f"unknown kind {spec.get('kind')!r}")
    if not spec.get('title'):
        errs.append('missing title')
    qs = spec.get('questions') or []
    if not 4 <= len(qs) <= 8:
        errs.append(f'question count {len(qs)} outside 4..8')
    seen = set()
    for i, q in enumerate(qs):
        for key in ('asset', 'answer', 'detail', 'tier'):
            if not q.get(key):
                errs.append(f'q{i + 1}: missing {key}')
        if q.get('tier') not in ('EASY', 'MEDIUM', 'HARD', 'BRUTAL'):
            errs.append(f'q{i + 1}: tier {q.get("tier")!r}')
        ans = str(q.get('answer', '')).upper()
        if ans in seen:
            errs.append(f'q{i + 1}: duplicate answer {ans}')
        seen.add(ans)
        mode = (q.get('reveal') or {}).get('mode', 'plain')
        if spec.get('kind') == 'logo' and mode not in ('silhouette', 'mask', 'window'):
            errs.append(f'q{i + 1}: logo reveal {mode!r} must be silhouette|mask|window')
    return errs


# ---- layout ----------------------------------------------------------------
CARD_SIZE = {'flag': (840, 560), 'logo': (720, 720), 'shape': (760, 700)}


def card_box(spec, qi: int) -> tuple[int, int, int, int]:
    cw, ch = CARD_SIZE[spec['kind']]
    return (CARD_CX - cw // 2, CARD_CY - ch // 2, CARD_CX + cw // 2, CARD_CY + ch // 2)


def tier_color(tier: str):
    return GOLD


# ---- assets ----------------------------------------------------------------
@lru_cache(maxsize=64)
def asset_image(path: str) -> Image.Image:
    return Image.open(path).convert('RGBA')


def fit_box(im: Image.Image, box_w: int, box_h: int) -> Image.Image:
    sw, sh = im.size
    k = min(box_w / sw, box_h / sh)
    return im.resize((max(1, round(sw * k)), max(1, round(sh * k))), Image.LANCZOS)


def _trim(im: Image.Image) -> Image.Image:
    bb = im.getchannel('A').getbbox()
    return im.crop(bb) if bb else im


def _shadow(base: Image.Image, box, radius=0, blur=22, dy=14, alpha=110):
    layer = Image.new('RGBA', base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = box
    d.rectangle((x0, y0 + dy, x1, y1 + dy), fill=(0, 0, 0, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(layer)


def _hairline(base: Image.Image, box, color, width=1):
    d = ImageDraw.Draw(base)
    x0, y0, x1, y1 = box
    col = tuple(color) if len(color) == 4 else tuple(color) + (255,)
    for i in range(width):
        d.rectangle((x0 + i, y0 + i, x1 - i, y1 - i), outline=col)


def _fill_rect(base, box, color):
    d = ImageDraw.Draw(base)
    d.rectangle(tuple(box), fill=tuple(color) + (255,))


# ---- drawing blocks --------------------------------------------------------
def draw_header(fr, spec, qi: int, n: int):
    tracked(fr, (72, 76), '3-SECOND QUIZ', P.SANS_SEMI, 28, MUTED, 0.92, tracking=5.2)
    tracked(fr, (1008, 76), f'{qi + 1:02d} / {n:02d}', P.SANS_SEMI, 30, BONE, 0.95,
            tracking=1.5, anchor='ra')
    d = ImageDraw.Draw(fr)
    d.rectangle((72, HEAD_RULE_Y, 1008, HEAD_RULE_Y), fill=(255, 255, 255, 34))

    # progress rail — one segment per question, gold up to the current one
    gap, x0, x1 = 8, 72, 1008
    seg = (x1 - x0 - gap * (n - 1)) / n
    for i in range(n):
        a = x0 + i * (seg + gap)
        b = a + seg
        if i < qi:
            col = (GOLD[0], GOLD[1], GOLD[2], 150)
        elif i == qi:
            col = (GOLD[0], GOLD[1], GOLD[2], 235)
        else:
            col = (255, 255, 255, 30)
        d.rectangle((round(a), HEAD_RULE_Y + 12, round(b), HEAD_RULE_Y + 18), fill=col)


def draw_title(fr, spec, qi: int, alpha=1.0, dy=0.0):
    tracked(fr, (72, TITLE_BASE + dy), spec['title'], P.DISPLAY, 86, BONE, alpha,
            tracking=1.2, anchor='ls')
    tier = spec['questions'][qi].get('tier', '')
    tracked(fr, (1008, TITLE_BASE + dy - 6), tier, P.SANS_BOLD, 32, GOLD, alpha,
            tracking=4.4, anchor='rs')


def draw_card(fr, spec, qi, tau: float, revealed: bool):
    """Draw the asset card. tau = seconds since this question started."""
    x0, y0, x1, y1 = card_box(spec, qi)
    kind = spec['kind']
    q = spec['questions'][qi]

    # entry: 0.16 s fade/scale, reveal: 1.8 % pop
    a = ease_out(min(1.0, tau / 0.16))
    k = 1.0
    if tau < 0.24:
        k = 0.975 + 0.025 * ease_out(tau / 0.24)
    if revealed:
        u = min(1.0, (tau - _timing(spec)['count']) / 0.26)
        k *= 1.0 + 0.012 * spring(u, 1.02) - 0.012
    if a <= 0.003:
        return
    cw, ch = int((x1 - x0) * k), int((y1 - y0) * k)
    box = (CARD_CX - cw // 2, CARD_CY - ch // 2, CARD_CX + cw // 2, CARD_CY + ch // 2)

    layer = Image.new('RGBA', fr.size, (0, 0, 0, 0))
    _shadow(layer, box, blur=26, dy=16, alpha=120 if kind != 'logo' else 150)

    if kind == 'logo':
        _fill_rect(layer, box, PAPER)
        _hairline(layer, box, (255, 255, 255), 1)
    elif kind == 'shape':
        _fill_rect(layer, box, INKCARD)
        _hairline(layer, box, HAIR_CARD, 1)
    else:
        _fill_rect(layer, box, INKCARD)
        _hairline(layer, box, HAIR_CARD, 1)

    im = asset_image(str(P.QUIZ / q['asset'])) if not Path(q['asset']).is_absolute() else asset_image(q['asset'])
    im = _trim(im)

    if kind == 'logo':
        mode = (q.get('reveal') or {}).get('mode', 'silhouette')
        pad = 78
        logo = fit_box(im, cw - pad * 2, ch - pad * 2)
        lx = box[0] + (cw - logo.width) // 2
        ly = box[1] + (ch - logo.height) // 2
        u = min(1.0, max(0.0, (tau - _timing(spec)['count']) / 0.34)) if revealed else 0.0
        u = ease(u)
        inner = (box[0] + pad, box[1] + pad, box[0] + cw - pad, box[1] + ch - pad)
        if mode == 'mask':
            # the mark is drawn first; a paper curtain covers one side of it and
            # retracts inside the card on reveal
            layer.alpha_composite(logo, (lx, ly))
            frac = float((q.get('reveal') or {}).get('frac', 0.58))
            side = (q.get('reveal') or {}).get('side', 'right')
            hide_w = (cw - pad * 2) * frac * (1 - u)
            if hide_w > 0.5:
                py0, py1 = inner[1] - 16, inner[3] + 16
                if side == 'right':
                    px0, px1 = inner[2] - hide_w, inner[2]
                else:
                    px0, px1 = inner[0], inner[0] + hide_w
                d = ImageDraw.Draw(layer)
                d.rectangle((round(px0), py0, round(px1), py1), fill=PAPER + (255,))
                # a rule on the curtain edge keeps the cut intentional, not a bug
                ex = px0 if side == 'right' else px1
                d.rectangle((round(ex), py0, round(ex) + 1, py1), fill=(15, 18, 24, 120))
            logo = None
        elif mode == 'window':
            # only a narrow window of the mark is visible; it opens up on reveal
            frac = float((q.get('reveal') or {}).get('frac', 0.26))
            wfrac = frac + (1.0 - frac) * u
            cx = (inner[0] + inner[2]) // 2
            half = (inner[2] - inner[0]) * wfrac / 2
            wx0, wx1 = cx - half, cx + half
            tmp = Image.new('RGBA', layer.size, (0, 0, 0, 0))
            tmp.alpha_composite(logo, (lx, ly))
            clip = Image.new('L', layer.size, 0)
            ImageDraw.Draw(clip).rectangle((round(wx0), inner[1] - 16, round(wx1), inner[3] + 16),
                                           fill=255)
            tmp.putalpha(ImageChops.multiply(tmp.getchannel('A'), clip))
            layer.alpha_composite(tmp)
            if u < 0.999:
                d = ImageDraw.Draw(layer)
                rule_a = int(120 * (1 - u))
                for ex in (wx0, wx1):
                    d.rectangle((round(ex), inner[1] - 16, round(ex) + 1, inner[3] + 16),
                                fill=(15, 18, 24, rule_a))
            logo = None
        elif mode == 'silhouette' and not revealed:
            # one flat fill, then the real mark on reveal
            sil = Image.new('RGBA', logo.size, (0, 0, 0, 0))
            sil.paste((16, 19, 25, 255), (0, 0), logo.getchannel('A'))
            logo = sil
        if logo is not None:
            layer.alpha_composite(logo, (lx, ly))
    elif kind == 'shape':
        pad = 66
        shp = fit_box(im, cw - pad * 2, ch - pad * 2)
        sil = Image.new('RGBA', shp.size, (0, 0, 0, 0))
        sil.paste(BONE + (255,), (0, 0), shp.getchannel('A'))
        layer.alpha_composite(sil, (box[0] + (cw - shp.width) // 2,
                                    box[1] + (ch - shp.height) // 2))
    else:
        pad = 14
        flag = fit_box(im, cw - pad * 2, ch - pad * 2)
        layer.alpha_composite(flag, (box[0] + (cw - flag.width) // 2,
                                     box[1] + (ch - flag.height) // 2))

    if revealed:
        _hairline(layer, box, GOLD, 1)
    if a < 0.996:
        layer.putalpha(layer.getchannel('A').point(lambda v: int(v * a)))
    fr.alpha_composite(layer)


def draw_gauge(fr, spec, qi, tau: float):
    """3 s gauge: three segments + the 3-2-1 numeral."""
    t = _timing(spec)
    count = t['count']
    if tau >= count:
        return
    u = max(0.0, tau) / count
    x0, x1 = 160, 1008
    gap = 16
    seg_w = (x1 - x0 - gap * 2) / 3
    d = ImageDraw.Draw(fr)
    for i in range(3):
        a = x0 + i * (seg_w + gap)
        b = a + seg_w
        d.rectangle((round(a), GAUGE_Y, round(b), GAUGE_Y + 8), fill=(255, 255, 255, 26))
        local = min(1.0, max(0.0, u * 3 - i))
        if i < 2:
            fill = 1.0 if local >= 1.0 else local
        else:
            fill = local
        if fill > 0:
            d.rectangle((round(a), GAUGE_Y, round(a + seg_w * fill), GAUGE_Y + 8),
                        fill=GOLD + (255 if i == int(u * 3) else 170,))
    digit = str(max(1, 3 - int(u * 3)))
    frac = (u * 3) % 1.0
    pop = 1.0 + 0.10 * (1 - ease_out(min(1.0, frac / 0.30)))
    tracked(fr, (72, GAUGE_Y + 4), digit, P.DISPLAY, 78, GOLD, 1.0, tracking=0,
            anchor='ls', scale=pop)


def draw_answer(fr, spec, qi, tau: float):
    t = _timing(spec)
    q = spec['questions'][qi]
    dt = tau - t['count']
    if dt < 0:
        return
    a = ease_out(min(1.0, dt / 0.18))
    dy = 16 * (1 - ease_out(min(1.0, dt / 0.22)))
    tracked(fr, (72, ANSWER_LABEL_Y + dy), 'ANSWER', P.SANS_BOLD, 28, GOLD, a,
            tracking=6.0, anchor='la')
    name = q['answer'].upper()
    size = 108
    while size > 64 and text_width(name, P.DISPLAY, size, 1.0) > 880:
        size -= 4
    tracked(fr, (72, ANSWER_NAME_Y + dy), name, P.DISPLAY, size, BONE, a,
            tracking=1.0, anchor='ls')
    nw = text_width(name, P.DISPLAY, size, 1.0)
    tracked(fr, (72, ANSWER_DETAIL_Y + dy), q['detail'], P.SANS_MED, 38, MUTED, a * 0.95,
            tracking=0.6, anchor='ls')

    # shape/flag episodes get a small flag chip after the name on reveal
    chip = q.get('chip')
    if chip:
        try:
            ci = _trim(asset_image(str(P.QUIZ / chip)))
            ci = fit_box(ci, 92, 64)
            x = 72 + nw + 34
            if x + ci.width <= 1008:
                blit(fr, ci, (x, ANSWER_NAME_Y - 46 + dy), alpha=a)
        except Exception:
            pass


def draw_footer(fr, spec, alpha=1.0):
    tracked(fr, (540, 1568), 'NO. 01 · 6 QUESTIONS · 3 SECONDS', P.SANS_SEMI, 24,
            DIM, alpha * 0.85, tracking=3.4, anchor='ma')


# ---- frames ----------------------------------------------------------------
def render_intro(spec, t, total_intro):
    fr = backdrop().convert('RGBA')
    u = min(1.0, t / 0.30)
    a = ease_out(u)
    # title
    tracked(fr, (72, 880), spec['title'], P.DISPLAY, 118, BONE, a, tracking=1.0,
            anchor='ls', scale=1.0 + 0.03 * (1 - ease_out(min(1.0, t / 0.5))))
    # gold rule grows
    gw = 220 * ease_out(min(1.0, t / 0.45))
    d = ImageDraw.Draw(fr)
    d.rectangle((72, 928, 72 + gw, 932), fill=GOLD + (round(255 * a),))
    sub = spec.get('hook') or ''
    tracked(fr, (72, 1010), sub, P.SANS_MED, 42, MUTED, a * ease_out(min(1.0, (t - 0.18) / 0.4)),
            tracking=0.4, anchor='ls')
    tracked(fr, (72, 1100), f'{len(spec["questions"])} QUESTIONS · 3 SECONDS EACH',
            P.SANS_BOLD, 28, GOLD, a * ease_out(min(1.0, (t - 0.3) / 0.4)), tracking=4.2,
            anchor='ls')
    return fr


def render_outro(spec, t, dur):
    fr = backdrop().convert('RGBA')
    u = ease_out(min(1.0, t / 0.35))
    tracked(fr, (540, 820), 'HOW MANY', P.DISPLAY, 108, BONE, u, tracking=1.0, anchor='ms')
    tracked(fr, (540, 930), 'DID YOU GET?', P.DISPLAY, 108, BONE, u, tracking=1.0, anchor='ms')
    tracked(fr, (540, 1082), '/ 6', P.DISPLAY, 132, GOLD, u, tracking=1.0, anchor='ms')
    tracked(fr, (540, 1200), 'COMMENT YOUR SCORE', P.SANS_BOLD, 34, MUTED,
            u * ease_out(min(1.0, (t - 0.25) / 0.4)), tracking=5.0, anchor='ms')
    # closing fade
    fade = min(1.0, max(0.0, (dur - t) / 0.45))
    if fade < 1.0:
        black = Image.new('RGBA', fr.size, (0, 0, 0, round(255 * (1 - fade))))
        fr.alpha_composite(black)
    return fr


def render(spec, t) -> Image.Image:
    pl = plan(spec)
    t = min(max(0.0, t), pl['total'] - 1e-6)
    if t < pl['intro'][1]:
        return render_intro(spec, t, pl['intro'][1])
    if t >= pl['outro'][0]:
        return render_outro(spec, t - pl['outro'][0], pl['outro'][1] - pl['outro'][0])

    qi = 0
    for q in pl['qs']:
        if q['a'] <= t < q['b']:
            qi = q['i']
            break
    q = pl['qs'][qi]
    tau = t - q['a']
    revealed = tau >= pl['timing']['count']
    fr = backdrop().convert('RGBA')
    draw_header(fr, spec, qi, pl['n'])
    draw_title(fr, spec, qi)
    draw_card(fr, spec, qi, tau, revealed)
    draw_gauge(fr, spec, qi, tau)
    draw_answer(fr, spec, qi, tau)
    draw_footer(fr, spec, 1.0)

    # 0.10 s crossfade out of the previous answer at a question boundary
    if tau < 0.10 and qi > 0:
        prev = pl['qs'][qi - 1]
        prev_fr = Image.new('RGBA', fr.size, (0, 0, 0, 0))
        draw_answer(prev_fr, spec, prev['i'], prev['b'] - prev['a'] - 0.001)
        prev_fr.putalpha(prev_fr.getchannel('A').point(lambda v: int(v * (1 - tau / 0.10))))
        fr.alpha_composite(prev_fr)
    return fr


# ---- QC --------------------------------------------------------------------
def _card_asset_mask(spec, qi) -> Image.Image:
    """Alpha mask of where the asset sits inside the card (for coverage checks)."""
    box = card_box(spec, qi)
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).rectangle(box, fill=255)
    return m


def frame_stats(spec, t, fr: Image.Image) -> dict:
    pl = plan(spec)
    arr = np.asarray(fr.convert('RGB'), dtype=np.float32)
    gray = arr.mean(2)
    in_q = pl['intro'][1] <= t < pl['outro'][0]
    out = dict(t=round(t, 3), std=round(float(gray.std()), 2),
               mean=round(float(gray.mean()), 2))
    if in_q:
        qi = next((q['i'] for q in pl['qs'] if q['a'] <= t < q['b']), 0)
        box = card_box(spec, qi)
        crop = arr[box[1]:box[3], box[0]:box[2]]
        out['card_contrast'] = round(float(crop.std()), 2)
        out['qi'] = qi
        tau = t - pl['qs'][qi]['a']
        out['revealed'] = bool(tau >= pl['timing']['count'])
        # answer text contrast over the backdrop under it
        band = arr[ANSWER_NAME_Y - 70:ANSWER_DETAIL_Y + 14, 60:1010]
        out['answer_bg_lum'] = round(float(band.mean()), 1)
    return out


def qc_frames(spec, step=0.2) -> dict:
    pl = plan(spec)
    findings = []
    stats = []
    n = int(round(pl['total'] / step))
    for i in range(n + 1):
        t = min(pl['total'] - 1e-3, i * step)
        fr = render(spec, t)
        st = frame_stats(spec, t, fr)
        stats.append(st)
        if st['std'] < 8.0 and st['t'] < pl['total'] - 0.5:
            findings.append(dict(code='BLANK', t=st['t'], std=st['std']))
        if 'card_contrast' in st and st['card_contrast'] < 4.0:
            findings.append(dict(code='CARD_EMPTY', t=st['t'], contrast=st['card_contrast']))
        # type must sit on a dark backdrop: answer band luminance < 70
        if st.get('revealed') and st.get('answer_bg_lum', 0) > 78:
            findings.append(dict(code='ANSWER_LOW_CONTRAST', t=st['t'],
                                 lum=st['answer_bg_lum']))
    return dict(ok=not findings, findings=findings, frames=len(stats),
                total=round(pl['total'], 3), stats=stats)
