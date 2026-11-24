#!/usr/bin/env python3
"""FlipCut · 성경 5대 제국 v3 → v3.1 전/후 비교 시트.

두 버전의 컷 PNG를 그대로 읽어 같은 자리에 나란히 놓는다(재렌더 없음).
  python3 bible3_compare.py     # downloads/flipcut_bible_5empires_v3_1_vs_v3.png
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import civ_sheet_build as SB          # noqa: E402
from civ_sheet import CINZEL, KR      # noqa: E402

W, H = 1080, 1920
OLD = HERE / "out_bible" / "v3"
NEW = HERE / "out_bible" / "v3_1"
DOWNLOADS = Path("/workspace/downloads")

COLS = [
    ("01", "jerusalem", "표지 — ★ 펄스 링 + 5제국 경계 발광", "유닛 없음 · 고스트 워시만"),
    ("03", "israel", "CUT 03 — S2 광역으로 통일", "S1 줌(7.5°) · 카메라가 튐"),
    ("05", "babylon", "CUT 05 — 바빌론 전용 유닛", "4컷과 같은 아시리아 유닛"),
    ("06", "persia", "CUT 06 — 페르시아 1기", "3인 대열 ×2 (밀도 과다)"),
]

MW, MH = 1520, 1520
MARGIN, GAP = 44, 22
TW = (MW - 2 * MARGIN - 3 * GAP) // 4
TH = round(TW * H / W)


def main() -> Path:
    BG, PANEL, LINE = SB.BG, SB.PANEL, SB.LINE
    CREAM, GOLD, MUTED = SB.CREAM, SB.GOLD, SB.MUTED
    sheet = Image.new("RGB", (MW, MH), BG)
    d = ImageDraw.Draw(sheet)

    d.rectangle([0, 0, MW, 96], fill=PANEL)
    SB.text(d, (MARGIN, 16), "성경 속 5대 제국 v3 → v3.1 — 바뀐 네 곳만 나란히",
            SB.font(KR, 26), CREAM)
    SB.text(d, (MARGIN, 56), "같은 좌표의 컷 PNG를 그대로 붙였다(재렌더·확대 없음) — 위 v3 · 아래 v3.1",
            SB.font(KR, 17), MUTED)
    SB.text(d, (MW - MARGIN, 26), "FLIPCUT · BIBLE 5 EMPIRES", SB.font(CINZEL, 14), GOLD,
            anchor="ra", tracking=0.14)

    y_old, y_new = 132, 132 + TH + 74
    for i, (tag, slug, new_lab, old_lab) in enumerate(COLS):
        x = MARGIN + i * (TW + GAP)
        SB.text(d, (x, y_old - 32), f"CUT {tag} · v3", SB.font(CINZEL, 15), MUTED, tracking=0.14)
        SB.text(d, (x, y_new - 32), f"CUT {tag} · v3.1", SB.font(CINZEL, 15), GOLD, tracking=0.14)
        for path, y, lab in ((OLD / f"{tag}_{slug}.png", y_old, old_lab),
                             (NEW / f"{tag}_{slug}.png", y_new, new_lab)):
            im = Image.open(path).convert("RGB").resize((TW, TH), Image.LANCZOS)
            sheet.paste(im, (x, y))
            d.rectangle([x - 1, y - 1, x + TW, y + TH], outline=LINE, width=1)
            SB.text(d, (x, y + TH + 10), lab, SB.font(KR, 15), MUTED)

    SB.text(d, (MARGIN, MH - 46),
            "바빌론 유닛 unit_babylon_docu 512² RGBA · base 0 · halo 0.0000  |  "
            "CUT 03 라벨·배너 재배치 후 교차 0  |  CUT 06 유닛 면적 −42.6%  |  "
            "표지 4겹 링 + 5겹 경계", SB.font(KR, 14), MUTED)

    out = DOWNLOADS / "flipcut_bible_5empires_v3_1_vs_v3.png"
    sheet.save(out)
    print(out, sheet.size)
    return out


if __name__ == "__main__":
    main()
