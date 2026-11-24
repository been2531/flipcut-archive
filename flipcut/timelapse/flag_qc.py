#!/usr/bin/env python3
"""QC for the flag timelapse prototype: measures the brief's claims on the file.

  python3 flag_qc.py

Outputs:
  downloads/flipcut_flag_timelapse_proto_sheet.png   9-cut sheet
  downloads/flipcut_flag_timelapse_proto_strip.png   0.5 s full strip (56 frames)
  anim_flag/qc/report.json
"""
from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
MP4 = Path("/workspace/downloads/flipcut_flag_timelapse_proto.mp4")
QC = HERE / "anim_flag" / "qc"
TH = HERE / "anim_flag" / "qc" / "thumb"
QC.mkdir(parents=True, exist_ok=True)
TH.mkdir(parents=True, exist_ok=True)
FFMPEG = "/workspace/bin/ffmpeg"
S = 1.5
W, H = 1080, 1920
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"


def frames_at(times, size="full"):
    """Pull exact times out of the delivered MP4 (what the user gets)."""
    out = []
    vf = f"scale={W}:{H}" if size == "full" else size
    for i, t in enumerate(times):
        p = TH / f"t{t:06.2f}.png"
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(MP4),
                        "-frames:v", "1", "-vf", vf, str(p)], check=True)
        out.append((t, Image.open(p).convert("RGB")))
    return out


def extract_series(fps, w=270, h=480):
    d = QC / f"series_{fps}"
    d.mkdir(exist_ok=True)
    for f in d.glob("*.png"):
        f.unlink()
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(MP4),
                    "-vf", f"fps={fps},scale={w}:{h}", str(d / "f_%04d.png")], check=True)
    return sorted(d.glob("*.png"))


def lum(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def overlap(a, b):
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[2], b[2]), min(a[3], b[3])
    return max(0.0, x1 - x0) * max(0.0, y1 - y0)


def sheet(times, path, cols=3):
    fr = frames_at(times)
    tw, th = 360, 640
    pad, cap = 14, 26
    rows = math.ceil(len(fr) / cols)
    sh = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + cap + pad) + pad), (16, 14, 12))
    d = ImageDraw.Draw(sh)
    f = ImageFont.truetype(KR, 18)
    for i, (t, im) in enumerate(fr):
        c, r = i % cols, i // cols
        x = pad + c * (tw + pad)
        y = pad + r * (th + cap + pad)
        sh.paste(im.resize((tw, th), Image.LANCZOS), (x, y + cap))
        d.text((x, y + 3), f"{i+1:02d}  t={t:.2f}s", font=f, fill=(226, 206, 166))
    sh.save(path, optimize=True)
    return path, sh.size


def strip(fps=2.0, cols=8):
    files = extract_series(fps)
    tw, th = 216, 384
    pad, cap = 8, 18
    rows = math.ceil(len(files) / cols)
    sh = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + cap + pad) + pad), (16, 14, 12))
    d = ImageDraw.Draw(sh)
    f = ImageFont.truetype(KR, 13)
    for i, p in enumerate(files):
        c, r = i % cols, i // cols
        x = pad + c * (tw + pad)
        y = pad + r * (th + cap + pad)
        sh.paste(Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS), (x, y + cap))
        d.text((x, y + 1), f"{(i + 0.5) / fps:.2f}s", font=f, fill=(216, 198, 160))
    out = Path("/workspace/downloads/flipcut_flag_timelapse_proto_strip.png")
    sh.save(out, optimize=True)
    return out, sh.size, files


