#!/usr/bin/env python3
"""Build the flag-rule / documentary-tone comparison sheet.

One still sheet, no MP4 and no PR (the brief asks for the user's confirmation first):

  downloads/flipcut_flag_and_docu_preview.jpg   the sheet
  downloads/flipcut_flag_and_docu_preview.qc.json   the measurements it is made of

Panels
  1  flag branch rule   BEFORE (episodes/red_sea.yaml as committed, two 3D cards on Bab el-Mandeb)
                        AFTER  (ggt_flag_rules: Yemen filled with its flag + rim + YEMEN,
                                Djibouti too small -> micro card on a hairline)
  2  documentary tone   BEFORE (hatched country ink, 7 px gold route, glow pin, sticker ship)
                        AFTER  (mute wash, 2 px hairline route + small head, steel plan-silhouette
                                hulls, reticle, hairline leaders, tracked caps, 8 % spotlight)

Both AFTER panels are produced by the *shared* engine parts: the patches below are the only
difference between the two sides, and the camera comes from the same spec, so the A/B is the
rule and the tone, not the framing.

    python3 make_flag_docu_sheet.py [--out downloads/flipcut_flag_and_docu_preview.jpg]
"""
from __future__ import annotations

import argparse
import copy
import gc
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]           # work_ggt (imports)
WORKSPACE = HERE.parents[3]      # the user workspace (deliverables)
sys.path.insert(0, str(REPO))

from flipcut.timelapse.ggt_learning import episode_render as ER  # noqa: E402
import flipcut.timelapse.ggt_learning.camera_planner as CP  # noqa: E402
import flipcut.timelapse.ggt_learning.episode_kit as K  # noqa: E402
import flipcut.timelapse.ggt_learning.ggt_docu_tone as DTL  # noqa: E402
import flipcut.timelapse.ggt_learning.ggt_flag_rules as FRG  # noqa: E402
import flipcut.timelapse.ggt_learning.ggt_level as GL  # noqa: E402
import flipcut.timelapse.ggt_learning.modules as MOD  # noqa: E402
import flipcut.timelapse.ggt_learning.mover_plan as MV  # noqa: E402
import flipcut.timelapse.ggt_learning.narr_visual as NV  # noqa: E402
import flipcut.timelapse.ggt_learning.selector as SEL  # noqa: E402
import flipcut.timelapse.ggt_learning.style_system as SS  # noqa: E402

EPISODES = HERE / "episodes"
PLATES = HERE / "batch_out/plates"
WORK = HERE / "out/work/red_sea_lvl"
KR_FONT = Path("/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf")
KR_SERIF = Path("/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.otf")
FORCE = "--force" in sys.argv          # re-render cached panels

BG = (16, 20, 26)
INK = (238, 240, 244)
DIM = (150, 158, 168)
ACCENT = (255, 201, 60)
GOOD = (120, 214, 160)
BAD = (238, 112, 96)

FLAG_T = 44.4      # b06_30km: cards vs flag fill, labels + 30 km figure on screen
TONE_T = 26.4      # b04_houthis: hatched ink vs mute wash, same camera


# ---------------------------------------------------------------- spec patches
def beat(spec: dict, bid: str) -> dict:
    return next(b for b in spec["beats"] if b["id"] == bid)


def patch_flag(spec: dict) -> dict:
    """Rule applied on b06_30km: Yemen fills, Djibouti is a micro card."""
    b = beat(spec, "b06_30km")
    ops = [op for op in b["ops"] if op["op"] != "flag_pair"]
    ops = [op for op in ops if not (op.get("op") == "label" and op.get("at") == "DJIBOUTI_LBL")]
    for op in ops:
        if op.get("op") == "label":
            op["at_frac"] = 0.28          # so the names are still up when the flag appears
            if op.get("at") == "YEMEN_COAST_LBL":
                # on the flag's BLACK band: cream type on the white band measured 1.75:1
                op["at"] = [45.2, 13.6]
    new = [
        {"op": "fill", "country": "Yemen", "flag": "YE", "mode": "auto", "at_frac": 0.16,
         "alpha": 0.58, "relief": 0.85, "rim_w": 3, "glow": 0.28, "dye": 0.92},
        {"op": "micro_flag", "at": [42.85, 11.75], "country": "Djibouti", "code": "DJ",
         "mode": "auto", "w": 62, "dx": 46, "dy": -74, "at_frac": 0.26, "color": "white",
         "label": "DJIBOUTI", "label_size": 30},
    ]
    b["ops"] = ops[:2] + new + ops[2:]
    return spec


