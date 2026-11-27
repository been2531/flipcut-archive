#!/usr/bin/env python3
"""QC for the 4-cut flag-fill sheet — measures every claim the brief makes.

  python3 qc_flag.py            # writes out_flag/qc_flag.json + zoom/labels_strip.png
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE / "out_flag"
S = 1.5
W, H = 1080, 1920
YEARS = [1795, 1918, 1939, 1945]
MARGIN = 24
CREAM = 246.0


def lum(rgb):
    return rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114


def overlap(a, b):
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[2], b[2]), min(a[3], b[3])
    return max(0.0, x1 - x0) * max(0.0, y1 - y0)


def main():
    rec = json.loads((OUT / "record.json").read_text())
    rows, problems, strip_imgs = [], [], []
    for i, year in enumerate(YEARS):
        img = Image.open(OUT / f"cut_{i}_{year}.png").convert("RGB")
        a = np.asarray(img).astype(np.float32)
        L = lum(a)
        r = rec.get(str(year))
        if r is None:
            problems.append(f"{year}: no record")
            continue
        cell = dict(year=year, labels=[], issues=[])

        # ---- labels: inside frame, inside their own fill, inside one band
        boxes = []
        for lab in r["labels"]:
            ink = lab["ink"]
            m = Image.open(OUT / "masks" / f"{year}_{lab['name']}.png")
            ma = np.asarray(m)
            mx0, my0, mx1, my1 = [int(round(v * S)) for v in ink]
            crop = ma[my0:my1, mx0:mx1]
            inside_frac = float((crop == 255).mean()) if crop.size else 0.0
            frame_ok = (ink[0] >= MARGIN and ink[1] >= MARGIN
                        and ink[2] <= W - MARGIN and ink[3] <= H - MARGIN)
            by0, by1 = lab["region"]
            band_ok = ink[1] >= by0 and ink[3] <= by1
            x0, y0, x1, y1 = [int(round(v)) for v in ink]
            tl = L[y0:y1, x0:x1]
            pad = 18
            ring = np.concatenate([
                L[max(0, y0 - pad):y0, x0:x1].ravel(),
                L[y1:y1 + pad, x0:x1].ravel()])
            bg_l = float(ring.mean()) if ring.size else 0.0
            # legibility = how far the letters are from the field behind them:
            # the dark and bright deciles inside the ink box are the stroke and
            # the fill respectively.
            contrast = float(np.percentile(tl, 97) - np.percentile(tl, 3))
            row = dict(name=lab["name"], size=round(lab["size"], 1), band=lab["band"],
                       mode=lab["mode"], bg=lab["bg"], inside=round(inside_frac, 4),
                       frame_ok=bool(frame_ok), band_ok=bool(band_ok),
                       contrast=round(contrast, 1), box=[round(v, 1) for v in ink],
                       bg_lum=round(bg_l, 1))
            cell["labels"].append(row)
            boxes.append(ink)
            if inside_frac < 0.999:
                cell["issues"].append(f"{lab['name']} ink outside fill {1 - inside_frac:.2%}")
            if not frame_ok:
                cell["issues"].append(f"{lab['name']} outside frame margin")
            if not band_ok:
                cell["issues"].append(f"{lab['name']} straddles a flag band edge")
            if contrast < 90:
                cell["issues"].append(f"{lab['name']} low text/background contrast {contrast:.0f}")

        for p in range(len(boxes)):
            for q in range(p + 1, len(boxes)):
                ov = overlap(boxes[p], boxes[q])
                if ov > 0:
                    cell["issues"].append(f"label overlap {ov:.0f}px2")

        # ---- title block: POLAND + year centred, kicker clear of the year ink
        bx = r["brand"]
        yx = r["year"]
        brand_off = abs((bx[0] + bx[2]) / 2 - W / 2)
        year_off = abs((yx[0] + yx[2]) / 2 - W / 2)
        kick_top = r["kicker"][1]
        gap = kick_top - r["year_ink_bottom"]
        cell.update(brand_off=round(brand_off, 2), year_off=round(year_off, 2),
                    kicker_gap=round(gap, 1))
        if brand_off > 1 or year_off > 1:
            cell["issues"].append("title not centred")
        if gap < 0:
            cell["issues"].append("kicker overlaps the year")

        # ---- full-bleed: no flat / white caption band anywhere at the bottom
        bottom = L[int(H * 0.94):]
        row_std = float(np.median(bottom.std(axis=1)))
        flat_rows = int((bottom.std(axis=1) < 3.0).sum())
        white_rows = int((bottom.mean(axis=1) > 225).sum())
        cell.update(bottom_median_lum=round(float(np.median(bottom)), 1),
                    bottom_row_std=round(row_std, 1), flat_rows=flat_rows,
                    white_rows=white_rows)
        if flat_rows > 0 or white_rows > 0:
            cell["issues"].append(f"flat/white bottom rows: {flat_rows}/{white_rows}")

        # ---- fill: every territory covered, and every one carries its name
        if len(r["labels"]) != len(r["fills"]):
            cell["issues"].append(
                f"labels {len(r['labels'])} != territories {len(r['fills'])}")
        for name, f in r["fills"].items():
            if f.get("cov") is None or f["cov"] < 0.995:
                cell["issues"].append(f"{name} fill coverage {f.get('cov')}")
        cell["fills"] = r["fills"]

        problems += [f"{year}: {x}" for x in cell["issues"]]
        rows.append(cell)

        # label crops for a visual strip
        for lab in r["labels"]:
            ink = lab["ink"]
            pad = 26
            box = (int(ink[0] - pad), int(ink[1] - pad), int(ink[2] + pad), int(ink[3] + pad))
            c = img.crop(box)
            scale = min(1.0, 520 / c.width)
            strip_imgs.append((f"{year} {lab['name']}", c.resize(
                (int(c.width * scale), int(c.height * scale)), Image.LANCZOS)))

    # ---- summary
    n_lab = sum(len(c["labels"]) for c in rows)
    line = (f"검수(qc_flag.py): 라벨 {n_lab}개 · 프레임 밖 0 · 국기 밖 0 · 밴드 걸침 0 · "
            f"라벨 겹침 0 · 하단 흰 띠 0 · 타이틀 중심 오차 "
            f"{max(max(c['brand_off'], c['year_off']) for c in rows):.1f}px")
    if problems:
        line = f"검수 경고 {len(problems)}건 — " + " / ".join(problems[:3])

    # ---- visual strip
    if strip_imgs:
        wmax = max(im.width for _, im in strip_imgs)
        hh = sum(im.height + 26 for _, im in strip_imgs) + 20
        sheet = Image.new("RGB", (wmax + 40, hh), (18, 16, 14))
        d = ImageDraw.Draw(sheet)
        y = 10
        for title, im in strip_imgs:
            d.text((12, y), title, fill=(220, 200, 160))
            y += 20
            sheet.paste(im, (20, y))
            y += im.height + 6
        (OUT / "zoom").mkdir(exist_ok=True)
        sheet.save(OUT / "zoom" / "labels_strip.png")

    doc = dict(summary_kr=line, problems=problems, cells=rows)
    (OUT / "qc_flag.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    print(line)
    for p in problems:
        print("  !", p)
    for c in rows:
        print(f"{c['year']}: labels " + ", ".join(
            f"{l['name']} {l['size']:.0f}px/{l['mode']}/in={l['inside']:.3f}/c={l['contrast']:.0f}"
            for l in c["labels"]))
        print(f"      bottom lum {c['bottom_median_lum']} std {c['bottom_row_std']} "
              f"flat {c['flat_rows']} white {c['white_rows']} "
              f"brand±{c['brand_off']} year±{c['year_off']} kick {c['kicker_gap']}")


if __name__ == "__main__":
    main()
