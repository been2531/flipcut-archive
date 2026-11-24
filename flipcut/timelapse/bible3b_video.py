#!/usr/bin/env python3
"""Bible 5 Empires v3.2 — the film (1080x1920 out, 1620x2880 working canvas, 30 fps).

Extends the v3.1 stack (nothing visual is re-invented):

  * map / territory / border ribbon / banner / region label / sea label / route
    → `bible3_civ.py` + `civ_sheet.py` + `bible_empires.py` (called, not copied)
  * docu 3인 유닛 sprite, tone, double ellipse ground shadow
    → `civ_docu.py` ratios, `bible3_video.unit_tiles` 식 그대로 (캔버스 배율만 1.5×)
  * 1줄 두두둑 자막 → `bible_video.Sub`
  * 표지 펄스 + 5제국 경계 발광 → `bible3_civ.cover_borders` + v3.1 pulse 식

v3.2 가 바꾼 것 (브리프 4건)
  ① 컷별 맞춤 프레이밍 + 연속 줌 — `bible3b_plan.FRAMES`(11°→24°) + smoothstep 이동.
     컷 경계에서 카메라 창이 같으므로 스텝 점프가 없다. 전 구간 ±1.8 % 호흡 줌.
  ② 정지 구간 제로 — 영토 번짐 → 진군 화살표 실시간 드로잉 → 유닛 행군 → 도착 배너 점등
     → 예루살렘 펄스 + 호흡 여운. 컷 안에 멈춘 프레임이 없다.
  ③ 상단 제목·시티 배너 0.15초 크로스 + 미세 슬라이드 (1프레임 하드 스위치 제거).
  ④ 하단 y≥1580 완전 비움 (자막 1490~1530), 오디오는 `bible3b_audio.py` 타이트 컷.

  python3 bible3b_video.py plate 04                    # 판·텍스트 타일 굽기
  python3 bible3b_video.py still 8.30 out_bible_v32/s.png
  python3 bible3b_video.py seg 0 471 out_bible_v32/video.mp4
"""
from __future__ import annotations

import gc
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

HERE = Path(__file__).resolve().parent
for p in (str(HERE), str(HERE / "assets_civ")):
    if p not in sys.path:
        sys.path.insert(0, p)

import anim_flag as A            # noqa: E402
import bible_data as BD          # noqa: E402
import bible_empires as BE       # noqa: E402
import bible_video as BV         # noqa: E402
import bible3_civ as BC          # noqa: E402
import bible3_plan as BP31       # noqa: E402  (TTS json)
import bible3b_plan as BQ        # noqa: E402
import civ_docu as CD            # noqa: E402
import civ_sheet as C            # noqa: E402

S = C.S
W, H = C.W, C.H
CW, CH = C.CW, C.CH
DOWNLOADS = C.DOWNLOADS
OUT = HERE / "out_bible_v32"
OUT.mkdir(exist_ok=True)
FFMPEG = "/workspace/bin/ffmpeg"
ASSETS = HERE / "assets_docu"

LAYER_VER = "b32.6"               # 판 구성이 바뀌면 올린다
PDIR = OUT / "plates"
SUB_Y = 1495.0                    # 자막 중심 (1080 그리드) — 실측 잉크 1489~1528
BOTTOM_CLEAN = 1580.0             # 이 아래는 아무것도 그리지 않는다 (쇼츠 UI)
TRANS_D = 0.40                    # v3.1 전환 길이 그대로
UI_CROSS = 0.15                   # 브리프 ③: 0.15초 크로스 + 슬라이드
TRANS_EDGE = 34.0                 # 번짐 전선 폭 (1080 px)

BV.S = S
BE.SUB_Y = SUB_Y
BC.SUB_Y = SUB_Y

PLAN = BQ.build([c["sub"] for c in BC.CUTS])
CUTS = {c["tag"]: c for c in BC.CUTS}
PCUT = {c["tag"]: c for c in PLAN["cuts"]}
TOTAL = PLAN["total"]
FPS = PLAN["fps"]
NF = PLAN["nframes"]
JER = (35.2137, 31.7683)

# 도착 배너 = 경로 종점과 가장 가까운 도시 (없으면 예루살렘 / 03 은 지역명)
LIGHT_TARGET = {"02": "JERUSALEM", "03": "JUDAH", "04": "SAMARIA", "05": "JERUSALEM",
                "06": "JERUSALEM", "07": "JERUSALEM", "08": "JERUSALEM"}

# v3.2 라벨 위치 보정 — 카메라가 가까워지며 자막·헤더대에 내려앉는 라벨만 옮긴다
# (v3.1 정지 시트의 라벨 위치는 그대로 둔다: 이 표는 v3.2 렌더에만 적용)
LABEL_OVR = {
    "02": dict(region=("EGYPT", 29.80, 27.70, 42)),
    "04": dict(region=("ASSYRIA", 44.00, 34.50, 44)),
    "05": dict(clash=(35.55, 32.95, 0.26)),
    "07": dict(region=("ALEXANDER'S EMPIRE", 33.00, 38.90, 34),
               city={"JERUSALEM": dict(dx=-120.0)}),
    "08": dict(city={"CAESAREA": dict(dx=190.0)}),
}


# ------------------------------------------------------------------ small math
def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def ease_out(u):
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 3


def _ov(a, b, pad=0.0):
    return not (a[2] <= b[0] + pad or a[0] >= b[2] - pad
                or a[3] <= b[1] + pad or a[1] >= b[3] - pad)


# ------------------------------------------------------------------ basemap plate
def _mercf(lat):
    return BE._mercf(lat)