def patch_docu(spec: dict) -> dict:
    """Documentary broadcast tone on b04_houthis (same beat, same camera as the BEFORE)."""
    spec.setdefault("render", {})["tone"] = "docu"
    b = beat(spec, "b04_houthis")
    b["ops"] = [
        {"op": "route", "route": "asia", "ship": "asia_container", "tone": "docu",
         "thin": True, "width_px": 2.0, "head_px": 9, "arrow": True},
        {"op": "wash", "country": "Yemen"},
        {"op": "wash", "country": "Djibouti"},
        {"op": "tactical", "at": [42.6, 16.6], "kind": "tanker", "w": 132, "angle": -58,
         "at_frac": 0.10, "ring": False},
        {"op": "target", "at": "BAB", "r": 38, "at_frac": 0.16},
        {"op": "leader", "at": [45.6, 14.9], "dx": 90, "dy": -70, "text": "YEMEN",
         "size": 38, "side": "right", "at_frac": 0.08},
        {"op": "leader", "at": "BAB", "dx": -10, "dy": 96, "text": "BAB EL-MANDEB",
         "size": 28, "side": "right", "at_frac": 0.20},
        {"op": "leader", "at": [44.6, 16.2], "dx": 30, "dy": -10, "text": "HOUTHI CONTROL",
         "size": 26, "side": "right", "at_frac": 0.45},
    ]
    return spec


# ---------------------------------------------------------------- stills
def renderer_for(spec: dict):
    timing = ER.load_timing(spec, WORK)
    presets = json.loads((HERE / "geoglobetales_presets.json").read_text())
    scene = ER.staging_spec(spec, timing)
    tokens = SS.load()
    narr = NV.plan(spec, scene, timing, tokens)
    NV.apply_retime(spec, narr)
    if narr.get("retime"):
        scene = ER.staging_spec(spec, timing)
    plan = CP.build_event_camera_plan(scene, presets)
    movers = MV.plan(spec, scene, timing)
    plan = CP.build_event_camera_plan(scene, presets, movers=MV.camera_movers(movers))
    iz = MOD.IdentZoom(tokens)
    iz.opportunities(scene)
    plan = iz.overlay(plan, scene)
    stage = ER.Stage(spec, scene, tokens, SEL.load(), Path(spec["_path"]))
    return ER.EpisodeRenderer(spec, scene, timing, plan, PLATES, WORK, stage, iz,
                              mover_anchors=MV.anchors_by_beat(movers),
                              **ER._narr_kwargs(spec, narr))


def warm_frame(r, t: float, warm: float = 3.0) -> Image.Image:
    """Replay a few seconds before the still: labels / wake / zoom are time-based state."""
    step = 1.0 / 30.0
    tw = max(0.0, t - warm)
    n_tr = len(r.stage.labels.traces)
    n_rg = len(r.region_frames)
    while tw < t - 1e-9:
        r.frame(tw)
        tw += step
    del r.stage.labels.traces[n_tr:]
    del r.region_frames[n_rg:]
    return r.frame(t)


