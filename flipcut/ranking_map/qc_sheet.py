"""검수 시트 — 완성 MP4에서 0.5초 간격 프레임을 뽑아 격자로 붙인다.

    python3 -m flipcut.ranking_map.qc_sheet <mp4> <out.jpg> [--step 0.5] [--cols 7] [--split 2]

겹침·잘림·국기 매핑·자막 위치를 눈으로 보는 용도. 두 장으로 나눠 한 장이
세로로 너무 길어지지 않게 한다(폰에서도 확인 가능).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FONT = "/workspace/flipcut-archive/ggt_template/assets/fonts/Inter.ttf"


def grab(mp4, t, out):
    subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", mp4, "-frames:v", "1",
                    "-y", out], check=True)


def scale(im, tw):
    return im.resize((tw, int(im.height * tw / im.width)), Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mp4")
    ap.add_argument("out")
    ap.add_argument("--step", type=float, default=0.5)
    ap.add_argument("--cols", type=int, default=7)
    ap.add_argument("--tw", type=int, default=200)
    ap.add_argument("--split", type=int, default=2)
    a = ap.parse_args()
    import json as _json
    raw = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", a.mp4], capture_output=True, text=True).stdout
    try:
        j = _json.loads(raw)
        dur = float(j["format"]["duration"])
    except Exception:
        dur = float(raw.strip().splitlines()[-1])
    ts = []
    t = 0.0
    while t < dur - 1e-6:
        ts.append(round(t, 3))
        t += a.step
    thumb_w = a.tw
    thumb_h = int(H * thumb_w / W)
    per = (len(ts) + a.split - 1) // a.split
    tmp = tempfile.mkdtemp()
    for s in range(a.split):
        chunk = ts[s * per:(s + 1) * per]
        if not chunk:
            continue
        rows = (len(chunk) + a.cols - 1) // a.cols
        pad, cap = 6, 24
        sheet = Image.new("RGB", (a.cols * (thumb_w + pad) + pad,
                                  rows * (thumb_h + cap + pad) + pad), (18, 18, 20))
        d = ImageDraw.Draw(sheet)
        try:
            f = ImageFont.truetype(FONT, 15)
        except Exception:
            f = ImageFont.load_default()
        for k, t in enumerate(chunk):
            p = os.path.join(tmp, f"f{k}.png")
            grab(a.mp4, t, p)
            im = scale(Image.open(p).convert("RGB"), thumb_w)
            cx = pad + (k % a.cols) * (thumb_w + pad)
            cy = pad + (k // a.cols) * (thumb_h + cap + pad)
            sheet.paste(im, (cx, cy))
            d.text((cx + 2, cy + thumb_h + 3), f"{t:05.2f}s", font=f, fill=(210, 210, 210))
        name = a.out if a.split == 1 else a.out.replace(".jpg", f"_{s + 1}.jpg")
        sheet.save(name, quality=92)
        print("wrote", name, sheet.size)


if __name__ == "__main__":
    main()