def z8_crop(cam):
    """GIBS z8 타일 캐시에서 카메라 창을 잘라 온다 (기존 prep_bible.fetch 재사용)."""
    import prep_bible as PB
    from concurrent.futures import ThreadPoolExecutor
    wp = 65536
    x0 = (cam.lon0 + 180) / 360 * wp
    x1 = (cam.lon1 + 180) / 360 * wp
    y0 = _mercf(cam.top_lat) * wp
    y1 = y0 + (x1 - x0) * cam.h / cam.w
    c0, c1 = int(x0 // 256), int((x1 - 1) // 256)
    r0, r1 = int(y0 // 256), int((y1 - 1) // 256)
    jobs = [(row, col) for row in range(r0, r1 + 1) for col in range(c0, c1 + 1)]
    with ThreadPoolExecutor(max_workers=10) as ex:
        paths = list(ex.map(lambda j: PB.fetch(8, j[0], j[1]), jobs))
    canvas = Image.new("RGB", ((c1 - c0 + 1) * 256, (r1 - r0 + 1) * 256), (8, 48, 66))
    for (row, col), p in zip(jobs, paths):
        canvas.paste(Image.open(p).convert("RGB"), ((col - c0) * 256, (row - r0) * 256))
    box = (x0 - c0 * 256, y0 - r0 * 256, x1 - c0 * 256, y1 - r0 * 256)
    return canvas.resize((cam.w, cam.h), Image.LANCZOS, box=box)


def grade_wh(raw, lm):
    """`bible_empires.grade` 와 같은 식 — 캔버스 크기를 인자로 받는 판만 다르다.

    2026-11-24 (메모리): 판이 3159×5616 일 때 full-float 행렬(a/out/rr/vig/lmF)을 동시에 들면
    순간 600 MB 를 넘겨 1.45 GB 컨테이너에서 OOM 이 났다. **384행 스트립**에서 같은 식을
    계산해 결과 픽셀은 예전과 동일하고 최대 상주 메모리만 1/3 로 줄였다.
    (rng 도 같은 순서·같은 (행,w,1) 모양으로 뽑으므로 그레인까지 비트 단위로 동일.)
    """
    rgb = raw.convert("RGB")
    w, h = rgb.size
    src = np.asarray(rgb, np.uint8)
    lm8 = np.asarray(lm.convert("L") if lm.mode != "L" else lm, np.uint8)
    out = np.empty((h, w, 3), np.uint8)
    xx = np.arange(w, dtype=np.float32)[None, :]
    nx2 = ((xx - w / 2) / (w / 2)) ** 2
    rng = np.random.default_rng(7)
    for y0 in range(0, h, 384):
        y1 = min(h, y0 + 384)
        b = src[y0:y1].astype(np.float32) / 255.0
        yy = np.arange(y0, y1, dtype=np.float32)[:, None]
        ny = (yy - h / 2) / (h / 2)
        rr = np.sqrt(nx2 * 0.82 + ny * ny)
        vig = np.clip(1.0 - 0.12 * np.power(np.clip(rr, 0, 1.6), 2.2), 0.78, 1.0)
        lmF = (lm8[y0:y1].astype(np.float32) / 255.0)[..., None]
        lmF = lmF * lmF * (3 - 2 * lmF)
        L = np.power(b[..., 0] * 0.299 + b[..., 1] * 0.587 + b[..., 2] * 0.114, 0.80)
        blur = np.asarray(Image.fromarray((L * 255).clip(0, 255).astype(np.uint8))
                          .filter(ImageFilter.GaussianBlur(9 * S))).astype(np.float32) / 255
        L = np.clip(L + 0.60 * (L - blur), 0, 1)
        land_t = np.stack([L * 0.85 + 0.140, L * 0.80 + 0.130, L * 0.68 + 0.100], -1)
        sea_t = np.stack([L * 0.35 + 0.090, L * 0.55 + 0.170, L * 0.75 + 0.250], -1)
        band = land_t * lmF + sea_t * (1 - lmF)
        band *= vig[..., None]
        band += rng.normal(0, 0.004, (y1 - y0, w, 1)).astype(np.float32)
        out[y0:y1] = np.clip(band * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(out)


def base_plate(cam):
    """civ_sheet.base_plate 와 같은 마감(현대 국경 점선 + 해안선) — 카메라만 인자."""
    raw = z8_crop(cam)
    lm = BE.land_mask(cam)
    img = grade_wh(raw, lm).convert("RGBA")
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _nm, g in BE.countries():
        for gg in getattr(g, "geoms", [g]):
            if gg.geom_type != "Polygon":
                continue
            pts = cam.ring(gg.exterior.coords)
            if len(pts) < 2:
                continue
            BE._dashed(d, [(p[0] + 1.1 * S, p[1] + 1.1 * S) for p in pts],
                       (0, 0, 0, 26), int(2.0 * S), (9, 7))
            BE._dashed(d, pts, (236, 243, 250, 34), int(1.5 * S), (9, 7))
    img.alpha_composite(lay)
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for g in getattr(BE.land(), "geoms", [BE.land()]):
        if g.geom_type != "Polygon":
            continue
        pts = cam.ring(g.exterior.coords)
        if len(pts) > 1:
            d.line(pts, fill=BE.SEA_LINE + (100,), width=int(2.1 * S), joint="curve")
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.6 * S)))
    return dict(img=img, lm=lm)


# ------------------------------------------------------------------ text tiles
def el_cam(cam, lon, lat, fx=0.45, fy=0.45):
    """판과 같은 px/deg, 앵커가 캔버스 (fx,fy) 에 오는 임시 카메라.

    span 을 판 전체 폭이 아니라 'CW 픽셀 / 판 px·deg' 로 잡아야 글자 크기가
    v3.1(1620 캔버스)과 같아진다.
    """
    span = CW * cam.x_span / cam.w
    y_span = span * CH / CW
    lon0 = lon - fx * span
    y_top = BE._merc(lat) + fy * y_span
    return BE.Cam(lon0, lon0 + span, BE._lat(y_top), w=CW, h=CH)


def _tile(canv, rect, ax, ay, pad=46):
    """rect 은 1080 그리드 단위 — 캔버스(1620) 픽셀로 바꿔서 자르고,
    실제 잉크(alpha>20)까지만 남겨 QC rect 가 투명 여백으로 부풀지 않게 한다."""
    rect = (rect[0] * S, rect[1] * S, rect[2] * S, rect[3] * S)
    x0 = int(max(0, math.floor(rect[0] - pad)))
    y0 = int(max(0, math.floor(rect[1] - pad)))
    x1 = int(min(CW, math.ceil(rect[2] + pad)))
    y1 = int(min(CH, math.ceil(rect[3] + pad)))
    t = canv.crop((x0, y0, x1, y1))
    bb = t.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()
    if bb:
        t = t.crop(bb)
        x0, y0 = x0 + bb[0], y0 + bb[1]
    return dict(img=t, ox=ax - x0, oy=ay - y0, w=t.width, h=t.height)


def bake_tiles(tag, cut, pcam, accent):
    """배너·지역명·바다명·충돌 표식을 요소별 타일로 — 앵커에 붙여 매 프레임 이동."""
    tiles = []
    pad = 46
    ovr = LABEL_OVR.get(tag, {})

    def one(kind, lon, lat, draw, name):
        c = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        ec = el_cam(pcam, lon, lat)
        rect = draw(c, ec)
        ax, ay = ec.px(lon, lat)
        t = _tile(c, rect, ax, ay, pad)
        rx, ry = pcam.px(lon, lat)
        t.update(kind=kind, name=name, anchor=(lon, lat),
                 ref_rect=(rx - t["ox"], ry - t["oy"], rx - t["ox"] + t["w"],
                           ry - t["oy"] + t["h"]),
                 tile_rect=rect)
        tiles.append(t)

    for (lon, lat, txt, opt, hp) in cut["cities"]:
        kw = {k: v for k, v in opt.items() if not k.startswith("pl_")}
        kw.update(ovr.get("city", {}).get(txt, {}))
        one("banner", lon, lat,
            lambda c, ec, lon=lon, lat=lat, txt=txt, kw=kw:
            C.banner(c, ec, lon, lat, txt, accent, **kw), txt)
    if cut["clash"]:
        cl = ovr.get("clash", cut["clash"])
        lon, lat, sc = cl
        one("clash", lon, lat, lambda c, ec, lon=lon, lat=lat, sc=sc:
            C.clash(c, ec, lon, lat, scale=sc), "CLASH")
    for key in ("region", "region2"):
        spec = ovr.get(key, cut.get(key))
        if spec:
            nm, lon, lat, size = spec
            one("region", lon, lat,
                lambda c, ec, nm=nm, lon=lon, lat=lat, size=size:
                BC.region_label_v3(c, ec, nm, lon, lat, size=size, tracking=0.34,
                                   tag=f"REGION-{nm}"), nm)
    seaspec = ovr.get("sea", cut["sea"])
    stx, slon, slat, ssz, sal, stag = seaspec
    one("sea", slon, slat, lambda c, ec: C.sea_label(c, stx, slon, slat, ec, size=ssz,
                                                     alpha=sal, tag=stag), stx)
    return tiles


