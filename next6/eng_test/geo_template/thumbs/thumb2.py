"""thumb2.py - FlipCut thumbnail v2 (lesson t693u "썸네일 신경써야 할듯. 최근에 올린 썸네일은 비어보여").
Old thumbs: text only at the top, bare map below, tiny hero, same layout every episode.  v2 rules:
  * a photoreal HERO (HERO_LIB sprite or a real photo) fills ~40-50% of the frame at a dramatic angle, with depth
    (background softness outside the focus, light falloff, vignette, contact shadow)
  * ONE big number + ONE visual-proof graphic (caliper across the gap / red warning glow / glowing line)
  * the lower area is filled by supporting elements (flags, a real-photo inset card, glow, pills) - no bare map
  * text >= 48 px from every edge and inside the Shorts grid safe box (x 110-950, y 220-1540), never in the
    Shorts action column (x > 960, y 700-1500) and never over the hero's key part (bridge / bow / nose)
  * 5 composition presets rotated across episodes via geo_template/THUMB_LOG.json:
        diagonal      hero bottom-left -> top-right, text block top-left / right
        hero_bottom   giant hero rising from the bottom, number on top
        split         left/right comparison (two sides of a line), number across the seam
        closeup       extreme close-up photo full-bleed, number overlay + proof graphic
        map_reveal    map plate with the giant hero crossing the subject + caliper
  * gates (preflight + this module's check()):  [thumb-repeat] preset used in any of the last 3 episodes -> FAIL;
    [thumb-empty] low-detail area > 35% of the grid crop or bare background (no element) > 55% -> FAIL;
    [thumb-safe] text/flag/inset bbox outside its safe box -> FAIL;
    [thumb-text-occlusion] any element drawn after a text element within fc_keepout.PAD px of its bbox -> FAIL (t721u).
Layout json (thumb_<slug>_layout.json) records every element bbox with its kind; the gates read it."""
import os, sys, json, math, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageFont, ImageChops
HERE = os.path.dirname(os.path.abspath(__file__)); TPL = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, TPL)
import compose as C
W, H = 1080, 1920
LIB = f"{TPL}/assets/hero_lib"; ARC = f"{TPL}/assets/archival"
TEXT_BOX = (110, 220, 950, 1540)          # headline / numbers / pills (grid crop safe box, minus the action column)
EDGE = 48                                 # every element >= 48 px from the frame edge
GRID_SAFE = (95, 200, 985, 1560)          # Shorts channel-grid tile crop minus margins + the bottom view-count bar (lesson ae)
UI_COL = (960, 700, 1080, 1500)           # Shorts action buttons
PRESETS = ["diagonal", "hero_bottom", "split", "closeup", "map_reveal"]
LOG = f"{TPL}/THUMB_LOG.json"
HEAVY = "/usr/share/fonts/truetype/sand-box/google/Fredoka/Fredoka-VariableFont_wdth,wght.ttf"

def _p(f):
    for d in (LIB, ARC, ""):
        q = os.path.join(d, f) if d else f
        if os.path.exists(q): return q
    raise FileNotFoundError(f)

