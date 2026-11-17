"""compose.py — GGT thumbnail compositor with YouTube Mobile Shorts 3-Column Grid Safe-Zone enforcement (2026-10-26).
Measured on YouTube mobile channel Shorts grid (1179x2556 iPhone screenshot):
Each 390x651 grid tile crops a 1080x1920 thumbnail to:
  CROP_BOX = (x0=52, y0=152, x1=1028, y1=1768)   [976 x 1616 px, aspect 390:651 = 0.599]
  Bottom view-count gradient bar covers y = 1610..1768.
Therefore, all headline text and place labels (including stroke & drop shadow) are strictly clamped inside:
  SAFE_BOX = (x_min=110, y_min=220, x_max=970, y_max=1540)
"""
import sys, os, math, json, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

FRED = "/usr/share/fonts/truetype/sand-box/google/Fredoka/Fredoka-VariableFont_wdth,wght.ttf"
W, H = 1080, 1920
GRID_CROP = (52, 152, 1028, 1768)
SAFE_BOX = (110, 220, 970, 1540)

def font(px, w=700):
    f = ImageFont.truetype(FRED, int(px))
    try:
        f.set_variation_by_axes([w, 100])
    except Exception:
        try:
            f.set_variation_by_name('Bold')
        except Exception:
            pass
    return f

def _mask_bbox(rgba_im, thr=20):
    a = np.asarray(rgba_im)[..., 3]
    ys, xs = np.nonzero(a > thr)
    if len(xs) == 0:
        return None
    return [int(xs.min()), int(ys.min()), int(xs.max() + 1), int(ys.max() + 1)]

def base(src, focus=None, dim=0.0, sat=1.08, con=1.04):
    im = Image.open(src).convert('RGB').resize((W, H), Image.LANCZOS)
    im = ImageEnhance.Color(im).enhance(sat)
    im = ImageEnhance.Contrast(im).enhance(con)
    a = np.asarray(im).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.5) / (H * 0.62)) ** 2)
    v = 1 - 0.28 * np.clip(r - 0.55, 0, 1) ** 1.5
    if focus:
        fx, fy, fr = focus
        d = np.sqrt((xx - fx) ** 2 + (yy - fy) ** 2)
        v *= 1 - dim * np.clip((d - fr) / (fr * 1.2), 0, 1)
    # Soft top darkening extending down to 0.44H so lowered headline (y=240..540) has high contrast
    v *= 1 - 0.34 * np.clip(1 - yy / (H * 0.44), 0, 1) ** 1.5
    a *= v[..., None]
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    out.info["thumb_bboxes"] = []
    return out

def glow_mask(im, cond, blur=10, gain=0.9, col=(255, 220, 60)):
    bboxes = list(im.info.get("thumb_bboxes", []))
    a = np.asarray(im).astype(np.float32)
    m = cond(a).astype(np.float32)
    g = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur))).astype(np.float32) / 255
    a = a + gain * g[..., None] * (np.array(col)[None, None] - a * 0.35)
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    out.info["thumb_bboxes"] = bboxes
    return out

def text(im, lines, y0=245, tilt=-3.0, gap=0.95, max_w=790):
    """lines: [(txt, px, col)] centred inside mobile Shorts grid safe zone (y >= 240, width <= 790)."""
    bboxes = list(im.info.get("thumb_bboxes", []))
    y0 = max(int(y0), 245)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    y = y0
    for txt, px, col in lines:
        px = min(int(px), 175)
        f = font(px)
        bb = d.textbbox((0, 0), txt, font=f)
        w = bb[2] - bb[0]
        if w > max_w:
            px = int(px * max_w / w)
            f = font(px)
            bb = d.textbbox((0, 0), txt, font=f)
            w = bb[2] - bb[0]
        x = (W - w) / 2 - bb[0]
        d.text((x, y - bb[1]), txt, font=f, fill=col + (255,))
        y += (bb[3] - bb[1]) + px * (gap - 0.75) + px * 0.12
    lay = lay.rotate(-tilt, resample=Image.BICUBIC, center=(W / 2, (y0 + y) / 2))
    # Verify rotated text stays below y_min = 225; shift down if needed
    tb = _mask_bbox(lay, thr=15)
    if tb and tb[1] < SAFE_BOX[1] + 10:
        dy = (SAFE_BOX[1] + 10) - tb[1]
        lay = lay.transform((W, H), Image.AFFINE, (1, 0, 0, 0, 1, -dy))
        y += dy
    al = lay.split()[3]
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh.putalpha(al.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.75)))
    sh = sh.transform((W, H), Image.AFFINE, (1, 0, -4, 0, 1, -9))
    edge = Image.new('RGBA', (W, H), (10, 14, 22, 0))
    edge.putalpha(al.filter(ImageFilter.MaxFilter(5)).point(lambda v: int(v * 0.55)))
    comp_txt = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    comp_txt = Image.alpha_composite(comp_txt, sh)
    comp_txt = Image.alpha_composite(comp_txt, edge)
    comp_txt = Image.alpha_composite(comp_txt, lay)
    full_bb = _mask_bbox(comp_txt, thr=25)
    if full_bb:
        bboxes.append({"kind": "headline", "text": " / ".join(x[0] for x in lines), "bbox": full_bb})
    out = im.convert('RGBA')
    out = Image.alpha_composite(out, comp_txt).convert('RGB')
    out.info["thumb_bboxes"] = bboxes
    return out, y

