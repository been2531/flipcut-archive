#!/usr/bin/env python3
"""brandmap_jp (this cut) next to the @맵리지Mapledge reference frame.

    python3 brandmap/vs_ref.py /workspace/downloads/viral_formats_mapledge.png \
        /workspace/downloads/brandmap_jp.mp4 /workspace/downloads/brandmap_jp_vs_ref.png

Left: the reference Short as captured (cropped to its 9:16 frame). Right: three
frames decoded from the delivered Japan mp4 — hook, a mid beat, the outro — at
the same aspect. The footer states what is deliberately the same and what
differs, so the picture can be judged without a second document.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules.core import font as _font   # noqa: E402
from PIL import ImageFont
KR = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf'


def kr(sz):
    return ImageFont.truetype(KR, sz)


def grab(mp4, t, out):
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', f'{t:.3f}',
                    '-i', str(mp4), '-frames:v', '1', '-q:v', '2', str(out)], check=True)
    return Image.open(out)


def main(argv):
    ref_png, mp4, out = Path(argv[0]), Path(argv[1]), Path(argv[2])
    tmp = Path('/workspace/tmp')
    # the captured screenshot: the Shorts player sits at x 645..1036, y 63..757
    ref = Image.open(ref_png).crop((646, 63, 1036, 757))

    shots = []
    for t, lab in ((1.30, 'hook'), (12.30, 'Honda beat'), (26.40, 'outro')):
        shots.append((grab(mp4, t, tmp / f'vsref_{t:.2f}.jpg'), f'cut {t:.2f}s · {lab}'))

    H = 780
    ref_im = ref.resize((int(H * ref.width / ref.height), H), Image.LANCZOS)
    shot_w = int(H * 9 / 16)
    pad, head, foot = 18, 110, 210
    W = pad * 2 + ref_im.width + 24 + 3 * shot_w + 12 * 2
    im = Image.new('RGB', (W, head + H + foot), (11, 13, 17))
    d = ImageDraw.Draw(im)
    d.text((pad, 22), 'BrandMap 일본 — 납품본 vs @맵리지Mapledge 레퍼런스 프레임',
           fill=(255, 255, 255), font=kr(34))
    d.text((pad, 68), '같은 포맷: 위성 지도 · 행정구역 하나씩 채움 · 실제 본사 위치에 실제 로고',
           fill=(160, 170, 185), font=kr(20))
    x = pad
    im.paste(ref_im, (x, head))
    d.text((x + 6, head + 8), 'REFERENCE  @맵리지Mapledge', fill=(255, 80, 80), font=kr(22))
    x += ref_im.width + 24
    for shot, lab in shots:
        im.paste(shot.resize((shot_w, H), Image.LANCZOS), (x, head))
        d.text((x + 6, head + 8), 'OURS  ' + lab, fill=(90, 220, 120), font=_font(20))
        x += shot_w + 12
    y = head + H + 14
    d.text((pad, y), '같음', fill=(90, 220, 120), font=kr(22))
    d.text((pad + 100, y), '위성 일본 · 누적되는 노란 채움 · 실제 로고가 제 행정구역 폴리곤 안에 지리 좌표로 박힘',
           fill=(225, 228, 235), font=kr(21))
    y += 30
    d.text((pad + 100, y), '로고는 지도와 같은 스케일 — 줌아웃하면 지도와 같은 비율로 작아지고, 이동 중에도 사라지지 않는다',
           fill=(225, 228, 235), font=kr(21))
    y += 34
    d.text((pad, y), '다름', fill=(234, 179, 8), font=kr(22))
    d.text((pad + 100, y), '레퍼런스는 와이드 한 컷에 로고를 쌓고, 이 컷은 도도부현마다 카메라가 들어갔다가 아웃트로에서 한 번에 빠진다',
           fill=(225, 228, 235), font=kr(21))
    y += 30
    d.text((pad + 100, y), '레퍼런스는 브랜드마다 하단 자막을 유지하지만, 이 컷은 뺐다 — 로고와 음성이 이미 브랜드·현을 말한다',
           fill=(225, 228, 235), font=kr(21))
    y += 30
    d.text((pad + 100, y), '레퍼런스 채움은 단색 연두-노랑, 이 컷은 해안선에 클립된 #EAB308 · alpha 0.94',
           fill=(225, 228, 235), font=kr(21))
    im.save(out, quality=92)
    print('vs_ref', out)
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
