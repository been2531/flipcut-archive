#!/usr/bin/env python3
"""FlipCut end CTA (premium): self-drawn generic subscribe pill, not a YouTube asset.
Writes transparent 1080x1920 RGBA frames <outdir>/cta_%03d.png (+ optional --sfx wav).
The renderer (clip.ts) blurs the picture window behind it; this file draws vignette, pill,
tap ripple, '✓ 구독중' state, thin ring and outline bell.
  python3 subscribe_cta.py <outdir> --top 520 --bottom 1316 [--dur 3.0] [--sfx out.wav]
Timeline (s): 0-0.5 vignette + pill fade/rise | 0.9-1.45 tap dot glides in | 1.5 press |
1.62 graphite '구독중' crossfade + ring | 1.75 bell fades in with a damped swing | hold.
"""
import argparse, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ap = argparse.ArgumentParser()
ap.add_argument("outdir"); ap.add_argument("--top", type=int, default=520); ap.add_argument("--bottom", type=int, default=1316)
ap.add_argument("--dur", type=float, default=3.0); ap.add_argument("--fps", type=int, default=30); ap.add_argument("--sfx", default="")
ap.add_argument("--no-vignette", action="store_true", help="keep the picture clear (no dark vignette)")
ap.add_argument("--font", default=str(Path(__file__).resolve().parent / "fonts/Pretendard-Bold.otf"))
a = ap.parse_args()
out = Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
W, H, S = 1080, 1920, 2
cx, cy = W // 2, (a.top + a.bottom) // 2
BW, BH, FS = 680, 176, 76
TAP, DONE = 1.5, 1.62
RED_T, RED_B = (196, 20, 28), (142, 14, 20)       # #C4141C → #8E0E14
GR_T, GR_B = (52, 53, 57), (30, 31, 34)            # graphite
clamp = lambda x: max(0.0, min(1.0, x))
seg = lambda t, t0, t1: clamp((t - t0) / (t1 - t0))
eo = lambda x: 1 - (1 - x) ** 3                    # ease-out cubic
eio = lambda x: 3 * x * x - 2 * x * x * x          # smoothstep
F = {}
def font(px):
    px = int(px)
    if px not in F: F[px] = ImageFont.truetype(a.font, px)
    return F[px]
mix = lambda c1, c2, k: tuple(int(c1[i] + (c2[i] - c1[i]) * k) for i in range(3))

# static vignette (smooth dark, radial, only inside the picture window)
vh = a.bottom - a.top
vg = Image.radial_gradient("L").resize((W, int(vh * 1.0)))
vig = Image.new("RGBA", (W, vh), (6, 6, 8, 0))
vig.putalpha(vg.point(lambda v: 0 if a.no_vignette else int(120 + v * 0.45)))   # 120 center → ~235 corners