def label(im, txt, pos, px, target=None, tilt=-4.0, bend=0.35, col=(255, 255, 255)):
    """GGT place label (Fredoka Bold, white, soft shadow) clamped strictly inside SAFE_BOX (110..970, 220..1540)."""
    bboxes = list(im.info.get("thumb_bboxes", []))
    px = min(int(px), 84)
    f = font(px)
    dummy = ImageDraw.Draw(Image.new('RGBA', (10, 10)))
    bb = dummy.textbbox((0, 0), txt, font=f)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    if w > 640:
        px = int(px * 640 / w)
        f = font(px)
        bb = dummy.textbbox((0, 0), txt, font=f)
        w, h = bb[2] - bb[0], bb[3] - bb[1]
    # Clamp label center pos so [cx - w/2 - 25, cx + w/2 + 25] stays inside [SAFE_BOX[0], SAFE_BOX[2]]
    pad_x = w / 2 + 28
    pad_y = h / 2 + 28
    cx = float(np.clip(pos[0], SAFE_BOX[0] + pad_x, SAFE_BOX[2] - pad_x))
    cy = float(np.clip(pos[1], max(SAFE_BOX[1] + pad_y, 560), SAFE_BOX[3] - pad_y))
    pos = (cx, cy)

    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x = pos[0] - w / 2 - bb[0]
    y = pos[1] - h / 2 - bb[1]
    d.text((x, y), txt, font=f, fill=col + (255,))
    lay = lay.rotate(-tilt, resample=Image.BICUBIC, center=pos)
    t_bb = _mask_bbox(lay, thr=20)
    if t_bb:
        bboxes.append({"kind": "label", "text": txt, "bbox": [t_bb[0] - 8, t_bb[1] - 8, t_bb[2] + 12, t_bb[3] + 14]})
    if target:
        d = ImageDraw.Draw(lay)
        tx = float(np.clip(target[0], SAFE_BOX[0] + 15, SAFE_BOX[2] - 15))
        ty = float(np.clip(target[1], SAFE_BOX[1] + 15, SAFE_BOX[3] - 15))
        sx = pos[0]
        sy = pos[1] + h * 0.72 if ty > pos[1] else pos[1] - h * 0.72
        mx, my = (sx + tx) / 2, (sy + ty) / 2
        nx, ny = -(ty - sy), (tx - sx)
        c_x, c_y = mx + nx * bend, my + ny * bend
        pts = [((1 - u) ** 2 * sx + 2 * (1 - u) * u * c_x + u * u * tx,
                (1 - u) ** 2 * sy + 2 * (1 - u) * u * c_y + u * u * ty) for u in np.linspace(0, 1, 60)]
        d.line(pts, fill=(255, 255, 255, 255), width=7, joint='curve')
        ang = math.atan2(pts[-1][1] - pts[-4][1], pts[-1][0] - pts[-4][0])
        L = 28
        d.polygon([(tx, ty),
                   (tx - L * math.cos(ang - 0.45), ty - L * math.sin(ang - 0.45)),
                   (tx - L * math.cos(ang + 0.45), ty - L * math.sin(ang + 0.45))], fill=(255, 255, 255, 255))
    al = lay.split()[3]
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh.putalpha(al.filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * 0.7)))
    sh = sh.transform((W, H), Image.AFFINE, (1, 0, -3, 0, 1, -6))
    out = Image.alpha_composite(im.convert('RGBA'), sh)
    out = Image.alpha_composite(out, lay).convert('RGB')
    out.info["thumb_bboxes"] = bboxes
    return out

def save_thumb(im, jpg_path, png_path=None, quality=92):
    """Save thumbnail JPEG/PNG + companion JSON layout file for preflight mobile-grid verification."""
    bboxes = list(im.info.get("thumb_bboxes", []))
    if png_path:
        im.save(png_path)
    im.save(jpg_path, quality=quality)
    meta_path = os.path.splitext(jpg_path)[0] + "_layout.json"
    json.dump({"grid_crop": GRID_CROP, "safe_box": SAFE_BOX, "elements": bboxes}, open(meta_path, "w"), indent=1)
    return meta_path
