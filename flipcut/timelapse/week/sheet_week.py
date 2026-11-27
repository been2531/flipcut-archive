#!/usr/bin/env python3
"""Six-cut review sheet (+ transition row + 2 s strip), decoded from the delivered mp4.

    python3 sheet_week.py g1

Writes /workspace/downloads/fx_week_g1_sheet.png and ..._strip.png. The frames
are read from the file that ships, not from the renderer's memory.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import av
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from episodes import EPISODES  # noqa: E402

FPS = 30
FONTS = Path("/workspace/flipcut-archive/ggt_template/assets/fonts")
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"


def grab(path, times):
    want = {int(round(t * FPS)): t for t in times}
    out = {}
    c = av.open(str(path))
    try:
        for i, frame in enumerate(c.decode(video=0)):
            if i in want:
                out[want[i]] = frame.to_image().convert("RGB")
                if len(out) == len(want):
                    break
    finally:
        c.close()
    return out


def sheet(key):
    run = json.loads((HERE / "run" / f"{key}.json").read_text())
    ep = EPISODES[key]
    video = Path("/workspace/downloads") / f"{ep['file']}.mp4"
    times, notes = [], []
    for i, a in enumerate(run["acts"]):
        t = round((a["t0"] + a["t1"]) / 2 - 0.2, 2)
        times.append(t)
        notes.append(f"CUT {i + 1} · {a['year']}" + (f" {a['sub']}" if a.get("sub") else "")
                     + f" · {a['kicker']}")
    for tr in run["trans"]:
        times.append(round((tr["t0"] + tr["t1"]) / 2, 2))
        notes.append(f"TRANS · {tr['a_year']}→{tr['b_year']} · {tr['kind']}")
    got = grab(video, times)

    tw, th, gap, pad, cap_h = 300, 533, 12, 16, 40
    cols = 6
    rows = (len(times) + cols - 1) // cols
    head = 168
    w = pad * 2 + cols * tw + (cols - 1) * gap
    h = head + rows * (th + cap_h) + pad
    img = Image.new("RGB", (w, h), (17, 15, 13))
    d = ImageDraw.Draw(img)
    f_t = ImageFont.truetype(KR, 40)
    f_s = ImageFont.truetype(KR, 20)
    f_n = ImageFont.truetype(KR, 17)
    f_tag = ImageFont.truetype(str(FONTS / "Montserrat-SemiBold.ttf"), 15)
    cam = ep["cam"]
    d.text((pad, 28), f"FlipCut — {ep['title']} · {run['total']:.1f}s · 고정 카메라 6컷", font=f_t,
           fill=(247, 242, 231))
    d.text((pad, 82), f"메르카토르 {cam['lon0']}–{cam['lon1']}°E / {cam['lat_top']}–{cam['lat_bot']}°N · "
                      f"판 1080×{cam['map_h']} · 카메라 1대 고정 · 컷당 지명 3개 · 1080×1920 30fps · "
                      f"{int(round(run['total'] * 30))}프레임", font=f_s, fill=(168, 156, 138))
    d.text((pad, 112), "내레이션 Supertonic M1 · −14.5 LUFS · 자막 y 고정 · "
                       "BORDERS: CShapes 2.0 · HISTORICAL-BASEMAPS · NATURAL EARTH 10M",
           font=f_s, fill=(124, 114, 99))
    for i, (t, note) in enumerate(zip(times, notes)):
        cx = pad + (i % cols) * (tw + gap)
        cy = head + (i // cols) * (th + cap_h)
        im = got.get(t)
        if im is not None:
            img.paste(im.resize((tw, th), Image.LANCZOS), (cx, cy))
        d.text((cx, cy + th + 6), f"t={t:05.2f}s", font=f_tag, fill=(198, 158, 96))
        d.text((cx, cy + th + 22), note[:34], font=f_n, fill=(176, 164, 146))
    out = Path("/workspace/downloads") / f"fx_week_{key}_sheet.png"
    img.save(out, optimize=True)
    print(out, img.size, round(out.stat().st_size / 1e6, 2), "MB")
    return out


def strip(key, step=2.0):
    run = json.loads((HERE / "run" / f"{key}.json").read_text())
    ep = EPISODES[key]
    video = Path("/workspace/downloads") / f"{ep['file']}.mp4"
    n = int(run["total"] / step) + 1
    times = [round(i * step, 2) for i in range(n)]
    got = grab(video, times)
    tw, th, gap, pad = 168, 299, 5, 10
    head = 80
    w = pad * 2 + n * tw + (n - 1) * gap
    h = head + th + 26 + pad
    img = Image.new("RGB", (w, h), (17, 15, 13))
    d = ImageDraw.Draw(img)
    f_t = ImageFont.truetype(KR, 26)
    f_tag = ImageFont.truetype(str(FONTS / "Montserrat-SemiBold.ttf"), 12)
    d.text((pad, 22), f"{ep['title']} — 2초 간격 스트립 (0 → {run['total']:.0f}s)", font=f_t,
           fill=(247, 242, 231))
    for i, t in enumerate(times):
        cx, cy = pad + i * (tw + gap), head
        im = got.get(t)
        if im is not None:
            img.paste(im.resize((tw, th), Image.LANCZOS), (cx, cy))
        d.text((cx + 2, cy + th + 5), f"{t:04.0f}", font=f_tag, fill=(198, 158, 96))
    out = Path("/workspace/downloads") / f"fx_week_{key}_strip.png"
    img.save(out, optimize=True)
    print(out, img.size, round(out.stat().st_size / 1e6, 2), "MB")
    return out


if __name__ == "__main__":
    for k in sys.argv[1:] or ["g1"]:
        sheet(k)
        strip(k)