def pill(w, h, top, bot, alpha):
    """vertical-gradient pill with 1.5px soft light edge, at 2x."""
    g = Image.new("RGBA", (int(w * S), int(h * S)))
    gd = ImageDraw.Draw(g)
    for y in range(g.height):
        gd.line([(0, y), (g.width, y)], fill=mix(top, bot, y / max(1, g.height - 1)) + (255,))
    m = Image.new("L", g.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, g.width - 1, g.height - 1), radius=g.height // 2, fill=255)
    g.putalpha(m.point(lambda v: v * alpha // 255))
    e = Image.new("RGBA", g.size, (0, 0, 0, 0))
    ImageDraw.Draw(e).rounded_rectangle((1, 1, g.width - 2, g.height - 2), radius=g.height // 2, outline=(255, 255, 255, int(70 * alpha / 255)), width=3)
    # brighter top edge only (light from above)
    tm = Image.linear_gradient("L").rotate(180).resize(g.size).point(lambda v: v)
    e.putalpha(Image.composite(e.getchannel("A"), Image.new("L", g.size, 0), tm.point(lambda v: 255 if v > 90 else int(v * 2.8))))
    g.alpha_composite(e)
    return g

def bell(d, x, y, r, col, w):
    d.arc((x - r, y - r * 1.05, x + r, y + r * 0.95), 180, 360, fill=col, width=w)
    d.line([(x - r, y), (x - r, y + r * 0.55)], fill=col, width=w)
    d.line([(x + r, y), (x + r, y + r * 0.55)], fill=col, width=w)
    d.line([(x - r * 1.28, y + r * 0.72), (x + r * 1.28, y + r * 0.72)], fill=col, width=w)
    d.line([(x - r * 1.0, y + r * 0.55), (x - r * 1.28, y + r * 0.72)], fill=col, width=w)
    d.line([(x + r * 1.0, y + r * 0.55), (x + r * 1.28, y + r * 0.72)], fill=col, width=w)
    d.arc((x - r * 0.3, y + r * 0.78, x + r * 0.3, y + r * 1.25), 0, 180, fill=col, width=w)
    d.line([(x, y - r * 1.05), (x, y - r * 1.3)], fill=col, width=w)

def check(d, x, y, s, col, w):
    d.line([(x - s, y), (x - s * 0.35, y + s * 0.65), (x + s, y - s * 0.75)], fill=col, width=w, joint="curve")

n = round(a.dur * a.fps)
for i in range(n):
    t = i / a.fps
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    va = eo(seg(t, 0, 0.5))
    v = vig.copy(); v.putalpha(v.getchannel("A").point(lambda p: int(p * va)))
    im.alpha_composite(v, (0, a.top))
    big = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    app = eo(seg(t, 0.05, 0.6))                      # appear: fade + 24px rise + 0.96→1 scale
    press = eio(seg(t, TAP, TAP + 0.1)) - eio(seg(t, TAP + 0.1, TAP + 0.32))
    sc = (0.96 + 0.04 * app) * (1 - 0.035 * press)
    yoff = 24 * (1 - app)
    bw, bh = BW * sc, BH * sc
    px0, py0 = cx - bw / 2, cy - bh / 2 + yoff
    al = int(255 * app)
    if al > 0:
        sh = Image.new("RGBA", big.size, (0, 0, 0, 0))   # refined soft shadow
        ImageDraw.Draw(sh).rounded_rectangle(((px0 + 12) * S, (py0 + 26) * S, (px0 + bw - 12) * S, (py0 + bh + 18) * S), radius=bh / 2 * S, fill=(0, 0, 0, int(170 * app)))
        big.alpha_composite(sh.filter(ImageFilter.GaussianBlur(26 * S)))
        k = eio(seg(t, DONE - 0.06, DONE + 0.22))          # red → graphite crossfade
        p = pill(bw, bh, mix(RED_T, GR_T, k), mix(RED_B, GR_B, k), al)
        big.alpha_composite(p, (int(px0 * S), int(py0 * S)))
        d = ImageDraw.Draw(big)
        f = font(FS * sc * S)
        # label crossfade: '구독' out, '✓ 구독중' in
        for lab, la, chk in (("구독", 1 - k, False), ("구독중", k, True)):
            if la <= 0.01: continue
            lay = Image.new("RGBA", big.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            tw = ld.textlength(lab, font=f); gap = 30 * sc * S if chk else 0; cw = 40 * sc * S if chk else 0
            x = cx * S - (tw + gap + cw) / 2 + cw + gap
            ld.text((x, (cy + yoff) * S), lab, font=f, fill=(255, 255, 255, 255), anchor="lm")
            if chk: check(ld, x - gap - cw / 2, (cy + yoff) * S, 18 * sc * S, (255, 255, 255, 255), int(5 * S))
            lay.putalpha(lay.getchannel("A").point(lambda q: int(q * la * app)))
            big.alpha_composite(lay)
        d = ImageDraw.Draw(big)
    # single thin expanding ring from the pill after the press
    fx = Image.new("RGBA", big.size, (0, 0, 0, 0)); d = ImageDraw.Draw(fx)   # blended FX layer
    rt = seg(t, DONE - 0.04, DONE + 0.75)
    if 0 < rt < 1:
        e = eo(rt); pad = 10 + 46 * e; ra = int(150 * (1 - rt) ** 1.4)
        d.rounded_rectangle(((cx - BW / 2 - pad) * S, (cy - BH / 2 - pad) * S, (cx + BW / 2 + pad) * S, (cy + BH / 2 + pad) * S),
                            radius=(BH / 2 + pad) * S, outline=(255, 255, 255, ra), width=int(2 * S))
    # minimal outline bell, right of the label inside the safe area, damped swing
    bt = eo(seg(t, DONE + 0.12, DONE + 0.5))
    if bt > 0:
        lay = Image.new("RGBA", (160 * S, 160 * S), (0, 0, 0, 0))
        bell(ImageDraw.Draw(lay), 80 * S, 76 * S, 24 * S, (255, 255, 255, 235), int(3.2 * S))
        tt_ = max(0.0, t - DONE - 0.12)
        sw = 12 * math.exp(-tt_ * 3.2) * math.sin(tt_ * 13)
        lay = lay.rotate(sw, resample=Image.BICUBIC, center=(80 * S, 44 * S))
        lay.putalpha(lay.getchannel("A").point(lambda q: int(q * bt)))
        fx.alpha_composite(lay, (int((cx + BW / 2 - 34) * S - 80 * S), int((cy - BH / 2 - 58) * S - 80 * S)))
    # minimal tap: white dot glides in (ease-in-out), press shrinks it + soft ripple
    tx, ty = cx + BW / 2 - 70, cy + 18
    if 0.9 <= t < 2.5:
        m = eio(seg(t, 0.9, 1.45))
        sx, sy = tx + 170, ty + 260
        x, y = sx + (tx - sx) * m, sy + (ty - sy) * m
        fade = eio(seg(t, 0.9, 1.1)) * (1 - eio(seg(t, 1.95, 2.45)))
        r = 22 * (1 - 0.3 * press)
        sh = Image.new("RGBA", big.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse(((x - r) * S, (y - r + 6) * S, (x + r) * S, (y + r + 6) * S), fill=(0, 0, 0, int(110 * fade)))
        fx.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7 * S))); d = ImageDraw.Draw(fx)
        d.ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), fill=(255, 255, 255, int(235 * fade)))
        pr = seg(t, TAP, TAP + 0.55)
        if 0 < pr < 1:
            rr = 22 + 58 * eo(pr)
            d.ellipse(((tx - rr) * S, (ty - rr) * S, (tx + rr) * S, (ty + rr) * S), outline=(255, 255, 255, int(160 * (1 - pr))), width=int(2 * S))
    big.alpha_composite(fx)
    im.alpha_composite(big.resize((W, H), Image.LANCZOS))
    im.save(out / f"cta_{i:03d}.png")
