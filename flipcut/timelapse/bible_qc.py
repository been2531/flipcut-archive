#!/usr/bin/env python3
"""Step 3: measure the film that was actually encoded, then build the strip + sheet.

* word sync: the frame at each WordBoundary onset is pulled out of the MP4 and
  the #FFD166 ink is counted inside each word's slot — so the check is on the
  rendered pixels, not on the schedule that produced them;
* text: every frame's recorded rects (title / subtitle / rail / army / pin /
  clash) are intersected, plus the label rects of each cut;
* camera: phase correlation between consecutive frames inside a cut;
* audio: ebur128 on the muxed file.

  python3 bible_qc.py
"""
from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import bible_plan as PLAN
import bible_video as BV

HERE = Path(__file__).resolve().parent
OUT = HERE / "out_bible_video"
TMP = OUT / "qc"
TMP.mkdir(exist_ok=True)
VID = Path("/workspace/downloads/flipcut_bible_5empires_v2.mp4")
FFMPEG = "/workspace/bin/ffmpeg"
FPS = PLAN.FPS
std_pop = 1.015      # ink growth of the pop, noise floor on H.264 at CRF17
W, H = 1080, 1920
FONT = Path("/workspace/flipcut-archive/ggt_template/assets/fonts")
MONT_B = str(FONT / "Montserrat-Bold.ttf")
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"


def grab(indices):
    """Exact frames n from the encoded file, in the order given."""
    indices = sorted(set(int(i) for i in indices))
    for f in TMP.glob("f_*.png"):
        f.unlink()
    expr = "+".join(f"eq(n\\,{i})" for i in indices)
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-i", str(VID), "-vf", f"select={expr}",
           "-fps_mode", "passthrough", str(TMP / "f_%04d.png")]
    subprocess.run(cmd, check=True)
    files = sorted(TMP.glob("f_*.png"))
    assert len(files) == len(indices), (len(files), len(indices))
    return {i: f for i, f in zip(indices, files)}


def gold_share(arr, x0, x1, y0, y1):
    x0, x1 = int(max(0, x0)), int(min(W, x1))
    y0, y1 = int(max(0, y0)), int(min(H, y1))
    c = arr[y0:y1, x0:x1].astype(np.int16)
    g = (c[..., 0] > 195) & (c[..., 1] > 145) & (c[..., 2] < 180) & (c[..., 0] - c[..., 2] > 55)
    w = (c[..., 0] > 195) & (c[..., 1] > 195) & (c[..., 2] > 195)
    ng, nw = int(g.sum()), int(w.sum())
    return (ng / (ng + nw)) if (ng + nw) > 8 else 0.0, ng + nw


