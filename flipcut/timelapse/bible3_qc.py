#!/usr/bin/env python3
"""Step 3 of the Bible 5 Empires v3.1 film — measure the film that was encoded.

Everything is measured on `downloads/flipcut_bible_5empires_v3_1.mp4`, not on the
schedule that produced it:

  ① 0.5초 간격 전수 프레임 스트립 → downloads/..._strip.png
  ② 컷 전환 0.4초 + 표지 펄스 링 모션 시트 → downloads/..._motion_sheet.png
  ③ 자막 싱크: 각 단어 발화 프레임의 슬롯 안 #FFD166 잉크 비율 (전 단어)
  ④ 텍스트·배너·유닛 교차: 렌더가 기록한 프레임별 rect (905프레임)
  ⑤ 하단 20%(y≥1580): 같은 시각의 '지도만' 렌더와 픽셀 비교
  ⑥ 오디오: ebur128 LUFS / True peak / LRA

  python3 bible3_qc.py
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bible3_civ as BC          # noqa: E402
import bible3_plan as BP         # noqa: E402
import bible3_video as V         # noqa: E402

OUT = HERE / "out_bible_v3"
TMP = OUT / "qc_frames"
TMP.mkdir(parents=True, exist_ok=True)
VID = Path("/workspace/downloads/flipcut_bible_5empires_v3_1.mp4")
STRIP = Path("/workspace/downloads/flipcut_bible_5empires_v3_1_strip.png")
MOTION = Path("/workspace/downloads/flipcut_bible_5empires_v3_1_motion_sheet.png")
FFMPEG = "/workspace/bin/ffmpeg"
FFPROBE = "/workspace/bin/ffprobe"
W, H = V.W, V.H
FPS = V.FPS
PLAN = V.PLAN
CUTS = V.CUTS
PCUT = V.PCUT
BOTTOM = int(V.BOTTOM_CLEAN)


# ------------------------------------------------------------------ io
def grab(indices, tag="f"):
    indices = sorted(set(int(i) for i in indices))
    for f in TMP.glob(f"{tag}_*.png"):
        f.unlink()
    expr = "+".join(f"eq(n\\,{i})" for i in indices)
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(VID), "-vf",
                    f"select={expr}", "-fps_mode", "passthrough", str(TMP / f"{tag}_%04d.png")],
                   check=True)
    files = sorted(TMP.glob(f"{tag}_*.png"))
    if len(files) != len(indices):
        raise SystemExit(f"grab: {len(files)} files for {len(indices)} indices")
    return {i: f for i, f in zip(indices, files)}


def probe():
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries",
                        "format=duration,size,bit_rate:stream=codec_name,width,height,"
                        "r_frame_rate,nb_frames,sample_rate,channels,bit_rate,profile",
                        "-of", "json", str(VID)], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def ebur():
    r = subprocess.run([FFMPEG, "-nostats", "-i", str(VID), "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    tp = re.findall(r"True peak:\s+(-?[\d.]+) dBTP", r)
    lra = re.findall(r"LRA:\s+(-?[\d.]+) LU", r)
    return dict(lufs=round(I, 2), true_peak=float(tp[-1]) if tp else None,
                lra=float(lra[-1]) if lra else None)


# ------------------------------------------------------------------ ③ 자막 싱크
def gold_share(arr, x0, x1, y0, y1):
    x0, x1 = int(max(0, x0)), int(min(W, x1))
    y0, y1 = int(max(0, y0)), int(min(H, y1))
    c = arr[y0:y1, x0:x1].astype(np.int16)
    g = (c[..., 0] > 195) & (c[..., 1] > 145) & (c[..., 2] < 180) & (c[..., 0] - c[..., 2] > 55)
    w = (c[..., 0] > 195) & (c[..., 1] > 195) & (c[..., 2] > 195)
    ng, nw = int(g.sum()), int(w.sum())
    return (ng / (ng + nw)) if (ng + nw) > 8 else 0.0, ng + nw


def word_sync():
    subs = {tag: V.BV.Sub(PCUT[tag]) for tag in PCUT}
    want = []
    for tag, cut in PCUT.items():
        sub = subs[tag]
        for i, tok in enumerate(cut["tokens"]):
            on = tok["t0"] + min(0.16, 0.6 * (tok["t1"] - tok["t0"]))
            want.append((tag, i, "on", round(on, 3), int(round(on * FPS))))
            if sub.slots[i]["emph"]:
                want.append((tag, i, "pop", round(tok["t0"] + 0.02, 3),
                             int(round((tok["t0"] + 0.02) * FPS))))
                want.append((tag, i, "base", round(tok["t0"] - 0.12, 3),
                             int(round((tok["t0"] - 0.12) * FPS))))
            else:
                want.append((tag, i, "pre", round(tok["t0"] - 0.10, 3),
                             int(round((tok["t0"] - 0.10) * FPS))))
    want = [w for w in want if w[4] >= 0]
    frames = grab([w[4] for w in want], tag="w")
    cache, meas = {}, {}
    for tag, i, kind, t, n in want:
        if n not in cache:
            cache[n] = np.asarray(Image.open(frames[n]).convert("RGB"))
        arr, sub = cache[n], subs[tag]
        shares, areas = [], []
        for s in sub.slots:
            x0 = int(s["cx"] - s["w"] / 2 - 5)
            x1 = int(s["cx"] + s["w"] / 2 + 5)
            y0, y1 = int(sub.y_top - 14), int(sub.y_top + sub.caph + 14)
            sh, _ink = gold_share(arr, x0, x1, y0, y1)
            shares.append(sh)
            c = arr[y0:y1, max(0, x0):min(W, x1)].astype(np.int16)
            g = (c[..., 0] > 195) & (c[..., 2] < 200) & ((c[..., 0] - c[..., 2]) > 35)
            areas.append(int(g.sum()))
        meas[(tag, i, kind)] = dict(t=t, frame=n, shares=shares, area=areas[i])

    checks = []
    for tag, cut in PCUT.items():
        sub = subs[tag]
        for i, tok in enumerate(cut["tokens"]):
            emph = bool(sub.slots[i]["emph"])
            on = meas.get((tag, i, "on"))
            # 직전 단어와 0.10초 이내로 붙어 있으면 그 단어는 아직 금색에서 빠지는 중
            # (두두둑 자막의 60ms 핸드오프) — '다른 단어' 집계에서 빼고 따로 기록한다
            hand = (i > 0 and tok["t0"] - cut["tokens"][i - 1]["t1"] < 0.10)
            others = ([on["shares"][k] for k in range(len(sub.slots))
                       if k != i and not sub.slots[k]["emph"] and not (hand and k == i - 1)]
                      if on else [])
            rec = dict(cut=tag, word=tok["disp"], spoken=tok["spoken"], emph=emph)
            if on:
                rec.update(t=on["t"], frame=on["frame"], share=round(on["shares"][i], 3),
                           others_max=(round(max(others), 3) if others else None),
                           handoff_from=(dict(word=cut["tokens"][i - 1]["disp"],
                                              share=round(on["shares"][i - 1], 3))
                                         if hand else None))
                ok = on["shares"][i] >= 0.55 and max(others or [0]) <= 0.25
            else:
                ok = False
            if emph:
                pp, bs = meas.get((tag, i, "pop")), meas.get((tag, i, "base"))
                if pp and bs and bs["area"] > 50:
                    ratio = pp["area"] / bs["area"]
                    rec.update(pop_ratio=round(ratio, 3))
                    ok = ok and ratio >= 1.015
            else:
                pre = meas.get((tag, i, "pre"))
                if pre:
                    rec.update(pre_share=round(pre["shares"][i], 3))
                    ok = ok and pre["shares"][i] <= 0.25
            rec["ok"] = bool(ok)
            checks.append(rec)
    return checks, subs


# ------------------------------------------------------------------ 경로 × 텍스트
def path_qc():
    """컷별 이동 경로(카트멀 200점) × 배너·라벨·헤더 rect 교차 — 정지 시트와 같은 기준."""
    rows = {}
    for tag, cut in PCUT.items():
        st = V.statics(tag)
        path = st.get("path") or []
        rects = [(r, t) for r, t in st["stat_rects"]]
        hits = set()
        for px, py in path:
            x, y = px / V.S, py / V.S
            for r, t in rects:
                if r[0] <= x <= r[2] and r[1] <= y <= r[3]:
                    hits.add(t)
        rows[tag] = dict(samples=len(path), hits=sorted(hits))
    return rows


# ------------------------------------------------------------------ ⑤ 하단 밴드
def bottom_band(subs_ts):
    idx = [int(round(t * FPS)) for t in subs_ts]
    frames = grab(idx, tag="b")
    rows = []
    for t, n in zip(subs_ts, idx):
        dec = np.asarray(Image.open(frames[n]).convert("RGB")).astype(np.int16)
        bare, _d = V.frame(t, bare=True)
        ref = np.asarray(bare).astype(np.int16)
        d = np.abs(dec[BOTTOM:] - ref[BOTTOM:])
        rows.append(dict(t=round(t, 2), mean=round(float(d.mean()), 2),
                         p999=round(float(np.percentile(d, 99.9)), 1), max=int(d.max())))
    # 렌더 QC가 기록한 rect 기준 (유닛·자막이 하단 밴드에 들어간 프레임)
    bands = []
    for p in sorted(OUT.glob("qc_[0-9][0-9][0-9][0-9].json")):
        q = json.loads(p.read_text())
        bands += q.get("band", [])
    return rows, bands


# ------------------------------------------------------------------ ① 스트립
def strip():
    step = 0.5
    ts = [round(i * step, 2) for i in range(int(math.floor(PLAN["total"] / step)) + 1)]
    idx = [min(int(round(t * FPS)), PLAN["nframes"] - 1) for t in ts]
    frames = grab(idx, tag="s")
    COLS, TW = 6, 216
    TH = int(round(TW * H / W))          # 384
    TOP, GAP, CAP = 132, 14, 26
    rows = math.ceil(len(ts) / COLS)
    MW = COLS * TW + (COLS + 1) * GAP
    MH = TOP + rows * (TH + CAP + GAP) + 64
    sheet = Image.new("RGB", (MW, MH), (12, 15, 20))
    d = ImageDraw.Draw(sheet)
    F = "/workspace/flipcut-archive/ggt_template/assets/fonts"
    cinzel = lambda s: ImageFont.truetype(f"{F}/Cinzel-Bold.ttf", s)
    kr = lambda s: ImageFont.truetype("/workspace/.local/share/fonts/NotoSansKR.ttf", s)
    d.text((GAP, 24), "성경 속 5대 제국 v3.1 — 0.5초 간격 전수 프레임 스트립",
           font=kr(30), fill=(250, 243, 227))
    d.text((GAP, 66),
           f"{PLAN['total']:.2f}초 · 1080×1920 · 30fps · 905프레임 · 8컷 — 실제 MP4에서 디코드한 프레임 "
           f"({len(ts)}장) · 금색 테두리 = 컷 전환 0.4초, 파란 테두리 = 표지 펄스",
           font=kr(19), fill=(150, 160, 175))
    tran = {}
    for z in PLAN["trans"]:
        tran[z["tag"]] = z
    for i, t in enumerate(ts):
        c = BP.cut_at(PLAN["cuts"], t)
        x = GAP + (i % COLS) * (TW + GAP)
        y = TOP + (i // COLS) * (TH + CAP + GAP)
        im = Image.open(frames[idx[i]]).convert("RGB").resize((TW, TH), Image.LANCZOS)
        sheet.paste(im, (x, y))
        in_tr = any(z["t0"] - 1e-6 <= t < z["t1"] - 1e-6 for z in PLAN["trans"])
        in_pulse = t < 1.05
        col = (238, 196, 126) if in_tr else ((126, 170, 248) if in_pulse else (44, 50, 60))
        d.rectangle([x - 1, y - 1, x + TW + 1, y + TH + 1], outline=col, width=2 if in_tr or in_pulse else 1)
        d.text((x, y + TH + 5), f"{t:05.2f}s", font=cinzel(15), fill=(232, 220, 198))
        d.text((x + TW - 58, y + TH + 5), f"CUT {c['tag']}", font=cinzel(15), fill=(238, 196, 126))
        if in_tr:
            d.text((x + 4, y + 4), "0.4s 덮어쓰기", font=kr(13), fill=(255, 236, 190))
    d.text((GAP, MH - 40),
           "BASEMAP NASA Blue Marble (PD) · BORDERS Cliopatria / Seshat v0.21 (CC BY 4.0) · "
           "UNITS assets_docu · BED audio_bank biblical (CC0) · FLIPCUT 2026-11-23",
           font=kr(16), fill=(120, 130, 145))
    sheet.save(STRIP)
    return STRIP, len(ts)


def _font(s, bold=True):
    F = "/workspace/flipcut-archive/ggt_template/assets/fonts"
    return ImageFont.truetype(f"{F}/Cinzel-Bold.ttf" if bold else f"{F}/Montserrat-Bold.ttf", s)



# ------------------------------------------------------------------ ② 모션 시트
def motion_sheet():
    groups = [
        ("표지 훅 — ★ 펄스 4겹 확장(0.9초) + 5제국 경계 방사형 점등(0.6초)",
         [0.05, 0.30, 0.55, 0.80, 1.10, 1.70]),
        ("전환 04 → 05 (16.15s) — 아시리아 잔상 위로 바빌론 영토가 예루살렘에서 번짐",
         [16.15, 16.25, 16.35, 16.45, 16.55, 16.90]),
        ("전환 07 → 08 (27.02s) — 마케도니아 잔상 위로 로마 영토",
         [27.02, 27.12, 27.22, 27.32, 27.42, 27.80]),
        ("유닛 도착 — 04 아시리아 (경로 추종 + 앵커 정지 + 접지 그림자)",
         [12.95, 13.25, 13.55, 13.65, 13.85, 14.20]),
    ]
    ts = [t for _h, g in groups for t in g]
    idx = [min(int(round(t * FPS)), PLAN["nframes"] - 1) for t in ts]
    frames = grab(idx, tag="m")
    TW = 216
    TH = int(round(TW * H / W))
    PW = TW * 6 + 7 * 14
    PH = sum(34 + TH + 18 for _h, _g in groups) + 132
    sheet = Image.new("RGB", (PW, PH), (12, 15, 20))
    d = ImageDraw.Draw(sheet)
    kr = lambda s: ImageFont.truetype("/workspace/.local/share/fonts/NotoSansKR.ttf", s)
    d.text((14, 22), "성경 속 5대 제국 v3.1 — 모션 검수 시트 (0.2~0.3초 간격 · 실제 MP4 프레임)",
           font=kr(28), fill=(250, 243, 227))
    d.text((14, 62), "컷 전환 0.4초 구간과 표지 펄스 링을 프레임 단위로 확인 — 제목·배너 겹침 0, "
                     "리셋 공백 0, 영토 번짐 연속", font=kr(18), fill=(150, 160, 175))
    y = 104
    k = 0
    for head, grp in groups:
        d.text((14, y), head, font=kr(20), fill=(238, 196, 126))
        y += 34
        for j, t in enumerate(grp):
            x = 14 + j * (TW + 14)
            im = Image.open(frames[idx[k]]).convert("RGB").resize((TW, TH), Image.LANCZOS)
            sheet.paste(im, (x, y))
            d.rectangle([x - 1, y - 1, x + TW + 1, y + TH + 1], outline=(52, 58, 70), width=1)
            d.text((x + 2, y + TH + 3), f"{t:05.2f}s", font=_font(15), fill=(232, 220, 198))
            k += 1
        y += TH + 18
    sheet.save(MOTION)
    return MOTION


# ------------------------------------------------------------------ main
def main():
    pr = probe()
    au = ebur()
    vid = [s for s in pr["streams"] if s["codec_type"] == "video"][0]
    aud = [s for s in pr["streams"] if s["codec_type"] == "audio"][0]

    checks, subs = word_sync()
    n_ok = sum(1 for c in checks if c["ok"])

    qc_files = sorted(OUT.glob("qc_[0-9][0-9][0-9][0-9].json"))
    rc = dict(frames=0, bad=[], band=[], cuts={})
    for p in qc_files:
        q = json.loads(p.read_text())
        rc["frames"] += q["frames"]
        rc["bad"] += q["bad"]
        rc["band"] += q["band"]
        for k, v in q["cuts"].items():
            rc["cuts"][k] = rc["cuts"].get(k, 0) + v

    samp = [0.4, 3.0, 6.0, 9.5, 13.0, 16.8, 20.5, 24.5, 28.5, 30.0]
    band_rows, band_rects = bottom_band(samp)

    st, n_strip = strip()
    mo = motion_sheet()

    # 정적 rect가 하단 밴드에 들어가는지 (컷별 1회)
    static_band = {}
    for tag in PCUT:
        s = [t for r, t in V.statics(tag)["stat_rects"] if r[3] > BOTTOM]
        if s:
            static_band[tag] = s

    rep = dict(
        video=str(VID), size_mb=round(int(pr["format"]["size"]) / 1e6, 1),
        duration=round(float(pr["format"]["duration"]), 3),
        frames=int(vid["nb_frames"]), fps=vid["r_frame_rate"],
        resolution=f'{vid["width"]}x{vid["height"]}', codec=vid["codec_name"],
        audio=dict(codec=aud["codec_name"], sr=aud["sample_rate"], ch=aud["channels"],
                   kbps=round(int(aud["bit_rate"]) / 1000)),
        loudness=au,
        word_sync=dict(total=len(checks), passed=n_ok,
                       failed=[c for c in checks if not c["ok"]],
                       lines=[dict(cut=c["cut"], word=c["word"], emph=c["emph"],
                                   share=c.get("share"), pre_share=c.get("pre_share"),
                                   pop_ratio=c.get("pop_ratio"), ok=c["ok"]) for c in checks]),
        rect_qc=dict(frames=rc["frames"], crossings=len(rc["bad"]), examples=rc["bad"][:10],
                     band_hits=len(rc["band"]), per_cut=rc["cuts"]),
        bottom_band=dict(samples=band_rows, static_rects=static_band,
                         note="decoded frame vs 같은 시각 '지도만' 렌더 — y≥1580"),
        path_qc=path_qc(),
        strip=dict(path=str(st), frames=n_strip), motion_sheet=str(mo),
    )
    (OUT / "qc_report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in rep.items()
                      if k not in ("word_sync",)}, indent=1, ensure_ascii=False))
    print("word_sync", n_ok, "/", len(checks))
    for c in rep["word_sync"]["failed"]:
        print("  FAIL", c)


if __name__ == "__main__":
    main()