def bake_header(tag, cut, accent):
    c = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    rects = C.header(c, cut["name"], cut["year"], cut["hook"], accent,
                     overline=cut["overline"], name_max=980.0, scrim=0.0, bot_scrim=0.0)
    bb = (min(r[0] for r in rects) * S, min(r[1] for r in rects) * S,
          max(r[2] for r in rects) * S, max(r[3] for r in rects) * S)
    x0 = int(max(0, math.floor(bb[0] - 26)))
    y0 = int(max(0, math.floor(bb[1] - 26)))
    x1 = int(min(CW, math.ceil(bb[2] + 26)))
    y1 = int(min(CH, math.ceil(bb[3] + 26)))
    t = dict(img=c.crop((x0, y0, x1, y1)), ox=0, oy=0, w=x1 - x0, h=y1 - y0)
    t.update(kind="header", name="HEADER", rects=[tuple(v * S for v in r) for r in rects],
             box=(x0, y0, x1, y1))
    return t


# ------------------------------------------------------------------ plate cache
def _sig():
    """판 캐시 서명 — 에셋 모듈이 바뀌면 자동 무효화, 이 파일은 LAYER_VER 로 관리."""
    h = hashlib.md5(LAYER_VER.encode())
    for f in ("bible3_civ.py", "civ_sheet.py", "bible3b_plan.py",
              "bible_empires.py", "civ_docu.py"):
        p = HERE / f
        h.update(f.encode())
        h.update(str(int(p.stat().st_mtime)).encode())
    return h.hexdigest()[:12]


def plate_window(tag):
    return BQ.plate_window(PLAN, tag)


def plate_cam(tag):
    w = plate_window(tag)
    return BE.Cam(w["lon0"], w["lon1"], w["top_lat"], w=w["w"], h=w["h"])


