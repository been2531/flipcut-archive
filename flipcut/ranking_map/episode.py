"""《GDP 2075》 랭킹 리빌 1편 — 타임라인 · 프레임 오버레이 · MP4.

리듬(레퍼런스 실측): 인트로 3.2s → 국가당 2.6s ×10(그 안 +1.1s에 값·프롭 한 번 더
리빌) → 후반 0.7s 몽타주 ×10 → 1위 히어로 5.8s. 총 42.0s.

    python3 -m flipcut.ranking_map.episode episodes/gdp2075.json --out out.mp4
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from flipcut.ranking_map import engine as E  # noqa: E402
from flipcut.ranking_map import props as P  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))
MSEMI = os.path.join(E.ASSETS, "fonts", "Montserrat-SemiBold.ttf")

_CANVAS = {}
_ORDER = []


def canvas_for(plate, cc):
    key = (plate, cc)
    if key in _CANVAS:
        _ORDER.remove(key)
        _ORDER.append(key)
        return _CANVAS[key]
    c = E.Canvas(plate, cc)
    _CANVAS[key] = c
    _ORDER.append(key)
    while len(_ORDER) > 2:                      # 메모리(4GB) 보호 — 최근 2장만
        drop = _ORDER.pop(0)
        _CANVAS.pop(drop, None)
    return c


# ---------------------------------------------------------------- intro
def draw_title(arr, t, size=118, l1=(("BIGGEST", True), ("ECONOMIES", False)), l2="IN 2075"):
    """레퍼런스 인트로 문법: 2줄 Anton + 첫 키워드 뒤 빨간 바."""
    grow = 1.0 + 0.055 * (1 - E.ease_out(min(1.0, t / 0.55)))
    sz = int(size * grow)
    f = ImageFont.truetype(E.ANTON, sz)
    d0 = ImageDraw.Draw(Image.new("L", (8, 8)))
    space = d0.textlength(" ", font=f)
    widths = [d0.textlength(w, font=f) for w, _ in l1]
    total = sum(widths) + space * (len(l1) - 1)
    while total > 0.92 * E.W and sz > 40:
        sz = int(sz * 0.97)
        f = ImageFont.truetype(E.ANTON, sz)
        space = d0.textlength(" ", font=f)
        widths = [d0.textlength(w, font=f) for w, _ in l1]
        total = sum(widths) + space * (len(l1) - 1)
    asc, desc = f.getmetrics()
    cy1 = int(E.H * 0.405)
    pad = 60
    layer = Image.new("L", (int(total) + pad * 2, asc + desc + pad * 2), 0)
    dl = ImageDraw.Draw(layer)
    bars, xx = [], pad
    for (w, bar), wd in zip(l1, widths):
        dl.text((xx, pad), w, font=f, fill=255)
        if bar:
            bars.append((xx - 10, xx + wd + 10))
        xx += wd + space
    x0 = int((E.W - layer.width) / 2)
    y0 = int(cy1 - (asc + desc) / 2 - pad)
    a_in = E.ease_out(min(1.0, max(0.0, (t - 0.06) / 0.30)))
    bar_col = np.array((232, 32, 30), np.float32)
    for bx0, bx1 in bars:
        gx0, gx1 = x0 + int(bx0), x0 + int(bx1)
        gy0, gy1 = int(cy1 - (asc + desc) * 0.42), int(cy1 + (asc + desc) * 0.42)
        reg = arr[gy0:gy1, gx0:gx1]
        arr[gy0:gy1, gx0:gx1] = reg * (1 - 0.75 * a_in) + bar_col * 0.75 * a_in
    sh = layer.filter(ImageFilter.GaussianBlur(16))
    ash = (np.asarray(sh, np.float32)[..., None] / 255) * 0.65 * a_in
    reg = arr[y0:y0 + layer.height, x0:x0 + layer.width]
    reg *= (1 - ash)
    gl = layer.filter(ImageFilter.GaussianBlur(22))
    ag = (np.asarray(gl, np.float32)[..., None] / 255) * 0.30 * a_in
    reg = reg * (1 - ag) + 255 * ag
    al = np.asarray(layer, np.float32)[..., None] / 255 * a_in
    reg = reg * (1 - al) + 255 * al
    arr[y0:y0 + layer.height, x0:x0 + layer.width] = reg
    if l2 and t > 0.45:
        a2 = E.ease_out(min(1.0, (t - 0.45) / 0.30))
        arr = E.draw_line(arr, l2, int(size * 1.02), E.H * 0.487, (255, 255, 255),
                          glow=(255, 255, 255), glow_a=0.30, glow_r=20, max_w=0.9, alpha=a2)
    return arr


# ---------------------------------------------------------------- overlays
def money(v):
    return f"${v:.1f} TRILLION"


def value_text(items, frac, target):
    """카운트업 — 한 자리 소수 고정(자릿수 흔들림 없음)."""
    v = target * E.ease_out(frac)
    return f"${v:.1f} TRILLION"


def render_frame(spec, shot, t, mark_sprite, credit_sprite):
    lt = t - shot["t0"]
    dur = shot["dur"]
    kind = shot["kind"]
    arr = None

    if kind == "intro":
        cam0 = dict(spec["intro_cam"])
        z = 1.0 + 0.12 * (1 - E.ease_out(min(1.0, lt / (dur * 1.4))))
        cam = E.Cam(cam0["lon"], cam0["lat"], cam0["alt"] * z, cam0["tilt"], 0, cam0["fov"])
        c = canvas_for(spec["intro_plate"], "CN")
        arr = E.render_map(c, cam, desat=0.78, dim=0.72, flag_alpha=0.0)
        arr = draw_title(arr, lt)
        arr = fade_edges(arr, lt, dur, fade_in=0.28, fade_out=0.18)

    elif kind in ("rank", "montage", "finale"):
        c = canvas_for(shot["plate"], shot["cc"])
        base = shot["cam"]
        if kind == "rank":
            u = min(1.0, lt / dur)
            z = E.lerp(1.16, 0.93, E.ease_out(u))
            pan = 0.35 * (1 - E.ease_out(u))
            cam = E.Cam(base["lon"] - pan * 0.25, base["lat"] + pan * 0.1,
                        base["alt"] * z, base["tilt"], 0, base["fov"])
            flag = E.lerp(0.66, 0.94, E.ease_out(min(1.0, lt / 0.30)))
            arr = E.render_map(c, cam, flag_alpha=flag)
            # 이름: 0.10s 슬라이드 인 / 값: 0.08s부터 1.05s 카운트업
            a1 = E.ease_out(min(1.0, max(0.0, (lt - 0.10) / 0.26)))
            arr = E.draw_line(arr, f"#{shot['rank']} {shot['name']}", 92,
                              E.H * 0.185 + 26 * (1 - a1), (255, 255, 255),
                              glow=(255, 255, 255), glow_a=0.30, glow_r=16, max_w=0.93, alpha=a1)
            frac = min(1.0, max(0.0, (lt - 0.08) / 1.05))
            pulse = 1.0
            if 1.10 <= lt < 1.34:
                pulse = 1.0 + 0.075 * math.sin(math.pi * (lt - 1.10) / 0.24)
            if frac > 0.02:
                arr = E.draw_line(arr, value_text(None, frac, shot["value"]), int(190 * pulse),
                                  E.H * 0.455, E.GREEN, glow=E.GREEN,
                                  glow_a=0.62 + (0.25 if 1.10 <= lt < 1.34 else 0.0),
                                  glow_r=30, max_w=0.92, alpha=min(1.0, frac * 4))
            arr = draw_prop(arr, spec, shot, lt, pulse)

        elif kind == "montage":
            u = min(1.0, lt / dur)
            z = E.lerp(1.06, 0.99, E.ease_out(min(1.0, u / 0.55)))
            cam = E.Cam(base["lon"], base["lat"], base["alt"] * z * 0.94, base["tilt"], 0, base["fov"])
            arr = E.render_map(c, cam, flag_alpha=E.lerp(0.55, 0.96, min(1.0, lt / 0.12)))
            a = E.ease_out(min(1.0, lt / 0.10))
            arr = E.draw_line(arr, f"#{shot['rank']} {shot['name']}", 74, E.H * 0.185,
                              (255, 255, 255), glow=(255, 255, 255), glow_a=0.30, glow_r=14,
                              max_w=0.93, alpha=a)
            arr = E.draw_line(arr, money(shot["value"]), 128, E.H * 0.455, E.GREEN,
                              glow=E.GREEN, glow_a=0.62, glow_r=26, max_w=0.92, alpha=a)
            arr = draw_prop(arr, spec, shot, lt, 1.0)

        else:  # finale
            u = min(1.0, lt / dur)
            z = E.lerp(0.92, 1.14, E.ease_in_out(min(1.0, u / 0.92)))
            cam = E.Cam(base["lon"], base["lat"], base["alt"] * z, base["tilt"], 0, base["fov"])
            arr = E.render_map(c, cam, flag_alpha=0.96)
            a1 = E.ease_out(min(1.0, max(0.0, (lt - 0.10) / 0.30)))
            arr = E.draw_line(arr, f"#{shot['rank']} {shot['name']}", 132, E.H * 0.175,
                              (255, 255, 255), glow=(255, 255, 255), glow_a=0.34, glow_r=20,
                              max_w=0.94, alpha=a1)
            frac = min(1.0, max(0.0, (lt - 0.20) / 1.15))
            if frac > 0.02:
                arr = E.draw_line(arr, value_text(None, frac, shot["value"]), 200,
                                  E.H * 0.455, E.GREEN, glow=E.GREEN, glow_a=0.66,
                                  glow_r=34, max_w=0.93, alpha=min(1.0, frac * 4))
            a3 = E.ease_out(min(1.0, max(0.0, (lt - 2.10) / 0.35)))
            arr = E.draw_line(arr, "IN 2075", 96, E.H * 0.585, (255, 255, 255),
                              glow=(255, 255, 255), glow_a=0.32, glow_r=18, max_w=0.9, alpha=a3)
            if credit_sprite is not None and lt > 2.6:
                ac = E.ease_out(min(1.0, (lt - 2.6) / 0.4))
                arr = E.blit(arr, credit_sprite, E.W / 2, E.H * 0.845, 1.0, ac * 0.75)
            arr = fade_edges(arr, lt, dur, fade_in=0.0, fade_out=0.45)

    arr = E.blit(arr, mark_sprite, E.W / 2, E.H * 0.862, 1.0, 0.92)
    return np.clip(arr, 0, 255).astype(np.uint8)


def draw_prop(arr, spec, shot, lt, pulse):
    cc = shot["cc"]
    side = spec.get("prop_side", {}).get(cc, "right")
    dy = spec.get("prop_dy", {}).get(cc, 0.0)
    sprite = P.with_shadow(P.prop(cc))
    s_in = E.ease_out(min(1.0, max(0.0, (lt - 0.28) / 0.34)))
    if s_in <= 0.01:
        return arr
    scale = (0.62 + 0.38 * s_in) * (1 + 0.012 * math.sin(lt * 3.1))
    if 1.10 <= lt < 1.36:
        scale *= 1.0 + 0.07 * math.sin(math.pi * (lt - 1.10) / 0.26)
    cx = shot["prop_xy"][0]
    cy = shot["prop_xy"][1] + dy * E.H + 8 * math.sin(lt * 2.2)
    return E.blit(arr, sprite, cx, cy, scale * shot.get("prop_scale", 1.0), s_in)


def fade_edges(arr, lt, dur, fade_in=0.0, fade_out=0.0):
    a = 1.0
    if fade_in > 0:
        a *= E.ease_out(min(1.0, lt / fade_in))
    if fade_out > 0:
        a *= E.ease_out(min(1.0, (dur - lt) / fade_out))
    if a >= 0.999:
        return arr
    return arr * a + np.array([0, 0, 0], np.float32) * (1 - a)


# ---------------------------------------------------------------- timeline
def build(spec, cams_path=None):
    sec = spec["sections"]
    shots = []
    t = 0.0
    shots.append(dict(kind="intro", t0=t, dur=sec["intro"], cc="CN", plate=spec["intro_plate"]))
    t += sec["intro"]
    for c in spec["rank"]:
        shots.append(dict(kind="rank", t0=t, dur=sec["rank"], cam=cam_of(spec, c, cams_path),
                          cc=c["cc"], plate=c["plate"], name=c["name"], rank=c["rank"],
                          value=c["value"]))
        t += sec["rank"]
    for c in spec["rank"]:
        shots.append(dict(kind="montage", t0=t, dur=sec["montage"], cam=cam_of(spec, c, cams_path),
                          cc=c["cc"], plate=c["plate"], name=c["name"], rank=c["rank"],
                          value=c["value"]))
        t += sec["montage"]
    top = spec["rank"][-1]
    shots.append(dict(kind="finale", t0=t, dur=sec["finale"], cam=cam_of(spec, top, cams_path),
                      cc=top["cc"], plate=top["plate"], name=top["name"], rank=top["rank"],
                      value=top["value"]))
    t += sec["finale"]
    return shots, t


_CAMS = None


def cam_of(spec, c, cams_path=None):
    global _CAMS
    if _CAMS is None:
        p = cams_path or os.path.join(ROOT, "cams.json")
        _CAMS = json.load(open(p)) if os.path.exists(p) else {}
    k = f"{c['rank']:02d}_{c['cc'].lower()}"
    if k in _CAMS:
        return _CAMS[k]
    return dict(lon=0, lat=0, alt=800, tilt=42, fov=46)


def place_props(spec, shots):
    """국가 마스크 bbox 바깥쪽으로 프롭을 붙인다(깃발 위를 가리지 않게)."""
    for s in shots:
        if s["kind"] == "intro":
            continue
        c = canvas_for(s["plate"], s["cc"])
        cam = E.Cam(**s["cam"])
        m = E.warp(c, E.homography(cam, c.meta), c.mask, border=0) > 40
        ys, xs = np.where(m)
        if len(ys) == 0:
            s["prop_xy"] = (E.W * 0.5, E.H * 0.68)
            continue
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        side = spec.get("prop_side", {}).get(s["cc"], "right")
        cx = x1 + 0.115 * E.W if side == "right" else x0 - 0.115 * E.W
        cx = float(np.clip(cx, 0.16 * E.W, 0.84 * E.W))
        cy = float(np.clip(y1 + 0.045 * E.H, 0.40 * E.H, 0.74 * E.H))
        s["prop_xy"] = (cx, cy)
        s["prop_scale"] = 0.66


# ---------------------------------------------------------------- run
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--out", default="gdp2075.mp4")
    ap.add_argument("--audio", default=None)
    ap.add_argument("--fps", type=int, default=0)
    ap.add_argument("--stills", default=None, help="comma seconds to dump as PNG instead of mp4")
    ap.add_argument("--sheets", default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=0.0)
    ap.add_argument("--frames", default=None, help="PNG 시퀀스로 쓰기(분할 렌더용 경로)")
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    shots, total = build(spec, os.path.join(a.sheets, "cams.json"))
    place_props(spec, shots)
    fps = a.fps or spec.get("fps", 30)

    mark = E.text_sprite(spec["mark"], 34, (236, 236, 236), max_w=0.6)
    mark = P.with_shadow(mark, blur=6, dy=3, dark=0.5)
    credit = None
    if os.path.exists(MSEMI):
        credit = credit_sprite(spec["credit"])

    if a.stills:
        for ts in [float(x) for x in a.stills.split(",")]:
            shot = [s for s in shots if s["t0"] <= ts < s["t0"] + s["dur"]][-1]
            arr = render_frame(spec, shot, ts, mark, credit)
            p = os.path.join(os.path.dirname(a.out) or ".", f"still_{ts:05.2f}.png")
            Image.fromarray(arr).save(p)
            print("wrote", p)
        return

    n = int(round(total * fps))
    i0 = int(round(a.start * fps))
    i1 = n if a.end <= 0 else int(round(a.end * fps))
    if a.frames:
        os.makedirs(a.frames, exist_ok=True)
        si = 0
        for i in range(i0, i1):
            t = i / fps
            while si + 1 < len(shots) and t >= shots[si + 1]["t0"]:
                si += 1
            arr = render_frame(spec, shots[si], t, mark, credit)
            Image.fromarray(arr).save(os.path.join(a.frames, f"f{i:05d}.jpg"), quality=93)
            if i % 60 == 0:
                print(f"  {i}/{i1} t={t:5.1f}s {shots[si]['kind']}", flush=True)
        return
    cmd = [ffmpeg(), "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{E.W}x{E.H}",
           "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium",
           "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=open(a.out + ".ffmpeg.log", "w"))
    si = 0
    for i in range(i0, i1):
        t = i / fps
        while si + 1 < len(shots) and t >= shots[si + 1]["t0"]:
            si += 1
        arr = render_frame(spec, shots[si], t, mark, credit)
        proc.stdin.write(arr.tobytes())
        if i % 60 == 0:
            print(f"  {i}/{i1}  t={t:5.1f}s  {shots[si]['kind']}", flush=True)
    proc.stdin.close()
    proc.wait()
    print("video", a.out)
    if a.audio:
        mix(a.out, a.audio, a.out)


def credit_sprite(text):
    f = ImageFont.truetype(MSEMI, 25)
    d0 = ImageDraw.Draw(Image.new("L", (8, 8)))
    tw = int(d0.textlength(text, font=f))
    img = Image.new("RGBA", (tw + 20, 44), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((10, 6), text, font=f, fill=(228, 232, 236, 255))
    return np.asarray(img)


def ffmpeg():
    for p in ("/workspace/bin/ffmpeg", "ffmpeg"):
        if p.startswith("/") and os.path.exists(p):
            return p
        if p == "ffmpeg":
            return p
    return "ffmpeg"


def mix(video, audio, out):
    tmp = out + ".mux.mp4"
    subprocess.run([ffmpeg(), "-y", "-i", video, "-i", audio, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, out)
    print("muxed", out)


if __name__ == "__main__":
    main()