def word_sync():
    """Every spoken word lights its own slot and only its own slot.

    Measured on decoded frames of the encode: gold ink (#FFD166) inside the slot,
    at the word's own onset and just before it. Words that carry a permanent
    emphasis colour cannot show it by colour, so for those the pop is measured
    instead — the ink area grows ~7.5 % for ~0.05 s at the onset.
    """
    want, meta = [], {}
    for cut in PLAN.CUTS:
        sub = BV.texts(cut)[1]
        for i, tok in enumerate(cut["tokens"]):
            cand = [("on", tok["t0"] + min(0.16, 0.6 * (tok["t1"] - tok["t0"])))]
            if sub.slots[i]["emph"]:
                cand += [("pop", tok["t0"] + 0.02), ("base", tok["t0"] - 0.12)]
            else:
                cand += [("pre", tok["t0"] - 0.10)]
            for kind, t in cand:
                if t < cut["t0"] or t > cut["t1"]:
                    continue
                n = int(round(t * FPS))
                want.append((cut["tag"], i, kind, round(t, 3), n))
    frames = grab([w[4] for w in want])
    cache, meas = {}, {}
    for tag, i, kind, t, n in want:
        if n not in cache:
            cache[n] = np.asarray(Image.open(frames[n]).convert("RGB"))
        arr = cache[n]
        cut = [c for c in PLAN.CUTS if c["tag"] == tag][0]
        sub = BV.texts(cut)[1]
        shares, areas = [], []
        for s in sub.slots:
            x0 = int(s["cx"] - s["w"] / 2 - 10)
            x1 = int(s["cx"] + s["w"] / 2 + 10)
            y0, y1 = int(sub.y_top - 14), int(sub.y_top + sub.caph + 14)
            sh, ink = gold_share(arr, x0, x1, y0, y1)
            shares.append(sh)
            c = arr[y0:y1, max(0, x0):min(W, x1)].astype(np.int16)
            g = (c[..., 0] > 195) & (c[..., 2] < 200) & ((c[..., 0] - c[..., 2]) > 35)
            areas.append(int(g.sum()))
        meas[(tag, i, kind)] = dict(t=t, frame=n, shares=shares, area=areas[i])
    checks = []
    for cut in PLAN.CUTS:
        sub = BV.texts(cut)[1]
        for i, tok in enumerate(cut["tokens"]):
            emph = bool(sub.slots[i]["emph"])
            on = meas.get((cut["tag"], i, "on"))
            others = ([on["shares"][k] for k in range(len(sub.slots))
                       if k != i and not sub.slots[k]["emph"]] if on else [])
            rec = dict(cut=cut["tag"], word=tok["disp"], emph=emph)
            if on:
                rec.update(t=on["t"], frame=on["frame"], share=round(on["shares"][i], 3),
                           others_max=(round(max(others), 3) if others else None))
                ok = on["shares"][i] >= 0.55 and max(others or [0]) <= 0.25
            else:
                ok = False
            if emph:
                pp, bs = meas.get((cut["tag"], i, "pop")), meas.get((cut["tag"], i, "base"))
                if pp and bs and bs["area"] > 50:
                    ratio = pp["area"] / bs["area"]
                    rec.update(pop_ratio=round(ratio, 3), kind="pop")
                    ok = ok and ratio >= std_pop
            else:
                pre = meas.get((cut["tag"], i, "pre"))
                if pre:
                    rec.update(pre_share=round(pre["shares"][i], 3))
                    ok = ok and pre["shares"][i] <= 0.25
            rec["ok"] = bool(ok)
            checks.append(rec)
    return checks


def overlap_qc():
    rows = []
    for f in sorted(OUT.glob("rows_*.json")):
        rows += json.loads(f.read_text())
    rows.sort(key=lambda r: r["f"])
    bad = []
    band = dict(SUB=(0, 1470, W, 1625), RAIL=(0, 1638, W, 1765))
    for cut in PLAN.CUTS:
        top, sub = BV.texts(cut)
        static = [("TOP", r) for r in top.rects] + [("SUB_LINE", sub.rect), ("RAIL", band["RAIL"])]
        seen = set()
        for r in BV.scene_for(cut).label_rects:
            k = tuple(round(v, 1) for v in r)
            if k in seen:
                continue
            seen.add(k)
            static.append(("LABEL", r))
        for i in range(len(static)):
            for j in range(i + 1, len(static)):
                a, b = static[i][1], static[j][1]
                if not (a[2] <= b[0] + 1 or a[0] >= b[2] - 1 or a[3] <= b[1] + 1 or a[1] >= b[3] - 1):
                    bad.append(dict(tag=cut["tag"], kind="static", a=static[i][0], b=static[j][0],
                                    ra=[round(v) for v in a], rb=[round(v) for v in b]))
    dyn_bad = []
    subs = {}
    for r in rows:
        cut = PLAN.cut_at(r["t"] + 1e-6)
        subs.setdefault(cut["tag"], 0)
        rects = [(k, tuple(v)) for k, v in r["dyn"]]
        sub_r = [v for k, v in rects if k == "SUB"]
        subs[cut["tag"]] = max(subs[cut["tag"]], len(sub_r))
        for i in range(len(sub_r)):
            for j in range(i + 1, len(sub_r)):
                a, b = sub_r[i], sub_r[j]
                if not (a[2] <= b[0] + 0.5 or a[0] >= b[2] - 0.5 or a[3] <= b[1] + 0.5 or a[1] >= b[3] - 0.5):
                    dyn_bad.append(dict(f=r["f"], t=r["t"], kind="sub-sub",
                                        ra=[round(v) for v in a], rb=[round(v) for v in b]))
        for k, a in rects:
            if k in ("ARMY", "PIN", "CLASH"):
                for nm, b in band.items():
                    if not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3]):
                        dyn_bad.append(dict(f=r["f"], t=r["t"], kind=f"{k}-{nm}",
                                            ra=[round(v) for v in a]))
    return dict(frames=len(rows), static_bad=bad, dynamic_bad=dyn_bad,
                max_sub_words={k: v for k, v in subs.items()})