def build_plate(tag):
    cut = CUTS[tag]
    accent = C.COL[cut["key"]]["br"]
    pcam = plate_cam(tag)
    d = PDIR / tag
    d.mkdir(parents=True, exist_ok=True)
    print(f"[plate {tag}] {pcam.w}x{pcam.h} lon {pcam.lon0:.2f}-{pcam.lon1:.2f}", flush=True)
    base = base_plate(pcam)
    img = base["img"]

    terr = Image.new("RGBA", (pcam.w, pcam.h), (0, 0, 0, 0))
    wash = Image.new("RGBA", (pcam.w, pcam.h), (0, 0, 0, 0))
    bdict = dict(img=img, rgb=np.asarray(img.convert("RGB")), land=base["lm"])
    for key, pal, alpha in cut["terr"]:
        if key == "ghost":
            for gk in cut["ghost"]:
                C.territory(terr, bdict, pcam, BC.geom(gk), pal, alpha=alpha, border=False)
                C.territory(wash, bdict, pcam, BC.geom(gk), pal, alpha=alpha, border=False)
        else:
            C.territory(terr, bdict, pcam, BC.geom(key), pal, alpha=alpha)
            C.territory(wash, bdict, pcam, BC.geom(key), pal, alpha=alpha, border=False)
    del bdict

    riv = Image.new("RGBA", (pcam.w, pcam.h), (0, 0, 0, 0))
    BE.rivers_on_top(riv, pcam, alpha=150)

    briv = img.copy()
    briv.alpha_composite(riv)
    stack = briv.copy()
    stack.alpha_composite(terr)

    cover = None
    if cut.get("cover"):
        cv = img.copy()
        cv.alpha_composite(terr)
        if cut["cover"].get("borders"):
            # f0 은 1620 캔버스(S2 67.5 px/deg) 기준 반경 — 판 해상도에 맞춰 늘린다
            f0 = 330.0 * (pcam.w / pcam.x_span) / 67.5
            BC.cover_borders(cv, pcam, cut["ghost"], focus=cut["cities"][0][:2], f0=f0)
        cover = cv.convert("RGB")

    # 번짐 원점 — 경로 종점(없으면 충돌지, 없으면 예루살렘)
    if cut["route"]:
        origin = (cut["route"][-1][0], cut["route"][-1][1])
    elif cut.get("clash"):
        origin = (cut["clash"][0], cut["clash"][1])
    else:
        origin = JER
    tiles = bake_tiles(tag, cut, pcam, accent)
    head = bake_header(tag, cut, accent)

    img.save(d / "base.png")
    briv.convert("RGB").save(d / "briv.png")
    stack.convert("RGB").save(d / "stack.png")
    terr.save(d / "terr.png")
    wash.save(d / "wash.png")
    if cover is not None:
        cover.save(d / "cover.png")
    (d / "tiles").mkdir(exist_ok=True)
    meta_t = []
    for i, t in enumerate(tiles):
        nm = f"{i:02d}_{t['kind']}_{t['name'].replace(' ', '_')}.png"
        t["img"].save(d / "tiles" / nm)
        meta_t.append({k: v for k, v in t.items() if k != "img"} | dict(file=nm))
        t["file"] = nm
    head["img"].save(d / "tiles/header.png")
    meta = dict(sig=_sig(), cam=dict(lon0=pcam.lon0, lon1=pcam.lon1, top_lat=pcam.top_lat,
                                     w=pcam.w, h=pcam.h),
                tiles=meta_t,
                header={k: v for k, v in head.items() if k != "img"} | dict(file="header.png"),
                origin=[origin[0], origin[1]])
    (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(f"[plate {tag}] tiles {len(tiles)} + header", flush=True)
    return _load_plate(tag)


def _load_plate(tag):
    d = PDIR / tag
    meta = json.loads((d / "meta.json").read_text())
    c = meta["cam"]
    pcam = BE.Cam(c["lon0"], c["lon1"], c["top_lat"], w=c["w"], h=c["h"])
    out = dict(tag=tag, cam=pcam, meta=meta,
               briv=Image.open(d / "briv.png").convert("RGB"),
               stack=Image.open(d / "stack.png").convert("RGB"),
               terr=Image.open(d / "terr.png").convert("RGBA"),
               wash=Image.open(d / "wash.png").convert("RGBA"),
               base=Image.open(d / "base.png").convert("RGBA"),
               cover=(Image.open(d / "cover.png").convert("RGB") if (d / "cover.png").exists()
                      else None))
    tiles = []
    for t in meta["tiles"]:
        t = dict(t)
        t["img"] = Image.open(d / "tiles" / t["file"]).convert("RGBA")
        tiles.append(t)
    h = dict(meta["header"])
    h["img"] = Image.open(d / "tiles" / h["file"]).convert("RGBA")
    out["tiles"], out["header"] = tiles, h
    # 번짐 거리장 — 판 좌표계(px)에서 한 번만
    a = np.asarray(out["terr"].getchannel("A")).astype(np.float32) / 255.0
    ox, oy = pcam.px(*meta["origin"])
    ox = int(min(max(ox, 0), pcam.w - 1))
    oy = int(min(max(oy, 0), pcam.h - 1))
    seed = np.ones(a.shape, bool)
    seed[oy, ox] = False
    out["dist"] = ndimage.distance_transform_edt(seed).astype(np.float32)
    out["alpha"] = a
    ins = a > 0.02
    out["dmax"] = float(out["dist"][ins].max()) if ins.any() else 0.0
    return out


def statics(tag):
    d = PDIR / tag
    if not (d / "meta.json").exists() or json.loads((d / "meta.json").read_text())["sig"] != _sig():
        return build_plate(tag)
    return _load_plate(tag)


# ------------------------------------------------------------------ camera → plate
def src_box(pcam, cam):
    ppd = pcam.w / pcam.x_span
    x0 = (cam.lon0 - pcam.lon0) * ppd
    x1 = (cam.lon1 - pcam.lon0) * ppd
    y0 = (pcam.y_top - cam.y_top) * ppd
    y1 = y0 + cam.y_span * ppd
    return (x0, y0, x1, y1)


def warp(pimg, pcam, cam, mode=None):
    b = src_box(pcam, cam)
    w, h = pimg.size
    b = (max(0.0, min(b[0], w - 1)), max(0.0, min(b[1], h - 1)),
         min(float(w), max(b[2], 1)), min(float(h), max(b[3], 1)))
    out = pimg.resize((CW, CH), mode or Image.LANCZOS, box=b)
    return out if out.mode == "RGBA" else out.convert("RGBA")


# ------------------------------------------------------------------ docu unit
def unit_tiles(aid, hh, sat=BC.UNIT_SAT):
    """bible3_video.unit_tiles 와 같은 식 — 캔버스(1620) 배율로만 다시 분해."""
    sp = Image.open(ASSETS / f"{aid}.png").convert("RGBA")
    sp = sp.crop(sp.getbbox())
    sc = hh / sp.height
    sp = sp.resize((max(1, round(sp.width * sc)), max(1, round(hh))), Image.LANCZOS)
    arr = np.asarray(sp).astype(np.float32)
    rgb, al = arr[..., :3], arr[..., 3:4]
    L = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    rgb = L[..., None] + (rgb - L[..., None]) * sat
    rgb = np.clip((rgb - 128.0) * 1.05 + 128.0 + 1.0, 0, 255)
    sprite = Image.fromarray(np.dstack([rgb, al]).astype(np.uint8), "RGBA")
    w, h = sprite.size
    fx = fy = 0.0
    ground = Image.new("RGBA", (w * 4, h * 2), (0, 0, 0, 0))
    gx, gy = w * 2, h
    sc_ = Image.new("L", ground.size, 0)
    ImageDraw.Draw(sc_).ellipse([gx - w * 0.80, gy - h * 0.74, gx + w * 0.80, gy + h * 0.14],
                                fill=46)
    sc_ = sc_.filter(ImageFilter.GaussianBlur(15.0 * S))
    lay = Image.new("RGBA", ground.size, (6, 7, 10, 0))
    lay.putalpha(sc_)
    ground.alpha_composite(lay)
    rx_s, ry_s = w * CD.SH_SOFT, max(3.3, h * 0.052) * S
    m = Image.new("L", ground.size, 0)
    ImageDraw.Draw(m).ellipse([gx - rx_s, gy - ry_s, gx + rx_s, gy + ry_s], fill=170)
    m = m.filter(ImageFilter.GaussianBlur(7.0 * S))
    lay = Image.new("RGBA", ground.size, (8, 9, 12, 0))
    lay.putalpha(m.point(lambda v: int(v * 0.52)))
    ground.alpha_composite(lay, (0, int(2 * S)))
    rx_c, ry_c = w * CD.SH_CORE, max(2.0, h * 0.024) * S
    m = Image.new("L", ground.size, 0)
    ImageDraw.Draw(m).ellipse([gx - rx_c, gy - ry_c, gx + rx_c, gy + ry_c], fill=190)
    m = m.filter(ImageFilter.GaussianBlur(2.4 * S))
    lay = Image.new("RGBA", ground.size, (6, 7, 9, 0))
    lay.putalpha(m.point(lambda v: int(v * 0.60)))
    ground.alpha_composite(lay)
    bb = ground.getbbox()
    return dict(sprite=sprite, ground=ground.crop(bb), g_off=(bb[0] - gx, bb[1] - gy),
                w=w, h=h)


class March:
    """경로를 따라 도착하는 유닛 — 정지 앵커에 정확히 멈춘다 (v3.1 UnitMove 계승).

    위치 계산은 컷 키프레임 카메라(px = 캔버스 px)에서 하고, 프레임마다 현재 카메라로
    다시 투영한다. 스프라이트 크기는 화면 고정 — 줌해도 유닛이 커지지 않는다.
    """

    OFFS = (16.0, -16.0, 26.0, -26.0)

    def __init__(self, tag, cut, spec, ref):
        aid, lon, lat, sc = spec
        self.tag, self.aid = tag, aid
        self.t = unit_tiles(aid, BC.UNIT_H * sc * S)
        self.ref = ref
        self.lon, self.lat = lon, lat
        self.ax, self.ay = ref.px(lon, lat)
        self.arr = PCUT[tag]["arr_t"]
        self.mode, self.off = "still", 0.0
        self.s_start = self.s_end = 0.0
        self.A = self.B = (self.ax, self.ay)
        self.N = (0.0, 0.0)
        self.total = 0.0
        self.clear = 0
        self.path = None
        if cut["route"]:
            wl = BE.catmull(cut["route"], 240)
            self.path = np.array([ref.px(lo, la) for lo, la in wl], np.float32)
            seg = np.linalg.norm(np.diff(self.path, axis=0), axis=1)
            self.cum = np.concatenate([[0.0], np.cumsum(seg)])
            self.total = float(self.cum[-1])
            d = ((self.path - np.array([self.ax, self.ay])) ** 2).sum(1)
            self.s_end = float(self.cum[int(d.argmin())])

    # -- geometry
    def _at(self, s):
        s = min(max(s, 0.0), self.total)
        i = int(np.searchsorted(self.cum, s))
        i = min(max(i, 1), len(self.cum) - 1)
        f = (s - self.cum[i - 1]) / max(1e-6, self.cum[i] - self.cum[i - 1])
        p = self.path[i - 1] + (self.path[i] - self.path[i - 1]) * f
        tg = self.path[i] - self.path[i - 1]
        n = float(np.linalg.norm(tg)) or 1.0
        return float(p[0]), float(p[1]), (float(tg[1]) / n, -float(tg[0]) / n), (tg / n)

    def rect_at(self, x, y):
        g = self.t
        return (x - g["w"] / 2, y - g["h"], x + g["w"] / 2, y)

    def _path_pose(self, s, u, off):
        x, y, n, _t = self._at(s)
        x += n[0] * off
        y += n[1] * off
        ap = smooth((u - 0.62) / 0.38)
        if ap > 0:
            x += (self.ax - x) * ap
            y += (self.ay - y) * ap
        return x, y

    def _line_pose(self, u, off):
        e = smooth(u)
        bow = math.sin(math.pi * min(1.0, u)) * off
        return (self.A[0] + (self.B[0] - self.A[0]) * e + self.N[0] * bow,
                self.A[1] + (self.B[1] - self.A[1]) * e + self.N[1] * bow)

    def pose(self, u):
        if self.mode == "path":
            return self._path_pose(self.s_start + (self.s_end - self.s_start) * u, u, self.off)
        if self.mode == "line":
            return self._line_pose(u, self.off)
        return self.ax, self.ay

    def _hits(self, rects, n=72):
        h = 0
        for k in range(n):
            u = k / (n - 1.0)
            if any(_ov(self.rect_at(*self.pose(u)), b, 3.0) for b in rects):
                h += 1
        return h

    def _probe(self, **kw):
        p = type(self).__new__(type(self))
        p.__dict__.update(self.__dict__)
        p.__dict__.update(kw)
        return p

    def prepare(self, rects):
        cands = []
        if self.path is None:
            # 경로가 없는 컷(03) — 앵커로 걸어 들어오는 진입만 자동 선택
            for dx, dy in ((1.0, 0.30), (-1.0, 0.30), (0.55, 1.0), (0.0, 1.0),
                           (-0.55, 1.0), (1.0, -0.35)):
                for L in (150.0, 110.0, 80.0, 56.0, 38.0):
                    A_ = (self.ax + dx * L, self.ay + dy * L)
                    pr = self._probe(mode="line", off=0.0, A=A_, B=(self.ax, self.ay),
                                     N=(0.0, 1.0))
                    if any(_ov(pr.rect_at(*pr.pose(0.0)), bb, 3.0) for bb in rects):
                        continue
                    cands.append(("line", 1.0, A_, L, pr._hits(rects)))
        if self.path is not None and self.total > 0:
            for off in self.OFFS:
                for L in (self.s_end, 200.0, 150.0, 110.0, 80.0, 56.0, 38.0):
                    if L <= 2:
                        continue
                    s0 = max(0.0, self.s_end - L)
                    if any(_ov(self.rect_at(*self._path_pose(s0, 0.0, off)), bb, 3.0)
                           for bb in rects):
                        continue
                    pr = self._probe(mode="path", off=off, s_start=s0)
                    cands.append(("path", off, s0, self.s_end - s0, pr._hits(rects)))
            _x, _y, _n, tg = self._at(self.s_end)
            DIRS = [(-tg[0], -tg[1], 0), (_n[0], _n[1], 1), (-_n[0], -_n[1], 1),
                    (tg[0], tg[1], 2)]
            for dx, dy, rank in DIRS:
                for L in (150.0, 110.0, 80.0, 56.0, 38.0, 26.0):
                    A_ = (self.ax + dx * L, self.ay + dy * L)
                    pr = self._probe(mode="line", off=0.0, A=A_, B=(self.ax, self.ay), N=_n)
                    if any(_ov(pr.rect_at(*pr.pose(0.0)), bb, 3.0) for bb in rects):
                        continue
                    cands.append(("line", float(rank), A_, L, pr._hits(rects)))
        if not cands:
            self.clear = 0
            return
        cands.sort(key=lambda c: (c[4], (c[1] if isinstance(c[1], float) else min(abs(c[1]), 2.0)),
                                  -c[3]))
        mode, off, arg, L, hits = cands[0]
        self.rank = off
        self.off = 0.0 if mode == "line" else off
        self.mode, self.clear, self.travel = mode, hits, L
        if mode == "path":
            self.s_start = arg
        else:
            self.A = arg

    # -- frame
    def ref_pos(self, t):
        c = PCUT[self.tag]
        m0, m1 = c["relay"]["march"]
        # 컷 앞 0.18초는 카메라가 아직 이전 창에서 움직이는 중 — 유닛은 그 뒤에 나타난다
        a = smooth((t - c["t0"] - 0.18) / 0.20)
        if self.mode == "still" or m1 is None:
            return self.ax, self.ay, a
        u = 0.0 if t <= m0 else smooth(min(1.0, (t - m0) / max(0.15, m1 - m0)))
        x, y = self.pose(u)
        return x, y, a

    def draw(self, img, cam, t):
        x, y, a = self.ref_pos(t)
        if a <= 0.28:
            return None
        lon = BC.cam_lon(self.ref, x)
        lat = BC.cam_lat(self.ref, y)
        cx, cy = cam.px(lon, lat)
        g = self.t
        bob = 0.9 * S * math.sin(2 * math.pi * (t * 1.9 + 0.2)) if self.mode != "still" else 0.0
        gl, spr = g["ground"], g["sprite"]
        a2 = a * hud_alpha((cx - g["w"] / 2, cy - g["h"], cx + g["w"] / 2, cy), top=385.0)
        if a2 <= 0.28:
            return None
        a = a2
        if a < 0.995:
            spr = spr.copy()
            spr.putalpha(spr.getchannel("A").point(lambda v: int(v * a)))
            gl = gl.copy()
            gl.putalpha(gl.getchannel("A").point(lambda v: int(v * a)))
        img.paste(gl, (int(round(cx + g["g_off"][0])), int(round(cy + g["g_off"][1]))), gl)
        img.paste(spr, (int(round(cx - g["w"] / 2)), int(round(cy - g["h"] - bob))), spr)
        return (cx - g["w"] / 2, cy - g["h"], cx + g["w"] / 2, cy)


# ------------------------------------------------------------------ statics per cut
_CACHE: dict = {}


def st_cut(tag):
    if tag in _CACHE:
        return _CACHE[tag]
    if len(_CACHE) >= 3:
        for k in list(_CACHE):
            if k != tag:
                _CACHE.pop(k)
                break
        gc.collect()
    p = statics(tag)
    cut = CUTS[tag]
    ref = p["cam"]
    units = [March(tag, cut, spec, ref) for spec in cut["units"]]
    text_rects = [t["ref_rect"] for t in p["tiles"] if t["kind"] in
                  ("banner", "region", "sea", "clash")]
    for u in units:
        u.prepare(text_rects)
    # 경로 — 요소 rect 를 피해서 잘라낸 세계 좌표 다각선 (v3.1 route_samples 계승)
    route = None
    if cut["route"]:
        canvas = [ref.px(*pt) for pt in cut["route"]]
        keep = BC.trim_ends(canvas, [tuple(r) for r in text_rects]
                            + [u.rect_at(u.ax, u.ay) for u in units], pad=7.0 * S)
        if len(keep) >= 2:
            world = [(BC.cam_lon(ref, x), BC.cam_lat(ref, y)) for x, y in keep]
            route = [ref.px(*pt) for pt in BE.catmull(world, 220)]
    p.update(units=units, route=route, sub=BV.Sub(PCUT[tag]), pc=PCUT[tag], cut=cut,
             dashed=bool(cut.get("route_dashed", False)))
    _CACHE[tag] = p
    return p


# ------------------------------------------------------------------ cover hook
def pulse_draw(img, cam, t):
    """★ 예루살렘 4겹 펄스 — v3.1 식 그대로, 캔버스 좌표만 카메라로."""
    if t < 0.08:
        return []
    radii0 = (22.0 * S, 46.0 * S, 78.0 * S, 116.0 * S)
    life = 0.90
    u_all = ease_out((t - 0.08) / life)
    settle = u_all >= 0.999
    rmax = int(max(radii0) * 2.2 + 24 * S)
    tile = Image.new("RGBA", (2 * rmax, 2 * rmax), (0, 0, 0, 0))
    cx = cy = rmax
    accent = (240, 202, 136)
    rg = 108.0 * S
    a0 = 0.86 * min(1.0, (t - 0.08) / 0.14)
    if settle:
        a0 *= 0.62
    yy, xx = np.mgrid[0:2 * rmax, 0:2 * rmax].astype(np.float32)
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / rg
    halo = (np.clip(1.0 - dist, 0, 1) ** 2.0 * a0 * 255).clip(0, 255).astype(np.uint8)
    lay = np.zeros((2 * rmax, 2 * rmax, 4), np.uint8)
    lay[..., 0], lay[..., 1], lay[..., 2] = accent
    lay[..., 3] = halo
    tile.alpha_composite(Image.fromarray(lay, "RGBA"))
    d = ImageDraw.Draw(tile)
    lo = Image.new("L", tile.size, 0)
    dl = ImageDraw.Draw(lo)
    rects = []
    jx, jy = cam.px(*JER)
    for i, r0 in enumerate(radii0):
        if settle:
            r = r0 * (1.0 + 0.030 * math.sin(2 * math.pi * (t - 1.0) / 2.3 + i * 0.55))
            a = int(244 * (0.74 ** i) * 0.86)
            wpx = max(1, int(round((3.4 - 0.38 * i) * S)))
            under = int(90 * (0.8 ** i))
        else:
            u = min(1.0, max(0.0, (t - (0.10 + 0.055 * i)) / 0.72))
            e = ease_out(u)
            r = r0 * (0.22 + 1.95 * e)
            amp = min(1.0, u / 0.06) * (1.0 if u < 0.72 else max(0.0, (1 - u) / 0.28) ** 0.8)
            a = int(250 * (0.85 ** i) * amp)
            wpx = max(2, int(round((5.4 - 0.60 * i) * S * (1.0 - 0.35 * e))))
            under = int(110 * amp)
        if a <= 2 or r <= 1:
            continue
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(26, 18, 8, under), width=wpx + 2)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=accent + (a,), width=wpx)
        dl.ellipse([cx - r, cy - r, cx + r, cy + r], outline=a, width=wpx + 2)
        rects.append((jx - r, jy - r, jx + r, jy + r))
    if not settle and rects:
        bl = lo.filter(ImageFilter.GaussianBlur(7.0 * S)).point(lambda v: int(v * 0.55))
        glow = Image.new("RGBA", tile.size, accent + (0,))
        glow.putalpha(bl)
        tile.alpha_composite(glow)
    img.paste(tile, (int(jx) - rmax, int(jy) - rmax), tile)
    return rects