def main():
    report = {}
    # ---------------------------------------------------------- 9-cut sheet
    times = [1.30, 4.00, 6.80, 9.70, 11.60, 15.10, 18.60, 22.40, 26.20]
    sp, ssize = sheet(times, Path("/workspace/downloads/flipcut_flag_timelapse_proto_sheet.png"))
    report["sheet"] = dict(path=str(sp), size=ssize, times=times)
    print("sheet", sp, ssize)

    stp, stsize, files = strip()
    report["strip"] = dict(path=str(stp), size=stsize, frames=len(files), step_s=0.5)
    print("strip", stp, stsize, len(files))

    # ---------------------------------------------------------- camera lock
    a = Image.open(TH / f"t{2.00:06.2f}.png") if (TH / f"t{2.00:06.2f}.png").exists() else None
    fr = frames_at([2.0, 26.0])
    A = np.asarray(fr[0][1]).astype(np.int16)
    B = np.asarray(fr[1][1]).astype(np.int16)
    patch = (slice(620, 800), slice(40, 260))          # open sea, no text
    diff = np.abs(A[patch] - B[patch])
    # best whole-frame alignment of a sea window (1 px search)
    win = A[620:800, 40:260].astype(np.float32)
    best = None
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            y0, x0 = 620 + dy, 40 + dx
            sub = B[y0:y0 + 180, x0:x0 + 220].astype(np.float32)
            err = float(np.abs(sub - win).mean())
            if best is None or err < best[0]:
                best = (err, dx, dy)
    report["camera"] = dict(sea_patch_max_delta=int(diff.max()), sea_patch_mean=round(float(diff.mean()), 2),
                            best_shift_px=[best[1], best[2]], residual=round(best[0], 2))

    # plates are built from one base array: prove they share it pixel-for-pixel.
    # Pick the 120x120 window where the four plates agree most (open sea) and
    # compare there, so flags/labels cannot mask a pan.
    plates = [np.asarray(Image.open(HERE / f"anim_flag/plates/plate_{y}.png").convert("RGB")).astype(np.int16)
              for y in (1795, 1918, 1939, 1945)]
    stack = np.stack(plates)
    spread = stack.max(0) - stack.min(0)
    H2, W2 = spread.shape[:2]
    best = None
    for y in range(0, H2 - 120, 60):
        for x in range(0, W2 - 120, 60):
            v = int(spread[y:y + 120, x:x + 120].max())
            if best is None or v < best[0]:
                best = (v, x, y)
    v, x, y = best
    report["camera"]["identical_window"] = dict(x=x, y=y, size=120, max_delta=v)
    report["camera"]["identical_window_full"] = bool(v == 0)

    # ---------------------------------------------------------- text boxes / overlaps
    rows = []
    for seg in ("00.00", "14.00"):
        p = HERE / "anim_flag" / f"boxes_{seg}.json"
        if p.exists():
            rows += json.loads(p.read_text())
    overlaps, out_of_frame, year_x = [], [], []
    for r in rows:
        bx = {k: v for k, v in r["boxes"].items() if isinstance(v, (list, tuple)) and len(v) == 4}
        keys = [k for k in bx if k != "scale"]
        for i in range(len(keys)):
            for j in range(i + 1, len(keys)):
                ov = overlap(bx[keys[i]], bx[keys[j]])
                if ov > 0:
                    overlaps.append((r["t"], keys[i], keys[j], round(ov)))
        yb = bx.get("year")
        if yb:
            year_x.append((round(yb[0], 1), round(yb[2], 1)))
            if yb[1] < 20 or yb[3] > 700:
                out_of_frame.append((r["t"], "year", yb))
        for k in ("label:PRUSSIA", "label:RUSSIA", "label:AUSTRIA", "label:POLAND",
                  "label:GERMANY", "label:USSR"):
            if k in bx:
                x0, y0, x1, y1 = bx[k]
                if x0 < 24 or y0 < 24 or x1 > W - 24 or y1 > H - 24:
                    out_of_frame.append((r["t"], k, bx[k]))
        if "sub" in bx and bx["sub"]:
            pass
    report["text"] = dict(frames=len(rows), overlaps=len(overlaps),
                          overlap_examples=overlaps[:5], out_of_frame=len(out_of_frame),
                          out_examples=out_of_frame[:5],
                          year_boxes_unique=sorted(set(year_x))[:3],
                          year_box_count=len(set(year_x)))

    # ---------------------------------------------------------- flicker
    fs = extract_series(15)
    prev, diffs = None, []
    for p in fs:
        a = np.asarray(Image.open(p).convert("L")).astype(np.float32)
        if prev is not None:
            diffs.append(float(np.abs(a - prev).mean()))
        prev = a
    d = np.array(diffs)
    med = float(np.median(d))
    spikes = [(round(i / 15.0, 2), round(float(v), 2)) for i, v in enumerate(d) if v > med * 3 + 6]
    trans_spans = [(6.0 - 0.4, 9.4 + 0.4), (13.2 - 0.4, 16.8 + 0.4), (20.8 - 0.4, 24.2 + 0.4)]
    isolated = [t for t, _ in spikes
                if 1.3 < t < 27.3 and not any(a <= t <= b for a, b in trans_spans)]
    report["flicker"] = dict(fps=15, median_diff=round(med, 2), p95=round(float(np.percentile(d, 95)), 2),
                             max_diff=round(float(d.max()), 2), spikes=spikes,
                             spike_count=len(spikes), spikes_in_body=isolated)

    # ---------------------------------------------------------- relief on the flag
    # Measured on a clean window: 100x100 fully inside the territory and fully
    # inside a light band, where the only thing that can move is the relief.
    def clean_window(plate, mask, size=50):
        cand = np.nonzero(mask & (plate > 200))
        for i in range(0, len(cand[0]), 400):
            y, x = cand[0][i], cand[1][i]
            if y < size or x < size or y > plate.shape[0] - size or x > plate.shape[1] - size:
                continue
            box = (slice(y - size, y + size), slice(x - size, x + size))
            if not mask[box].all() or plate[box].min() < 200:
                continue
            if base_g[box].std() < 5:
                continue
            return y, x, base_g[box], plate[box]
        return None

    base_g = np.asarray(Image.open(HERE / "anim_flag/plates/bare.png").convert("L")).astype(np.float32)
    rel = {}
    for year, name in ((1918, "POLAND"), (1945, "POLAND"), (1795, "RUSSIA"), (1939, "USSR")):
        pl = np.asarray(Image.open(HERE / f"anim_flag/plates/plate_{year}.png").convert("L")).astype(np.float32)
        ma = np.asarray(Image.open(HERE / f"anim_flag/plates/mask_{year}_{name}.png")) > 128
        ma = np.asarray(Image.fromarray((ma * 255).astype(np.uint8)).filter(
            ImageFilter.MinFilter(61))) > 128
        got = clean_window(pl, ma)
        if got:
            y, x, sb, sq = got
            slope = float(np.polyfit(sb.ravel(), sq.ravel(), 1)[0])
            corr = float(np.corrcoef(sb.ravel(), sq.ravel())[0, 1])
            rel[f"{year}_{name}"] = dict(window=[int(x), int(y), 100, 100],
                                         base_range=[int(sb.min()), int(sb.max())],
                                         flag_range=[int(sq.min()), int(sq.max())],
                                         slope=round(slope, 3), corr=round(corr, 3))
        else:
            rel[f"{year}_{name}"] = dict(window=None)
    report["relief"] = dict(**rel, param="flag multiplied by 1 - 0.20*(1-terrain) ⇒ max 20 % darkening")

    # ---------------------------------------------------------- labels: centre vs pole
    lay = json.loads((HERE / "anim_flag/labels.json").read_text())
    lab = {}
    for y, ls in lay.items():
        plate = np.asarray(Image.open(HERE / f"anim_flag/plates/plate_{y}.png").convert("L")).astype(np.float32)
        for l in ls:
            x0, y0, x1, y1 = [int(round(v * S)) for v in l["ink"]]
            sub = plate[y0:y1, x0:x1]
            bright = float((sub > 185).mean())
            dark = float((sub < 90).mean())
            lab[f"{y}_{l['name']}"] = dict(
                size=round(l["size"], 1), mode=l["mode"],
                offset_px=[round(l["center"][0] - l["pole"][0], 1),
                           round(l["center"][1] - l["pole"][1], 1)],
                inside=round(l["inside"], 3),
                ink_light_frac=round(bright, 3), ink_dark_frac=round(dark, 3),
                crosses_band=bool(bright > 0.12 and dark > 0.03))
    report["labels"] = lab

    # ---------------------------------------------------------- audio
    rep = json.loads((HERE / "anim_flag/audio/mix_report.json").read_text())
    report["audio"] = {k: rep[k] for k in ("voice", "line_durs", "speech_s", "speech_ratio",
                                           "lufs", "true_peak", "sfx")}

    (QC / "report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))

    print(json.dumps({k: v for k, v in report.items() if k not in ("labels",)}, indent=1,
                     ensure_ascii=False)[:3000])


if __name__ == "__main__":
    main()
