"""국가별 프롭 스티커 — 저작권 안전 심볼(직접 그린 벡터 도형).

레퍼런스(@histriphy)는 영토 위에 밈 오브제(중절모·조각상·독수리 문장)를 얹는데,
그건 실사·3D 에셋이라 그대로 가져올 수 없다. 같은 자리에 **같은 의미의 상징**을
우리가 직접 그린 플랫 아이콘 + 흰 스티커 테두리로 얹는다(라이선스 100% 자체).

각 함수는 512×512 RGBA(uint8) numpy를 돌려준다. 렌더 시점에 scale만 바꿔 합성한다.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 512


def _canvas():
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def _sticker(im, outline=14):
    """알파를 부풀려 흰 테두리를 두른다(다이컷 스티커)."""
    a = im.split()[3]
    grown = a.filter(ImageFilter.MaxFilter(outline * 2 + 1))
    white = Image.new("RGBA", im.size, (255, 255, 255, 255))
    white.putalpha(grown)
    out = Image.alpha_composite(white, im)
    return np.asarray(out)


def _star(d, cx, cy, r, rot=-90, fill=(255, 255, 255, 255)):
    import math
    pts = []
    for i in range(10):
        ang = math.radians(rot + i * 36)
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=fill)


# ------------------------------------------------------------------ UK
def uk():
    im, d = _canvas()
    d.ellipse([70, 372, 442, 452], fill=(28, 28, 32, 255))          # 챙
    d.rounded_rectangle([150, 120, 362, 400], 26, fill=(36, 36, 42, 255))  # 통
    d.rectangle([150, 330, 362, 380], fill=(198, 36, 42, 255))      # 리본
    d.rounded_rectangle([168, 140, 344, 150], 5, fill=(92, 92, 104, 255))  # 하이라이트
    return _sticker(im)


# ------------------------------------------------------------------ DE
def de():
    im, d = _canvas()
    d.rounded_rectangle([150, 170, 380, 430], 24, fill=(228, 168, 58, 255))   # 맥주
    d.rounded_rectangle([168, 196, 362, 410], 18, fill=(244, 194, 92, 255))
    for cx in (200, 250, 300, 345):                                           # 거품
        d.ellipse([cx - 42, 120, cx + 42, 196], fill=(255, 255, 255, 255))
    d.ellipse([130, 118, 390, 176], fill=(255, 255, 255, 255))
    d.arc([356, 210, 470, 380], start=-85, end=85, fill=(228, 168, 58, 255), width=26)  # 손잡이
    d.rounded_rectangle([150, 400, 380, 436], 12, fill=(196, 136, 40, 255))
    return _sticker(im)


# ------------------------------------------------------------------ BR
def br():
    im, d = _canvas()
    d.ellipse([86, 86, 426, 426], fill=(252, 252, 252, 255), outline=(24, 24, 28, 255), width=10)
    # 가운데 오각형 + 주변 5개
    import math
    def pent(cx, cy, r, rot=-90):
        pts = [(cx + r * math.cos(math.radians(rot + i * 72)),
                cy + r * math.sin(math.radians(rot + i * 72))) for i in range(5)]
        d.polygon(pts, fill=(24, 24, 28, 255))
    pent(256, 268, 62)
    for k in range(5):
        ang = math.radians(-90 + k * 72)
        pent(256 + 150 * math.cos(ang), 268 + 150 * math.sin(ang), 52, rot=-90 + k * 72 + 36)
    return _sticker(im)


# ------------------------------------------------------------------ EG
def eg():
    im, d = _canvas()
    d.ellipse([330, 90, 430, 190], fill=(255, 208, 92, 255))                  # 해
    d.polygon([(340, 440), (452, 268), (474, 440)], fill=(186, 148, 96, 255))  # 작은 피라미드
    d.polygon([(60, 440), (240, 168), (420, 440)], fill=(228, 196, 140, 255))
    d.polygon([(240, 168), (420, 440), (240, 440)], fill=(196, 160, 104, 255))
    d.line([(240, 176), (240, 440)], fill=(160, 128, 80, 255), width=6)
    return _sticker(im)


# ------------------------------------------------------------------ PK
def pk():
    im, d = _canvas()
    d.ellipse([96, 96, 436, 436], fill=(255, 255, 255, 255))
    d.ellipse([176, 96, 516, 436], fill=(0, 0, 0, 0))                        # 초승달 파내기
    # 파낸 자리를 투명으로 되돌리려면 별도 레이어가 필요하다
    base, dd = _canvas()
    dd.ellipse([96, 96, 436, 436], fill=(255, 255, 255, 255))
    hole, dh = _canvas()
    dh.ellipse([176, 76, 516, 416], fill=(255, 255, 255, 255))
    hole_a = np.asarray(hole)[:, :, 3]
    arr = np.asarray(base).copy()
    arr[:, :, 3] = np.where(hole_a > 0, 0, arr[:, :, 3])
    base = Image.fromarray(arr)
    d = ImageDraw.Draw(base)
    _star(d, 386, 200, 74, fill=(255, 255, 255, 255))
    return _sticker(base)


# ------------------------------------------------------------------ NG
def ng():
    im, d = _canvas()
    gold = (240, 196, 72, 255)
    d.polygon([(150, 450), (256, 110), (362, 450)], outline=gold, width=18)
    for k in range(4):
        y = 180 + k * 66
        half = int((y - 110) / (450 - 110) * 106)
        d.line([(256 - half, y), (256 + half, y)], fill=gold, width=14)
    d.line([(150, 450), (362, 450)], fill=gold, width=16)
    d.line([(120, 470), (392, 470)], fill=gold, width=18)
    d.ellipse([246, 96, 286, 132], fill=(255, 96, 64, 255))                  # 화구
    return _sticker(im)


# ------------------------------------------------------------------ ID
def idn():
    im, d = _canvas()
    d.polygon([(56, 452), (256, 150), (456, 452)], fill=(96, 74, 62, 255))
    d.polygon([(256, 150), (456, 452), (256, 452)], fill=(74, 56, 48, 255))
    d.line([(196, 208), (256, 168)], fill=(255, 96, 56, 255), width=14)       # 용암
    for cx, cy, r in ((196, 96, 46), (256, 58, 36), (300, 116, 30)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(226, 220, 214, 255))  # 연기
    return _sticker(im)


# ------------------------------------------------------------------ US
def us():
    im, d = _canvas()
    d.polygon([(256, 40), (330, 190), (182, 190)], fill=(212, 44, 48, 255))    # 노즈콘
    d.rounded_rectangle([182, 180, 330, 400], 70, fill=(248, 248, 250, 255))  # 동체
    d.rectangle([182, 300, 330, 344], fill=(212, 44, 48, 255))
    d.ellipse([226, 214, 286, 274], fill=(60, 120, 210, 255))                 # 창
    d.polygon([(182, 330), (118, 430), (182, 410)], fill=(212, 44, 48, 255))  # 핀
    d.polygon([(330, 330), (394, 430), (330, 410)], fill=(212, 44, 48, 255))
    d.polygon([(212, 400), (256, 492), (300, 400)], fill=(255, 176, 48, 255))  # 화염
    d.polygon([(232, 400), (256, 452), (280, 400)], fill=(255, 240, 170, 255))
    return _sticker(im)


# ------------------------------------------------------------------ IN
def ind():
    im, d = _canvas()
    petal = (238, 132, 168, 255)
    for ang, dx, dy in ((-34, 0, 20), (34, 0, 20), (-72, 0, 40), (72, 0, 40), (0, 0, 44)):
        d.ellipse([256 - 56 + dx, 300 - 150 + dy, 256 + 56 + dx, 300 + 60 + dy],
                  fill=petal, outline=(214, 96, 138, 255), width=5)
    d.ellipse([196, 268, 316, 356], fill=(255, 214, 96, 255), outline=(226, 168, 48, 255), width=6)
    d.arc([120, 330, 392, 470], start=200, end=340, fill=(96, 176, 96, 255), width=16)
    return _sticker(im)


# ------------------------------------------------------------------ CN
def cn():
    im, d = _canvas()
    d.ellipse([120, 120, 392, 392], fill=(252, 252, 252, 255), outline=(30, 30, 34, 255), width=8)
    d.ellipse([96, 96, 196, 196], fill=(28, 28, 32, 255))
    d.ellipse([316, 96, 416, 196], fill=(28, 28, 32, 255))
    d.ellipse([168, 200, 236, 288], fill=(28, 28, 32, 255))
    d.ellipse([276, 200, 344, 288], fill=(28, 28, 32, 255))
    d.ellipse([186, 218, 214, 250], fill=(255, 255, 255, 255))
    d.ellipse([294, 218, 322, 250], fill=(255, 255, 255, 255))
    d.ellipse([232, 286, 280, 322], fill=(28, 28, 32, 255))
    d.arc([214, 300, 298, 366], start=20, end=160, fill=(28, 28, 32, 255), width=9)
    return _sticker(im)


PROPS = {"GB": uk, "DE": de, "BR": br, "EG": eg, "PK": pk,
         "NG": ng, "ID": idn, "US": us, "IN": ind, "CN": cn}
_CACHE = {}


def prop(cc):
    if cc not in _CACHE:
        _CACHE[cc] = PROPS[cc]()
    return _CACHE[cc]


def with_shadow(sprite, blur=26, dy=18, dark=0.55):
    """스티커 아래 떨어지는 그림자를 스프라이트에 미리 굽는다."""
    h, w = sprite.shape[:2]
    pad = blur * 3
    al = Image.fromarray(sprite[:, :, 3]).filter(ImageFilter.GaussianBlur(blur))
    shadow = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    sh_a = np.asarray(al, np.float32) * dark
    sh = np.zeros((h + pad * 2, w + pad * 2, 4), np.uint8)
    sh[pad + dy:pad + dy + h, pad:pad + w, 3] = np.clip(sh_a, 0, 255).astype(np.uint8)
    shadow = Image.fromarray(sh)
    body = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    body.paste(Image.fromarray(sprite), (pad, pad), Image.fromarray(sprite))
    out = Image.alpha_composite(shadow, body)
    return np.asarray(out)
