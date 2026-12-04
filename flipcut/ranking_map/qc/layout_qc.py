"""레이아웃 QC — 초록 값·국명·프롭이 국가 영토/국기를 가리는지 기하 판정.

결함 `[#31816]`: 초록 `$XX.X TRILLION`이 화면 중앙(0.455H)으로 내려와 국기 채운
영토를 덮었다. 이 게이트는 **렌더와 같은 카메라 함수**(`episode.shot_cam`)로 프레임마다
영토 마스크를 다시 워프하고, 텍스트 글리프 사각형 안에 들어온 영토 픽셀 수를 센다.
10개국 + 몽타주 + 히어로 전 구간에서 0이어야 통과.

    python3 -m flipcut.ranking_map.qc.layout_qc [--spec ...] [--json out.json]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))))
from flipcut.ranking_map import engine as E  # noqa: E402
from flipcut.ranking_map import episode as EP  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def text_rect(text, size, cy, max_w=0.93):
    """`draw_line`과 같은 규칙으로 글리프 사각형을 구한다(폭 줄임 포함)."""
    size = int(size)
    f = ImageFont.truetype(E.ANTON, max(8, size))
    d0 = ImageDraw.Draw(Image.new("L", (8, 8)))
    while d0.textlength(text, font=f) > max_w * E.W and size > 16:
        size = int(size * 0.97)
        f = ImageFont.truetype(E.ANTON, max(8, size))
    box = d0.textbbox((0, 0), text, font=f)
    w, h = box[2] - box[0], box[3] - box[1]
    return (E.W / 2 - w / 2, cy - h / 2, E.W / 2 + w / 2, cy + h / 2)


def boxes_for(shot, lt):
    """그 프레임에 실제로 그려지는 텍스트 줄들의 사각형 이름표."""
    kind = shot["kind"]
    out = []
    if kind == "rank":
        a1 = E.ease_out(min(1.0, max(0.0, (lt - 0.10) / 0.26)))
        if a1 > 0.02:
            out.append(("name", text_rect(f"#{shot['rank']} {shot['name']}",
                                          EP.NAME_SIZE["rank"],
                                          E.H * EP.NAME_CY + 26 * (1 - a1))))
        frac = min(1.0, max(0.0, (lt - 0.08) / 1.05))
        if frac > 0.02:
            out.append(("value", text_rect(EP.value_text(None, frac, shot["value"]),
                                           EP.VAL_SIZE, E.H * EP.VAL_CY)))
    elif kind == "montage":
        a = E.ease_out(min(1.0, lt / 0.10))
        if a > 0.02:
            out.append(("name", text_rect(f"#{shot['rank']} {shot['name']}",
                                          EP.NAME_SIZE["montage"], E.H * EP.NAME_CY)))
            out.append(("value", text_rect(EP.money(shot["value"]), EP.VAL_SIZE,
                                           E.H * EP.VAL_CY)))
    else:
        a1 = E.ease_out(min(1.0, max(0.0, (lt - 0.10) / 0.30)))
        if a1 > 0.02:
            out.append(("name", text_rect(f"#{shot['rank']} {shot['name']}",
                                          EP.NAME_SIZE["finale"],
                                          E.H * (EP.NAME_CY - 0.012))))
        frac = min(1.0, max(0.0, (lt - 0.20) / 1.15))
        if frac > 0.02:
            out.append(("value", text_rect(EP.value_text(None, frac, shot["value"]),
                                           EP.VAL_SIZE_FINALE, E.H * EP.VAL_CY)))
        a3 = E.ease_out(min(1.0, max(0.0, (lt - 2.10) / 0.35)))
        if a3 > 0.02:
            out.append(("IN 2075", text_rect("IN 2075", 96, E.H * 0.313, 0.9)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", default=os.path.join(ROOT, "episodes", "gdp2075.json"))
    ap.add_argument("--cams", default=os.path.join(ROOT, "cams.json"))
    ap.add_argument("--json", default=None)
    ap.add_argument("--pad", type=int, default=8, help="글리프 사각형 여유(px)")
    a = ap.parse_args()

    spec = json.load(open(a.spec))
    shots, total = EP.build(spec, a.cams)
    report = {"total_sec": round(total, 2), "shots": [], "fail": 0}
    bad = 0
    print(f"{'shot':8} {'cc':3} {'t':>6} {'text':7} {'overlap_px':>10} {'terr y':>15} {'rect y':>15}")
    for s in shots:
        if s["kind"] == "intro":
            continue
        c = EP.canvas_for(s["plate"], s["cc"])
        dur = s["dur"]
        times = sorted({round(min(dur - 0.02, x), 3) for x in
                        (0.05, 0.35, 0.70, 1.05, 1.32, 1.60, 2.10, dur - 0.02)})
        times = [t for t in times if t >= 0]
        worst = 0
        rows = []
        for lt in times:
            cam = EP.shot_cam(s, lt)
            mask = E.warp(c, E.homography(cam, c.meta), c.mask, border=0) > 40
            bb = E.territory_bbox(s["cc"], cam)
            for name, (x0, y0, x1, y1) in boxes_for(s, lt):
                x0 = max(0, int(x0) - a.pad)
                y0 = max(0, int(y0) - a.pad)
                x1 = min(E.W, int(x1) + a.pad)
                y1 = min(E.H, int(y1) + a.pad)
                n = int(mask[y0:y1, x0:x1].sum())
                worst = max(worst, n)
                rows.append((lt, name, n, (x0, y0, x1, y1), bb))
                if n > 0:
                    bad += 1
                    print(f"{s['kind']:8} {s['cc']:3} {lt:6.2f} {name:7} {n:10d} "
                          f"{bb[2]:.3f}-{bb[3]:.3f}H {y0/E.H:.3f}-{y1/E.H:.3f}H  <-- FAIL")
        report["shots"].append(dict(kind=s["kind"], cc=s["cc"], alt=round(s["cam"]["alt"], 1),
                                    cy=round(s["cam"].get("cy", E.H / 2), 1),
                                    worst_overlap_px=worst,
                                    samples=[dict(lt=lt, text=n, box=box, terr=bb)
                                             for lt, n, box, bb in
                                             ((r[0], r[2], r[3], r[4]) for r in rows)]))
        y0 = min(r[4][2] for r in rows)
        y1 = max(r[4][3] for r in rows)
        print(f"{s['kind']:8} {s['cc']:3} {'all':>6} {'':7} {worst:10d} "
              f"{y0:.3f}-{y1:.3f}H {'OK' if worst == 0 else 'FAIL'}")

    report["fail"] = bad
    if a.json:
        json.dump(report, open(a.json, "w"), ensure_ascii=False, indent=1)
        print("json", a.json)
    print(f"\n총 위반 {bad}건 — {'PASS' if bad == 0 else 'FAIL'}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
