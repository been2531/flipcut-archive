"""《GDP 2075》 랭킹 리빌 1편 — 타임라인 · 프레임 오버레이 · MP4.

리듬(레퍼런스 실측): 인트로 3.2s → 국가당 2.6s ×10(그 안 +1.1s에 값 한 번 더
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

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from flipcut.ranking_map import engine as E  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))
MSEMI = os.path.join(E.ASSETS, "fonts", "Montserrat-SemiBold.ttf")

# ---------------------------------------------------------------- 레이아웃
# 레퍼런스 정지 시안(`histriphy_1to1_sheet.png`) 실측값.
#   국명 0.163~0.206H · 초록 값 0.217~0.272H · 영토 0.308~0.700H
# 국명과 값은 한 덩어리로 화면 위쪽에 붙고, 영토는 그 아래에서 시작한다.
NAME_CY = 0.185          # 국명 중심
VAL_CY = 0.2445          # 초록 값 중심 — 국명 바로 아래(정지 시안과 같은 자리)
VAL_SIZE = 124           # "$00.0 TRILLION" 폭 ≈ 0.55~0.63W (실측)
NAME_SIZE = {"rank": 92, "montage": 74, "finale": 132}
VAL_SIZE_FINALE = 128
SAFE_TOP, SAFE_BOT = 0.308, 0.738     # 영토가 들어가야 하는 세로 밴드
SAFE_X0, SAFE_X1 = 0.035, 0.965       # 가로 밴드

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


def shot_cam(shot, lt):
    """샷 안 시각 lt의 카메라 — 렌더와 레이아웃 QC가 **같은 함수**를 쓴다."""
    base = shot["cam"]
    u = min(1.0, max(0.0, lt / shot["dur"]))
    kind = shot["kind"]
    if kind == "rank":
        z = E.lerp(1.16, 0.93, E.ease_out(u))
        pan = 0.35 * (1 - E.ease_out(u))
        return E.Cam(base["lon"] - pan * 0.25, base["lat"] + pan * 0.1,
                     base["alt"] * z, base["tilt"], 0, base["fov"], cy=base.get("cy"))
    if kind == "montage":
        z = E.lerp(1.06, 0.99, E.ease_out(min(1.0, u / 0.55)))
        return E.Cam(base["lon"], base["lat"], base["alt"] * z * 0.94, base["tilt"], 0,
                     base["fov"], cy=base.get("cy"))
    z = E.lerp(0.92, 1.14, E.ease_in_out(min(1.0, u / 0.92)))
    return E.Cam(base["lon"], base["lat"], base["alt"] * z, base["tilt"], 0, base["fov"],
                 cy=base.get("cy"))


def render_frame(spec, shot, t, mark_sprite, credits=None):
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
        cam = shot_cam(shot, lt)
        if kind == "rank":
            flag = E.lerp(0.66, 0.94, E.ease_out(min(1.0, lt / 0.30)))
            arr = E.render_map(c, cam, flag_alpha=flag)
            # 이름: 0.10s 슬라이드 인 / 값: 0.08s부터 1.05s 카운트업 — 둘 다 상단 밴드
            a1 = E.ease_out(min(1.0, max(0.0, (lt - 0.10) / 0.26)))
            arr = E.draw_line(arr, f"#{shot['rank']} {shot['name']}", NAME_SIZE["rank"],
                              E.H * NAME_CY + 26 * (1 - a1), (255, 255, 255),
                              glow=(255, 255, 255), glow_a=0.30, glow_r=16, max_w=0.93, alpha=a1)
            frac = min(1.0, max(0.0, (lt - 0.08) / 1.05))
            pulse = 1.0
            if 1.10 <= lt < 1.34:
                pulse = 1.0 + 0.06 * math.sin(math.pi * (lt - 1.10) / 0.24)
            if frac > 0.02:
                arr = E.draw_line(arr, value_text(None, frac, shot["value"]), int(VAL_SIZE * pulse),
                                  E.H * VAL_CY, E.GREEN, glow=E.GREEN,
                                  glow_a=0.62 + (0.25 if 1.10 <= lt < 1.34 else 0.0),
                                  glow_r=26, max_w=0.92, alpha=min(1.0, frac * 4))

        elif kind == "montage":
            arr = E.render_map(c, cam, flag_alpha=E.lerp(0.55, 0.96, min(1.0, lt / 0.12)))
            a = E.ease_out(min(1.0, lt / 0.10))
            arr = E.draw_line(arr, f"#{shot['rank']} {shot['name']}", NAME_SIZE["montage"],
                              E.H * NAME_CY, (255, 255, 255), glow=(255, 255, 255),
                              glow_a=0.30, glow_r=14, max_w=0.93, alpha=a)
            arr = E.draw_line(arr, money(shot["value"]), VAL_SIZE, E.H * VAL_CY, E.GREEN,
                              glow=E.GREEN, glow_a=0.62, glow_r=24, max_w=0.92, alpha=a)

        else:  # finale
            arr = E.render_map(c, cam, flag_alpha=0.96)
            a1 = E.ease_out(min(1.0, max(0.0, (lt - 0.10) / 0.30)))
            arr = E.draw_line(arr, f"#{shot['rank']} {shot['name']}", NAME_SIZE["finale"],
                              E.H * (NAME_CY - 0.012), (255, 255, 255),
                              glow=(255, 255, 255), glow_a=0.34, glow_r=20,
                              max_w=0.94, alpha=a1)
            frac = min(1.0, max(0.0, (lt - 0.20) / 1.15))
            if frac > 0.02:
                arr = E.draw_line(arr, value_text(None, frac, shot["value"]), VAL_SIZE_FINALE,
                                  E.H * VAL_CY, E.GREEN, glow=E.GREEN, glow_a=0.66,
                                  glow_r=30, max_w=0.93, alpha=min(1.0, frac * 4))
            # "IN 2075" 도 영토 위가 아니라 값 아래(상단 밴드)에 붙인다
            a3 = E.ease_out(min(1.0, max(0.0, (lt - 2.10) / 0.35)))
            arr = E.draw_line(arr, "IN 2075", 96, E.H * 0.313, (255, 255, 255),
                              glow=(255, 255, 255), glow_a=0.32, glow_r=18, max_w=0.9, alpha=a3)
            if credits and lt > 2.6:
                ac = E.ease_out(min(1.0, (lt - 2.6) / 0.4))
                for i, sp in enumerate(credits):
                    arr = E.blit(arr, sp, E.W / 2, E.H * (0.796 + 0.026 * i), 1.0, ac * 0.72)
            arr = fade_edges(arr, lt, dur, fade_in=0.0, fade_out=0.45)

    arr = E.blit(arr, mark_sprite, E.W / 2, E.H * 0.862, 1.0, 0.92)
    return np.clip(arr, 0, 255).astype(np.uint8)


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
        shots.append(dict(kind="rank", t0=t, dur=sec["rank"],
                          cam=fit_cam(cam_of(spec, c, cams_path), c["cc"], ZOOM["rank"]),
                          cc=c["cc"], plate=c["plate"], name=c["name"], rank=c["rank"],
                          value=c["value"]))
        t += sec["rank"]
    for c in spec["rank"]:
        shots.append(dict(kind="montage", t0=t, dur=sec["montage"],
                          cam=fit_cam(cam_of(spec, c, cams_path), c["cc"], ZOOM["montage"]),
                          cc=c["cc"], plate=c["plate"], name=c["name"], rank=c["rank"],
                          value=c["value"]))
        t += sec["montage"]
    top = spec["rank"][-1]
    shots.append(dict(kind="finale", t0=t, dur=sec["finale"],
                      cam=fit_cam(cam_of(spec, top, cams_path), top["cc"], ZOOM["finale"]),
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


# 샷 별 줌 배율 양 끝 — 프레이밍은 이 전 구간에서 영토가 밴드를 벗어나지 않아야 한다
ZOOM = {"rank": (1.16, 0.93), "montage": (1.06 * 0.94, 0.99 * 0.94), "finale": (0.92, 1.14)}


def fit_cam(base, cc, zs, top=SAFE_TOP, bot=SAFE_BOT):
    """샷 카메라를 안전 밴드에 맞춘다.

    영토 bbox가 줄 양 끝에서 모두 `top..bot`(세로) / `SAFE_X0..SAFE_X1`(가로) 안에
    들어오게 한다. alt는 **키우기만**(줌아웃) 해서 위성 화질을 깎지 않고, 세로는
    주점 `cy` 평행이동으로 민다(42° 틸트·구도는 그대로).
    """
    alt = float(base["alt"])
    kw = dict(lon=base["lon"], lat=base["lat"], tilt=base["tilt"], fov=base.get("fov", 46.0))
    boxes = []
    for _ in range(5):
        boxes = [b for b in (E.territory_bbox(cc, E.Cam(alt=alt * z, **kw)) for z in zs) if b]
        if not boxes:
            break
        x0 = min(b[0] for b in boxes)
        x1 = max(b[1] for b in boxes)
        y0 = min(b[2] for b in boxes)
        y1 = max(b[3] for b in boxes)
        s = min(1.0, (bot - top) / max(y1 - y0, 1e-6),
                (SAFE_X1 - SAFE_X0) / max(x1 - x0, 1e-6))
        if s >= 0.998:
            break
        alt /= s                                   # 줌아웃 = alt 증가
    dy = 0.0
    if boxes:
        y0 = min(b[2] for b in boxes)
        y1 = max(b[3] for b in boxes)
        lo, hi = top - y0, bot - y1                # 위로 밀 최소량 / 아래로 밀 최대량
        dy = min(max(0.0, lo), max(0.0, hi))
    out = dict(alt=alt, **kw)
    if abs(dy) > 1e-5:
        out["cy"] = E.H * 0.5 + dy * E.H
    return out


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
    fps = a.fps or spec.get("fps", 30)

    mark = E.text_sprite(spec["mark"], 34, (236, 236, 236), max_w=0.6)
    mark = E.with_shadow(mark, blur=6, dy=3, dark=0.5)
    credits = None
    if os.path.exists(MSEMI):
        credits = credit_sprites(spec["credit"])

    if a.stills:
        for ts in [float(x) for x in a.stills.split(",")]:
            shot = [s for s in shots if s["t0"] <= ts < s["t0"] + s["dur"]][-1]
            arr = render_frame(spec, shot, ts, mark, credits)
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
            arr = render_frame(spec, shots[si], t, mark, credits)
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
        arr = render_frame(spec, shots[si], t, mark, credits)
        proc.stdin.write(arr.tobytes())
        if i % 60 == 0:
            print(f"  {i}/{i1}  t={t:5.1f}s  {shots[si]['kind']}", flush=True)
    proc.stdin.close()
    proc.wait()
    print("video", a.out)
    if a.audio:
        mix(a.out, a.audio, a.out)


def credit_sprites(text, max_w=0.92):
    """크레딧을 **두 줄**로 나눠 화면 폭 안에 넣는다(한 줄이면 프레임을 넘어 잘린다).

    `·` 경계에서만 나누고, 두 줄 중 넓은 쪽이 가장 작아지는 지점을 고른다.
    """
    parts = [p.strip() for p in text.split("·")]
    cands = []
    for k in range(1, len(parts)):
        cands.append((" · ".join(parts[:k]), " · ".join(parts[k:])))
    if not cands:
        cands = [(text, "")]

    def width(s, size):
        f = ImageFont.truetype(MSEMI, size)
        return ImageDraw.Draw(Image.new("L", (8, 8))).textlength(s, font=f)

    best = min(cands, key=lambda ab: max(width(ab[0], 22), width(ab[1], 22)))
    size = 22
    while size > 12 and max(width(best[0], size), width(best[1], size)) > max_w * E.W:
        size -= 1
    out = []
    for line in best:
        if not line:
            continue
        f = ImageFont.truetype(MSEMI, size)
        tw = int(width(line, size))
        img = Image.new("RGBA", (tw + 20, size + 18), (0, 0, 0, 0))
        ImageDraw.Draw(img).text((10, 4), line, font=f, fill=(228, 232, 236, 255))
        out.append(np.asarray(img))
    return out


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
                    "-b:a", "256k", "-ar", "48000", "-shortest", "-movflags", "+faststart", tmp],
                   check=True)
    os.replace(tmp, out)
    print("muxed", out)


if __name__ == "__main__":
    main()