_YY = np.mgrid[0:CH, 0:CW][0].astype(np.float32)


def cover_wipe(img, cam, cover, t):
    """5제국 경계 방사형 점등 (v3.1) — 예루살렘 거리장으로 켜진다."""
    u = (t - 0.10) / 0.62
    if u <= 0:
        return 0.0
    if u >= 1.0:
        img.paste(cover.convert("RGBA"))
        return 1.0
    jx, jy = cam.px(*JER)
    yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
    dj = np.sqrt((xx - jx) ** 2 + (yy - jy) ** 2)
    dmax = float(np.sqrt(max(jx, CW - jx) ** 2 + max(jy, CH - jy) ** 2)) + 30 * S
    R = (u ** 0.88) * dmax
    m = np.clip((R - dj) / (90.0 * S), 0.0, 1.0)[..., None]
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    b = np.asarray(cover.convert("RGB")).astype(np.float32)
    img.paste(Image.fromarray((a * (1 - m) + b * m).astype(np.uint8)).convert("RGBA"))
    core = np.clip(1.0 - np.abs(dj - R) / (55.0 * S), 0.0, 1.0) ** 1.3 * 0.36 * (1 - u) ** 0.45
    halo = np.clip(1.0 - np.abs(dj - R) / (200.0 * S), 0.0, 1.0) ** 2.0 * 0.20 * (1 - u) ** 0.7
    wv = ((core + halo) * 255).clip(0, 255).astype(np.uint8)
    if int(wv.max()) > 3:
        gold = Image.new("RGB", (CW, CH), (255, 230, 182))
        img.paste(gold, (0, 0), Image.fromarray(wv))
    return float(u)


