#!/usr/bin/env python3
"""Prototype renderer for the proposed "one still / one number" format.
Pillow frames piped to ffmpeg. Everything driven by demo/spec.json.
"""
import json, math, os, subprocess, time, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
import numpy as np
import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
W, H, FPS = 1080, 1920, 30
FONT = '/workspace/research/fonts/Montserrat-ExtraBold.ttf'
FONT_B = '/workspace/research/fonts/Montserrat-Black.ttf'
FONT_L = '/workspace/research/fonts/Montserrat-SemiBold.ttf'
ACCENT = (255, 176, 40)

def ease(x):
    return 1 - (1 - x) ** 3

def lerp(a, b, u): return a + (b - a) * u

spec = json.load(open('demo/spec.json'))
words = json.load(open('demo/words.json'))['words']
DUR = spec['dur']
N = int(DUR * FPS)

# ---------- background ----------
bg0 = Image.open(spec['still']).convert('RGB').resize((W, H), Image.LANCZOS)
SC = 1.25
bg_big = bg0.resize((int(W * SC), int(H * SC)), Image.LANCZOS)

# ---------- layers built once ----------
bottom_scrim = Image.new('L', (W, H), 0)
d = ImageDraw.Draw(bottom_scrim)
for y in range(int(H * 0.58), H):
    v = int(200 * max(0.0, (y - H * 0.58) / (H * 0.42)) ** 1.5)
    d.line([(0, y), (W, y)], fill=v)
bottom_scrim = bottom_scrim.filter(ImageFilter.GaussianBlur(8))
scrim_img = Image.new('RGB', (W, H), (4, 8, 14))
scrim_img.putalpha(bottom_scrim)

# vignette
vy, vx = np.mgrid[0:H, 0:W]
vig = (1 - 0.55 * (((vx - W / 2) / (W * 0.75)) ** 2 + ((vy - H / 2) / (H * 0.8)) ** 2)).clip(0, 1)
vig_img = Image.fromarray((np.dstack([vig] * 3) * 255).astype(np.uint8), 'RGB')

# glow sprite
GS = 260
gr = np.zeros((GS, GS, 4), np.uint8)
cy = cx = GS / 2
yy, xx = np.mgrid[0:GS, 0:GS]
r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (GS / 2)
a = (np.clip(1 - r, 0, 1) ** 2.2 * 255).astype(np.uint8)
core = (np.clip(1 - r * 3.2, 0, 1) * 255).astype(np.uint8)
gr[..., 0] = np.maximum(ACCENT[0], core)
gr[..., 1] = np.maximum(ACCENT[1] * (1 - core / 255) * 0.9, core)
gr[..., 2] = (ACCENT[2] * (1 - core / 255)).astype(np.uint8)
gr[..., 3] = a
GLOW = Image.fromarray(gr, 'RGBA')

