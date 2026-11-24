#!/usr/bin/env python3
"""Fetch YouTube storyboard sprites (the hover-preview frames YouTube itself serves)
and tile them into labeled contact grids for fast scanning of real video frames."""
import io, os, re, sys, json, urllib.request
from PIL import Image, ImageDraw, ImageFont

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"}

def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=60).read()

def parse_spec(spec):
    parts = spec.split("|")
    tmpl = parts[0]
    levels = []
    for p in parts[1:]:
        f = p.split("#")
        levels.append(dict(w=int(f[0]), h=int(f[1]), count=int(f[2]), cols=int(f[3]),
                           rows=int(f[4]), interval=int(f[5]) if f[5] else 0,
                           name=f[6], sig=f[7] if len(f) > 7 else ""))
    return tmpl, levels

def get_frames(spec, level_idx=None):
    tmpl, levels = parse_spec(spec)
    # pick highest-quality level whose tiles are at least 160px wide
    cands = [i for i, l in enumerate(levels) if l["w"] >= 160]
    li = level_idx if level_idx is not None else (cands[-1] if cands else len(levels) - 1)
    lv = levels[li]
    n_sheets = (lv["count"] + lv["cols"] * lv["rows"] - 1) // (lv["cols"] * lv["rows"])
    frames = []
    for n in range(n_sheets):
        nstr = lv["name"].replace("$M", str(n))
        url = tmpl.replace("$L", str(li)).replace("$N", nstr)
        url = f"{url}&sigh={lv['sig']}"
        img = Image.open(io.BytesIO(fetch(url))).convert("RGB")
        tw, th = lv["w"], lv["h"]
        for r in range(lv["rows"]):
            for c in range(lv["cols"]):
                if len(frames) >= lv["count"]:
                    break
                tile = img.crop((c * tw, r * th, (c + 1) * tw, (r + 1) * th))
                # index 0 is the "default" poster frame (often 0s), offset others
                idx = len(frames)
                t = 0 if idx == 0 else (idx) * lv["interval"] / 1000.0
                frames.append((t, tile))
    return frames, lv

def grid(frames, out, cols=7, scale=1.0, label=True):
    if not frames:
        return
    tw, th = frames[0][1].size
    tw, th = int(tw * scale), int(th * scale)
    rows = (len(frames) + cols - 1) // cols
    pad = 2
    lab = 16
    W = cols * (tw + pad) + pad
    H = rows * (th + lab + pad) + pad
    sheet = Image.new("RGB", (W, H), (24, 24, 24))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 12)
    except Exception:
        font = ImageFont.load_default()
    for i, (t, im) in enumerate(frames):
        r, c = divmod(i, cols)
        x = pad + c * (tw + pad)
        y = pad + r * (th + lab + pad)
        sheet.paste(im.resize((tw, th)), (x, y + lab))
        if label:
            mm, ss = divmod(int(t), 60)
            d.text((x + 2, y + 1), f"{mm}:{ss:02d}", fill=(255, 220, 90), font=font)
    sheet.save(out, quality=92)
    print(out, sheet.size, len(frames))

if __name__ == "__main__":
    spec = sys.argv[1]
    out_prefix = sys.argv[2]
    step = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    frames, lv = get_frames(spec)
    sel = frames[::step]
    print("level", lv, "total", len(frames), "selected", len(sel))
    per = 49
    for k in range(0, len(sel), per):
        grid(sel[k:k + per], f"{out_prefix}_{k // per}.jpg")
