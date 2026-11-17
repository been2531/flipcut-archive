"""usflag.py: Clean United States flag texture laid out for the contiguous USA cut-out (GGT-style readable flag fill)."""
import numpy as np
from PIL import Image, ImageDraw

def for_cutout(cut, rings, merc, px=1200, ss=2):
    b = cut.mb
    bw, bh = max(1e-6, b[2] - b[0]), max(1e-6, b[3] - b[1])
    W = px * ss
    H = max(64, int(round(px * bh / bw)) * ss)
    img = Image.new("RGBA", (W, H), (242, 242, 244, 255))
    d = ImageDraw.Draw(img)
    RED = (186, 26, 48, 255)
    WHT = (244, 244, 246, 255)
    BLU = (20, 48, 112, 255)
    # 13 horizontal stripes
    for i in range(13):
        y0 = int(round(i * H / 13.0))
        y1 = int(round((i + 1) * H / 13.0))
        d.rectangle((0, y0, W, y1), fill=RED if i % 2 == 0 else WHT)
    # Blue union canton (top-left 42% width, 7/13 height)
    cw = int(round(W * 0.42))
    ch = int(round(H * 7.0 / 13.0))
    d.rectangle((0, 0, cw, ch), fill=BLU)
    # Crisp 50-star grid (5x6 + 4x5 staggered)
    for row in range(9):
        cols = 6 if row % 2 == 0 else 5
        y = ch * (row + 1) / 10.0
        for col in range(cols):
            x = cw * ((col + 1) / 7.0 if row % 2 == 0 else (col + 1.5) / 7.0)
            r = max(3, int(round(min(cw, ch) * 0.032)))
            d.ellipse((x - r, y - r, x + r, y + r), fill=WHT)
    return np.asarray(img.resize((W // ss, H // ss), Image.LANCZOS))