def _ring_tile(r, a, w=2):
    n = int(2 * r + 10)
    tile = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    c = n / 2.0
    d.ellipse([c - r, c - r, c + r, c + r], outline=(30, 22, 12, int(a * 0.55)), width=w + 2)
    d.ellipse([c - r, c - r, c + r, c + r], outline=(255, 224, 168, int(a)), width=w)
    return tile


def arrival_pulse(img, u, x, y, big=1.0):
    if u <= 0 or u >= 1:
        return []
    out = []
    for k, (r0, r1, a0) in enumerate(((10, 62, 238), (4, 30, 170))):
        r = (r0 + (r1 - r0) * ease_out(min(1.0, u * (1.0 + 0.15 * k)))) * S * big
        a = a0 * (1 - u) ** 1.6
        if a < 3:
            continue
        tile = _ring_tile(r, a, max(2, int((2 if k == 0 else 3) * S)))
        img.paste(tile, (int(x - tile.width / 2), int(y - tile.height / 2)), tile)
        out.append((x - r, y - r, x + r, y + r))
    return out


def jer_pulse(img, cam, t, t0, a0=150):
    """도착 이후 예루살렘 펄스 — 2.0초 주기로 잔잔하게 계속 산다."""
    if t < t0:
        return []
    ph = ((t - t0) % 2.0) / 2.0
    jx, jy = cam.px(*JER)
    out = []
    for k in range(2):
        u = (ph + k * 0.5) % 1.0
        r = (10 + 34 * ease_out(u)) * S
        a = a0 * (1 - u) ** 1.7
        if a < 3:
            continue
        tile = _ring_tile(r, a, max(1, int(1.6 * S)))
        img.paste(tile, (int(jx - tile.width / 2), int(jy - tile.height / 2)), tile)
        out.append((jx - r, jy - r, jx + r, jy + r))
    return out


# ------------------------------------------------------------------ route
def route_prefix(pts, f):
    """다각선을 길이 비율 f 까지 자른다 (픽셀 좌표)."""
    if not pts or f <= 0:
        return []
    if f >= 1.0:
        return pts
    acc = 0.0
    total = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    target = total * f
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        d = math.dist(a, b)
        if acc + d >= target:
            t = (target - acc) / max(d, 1e-6)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            return out
        out.append(b)
        acc += d
    return out


def draw_route(img, cam, ref, pts, f, dashed=False):
    if not pts or f <= 0.001:
        return []
    sub = route_prefix(pts, f)
    if len(sub) < 2:
        return []
    # C.route 는 내부에서 다시 catmull(n=170) — 제어점이 170개를 넘으면 1점으로 붕괴한다.
    # 그래서 길이 균등 34점으로 줄여 넘긴다 (v3.1 route_v3 와 같은 제어점 밀도).
    if len(sub) > 34:
        idx = [round(i * (len(sub) - 1) / 33) for i in range(34)]
        sub = [sub[i] for i in sorted(set(idx))]
    world = [(BC.cam_lon(ref, x), BC.cam_lat(ref, y)) for x, y in sub]
    C.route(img, cam, world, color=(16, 12, 7), width=11.0, glow=False, chevrons=0,
            dashed=dashed, head=27)
    C.route(img, cam, world, dashed=dashed, chevrons=0, head=27)
    return [cam.px(*p) for p in world]