def still(spec: dict, t: float, geo_marks: dict | None = None) -> tuple[Image.Image, dict]:
    """One engine frame plus the measurement record used to annotate the sheet."""
    r = renderer_for(spec)
    im = warm_frame(r, t)
    lon, lat, span, _ = r.plan.evaluate(t)
    marks = {}
    for name, p in (geo_marks or {}).items():
        x, y = r.tilt.map(K.MP_screen(list(p), lon, lat, span))
        marks[name] = [round(float(x), 1), round(float(y), 1)]
    rec = {"t": t, "camera": [round(lon, 3), round(lat, 3), round(span, 3)],
           "marks": marks, "flag_decisions": dict(r.flag_decisions),
           "flag_frames": [f for f in r.flag_frames if abs(float(f["t"]) - t) < 0.2]}
    del r
    gc.collect()
    return im, rec


# ---------------------------------------------------------------- layout helpers
def kr(size: int, serif: bool = False) -> ImageFont.FreeTypeFont:
    p = KR_SERIF if serif and KR_SERIF.is_file() else KR_FONT
    return ImageFont.truetype(str(p), int(size))


class Sheet:
    def __init__(self, w: int = 1800):
        self.w = w
        self.img = Image.new("RGB", (w, 6000), BG)
        self.d = ImageDraw.Draw(self.img)
        self.y = 0

    def text(self, s: str, x: int, y: int, size: int = 24, fill=INK, serif: bool = False):
        self.d.text((x, y), s, font=kr(size, serif), fill=fill)

    def wrap(self, s: str, x: int, y: int, width: int, size: int = 24, fill=INK,
             lh: float = 1.5, serif: bool = False):
        f = kr(size, serif)
        lines, cur = [], ""
        for word in s.split(" "):
            t = (cur + " " + word).strip()
            if self.d.textlength(t, font=f) > width and cur:
                lines.append(cur)
                cur = word
            else:
                cur = t
        if cur:
            lines.append(cur)
        for ln in lines:
            self.d.text((x, y), ln, font=f, fill=fill)
            y += int(size * lh)
        return y

    def rule(self, y: int | None = None, fill=(52, 60, 70)) -> None:
        yy = self.y if y is None else y
        self.d.line([(48, yy), (self.w - 48, yy)], fill=fill, width=2)

    def section(self, num: str, title: str, desc: str) -> None:
        self.y += 26
        self.d.rectangle([48, self.y + 4, 58, self.y + 44], fill=ACCENT)
        self.text(f"{num}", 76, self.y, 20, ACCENT)
        self.text(title, 76 + 46, self.y - 4, 38, INK, serif=True)
        yy = self.y + 56
        yy = self.wrap(desc, 76, yy, self.w - 200, 22, DIM)
        self.y = yy + 12

    def paste(self, im: Image.Image, x: int, y: int) -> None:
        self.img.paste(im, (x, y))

    def caption(self, s: str, x: int, y: int, w: int, size: int = 20, fill=DIM,
                tag: str = "") -> int:
        yy = self.wrap(s, x, y, w, size, fill)
        return yy

    def save(self, path: Path) -> None:
        out = self.img.crop((0, 0, self.w, self.y + 40))
        out.save(path, quality=93, subsampling=1)


def frame_panel(im: Image.Image, w: int = 432) -> Image.Image:
    return im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)


def tag(d: ImageDraw.ImageDraw, xy, text: str, fill, fg=(8, 10, 14)):
    f = kr(20)
    tw = d.textlength(text, font=f)
    d.rectangle([xy[0], xy[1], xy[0] + tw + 22, xy[1] + 32], fill=fill)
    d.text((xy[0] + 11, xy[1] + 5), text, font=f, fill=fg)


def box_label(im: Image.Image, text: str) -> Image.Image:
    im = im.copy()
    d = ImageDraw.Draw(im)
    tag(d, (10, 10), text, ACCENT)
    return im


