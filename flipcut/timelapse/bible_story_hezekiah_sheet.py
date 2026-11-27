#!/usr/bin/env python3
"""히스기야 vs 산헤립 6컷 스토리보드 시트 — bible_story_hezekiah.py의 컷 PNG/QC를 합본한다.

  python3 bible_story_hezekiah_sheet.py     # downloads/flipcut_hezekiah_story_sheet.png
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bible_story_hezekiah as HS     # noqa: E402
import civ_sheet_build as SB          # noqa: E402

S = HS.S
W, H = HS.W, HS.H
CW, CH = HS.CW, HS.CH
KR, CINZEL = HS.KR, HS.CINZEL
DOWNLOADS = HS.DOWNLOADS
OUTS = HS.OUTS
CUTS = HS.CUTS
BY_TAG = HS.BY_TAG


def load_qc():
    out = {}
    for c in CUTS:
        p = OUTS / f"{c['tag']}_qc.json"
        out[c["tag"]] = json.loads(p.read_text())
    return out


def cut_png(tag):
    return OUTS / f"{tag}_{BY_TAG[tag]['title'].lower().replace(' ', '_')}.png"


def build_sheet(allqc):
    MW = 2160
    MARGIN, GAP = 90, 32
    COLW = (MW - 2 * MARGIN - 2 * GAP) // 3
    CUTH = round(COLW * H / W)
    BG, PANEL, LINE = SB.BG, SB.PANEL, SB.LINE
    CREAM, GOLD, MUTED = SB.CREAM, SB.GOLD, SB.MUTED
    DIM = (128, 138, 152)
    INNER = MW - 2 * MARGIN

    sheet = Image.new("RGB", (MW, 8600), BG)
    d = ImageDraw.Draw(sheet)
    reg = []

    def T(xy, s, f, fill, anchor="la", tracking=0.0, tag=""):
        SB.text(d, xy, s, f, fill, anchor=anchor, tracking=tracking)
        w, _ = SB.dims(s, f, tracking)
        bb = f.getbbox(s)
        x, y = xy
        if anchor[0] == "m":
            x -= w / 2
        elif anchor[0] == "r":
            x -= w
        top = y + bb[1]
        rect = (x, top, x + w, top + (bb[3] - bb[1]))
        reg.append((rect, tag or s[:24]))
        return rect

    def wrap(s, f, maxw, maxlines=3):
        line, lines = "", []
        for w in s.split(" "):
            test = (line + " " + w).strip()
            if d.textlength(test, font=f) > maxw and line:
                lines.append(line)
                line = w
            else:
                line = test
        lines.append(line)
        return lines[:maxlines]

    # ---------------- header
    sheet.paste(PANEL, (0, 0, MW, 214))
    d.line([(0, 214), (MW, 214)], fill=LINE, width=2)
    T((MARGIN, 26), "히스기야 vs 산헤립 — 성경 스토리 6컷 시트 (2 KINGS 18–19 · 701 BC)", SB.font(KR, 46), CREAM)
    T((MARGIN, 92),
      "1편 = 1개 성경 이야기(요약 금지) · 45초 호흡 6비트 · 한 컷 = 한 문장 + 그래픽 이벤트 1개. "
      "2줄 자막 48px, y=1450~1550 안전대, 하단 y≥1580 완전 비움.",
      SB.font(KR, 23), MUTED)
    T((MARGIN, 128),
      "1620×2880 (1080×1920 @1.5x) · 정지 시트 — MP4 렌더 · TTS · GitHub 푸시 없음 · "
      "지도 문법은 v3/v4(성경 5대 제국) 그대로 호출",
      SB.font(KR, 22), MUTED)
    T((MARGIN, 164),
      "줌 리듬 5.6° → 4.4° → 3.2° → 6.2° → 5.9° → 13.4° · 8+10+9+6+6+6 = 45초 · 문장 끝 여운 0.6초",
      SB.font(KR, 22), DIM)
    T((MW - MARGIN, 26), "FLIPCUT · BIBLE STORY 01", SB.font(CINZEL, 20), GOLD, anchor="ra", tracking=0.14)
    T((MW - MARGIN, 60), "HEZEKIAH  ·  6 CUTS", SB.font(CINZEL, 34), CREAM, anchor="ra", tracking=0.10)
    T((MW - MARGIN, 112), "2 KINGS 18:13 — 19:36", SB.font(CINZEL, 19), MUTED, anchor="ra", tracking=0.13)

    # ---------------- ① 6 cuts
    y = 232
    T((MARGIN, y), "① 6컷 — 포위 → 조롱 → 기도 → 밤 → 새벽 → 퇴각", SB.font(KR, 36), CREAM)
    T((MW - MARGIN, y + 10), "각 컷 = 그 문장이 끝나는 프레임 · 자막은 화면에 실제로 올라가는 2줄",
      SB.font(KR, 21), MUTED, anchor="ra")
    y += 66

    HEAD_H, LAB_H, CAP_H = 44, 44, 236
    for row in range(2):
        for col in range(3):
            cut = CUTS[row * 3 + col]
            q = allqc[cut["tag"]]
            x = MARGIN + col * (COLW + GAP)
            ty = y
            acc = (232, 190, 124)
            d.rectangle([x, ty, x + COLW, ty + 4], fill=(38, 46, 58))
            d.rectangle([x, ty, x + 46, ty + 4], fill=acc)
            T((x, ty + 12), f"CUT {cut['tag']}", SB.font(CINZEL, 21), GOLD, tracking=0.16)
            T((x + 116, ty + 15), cut["t"], SB.font(CINZEL, 18), MUTED, tracking=0.10)
            T((x + COLW, ty + 14), f"{cut['verse']}  ·  {cut['title']}", SB.font(KR, 19), CREAM, anchor="ra")
            iy = ty + LAB_H
            im = Image.open(cut_png(cut["tag"])).convert("RGB")
            d.rectangle([x - 1, iy - 1, x + COLW + 1, iy + CUTH + 1], outline=LINE, width=2)
            sheet.paste(im.resize((COLW, CUTH), Image.LANCZOS), (x, iy))
            reg.append(((x, iy, x + COLW, iy + CUTH), f"FRAME-{cut['tag']}"))

            cy_ = iy + CUTH + 12
            f24 = SB.font(KR, 21)
            for j, ln in enumerate(wrap(cut["beat"].upper() + " — " + cut["cap"], f24, COLW - 4, maxlines=3)):
                T((x, cy_ + j * 27), ln, f24, CREAM)
            cy_ += 27 * len(wrap(cut["beat"].upper() + " — " + cut["cap"], f24, COLW - 4, maxlines=3)) + 8
            fe = SB.font(KR, 17)
            for j, ln in enumerate(wrap("그래픽: " + cut["ev"], fe, COLW - 4, maxlines=3)):
                T((x, cy_ + j * 21), ln, fe, MUTED)
            cy_ += 21 * len(wrap("그래픽: " + cut["ev"], fe, COLW - 4, maxlines=3)) + 8
            fs = SB.font(KR, 15)
            for j, ln in enumerate(wrap("대본(브리프 원문): " + cut["script"], fs, COLW - 4, maxlines=3)):
                T((x, cy_ + j * 18), ln, fs, DIM)
        y += HEAD_H + LAB_H + CUTH + CAP_H + 26

    # ---------------- ② details
    y += 8
    T((MARGIN, y), "② 1:1 디테일 — 포위 · 기도 · 새벽", SB.font(KR, 36), CREAM)
    T((MW - MARGIN, y + 10), "원본 1620×2880 픽셀 1:1 크롭 · 확대·축소 없음", SB.font(KR, 21),
      MUTED, anchor="ra")
    y += 62
    DET = [("02", "CITY-JERUSALEM", "포위 — 성벽 도시 · 붉은 포위 링 · 라브사게",
            "landmark_walled_city_docu(성곽) 안쪽에 포위 링 2겹과 방사 틱, 성 밖에 앗수르 종대 3열과 "
            "사령관. 성벽을 향해 외침의 호 3겹이 퍼진다.", 6, -30),
           ("03", "TEMPLE", "기도 — 성전 위 금빛 한 줄기 · 놓인 편지",
            "landmark_temple_docu 위로 빛줄기 1줄, 성전 뒤로 금빛 방사. 섬돌 앞에 왕(unit_prophet_docu)과 "
            "펼친 편지(marker_epistle_scroll_docu). 이 컷에는 전투 표식·화살표가 하나도 없다.", -10, 10),
           ("05", "TEMPLE", "새벽 — 진영 소멸 X · 살아남은 성전 빛",
            "동쪽에서 번지는 금빛 그라데이션 위로 어젯밤 진영 유닛이 62% 잔상, 자리마다 X. "
            "포위 링은 26%로 지워지고 성전 빛만 100%로 남는다.", -70, 104)]
    CWID, CHGT = 620, 452
    for k, (tag, rect_tag, lab, cap, dy, dx) in enumerate(DET):
        x = MARGIN + k * (CWID + 44)
        T((x, y), lab, SB.font(KR, 21), CREAM)
        im = Image.open(cut_png(tag)).convert("RGB")
        rect = None
        for t_, r_ in allqc[tag]["rects"]:
            if t_ == rect_tag:
                rect = [v * S for v in r_]
        if rect is None:
            rect = [620, 1400, 900, 1700]
        cx, cy = (rect[0] + rect[2]) / 2 + dx * S, (rect[1] + rect[3]) / 2 + dy * S
        bx = int(max(0, min(im.width - CWID, cx - CWID * 0.5)))
        by = int(max(0, min(im.height - CHGT, cy - CHGT * 0.5)))
        sheet.paste(im.crop((bx, by, bx + CWID, by + CHGT)), (x, y + 34))
        d.rectangle([x - 1, y + 33, x + CWID + 1, y + 35 + CHGT], outline=LINE, width=1)
        reg.append(((x, y + 34, x + CWID, y + 34 + CHGT), f"DET-{tag}"))
        for j, ln in enumerate(wrap(cap, SB.font(KR, 17), CWID - 4, maxlines=3)):
            T((x, y + 44 + CHGT + j * 22), ln, SB.font(KR, 17), MUTED)
    y += 34 + CHGT + 96

    # ---------------- ③ QC
    T((MARGIN, y), "③ 자동 QC — 6컷 전수", SB.font(KR, 36), CREAM)
    T((MW - MARGIN, y + 10), "허용 0px · 컷별 레코드는 out_bible/hezekiah_sheet/0N_qc.json",
      SB.font(KR, 21), MUTED, anchor="ra")
    y += 62
    rows = [allqc[c["tag"]] for c in CUTS]
    ov = sum(len(r["overlaps"]) for r in rows)
    off = sum(len(r["off_frame"]) for r in rows)
    hit = sum(len(r["arrow_hits"]) for r in rows)
    band = sum(len(r["band_hits"]) + (0 if r["in_band"] else 1) for r in rows)
    bot = sum(len(r["bottom_hits"]) for r in rows)
    sizes = sorted(r["sub"]["size"] for r in rows)
    cards = [(f"{ov}건", "요소 교차", "텍스트·배너·유닛·랜드마크"),
             (f"{off}건", "프레임 이탈", f"{len(rows)}컷 전수"),
             (f"{hit}건", "화살표 × 요소", "경로 표본 200점"),
             (f"{band}건", "자막 밴드 이탈", f"y 1457–1543 · {sizes[0]:.0f}px 고정"),
             (f"{bot}건", "하단 y≥1580", "쇼츠 UI 안전대"),
             ("2줄", "자막 줄 수", "최대 폭 938px")]
    cw_ = (INNER - 5 * 18) // 6
    for i, (v, lab, sub) in enumerate(cards):
        x = MARGIN + i * (cw_ + 18)
        d.rounded_rectangle([x, y, x + cw_, y + 112], radius=8, fill=PANEL, outline=LINE, width=1)
        T((x + 18, y + 12), v, SB.font(KR, 31), GOLD)
        T((x + 18, y + 58), lab, SB.font(KR, 18), CREAM)
        T((x + 18, y + 84), sub, SB.font(KR, 15), MUTED)
    y += 142

    fth = SB.font(KR, 17)
    cols = [MARGIN, MARGIN + 110, MARGIN + 230, MARGIN + 410, MARGIN + 1040, MARGIN + 1290]
    for cx, h in zip(cols, ["컷", "구간", "절", "나레이션 (화면 자막 2줄)",
                            "교차 / 이탈 / 화살표 / 밴드 / 하단", "자막 크기 · y"]):
        T((cx, y), h, fth, GOLD)
    d.line([(MARGIN, y + 26), (MW - MARGIN, y + 26)], fill=LINE, width=1)
    for i, cut in enumerate(CUTS):
        r = allqc[cut["tag"]]
        ry = y + 38 + i * 30
        T((cols[0], ry), cut["tag"], fth, CREAM)
        T((cols[1], ry), cut["t"], fth, MUTED)
        T((cols[2], ry), cut["verse"].replace("2 KINGS ", ""), fth, MUTED)
        narr = " / ".join(r["narration"])
        while d.textlength(narr, font=fth) > 610 and len(narr) > 20:
            narr = narr[:-2]
        T((cols[3], ry), narr, fth, MUTED)
        bad_n = len(r["overlaps"]) + len(r["off_frame"]) + len(r["arrow_hits"]) + \
            len(r["band_hits"]) + len(r["bottom_hits"])
        T((cols[4], ry),
          f"{len(r['overlaps'])} / {len(r['off_frame'])} / {len(r['arrow_hits'])} / "
          f"{len(r['band_hits'])} / {len(r['bottom_hits'])}", fth,
          CREAM if not bad_n else (240, 120, 100))
        T((cols[5], ry), f"{r['sub']['size']:.0f}px  y {r['sub']['rect'][1]:.0f}–{r['sub']['rect'][3]:.0f}",
          fth, CREAM)
    y += 38 + len(CUTS) * 30 + 16

    notes = [
        "판정 기준 — 요소 rect 교차 0(허용: 핀↔자기 배너/랜드마크, 유닛↔유닛 종대, 유닛·편지↔성전 앞 부착), "
        "프레임 이탈 0, 화살표 표본 200점 × 요소 0(행군 종대는 경로 위에 서므로 제외), "
        "자막 rect y=1457~1543(2줄), y≥1580에 놓인 요소 0.",
        "대본 — 2줄·48px·최대 폭 970px에서 한 줄은 약 34자까지 들어간다(109자 원문 → 62~72자). "
        "브리프 문장의 뜻과 순서는 유지하고 수식만 덜어냈다. 원문은 각 컷 캡션의 '대본(브리프 원문)'에 그대로 남겼다.",
        "카메라 — 브리프의 '근접 9~10° / 줌아웃 13~14°'를 9:16 프레임에 그대로 쓰면 위도 17°(터키~이집트)가 담겨 "
        "유다가 폭의 3%로 줄고 성이 바다 위에 뜬다. 줌 리듬(5.6→4.4→3.2→6.2→5.9→13.4)은 유지하고 앞 5컷만 당겼다. "
        "마지막 컷만 13.4° — 예루살렘(35.23E)과 니네베(43.15E)를 한 프레임에 담는 최소값이다.",
        "팩트 — 46개 성·라기스 공성·예루살렘 미함락은 BC 701 산헤립 원정 기록(팩트뱅크 #2, attested). "
        "지도의 X 6개는 유다 성읍 표본(라기스·게셀·아둘람·헤브론·드빌·브엘세바)이고 46개 명단을 옮긴 것이 아니다. "
        "185,000은 열왕기하 19:35의 수다.",
        "영토 — Cliopatria v0.21(CC BY 4.0) 722·900 BC 행. 701 BC 유다·이스라엘·앗수르를 그대로 쓸 수 없어 "
        "judah_900 / israel_900(앗수르에 합병) / assyria_722을 근사로 조합했다. 현대 국경은 15% 점선.",
        "한계 — 정지 컷 QC다. 빛줄기·링·X의 시간축(0→1로 피는 속도), 자막 단어 강조 타이밍, "
        "컷 전환(특히 밤→새벽)은 본편 렌더에서 프레임 단위로 다시 본다.",
    ]
    for s_ in notes:
        for j, ln in enumerate(wrap(s_, SB.font(KR, 16), INNER - 8, maxlines=2)):
            T((MARGIN, y + j * 21), ln, SB.font(KR, 16), MUTED)
        y += 46

    # ---------------- footer
    y += 8
    d.line([(MARGIN, y), (MW - MARGIN, y)], fill=LINE, width=2)
    T((MARGIN, y + 14),
      "BASEMAP NASA Blue Marble z8 (PD) · BORDERS Cliopatria v0.21 (CC BY 4.0) · COAST/RIVERS Natural Earth 10m (PD) · "
      "PLACES OpenBible.info (CC BY 4.0) · UNITS assets_docu (AI · 발판 0) · FACTS fact_bank/biblical_facts.json",
      SB.font(KR, 15), MUTED)
    T((MW - MARGIN, y + 14), "FLIPCUT · BIBLE STORY 01 · 2026-11-23", SB.font(CINZEL, 15), GOLD,
      anchor="ra", tracking=0.12)
    MH = int(y + 62)
    sheet = sheet.crop((0, 0, MW, MH))

    bad = []
    for i in range(len(reg)):
        for j in range(i + 1, len(reg)):
            a, b = reg[i][0], reg[j][0]
            if not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3]):
                bad.append((reg[i][1], reg[j][1]))
    offs = [t for r, t in reg if r[0] < 0 or r[1] < 0 or r[2] > MW or r[3] > MH]
    marg = [t for r, t in reg if r[0] < MARGIN - 1 or r[2] > MW - MARGIN + 1]

    out = DOWNLOADS / "flipcut_hezekiah_story_sheet.png"
    sheet.save(out)
    info = dict(sheet=str(out), size=list(sheet.size), text_overlaps=bad, off_frame=offs,
                margin_overflow=marg, rects=len(reg),
                frame_qc=dict(overlaps=ov, off_frame=off, arrow_hits=hit, band=band,
                              bottom=bot, sub_sizes=sizes), cuts=allqc)
    (HERE / "out_bible" / "hezekiah_sheet_qc.json").write_text(
        json.dumps(info, indent=1, ensure_ascii=False))
    print(json.dumps(dict(sheet=str(out), size=list(sheet.size), text_overlaps=bad,
                          off_frame=offs, margin_overflow=marg,
                          ov=ov, off=off, hit=hit, band=band, bot=bot, sub=sizes),
                     ensure_ascii=False))
    return out, info


def main():
    allqc = load_qc()
    build_sheet(allqc)


if __name__ == "__main__":
    main()
