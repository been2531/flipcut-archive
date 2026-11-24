#!/usr/bin/env python3
"""Bible 5 Empires v3.2 — clock + continuous camera path (picture and audio read this).

v3.2 keeps the v3.1 narration takes (`out_bible_video/tts3.json`, byte-identical) and
rebuilds only the time base above them:

  · 문장 간 무음 0.05초 — each cut starts where the previous narration's last audible
    sample ends (+0.05 s). Measured from the actual WAV, not from a nominal tail.
  · 컷별 맞춤 프레이밍 — a camera keyframe per cut (span in degrees of longitude,
    centre lon/lat), derived from the empire's own geometry.
  · 연속 줌 — at a cut boundary the camera window is *identical* on both sides, then
    smoothsteps to the next keyframe inside the cut (no step change, ever).
  · 상시 호흡 — a global 1.8 % breathing zoom + a couple of pixels of drift on top of
    the move, so no interval of the film is a still image.

  python3 bible3b_plan.py          # print the clock, the framing table and the windows
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TTS = json.loads((HERE / "out_bible_video" / "tts3.json").read_text())

FPS = 30
GAP = 0.05                 # 문장 사이 무음 (실측 목표)
TAIL = 0.55                # 마지막 컷 여운 (페이드아웃)
WORD_DELAY = 0.055         # v2/v3.1 실측: WordBoundary 클럭이 디코드보다 55 ms 앞선다
AUD_THR_DB = -42.0         # 무음 판정 임계 (peak 기준 상대)

# ---- camera ---------------------------------------------------------------
CW, CH = 1620, 2880        # 작업 캔버스 (1080×1920 × 1.5)
ANCHOR_Y = 0.485           # 프레임 중심이 아니라 살짝 위: 헤더·자막 사이의 시각 중심
CAM_MOVE = 0.55            # 컷 앞 55%에서 키프레임 이동 완료
BREATH_AMP = 0.018         # ±1.8% 호흡 줌
BREATH_T = 2.10
DRIFT = (2.2, 1.5)         # px (1080 기준) — 정지 화면이 생기지 않게

# 컷별 프레이밍: (span°E, 중심 경도, 중심 위도)
#   bbox 는 bible3_civ.CUTS 의 영토 형상 실측(아래 FRAME_NOTE 참조)
FRAMES = {
    "01": dict(span=12.6, lon=35.21, lat=31.95),   # 표지 — 예루살렘 + 5제국 경계 팬
    "02": dict(span=11.8, lon=33.00, lat=29.30),   # 이집트 — 나일 ~ 가나안
    "03": dict(span=11.0, lon=35.30, lat=32.10),   # 이스라엘·유다
    "04": dict(span=15.2, lon=40.00, lat=34.40),   # 아시리아
    "05": dict(span=16.6, lon=40.40, lat=33.40),   # 바빌론
    "06": dict(span=19.6, lon=38.50, lat=33.20),   # 페르시아
    "07": dict(span=21.4, lon=34.00, lat=35.60),   # 마케도니아
    "08": dict(span=24.0, lon=36.50, lat=34.40),   # 로마 — v3.1 의 S2 광역과 같은 크기
}

# relay fractions (of the cut) — 영토 번짐 → 화살표 → 행군 → 도착 → 여운
RELAY = dict(spread=0.20, arrow=(0.16, 0.55), march=0.20, arr=0.62, hold=0.62)


# ------------------------------------------------------------------ audio extents
_EXT: dict = {}


def aud_extent(mp3) -> dict:
    """mp3 의 실제 들리는 구간 (앞/뒤 무음 포함) — 초, mp3 시작 기준."""
    key = str(mp3)
    if key in _EXT:
        return _EXT[key]
    import soundfile as sf
    p = Path(mp3).with_suffix(".wav")
    x, sr = sf.read(p)
    if x.ndim > 1:
        x = x.mean(1)
    a = np.abs(x)
    thr = 10 ** (AUD_THR_DB / 20.0) * float(a.max() or 1.0)
    idx = np.where(a > thr)[0]
    rec = dict(start=round(float(idx[0]) / sr, 4) if len(idx) else 0.0,
               end=round(float(idx[-1]) / sr, 4) if len(idx) else float(len(x)) / sr,
               length=round(len(x) / sr, 4), sr=sr)
    _EXT[key] = rec
    return rec


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


# ------------------------------------------------------------------ build
SPEC_ARR = {"02": 0.62, "03": 0.64, "04": 0.62, "05": 0.62, "06": 0.62, "07": 0.62,
            "08": 0.62}


def build(sub_tokens):
    """sub_tokens: BC.CUTS[i]['sub'] — [(display, gold), …] 그대로."""
    tags = [f"{i:02d}" for i in range(1, len(TTS) + 1)]
    groups_spec = [None, None, None, None, None, None, None, None]
    groups_spec[0] = [1, 1, 1, 1, 2, 1]        # "1,500" ← fifteen hundred

    # 1) 문장 배치 — 앞 문장의 마지막 들리는 샘플 + GAP 뒤에 다음 문장이 들린다
    line_t0, t = [], 0.0
    for i, rec in enumerate(TTS):
        ext = aud_extent(rec["mp3"])
        if i == 0:
            line_t0.append(0.0)
        else:
            prev = aud_extent(TTS[i - 1]["mp3"])
            prev_end = line_t0[i - 1] + prev["end"]
            line_t0.append(round(prev_end + GAP - ext["start"], 4))

    cuts = []
    for i, (tag, rec) in enumerate(zip(tags, TTS)):
        ext = aud_extent(rec["mp3"])
        t0 = line_t0[i]
        t1 = (line_t0[i + 1] if i + 1 < len(TTS) else round(t0 + ext["end"] + TAIL, 4))
        dur = round(t1 - t0, 4)
        groups = groups_spec[i] or [1] * len(sub_tokens[i])
        if sum(groups) != len(rec["words"]):
            raise SystemExit(f"cut {tag}: tokens cover {sum(groups)} of {len(rec['words'])} words")
        c = dict(tag=tag, i=i, t0=round(t0, 4), dur=dur, t1=round(t1, 4),
                 line_t0=round(t0 + ext["start"] - ext["start"], 4),   # = t0
                 aud0=round(t0 + ext["start"], 4), aud1=round(t0 + ext["end"], 4),
                 speech_end=round(t0 + ext["end"], 4), text=rec["text"], words=rec["words"])
        c["line_t0"] = round(t0, 4)
        k, toks = 0, []
        for (disp, emph), n in zip(sub_tokens[i], groups):
            w0 = rec["words"][k]
            w1 = rec["words"][min(k + n, len(rec["words"])) - 1]
            toks.append(dict(disp=disp, emph=emph, n=n,
                             t0=round(c["line_t0"] + w0["t"] + WORD_DELAY, 4),
                             t1=round(c["line_t0"] + w1["t"] + w1["d"] + WORD_DELAY, 4),
                             spoken=[w["text"] for w in rec["words"][k:k + n]]))
            k += n
        c["tokens"] = toks
        c["sub"] = [(d, e) for d, e in sub_tokens[i]]
        # relay
        arr_f = SPEC_ARR.get(tag)
        arr = round(t0 + max(0.62, min(1.30, RELAY["arr"] * dur)), 4) if arr_f else None
        c["arr_t"] = arr
        c["relay"] = dict(
            spread=(round(t0, 4), round(t0 + min(0.34, RELAY["spread"] * dur), 4)),
            arrow=(round(t0 + RELAY["arrow"][0] * dur, 4), round(t0 + RELAY["arrow"][1] * dur, 4)),
            march=(round(t0 + RELAY["march"] * dur, 4), arr),
            light=arr,
            hold=(arr, round(t1, 4)) if arr else (round(t0, 4), round(t1, 4)))
        cuts.append(c)

    total = round(cuts[-1]["t1"], 4)
    frames = [FRAMES[c["tag"]] for c in cuts]
    trans = [dict(t0=cuts[i]["t0"], t1=round(cuts[i]["t0"] + 0.40, 4),
                  prev=cuts[i - 1]["tag"], tag=cuts[i]["tag"]) for i in range(1, len(cuts))]
    return dict(cuts=cuts, total=total, nframes=int(round(total * FPS)), fps=FPS,
                trans=trans, frames=frames, cam_move=CAM_MOVE,
                breath=dict(amp=BREATH_AMP, period=BREATH_T), gap=GAP, tail=TAIL)


def cut_at(cuts, t):
    for c in cuts:
        if c["t0"] <= t < c["t1"]:
            return c
    return cuts[-1]


def trans_at(plan, t):
    for z in plan["trans"]:
        if z["t0"] <= t < z["t1"]:
            return z
    return None


# ------------------------------------------------------------------ camera
def cam_params(plan, t):
    """연속 카메라 — (중심 경도, 중심 위도, span°). 컷 경계에서 값이 같다."""
    c = cut_at(plan["cuts"], t)
    i = c["i"]
    u = (t - c["t0"]) / max(1e-6, c["dur"])
    kf = plan["frames"][i]
    if i == 0:
        prev = dict(span=kf["span"] * 1.07, lon=kf["lon"], lat=kf["lat"] + 0.15)
    else:
        prev = plan["frames"][i - 1]
    m = smooth(min(1.0, u / CAM_MOVE))
    span = prev["span"] + (kf["span"] - prev["span"]) * m
    lon = prev["lon"] + (kf["lon"] - prev["lon"]) * m
    lat = prev["lat"] + (kf["lat"] - prev["lat"]) * m
    span *= 1.0 + BREATH_AMP * math.sin(2 * math.pi * t / BREATH_T + 0.6)
    px_deg = 1080.0 / span
    lon += DRIFT[0] * math.sin(2 * math.pi * t / 3.10 + 1.1) / px_deg
    lat += DRIFT[1] * math.sin(2 * math.pi * t / 2.65 + 0.3) / (px_deg * 1080 / 1920)
    return dict(lon=lon, lat=lat, span=span)


def cam_for(plan, t, w=CW, h=CH):
    """현재 프레임의 카메라 (bible_empires.Cam) — 작업 캔버스 픽셀 좌표."""
    import bible_empires as BE
    p = cam_params(plan, t)
    span = p["span"]
    y_span = span * h / w
    yc = BE._merc(p["lat"])
    dx = DRIFT[0] * math.sin(2 * math.pi * t / 3.10 + 1.1) * 1.5
    dy = DRIFT[1] * math.sin(2 * math.pi * t / 2.65 + 0.3) * 1.5
    lon0 = p["lon"] - (w / 2 + dx) * span / w
    y_top = yc + (h * ANCHOR_Y + dy) * y_span / h
    return BE.Cam(lon0, lon0 + span, BE._lat(y_top), w=w, h=h)


def plate_window(plan, tag, pad_deg=None):
    """컷의 모든 카메라 창을 담는 판 상자 — (lon0, lon1, top_lat, w, h)."""
    import bible_empires as BE
    c = [x for x in plan["cuts"] if x["tag"] == tag][0]
    kf = plan["frames"][c["i"]]
    ts = [c["t0"] + (c["t1"] - c["t0"]) * k / 60.0 for k in range(61)]
    # 컷 앞뒤 전환(0.4 s) 구간의 카메라 창까지 판이 덮어야 잔상·번짐이 잘리지 않는다
    ts += [c["t0"] - 0.45 + 0.45 * k / 12.0 for k in range(13)]
    ts += [c["t1"] - 0.05 + 0.5 * k / 12.0 for k in range(13)]
    ts = [min(max(t, 0.0), plan["total"] - 1e-4) for t in ts]
    lo, hi, top, bot = 1e9, -1e9, -1e9, 1e9
    for t in ts:
        cam = cam_for(plan, t)
        lo = min(lo, cam.lon0)
        hi = max(hi, cam.lon1)
        top = max(top, cam.y_top)
        bot = min(bot, cam.y_top - cam.y_span)
    pad = pad_deg if pad_deg is not None else max(1.2, 0.10 * kf["span"])
    lo, hi = lo - pad, hi + pad
    top, bot = top + pad, bot - pad
    ppd = CW / kf["span"]
    w = int(round((hi - lo) * ppd))
    h = int(round((top - bot) * ppd))
    return dict(lon0=lo, lon1=hi, top_lat=BE._lat(top), w=w, h=h, ppd=ppd)


# ------------------------------------------------------------------ report
def report(plan):
    print(f"total {plan['total']}s  {plan['nframes']} frames @ {plan['fps']}fps  "
          f"(gap {plan['gap']}s)")
    for c in plan["cuts"]:
        kf = plan["frames"][c["i"]]
        print(f"{c['tag']} {c['t0']:6.2f}-{c['t1']:6.2f} ({c['dur']:.2f}s) aud {c['aud0']:6.2f}"
              f"-{c['aud1']:6.2f} arr {c['arr_t']}  span {kf['span']:5.1f}° @ "
              f"({kf['lon']:.2f},{kf['lat']:.2f})")
    print("\nframe windows (camera at keyframe):")
    for c in plan["cuts"]:
        cam = cam_for(plan, c["t0"] + 0.99 * c["dur"])
        print(f"{c['tag']} lon {cam.lon0:6.2f}-{cam.lon1:6.2f}  lat {BE_lat(cam):6.2f}"
              f"-{BE_lat(cam, top=False):6.2f}")
    print("\nplate windows:")
    for c in plan["cuts"]:
        w = plate_window(plan, c["tag"])
        print(f"{c['tag']} lon {w['lon0']:6.2f}-{w['lon1']:6.2f} top {w['top_lat']:5.2f} "
              f"{w['w']}x{w['h']}  ppd {w['ppd']:.1f}")


def BE_lat(cam, top=True):
    import bible_empires as BE
    return BE._lat(cam.y_top) if top else BE._lat(cam.y_top - cam.y_span)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(HERE))
    import bible3_civ as BC
    p = build([c["sub"] for c in BC.CUTS])
    report(p)