# ---------------------------------------------------------------- the panels
def sea_component(img: Image.Image, box, code: str = "GB", label: str = "UK · OP. PROSPERITY GUARDIAN") -> Image.Image:
    """Draw the remote-power card on a real sea crop (component demonstration)."""
    crop = img.crop(box).convert("RGBA")
    ov = Image.new("RGBA", crop.size, (0, 0, 0, 0))
    glow = Image.new("RGBA", crop.size, (0, 0, 0, 0))
    w, h = crop.size
    cx, cy = w - 150, int(h * 0.42)
    FRG.remote_flag_card(ov, glow, cx, cy, code, wg=72, label="", leader_to=(w - 6, int(h * 0.86)), side="left")
    DTL.docu_label(ov, label, 12, h - 24, size=16, tracking=0.10, anchor="left")
    out = Image.alpha_composite(crop, ov).convert("RGB")
    return out


def build(out: Path, qc_out: Path, only: str = "all") -> dict:
    spec0 = ER.load_spec(EPISODES / "red_sea.yaml")
    qc: dict = {"spec": str(EPISODES / "red_sea.yaml"), "panels": {}}
    cache = HERE / "out/flag_docu_sheet"
    cache.mkdir(parents=True, exist_ok=True)

    jobs = {
        "flag_before": (copy.deepcopy(spec0), FLAG_T, {"BAB": [43.4, 12.58], "DJ": [42.85, 11.75]}),
        "flag_after": (patch_flag(copy.deepcopy(spec0)), FLAG_T, {"BAB": [43.4, 12.58], "DJ": [42.85, 11.75]}),
        "tone_before": (copy.deepcopy(spec0), TONE_T, {"BAB": [43.4, 12.58], "TANKER": [42.6, 16.6], "YEMEN": [45.6, 14.9]}),
        "tone_after": (patch_docu(copy.deepcopy(spec0)), TONE_T,
                       {"BAB": [43.4, 12.58], "TANKER": [42.6, 16.6], "YEMEN": [45.6, 14.9]}),
    }
    for name, (spec, t, marks) in jobs.items():
        if only not in ("all", "stills"):
            break
        png, js = cache / f"{name}.png", cache / f"{name}.json"
        if not FORCE and png.is_file() and js.is_file():
            continue
        im, rec = still(spec, t, marks)
        im.save(png)
        js.write_text(json.dumps(rec, indent=1, ensure_ascii=False))
        print("[panel]", name, im.size, flush=True)
        del spec
        gc.collect()
    if only == "stills":
        return qc

    panels = {n: Image.open(cache / f"{n}.png").convert("RGB") for n in jobs}
    recs = {n: json.loads((cache / f"{n}.json").read_text()) for n in jobs}
    rec_bf, rec_af = recs["flag_before"], recs["flag_after"]
    rec_bt, rec_at = recs["tone_before"], recs["tone_after"]
    before_f, after_f = panels["flag_before"], panels["flag_after"]
    before_t, after_t = panels["tone_before"], panels["tone_after"]
    qc["panels"] = recs

    # rule measurement at both beats, on the committed rule document itself
    rule_meas = {}
    rpath = cache / "rule_measure.json"
    if rpath.is_file():
        rule_meas = json.loads(rpath.read_text())
    for bid, t in (("b06_30km", 42.58), ("b04_houthis", 23.34)):
        if bid in rule_meas:
            continue
        r = renderer_for(copy.deepcopy(spec0))
        lon, lat, span, _ = r.plan.evaluate(t)
        scr = lambda p: r.tilt.map(K.MP_screen(p, lon, lat, span))  # noqa: E731
        row = {}
        for c in ("Yemen", "Djibouti"):
            polys = r.country_polys(c)
            m = FRG.measure(GL.project(polys, scr))
            row[c] = {**m, **FRG.decide(m)}
        rule_meas[bid] = {"t": t, "camera_span": round(span, 2), "countries": row}
        rpath.write_text(json.dumps(rule_meas, indent=1, ensure_ascii=False))
        del r
        gc.collect()
    qc["rule_measure"] = rule_meas

    s = Sheet(1800)
    d = s.d

    # ---- header
    s.y = 54
    s.text("FlipCut · 국기 표현 분기 규칙 + 다큐 방송국 톤 비교 시트", 48, s.y, 44, INK, serif=True)
    s.y += 62
    s.text("work_ggt · flipcut/timelapse/ggt_learning · 2026-12-01 · 1080×1920 엔진 실프레임 · PR 미푸시(컨펌 대기)",
           48, s.y, 21, DIM)
    s.y += 40
    s.rule()

    # ---- section 1
    s.section("1", "국기 표현 자동 분기 — 영토 채움 vs 네모 카드",
              "같은 컷(b06_30km, 44.4 s)·같은 카메라에서 규칙만 바꿔 렌더했습니다. 왼쪽은 현재 엔진(예멘·지부티 국기 카드 두 장), "
              "오른쪽은 새 규칙(예멘은 영토 안을 국기로 채우고 테두리·국가명, 지부티는 면적 미달이라 작은 카드 + 헤어라인 지시선).")
    y0 = s.y
    fw = 432
    s.paste(box_label(frame_panel(before_f, fw), "BEFORE · 현재 엔진"), 48, y0)
    s.paste(box_label(frame_panel(after_f, fw), "AFTER · territory_flag_fill"), 48 + fw + 40, y0)
    fh = int(before_f.height * fw / before_f.width)
    ycap = y0 + fh + 12
    s.caption("예멘·지부티 둘 다 3D 국기 카드. 두 카드가 바브엘만데브와 30 km 측정선 위를 덮어 "
              "정작 지형·해협이 가려진다.", 48, ycap, fw, 20, DIM)
    s.caption("예멘 = 국기 채움 + 크림 테두리 + 영토 위 YEMEN / 지부티 = 면적 35,775 px² < 60,000 → 작은 카드 + 지시선. "
              "해협과 측정선이 그대로 보인다.", 48 + fw + 40, ycap, fw, 20, DIM)

    # rule text at right
    rx = 48 + 2 * fw + 80
    rw = 1800 - rx - 48
    yy = y0
    s.text("분기 규칙 (flag_representation_rules.json)", rx, yy, 26, ACCENT)
    yy += 44
    yy = s.wrap("① 영토 내부 국기 채움 territory_flag_fill — 국가 폴리곤이 화면에 있고, "
                "면적 ≥ 60,000 px² 이고 최소 변 ≥ 150 px 일 때.", rx, yy, rw, 21, INK)
    yy += 10
    yy = s.wrap("② 3D 네모 국기 카드 floating_flag_card — ㉠ 화면 밖 원격 세력(미·영·중 등 개입국)일 때, "
                "㉡ 초소형 영토·섬·해협(지부티·지브롤터·바브엘만데브)이라 채워도 식별 불가할 때.", rx, yy, rw, 21, INK)
    yy += 18
    s.text("측정값 (국기 요소 등장 프레임에서 1회 판정)", rx, yy, 22, ACCENT)
    yy += 34
    rows = [("비트", "국가", "면적 px²", "최소 변 px", "판정")]
    for bid, rr in rule_meas.items():
        for c, v in rr["countries"].items():
            rows.append((bid, c, f"{v['area_px2']:,}", f"{v['min_side_px']}",
                         "채움" if v["mode"] == "territory_flag_fill" else "카드"))
    colx = [rx, rx + 118, rx + 232, rx + 348, rx + 468]
    for i, row in enumerate(rows):
        fcol = ACCENT if i == 0 else (INK if i % 2 else (214, 220, 228))
        for cx, cell in zip(colx, row):
            s.text(cell, cx, yy, 19, fcol)
        yy += 28
    yy += 14
    yy = s.wrap("임계값 근거: 60,000 px² = 1080×1920 한 프레임의 5.1 %. 이보다 작으면 국기 띠가 '줄무늬'로 읽히고 "
                "44 px 국가명이 영토 안에 들어가지 않는다. 판정은 프레임마다가 아니라 요소가 처음 등장하는 프레임에서 "
                "한 번 계산해 비트 끝까지 고정한다 — b06 카메라는 계속 밀어붙여 지부티 면적이 38,007 → 90,297 px² 로 "
                "임계값을 넘어가므로, 프레임마다 재면 채움이 중간에 사라지며 팝이 생긴다.", rx, yy, rw, 19, DIM)
    s.y = max(ycap + 90, yy) + 18
    s.rule()

    # ---- section 1 crops
    s.y += 16
    s.text("1:1 네이티브 크롭 (1080×1920 원해상도)", 48, s.y, 24, ACCENT)
    s.y += 40
    fb = (rec_af["flag_frames"] or [{}])[0].get("box_px") or [430, 60, 1080, 560]
    cw, ch = 430, 300
    c1 = after_f.crop((470, 90, 470 + cw, 90 + ch))
    s.paste(box_label(c1, "국기 채움 + 지형 릴리프"), 48, s.y)
    dj = rec_af["marks"]["DJ"]
    c2 = after_f.crop((int(dj[0] - 106), int(dj[1] - 176), int(dj[0] - 106) + cw, int(dj[1] - 176) + ch))
    s.paste(box_label(c2, "초소형 영토 — 작은 카드"), 48 + 470, s.y)
    c3 = sea_component(after_t, (620, 980, 620 + cw, 980 + ch))
    s.paste(box_label(c3, "원격 세력 — 네모 카드"), 48 + 940, s.y)
    yc = s.y + ch + 12
    s.caption("국기 띠가 지형 릴리프(산줄기·와디)를 통과해 보이도록 블렌딩(alpha 0.58, relief 0.85). "
              "테두리 크림 3 px + 외곽 글로우 0.28.", 48, yc, 430, 19, DIM)
    s.caption("지부티 35,775 px²: 채우면 띠가 줄무늬로 읽혀 카드로 분기. 점에는 4 px 코어, 카드까지 1.5 px 지시선.", 518, yc, 430, 19, DIM)
    s.caption("화면 밖에서 개입하는 세력은 영토가 없으므로 카드 + 프레임 밖으로 향하는 헤어라인. "
              "실프레임 위 컴포넌트 시연.", 988, yc, 430, 19, DIM)
    s.y = yc + 100
    s.rule()

    # ---- section 2
    s.section("2", "다큐 방송국 톤 — 전술 마커 · 가는 벡터 선 · 지명 대비",
              "같은 컷(b04_houthis, 26.4 s)·같은 카메라. 왼쪽은 현재 '스티커' 톤(사선 해치 필 + 7 px 금색 항로 + 글로우 핀 + 실사 선박), "
              "오른쪽은 다큐 방송국 톤(절제된 워시 + 2 px 헤어라인 항로 + 저채도 메탈릭 톱뷰 마커 + 리티클 + 지명 헤어라인 지시선 + 8 % 스포트라이트).")
    y0 = s.y
    s.paste(box_label(frame_panel(before_t, fw), "BEFORE · 스티커/굵은 스타일"), 48, y0)
    s.paste(box_label(frame_panel(after_t, fw), "AFTER · 다큐 방송국 톤"), 48 + fw + 40, y0)
    ycap = y0 + fh + 12
    s.caption("굵은 금색 항로 + 검은 외곽선, 사선 해치 국가 필, 글로우 핀, 실사 3D 선박 + 웨이크. "
              "썸네일용 대비는 강하지만 브리핑 화면으로는 무겁다.", 48, ycap, fw, 20, DIM)
    s.caption("2 px 헤어라인 항로 + 작은 열린 화살촉, 국가는 릴리프가 살아있는 절제된 워시 + 크림 국경, "
              "선박은 저채도 톱뷰 실루엣, 해협은 리티클, 지명은 1 px 지시선 + 트래킹 캡션.", 48 + fw + 40, ycap, fw, 20, DIM)

    rx = 48 + 2 * fw + 80
    yy = y0
    s.text("톤 사양 (ggt_docu_tone.TONE)", rx, yy, 26, ACCENT)
    yy += 44
    spec_lines = [
        ("항로선", "1.5–2.5 px (사용 2.0) · 어두운 외곽선 없음 · 작은 화살촉 9 px"),
        ("지시선", "1 px 크림 · 점 4 px · 트래킹 0.12 캡션(그림자 2 px offset, blur 2)"),
        ("지명 잉크", "국소 휘도 > 100 → 어두운 잉크 + 밝은 헤일로 / 그 외 크림 (실측 4.7:1 · 어두운 바다 4.2:1)"),
        ("전술 마커", "톱뷰 평면 실루엣 · 저채도 0.18 · 스틸 #60686F · 1 px 헤어라인 · 그림자 없음"),
        ("리티클", "1.5 px 링 + 4 틱 + 2 px 코어 · 글로우 0.28"),
        ("비네트", "중심 가중 8 % 스포트라이트 (가장자리만 감광, 중심 불변)"),
        ("구름", "0 % (2.5D 지형 베이크에 구름 레이어 없음)"),
    ]
    for k, v in spec_lines:
        s.text("·", rx, yy, 20, ACCENT)
        s.text(k, rx + 18, yy, 20, INK)
        yy = s.wrap(v, rx + 118, yy, rw - 118, 19, DIM, lh=1.35) + 8
    s.y = max(ycap + 90, yy) + 18
    s.rule()

    # ---- section 2 crops
    s.y += 16
    s.text("1:1 네이티브 크롭 · 컴포넌트", 48, s.y, 24, ACCENT)
    s.y += 40
    tk = rec_at["marks"]["TANKER"]
    CWD, CHT = 400, 230
    cA = after_t.crop((int(tk[0] - 120), int(tk[1] - 50), int(tk[0] - 120) + CWD, int(tk[1] - 50) + CHT))
    s.paste(box_label(cA, "전술 마커 (탱커)"), 48, s.y)
    bb = rec_at["marks"]["BAB"]
    cB = after_t.crop((int(bb[0] - 190), int(bb[1] - 200), int(bb[0] - 190) + CWD, int(bb[1] - 200) + CHT))
    s.paste(box_label(cB, "리티클 + 항로 + 지시선"), 478, s.y)
    cC = after_t.crop((120, 760, 120 + CWD, 760 + CHT))
    s.paste(box_label(cC, "헤어라인 항로 (1:1)"), 908, s.y)
    # the SAME box in both panels: identical camera, so this is the same geography twice
    pair = Image.new("RGB", (CWD, CHT), (10, 12, 16))
    bh = CHT // 2 - 1
    bx = (250, 880, 250 + CWD, 880 + bh)
    pair.paste(before_t.crop(bx), (0, 0))
    pair.paste(after_t.crop(bx), (0, bh + 2))
    s.paste(box_label(pair, "같은 지점: 스티커 │ 다큐"), 1338, s.y)
    yc = s.y + CHT + 10
    s.caption("저채도 메탈릭 톱뷰 평면 실루엣: 실제 선체 비율(탱커 5.4:1), 갑판 디테일·선교만 남기고 웨이크·그림자 제거.", 48, yc, 400, 19, DIM)
    s.caption("해협은 글로우 핀 대신 리티클(1.5 px 링 + 4 틱). 바브엘만데브 지명은 1 px 지시선 + 트래킹 캡션.", 478, yc, 400, 19, DIM)
    s.caption("2 px 안티에일리어스 항로. 굵은 금색 + 검은 외곽선을 없애 지형 위에서도 선이 지도를 덮지 않는다.", 908, yc, 400, 19, DIM)
    s.caption("같은 지점·같은 카메라 1:1. 왼쪽 굵은 금색 + 검은 외곽선 + 글로우 핀 / 오른쪽 헤어라인 + 작은 화살촉 + 리티클. "
              "국경 위에서 선 두께 차이가 지도를 살리느냐 덮느냐를 가른다.", 1338, yc, 400, 19, DIM)
    s.y = yc + 92

    # component strip
    s.text("컴포넌트 세트 (원본 크기)", 48, s.y, 22, ACCENT)
    s.y += 36
    strip = Image.new("RGB", (1704, 250), (24, 30, 38))
    sd = ImageDraw.Draw(strip)
    xx = 20
    for kind, w in (("container", 168), ("tanker", 178), ("carrier", 188), ("warship", 168)):
        hull = DTL.tactical_hull(kind, w)
        strip.paste(hull, (xx, 96), hull)
        sd.text((xx, 162), {"container": "컨테이너선", "tanker": "유조선",
                            "carrier": "항공모함", "warship": "구축함"}[kind], font=kr(20), fill=DIM)
        xx += w + 34
    ring = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
    rg = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
    DTL.target_ring(ring, rg, 60, 60, r=40)
    strip.paste(ring, (xx, 60), ring)
    sd.text((xx, 162), "리티클", font=kr(20), fill=DIM)
    xx += 150
    card = Image.new("RGBA", (260, 120), (0, 0, 0, 0))
    gl = Image.new("RGBA", (260, 120), (0, 0, 0, 0))
    FRG.remote_flag_card(card, gl, 70, 60, "GB", wg=72, leader_to=(240, 96))
    DTL.docu_label(card, "UK", 116, 44, size=22, tracking=0.14, anchor="left")
    strip.paste(card, (xx, 32), card)
    sd.text((xx, 162), "원격 세력 카드", font=kr(20), fill=DIM)
    xx += 238
    # hairline route with its small open head, at 1:1
    ln = Image.new("RGBA", (210, 90), (0, 0, 0, 0))
    DTL.thin_line(ln, [(12, 46), (110, 46), (176, 34)], width=2.0, arrow=True, head_px=9)
    strip.paste(ln, (xx, 48), ln)
    sd.text((xx, 162), "항로 + 화살촉 9 px", font=kr(20), fill=DIM)
    xx += 214
    # leader with a date, the reference's "연도 헤어라인"
    ld = Image.new("RGBA", (236, 100), (0, 0, 0, 0))
    DTL.leader(ld, (12, 76), (78, 38), "NOV 2023", size=22, tracking=0.12, side="right")
    strip.paste(ld, (xx, 30), ld)
    sd.text((xx, 162), "연도 지시선", font=kr(20), fill=DIM)
    s.paste(strip, 48, s.y)
    s.y += 250 + 20
    s.caption("모두 ggt_docu_tone / ggt_flag_rules 의 공용 부품 — 스펙 op(`tactical` / `target` / `leader` / `micro_flag` / "
              "`fill: {flag: YE}`)만으로 호출된다. 코드가 에피소드마다 복사되지 않는다.", 48, s.y, 1700, 20, DIM)
    s.y += 70

    out.parent.mkdir(parents=True, exist_ok=True)
    s.save(out)
    qc["sheet"] = str(out)
    qc["rule_doc"] = str(FRG.RULE_PATH)
    qc_out.write_text(json.dumps(qc, indent=1, ensure_ascii=False))
    return qc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(WORKSPACE / "downloads" / "flipcut_flag_and_docu_preview.jpg"))
    ap.add_argument("--qc", default=str(WORKSPACE / "downloads" / "flipcut_flag_and_docu_preview.qc.json"))
    ap.add_argument("--mode", default="all", choices=["all", "stills"])
    ap.add_argument("--force", action="store_true", help="re-render cached panels")
    a = ap.parse_args(argv)
    qc = build(Path(a.out), Path(a.qc), a.mode)
    print(json.dumps({"sheet": qc.get("sheet"), "rule_measure": qc.get("rule_measure")},
                     indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
