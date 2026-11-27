"""Review sheets cut from the encoded MP4 (not from the renderer).

    python3 sheets_full.py flow     # downloads/uk_v2_83s_flow_sheet.png  (42 tiles, 2 s apart)
    python3 sheets_full.py ref      # downloads/uk_v2_vs_ref_sheet.png    (REF | OURS pairs)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import av
import render_v2

ROOT = Path(__file__).resolve().parent
MP4 = Path("/workspace/downloads/uk_v2_83s_full.mp4")
FONT = "/workspace/research/fonts/Montserrat-SemiBold.ttf"
FONT_R = "/workspace/research/fonts/Montserrat-Regular.ttf"


def grab(times):
    """Decode the mp4 once and return {t: PIL frame} for the requested times."""
    want = sorted(times)
    out, i = {}, 0
    with av.open(str(MP4)) as c:
        st = c.streams.video[0]
        st.thread_type = "AUTO"
        for fr in c.decode(st):
            t = float(fr.pts * st.time_base)
            while i < len(want) and t >= want[i] - 0.005:
                out[want[i]] = fr.to_image().convert("RGB")
                i += 1
            if i >= len(want):
                break
    return out


def flow():
    times = [2.0 * k for k in range(42)]          # 0..82 s
    frames = grab(times)
    cols, tw = 6, 290
    th = int(tw * 16 / 9)
    rows = (len(times) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (tw + 8) + 8, rows * (th + 26) + 8), (14, 16, 20))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(FONT, 15)
    for k, t in enumerate(times):
        cx, cy = 8 + (k % cols) * (tw + 8), 8 + (k // cols) * (th + 26)
        im = frames.get(t)
        if im is not None:
            sheet.paste(im.resize((tw, th)), (cx, cy + 18))
        d.text((cx + 2, cy), f"{t:05.1f}s", font=f, fill=(255, 210, 120))
    out = Path("/workspace/downloads/uk_v2_83s_flow_sheet.png")
    sheet.save(out)
    print("saved", out, sheet.size)


def ssim(a, b):
    a = np.asarray(a.convert("L").resize((180, 320)), float)
    b = np.asarray(b.convert("L").resize((180, 320)), float)
    mu1, mu2 = a.mean(), b.mean()
    v1, v2 = a.var(), b.var()
    cov = ((a - mu1) * (b - mu2)).mean()
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    return ((2 * mu1 * mu2 + c1) * (2 * cov + c2)) / ((mu1 ** 2 + mu2 ** 2 + c1) * (v1 + v2 + c2))


def refsheet():
    story, tl = render_v2.load()
    refs = sorted((ROOT / "ref_stills").glob("t*.jpg"))
    times = [float(p.stem[1:]) for p in refs]
    ours_t = [round(render_v2.map_ref_time(story, tl, t), 3) for t in times]
    frames = grab(ours_t)
    PW, PH, per = 300, 533, 4
    rows = []
    for tr, ot, p in zip(times, ours_t, refs):
        ours = frames.get(ot)
        if ours is None:
            continue
        ref = Image.open(p).convert("RGB")
        rows.append((tr, ot, ref, ours, ssim(ref, ours)))
    sheets = []
    for k in range(0, len(rows), per):
        grp = rows[k:k + per]
        sh = Image.new("RGB", (PW * 2 * len(grp) + 10 * len(grp), PH + 46), (14, 16, 20))
        d = ImageDraw.Draw(sh)
        f = ImageFont.truetype(FONT, 16)
        fr_ = ImageFont.truetype(FONT_R, 14)
        for i, (tr, ot, ref, ours, s) in enumerate(grp):
            cx = i * (PW * 2 + 10)
            sh.paste(ref.resize((PW, PH)), (cx + 3, 42))
            sh.paste(ours.resize((PW, PH)), (cx + PW + 7, 42))
            d.text((cx + 4, 4), f"REF {tr:05.2f}", font=f, fill=(255, 90, 90))
            d.text((cx + PW + 8, 4), f"OURS {ot:05.2f}", font=f, fill=(120, 220, 150))
            d.text((cx + 4, 24), f"ssim {s:.3f}", font=fr_, fill=(200, 200, 205))
        sheets.append(sh)
    H_ = sum(s.height for s in sheets) + 8 * (len(sheets) - 1)
    Wd = max(s.width for s in sheets)
    big = Image.new("RGB", (Wd, H_), (14, 16, 20))
    y = 0
    for s in sheets:
        big.paste(s, (0, y))
        y += s.height + 8
    out = Path("/workspace/downloads/uk_v2_vs_ref_sheet.png")
    big.save(out)
    print("saved", out, big.size, len(rows), "pairs")


if __name__ == "__main__":
    flow() if sys.argv[1] == "flow" else refsheet()
