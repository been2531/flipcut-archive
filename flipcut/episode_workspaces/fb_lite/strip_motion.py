"""0.25 s strip of the singularity only (10.45-14.95): 18 frames."""
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FF = "/workspace/flipcut-archive/ggt_template/v2core/bin/ffmpeg"
SRC = "/workspace/downloads/flipcut_lite_15s_test.mp4"
TMP = Path("/workspace/work/fb_lite/strip_motion"); TMP.mkdir(exist_ok=True)
DEST = Path("/workspace/downloads/flipcut_lite_15s_motion_strip.png")
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"
MB = "/workspace/flipcut-archive/ggt_template/assets/fonts/Montserrat-Bold.ttf"
TW, TH, PAD, GAP, BAR = 324, 576, 20, 10, 34
ts = [10.45 + 0.25 * i for i in range(18)]
for i, t in enumerate(ts):
    subprocess.run([FF, "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", SRC,
                    "-frames:v", "1", str(TMP / f"m{i:02d}.png")], check=True)
cols, rows = 6, 3
W = PAD * 2 + cols * TW + (cols - 1) * GAP
H = PAD * 2 + 74 + rows * (TH + BAR) + (rows - 1) * GAP
sheet = Image.new("RGB", (W, H), (12, 15, 19))
d = ImageDraw.Draw(sheet)
f_t = ImageFont.truetype(KR, 30); f_s = ImageFont.truetype(KR, 20); f_l = ImageFont.truetype(MB, 19)
d.text((PAD, 18), "특이점 컷 · 국경선 떼어내 일자 비교 · 0.25초 간격 18프레임", font=f_t, fill=(255, 255, 255))
d.text((PAD, 54), "10.45–14.95s · 왼쪽 끝 고정 후 당겨 펴기 · 730 km(BRAZIL) 위에 623 km(SPAIN) · 차이 107 km 골드", font=f_s, fill=(150, 158, 168))
NOTE = {0: "730 지도 위", 1: "들어올림", 2: "이동", 3: "이동", 4: "당김", 5: "당김", 6: "당김",
        7: "623 등장", 8: "당김", 9: "당김", 10: "완료", 11: "107km", 12: "107km", 13: "107km",
        14: "홀드", 15: "홀드", 16: "홀드", 17: "홀드"}
for i, t in enumerate(ts):
    col, row = i % cols, i // cols
    x = PAD + col * (TW + GAP); y = PAD + 74 + row * (TH + BAR + GAP)
    d.rectangle([x, y, x + TW, y + BAR - 4], fill=(20, 24, 30))
    d.text((x + 8, y + 6), f"{t:05.2f}s", font=f_l, fill=(226, 189, 120))
    d.text((x + 96, y + 6), NOTE.get(i, ""), font=f_s, fill=(200, 208, 218))
    im = Image.open(TMP / f"m{i:02d}.png").convert("RGB").resize((TW, TH), Image.LANCZOS)
    sheet.paste(im, (x, y + BAR))
sheet.save(DEST, optimize=True)
print(DEST, sheet.size, round(DEST.stat().st_size / 1e6, 2), "MB")
