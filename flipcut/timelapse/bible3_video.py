#!/usr/bin/env python3
"""Bible 5 Empires v3.1 — the film (1080x1920, 30 fps, 30.16 s).

Renders the approved v3.1 cuts (`bible3_civ.py`) in motion. Everything here is
built on the existing v3.1 modules — no visual language is re-invented:

  * map / territory / border ribbon / banner / region label / sea label / route
    → `bible3_civ.py` + `civ_sheet.py` (called, not copied)
  * docu 3인 유닛 sprite, saturation, double ellipse ground shadow
    → `civ_docu.py` ratios (SH_SOFT / SH_CORE) at display scale so it can move
  * 1-line kinetic subtitle (word slots, #FFD166 pop, fixed layout)
    → `bible_video.Sub`
  * 4-ring ★ pulse + 5-empire border glow → `bible3_civ.pulse_ring` / `cover_borders`

v3.1 changes against the v2 film
  ① 하단 y=1700 연대 레일·눈금 제거, y=1580~1920 을 완전히 비움 (헤더 하단 스크림도 0)
     자막은 y≈1509 1줄 (잉크 1490~1528) — 쇼츠 UI 위 안전선
  ② 표지: 첫 0.9초 4겹 펄스 링 확장 + 5제국 경계 방사형 발광 점등(0.6초)
  ③ 컷 전환 0.4초: 이전 제국 워시 잔상 위로 다음 제국 영토가 함락지에서 번짐
     (제목·배너는 컷에서 한 번만, 겹침 0)
  ④ 유닛: 경로 곡선을 따라 도착 이동 + 국소 소프트 스크림 + 이중 타원 접지 그림자

  python3 bible3_video.py still 1.20 out_bible_v3/still_1.20.png
  python3 bible3_video.py seg 0 150 out_bible_v3/seg_0000.mp4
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
import bible_video as BV         # noqa: E402  (Sub: 승인된 1줄 두두둑 자막)
import bible3_civ as BC          # noqa: E402  (v3.1 컷 정의·에셋·커버 훅)
import bible3_plan as BP         # noqa: E402
import civ_docu as CD            # noqa: E402  (유닛 톤·그림자 비율)
import civ_sheet as C            # noqa: E402

S = C.S
W, H = C.W, C.H
CW, CH = C.CW, C.CH
DOWNLOADS = C.DOWNLOADS
OUT = HERE / "out_bible_v3"
OUT.mkdir(exist_ok=True)
FFMPEG = "/workspace/bin/ffmpeg"
ASSETS = HERE / "assets_docu"

STAGE = "W"                       # v3.1: 8컷 전부 광역 S2
LAYER_VER = "3"                   # 레이어 캐시 버전 — 레이어 구성이 바뀌면 올린다
LDIR = OUT / "layers"
SUB_Y = 1495.0                    # 자막 중심 (1080 그리드) — 실제 잉크 1492~1527
BOTTOM_CLEAN = 1580.0             # 이 아래는 아무것도 그리지 않는다 (쇼츠 UI)
TRANS_EDGE = 42.0                 # 영토 번짐 전선 폭 (px)

CAM = C.CAMS[STAGE]
BASE = C.base_plate(STAGE)

# 승인된 자막 문법(Sub)을 1080 캔버스에 직접 그리도록 스케일만 맞춘다
BV.S = 1.0
BE.SUB_Y = SUB_Y

PLAN = BP.build([c["sub"] for c in BC.CUTS])
CUTS = {c["tag"]: c for c in BC.CUTS}
PCUT = {c["tag"]: c for c in PLAN["cuts"]}
TOTAL = PLAN["total"]
FPS = PLAN["fps"]
NF = PLAN["nframes"]
JER = (35.2137, 31.7683)


# ------------------------------------------------------------------ small math
def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def ease_out(u):
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 3


def jpx(lon, lat):
    x, y = CAM.px(lon, lat)
    return x / S, y / S


def _ov(a, b, pad=0.0):
    return not (a[2] <= b[0] + pad or a[0] >= b[2] - pad
                or a[3] <= b[1] + pad or a[1] >= b[3] - pad)


# ------------------------------------------------------------------ layers
def _small(layer):
    """1620x2880 RGBA layer → (1080 crop RGBA, display offset)."""
    if layer is None:
        return None, (0, 0)
    bb = layer.getbbox()
    if not bb:
        return None, (0, 0)
    cr = layer.crop(bb)
    return (cr.resize((max(1, int(round(cr.width / S))), max(1, int(round(cr.height / S)))),
                      Image.LANCZOS),
            (int(round(bb[0] / S)), int(round(bb[1] / S))))


def _draw_small(img, pair):
    lay, box = pair
    if lay is not None:
        img.paste(lay, box, lay)


class Spread:
    """v3.1 번짐 — 함락지에서 거리장으로 영토가 덮인다 (전환 0.4초).

    The layer is the approved v3.1 territory (wash + ribbon border), so once R
    passes the far edge the frame is pixel-identical to the approved still.
    """

    def __init__(self, layer, origin, edge=TRANS_EDGE):
        small, box = _small(layer)
        self.ok = small is not None
        if not self.ok:
            return
        self.img, self.box = small, box
        self.rgb = small.convert("RGB")
        a = np.asarray(small.getchannel("A")).astype(np.float32) / 255.0
        self.alpha = a
        ox = int(min(max(origin[0] - box[0], 0), a.shape[1] - 1))
        oy = int(min(max(origin[1] - box[1], 0), a.shape[0] - 1))
        seed = np.ones(a.shape, bool)
        seed[oy, ox] = False
        self.d = ndimage.distance_transform_edt(seed).astype(np.float32)
        ins = a > 0.02
        self.dmax = float(self.d[ins].max()) if ins.any() else 0.0
        self.edge = edge
        self.max = self.dmax + edge * 1.5

    def draw(self, img, R):
        if not self.ok or R <= 0:
            return
        if R >= self.max:
            _draw_small(img, (self.img, self.box))
            return
        m = np.clip((R - self.d) / self.edge, 0.0, 1.0) * self.alpha
        band = np.clip(1.0 - np.abs(self.d - R) / (self.edge * 1.15), 0.0, 1.0)
        band = band * self.alpha * 0.42 * (1.0 - R / self.max) ** 0.5
        img.paste(self.rgb, self.box, Image.fromarray((m * 255).astype(np.uint8)))
        if float(band.max()) > 0.02:
            gold = Image.new("RGB", self.rgb.size, (255, 224, 168))
            img.paste(gold, self.box, Image.fromarray((band * 255).astype(np.uint8)))


class Fade:
    """이전 제국의 잔상 — 워시만, 알파 1→0 (전환 0.4초)."""

    def __init__(self, layer):
        small, box = _small(layer)
        self.ok = small is not None
        if self.ok:
            self.img, self.box = small, box
            self.rgb = small.convert("RGB")
            self.alpha = np.asarray(small.getchannel("A")).astype(np.float32) / 255.0

    def draw(self, img, k):
        if not self.ok or k <= 0.01:
            return
        if k >= 0.99:
            _draw_small(img, (self.img, self.box))
            return
        m = self.alpha * k
        img.paste(self.rgb, self.box, Image.fromarray((m * 255).astype(np.uint8)))


# ------------------------------------------------------------------ docu unit (movable)
def unit_tiles(aid, h, sat=BC.UNIT_SAT):
    """civ_docu.docu_unit을 움직일 수 있게 1080 기준 타일 2장으로 분해한다.

    스프라이트(채도·톤은 docu_unit과 같은 식) + 지면 타일(국소 소프트 스크림 +
    이중 타원 접지 그림자). 프레임마다 paste 2회로 끝난다.
    """
    sp = Image.open(ASSETS / f"{aid}.png").convert("RGBA")
    sp = sp.crop(sp.getbbox())
    sc = h / sp.height
    sp = sp.resize((max(1, round(sp.width * sc)), max(1, round(h))), Image.LANCZOS)
    arr = np.asarray(sp).astype(np.float32)
    rgb, al = arr[..., :3], arr[..., 3:4]
    L = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    rgb = L[..., None] + (rgb - L[..., None]) * sat
    rgb = np.clip((rgb - 128.0) * 1.05 + 128.0 + 1.0, 0, 255)
    sprite = Image.fromarray(np.dstack([rgb, al]).astype(np.uint8), "RGBA")
    w, hh = sprite.size
    fx, fy = W / 2, H / 2

    ground = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # 0) 국소 소프트 스크림 — 밝은 사암 위에서도 유닛이 읽히게
    scrim = Image.new("L", (W, H), 0)
    ImageDraw.Draw(scrim).ellipse([fx - w * 0.80, fy - hh * 0.74,
                                   fx + w * 0.80, fy + hh * 0.14], fill=46)
    scrim = scrim.filter(ImageFilter.GaussianBlur(15.0))
    lay = Image.new("RGBA", (W, H), (6, 7, 10, 0))
    lay.putalpha(scrim)
    ground.alpha_composite(lay)
    # 1) 넓고 부드러운 타원 그림자 (civ_docu SH_SOFT 비율)
    rx_s, ry_s = w * CD.SH_SOFT, max(3.3, hh * 0.052)
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse([fx - rx_s, fy - ry_s, fx + rx_s, fy + ry_s], fill=170)
    m = m.filter(ImageFilter.GaussianBlur(7.0))
    lay = Image.new("RGBA", (W, H), (8, 9, 12, 0))
    lay.putalpha(m.point(lambda v: int(v * 0.52)))
    ground.alpha_composite(lay, (0, 2))
    # 2) 발끝 코어 그림자 (SH_CORE) — 접지(밀착)
    rx_c, ry_c = w * CD.SH_CORE, max(2.0, hh * 0.024)
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse([fx - rx_c, fy - ry_c, fx + rx_c, fy + ry_c], fill=190)
    m = m.filter(ImageFilter.GaussianBlur(2.4))
    lay = Image.new("RGBA", (W, H), (6, 7, 9, 0))
    lay.putalpha(m.point(lambda v: int(v * 0.60)))
    ground.alpha_composite(lay)
    bb = ground.getbbox()
    return dict(sprite=sprite, ground=ground.crop(bb),
                g_off=(bb[0] - fx, bb[1] - fy), w=w, h=hh,
                sh=(rx_s, ry_s), core=(rx_c, ry_c))


class UnitMove:
    """경로 곡선을 따라 도착하는 유닛 — 정지 시트의 앵커에서 정확히 멈춘다.

    두 가지 이동을 모두 시도하고, 배너·라벨 rect 교차가 0인 조합 중 이동이 가장 긴
    것을 자동 선택한다.

      A) 경로 추종 : 캠페인 경로를 s0 → 앵커 최근접점까지 걷고 마지막 38%에서 앵커로
         미끄러진다. 진행 방향 수직으로 16~26px 비켜 걷는다(종대가 화살표를 밟지 않게).
      B) 접선 진입 : 경로가 배너에 막혀 통과할 수 없는 컷(02·07·08)은 앵커에서 경로
         접선 방향으로 물러난 곡선 진입 — 경로가 오는 방향에서 들어온다.

    어느 경우에도 유닛 rect가 텍스트 rect를 지나가는 프레임은 생기지 않는다.
    """

    OFFS = (16.0, -16.0, 26.0, -26.0)

    def __init__(self, tag, cut, spec):
        aid, lon, lat, sc = spec
        self.tag, self.aid, self.lon, self.lat = tag, aid, lon, lat
        self.t = unit_tiles(aid, BC.UNIT_H * sc)
        self.ax, self.ay = jpx(lon, lat)
        self.arr = PCUT[tag]["arr_t"]
        self.mode = "still"
        self.off = 0.0
        self.s_start = self.s_end = 0.0
        self.A = self.B = (self.ax, self.ay)
        self.N = (0.0, 0.0)
        self.travel = 0.0
        self.clear = 0
        if cut["route"]:
            wl = BE.catmull(cut["route"], 240)
            self.path = np.array([jpx(lo, la) for lo, la in wl], np.float32)
            seg = np.linalg.norm(np.diff(self.path, axis=0), axis=1)
            self.cum = np.concatenate([[0.0], np.cumsum(seg)])
            self.total = float(self.cum[-1])
            d = ((self.path - np.array([self.ax, self.ay])) ** 2).sum(1)
            self.s_end = float(self.cum[int(d.argmin())])

    # -- geometry ----------------------------------------------------------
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
        """이동 방식·방향·길이 자동 선택 — 전 구간 텍스트 rect 교차 0."""
        cands = []
        if getattr(self, "path", None) is not None and self.total > 0:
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
            # 경로가 오는 방향(-T) 우선, 그 다음 옆(+/-N), 마지막으로 진행 방향(+T)
            DIRS = [(-tg[0], -tg[1], 0), (_n[0], _n[1], 1), (-_n[0], -_n[1], 1),
                    (tg[0], tg[1], 2)]
            for dx, dy, rank in DIRS:
                for L in (150.0, 110.0, 80.0, 56.0, 38.0, 26.0):
                    A = (self.ax + dx * L, self.ay + dy * L)
                    pr = self._probe(mode="line", off=0.0, A=A, B=(self.ax, self.ay), N=_n)
                    if any(_ov(pr.rect_at(*pr.pose(0.0)), bb, 3.0) for bb in rects):
                        continue
                    cands.append(("line", float(rank), A, L, pr._hits(rects)))
        if not cands:
            self.clear = 0 if not any(_ov(self.rect_at(self.ax, self.ay), bb, 3.0)
                                      for bb in rects) else 1
            return
        cands.sort(key=lambda c: (c[4], (c[1] if isinstance(c[1], float) else min(abs(c[1]), 2.0)), -c[3]))
        mode, off, arg, L, hits = cands[0]
        self.rank = off
        self.off = 0.0 if mode == "line" else off
        self.mode, self.clear, self.travel = mode, hits, L
        if mode == "path":
            self.s_start = arg
        else:
            self.A = arg

    # -- frame -------------------------------------------------------------
    def pos(self, t):
        c = PCUT[self.tag]
        t0 = c["t0"] + 0.16
        a = smooth((t - t0) / 0.18)
        if self.mode == "still" or self.arr is None:
            return self.ax, self.ay, a
        u = 0.0 if t <= t0 else smooth(min(1.0, (t - t0) / max(0.2, self.arr - t0)))
        x, y = self.pose(u)
        return x, y, a

    def draw(self, img, t):
        x, y, a = self.pos(t)
        if a <= 0.01:
            return None
        g = self.t
        bob = 0.9 * math.sin(2 * math.pi * (t * 1.9 + 0.2)) if self.mode != "still" else 0.0
        gl, spr = g["ground"], g["sprite"]
        if a < 0.995:
            spr = spr.copy()
            spr.putalpha(spr.getchannel("A").point(lambda v: int(v * a)))
            gl = gl.copy()
            gl.putalpha(gl.getchannel("A").point(lambda v: int(v * a)))
        img.paste(gl, (int(round(x + g["g_off"][0])), int(round(y + g["g_off"][1]))), gl)
        img.paste(spr, (int(round(x - g["w"] / 2)), int(round(y - g["h"] - bob))), spr)
        return (x - g["w"] / 2, y - g["h"], x + g["w"] / 2, y)


# ------------------------------------------------------------------ statics per cut
_CACHE: dict = {}


def statics(tag):
    if tag in _CACHE:
        return _CACHE[tag]
    if len(_CACHE) >= 3:
        for k in list(_CACHE):
            if k != tag:
                _CACHE.pop(k)
                break
        gc.collect()
    st = _build(tag)
    _CACHE[tag] = st
    return st


def route_samples(cut, rects):
    """route_v3가 실제로 그리는 곡선의 표본점 (그리지 않고 같은 트리밍만 계산)."""
    if not cut.get("route"):
        return []
    canvas = [CAM.px(*p) for p in cut["route"]]
    keep = BC.trim_ends(canvas, [(r[0] * S, r[1] * S, r[2] * S, r[3] * S) for r in rects],
                        pad=7.0 * S)
    if len(keep) < 2:
        return []
    world = [(BC.cam_lon(CAM, p[0]), BC.cam_lat(CAM, p[1])) for p in keep]
    return [CAM.px(*p) for p in BE.catmull(world, 200)]


def _sig():
    h = hashlib.md5(LAYER_VER.encode())
    for f in ("bible3_civ.py", "civ_sheet.py", "docu_assets.py"):
        p = HERE / f
        h.update(f.encode())
        h.update(str(int(p.stat().st_mtime)).encode())
    return h.hexdigest()[:12]


def _make_layers(tag):
    """1620 캔버스 레이어를 만들고(또는 디스크 캐시에서 읽고) 돌려준다.

    territory 는 4.6M px MinFilter 가 들어가 한 컷에 수십 초 — 한 번 구워 두고
    세그먼트 렌더·QC 재실행에서 재사용한다.
    """
    cut = CUTS[tag]
    accent = C.COL[cut["key"]]["br"]
    d = LDIR / tag
    meta_p = d / "layers.json"
    sig = _sig()
    if meta_p.exists():
        meta = json.loads(meta_p.read_text())
        if meta.get("sig") == sig:
            ld = lambda n: Image.open(d / f"{n}.png").convert("RGBA")
            cover = Image.open(d / "cover.png").convert("RGB") if (d / "cover.png").exists() else None
            return dict(terr=ld("terr"), wash=ld("wash"), riv=ld("riv"), texts=ld("texts"),
                        route=ld("route") if (d / "route.png").exists() else None,
                        cover=cover, stat_rects=[(tuple(r), t) for r, t in meta["stat_rects"]],
                        labels=meta["labels"], cover_info=meta.get("cover_info", {}))

    terr = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    wash = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    for key, pal, alpha in cut["terr"]:
        if key == "ghost":
            for gk in cut["ghost"]:
                C.territory(terr, BASE, CAM, BC.geom(gk), pal, alpha=alpha, border=False)
        else:
            C.territory(terr, BASE, CAM, BC.geom(key), pal, alpha=alpha)
    # 잔상은 워시만 (국경 리본 제외) — 두 국경이 겹쳐 보이지 않게
    for key, pal, alpha in cut["terr"]:
        if key == "ghost":
            for gk in cut["ghost"]:
                C.territory(wash, BASE, CAM, BC.geom(gk), pal, alpha=alpha, border=False)
        else:
            C.territory(wash, BASE, CAM, BC.geom(key), pal, alpha=alpha, border=False)

    riv = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    BE.rivers_on_top(riv, CAM, alpha=150)

    texts = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    qc: list = []
    pins = []
    for (lon, lat, txt, opt, hp) in cut["cities"]:
        C.banner(texts, CAM, lon, lat, txt, accent, qc=qc,
                 **{k: v for k, v in opt.items() if not k.startswith("pl_")})
        x, y = jpx(lon, lat)
        pins.append(((x - 8, y - 8, x + 8, y + 8), f"PIN-{txt}"))
    qc.extend(pins)
    if cut["clash"]:
        C.clash(texts, CAM, cut["clash"][0], cut["clash"][1], scale=cut["clash"][2], qc=qc)
    stats: list = []
    for key in ("region", "region2"):
        if cut.get(key):
            nm, lon, lat, size = cut[key]
            BC.region_label_v3(texts, CAM, nm, lon, lat, size=size, tracking=0.34,
                               tag=f"REGION-{nm}", qc=qc, stats=stats)
    stx, slon, slat, ssz, sal, stag = cut["sea"]
    C.sea_label(texts, stx, slon, slat, CAM, size=ssz, alpha=sal, tag=stag, qc=qc)

    units = [UnitMove(tag, cut, spec) for spec in cut["units"]]
    for u in units:
        u.prepare([r for r, _t in qc])
    route_layer = None
    if cut["route"]:
        rl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        BC.route_v3(rl, CAM, cut["route"], [r for r, _t in qc] + [u.rect_at(u.ax, u.ay) for u in units],
                    dashed=cut.get("route_dashed", False))
        route_layer = rl

    hrects = C.header(texts, cut["name"], cut["year"], cut["hook"], accent,
                      overline=cut["overline"], name_max=980.0, scrim=52.0, bot_scrim=0.0)
    stat_rects = [(r, f"HEADER{i + 1}") for i, r in enumerate(hrects)] + list(qc)

    cover, cover_info = None, {}
    if cut.get("cover"):
        cv = BASE["img"].copy()
        C.header_fog(cv, alpha=150.0, y0=560.0)
        cv.alpha_composite(terr)
        if cut["cover"].get("borders"):
            cover_info = BC.cover_borders(cv, CAM, cut["ghost"], focus=cut["cities"][0][:2])
        cover = cv.convert("RGB").resize((W, H), Image.LANCZOS)

    d.mkdir(parents=True, exist_ok=True)
    terr.save(d / "terr.png")
    wash.save(d / "wash.png")
    riv.save(d / "riv.png")
    texts.save(d / "texts.png")
    if route_layer is not None:
        route_layer.save(d / "route.png")
    if cover is not None:
        cover.save(d / "cover.png")
    meta_p.write_text(json.dumps(dict(sig=sig, stat_rects=[[list(r), t] for r, t in stat_rects],
                                      labels=stats, cover_info=cover_info),
                                 ensure_ascii=False, indent=1))
    return dict(terr=terr, wash=wash, riv=riv, texts=texts, route=route_layer,
                cover=cover, stat_rects=stat_rects, labels=stats, cover_info=cover_info)


def _build(tag):
    cut = CUTS[tag]
    L = _make_layers(tag)

    # ---- 0) map base (+ 상단 헤더 포그). 하단 20%는 아무것도 덮지 않는다.
    mb_p = LDIR / "_mapbase.png"
    if mb_p.exists():
        mapbase = Image.open(mb_p).convert("RGBA")
    else:
        mb = BASE["img"].copy()
        C.header_fog(mb, alpha=150.0, y0=560.0)
        mapbase = mb.resize((W, H), Image.LANCZOS)          # RGBA (Sub.draw가 RGBA 캔버스)
        mapbase.save(mb_p)

    # 유닛 — 등장 지점은 배너·라벨 rect를 피해서 정해진다
    units = [UnitMove(tag, cut, spec) for spec in cut["units"]]
    for u in units:
        u.prepare([r for r, _t in L["stat_rects"] if not str(_t).startswith("HEADER")])

    path = route_samples(cut, [r for r, t in L["stat_rects"] if not str(t).startswith("HEADER")]
                         + [u.rect_at(u.ax, u.ay) for u in units])
    origin = jpx(*cut["route"][-1]) if cut["route"] else jpx(*JER)
    spread = None if cut.get("cover") else Spread(L["terr"], origin)
    return dict(tag=tag, mapbase=mapbase, cover=L["cover"], cover_info=L["cover_info"],
                spread=spread, fade=Fade(L["wash"]), units=units,
                rivers=_small(L["riv"]), route=_small(L["route"]), texts=_small(L["texts"]),
                terr=_small(L["terr"]), stat_rects=L["stat_rects"], labels=L["labels"],
                path=path, sub=BV.Sub(PCUT[tag]), pc=PCUT[tag], cut=cut)


# ------------------------------------------------------------------ cover motion
_YY, _XX = np.mgrid[0:H, 0:W].astype(np.float32)
_JX, _JY = jpx(*JER)
_DJ = np.sqrt((_XX - _JX) ** 2 + (_YY - _JY) ** 2)
_DMAX = float(np.sqrt(max(_JX, W - _JX) ** 2 + max(_JY, H - _JY) ** 2)) + 30.0
_ACCENT = (240, 202, 136)


def cover_wipe(img, t, cover):
    """5제국 경계 발광 — 예루살렘에서 방사형으로 0.6초에 켜진다."""
    if cover is None:
        return 0.0
    u = (t - 0.10) / 0.62
    if u <= 0:
        return 0.0
    if u >= 1.0:
        img.paste(cover)
        return 1.0
    R = (u ** 0.88) * _DMAX
    m = np.clip((R - _DJ) / 90.0, 0.0, 1.0)[..., None]
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    b = np.asarray(cover).astype(np.float32)
    img.paste(Image.fromarray((a * (1 - m) + b * m).astype(np.uint8)))
    # 점등 파면 — 예루살렘에서 퍼져 나가며 5제국 경계를 켜는 금빛 물결
    core = np.clip(1.0 - np.abs(_DJ - R) / 55.0, 0.0, 1.0) ** 1.3 * 0.36 * (1 - u) ** 0.45
    halo = np.clip(1.0 - np.abs(_DJ - R) / 200.0, 0.0, 1.0) ** 2.0 * 0.20 * (1 - u) ** 0.7
    wv = ((core + halo) * 255).clip(0, 255).astype(np.uint8)
    if int(wv.max()) > 3:
        gold = Image.new("RGB", (W, H), (255, 230, 182))
        img.paste(gold, (0, 0), Image.fromarray(wv))
    return float(u)


def pulse_draw(img, t):
    """★ 예루살렘 4겹 펄스 — 0.9초에 4겹이 시차를 두고 피고, 이후 잔잔한 호흡.

    확장 구간은 폭·알파를 올리고 블룸을 얹어 '첫 1초 훅'으로 읽히게 하고,
    정착 구간은 승인된 정지 시트의 얇은 링으로 돌아간다.
    """
    if t < 0.08:
        return []
    radii0 = (22.0, 46.0, 78.0, 116.0)
    life = PLAN["cover_pulse"]
    u_all = ease_out((t - 0.08) / life)
    settle = u_all >= 0.999
    rmax = int(max(radii0) * 2.2 + 24)
    tile = Image.new("RGBA", (2 * rmax, 2 * rmax), (0, 0, 0, 0))
    cx = cy = rmax

    # 중심 발광 — 원형 거리장 (pulse_ring과 같은 식, 화면 배율)
    rg = 108.0
    a0 = 0.86 * min(1.0, (t - 0.08) / 0.14)
    if settle:
        a0 *= 0.62
    yy, xx = np.mgrid[0:2 * rmax, 0:2 * rmax].astype(np.float32)
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / rg
    halo = (np.clip(1.0 - dist, 0, 1) ** 2.0 * a0 * 255).clip(0, 255).astype(np.uint8)
    lay = np.zeros((2 * rmax, 2 * rmax, 4), np.uint8)
    lay[..., 0], lay[..., 1], lay[..., 2] = _ACCENT
    lay[..., 3] = halo
    tile.alpha_composite(Image.fromarray(lay, "RGBA"))

    d = ImageDraw.Draw(tile)
    lo = Image.new("L", tile.size, 0)
    dl = ImageDraw.Draw(lo)
    rects = []
    for i, r0 in enumerate(radii0):
        if settle:
            r = r0 * (1.0 + 0.030 * math.sin(2 * math.pi * (t - 1.0) / 2.3 + i * 0.55))
            a = int(244 * (0.74 ** i) * 0.86)
            wpx = max(1, int(round(3.4 - 0.38 * i)))
            under = int(90 * (0.8 ** i))
        else:
            u = min(1.0, max(0.0, (t - (0.10 + 0.055 * i)) / 0.72))
            e = ease_out(u)
            r = r0 * (0.22 + 1.95 * e)
            amp = min(1.0, u / 0.06) * (1.0 if u < 0.72 else max(0.0, (1 - u) / 0.28) ** 0.8)
            a = int(250 * (0.85 ** i) * amp)
            wpx = max(2, int(round((5.4 - 0.60 * i) * (1.0 - 0.35 * e))))
            under = int(110 * amp)
        if a <= 2 or r <= 1:
            continue
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(26, 18, 8, under),
                  width=wpx + 2)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=_ACCENT + (a,), width=wpx)
        dl.ellipse([cx - r, cy - r, cx + r, cy + r], outline=a, width=wpx + 2)
        rects.append((_JX - r, _JY - r, _JX + r, _JY + r))

    # 블룸 — 링 자체를 살짝 번지게 (확장 중에만)
    if not settle and rects:
        bl = lo.filter(ImageFilter.GaussianBlur(7.0)).point(lambda v: int(v * 0.55))
        glow = Image.new("RGBA", tile.size, _ACCENT + (0,))
        glow.putalpha(bl)
        tile.alpha_composite(glow)
    img.paste(tile, (int(_JX) - rmax, int(_JY) - rmax), tile)
    return rects


def _ring_tile(r, a, w=2):
    n = int(2 * r + 10)
    tile = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    c = n / 2.0
    d.ellipse([c - r, c - r, c + r, c + r], outline=(30, 22, 12, int(a * 0.55)), width=w + 2)
    d.ellipse([c - r, c - r, c + r, c + r], outline=(255, 224, 168, int(a)), width=w)
    return tile


def arrival_pulse(img, u, x, y):
    """도착·함락 순간의 짧은 충격 링 0.55초."""
    if u <= 0 or u >= 1:
        return []
    out = []
    for k, (r0, r1, a0) in enumerate(((10, 52, 215), (4, 28, 155))):
        r = r0 + (r1 - r0) * ease_out(min(1.0, u * (1.0 + 0.15 * k)))
        a = a0 * (1 - u) ** 1.6
        if a < 3:
            continue
        tile = _ring_tile(r, a, 2 if k == 0 else 3)
        img.paste(tile, (int(x - tile.width / 2), int(y - tile.height / 2)), tile)
        out.append((x - r, y - r, x + r, y + r))
    return out


# ------------------------------------------------------------------ one frame
def frame(t, bare=False):
    c = BP.cut_at(PLAN["cuts"], t)
    tag = c["tag"]
    st = statics(tag)
    img = st["mapbase"].copy()

    z = BP.trans_at(PLAN, t)
    in_tr = bool(z and z["tag"] == tag)
    u = 0.0 if not in_tr else (t - z["t0"]) / (z["t1"] - z["t0"])

    # ① 이전 제국 잔상 (알파 1→0)
    if in_tr:
        statics(z["prev"])["fade"].draw(img, 1.0 - smooth(u * 1.02))
    # ② 이번 컷 영토 — 전환 0.4초 동안 함락지에서 번진다
    if st["spread"] is not None:
        st["spread"].draw(img, st["spread"].max if not in_tr
                          else ease_out(u) * st["spread"].max)
    else:
        _draw_small(img, st["terr"])
    _draw_small(img, st["rivers"])

    # ③ 표지 훅
    dyn = []
    if st["cover"] is not None:
        cover_wipe(img, t, st["cover"])
        for r in pulse_draw(img, t):
            dyn.append(("PULSE", r))

    if bare:                       # 지도·영토만 (하단 밴드 QC용) — 꼬리 페이드는 동일 적용
        out = img.convert("RGB")
        if t > TOTAL - 0.45:
            k = smooth((TOTAL - t) / 0.45)
            out = Image.fromarray((np.asarray(out).astype(np.float32) * k).astype(np.uint8))
        return out, dict(unit=[], sub=[], bad=[], band=[], tag=tag, trans=0.0)

    # ④ 경로 → 유닛
    _draw_small(img, st["route"])
    unit_rects = []
    for un in st["units"]:
        r = un.draw(img, t)
        if r:
            unit_rects.append(("UNIT", r))

    # ⑤ 도착 링
    if c["arr_t"] and t >= c["arr_t"]:
        if st["cut"]["clash"]:
            ax, ay = jpx(st["cut"]["clash"][0], st["cut"]["clash"][1])
        else:
            ax, ay, _a = st["units"][0].pos(t)
        for r in arrival_pulse(img, (t - c["arr_t"]) / 0.55, ax, ay):
            dyn.append(("ARRIVAL", r))

    # ⑥ 배너·라벨·헤더
    _draw_small(img, st["texts"])

    # ⑦ 1줄 두두둑 자막
    sub_a = 1.0 if t >= c["line_t0"] - 0.10 else 0.0
    if sub_a > 0:
        sub_a *= smooth((t - (c["line_t0"] - 0.10)) / 0.16)
        sub_a *= 1.0 - smooth((t - (c["t1"] - 0.16)) / 0.16)
    sub_rects = [("SUB", r) for r in st["sub"].draw(img, t, sub_a)]

    out = img if img.mode == "RGB" else img.convert("RGB")
    if t > TOTAL - 0.45:
        fade = smooth((TOTAL - t) / 0.45)
        out = Image.fromarray((np.asarray(out).astype(np.float32) * fade).astype(np.uint8))

    # ---- QC: 요소 rect 교차 + 하단 밴드(y>1580)
    stat = st["stat_rects"]
    bad = []
    for ta, a in unit_rects:
        for b, tb in stat:
            if _ov(a, b, 2.0):
                bad.append((ta, tb))
        for tb, b in sub_rects:
            if _ov(a, b, 2.0):
                bad.append((ta, tb))
    for ta, a in sub_rects:
        for b, tb in stat:
            if _ov(a, b, 2.0):
                bad.append((ta, tb))
        for tb, b in unit_rects:
            if _ov(a, b, 2.0):
                bad.append((ta, tb))
    band = [tg for tg, r in unit_rects + sub_rects if r[3] > BOTTOM_CLEAN]
    return out, dict(unit=unit_rects, sub=sub_rects, bad=bad, band=band, tag=tag,
                     trans=round(u, 3) if in_tr else 0.0)


# ------------------------------------------------------------------ io
def enc(f0, f1, path, crf=17):
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
           "-pix_fmt", "yuv420p", "-g", "60", str(path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    qc = dict(f0=f0, f1=f1, frames=0, bad=[], band=[], max_unit=0, cuts={})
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
    if cmd == "still":
        t = float(sys.argv[2])
        p = Path(sys.argv[3]) if len(sys.argv) > 3 else OUT / f"still_{t:05.2f}.png"
        img, d = frame(t, bare=(len(sys.argv) > 4 and sys.argv[4] == "bare"))
        img.save(p)
        print(p, img.size, json.dumps({k: v for k, v in d.items() if k != "unit"},
                                      ensure_ascii=False))
        print("units", json.dumps([[round(v, 1) for v in r] for _t, r in d["unit"]]))
    elif cmd == "seg":
        f0, f1 = int(sys.argv[2]), int(sys.argv[3])
        p = Path(sys.argv[4])
        qc = enc(f0, f1, p)
        (OUT / f"qc_{f0:04d}.json").write_text(json.dumps(qc, ensure_ascii=False, indent=1))