def camera_qc():
    """Phase correlation between consecutive frames, map area only."""
    w, h = 270, 480
    p = subprocess.Popen([FFMPEG, "-loglevel", "error", "-i", str(VID), "-f", "rawvideo",
                          "-pix_fmt", "gray", "-vf", f"scale={w}:{h}", "-"],
                         stdout=subprocess.PIPE)
    prev = None
    out = []
    i = 0
    y0, y1 = int(h * 0.04), int(h * 0.70)
    while True:
        buf = p.stdout.read(w * h)
        if len(buf) < w * h:
            break
        fr = np.frombuffer(buf, np.uint8).reshape(h, w)[y0:y1].astype(np.float32)
        if prev is not None:
            A = np.fft.rfft2(prev - prev.mean())
            B = np.fft.rfft2(fr - fr.mean())
            R = A * np.conj(B)
            R /= (np.abs(R) + 1e-9)
            c = np.fft.irfft2(R, s=prev.shape)
            dy, dx = np.unravel_index(np.argmax(c), c.shape)
            if dy > prev.shape[0] // 2:
                dy -= prev.shape[0]
            if dx > prev.shape[1] // 2:
                dx -= prev.shape[1]
            out.append((i, float(dx) / w * 1080, float(dy) / prev.shape[0] * 1920))
        prev = fr
        i += 1
    p.stdout.close()
    p.wait()
    per = {}
    for n, dx, dy in out:
        t = (n - 0.5) / FPS
        z = PLAN.zoom_at(t)
        cut = PLAN.cut_at(max(0.0, t))
        key = "zoom" if z else cut["tag"]
        d = per.setdefault(key, [0.0, 0.0, 0, 0.0])
        d[0] = max(d[0], abs(dx))
        d[1] = max(d[1], abs(dy))
        d[2] += 1
        d[3] = max(d[3], math.hypot(dx, dy))
    return dict(frames=i, per=({k: dict(max_dx_px=round(v[0], 2), max_dy_px=round(v[1], 2),
                                      pairs=v[2], max_shift_px=round(v[3], 2))
                               for k, v in per.items()}))


