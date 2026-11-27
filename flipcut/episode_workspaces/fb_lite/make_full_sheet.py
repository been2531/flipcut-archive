#!/usr/bin/env python3
"""Contact sheet and full strip for the 63.6 s FlipCut Lite episode.

Both are read from the delivered MP4, not from the stills, so what the sheet
shows is what the file holds.
"""
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FF = "/workspace/flipcut-archive/ggt_template/v2core/bin/ffmpeg"
SRC = Path("/workspace/downloads/flipcut_lite_france_brazil_full.mp4")
EP = Path("/workspace/flipcut-archive/ggt_template/episodes/v2/france_brazil_border_lite")
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"
ENB = "/workspace/flipcut-archive/ggt_template/assets/fonts/Montserrat-Bold.ttf"
ENS = "/workspace/flipcut-archive/ggt_template/assets/fonts/Montserrat-SemiBold.ttf"
TMP = Path("/workspace/work/fb_lite/sheet_tmp")
TMP.mkdir(parents=True, exist_ok=True)


def grab(t, name):
    dst = TMP / f"{name}.png"
    subprocess.run([FF, "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(SRC),
                    "-frames:v", "1", str(dst)], check=True)
    return Image.open(dst).convert("RGB")


tl = json.loads((EP / "out" / "master_timeline.json").read_text())
story = json.loads((EP / "story_v2.json").read_text())
caps = [b["clauses"][0]["cap"] for b in story["beats"]]

# ---------------------------------------------------------------- sheet
TW, TH, BAR, GUT, PAD = 540, 960, 86, 18, 34
cols = 2
rows = (len(tl["beats"]) + cols - 1) // cols
W = PAD * 2 + cols * TW + (cols - 1) * GUT
H = 168 + rows * (BAR + TH) + (rows - 1) * GUT + PAD
sheet = Image.new("RGB", (W, H), (13, 16, 20))
d = ImageDraw.Draw(sheet)
f_t = ImageFont.truetype(KR, 44)
f_s = ImageFont.truetype(KR, 24)
f_n = ImageFont.truetype(ENB, 30)
f_c = ImageFont.truetype(ENS, 21)
d.text((PAD, 34), "FlipCut Lite — 프랑스-브라질 730 km", font=f_t, fill=(255, 255, 255))
d.text((PAD, 96), "10컷 / 63.6초 / 1080x1920 / 30fps / 컷당 카메라 고정(프레임 간 판 델타 0px) / "
                  "지명 컷당 최대 2 / 자막 y 0.70H 고정 / 특이점: 9컷(50.70–58.10s)",
       font=f_s, fill=(150, 158, 168))
for i, (b, tb) in enumerate(zip(story["beats"], tl["beats"])):
    t = tb["t0"] + (tb["t1"] - tb["t0"]) * 0.72
    if b["id"] == "c9_cutout":
        t = tb["t0"] + 5.0
    col, row = i % cols, i // cols
    x = PAD + col * (TW + GUT)
    y = 168 + row * (BAR + TH + GUT)
    d.rectangle([x, y, x + TW, y + BAR - 8], fill=(20, 24, 30))
    d.text((x + 14, y + 8), f"{i + 1:02d}", font=f_n, fill=(226, 189, 120))
    d.text((x + 66, y + 10), b["id"], font=f_n, fill=(250, 246, 238))
    d.text((x + 66, y + 46), f"{t:5.2f}s   {caps[i]}", font=f_c, fill=(150, 160, 172))
    im = grab(t, f"sheet_{i:02d}").resize((TW, TH), Image.LANCZOS)
    sheet.paste(im, (x, y + BAR))
out = Path("/workspace/downloads/flipcut_lite_fb_full_sheet.png")
sheet.save(out, optimize=True)
print(out, sheet.size, round(out.stat().st_size / 1e6, 2), "MB")

# ---------------------------------------------------------------- strip
ts = [round(1.25 + 2.5 * i, 2) for i in range(25)]
board0 = [tb for b, tb in zip(story["beats"], tl["beats"]) if b["id"] == "c9_cutout"][0]["t0"]
ms = [round(board0 + 0.2 * i, 2) for i in range(20)]
SW, SH, SAR, SG, SP = 200, 356, 26, 8, 26
cols = 6
rows_a = (len(ts) + cols - 1) // cols
rows_b = (len(ms) + cols - 1) // cols
W = SP * 2 + cols * SW + (cols - 1) * SG
H = (150 + rows_a * (SH + SAR) + (rows_a - 1) * SG + 70
     + rows_b * (SH + SAR) + (rows_b - 1) * SG + SP)
strip = Image.new("RGB", (W, H), (13, 16, 20))
d = ImageDraw.Draw(strip)
f_t = ImageFont.truetype(KR, 34)
f_s = ImageFont.truetype(KR, 20)
f_l = ImageFont.truetype(ENB, 17)
d.text((SP, 30), "전수 스트립 — 2.5초 간격 25프레임", font=f_t, fill=(255, 255, 255))
d.text((SP, 74), "63.6초 전 구간(1.25–61.25s) · 컷 경계와 자막 y를 한 번에 본다", font=f_s, fill=(150, 158, 168))
for i, t in enumerate(ts):
    col, row = i % cols, i // cols
    x = SP + col * (SW + SG)
    y = 132 + row * (SH + SAR + SG)
    d.rectangle([x, y, x + SW, y + SAR - 4], fill=(20, 24, 30))
    d.text((x + 6, y + 4), f"{t:05.2f}s", font=f_l, fill=(226, 189, 120))
    im = grab(t, f"strip_{i:02d}").resize((SW, SH), Image.LANCZOS)
    strip.paste(im, (x, y + SAR))
yb = 132 + rows_a * (SH + SAR + SG) + 44
d.text((SP, yb), "특이점 모션 — 9컷(50.70s~) 0.2초 간격 20프레임", font=f_t, fill=(255, 255, 255))
d.text((SP, yb + 44), "국경선 떼어내기 → 보드로 비행 → 왼쪽 고정 당겨 펴기 → 623 도착 → 107 km 골드", font=f_s, fill=(150, 158, 168))
for i, t in enumerate(ms):
    col, row = i % cols, i // cols
    x = SP + col * (SW + SG)
    y = yb + 96 + row * (SH + SAR + SG)
    d.rectangle([x, y, x + SW, y + SAR - 4], fill=(20, 24, 30))
    d.text((x + 6, y + 4), f"+{t - board0:04.2f}s", font=f_l, fill=(226, 189, 120))
    im = grab(t, f"motion_{i:02d}").resize((SW, SH), Image.LANCZOS)
    strip.paste(im, (x, y + SAR))
out = Path("/workspace/downloads/flipcut_lite_fb_full_strip.png")
strip.save(out, optimize=True)
print(out, strip.size, round(out.stat().st_size / 1e6, 2), "MB")