# ------------------------------------------------------------------ one frame
def frame(t, bare=False):
    c = BQ.cut_at(PLAN["cuts"], t)
    tag = c["tag"]
    st = st_cut(tag)
    cam = BQ.cam_for(PLAN, t)
    z = BQ.trans_at(PLAN, t)
    in_tr = bool(z and z["tag"] == tag)
    u_tr = 0.0 if not in_tr else (t - z["t0"]) / (z["t1"] - z["t0"])
    pcam = st["cam"]
    dyn = []

    # ---- ① 지도
    if st["cover"] is not None:
        img = warp(st["base"], pcam, cam).copy()
        if t >= 0.10:
            cov = warp(st["cover"], pcam, cam)
            cover_wipe(img, cam, cov, t)
    elif in_tr:
        img = warp(st["briv"], pcam, cam).copy()
        # 이전 제국 잔상 (알파 1→0)
        prev = st_cut(z["prev"])
        pw = warp(prev["wash"], prev["cam"], cam)
        k = 1.0 - smooth(u_tr * 1.02)
        if k > 0.01:
            a = np.asarray(pw.getchannel("A")).astype(np.float32) * k
            pw.putalpha(Image.fromarray(a.clip(0, 255).astype(np.uint8)))
            img.alpha_composite(pw, (0, 0))
        # 이번 컷 영토 번짐
        R = ease_out(u_tr) * (st["dmax"] + TRANS_EDGE * 1.5 * S)
        if R > 0:
            img.alpha_composite(spread_img(st, R, cam))
    else:
        img = warp(st["stack"], pcam, cam).copy()

    # ---- ② 상단 포그 (화면 고정)
    img.alpha_composite(TOPFOG, (0, 0))

    # ---- ③ 표지 훅
    if st["cover"] is not None:
        for r in pulse_draw(img, cam, t):
            dyn.append(("PULSE", r))
        if t > 1.55:                      # 표지 정착 후에도 예루살렘 리플이 계속 산다
            for r in jer_pulse(img, cam, t, 1.55, a0=120):
                dyn.append(("PULSE", r))

    if bare:
        out = img.convert("RGB")
        if t > TOTAL - 0.45:
            k = smooth((TOTAL - t) / 0.45)
            out = Image.fromarray((np.asarray(out).astype(np.float32) * k).astype(np.uint8))
        return out, dict(unit=[], sub=[], bad=[], band=[], tag=tag, trans=0.0, texts=[])

    # ---- ④ 진군 화살표 (실시간 드로잉) → 유닛
    rel = c["relay"]
    route_rects = []
    if st["route"] and st["pc"]["i"] > 0:
        a0, a1 = rel["arrow"]
        f = 0.0 if t < a0 else smooth((t - a0) / max(0.12, a1 - a0))
        pts = draw_route(img, cam, st["cam"], st["route"], f, st["dashed"])
        route_rects = [("ROUTE", (min(p[0] for p in pts), min(p[1] for p in pts),
                                  max(p[0] for p in pts), max(p[1] for p in pts)))] if pts else []

    unit_rects = []
    for un in st["units"]:
        r = un.draw(img, cam, t)
        if r:
            unit_rects.append(("UNIT", r))

    # ---- ⑤ 도착 링 + 목적지 배너 점등 + 예루살렘 펄스
    if c["arr_t"] and t >= c["arr_t"]:
        u = (t - c["arr_t"]) / 0.55
        tgt = LIGHT_TARGET.get(tag)
        # 도착 링은 '점등하는 배너' 자리에서 — 화살표가 놓는 곳과 같은 지점
        tl = [x for x in st["tiles"] if x["name"] == tgt] if tgt else []
        if tl:
            lon_a, lat_a = tl[0]["anchor"]
            cx, cy = cam.px(lon_a, lat_a)
        elif st["units"]:
            ux, uy, _a = st["units"][0].ref_pos(t)
            cx, cy = cam.px(BC.cam_lon(st["cam"], ux), BC.cam_lat(st["cam"], uy))
        else:
            cx, cy = cam.px(*JER)
        for r in arrival_pulse(img, u, cx, cy):
            dyn.append(("ARRIVAL", r))
        for r in jer_pulse(img, cam, t, c["arr_t"] + 0.20):
            dyn.append(("JERPULSE", r))

    # ---- ⑥ 텍스트 타일 (배너·지역명·바다명) — 현재 컷 + 전환 중 이전 컷 크로스
    texts = []
    prev_tiles = []
    if in_tr and u_tr < UI_CROSS / max(1e-6, c["dur"]):
        prev_tiles = st_cut(z["prev"])["tiles"]
    draw_tiles(img, cam, st["tiles"], t, c, cross_prev=prev_tiles,
               u_cross=(u_tr * c["dur"]) / UI_CROSS if prev_tiles else 1.0,
               texts=texts, dyn=dyn)

    # ---- ⑦ 헤더 0.15초 크로스 + 슬라이드
    draw_header(img, cam, st, t, c, z if in_tr else None, u_tr, texts, dyn)

    # ---- ⑧ 1줄 자막
    sub_a = 1.0 if t >= c["line_t0"] - 0.10 else 0.0
    if sub_a > 0:
        sub_a *= smooth((t - (c["line_t0"] - 0.10)) / 0.16)
        sub_a *= 1.0 - smooth((t - (c["t1"] - 0.10)) / 0.10)
    sub_rects = [("SUB", tuple(v * S for v in r)) for r in st["sub"].draw(img, t, sub_a)]

    out = img if img.mode == "RGB" else img.convert("RGB")
    if t > TOTAL - 0.45:
        fade = smooth((TOTAL - t) / 0.45)
        out = Image.fromarray((np.asarray(out).astype(np.float32) * fade).astype(np.uint8))

    # ---- QC: 요소 rect 교차 + 하단 밴드
    stat = [(tg, r) for tg, r in texts]
    bad = []
    for ta, a in unit_rects:
        for tb, b in stat:
            if _ov(a, b, 2.0):
                bad.append((ta, tb))
        for tb, b in sub_rects:
            if _ov(a, b, 2.0):
                bad.append((ta, tb))
    for ta, a in sub_rects:
        for tb, b in stat:
            if _ov(a, b, 2.0):
                bad.append((ta, tb))
    for ta, a in stat:
        for tb, b in stat:
            if ta < tb and _ov(a, b, 2.0):
                bad.append((ta, tb))
    band = [tg for tg, r in unit_rects + sub_rects if r[3] / S > BOTTOM_CLEAN]
    band += [tg for tg, r in stat if r[3] / S > BOTTOM_CLEAN]
    return out, dict(unit=[[tg, [round(v / S, 1) for v in r]] for tg, r in unit_rects],
                     sub=[[tg, [round(v / S, 1) for v in r]] for tg, r in sub_rects],
                     bad=bad, band=band, tag=tag,
                     trans=round(u_tr, 3) if in_tr else 0.0,
                     texts=[[tg, [round(v / S, 1) for v in r]] for tg, r in texts],
                     route=len(route_rects))


def spread_img(st, R, cam):
    """번짐 프레임 한 장 — 판 좌표에서 마스크·금빛 전선을 만들고 캔버스로 워프."""
    a = st["alpha"]
    d = st["dist"]
    edge = TRANS_EDGE * S
    m = np.clip((R - d) / edge, 0.0, 1.0) * a
    band = np.clip(1.0 - np.abs(d - R) / (edge * 1.15), 0.0, 1.0) * a * 0.42 \
        * (1.0 - R / (st["dmax"] + edge * 1.5)) ** 0.5
    rgb = np.asarray(st["terr"].convert("RGB")).astype(np.float32)
    if float(band.max()) > 0.02:
        gold = np.array([255, 224, 168], np.float32)
        rgb = rgb * (1 - band[..., None]) + gold * band[..., None]
    rgba = np.dstack([rgb.clip(0, 255), (m * 255).clip(0, 255)]).astype(np.uint8)
    lay = Image.fromarray(rgba, "RGBA")
    return warp(lay, st["cam"], cam)


def _with_alpha(im, a):
    if a >= 0.995:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im


HUD_TOP = 300.0        # 1080 단위 — 헤더 아래
HUD_SUB = 1435.0       # 1080 단위 — 자막 패치 상단


def hud_alpha(rect, top=None):
    """지도 라벨이 HUD(제목대·자막대)나 프레임 가장자리로 들어가면 부드럽게 사라진다.

    라벨은 지도에 붙어 움직이므로, 카메라가 지나가며 글자가 반쯤 잘리는 대신
    깔끔하게 빠지도록 하는 장치다 (겹침 0 을 프레임 단위로 보장).
    """
    top = HUD_TOP if top is None else top
    x0, y0, x1, y1 = (rect[0] / S, rect[1] / S, rect[2] / S, rect[3] / S)
    a = 1.0 - smooth((y1 - HUD_SUB) / 45.0)
    a *= smooth((y0 - top + 60.0) / 60.0)
    a *= smooth((min(x0, 1080.0 - x1) + 30.0) / 60.0)
    return max(0.0, a)