print(f"cta frames: {n} → {out}")

# --- SFX (self-synthesized): muted click at TAP, gentle two-note chime at DONE+0.12 ---
if a.sfx:
    import numpy as np, wave
    sr = 48000; N = int(a.dur * sr); buf = np.zeros(N)
    def put(t0, x):
        j = int(t0 * sr); x = x[: max(0, N - j)]; buf[j:j + len(x)] += x
    tt = lambda d: np.arange(int(d * sr)) / sr
    t = tt(0.05); rng = np.random.default_rng(3)
    nz = np.convolve(rng.standard_normal(len(t)), np.hanning(40) / 20, "same")
    put(TAP, 0.35 * nz * np.exp(-t * 120) + 0.4 * np.sin(2 * np.pi * 140 * t) * np.exp(-t * 80))
    def chime(f0, dur, g):
        t = tt(dur); env = np.minimum(1, t / 0.008) * np.exp(-t * 3.5)
        return g * env * (np.sin(2 * np.pi * f0 * t) + 0.25 * np.sin(2 * np.pi * f0 * 2.0 * t) * np.exp(-t * 4) + 0.08 * np.sin(2 * np.pi * f0 * 3.01 * t) * np.exp(-t * 7))
    put(DONE + 0.12, chime(1175, 1.2, 0.30))     # D6
    put(DONE + 0.22, chime(1568, 1.1, 0.22))     # G6
    k = int(0.004 * sr); buf = np.convolve(buf, np.ones(k) / k, "same")   # soften highs
    buf = buf / max(1e-9, np.abs(buf).max()) * 0.6
    with wave.open(a.sfx, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((buf * 32767).astype("<i2").tobytes())
    print(f"cta sfx → {a.sfx}")