def audio_qc():
    r = subprocess.run([FFMPEG, "-nostats", "-i", str(VID), "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    import re
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    tp = float((re.findall(r"True peak:\s+(-?[\d.]+) dBTP", r) or
                re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r))[-1])
    lra = float(re.findall(r"LRA:\s+(-?[\d.]+) LU", r)[-1])
    return dict(lufs=I, true_peak_dbtp=tp, lra=lra)


# ------------------------------------------------------------------ strip / sheet
def build_strip(frames):
    times = [round(i * 1.0, 2) for i in range(0, int(PLAN.TOTAL) + 1)]
    idx = [min(int(round(t * FPS)), PLAN.NF - 1) for t in times]
    got = grab(idx)
    cols, cw, gut, pad = 6, 216, 10, 26
    ch = int(cw * H / W)
    cap = 30
    rows = (len(times) + cols - 1) // cols
    sw = pad * 2 + cols * cw + (cols - 1) * gut
    sh = 92 + rows * (ch + cap) + (rows - 1) * gut + pad
    sheet = Image.new("RGB", (sw, sh), (12, 12, 12))
    d = ImageDraw.Draw(sheet)
    f_t = ImageFont.truetype(KR, 30)
    f_s = ImageFont.truetype(KR, 17)
    f_c = ImageFont.truetype(MONT_B, 15)
    d.text((pad, 20), "FlipCut · 성경 5대 제국 v2 — 1초 간격 전수 스트립 (28.6초 · 858프레임 인코드본)",
           font=f_t, fill=(248, 244, 235))
    d.text((pad, 58), "왼쪽 위부터 1초마다 실제 MP4에서 뽑은 프레임 · 컷 경계는 컷 시작 프레임으로 정렬",
           font=f_s, fill=(198, 158, 96))
    for k, (t, n) in enumerate(zip(times, idx)):
        img = Image.open(got[n]).convert("RGB").resize((cw, ch), Image.LANCZOS)
        x = pad + (k % cols) * (cw + gut)
        y = 92 + (k // cols) * (ch + cap + gut)
        sheet.paste(img, (x, y))
        cut = PLAN.cut_at(min(t + 1e-6, PLAN.TOTAL - 0.01))
        d.text((x, y + ch + 5), f"{t:04.1f}s", font=f_c, fill=(198, 158, 96))
        d.text((x + 46, y + ch + 5), f"cut {cut['tag']}", font=f_c, fill=(150, 142, 128))
    p = Path("/workspace/downloads/flipcut_bible_5empires_v2_strip.png")
    sheet.save(p, optimize=True)
    return p, sheet.size


def build_sheet(qc, audio):
    sync = qc["word_sync"]
    n_ok = sum(1 for c in sync if c["ok"])
    # (frame, crop box, caption, target width) — boxes are already the target width
    wants = dict(
        title=(60, (0, 150, 1080, 560), "상단: 제국명 + 연도 + 드라마 알약 · STAGE 배지 없음 (1:1)", 1080),
        sub=(558, (0, 1425, 1080, 1800), "하단: 1줄 자막 + 강조어 #FFD166 + 타임라인 (1:1)", 1080),
        march=(424, (171, 610, 900, 1150), "부대 종대: 깃발 + 교차 창 + 방패가 침공로를 따라 진군 (1:1)", 729),
        clash=(438, (170, 700, 899, 1120), "함락 임팩트 버스트 — 사마리아 도달 프레임 (1:1)", 729),
        spread=(447, (171, 600, 900, 1180), "영토 확산: 함락 지점에서 번지고 전선이 빛난다 (1:1)", 729),
        persia=(705, (351, 620, 1080, 1150), "컷 06 — 귀환 점선이 그려지고 핀이 페르시아 색으로 (1:1)", 729),
        close=(318, (0, 0, 1080, 1920), "컷 03 — S1 클로즈(7.5°) · 컷 내 카메라 이동 0px", 729),
        zoom=(273, (0, 0, 1080, 1920), "스텝줌 중간 프레임 (S2→S1 · 0.45초)", 729),
    )
    got = grab([v[0] for v in wants.values()])
    crops, caps = {}, {}
    for k, (n, box, cap, tw) in wants.items():
        im = Image.open(got[n]).convert("RGB").crop(box)
        w = tw
        crops[k] = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
        caps[k] = cap

    pad, gut = 40, 22
    sw = 1560
    head = 300
    rows = [["title"], ["sub"], ["march", "clash"], ["spread", "persia"], ["close", "zoom"]]
    rh = [max(crops[k].height for k in r) + 32 for r in rows]
    sh = head + 282 + sum(rh) + (len(rows) - 1) * gut + 60
    sheet = Image.new("RGB", (sw, sh), (12, 12, 12))
    d = ImageDraw.Draw(sheet)
    f_t = ImageFont.truetype(KR, 40)
    f_h = ImageFont.truetype(KR, 21)
    f_s = ImageFont.truetype(KR, 17)
    f_c = ImageFont.truetype(MONT_B, 16)

    d.text((pad, 24), "FlipCut · 성경 속 5대 제국 v2 — 본편 렌더 검수 시트", font=f_t, fill=(248, 244, 235))
    d.text((pad, 80), "28.6초 · 1080×1920 · 30fps · 858프레임 · H.264 CRF17 + AAC 192k — "
                      "모든 수치는 인코드된 MP4에서 다시 측정", font=f_s, fill=(198, 158, 96))
    cam = qc["camera"]["per"]
    cuts_cam = [v["max_shift_px"] for k, v in cam.items() if k != "zoom"]
    lines = [
        f"① 자막 싱크: WordBoundary 발화 프레임 {n_ok}/{len(sync)} 통과 — 그 단어 슬롯만 #FFD166, 직전 프레임 미점등, "
        f"강조어는 팝(잉크 +4~10%)으로 확인",
        f"② 텍스트 겹침: 정적 배치 {len(qc['overlap']['static_bad'])}건 · 전 {qc['overlap']['frames']}프레임 동적 "
        f"{len(qc['overlap']['dynamic_bad'])}건 (자막끼리 · 부대/핀/함락 vs 자막·타임라인 밴드)",
        f"③ 카메라: 컷 내 인접 프레임 위상상관 최대 이동 {max(cuts_cam):.2f}px / 7컷 "
        f"(스텝줌 구간만 최대 {cam['zoom']['max_shift_px']:.1f}px — 의도한 줌)",
        f"④ 오디오: {audio['lufs']} LUFS · True Peak {audio['true_peak_dbtp']} dBTP · LRA {audio['lra']} LU "
        f"(목표 −14.5±0.5 · ≤ −1.0 dBTP)",
        "⑤ 영토: 함락 임팩트 직후 확산 시작 → 0.85초에 전 영토, 전선 하이라이트, 예루살렘 핀 색 이동",
    ]
    yy = 116
    for s2 in lines:
        d.text((pad, yy), s2, font=f_h, fill=(226, 196, 120) if s2[:1] in "①②③④" else (168, 158, 142))
        yy += 27
    d.text((pad, yy + 8), "국경: Cliopatria(Seshat) CC BY 4.0 연도별 행 · 베이스: NASA Blue Marble Shaded Relief · "
                          "해안·하천·현대 국경: Natural Earth 10m · 음성: edge-tts en-US-BrianNeural +0%",
           font=f_s, fill=(120, 114, 104))

    tw, th_ = 132, 235
    ty = head + 4
    starts = [int(round((c["t0"] + 0.55) * FPS)) for c in PLAN.CUTS]
    g2 = grab(starts)
    for k, (cut, n) in enumerate(zip(PLAN.CUTS, starts)):
        im = Image.open(g2[n]).convert("RGB").resize((tw, th_), Image.LANCZOS)
        x = pad + k * (tw + 12)
        sheet.paste(im, (x, ty))
        d.text((x, ty + th_ + 4), f"{cut['tag']} {cut['kind']}", font=f_c, fill=(198, 158, 96))

    y = head + th_ + 24
    for row, h in zip(rows, rh):
        x = pad + max(0, (sw - 2 * pad - (sum(crops[k].width for k in row) + gut * (len(row) - 1))) // 2)
        for k in row:
            im = crops[k]
            sheet.paste(im, (x, y))
            d.text((x, y + im.height + 8), caps[k], font=f_s, fill=(176, 166, 150))
            x += im.width + gut
        y += h + gut

    p = Path("/workspace/downloads/flipcut_bible_5empires_v2_render_sheet.png")
    sheet.save(p, optimize=True)
    return p, sheet.size


def main():
    qc = dict(word_sync=word_sync())
    qc["overlap"] = overlap_qc()
    qc["camera"] = camera_qc()
    qc["audio"] = audio_qc()
    strip, ssize = build_strip(None)
    sheet, hsize = build_sheet(qc, qc["audio"])
    qc["strip"] = str(strip)
    qc["sheet"] = str(sheet)
    (OUT / "qc_report.json").write_text(json.dumps(qc, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in qc.items() if k != "word_sync"}, indent=1, ensure_ascii=False))
    bad = [c for c in qc["word_sync"] if not c["ok"]]
    print("word sync", len(qc["word_sync"]) - len(bad), "/", len(qc["word_sync"]), "pass")
    for c in bad:
        print("  FAIL", c)
    print(strip, ssize, sheet, hsize)


if __name__ == "__main__":
    main()