def draw_tiles(img, cam, tiles, t, c, cross_prev=(), u_cross=1.0, texts=None, dyn=None):
    light = LIGHT_TARGET.get(c["tag"])
    arr = c["arr_t"]
    for tl in tiles:
        ax, ay = cam.px(*tl["anchor"])
        cx, cy = ax - tl["ox"], ay - tl["oy"]
        rect = (cx, cy, cx + tl["w"], cy + tl["h"])
        alpha = hud_alpha(rect)
        # 전환 직후에는 이전 컷 배너가 0.15초에 걸쳐 위로 빠진다 (크로스)
        alpha *= smooth(u_cross)
        dy = (1.0 - smooth(u_cross)) * 0.06 * tl["h"]
        lit = bool(light and tl["name"] == light and arr and t >= arr)
        dt = (t - arr) if lit else 0.0
        pop = 1.0 + 0.11 * math.exp(-dt / 0.13) if lit else 1.0
        tile_img = tl["img"]
        px_, py_ = cx, cy + dy
        if pop > 1.002:
            tile_img = tile_img.resize((max(1, int(round(tl["w"] * pop))),
                                        max(1, int(round(tl["h"] * pop)))), Image.LANCZOS)
            px_ = ax - tl["ox"] * pop
            py_ = ay + dy - tl["oy"] * pop
        img.alpha_composite(_with_alpha(tile_img, alpha), (int(px_), int(py_)))
        if texts is not None and alpha > 0.25:
            texts.append((f"{tl['kind'].upper()}-{tl['name']}",
                          (px_, py_, px_ + tile_img.width, py_ + tile_img.height)))
        # 도착 배너 점등 — 금빛 헤일로가 피고 바가 금빛으로 달아오른다 + 살짝 커졌다 돌아온다
        if lit:
            g = math.exp(-dt / 0.22)
            if g > 0.02:
                gl = tl["_glow"] if "_glow" in tl else _make_glow(tl)
                if pop > 1.002:
                    gl = gl.resize((tile_img.width, tile_img.height), Image.LANCZOS)
                img.alpha_composite(_with_alpha(gl, min(1.0, 2.3 * g)),
                                    (int(px_), int(py_)))
                gold = Image.new("RGB", tile_img.size, (255, 216, 152))
                al = tile_img.getchannel("A").point(lambda v: int(min(255, v * 0.72 * g)))
                img.paste(gold, (int(px_), int(py_)), al)
                if dyn is not None:
                    dyn.append(("LIGHT", (px_, py_, px_ + tile_img.width,
                                          py_ + tile_img.height)))
    for tl in cross_prev:
        ax, ay = cam.px(*tl["anchor"])
        cx, cy = ax - tl["ox"], ay - tl["oy"] - 0.06 * tl["h"] * (1.0 - u_cross)
        img.alpha_composite(_with_alpha(tl["img"], 1.0 - u_cross), (int(cx), int(cy)))


def _make_glow(tl):
    """배너 타일의 윤곽을 금빛으로 번지게 한 헤일로 타일."""
    im = tl["img"]
    al = im.getchannel("A").filter(ImageFilter.GaussianBlur(9.0))
    al = al.point(lambda v: int(v * 0.85))
    glow = Image.new("RGBA", im.size, (255, 214, 150, 0))
    glow.putalpha(al)
    out = glow.copy()
    out.alpha_composite(im)
    tl["_glow"] = out
    return out


def draw_header(img, cam, st, t, c, z, u_tr, texts, dyn):
    h = st["header"]
    crop_x = h["box"][0]
    crop_y = h["box"][1]
    a_in = smooth((t - c["t0"]) / UI_CROSS) if c["i"] > 0 else 1.0
    dy_in = (1.0 - a_in) * 0.055 * h["h"]
    img.alpha_composite(_with_alpha(h["img"], a_in), (int(crop_x), int(crop_y + dy_in)))
    if texts is not None:
        for i, r in enumerate(h["rects"]):
            texts.append((f"HEADER{i + 1}", (r[0], r[1] + dy_in, r[2], r[3] + dy_in)))
    if z is not None and u_tr * c["dur"] < UI_CROSS:
        ph = st_cut(z["prev"])["header"]
        a_out = 1.0 - smooth((u_tr * c["dur"]) / UI_CROSS)
        dy = -(1.0 - a_out) * 0.05 * ph["h"]
        img.alpha_composite(_with_alpha(ph["img"], a_out),
                            (int(ph["box"][0]), int(ph["box"][1] + dy)))


# ------------------------------------------------------------------ top fog
def _topfog():
    yy = np.arange(CH, dtype=np.float32)[:, None] / S
    a1 = np.clip((560 - yy) / 560, 0, 1) ** 1.45 * 52.0
    a2 = np.clip((560 - yy) / (560 - 300), 0, 1) ** 1.05 * 150.0
    a = (a1 + a2 * (1 - a1 / 255.0)).clip(0, 255)
    arr = np.zeros((CH, 1, 4), np.uint8)
    arr[..., :3] = 5
    arr[..., 3] = a.astype(np.uint8)
    return Image.fromarray(arr).resize((CW, CH))


TOPFOG = _topfog()


# ------------------------------------------------------------------ io
def enc(f0, f1, path, crf=17):
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{CW}x{CH}", "-r", str(FPS), "-i", "-", "-an",
           "-vf", f"scale={W}:{H}:flags=lanczos",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
           "-pix_fmt", "yuv420p", "-g", "60", str(path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    qc = dict(f0=f0, f1=f1, frames=0, bad=[], band=[], max_unit=0, cuts={}, text_frames=[])
    for i in range(f0, f1):
        t = i / FPS
        img, d = frame(t)
        p.stdin.write(img.tobytes())
        qc["frames"] += 1
        qc["max_unit"] = max(qc["max_unit"], len(d["unit"]))
        qc["cuts"][d["tag"]] = qc["cuts"].get(d["tag"], 0) + 1
        if d["bad"] and len(qc["bad"]) < 40:
            qc["bad"].append([round(t, 3), d["bad"]])
        if d["band"]:
            qc["band"].append([round(t, 3), d["band"]])
        if d["texts"]:
            qc["text_frames"].append([round(t, 3), d["texts"]])
        if i % 60 == 0:
            print("frame", i, f"/{f1}", d["tag"], "bad", len(d["bad"]), flush=True)
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("ffmpeg failed")
    print(path, "done", round((f1 - f0) / FPS, 2), "s  bad", len(qc["bad"]),
          "band", len(qc["band"]), flush=True)
    return qc


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "still"
    if cmd == "plate":
        for tag in (sys.argv[2:] or [c["tag"] for c in BC.CUTS]):
            build_plate(tag)
    elif cmd == "still":
        t = float(sys.argv[2])
        p = Path(sys.argv[3]) if len(sys.argv) > 3 else OUT / f"still_{t:05.2f}.png"
        img, d = frame(t, bare=(len(sys.argv) > 4 and sys.argv[4] == "bare"))
        img.save(p)
        print(p, img.size, json.dumps({k: v for k, v in d.items() if k not in ("unit",)},
                                      ensure_ascii=False))
    elif cmd == "seg":
        f0, f1 = int(sys.argv[2]), int(sys.argv[3])
        p = Path(sys.argv[4])
        qc = enc(f0, f1, p)
        (OUT / f"qc_{f0:04d}.json").write_text(json.dumps(qc, ensure_ascii=False, indent=1))