class Thumb:
    def __init__(s, bg, preset, slug):
        im = Image.open(_p(bg)).convert("RGB") if isinstance(bg, str) else bg
        if abs(im.width / im.height - W / H) > 0.01:   # cover-crop (never stretch) a non-9:16 plate
            k = max(W / im.width, H / im.height); im = im.resize((int(im.width * k + 1), int(im.height * k + 1)), Image.LANCZOS)
            x0, y0 = (im.width - W) // 2, (im.height - H) // 2; im = im.crop((x0, y0, x0 + W, y0 + H))
        s.im = im.resize((W, H), Image.LANCZOS)
        s.preset = preset; s.slug = slug; s.el = []
    # ------------------------------------------------------------ background plate with depth
    def plate(s, zoom=1.0, cx=0.5, cy=0.5, focus=(540, 960, 520), soft=3.0, sat=1.15, con=1.08, falloff=0.35, top_dark=0.30, bot_dark=0.25, sea_photo=False, sea_amp=0.16):
        im = s.im
        if zoom != 1.0:
            w, h = W / zoom, H / zoom; x0 = min(max(0, cx * W - w / 2), W - w); y0 = min(max(0, cy * H - h / 2), H - h)
            im = im.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((W, H), Image.LANCZOS)
        im = ImageEnhance.Color(im).enhance(sat); im = ImageEnhance.Contrast(im).enhance(con)
        a = np.asarray(im).astype(np.float32)
        if sea_photo:   # photoreal sea: real ocean-photo texture (luma detail only, colour kept) on the map's water (no flat teal)
            import fc_seamatch
            m_ = fc_seamatch.water_mask(np.asarray(im))[..., None]
            oc = Image.open(_p("ocean_photo_flat.jpg")).convert("L"); k_ = sea_photo if isinstance(sea_photo, (int, float)) and sea_photo is not True else 1.0
            oc = oc.resize((int(oc.width * 1.6 * k_), int(oc.height * 1.6 * k_)), Image.LANCZOS)
            tile = Image.new("L", (W, H)); [tile.paste(oc, (x, y)) for x in range(0, W, oc.width) for y in range(0, H, oc.height)]
            t_ = np.asarray(tile).astype(np.float32); t_ = (t_ - t_.mean()) / (t_.std() + 1e-6)
            a = np.clip(a * (1 + sea_amp * t_[..., None] * m_), 0, 255)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); fx, fy, fr = focus
        d = np.sqrt(((xx - fx) / 1.0) ** 2 + ((yy - fy) / 1.25) ** 2); m = np.clip((d - fr) / (fr * 0.9), 0, 1)[..., None]
        if soft > 0:
            b = np.asarray(im.filter(ImageFilter.GaussianBlur(soft))).astype(np.float32); a = a * (1 - m) + b * m      # depth of field
        light = 1.0 + 0.10 * (1 - m[..., 0]) - falloff * m[..., 0] ** 1.4                                               # light falloff
        r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.60)) ** 2); light *= 1 - 0.38 * np.clip(r - 0.62, 0, 1) ** 1.3   # vignette
        light *= 1 - top_dark * np.clip(1 - yy / (H * 0.36), 0, 1) ** 1.6
        light *= 1 - bot_dark * np.clip((yy - H * 0.80) / (H * 0.20), 0, 1) ** 1.6
        s.im = Image.fromarray(np.clip(a * light[..., None], 0, 255).astype(np.uint8)); return s
    def _rgba(s): return s.im.convert("RGBA")
    def _put(s, lay, kind, name, bbox=None, key=None):
        if bbox is None: bbox = C._mask_bbox(lay, thr=24)
        s.im = Image.alpha_composite(s._rgba(), lay).convert("RGB")
        if bbox: s.el.append(dict(kind=kind, name=name, bbox=[int(v) for v in bbox], **({"key": key} if key else {})))
        return bbox
    # ------------------------------------------------------------ hero
    def hero(s, f, center, length, ang, shadow=(18, 26, 0.55), wake=None, plume=None, rim=0.25, key_frac=(0.35, 0.65), crop_alpha=20, name="hero"):
        """sprite with nose +X; length = on-screen px of the visible body; ang = degrees (screen, clockwise).
        wake: dict(file, k) photoreal wake plate under a ship (coupled_wake geometry); plume: n jets (rocket);
        key_frac: the hero's key part along its length (0 = tail, 1 = nose) that text must not cover."""
        sp = Image.open(_p(f)).convert("RGBA"); bb = C._mask_bbox(sp, thr=crop_alpha); sp = sp.crop(bb)
        k = length / sp.width; sp = sp.resize((max(1, int(sp.width * k)), max(1, int(sp.height * k))), Image.LANCZOS)
        if rim:                                                     # warm key light from the top-left: mild gradient across the hull
            g = np.linspace(1 + rim, 1 - rim * 0.6, sp.height)[:, None, None]; a = np.asarray(sp).astype(np.float32)
            a[..., :3] = np.clip(a[..., :3] * g, 0, 255); sp = Image.fromarray(a.astype(np.uint8))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cx, cy = center
        if wake:
            wk = Image.open(_p(wake.get("file", "wake_photoreal_matte.png"))).convert("RGBA")
            Ww = int(wake.get("len", 2.9) * length); Hw = int(Ww * wk.height / wk.width * wake.get("spread", 1.0)); wk = wk.resize((Ww, Hw), Image.LANCZOS)
            if wake.get("alpha", 1.0) < 1: wk.putalpha(wk.split()[3].point(lambda v: int(v * wake["alpha"])))
            big = Image.new("RGBA", (Ww * 2 + 4, Ww * 2 + 4), (0, 0, 0, 0)); ox = Ww + 2 + int(wake.get("apex", 0.53) * length) - Ww; oy = Ww + 2 - int(0.52 * Hw)
            big.paste(wk, (ox, oy), wk); big = big.rotate(-ang, resample=Image.BICUBIC)
            lay.alpha_composite(big, (int(cx - big.width / 2), int(cy - big.height / 2)))
        rs = sp.rotate(-ang, resample=Image.BICUBIC, expand=True)
        if shadow:
            dx, dy, op = shadow; sh = Image.new("RGBA", rs.size, (0, 10, 20, 0)); sh.putalpha(rs.split()[3].filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * op)))
            lay.alpha_composite(sh, (int(cx - rs.width / 2 + dx), int(cy - rs.height / 2 + dy)))
        if plume:
            lay = s._plume(lay, cx, cy, ang, length, plume)
        lay.alpha_composite(rs, (int(cx - rs.width / 2), int(cy - rs.height / 2)))
        r = math.radians(ang); ux, uy = math.cos(r), math.sin(r)
        kp = [(cx + ux * length * (u - 0.5), cy + uy * length * (u - 0.5)) for u in key_frac]; hw = sp.height * 0.5
        key = [min(p[0] for p in kp) - hw, min(p[1] for p in kp) - hw, max(p[0] for p in kp) + hw, max(p[1] for p in kp) + hw]
        hb = C._mask_bbox(Image.fromarray(np.asarray(lay)), thr=40)
        s._put(lay, "hero", name, hb, key=[int(v) for v in key]); s.hero_body = [cx - ux * length / 2, cy - uy * length / 2, cx + ux * length / 2, cy + uy * length / 2]
        return s
    def _plume(s, lay, cx, cy, ang, length, n):
        import skia, fc_actors as FA
        surf = skia.Surface(W, H); cv = surf.getCanvas(); cv.clear(skia.Color4f(0, 0, 0, 0))
        FA.plume(cv, float(cx), float(cy), float(ang), float(length), 0.37, 1.0, n=n)
        a = surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
        lay.alpha_composite(Image.fromarray(a)); return lay
    def photo_hero(s, f, box, crop=None, sharpen=1.4, name="hero_photo", key=None):
        """real photo full-bleed (closeup preset): cover-crop into box."""
        im = Image.open(_p(f)).convert("RGB")
        if crop: im = im.crop(crop)
        bw, bh = box[2] - box[0], box[3] - box[1]; k = max(bw / im.width, bh / im.height); im = im.resize((int(im.width * k + 1), int(im.height * k + 1)), Image.LANCZOS)
        x0 = (im.width - bw) // 2; y0 = (im.height - bh) // 2; im = im.crop((x0, y0, x0 + bw, y0 + bh))
        im = im.filter(ImageFilter.UnsharpMask(2, int(60 * sharpen), 2)); s.im.paste(im, box[:2])
        s.el.append(dict(kind="hero", name=name, bbox=list(box), **({"key": key} if key else {}))); return s
    # ------------------------------------------------------------ graphics
    def glow_line(s, pts, col=(255, 214, 40), w=10, glow=28, dash=None, name="line", kind="proof"):
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        if dash:
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                L = math.hypot(x1 - x0, y1 - y0); n = int(L // dash)
                for i in range(0, n, 2):
                    a, b = i / max(1, n), min(1, (i + 1) / max(1, n)); d.line([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)], fill=col + (255,), width=w)
        else: d.line(pts, fill=col + (255,), width=w, joint="curve")
        gl = lay.filter(ImageFilter.GaussianBlur(glow)); ga = np.asarray(gl).astype(np.float32); ga[..., 3] = np.clip(ga[..., 3] * 2.2, 0, 255)
        out = Image.alpha_composite(Image.fromarray(ga.astype(np.uint8)), lay); return s._put(out, kind, name)
    def caliper(s, p1, p2, label, col=(255, 214, 40), px=74, w=9, tick=46, side=1, name="caliper", label_at=None):
        """width caliper across a gap: end bars + arrowed line + label pill (visual proof of the number)."""
        (x1, y1), (x2, y2) = p1, p2; L = math.hypot(x2 - x1, y2 - y1); ux, uy = (x2 - x1) / L, (y2 - y1) / L; nx, ny = -uy, ux
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for (x, y) in (p1, p2): d.line([(x - nx * tick, y - ny * tick), (x + nx * tick, y + ny * tick)], fill=col + (255,), width=w + 3)
        d.line([p1, p2], fill=col + (255,), width=w)
        for (x, y), sg in ((p1, 1), (p2, -1)):
            ax, ay = x + ux * sg * 34, y + uy * sg * 34; d.polygon([(x + ux * sg * 4, y + uy * sg * 4), (ax + nx * 18, ay + ny * 18), (ax - nx * 18, ay - ny * 18)], fill=col + (255,))
        gl = lay.filter(ImageFilter.GaussianBlur(16)); ga = np.asarray(gl).astype(np.float32); ga[..., :3] = 255; ga[..., 3] = np.clip(ga[..., 3] * 1.6, 0, 255)
        dk = lay.filter(ImageFilter.GaussianBlur(5)); dka = np.asarray(dk).astype(np.float32); dka[..., :3] = 0; dka[..., 3] *= 0.8
        out = Image.alpha_composite(Image.alpha_composite(Image.fromarray(dka.astype(np.uint8)), Image.fromarray(ga.astype(np.uint8)).point(lambda v: v)), lay)
        s._put(out, "proof", name)
        mx, my = (x1 + x2) / 2 + nx * side * (tick + px * 0.75), (y1 + y2) / 2 + ny * side * (tick + px * 0.75)
        if label_at: mx, my = label_at
        s.pill(label, (mx, my), px=px, fg=(20, 20, 24), bgc=col, name=name + "_label"); return s
    def warn_glow(s, center, r, col=(255, 40, 30), op=0.75, ring=0.0, name="warn"):
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt((xx - center[0]) ** 2 + (yy - center[1]) ** 2) / r; a = np.clip(1 - d, 0, 1) ** 1.8 * op
        ring = np.exp(-((d - 0.62) / 0.12) ** 2) * ring
        arr = np.zeros((H, W, 4), np.uint8); arr[..., 0], arr[..., 1], arr[..., 2] = col; arr[..., 3] = np.clip((a + ring * op) * 255, 0, 255)
        s.im = Image.alpha_composite(s._rgba(), Image.fromarray(arr)).convert("RGB")
        s.el.append(dict(kind="proof", name=name, bbox=[int(center[0] - r * 0.7), int(center[1] - r * 0.7), int(center[0] + r * 0.7), int(center[1] + r * 0.7)])); return s
    # ------------------------------------------------------------ supporting
    def flag(s, f, center, w=190, tilt=-4, name=None):
        fl = Image.open(_p(f)).convert("RGBA"); h = int(w * fl.height / fl.width); fl = fl.resize((w, h), Image.LANCZOS)
        card = Image.new("RGBA", (w + 16, h + 16), (255, 255, 255, 255)); card.paste(fl, (8, 8), fl)
        m = Image.new("L", card.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, card.width - 1, card.height - 1], 18, fill=255); card.putalpha(m)
        return s._card(card, center, tilt, "flag", name or os.path.basename(f))
    def mark_hero(s, bbox, key=None, name="hero_terrain"):
        s.el.append(dict(kind="hero", name=name, bbox=list(bbox), **({"key": key} if key else {}))); return s
    def tint(s, box, col, op=0.25, feather=40, name="tint"):
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle(box, fill=int(255 * op))
        m = m.filter(ImageFilter.GaussianBlur(feather)); c = Image.new("RGBA", (W, H), tuple(col) + (255,)); c.putalpha(m)
        s.im = Image.alpha_composite(s._rgba(), c).convert("RGB"); return s
    def inset(s, f, center, w=360, tilt=5, crop=None, caption=None, name=None, kind="inset"):
        ph = Image.open(_p(f)).convert("RGB")
        if crop: ph = ph.crop(crop)
        h = int(w * ph.height / ph.width); ph = ph.resize((w, h), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 50, 2))
        cap_h = 0
        if caption:
            px_ = 34; f_ = C.font(px_)
            while ImageDraw.Draw(Image.new("L", (8, 8))).textbbox((0, 0), caption, font=f_)[2] > w - 8 and px_ > 16: px_ -= 2; f_ = C.font(px_)
            cap_h = 56
        card = Image.new("RGBA", (w + 24, h + 24 + cap_h), (250, 250, 246, 255)); card.paste(ph, (12, 12))
        if caption:
            d = ImageDraw.Draw(card); bb = d.textbbox((0, 0), caption, font=f_); d.text(((card.width - (bb[2] - bb[0])) / 2 - bb[0], h + 18 + (cap_h - (bb[3] - bb[1])) / 2 - bb[1]), caption, font=f_, fill=(30, 30, 34))
        m = Image.new("L", card.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, card.width - 1, card.height - 1], 16, fill=255); card.putalpha(m)
        s._card(card, center, tilt, kind, name or os.path.basename(f))
        if caption and s.el: s.el[-1]["text"] = caption      # caption text inside the card: protected by [thumb-text-occlusion]
        return s
    def _card(s, card, center, tilt, kind, name):
        rc = card.rotate(-tilt, resample=Image.BICUBIC, expand=True); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh = Image.new("RGBA", rc.size, (0, 0, 0, 0)); sh.putalpha(rc.split()[3].filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * 0.6)))
        x, y = int(center[0] - rc.width / 2), int(center[1] - rc.height / 2); lay.alpha_composite(sh, (x + 8, y + 14)); lay.alpha_composite(rc, (x, y))
        s._put(lay, kind, name, [x, y, x + rc.width, y + rc.height]); return s
    def pill(s, txt, center, px=56, fg=(255, 255, 255), bgc=(16, 22, 34), name=None, kind="pill"):
        f = C.font(px); d = ImageDraw.Draw(Image.new("RGBA", (8, 8))); bb = d.textbbox((0, 0), txt, font=f); tw, th = bb[2] - bb[0], bb[3] - bb[1]
        pw, ph = tw + px * 0.9, th + px * 0.62; x0, y0 = center[0] - pw / 2, center[1] - ph / 2
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([x0 + 4, y0 + 8, x0 + pw + 4, y0 + ph + 8], ph / 2, fill=(0, 0, 0, 150)); sh = sh.filter(ImageFilter.GaussianBlur(8))
        dd.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], ph / 2, fill=tuple(bgc) + (240,), outline=(255, 255, 255, 230), width=4)
        dd.text((center[0] - tw / 2 - bb[0], center[1] - th / 2 - bb[1]), txt, font=f, fill=tuple(fg) + (255,))
        s._put(Image.alpha_composite(sh, lay), kind, name or txt, [int(x0), int(y0), int(x0 + pw), int(y0 + ph)]); return s
    def label(s, txt, center, px=64, col=(255, 255, 255), name=None):
        return s.bigtext([(txt, px, col)], center, tilt=-3, kind="label", name=name or txt, stroke=7)
    def bigtext(s, lines, center, tilt=-4, kind="headline", name=None, stroke=12, gap=0.10, grad=True, max_w=None):
        """[(text, px, col)] stacked, centred on center; heavy stroke + drop shadow; first line may get a vertical gradient."""
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); max_w = max_w or (TEXT_BOX[2] - TEXT_BOX[0])
        rows = []
        for txt, px, col in lines:
            f = C.font(px, 700); bb = d.textbbox((0, 0), txt, font=f, stroke_width=stroke)
            if bb[2] - bb[0] > max_w: px = int(px * max_w / (bb[2] - bb[0])); f = C.font(px, 700); bb = d.textbbox((0, 0), txt, font=f, stroke_width=stroke)
            rows.append((txt, f, col, bb, px))
        tot = sum(r[3][3] - r[3][1] for r in rows) + gap * sum(r[4] for r in rows[1:]); y = center[1] - tot / 2
        for i, (txt, f, col, bb, px) in enumerate(rows):
            x = center[0] - (bb[2] - bb[0]) / 2 - bb[0]
            d.text((x, y - bb[1]), txt, font=f, fill=(12, 14, 22, 255), stroke_width=stroke, stroke_fill=(12, 14, 22, 255))
            if grad and i == 0 and col == (255, 214, 40):
                tl = Image.new("L", (W, H), 0); ImageDraw.Draw(tl).text((x, y - bb[1]), txt, font=f, fill=255)
                g = np.zeros((H, W, 4), np.uint8); yy = np.arange(H)[:, None]; u = np.clip((yy - y) / max(1, bb[3] - bb[1]), 0, 1)
                g[..., 0] = 255; g[..., 1] = (236 - 60 * u).astype(np.uint8); g[..., 2] = (90 - 80 * u).clip(0).astype(np.uint8); g[..., 3] = np.asarray(tl)
                lay = Image.alpha_composite(lay, Image.fromarray(g)); d = ImageDraw.Draw(lay)
            else: d.text((x, y - bb[1]), txt, font=f, fill=tuple(col) + (255,))
            y += (bb[3] - bb[1]) + gap * px
        lay = lay.rotate(-tilt, resample=Image.BICUBIC, center=center)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh.putalpha(lay.split()[3].filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.8)))
        sh = sh.transform((W, H), Image.AFFINE, (1, 0, -6, 0, 1, -14))
        out = Image.alpha_composite(sh, lay); return s._put(out, kind, name or " / ".join(l[0] for l in lines), C._mask_bbox(lay, thr=40))
    # ------------------------------------------------------------ output + gates
    def save(s, out, meta=None):
        os.makedirs(os.path.dirname(out), exist_ok=True)
        C.save_thumb(s.im, out, png_path=out[:-4] + ".png")
        L = dict(slug=s.slug, preset=s.preset, size=[W, H], elements=s.el, **(meta or {}))
        L["gates"] = check_image(out, L); json.dump(L, open(out[:-4] + "_layout.json", "w"), indent=1); return L

