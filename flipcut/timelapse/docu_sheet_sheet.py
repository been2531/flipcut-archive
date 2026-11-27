#!/usr/bin/env python3
"""FlipCut · documentary sheet — 4 cuts + 2 one-to-one details on paper.

Printed press-kit register: warm paper, ink type, hairline rules, no glow.
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import docu_sheet as D

HERE = Path(__file__).resolve().parent
OUTS = HERE / "out_docu"
DOWNLOADS = Path("/workspace/downloads")

MW, MH = 2140, 2090
MARGIN = 68
CUTW, CUTH = 480, 854
GAP = 28
DET = 700

PAPER = (231, 226, 217)
INK = (26, 28, 32)
MUTED = (108, 106, 100)
RULE = (203, 197, 186)
ACCENT = (150, 110, 60)
PANEL = (232, 227, 218)

KR = D.KR
CINZEL = D.CINZEL

_fc: dict = {}


def font(path, size):
    k = (path, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]


def text(d, xy, s, fnt, fill, anchor="la", tracking=0.0):
    """tracked text; returns its ink rect."""
    x, y = xy
    widths = [d.textlength(c, font=fnt) for c in s]
    w = sum(widths) + tracking * fnt.size * max(0, len(s) - 1)
    if anchor[0] == "m":
        x -= w / 2
    elif anchor[0] == "r":
        x -= w
    bb = fnt.getbbox(s)
    top = y + bb[1]
    if tracking:
        cx = x
        for c, cw in zip(s, widths):
            d.text((cx, y), c, font=fnt, fill=fill)
            cx += cw + tracking * fnt.size
    else:
        d.text((x, y), s, font=fnt, fill=fill)
    return (x, top, x + w, top + (bb[3] - bb[1]))


def wrap(d, s, fnt, maxw):
    words, line, out = s.split(" "), "", []
    for w in words:
        test = (line + " " + w).strip()
        if d.textlength(test, font=fnt) > maxw and line:
            out.append(line)
            line = w
        else:
            line = test
    if line:
        out.append(line)
    return out


CAPTIONS = [
    ("① 722 BC · 아시리아", "니느웨 → 사마리아 진군. 영토는 지형 릴리프를 살린 저채도 워시,\n"
                          "국경은 진한 밑선 + 크림 헤어라인 한 줄뿐이다."),
    ("② 586 BC · 바빌론", "바빌론 → 예루살렘. 곡선 진군 화살표 하나, 발판 없는 유닛 + 접지 그림자,\n"
                        "박스 없는 얇은 핀 지명."),
    ("③ 539 BC · 페르시아", "동쪽 끝 자그로스에서 바빌론으로 들어오는 화살표. 영토는 539년 아케메네스\n"
                          "영역에 바빌론 상속분(레반트)을 합집합해 채웠다."),
    ("④ AD 2026 · 현대 지정학", "같은 지형·같은 프레임에 현대 국경 15% 점선 + 수에즈·홍해 항로.\n"
                             "고대 전용 문법이 아니라 현대 지정학에도 그대로 쓰인다."),
]

DETAILS = [
    ("docu_A", (920, 700, 1620, 1400),
     "컷 ① · 받침대 없는 유닛과 접지 그림자 / 니느웨 핀 / 영토 국경선(밑선 + 크림 헤어라인)"),
    ("docu_D", (120, 1230, 820, 1930),
     "컷 ④ · 현대 국경 15% 점선 / 수에즈 핀과 운하 / 홍해 항로 점선 / 도시 핀"),
]


def build():
    sheet = Image.new("RGB", (MW, MH), PAPER)
    d = ImageDraw.Draw(sheet)
    reg = []

    def T(xy, s, f, fill, anchor="la", tracking=0.0):
        r = text(d, xy, s, f, fill, anchor=anchor, tracking=tracking)
        reg.append((r, s[:24]))
        return r

    # ---------------- header
    T((MARGIN, 46), "FlipCut · 현실적 다큐멘터리 버전 정지 시트", font(KR, 44), INK)
    T((MARGIN, 110),
      "문명(Civ)풍 게임 UI 전면 제거 — 위성 릴리프 · 저채도 반투명 영토 · 얇은 국경 한 줄 · "
      "곡선 화살표 · 다큐 타이포그래피", font(KR, 21), MUTED)
    T((MW - MARGIN, 52), "DOCUMENTARY MAP STUDY", font(CINZEL, 18), ACCENT,
      anchor="ra", tracking=0.18)
    T((MW - MARGIN, 84), "4 CUTS · 2 CROPS · 1620×2880 MASTER", font(KR, 15), MUTED, anchor="ra")
    T((MW - MARGIN, 106), "정지 시트 — MP4·TTS·오디오·스트립 없음", font(KR, 15), MUTED, anchor="ra")
    d.line([(MARGIN, 158), (MW - MARGIN, 158)], fill=INK, width=2)
    # removed-UI strip
    d.rounded_rectangle([MARGIN, 172, MW - MARGIN, 212], radius=4, fill=PANEL)
    T((MARGIN + 16, 180),
      "제거 항목    헥스 그리드 · HP 바 · 네온 국경 글로우 · 시티 배너 박스 · 두꺼운 원형 발판/링 · "
      "골드 쉐브론 경로 · 상단 자원 HUD · 하단 유닛 바", font(KR, 15), (120, 104, 78))

    # ---------------- cuts
    ylab, ycut = 240, 272
    for i, (sc, (label, cap)) in enumerate(zip(D.SCENES, CAPTIONS)):
        x = MARGIN + i * (CUTW + GAP)
        T((x, ylab), label, font(KR, 20), INK)
        sh = Image.new("RGBA", (CUTW + 40, CUTH + 40), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle([18, 18, 18 + CUTW, 18 + CUTH], fill=(60, 52, 40, 255))
        sh = sh.filter(ImageFilter.GaussianBlur(9))
        sh.putalpha(sh.split()[3].point(lambda v: int(v * 0.30)))
        sheet.paste(Image.new("RGB", sh.size, PAPER), (x - 18, ycut - 12), sh)
        im = Image.open(OUTS / f"{sc['file']}.png").convert("RGB").resize(
            (CUTW, CUTH), Image.LANCZOS)
        sheet.paste(im, (x, ycut))
        d.rectangle([x - 1, ycut - 1, x + CUTW, ycut + CUTH], outline=RULE, width=1)
        reg.append(((x, ycut, x + CUTW, ycut + CUTH), f"CUT{sc['tag']}"))
        fcap = font(KR, 15)
        for j, ln in enumerate(wrap(d, cap.replace("\n", " "), fcap, CUTW)):
            T((x, ycut + CUTH + 12 + j * 23), ln, fcap, MUTED)

    # ---------------- details
    dline = 1240
    d.line([(MARGIN, dline - 44), (MW - MARGIN, dline - 44)], fill=RULE, width=1)
    T((MARGIN, dline - 40), "1:1 DETAIL — 원본 픽셀 그대로", font(KR, 20), INK)
    T((MW - MARGIN, dline - 37), "지명 핀 · 유닛 접지 그림자 · 국경선 · 국경 점선 밀착 확인",
      font(KR, 16), MUTED, anchor="ra")
    x0 = (MW - (DET * 2 + 40)) // 2
    for i, (f, box, cap) in enumerate(DETAILS):
        dx = x0 + i * (DET + 40)
        sh = Image.new("RGBA", (DET + 40, DET + 40), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle([18, 18, 18 + DET, 18 + DET], fill=(60, 52, 40, 255))
        sh = sh.filter(ImageFilter.GaussianBlur(9))
        sh.putalpha(sh.split()[3].point(lambda v: int(v * 0.28)))
        sheet.paste(Image.new("RGB", sh.size, PAPER), (dx - 18, dline - 12), sh)
        im = Image.open(OUTS / f"{f}.png").convert("RGB").crop(box)
        sheet.paste(im, (dx, dline))
        d.rectangle([dx - 1, dline - 1, dx + DET, dline + DET], outline=RULE, width=1)
        reg.append(((dx, dline, dx + DET, dline + DET), f"DETAIL{i + 1}"))
        for j, ln in enumerate(wrap(d, cap, font(KR, 15.5), DET)):
            T((dx, dline + DET + 12 + j * 24), ln, font(KR, 15.5), MUTED)

    # ---------------- footer
    fy = 2040
    d.line([(MARGIN, fy), (MW - MARGIN, fy)], fill=RULE, width=1)
    T((MARGIN, fy + 12),
      "BASEMAP NASA Blue Marble Shaded Relief (PD) · TERRITORY Cliopatria / Seshat v0.21 (CC BY 4.0) · "
      "COAST·RIVERS·MODERN BORDERS Natural Earth 10m (PD) · PIECES assets_docu (자체 생성, 받침대 없음)",
      font(KR, 13), MUTED)
    T((MW - MARGIN, fy + 12), "FLIPCUT · DOCU PLATE · 2026-11-23", font(CINZEL, 13), ACCENT,
      anchor="ra", tracking=0.14)

    # ---------------- QC
    bad = []
    for i in range(len(reg)):
        for j in range(i + 1, len(reg)):
            a, b = reg[i][0], reg[j][0]
            if not (a[2] <= b[0] + 0.5 or a[0] >= b[2] - 0.5 or
                    a[3] <= b[1] + 0.5 or a[1] >= b[3] - 0.5):
                bad.append((reg[i][1], reg[j][1]))
    off = [t for r, t in reg if r[0] < 0 or r[1] < 0 or r[2] > MW or r[3] > MH]
    out = DOWNLOADS / "flipcut_docu_realistic_sheet.png"
    sheet.save(out)
    info = dict(sheet=str(out), size=list(sheet.size), text_overlaps=bad, off_frame=off,
                rects=len(reg))
    (OUTS / "sheet_qc.json").write_text(json.dumps(info, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in info.items() if k != "rects"}, ensure_ascii=False))
    return out, info


if __name__ == "__main__":
    build()
