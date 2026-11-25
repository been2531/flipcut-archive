"""Deterministic synthetic frames for QC tests (no MP4s / network needed)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ggt_env as GE  # noqa: E402

W, H = 1080, 1920


def map_background(seed: int = 7) -> Image.Image:
    """Textured land (left/top) + ocean (right/bottom) + a coastline, roughly DEM-like."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    noise = rng.normal(0, 1, (H // 8, W // 8)).astype(np.float32)
    noise = np.array(Image.fromarray(noise).resize((W, H), Image.BICUBIC))
    land = np.stack([150 + 18 * noise, 128 + 15 * noise, 92 + 10 * noise], -1)
    ocean = np.stack([30 + 0 * xx, 92 + 4 * noise, 128 + 6 * noise], -1)
    coast = (xx + 160 * np.sin(yy / 210.0)) > 610
    img = np.where(coast[..., None], ocean, land)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")


def font(family: str, size: int, weight: int | None = None):
    return GE.load_font(family, size, weight)


def draw_old_badge(img: Image.Image, cx: float, cy: float, title="12%", sub="GLOBAL TRADE", alpha=228, outline=True):
    """Exact re-creation of the pre-c4a6ad0 draw_badge (the '12% GLOBAL TRADE' dark box)."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f_big, f_sub = font("sans_bold", 40), font("sans_bold", 26)
    accent = (255, 201, 60)
    tw = max(d.textlength(title, font=f_big), d.textlength(sub, font=f_sub)) + 36
    bh = 82 if sub else 48
    bx, by = cx - tw * 0.5, cy - bh * 0.5
    d.rounded_rectangle((bx + 3, by + 5, bx + tw + 3, by + bh + 5), radius=12, fill=(6, 10, 14, int(165 * alpha / 228)))
    d.rounded_rectangle((bx, by, bx + tw, by + bh), radius=12, fill=(14, 24, 34, alpha),
                        outline=(accent + (245,)) if outline else None, width=3 if outline else 0)
    d.text((bx + 18, by + 11), title, font=f_big, fill=accent + (255,))
    if sub:
        d.text((bx + 18, by + 48), sub, font=f_sub, fill=(235, 240, 244, 245))
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def draw_pill(img: Image.Image, cx: float, cy: float, text="SUEZ CANAL", alpha=200, size=54):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = font("anton", size)
    tw = d.textlength(text, font=f)
    x0, y0 = cx - tw / 2 - 28, cy - size * 0.75
    d.rounded_rectangle((x0, y0, x0 + tw + 56, y0 + size * 1.5), radius=int(size * 0.75), fill=(8, 8, 10, alpha))
    d.text((cx, cy), text, font=f, fill=(255, 255, 255, 255), anchor="mm")
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def draw_stroked(img: Image.Image, cx: float, cy: float, text="12%", size=86, fill=(255, 210, 60), shadow=True):
    """Current GGT style: stroked Anton with soft drop shadow, no box."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = font("anton", size)
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((cx + 3, cy + 5), text, font=f, fill=(0, 0, 0, 150), anchor="mm",
                                stroke_width=max(2, size // 18), stroke_fill=(0, 0, 0, 150))
        ov = Image.alpha_composite(ov, sh.filter(ImageFilter.GaussianBlur(4)))
        d = ImageDraw.Draw(ov)
    d.text((cx, cy), text, font=f, fill=fill + (255,), anchor="mm", stroke_width=max(2, size // 18), stroke_fill=(12, 12, 14, 255))
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def caption_frame(words: str, baseline_y: int = 1370, size: int = 64, x_center: int = 540, bg=None):
    """One caption line drawn with anchor 'ms' (baseline) like draw_ggt_captions."""
    img = (bg or map_background()).copy()
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = font("inter", size, 800)
    d.text((x_center, baseline_y), words, font=f, fill=(255, 255, 255, 255), anchor="ms", stroke_width=5, stroke_fill=(0, 0, 0, 255))
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB"), d.textbbox((x_center, baseline_y), words, font=f, anchor="ms", stroke_width=5)