def _cover(el, B=48):
    x0, y0, x1, y1 = C.GRID_CROP; cov = np.zeros(((y1 - y0) // B, (x1 - x0) // B), bool)
    for e in el:
        if e["kind"] in ("bg",): continue
        a, b, c, d = e["bbox"]; cov[max(0, (b - y0) // B):max(0, (d - y0 + B - 1) // B), max(0, (a - x0) // B):max(0, (c - x0 + B - 1) // B)] = True
    return cov
def low_detail(path, B=48):
    """fraction of grid-crop blocks that are flat (blurred-luma std < 12 and no strong highlight): the 'empty' measure."""
    from scipy import ndimage as nd
    a = np.asarray(Image.open(path).convert("RGB").resize((W, H))).astype(np.float32); Y = a @ [0.299, 0.587, 0.114]; Yb = nd.gaussian_filter(Y, 2.5)
    x0, y0, x1, y1 = C.GRID_CROP; n = low = 0; flat = []
    for y in range(y0, y1 - B + 1, B):
        row = []
        for x in range(x0, x1 - B + 1, B):
            blk = Y[y:y + B, x:x + B]; f = Yb[y:y + B, x:x + B].std() < 12 and (blk.max() - np.median(blk)) < 70; row.append(f); n += 1; low += f
        flat.append(row)
    return low / n, np.array(flat)
def check_image(path, L=None, max_low=0.35, max_bare=0.55):
    fails = []; lo, flat = low_detail(path)
    R = dict(low_detail=round(lo, 3))
    if lo > max_low: fails.append(f"[thumb-empty] low-detail area {lo:.0%} of the grid crop (> {max_low:.0%})")
    if L:
        cov = _cover(L["elements"]); h, w = min(cov.shape[0], flat.shape[0]), min(cov.shape[1], flat.shape[1]); bare = float(1 - cov[:h, :w].mean()); R["bare_bg"] = round(bare, 3)
        if bare > max_bare: fails.append(f"[thumb-empty] {bare:.0%} of the grid crop has no element (bare background > {max_bare:.0%})")
        hero = [e for e in L["elements"] if e["kind"] == "hero"]
        if hero:
            a, b, c, d = hero[0]["bbox"]; hf = max(0, min(c, W) - max(a, 0)) * max(0, min(d, H) - max(b, 0)) / (W * H); R["hero_frac"] = round(hf, 3)
            if hf < 0.30: fails.append(f"[thumb-hero] hero bbox covers {hf:.0%} of the frame (< 30%; target 40-50%)")
            key = hero[0].get("key")
        else: fails.append("[thumb-hero] no hero element"); key = None
        for e in L["elements"]:
            a, b, c, d = e["bbox"]
            if e["kind"] in ("headline", "number", "pill", "label"):
                if a < TEXT_BOX[0] or b < TEXT_BOX[1] or c > TEXT_BOX[2] + 20 or d > TEXT_BOX[3]: fails.append(f"[thumb-safe] {e['kind']} '{e['name']}' {e['bbox']} outside text box {TEXT_BOX}")
                if key and not (c < key[0] or a > key[2] or d < key[1] or b > key[3]):
                    ov = (min(c, key[2]) - max(a, key[0])) * (min(d, key[3]) - max(b, key[1])) / max(1, (c - a) * (d - b))
                    if ov > 0.12: fails.append(f"[thumb-hero-cover] {e['kind']} '{e['name']}' covers {ov:.0%} of the hero key part")
            if e["kind"] in ("flag", "inset", "headline", "number", "pill", "label") or (e["kind"] == "proof" and e["name"].endswith("_card")):
                g = GRID_SAFE
                if a < g[0] or b < g[1] or c > g[2] or d > g[3]: fails.append(f"[thumb-safe] {e['kind']} '{e['name']}' {e['bbox']} outside the Shorts grid safe box {g} (>= {EDGE}px from edges, above the view-count bar)")
                if c > UI_COL[0] and not (d < UI_COL[1] or b > UI_COL[3]): fails.append(f"[thumb-safe] {e['kind']} '{e['name']}' {e['bbox']} in the Shorts action column")
        fails += text_occlusion(L["elements"])
        if not any(e["kind"] == "proof" for e in L["elements"]): fails.append("[thumb-proof] no visual-proof graphic (caliper / warning glow / glow line)")
        if not any(e["kind"] == "number" for e in L["elements"]): fails.append("[thumb-number] no big number")
    R["fails"] = fails; return R
TEXT_KINDS = ("headline", "number", "pill", "label")
def text_occlusion(elements, pad=None):
    """[thumb-text-occlusion] (t721u rule "글자 좀 가리지마 그래픽이든 뭐든", shared with fc_keepout): layout order = draw order, so any
    element drawn AFTER a text element (headline / number / pill / label / captioned inset) whose bbox comes within fc_keepout.PAD px
    of the text bbox covers (or crowds) that text -> FAIL.  Elements drawn before text sit underneath it and are fine; hero plates excluded."""
    if pad is None:
        try: import fc_keepout as K; pad = int(K.PAD)
        except Exception: pad = 10
    fails = []
    for i, t in enumerate(elements):
        if not (t["kind"] in TEXT_KINDS or t.get("text")): continue
        a, b, c, d = t["bbox"]; a, b, c, d = a - pad, b - pad, c + pad, d + pad
        for o in elements[i + 1:]:
            if o["kind"] in ("hero", "bg"): continue
            p, q, r, u = o["bbox"]
            if p < c and r > a and q < d and u > b:
                fails.append(f"[thumb-text-occlusion] {o['kind']} '{o['name']}' {o['bbox']} drawn over / within {pad}px of text {t['kind']} '{t['name']}' {t['bbox']} - move it (keep-out rule t721u)")
    return fails
def repeat_check(slug, preset, n=3):
    try: E = [e for e in json.load(open(LOG))["episodes"] if e["episode"] != slug]
    except FileNotFoundError: E = []
    last = E[-n:]
    if any(e["preset"] == preset for e in last): return [f"[thumb-repeat] preset '{preset}' used by {[e['episode'] for e in last if e['preset'] == preset]} (last {n}: {[e['episode'] + ':' + e['preset'] for e in last]})"]
    return []
def log(slug, preset, path):
    try: J = json.load(open(LOG))
    except FileNotFoundError: J = dict(about="t693u thumbnail composition presets per episode; [thumb-repeat] FAILs when a preset matches any of the last 3 episodes.", presets=PRESETS, episodes=[])
    J["episodes"] = [e for e in J["episodes"] if e["episode"] != slug] + [dict(episode=slug, preset=preset, file=path)]
    json.dump(J, open(LOG, "w"), indent=1)

def build(recipe, bg, out, slug, check_repeat=True):
    """recipe = {"preset": name, "steps": [[method, {kwargs}], ...]} -> thumb jpg/png + layout json; returns layout (with gate fails)."""
    T = Thumb(bg, recipe["preset"], slug)
    for m, kw in recipe["steps"]:
        kw = {k: (tuple(v) if isinstance(v, list) and k in ("col", "fg", "bgc") else v) for k, v in kw.items()}
        if m == "bigtext" or m == "number":
            kw["lines"] = [(a, b, tuple(c)) for a, b, c in kw["lines"]]
            if m == "number": kw.setdefault("kind", "number"); m = "bigtext"
        getattr(T, m)(**kw)
    L = T.save(out, meta=dict(recipe=recipe))
    if check_repeat: L["gates"]["fails"] += repeat_check(slug, recipe["preset"])
    json.dump(L, open(out[:-4] + "_layout.json", "w"), indent=1)
    return L
if __name__ == "__main__":
    rc, bg, out, slug = sys.argv[1:5]
    L = build(json.load(open(rc)), bg, out, slug)
    print(json.dumps(L["gates"]))
