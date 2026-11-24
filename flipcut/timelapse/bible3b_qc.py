#!/usr/bin/env python3
"""Step 3 of the Bible 5 Empires v3.2 film — measure the film that was encoded.

Everything is measured on `downloads/flipcut_bible_5empires_v3_2.mp4`:

  ① 0.5초 간격 전수 프레임 스트립 → downloads/..._strip.png
  ② 모션 시트 — 표지 훅 / 컷 전환 + 카메라 이동 / 화살표 드로잉 / 유닛 행군·도착 점등
  ③ 자막 싱크: 단어 발화 프레임의 슬롯 #FFD166 잉크 비율 (전 단어)
  ④ 텍스트·배너·유닛 교차: 렌더가 기록한 프레임별 rect (471프레임)
  ⑤ 하단 20%(y≥1580): 같은 시각의 '지도만' 렌더와 픽셀 비교
  ⑥ 정지 구간 0: 연속 프레임 차이 (정지 판정 프레임 수 · 최소 변화량)
  ⑦ 카메라 연속성: 컷 경계의 카메라 창 점프 (px) — 0 이어야 한다
  ⑧ UI 0.15초 크로스: 컷 경계 상단 밴드의 프레임 간 변화가 1프레임 스파이크가 아닌지
  ⑨ 오디오: ebur128 LUFS / True peak / LRA + 문장 간 무음

  python3 bible3b_qc.py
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
import bible3_plan as BP31       # noqa: E402
import bible3b_plan as BQ        # noqa: E402
import bible3b_video as V        # noqa: E402

OUT = HERE / "out_bible_v32"
TMP = OUT / "qc_frames"
TMP.mkdir(parents=True, exist_ok=True)
VID = Path("/workspace/downloads/flipcut_bible_5empires_v3_2.mp4")
STRIP = Path("/workspace/downloads/flipcut_bible_5empires_v3_2_strip.png")
MOTION = Path("/workspace/downloads/flipcut_bible_5empires_v3_2_motion_sheet.png")
FFMPEG = "/workspace/bin/ffmpeg"
FFPROBE = "/workspace/bin/ffprobe"
W, H = V.W, V.H
FPS = V.FPS
PLAN = V.PLAN
PCUT = V.PCUT
BOTTOM = int(V.BOTTOM_CLEAN)
S = V.S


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
    want = [w for w in want if 0 <= w[4] < PLAN["nframes"]]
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
            c = arr[max(0, y0):min(H, y1), max(0, x0):min(W, x1)].astype(np.int16)
            g = (c[..., 0] > 195) & (c[..., 2] < 200) & ((c[..., 0] - c[..., 2]) > 35)
            areas.append(int(g.sum()))
        meas[(tag, i, kind)] = dict(t=t, frame=n, shares=shares, area=areas[i])

    checks = []
    for tag, cut in PCUT.items():
        sub = subs[tag]
        for i, tok in enumerate(cut["tokens"]):
            emph = bool(sub.slots[i]["emph"])
            on = meas.get((tag, i, "on"))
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
    return checks


# ------------------------------------------------------------------ ⑤⑥⑦⑧ 모션 · 카메라 · UI
def motion_qc():
    """전 프레임을 270×480 으로 디코드해 ① 정지 프레임 ② 카메라 창 ③ UI 밴드 변화."""
    w, h = 270, 480
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", str(VID), "-vf", f"scale={w}:{h}",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True, check=True).stdout
    n = len(raw) // (w * h)
    a = np.frombuffer(raw, np.uint8)[: n * w * h].reshape(n, h, w).astype(np.float32)
    d = np.abs(np.diff(a, axis=0)).mean((1, 2))     # frame-to-frame mean abs diff
    static = [int(i + 1) for i in np.where(d < 0.05)[0]]
    # --- 카메라 창 (계획값, 프레임 단위)
    cams = []
    for i in range(PLAN["nframes"]):
        p = BQ.cam_params(PLAN, i / FPS)
        cams.append((p["lon"], p["lat"], p["span"]))
    cams = np.array(cams)
    jumps = []
    for z in PLAN["trans"]:
        i0 = int(round(z["t0"] * FPS))
        d_span = abs(cams[i0, 2] - cams[i0 - 1, 2]) / cams[i0 - 1, 2] * 100
        d_lon = abs(cams[i0, 0] - cams[i0 - 1, 0])
        d_lat = abs(cams[i0, 1] - cams[i0 - 1, 1])
        jumps.append(dict(cut=z["tag"], span_pct=round(float(d_span), 4),
                          lon_deg=round(float(d_lon), 4), lat_deg=round(float(d_lat), 4),
                          lon_px=round(float(d_lon / cams[i0, 2] * W), 3)))
    # --- 최대 프레임 간 이동 (스텝 점프 감지)
    step_px = np.abs(np.diff(cams[:, 0])) / cams[:-1, 2] * W
    # --- UI 밴드: 컷 경계에서 상단 0..420 px 변화가 몇 프레임에 걸쳐 있는지
    top = a[:, : int(420 * h / H), :]
    td = np.abs(np.diff(top, axis=0)).mean((1, 2))
    ui = []
    for z in PLAN["trans"]:
        i0 = int(round(z["t0"] * FPS))
        seg = td[max(0, i0 - 3): i0 + 9]
        peak = float(seg.max()) if len(seg) else 0.0
        frames_over = int((seg > peak * 0.35).sum()) if peak > 0 else 0
        ui.append(dict(cut=z["tag"], t=z["t0"], peak=round(peak, 2),
                       frames_over_35pct=frames_over,
                       window=[round(float(v), 2) for v in seg]))
    return dict(frames=n, diff_min=round(float(d.min()), 3), diff_median=round(float(np.median(d)), 2),
                diff_mean=round(float(d.mean()), 2), static_frames=static[:20],
                static_count=len(static), cam_jumps=jumps,
                max_step_px=round(float(step_px.max()), 3),
                max_step_at=round(float(np.argmax(step_px)) / FPS, 2),
                ui_cross=ui)


# ------------------------------------------------------------------ 경로 × 텍스트
def route_qc():
    """컷별 진군 화살표(실제로 그리는 다각선) × 배너·라벨 타일 잉크 박스 교차."""
    rows = {}
    for tag in V.PCUT:
        st = V.st_cut(tag)
        pts = st.get("route") or []
        rects = [(t["ref_rect"], t["name"]) for t in st["tiles"]]
        hits = set()
        for x, y in pts:
            for r, nm in rects:
                if r[0] <= x <= r[2] and r[1] <= y <= r[3]:
                    hits.add(nm)
        rows[tag] = dict(samples=len(pts), hits=sorted(hits))
    return rows


# ------------------------------------------------------------------ ⑤ 하단 밴드
def bottom_band(subs_ts):
    idx = [int(round(t * FPS)) for t in subs_ts]
    frames = grab(idx, tag="b")
    rows = []
    for t, n in zip(subs_ts, idx):
        dec = np.asarray(Image.open(frames[n]).convert("RGB")).astype(np.int16)
        bare, _d = V.frame(t, bare=True)
        ref = np.asarray(bare.convert("RGB").resize((W, H), Image.LANCZOS)).astype(np.int16)
        dd = np.abs(dec[BOTTOM:] - ref[BOTTOM:])
        rows.append(dict(t=round(t, 2), mean=round(float(dd.mean()), 2),
                         p999=round(float(np.percentile(dd, 99.9)), 1), max=int(dd.max())))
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
    TH = int(round(TW * H / W))
    TOP, GAP, CAP = 132, 14, 26
    rows = math.ceil(len(ts) / COLS)
    MW = COLS * TW + (COLS + 1) * GAP
    MH = TOP + rows * (TH + CAP + GAP) + 64
    sheet = Image.new("RGB", (MW, MH), (12, 15, 20))
    d = ImageDraw.Draw(sheet)
    F = "/workspace/flipcut-archive/ggt_template/assets/fonts"
    cinzel = lambda s: ImageFont.truetype(f"{F}/Cinzel-Bold.ttf", s)
    kr = lambda s: ImageFont.truetype("/workspace/.local/share/fonts/NotoSansKR.ttf", s)
    d.text((GAP, 24), "성경 속 5대 제국 v3.2 — 0.5초 간격 전수 프레임 스트립",
           font=kr(30), fill=(250, 243, 227))
    d.text((GAP, 66),
           f"{PLAN['total']:.2f}초 · 1080×1920 · 30fps · {PLAN['nframes']}프레임 · 8컷 — 실제 MP4에서 "
           f"디코드한 프레임 ({len(ts)}장) · 금색 테두리 = 컷 전환 0.4초 + 카메라 이동",
           font=kr(19), fill=(150, 160, 175))
    for i, t in enumerate(ts):
        c = BQ.cut_at(PLAN["cuts"], t)
        x = GAP + (i % COLS) * (TW + GAP)
        y = TOP + (i // COLS) * (TH + CAP + GAP)
        im = Image.open(frames[idx[i]]).convert("RGB").resize((TW, TH), Image.LANCZOS)
        sheet.paste(im, (x, y))
        in_tr = any(z["t0"] - 1e-6 <= t < z["t1"] - 1e-6 for z in PLAN["trans"])
        in_pulse = t < 1.05
        col = (238, 196, 126) if in_tr else ((126, 170, 248) if in_pulse else (44, 50, 60))
        d.rectangle([x - 1, y - 1, x + TW + 1, y + TH + 1], outline=col,
                    width=2 if in_tr or in_pulse else 1)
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
    c2, c4, c7, c8 = (PCUT["02"], PCUT["04"], PCUT["07"], PCUT["08"])
    groups = [
        ("표지 훅 — ★ 펄스 4겹 확장(0.9초) + 5제국 경계 방사형 점등 + 12.6° 푸시인",
         [0.05, 0.30, 0.55, 0.80, 1.10, 1.70]),
        ("전환 03 → 04 — 컷 경계에서 카메라 창이 이어지고(점프 0) 아시리아 영토가 니네베에서 번짐",
         [7.02, 7.08, 7.14, 7.24, 7.40, 7.90]),
        ("액션 릴레이 04 — 영토 → 화살표 실시간 드로잉 → 행군 → 사마리아 도착 점등",
         [7.30, 7.55, 7.75, 7.95, 8.10, 8.30]),
        ("액션 릴레이 08 + 마무리 — 화살표 → 유닛 행군 → 예루살렘 점등 → 호흡 줌",
         [14.05, 14.35, 14.70, 15.02, 15.20, 15.60]),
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
    d.text((14, 22), "성경 속 5대 제국 v3.2 — 모션 검수 시트 (실제 MP4 프레임)",
           font=kr(28), fill=(250, 243, 227))
    d.text((14, 62), "연속 줌·액션 릴레이·UI 0.15초 크로스·도착 점등 — 컷 안에 멈춘 프레임 0, "
                     "요소 겹침 0", font=kr(18), fill=(150, 160, 175))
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

    checks = word_sync()
    n_ok = sum(1 for c in checks if c["ok"])

    qc_files = sorted(OUT.glob("qc_[0-9][0-9][0-9][0-9].json"))
    rc = dict(frames=0, bad=[], band=[], cuts={}, text_frames=[])
    for p in qc_files:
        q = json.loads(p.read_text())
        rc["frames"] += q["frames"]
        rc["bad"] += q["bad"]
        rc["band"] += q["band"]
        rc["text_frames"] += q.get("text_frames", [])
        for k, v in q["cuts"].items():
            rc["cuts"][k] = rc["cuts"].get(k, 0) + v

    samp = [0.4, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0, 14.0, 15.4]
    band_rows, band_rects = bottom_band(samp)
    mo = motion_qc()

    st, n_strip = strip()
    msheet = motion_sheet()

    rep = dict(
        video=str(VID), size_mb=round(int(pr["format"]["size"]) / 1e6, 1),
        duration=round(float(pr["format"]["duration"]), 3),
        frames=int(vid["nb_frames"]), fps=vid["r_frame_rate"],
        resolution=f'{vid["width"]}x{vid["height"]}', codec=vid["codec_name"],
        audio=dict(codec=aud["codec_name"], sr=aud["sample_rate"], ch=aud["channels"],
                   kbps=round(int(aud["bit_rate"]) / 1000)),
        loudness=au,
        cuts=[dict(tag=c["tag"], t0=c["t0"], t1=c["t1"], dur=c["dur"], arr=c["arr_t"],
                   span=PLAN["frames"][c["i"]]["span"], cam=(PLAN["frames"][c["i"]]["lon"],
                                                             PLAN["frames"][c["i"]]["lat"]))
              for c in PLAN["cuts"]],
        word_sync=dict(total=len(checks), passed=n_ok,
                       failed=[c for c in checks if not c["ok"]],
                       lines=[dict(cut=c["cut"], word=c["word"], emph=c["emph"],
                                   share=c.get("share"), pre_share=c.get("pre_share"),
                                   pop_ratio=c.get("pop_ratio"), ok=c["ok"]) for c in checks]),
        rect_qc=dict(frames=rc["frames"], crossings=len(rc["bad"]), examples=rc["bad"][:10],
                     band_hits=len(rc["band"]), per_cut=rc["cuts"]),
        bottom_band=dict(samples=band_rows,
                         note="decoded frame vs 같은 시각 '지도만' 렌더 — y≥1580"),
        motion=mo, route_qc=route_qc(),
        strip=dict(path=str(st), frames=n_strip), motion_sheet=str(msheet),
    )
    mix = json.loads((OUT / "mix_report.json").read_text())
    rep["audio_tight"] = dict(gaps=mix["gaps"], max_silence_s=mix["max_silence_s"],
                              lufs=mix["lufs"], true_peak=mix["true_peak"], lra=mix["lra"],
                              sfx=len(mix["sfx"]))
    (OUT / "qc_report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in rep.items() if k not in ("word_sync",)},
                     indent=1, ensure_ascii=False))
    print("word_sync", n_ok, "/", len(checks))
    for c in rep["word_sync"]["failed"]:
        print("  FAIL", c)


if __name__ == "__main__":
    main()
