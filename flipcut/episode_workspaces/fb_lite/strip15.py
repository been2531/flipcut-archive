"""1-second strip of the finished mp4: 15 frames, 5 x 3, each 1 s apart."""
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FF = "/workspace/flipcut-archive/ggt_template/v2core/bin/ffmpeg"
SRC = "/workspace/downloads/flipcut_lite_15s_test.mp4"
TMP = Path("/workspace/work/fb_lite/strip15"); TMP.mkdir(exist_ok=True)
DEST = Path("/workspace/downloads/flipcut_lite_15s_strip.png")
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"
TW, TH = 432, 768
PAD, GAP, BAR = 26, 16, 46
CUTS = [(0.0, 1.90, "1 유럽 고정"), (1.90, 4.95, "2 피레네 623"), (4.95, 7.30, "3 대서양 항로"),
        (7.30, 10.45, "4 기아나 730"), (10.45, 15.0, "5 국경선 펴기")]
for i in range(15):
    t = i + 0.5
    subprocess.run([FF, "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", SRC,
                    "-frames:v", "1", str(TMP / f"s{i:02d}.png")], check=True)
cols, rows = 5, 3
W = PAD * 2 + cols * TW + (cols - 1) * GAP
H = PAD * 2 + rows * (TH + BAR) + (rows - 1) * GAP + 90
sheet = Image.new("RGB", (W, H), (12, 15, 19))
d = ImageDraw.Draw(sheet)
f_t = ImageFont.truetype(KR, 40); f_s = ImageFont.truetype(KR, 22); f_l = ImageFont.truetype("/workspace/flipcut-archive/ggt_template/assets/fonts/Montserrat-Bold.ttf", 22)
d.text((PAD, 22), "FlipCut Lite · 15초 모션 테스트 · 특이점(국경선 떼어내 일자 비교)", font=f_t, fill=(255, 255, 255))
d.text((PAD, 68), "1초 간격 15컷 · 1080×1920 · 30fps · 카메라 고정(구간 컷 전환만) · 지명 최대 2개 · 자막 y 고정", font=f_s, fill=(150, 158, 168))
for i in range(15):
    t = i + 0.5
    col, row = i % cols, i // cols
    x = PAD + col * (TW + GAP); y = 90 + PAD + row * (TH + BAR + GAP)
    cut = next(c for c in CUTS if c[0] <= t < c[1])
    d.rectangle([x, y, x + TW, y + BAR - 6], fill=(20, 24, 30))
    d.text((x + 10, y + 8), f"{t:04.1f}s", font=f_l, fill=(226, 189, 120))
    d.text((x + 96, y + 8), cut[2], font=f_s, fill=(200, 208, 218))
    im = Image.open(TMP / f"s{i:02d}.png").convert("RGB").resize((TW, TH), Image.LANCZOS)
    sheet.paste(im, (x, y + BAR))
sheet.save(DEST, optimize=True)
print(DEST, sheet.size, round(DEST.stat().st_size / 1e6, 2), "MB")