# ---------- text cache ----------
def text_img(s, size, font=FONT, fill=(255, 255, 255), shadow=True, ls=0):
    f = ImageFont.truetype(font, size)
    pad = size // 2
    probe = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
    bb = probe.textbbox((0, 0), s, font=f)
    w, h = bb[2] - bb[0], size * 1.5
    img = Image.new('RGBA', (int(w) + pad * 2 + 12, int(h)), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    if shadow:
        for ox, oy, al in ((0, 6, 120), (0, 3, 170), (3, 4, 110)):
            dr.text((pad + ox - bb[0], pad * 0.55 + oy), s, font=f, fill=(0, 0, 0, al))
    dr.text((pad - bb[0], pad * 0.55), s, font=f, fill=fill)
    return img

def paste_center(base, img, cx, cy, alpha=255):
    if alpha <= 0: return
    if alpha < 255:
        img = img.copy()
        a = img.getchannel('A').point(lambda v: int(v * alpha / 255))
        img.putalpha(a)
    base.alpha_composite(img, (int(cx - img.width / 2), int(cy - img.height / 2)))

# hook
hook = text_img(spec['hook'], 92, FONT_B)
hook_small = text_img(spec['hook'], 46, FONT, fill=(255, 255, 255), shadow=False)

# caption chunks (<=3 words, split at gaps)
chunks, cur = [], []
for i, w in enumerate(words):
    cur.append(i)
    gap = (words[i + 1]['t'] - (w['t'] + w['d'])) if i + 1 < len(words) else 9
    if len(cur) >= 3 or gap > 0.30 or w['w'].endswith(('.', ',', '?')):
        chunks.append(cur); cur = []
if cur: chunks.append(cur)

cap_cache = {}
def cap_img(idxs, hi):
    key = (tuple(idxs), hi)
    if key in cap_cache: return cap_cache[key]
    f = ImageFont.truetype(FONT, 78)
    pad = 40
    txt = [words[i]['w'] for i in idxs]
    widths = [ImageDraw.Draw(Image.new('RGBA', (4, 4))).textlength(t, font=f) for t in txt]
    total = sum(widths) + 26 * (len(txt) - 1)
    img = Image.new('RGBA', (int(total) + pad * 2, 190), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    x = pad
    for j, (t, wd) in enumerate(zip(txt, widths)):
        col = ACCENT if (hi == j) else (255, 255, 255)
        for ox, oy, al in ((2, 4, 170), (0, 2, 210)):
            dr.text((x + ox, 30 + oy), t, font=f, fill=(0, 0, 0, al))
        dr.text((x, 30), t, font=f, fill=col)
        x += wd + 26
    cap_cache[key] = img
    return img

# counter digits pre-render
cnt_cache = {}
def counter_img(val):
    k = round(val, 2)
    if k in cnt_cache: return cnt_cache[k]
    f = ImageFont.truetype(FONT_B, 92)
    fu = ImageFont.truetype(FONT_L, 34)
    s = f"{k:.2f}"
    wd = ImageDraw.Draw(Image.new('RGBA', (4, 4))).textlength(s, font=f)
    img = Image.new('RGBA', (int(wd) + 130, 150), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    dr.text((0, 20), s, font=f, fill=ACCENT)
    dr.text((wd + 12, 84), 'bar', font=fu, fill=(230, 230, 230))
    cnt_cache[k] = img
    return img

label_img = text_img('VACUUM', 30, FONT_L, fill=(190, 200, 215), shadow=False, ls=6)
end_img = text_img('HIDDEN SYSTEMS', 34, FONT_L, fill=(210, 218, 230), shadow=False, ls=8)

# ---------- animation ----------
def zoom_at(t):
    kf = spec['zoom']
    for i in range(len(kf) - 1):
        if kf[i][0] <= t <= kf[i + 1][0]:
            u = (t - kf[i][0]) / max(1e-6, kf[i + 1][0] - kf[i][0])
            return lerp(kf[i][1], kf[i + 1][1], ease(u)), lerp(kf[i][2], kf[i + 1][2], u), lerp(kf[i][3], kf[i + 1][3], u)
    return kf[-1][1], kf[-1][2], kf[-1][3]

def bg_frame(t):
    z, fx, fy = zoom_at(t)
    cw, ch = W / z, H / z
    cx, cy = fx * W, fy * H
    x0 = min(max(0, cx - cw / 2), W - cw); y0 = min(max(0, cy - ch / 2), H - ch)
    box = (x0 * SC, y0 * SC, (x0 + cw) * SC, (y0 + ch) * SC)
    return bg_big.resize((W, H), Image.BILINEAR, box=box)

def path_point(u):
    pts = spec['path']
    segs = [(math.dist(pts[i], pts[i + 1]), i) for i in range(len(pts) - 1)]
    total = sum(s for s, _ in segs)
    d = u * total
    for L, i in segs:
        if d <= L:
            r = d / L
            return (lerp(pts[i][0], pts[i + 1][0], r), lerp(pts[i][1], pts[i + 1][1], r))
        d -= L
    return pts[-1]

def vac(t):
    for a, b, va, vb in spec['number']:
        if a <= t <= b:
            return lerp(va, vb, ease(min(1, max(0, (t - a) / max(1e-6, b - a)))))
    return spec['number'][-1][3] if t > spec['number'][-1][1] else spec['number'][0][2]

def frame(t):
    img = bg_frame(t).convert('RGBA')
    # glow trail
    for k, lag in enumerate((0.0, 0.012, 0.024)):
        u = spec['glow']['t0'] <= t <= spec['glow']['t1']
        if u:
            p = (t - spec['glow']['t0']) / (spec['glow']['t1'] - spec['glow']['t0'])
        else:
            p = 0 if t < spec['glow']['t0'] else 1
        uu = max(0, p - lag)
        x, y = path_point(min(1, uu))
        g = GLOW.copy()
        if k: g = g.resize((GLOW.width // 2, GLOW.height // 2))
        on = 1.0 if (spec['glow']['t0'] - 0.4) <= t <= spec['glow']['t1'] + 0.6 else 0
        if on:
            g = g.resize((int(g.width * 1.7), int(g.height * 1.7)))
            paste_center(img, g, x * W, y * H, int(235 * on / (1 + k)))
    img = Image.alpha_composite(img, scrim_img).convert('RGB')
    img = ImageChops.multiply(img, vig_img).convert('RGBA')

    # hook
    t0, t1 = spec['hook_t']
    if t0 <= t <= t1:
        a = 1.0
        if t < t0 + 0.18: a = (t - t0) / 0.18
        if t > t1 - 0.30: a = (t1 - t) / 0.30
        sc = 1.0 + 0.05 * (1 - ease(min(1, (t - t0) / 0.28)))
        h = hook.resize((int(hook.width * sc), int(hook.height * sc)))
        paste_center(img, h, W / 2, H * 0.470, int(255 * a))

    # counter
    c0, c1 = spec['counter_t']
    if c0 <= t <= c1:
        a = min(1, (t - c0) / 0.3) * min(1, (c1 - t) / 0.3)
        paste_center(img, label_img, W * 0.365, H * 0.462, int(230 * a))
        paste_center(img, counter_img(vac(t)), W * 0.365, H * 0.492, int(255 * a))
        # bar
        frac = min(1, vac(t) / 0.45)
        bx, by, bw = W * 0.255, H * 0.518, W * 0.225
        dr = ImageDraw.Draw(img)
        dr.rounded_rectangle([bx, by, bx + bw, by + 8], 4, fill=(255, 255, 255, int(50 * a)))
        dr.rounded_rectangle([bx, by, bx + bw * frac, by + 8], 4, fill=ACCENT + (int(255 * a),))

    # captions
    for ci, idxs in enumerate(chunks):
        t_a = words[idxs[0]]['t']
        t_b = words[idxs[-1]]['t'] + words[idxs[-1]]['d'] + 0.22
        if ci + 1 < len(chunks):
            t_b = min(t_b, words[chunks[ci + 1][0]]['t'] - 0.04)
        if t_a - 0.06 <= t <= t_b:
            hi = None
            for j, i in enumerate(idxs):
                if words[i]['t'] <= t < words[i]['t'] + max(0.16, words[i]['d'] * 1.05):
                    hi = j
            a = 255
            if t < t_a + 0.05: a = int(255 * (t - t_a + 0.06) / 0.11)
            c = cap_img(idxs, hi)
            paste_center(img, c, W / 2, H * 0.775, a)

    rt = spec.get('ripple')
    if rt and rt[0] <= t <= rt[1] + 0.8:
        u = max(0.0, min(1.0, (t - rt[0]) / (rt[1] - rt[0])))
        for j in range(2):
            uu = max(0.0, min(1.0, u - j * 0.22))
            if uu <= 0 or uu >= 1:
                continue
            rr = 30 + 190 * ease(uu)
            a = int(200 * (1 - uu) ** 1.5)
            dr = ImageDraw.Draw(img)
            dr.ellipse([rt[2] * W - rr, rt[3] * H - rr, rt[2] * W + rr, rt[3] * H + rr],
                       outline=ACCENT + (a,), width=max(2, int(9 * (1 - uu))))

    if t > DUR - 1.6:
        paste_center(img, end_img, W / 2, H * 0.862, int(200 * min(1, (t - (DUR - 1.6)) / 0.5)))
    return img.convert('RGB')

def main():
    out = spec['out']
    cmd = [FF, '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-i', 'demo/vo.mp3', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=open('/tmp/ff.log','w'))
    t0 = time.time()
    for i in range(N):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait()
    dt = time.time() - t0
    print(f"frames={N} wall={dt:.1f}s  {dt / N * 1000:.0f} ms/frame  -> {out}")
    # stills
    os.makedirs('demo/stills', exist_ok=True)
    for t in (0.15, 0.9, 2.4, 4.0, 7.6, 9.0, 11.6, 12.6, 14.6, 16.4, 18.4):
        frame(t).resize((W // 2, H // 2)).save(f'demo/stills/f_{t:05.2f}.jpg', quality=88)

if __name__ == '__main__':
    main()
