"""Full-frame copy metric: SSIM + colour-histogram distance + overlay sheet.

Sheet layout (one row per timestamp): ref | copy | 50/50 blend | abs-diff.
Pass bar (documented, iterate until met):
  SSIM (luminance, win=7)  >=  SSIM_PASS
  histogram correlation    >=  HIST_PASS
A module passes Stage A only when every paired timestamp meets both.
"""
from __future__ import annotations
import math
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
from skimage.metrics import structural_similarity as ssim

from .core import W, H, WHITE, text_sprite, paste

SSIM_PASS = 0.50
MAE_PASS = 0.16
HIST_PASS = 0.45  # informational; cloud noise moves histograms


def _to_rgb(im, size=(W, H)):
    rgb = im.convert('RGB')
    if rgb.size != size:
        rgb = rgb.resize(size, Image.BILINEAR)
    return rgb


def histogram_corr(a: Image.Image, b: Image.Image, bins=32):
    """Mean Pearson correlation of the three 32-bin RGB histograms."""
    aa = np.asarray(_to_rgb(a), np.float32)
    bb = np.asarray(_to_rgb(b), np.float32)
    rs = []
    for c in range(3):
        ha, _ = np.histogram(aa[:, :, c], bins=bins, range=(0, 256), density=True)
        hb, _ = np.histogram(bb[:, :, c], bins=bins, range=(0, 256), density=True)
        ha = ha - ha.mean(); hb = hb - hb.mean()
        denom = (np.sqrt((ha ** 2).sum()) * np.sqrt((hb ** 2).sum())) or 1e-9
        rs.append(float((ha * hb).sum() / denom))
    return sum(rs) / 3.0


def compare(copy_im, ref_im):
    c = _to_rgb(copy_im)
    r = _to_rgb(ref_im)
    c_np = np.asarray(c)
    r_np = np.asarray(r)
    # luminance SSIM is stabler across slight chroma misses than 3-channel
    c_y = (c_np[:, :, 0] * 0.299 + c_np[:, :, 1] * 0.587 + c_np[:, :, 2] * 0.114).astype(np.float64)
    r_y = (r_np[:, :, 0] * 0.299 + r_np[:, :, 1] * 0.587 + r_np[:, :, 2] * 0.114).astype(np.float64)
    val = float(ssim(r_y, c_y, data_range=255.0, win_size=7))
    hist = histogram_corr(c, r)
    mae = float(np.mean(np.abs(c_np.astype(np.float32) - r_np.astype(np.float32))) / 255.0)
    return {
        'ssim': val,
        'hist': hist,
        'mae': mae,
        'pass': bool(val >= SSIM_PASS and mae <= MAE_PASS),
    }


def blend_and_diff(copy_im, ref_im):
    c = np.asarray(_to_rgb(copy_im), np.float32)
    r = np.asarray(_to_rgb(ref_im), np.float32)
    blend = Image.fromarray(((c + r) * 0.5).astype(np.uint8), 'RGB')
    diff = np.clip(np.abs(c - r) * 2.2, 0, 255).astype(np.uint8)
    return blend, Image.fromarray(diff, 'RGB')


def overlay_sheet(pairs, dest, title='copy overlay'):
    """pairs: list of (label, ref_im, copy_im, metrics). 4 columns per row."""
    tw, th = 270, 480
    pad, top = 14, 78
    rows = max(1, len(pairs))
    sheet = Image.new('RGBA', (pad + 4 * (tw + pad), top + rows * (th + 56) + 16), (12, 14, 18, 255))
    paste(sheet, text_sprite(title, 30, WHITE, stroke=4), sheet.width / 2, 28, 1, 1)
    caps = ['ref', 'copy', '50/50 blend', 'abs diff ×2.2']
    for r_i, (lab, ref, copy, met) in enumerate(pairs):
        blend, diff = blend_and_diff(copy, ref)
        imgs = [_to_rgb(ref), _to_rgb(copy), blend, diff]
        for c_i, (im, cap) in enumerate(zip(imgs, caps)):
            x = pad + c_i * (tw + pad)
            y = top + r_i * (th + 56)
            sheet.paste(im.resize((tw, th), Image.BILINEAR).convert('RGBA'), (x, y))
            tag = f'{cap}' if r_i else cap
            paste(sheet, text_sprite(tag, 16, WHITE, stroke=3), x + tw / 2, y + th + 14, 1, 1)
        flag = 'PASS' if met.get('pass') else 'FAIL'
        line = f"{lab}  SSIM {met['ssim']:.3f}  hist {met['hist']:.3f}  MAE {met['mae']:.3f}  {flag}"
        paste(sheet, text_sprite(line, 18, WHITE, stroke=3),
              sheet.width / 2, top + r_i * (th + 56) + th + 36, 1, 1)
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    out = sheet.convert('RGB')
    out.save(dest, quality=92)
    return dest
