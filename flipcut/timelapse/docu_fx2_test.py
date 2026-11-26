#!/usr/bin/env python3
"""FlipCut · docu FX v4 — real-map motion test.

Puts the rebuilt FX and props on an actual FlipCut terrain plate (the same
`data/bible_mid_z8.jpg` the bank sheets draw on) and renders a short vertical
clip plus a dense 0.25 s strip, so motion quality is judged on the map rather
than on a checkerboard.

    python3 docu_fx2_test.py                 # 8 s MP4 + strip
    python3 docu_fx2_test.py --still 3.2     # single frame PNG for a quick look

Output:
    downloads/assets_docu_v4_fx_test.mp4     1080×1920 · 24 fps · 8.0 s
    downloads/assets_docu_v4_fx_strip.png    0.25 s 간격 밀집 스트립

재생 fps 는 각 세트가 manifest 에 선언한 fps 다 — 그래야 2.0 s 세트가 정말 2.0 s 로 보이고,
실측 시간축(0.80 s 팽창 · 냉각 유지 · 컷)이 화면에서도 그대로 재현된다.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

SPR = HERE / "assets_docu"
# 경로는 환경변수로 덮어쓸 수 있다 (기본값은 이 워크스페이스 규약).
ROOT = Path(os.environ.get("FLIPCUT_ROOT") or HERE.parent.parent)
DOWN = Path(os.environ.get("FLIPCUT_DOWNLOADS", ROOT / "downloads"))
FFMPEG = os.environ.get("FLIPCUT_FFMPEG", str(ROOT / "bin" / "ffmpeg"))
PLATE = HERE / "data" / "bible_mid_z8.jpg"
W, H = 1080, 1920
FPS = 24
DUR = 8.0


def manifest():
    return {a["id"]: a for a in json.loads((SPR / "manifest.json").read_text())["assets"]}


MAN = manifest()


def frames_of(aid: str) -> list[Image.Image]:
    e = MAN[aid]
    seq = e.get("frames") or [e["file"]]
    return [Image.open(HERE / f).convert("RGBA") for f in seq]


def _grade(im: Image.Image) -> Image.Image:
    """다큐 톤 — 살짝 채도를 덜고, 그림자를 차갑게, 대비를 조금 올린다."""
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    lum = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2])[..., None]
    a = lum + (a - lum) * 0.88
    a = (a - 128.0) * 1.08 + 128.0
    shadow = np.clip((110.0 - lum) / 110.0, 0, 1)
    a = a + np.array([-6, 0, 10], np.float32)[None, None, :] * shadow
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


_PLATE_G = None


def plate() -> Image.Image:
    global _PLATE_G
    if _PLATE_G is None:
        _PLATE_G = _grade(Image.open(PLATE).convert("RGB"))
    return _PLATE_G


def camera(t: float) -> tuple[float, float, float]:
    """(cx, cy, zoom) — 느린 푸시인 + 살짝 흐르는 팬."""
    p = t / DUR
    cx = 1470.0 - 26.0 * p
    cy = 4200.0 - 70.0 * p
    z = 1.0 + 0.055 * p
    return cx, cy, z


def base_frame(t: float) -> Image.Image:
    cx, cy, z = camera(t)
    w, h = W / z, H / z
    x0 = int(round(cx - w / 2))
    y0 = int(round(cy - h / 2))
    x0 = max(0, min(plate().width - int(w) - 1, x0))
    y0 = max(0, min(plate().height - int(h) - 1, y0))
    crop = plate().crop((x0, y0, x0 + int(w), y0 + int(h))).resize((W, H), Image.LANCZOS)
    return crop.convert("RGBA")


def to_screen(mx: float, my: float, t: float) -> tuple[float, float, float]:
    """Plate pixel → screen pixel for the camera at time t."""
    cx, cy, z = camera(t)
    w, h = W / z, H / z
    x0, y0 = cx - w / 2, cy - h / 2
    return (mx - x0) * z, (my - y0) * z, z


# --------------------------------------------------------------- scene script
# (asset id, plate x, plate y, start s, on-screen size px, extra)
EVENTS = [
    dict(id="fx_explosion_medium_docu", x=1318, y=4145, t0=0.90, size=470, hold="blast"),
    dict(id="fx_explosion_large_docu", x=1585, y=4020, t0=3.30, size=700, hold="blast"),
    dict(id="fx_explosion_small_docu", x=1215, y=4330, t0=5.72, size=300, hold="blast"),
]
AIR = dict(id="unit_fighter_jet_docu", x0=1030, y0=4400, x1=1980, y1=3800, t0=0.30, t1=3.4, size=215)
PIN = dict(id="marker_pin_red_docu", x=1395, y=4255, t0=2.30, size=120)

_CACHE: dict[str, list[Image.Image]] = {}


def _alpha_clean(im: Image.Image, t: int = 10) -> Image.Image:
    """리샘플/회전 링잉이 남긴 1~9/255 알파는 지도 위에서 옅은 사각 베일로 보인다."""
    a = np.asarray(im).astype(np.float32)
    al = a[..., 3]
    a[..., 3] = np.where(al < t, 0.0, al)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def get_frames(aid: str) -> list[Image.Image]:
    if aid not in _CACHE:
        _CACHE[aid] = frames_of(aid)
    return _CACHE[aid]


def draw_event(canv: Image.Image, ev: dict, t: float) -> None:
    age = t - ev["t0"]
    if age < 0:
        return
    e = MAN[ev["id"]]
    ev = dict(ev, fps=int(e["fps"]))
    fr = get_frames(ev["id"])
    idx = int(age * ev["fps"])
    fade = 1.0
    if idx >= len(fr):
        if ev.get("hold") == "blast":
            # 실측: 원본은 페이드 없이 '유지하다가 컷'된다 — 마지막 프레임을 붙잡고 잘라낸다
            if age >= len(fr) / ev["fps"] + 0.55:
                return
            idx = len(fr) - 1
        elif ev.get("hold") == "smoke":
            # 시퀀스가 끝난 뒤에도 연기는 계속 피어오른다 — 마지막 구간을 순환
            base = max(2, len(fr) // 2)
            span = len(fr) - base
            idx = base + (int(age * ev["fps"]) - len(fr)) % max(1, span)
            fade = max(0.0, 1.0 - max(0.0, age - 1.8) / 2.0)
        else:
            idx = len(fr) - 1
    spr = fr[idx]
    if fade < 0.999:
        a = np.asarray(spr).astype(np.float32)
        a[..., 3] *= fade
        spr = Image.fromarray(a.astype(np.uint8), "RGBA")
    s = ev["size"] / 512.0
    n = max(8, int(512 * s))
    spr = _alpha_clean(spr.resize((n, n), Image.LANCZOS))
    sx, sy, z = to_screen(ev["x"], ev["y"], t)
    canv.alpha_composite(spr, (int(round(sx - n / 2)), int(round(sy - n / 2))))


def draw_air(canv: Image.Image, air: dict, t: float) -> None:
    if not (air["t0"] <= t <= air["t1"] + 0.12):
        return
    p = (t - air["t0"]) / (air["t1"] - air["t0"])
    p = min(1.0, max(0.0, p))
    e = p * p * (3 - 2 * p)
    mx = air["x0"] + (air["x1"] - air["x0"]) * e
    my = air["y0"] + (air["y1"] - air["y0"]) * e
    ang = math.degrees(math.atan2(air["y1"] - air["y0"], air["x1"] - air["x0"]))
    spr = get_frames(air["id"])[0]
    n = air["size"]
    spr = spr.resize((int(n * spr.width / max(spr.width, spr.height)),
                      int(n * spr.height / max(spr.width, spr.height))), Image.LANCZOS)
    spr = _alpha_clean(spr.rotate(-ang, resample=Image.BICUBIC, expand=True))
    sx, sy, z = to_screen(mx, my, t)
    fade = 1.0 if (air["t0"] < t < air["t1"]) else max(0.0, 1 - (t - air["t1"]) / 0.12) * (1 if t > air["t1"] else min(1.0, (t - air["t0"]) / 0.1))
    if fade < 0.999:
        a = np.asarray(spr).astype(np.float32)
        a[..., 3] *= fade
        spr = Image.fromarray(a.astype(np.uint8), "RGBA")
    canv.alpha_composite(spr, (int(round(sx - spr.width / 2)), int(round(sy - spr.height / 2))))


def draw_pin(canv: Image.Image, pin: dict, t: float) -> None:
    age = t - pin["t0"]
    if age < 0:
        return
    spr = get_frames(pin["id"])[0]
    # 0.18초 팝: 살짝 크게 떨어졌다가 앉는다
    if age < 0.18:
        k = 1.18 - 0.18 * (age / 0.18)
    else:
        k = 1.0
    n = int(pin["size"] * k)
    spr = _alpha_clean(spr.resize((n, n), Image.LANCZOS))
    sx, sy, z = to_screen(pin["x"], pin["y"], t)
    canv.alpha_composite(spr, (int(round(sx - n / 2)), int(round(sy - n + 2))))


def vignette(canv: Image.Image) -> Image.Image:
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot((x - W / 2) / (W * 0.62), (y - H / 2) / (H * 0.62))
    v = np.clip(1.18 - 0.42 * np.clip(d, 0, 1.4) ** 1.5, 0.55, 1.0)
    a = np.asarray(canv.convert("RGB")).astype(np.float32) * v[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


def render_frame(t: float) -> Image.Image:
    canv = base_frame(t)
    draw_air(canv, AIR, t)
    for ev in EVENTS:
        draw_event(canv, ev, t)
    draw_pin(canv, PIN, t)
    return vignette(canv).convert("RGB")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", type=float, default=None)
    ap.add_argument("--dur", type=float, default=DUR)
    ap.add_argument("--out", default=str(DOWN / "assets_docu_v4_fx_test.mp4"))
    a = ap.parse_args()

    if a.still is not None:
        render_frame(a.still).save(DOWN / f"_v4_still_{a.still:.2f}.png")
        print("still written")
        return

    n = int(round(a.dur * FPS))
    cmd = [FFMPEG, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium",
           "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)
    for i in range(n):
        fr = render_frame(i / FPS)
        proc.stdin.write(fr.tobytes())
        if i % 24 == 0:
            print(f"  frame {i}/{n}", flush=True)
    proc.stdin.close()
    proc.wait()
    print("mp4:", a.out)

    # 0.25 s 밀집 스트립
    step = 0.25
    cells = [render_frame(min(a.dur - 1e-3, i * step)) for i in range(int(a.dur / step))]
    cw, ch = 216, 384
    cols = 6
    rows = math.ceil(len(cells) / cols)
    sheet = Image.new("RGB", (cols * cw + 2 * (cols + 1), rows * (ch + 30) + 10), (16, 17, 18))
    d = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype(str(HERE / "assets_civ" / "fonts" / "Pretendard-Regular.ttf"), 15)
    except Exception:
        f = ImageFont.load_default()
    for k, c in enumerate(cells):
        r, cc = divmod(k, cols)
        x = 2 + cc * (cw + 2)
        y = 6 + r * (ch + 30)
        sheet.paste(c.resize((cw, ch), Image.LANCZOS), (x, y))
        d.text((x + 2, y + ch + 4), f"t={k*step:.2f}s", fill=(200, 200, 190), font=f)
    out = DOWN / "assets_docu_v4_fx_strip.png"
    sheet.save(out)
    print("strip:", out)


if __name__ == "__main__":
    main()
