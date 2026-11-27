#!/usr/bin/env python3
"""FlipCut · docu bank — PAST/MODERN pack (과거·현대 컷인 배경 4 + 현대 공백 에셋 3).

3대 재생목록(성경 / 그 이후 과거 / 현대) 중 **과거 전쟁 · 현대 지정학/테크** 스토리를
완성하기 위한 팩. 두 갈래를 한 파일에서 다룬다.

  1. 컷인 배경 4종 (`assets_docu/backdrops/`, 1080×1920, `docu_backdrops` 규약 그대로)
       bg_medieval_battlefield · bg_ww2_landing_beach
       bg_semiconductor_fab    · bg_modern_strait_port
  2. 공백 유닛 3종 (`assets_docu/`, 512 RGBA, `docu_war` 규약 그대로)
       unit_euv_lithography_docu · unit_semiconductor_fab_docu · unit_cyber_server_docu

`scenarios/README.md`의 남은 빈 컷은 대만 반도체 3컷(92% SUB-10NM / TSMC 70.2% /
74% BELOW 7NM)이다. 그 사유가 "반도체 팹·웨이퍼 스프라이트가 없다"였고, 이 3종이 그 자리다.

파일 격리 (다른 작업이 동시에 이 뱅크를 쓰고 있다):
  * `assets_docu/manifest.json` — **쓰기 직전에 재읽기**해 id 병합. SPECS에 없는 id는 보존.
  * `assets_docu/backdrops_manifest.json` — 이미 있으면(6종) id 병합, 없으면 신규 4종만.
  * 기존 배경 6장·기존 유닛 74종 파일은 읽기만 한다. `docu_backdrops.py`의 SPECS도 건드리지 않는다.

  python3 docu_modern_war_pack.py --gen             # raw 결손분 images 생성 (유닛+배경)
  python3 docu_modern_war_pack.py --gen --id bg_x   # 한 장만 재생성
  python3 docu_modern_war_pack.py                   # raw → 정규화 → manifest 병합 + QC
  python3 docu_modern_war_pack.py --check           # QC만 (쓰기 없음)
  python3 docu_modern_war_pack.py --sheet           # downloads/flipcut_modern_war_pack_sheet.png
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "assets_civ"))

from normalize import matte, clean_resize          # noqa: E402  (공용 매팅 코어)
import docu_backdrops as DB                        # noqa: E402  (cover·grade·scrim·place)
import docu_catalog as DC                          # noqa: E402  (TXT·폰트·ground·sprite)
from docu_war import defringe                       # noqa: E402  (경계 프린지 동일 규칙)

DOWN = Path("/workspace/downloads")
OUT = HERE / "out_docu"
SPR = HERE / "assets_docu"
BANK = SPR / "backdrops"
RAW_U = SPR / "raw"
RAW_B = BANK / "raw"
MANIFEST = SPR / "manifest.json"
BANK_MANIFEST = SPR / "backdrops_manifest.json"
SHEET = DOWN / "flipcut_modern_war_pack_sheet.png"
QC_PATH = OUT / "modern_war_pack_qc.json"

CANVAS, GROUND_Y, GROUND_X, FOOT_MARGIN = 512, 488, 256, 10
BW, BH = 1080, 1920
SAFE_Y = DB.SAFE_Y                     # 1580 — 2줄 자막 안전대

# ---------------------------------------------------------------- style blocks
UNIT_STYLE = (
    "photorealistic documentary still, realistic human and machine proportions, "
    "matte materials (painted steel, concrete, glass, cable sheathing), "
    "muted desaturated natural palette, no glossy highlights, no gold ornament, "
    "soft even daylight from slightly above, crisp fine detail, "
    "isolated single subject with a small margin inside the frame, "
    "flat solid magenta #FF00FF background, no text, no letters, no numbers, "
    "no logos, no branding, no printed labels, no readable markings, no watermark, "
    "no border, no display base, no pedestal, no plinth, no circular ring, "
    "no stand, no pole, no flagpole, no scenery, no ground plane, no cast shadow"
)

# ---------------------------------------------------------------- units (3)
# (id, era, category, fit, ko, use, prompt-body)
UNIT_SPECS = [
    ("unit_euv_lithography_docu", "modern", "tech", 470,
     "EUV 노광 장비·웨이퍼 모듈",
     "반도체 팹 스토리 — 92% SUB-10NM / 74% BELOW 7NM 같은 수치 컷의 주역",
     "a modern extreme-ultraviolet lithography scanner seen from a three-quarter "
     "elevated angle: one large sealed machine roughly the size of a city bus, a matte "
     "off-white panelled enclosure with recessed access doors and lift handles, a front "
     "wafer-handling bay with a robot arm inside a glass panel, a flat operator console "
     "with a completely blank dark screen beside it, thick grey cable conduits and a "
     "stainless steel wafer transport cart with two open flat wafer carriers holding "
     "mirror-polished silicon wafers, small anonymous cooling grilles, every panel "
     "unmarked, the machine's own castor feet and the cart's wheels resting on the ground"),
    ("unit_semiconductor_fab_docu", "modern", "tech", 470,
     "현대 반도체 팹 클린룸 단지",
     "TSMC/ASML 공급망 지도 — 대만·한국·미국 팹 위치 컷",
     "a modern semiconductor fabrication plant complex seen from a three-quarter "
     "elevated angle: one long white four-storey cleanroom building with softly rounded "
     "corners and dark horizontal window bands, a flat roof crowded with air-handling "
     "units, exhaust stacks and thin vent pipes, a lower grey utility building joined "
     "to its flank, a plain asphalt service yard with a simple perimeter fence and a "
     "few empty parking bays at its foot, matte painted steel and concrete, silvery "
     "insulated pipe runs along the wall, no signage, no flags, the yard and fence "
     "resting flat on the ground"),
    ("unit_cyber_server_docu", "modern", "tech", 470,
     "데이터센터 서버랙·사이버 노드",
     "사이버전·인프라 스토리 — 데이터센터·해저케이블·AI 전력 컷",
     "a modern data-centre server rack seen from a three-quarter elevated angle: one "
     "full-height black steel cabinet with the front frame open and no door, three shelves "
     "of flat rack server units showing rows of tiny amber and pale blue status lights, "
     "neat bundles of blue and grey network cables looping from the server ports up into a "
     "short overhead cable tray fixed on the cabinet's own top frame, a slim floor-standing "
     "cooling unit beside it with a plain louvered grille, matte dark grey and black metal, "
     "every surface unmarked, the cabinet's levelling feet and the cooler's castors resting "
     "on the floor"),
]

# ---------------------------------------------------------------- backdrops (4)
# id, ko, use, stage_y, horizon_y, light, grade, prompt-body
BACKDROP_SPECS = [
    dict(
        id="bg_medieval_battlefield", ko="안개 낀 중세·근대 평원 전장",
        use="중세·근세 전쟁 — 진군·대치·패주. 기사·후사르·전열보병·야전포",
        stage_y=1450, horizon_y=980, light=(1.00, 1.00, 1.01),
        grade=dict(chroma=0.50, contrast=1.04, lift=-3.0, vig=0.16),
        prompt=(
            "a wide empty battlefield on a flat misty plain at dawn after rain, seen from "
            "a slightly raised eye level: wet churned earth with deep cart ruts and "
            "shallow puddles reflecting the pale sky in the foreground, trampled winter "
            "grass and mud, a line of leaning broken wooden fence stakes along a shallow "
            "ditch in the middle distance, thin ground mist lying in flat layers across "
            "the plain, a bare distant treeline dissolving into haze, low heavy grey "
            "clouds with no break in them"
        ),
    ),
    dict(
        id="bg_ww2_landing_beach", ko="2차대전 상륙 해변과 콘크리트 방벽",
        use="2차대전 상륙전 — 상륙정·보병·전차. 노르망디·태평양 상륙",
        stage_y=1520, horizon_y=760, light=(0.98, 1.00, 1.04),
        grade=dict(chroma=0.44, contrast=1.05, lift=-2.0, vig=0.15),
        prompt=(
            "a Second World War landing beach in northern France under a heavy overcast "
            "sky: wet grey-brown sand scored with tyre ruts in the foreground, rough grey "
            "surf breaking in long low lines diagonally across the middle distance, a tall "
            "concrete anti-tank wall with a sloped face running along the far side of the "
            "sand, coils of rusted barbed wire and angled steel hedgehog obstacles "
            "half-buried in the wet sand, wet shingle and dune grass beyond the wall, "
            "rain haze, no landing craft, no boats, no wreckage"
        ),
    ),
    dict(
        id="bg_semiconductor_fab", ko="현대 반도체 클린룸 내부",
        use="반도체·공급망 — 클린룸 브리핑. EUV 장비·웨이퍼·기술자",
        stage_y=1470, horizon_y=880, light=(1.02, 1.00, 0.96),
        grade=dict(chroma=0.46, contrast=1.02, lift=1.0, vig=0.13),
        prompt=(
            "interior of a modern semiconductor cleanroom seen from a raised eye level: a "
            "long sterile corridor of cream-white wall panels and a polished grey epoxy "
            "floor running away from the camera, a row of large sealed process machines "
            "along the right side with blank dark service panels and thick cable trays "
            "overhead, a ceiling of recessed rectangular light fixtures, a wide glass "
            "partition at the far end with an amber-lit lithography bay behind it, two "
            "stainless steel wafer-transport carts parked against the wall, faint "
            "reflections on the floor, every screen blank and dark"
        ),
    ),
    dict(
        id="bg_modern_strait_port", ko="황혼의 현대 컨테이너 항만과 좁은 해협(항공 부감)",
        use="현대 지정학 — 해협·공급망·봉쇄. 배 유닛은 수면 y1200~1650에, 인물 스케일 컷에는 쓰지 않는다",
        stage_y=1400, horizon_y=110, light=(0.96, 1.00, 1.06),
        grade=dict(chroma=0.52, contrast=1.02, lift=2.0, vig=0.14, gamma=0.96),
        prompt=(
            "a documentary aerial photograph of a large container port terminal on a narrow "
            "strait at dusk, camera high above the channel looking down at about seventy "
            "degrees: dark grey-green water with fine ripple texture occupying the left and "
            "lower part of the frame, a long quay with stacked blue, rust red and grey "
            "containers and three rail-mounted gantry cranes along the upper right, the far "
            "shore a narrow dark band at the top, everything seen clearly from above with long "
            "soft shadows, empty water, no ships, no boats"
        ),
        raw_note="선박 스프라이트는 3/4 부감이라 수평 시점 항만 사진에서는 배가 뜬 것처럼 보인다. "
                 "수면과 시점이 맞는 항공 부감(v5)을 채택하고, 같은 날 만든 v1·v2·v3·v4는 "
                 "raw/bg_modern_strait_port_v*.png로 남겼다(v3는 우측 끝에 걸린 다른 배를 잘라낸 원판).",
    ),
]

VISUAL = {
    "bg_medieval_battlefield": dict(
        text_free=True, people_free=True,
        note="젖은 흙길·고랑·물웅덩이·부러진 말뚝·안개. 병사·말·깃발·무기 0."),
    "bg_ww2_landing_beach": dict(
        text_free=True, people_free=True,
        note="젖은 모래·파도·콘크리트 방벽·철조망·대전차 장애물. 인물·상륙정·난파선 0."),
    "bg_semiconductor_fab": dict(
        text_free=True, people_free=True,
        note="클린룸 복도·설비 라인·빈 스크린·웨이퍼 카트. 인물·장비 각인 문자 0."),
    "bg_modern_strait_port": dict(
        text_free=True, people_free=True,
        note="컨테이너 열·갠트리 크레인·황혼 해협. 배·사람·항만 표지판 문자 0."),
}


# ---------------------------------------------------------------- generation
def gen_missing(force_id: str = "") -> None:
    RAW_U.mkdir(parents=True, exist_ok=True)
    RAW_B.mkdir(parents=True, exist_ok=True)
    jobs = [("unit", s[0], f"{UNIT_STYLE} — {s[6]}.") for s in UNIT_SPECS]
    jobs += [("backdrop", s["id"], f"{DB.STYLE}, {s['prompt']}.") for s in BACKDROP_SPECS]
    for kind, aid, prompt in jobs:
        if force_id and aid != force_id:
            continue
        out = (RAW_U if kind == "unit" else RAW_B) / f"{aid}.png"
        if out.exists() and not force_id:
            print(f"  skip {aid} (raw exists)")
            continue
        print(f"  gen  {aid} …", flush=True)
        r = subprocess.run(["images", prompt, "--out", str(out)],
                           capture_output=True, text=True)
        ok = out.exists() and out.stat().st_size > 40000
        print(f"  {aid:32s} {'ok' if ok else 'FAIL'} {r.stdout.strip()[:120]}", flush=True)
        if not ok:
            print(r.stderr[:500])


# ---------------------------------------------------------------- units
def build_unit(spec, qc_only=False):
    aid, era, cat, fit, ko, use, body = spec
    raw = Image.open(RAW_U / f"{aid}.png")
    rgba, key = matte(raw)

    bb = rgba.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
    if not bb:
        raise RuntimeError(f"{aid}: empty matte")
    sprite = rgba.crop(bb)

    s = min(fit / max(sprite.width, sprite.height),
            (GROUND_Y - FOOT_MARGIN) / sprite.height,
            (CANVAS - 2 * FOOT_MARGIN) / sprite.width)
    w, h = max(1, round(sprite.width * s)), max(1, round(sprite.height * s))
    sprite = defringe(clean_resize(sprite, (w, h)))

    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    x0, y0 = int(round(GROUND_X - w / 2)), GROUND_Y - h
    canvas.alpha_composite(sprite, (x0, y0))

    cov = (np.asarray(canvas)[..., 3] > 40).sum(1).astype(np.float32)
    rows = np.where(cov >= max(3.0, cov.max() * 0.22))[0]
    foot_y = int(rows.max()) if rows.size else GROUND_Y

    arr = np.asarray(canvas).astype(np.float32)
    al = arr[..., 3] / 255.0
    edge = (al > 0.12) & (al < 0.55)
    if edge.any():
        ec = arr[..., :3][edge]
        pink = float(np.mean(np.minimum(ec[:, 0], ec[:, 2]) - ec[:, 1]))
        keyness_e = np.clip((np.minimum(ec[:, 0], ec[:, 2]) - ec[:, 1]) / 255.0, 0, 1)
        halo = float(np.mean(keyness_e > 0.25))
        bright = float(np.mean(ec.mean(-1)))
    else:
        pink = halo = bright = 0.0
    soft = float(((al > 0.02) & (al < 0.98)).mean())
    cover = float((al > 0.5).mean())
    corner = float(al[:8, :8].max())
    from scipy import ndimage
    keyness = np.clip((np.minimum(arr[..., 0], arr[..., 2]) - arr[..., 1]) / 255.0, 0, 3)
    band = ((al > 0.05) & (al < 0.985)) | ndimage.binary_dilation(
        (al > 0.05) & (al < 0.985), np.ones((3, 3)))
    edge_key = float(keyness[band].mean()) if band.any() else 0.0
    qc = dict(edge_pink=round(pink, 2), halo_ratio=round(halo, 4),
              edge_bright=round(bright, 1), soft_ratio=round(soft, 4),
              cover=round(cover, 4), corner_alpha=round(corner, 3),
              edge_key=round(edge_key, 4), key=[int(v) for v in key],
              halo_ok=bool(round(halo, 4) == 0.0 and corner == 0.0 and edge_key < 0.02))

    entry = dict(
        id=aid, era=era, category=cat, ko=ko, fit=fit, use=use,
        file=f"assets_docu/{aid}.png",
        canvas=[CANVAS, CANVAS], bbox=[x0, y0, x0 + w, y0 + h],
        size=[w, h], anchor=[GROUND_X, GROUND_Y], foot=[GROUND_X, foot_y],
        figure_h=h, base=0, style="docu",
        prompt=f"{UNIT_STYLE} — {body}.",
        raw=f"assets_docu/raw/{aid}.png",
        source="AI-generated with the `images` command (flat #FF00FF key, matted by assets_civ/normalize.matte)",
        license="AI-generated for this workspace — no third-party asset licence",
        qc=qc,
    )
    if not qc_only:
        canvas.save(SPR / f"{aid}.png", optimize=True)
    return canvas, entry


ERA_ORDER = ["ancient", "medieval", "earlymodern", "worldwar", "modern", "future"]


def merge_units(entries):
    """쓰기 직전 재읽기 → id 병합. 다른 작업이 넣은 엔트리는 그대로 남긴다."""
    man = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    by_id = {e["id"]: e for e in (man.get("assets") or [])}
    for e in entries:
        by_id[e["id"]] = e
    assets = list(by_id.values())
    assets.sort(key=lambda e: (ERA_ORDER.index(e["era"]) if e["era"] in ERA_ORDER else 99,
                               e["id"]))
    man.update(
        name=man.get("name") or "FlipCut documentary (실사 다큐) asset bank — pedestal-free sprites",
        version=man.get("version") or "1.0",
        canvas=[CANVAS, CANVAS], anchor=[GROUND_X, GROUND_Y],
        convention="feet on the alpha bottom (foot), centred; longest side = fit; "
                   "base=0 means no plinth/ring/pole is baked in",
        lighting="soft even daylight from slightly above-left, matte surfaces, muted palette",
        generator="`images` command, flat #FF00FF key → matte() in assets_civ/normalize.py",
        halo_budget=0.0, count=len(assets),
        eras=sorted({e["era"] for e in assets}),
        categories=sorted({e["category"] for e in assets}),
        assets=assets,
    )
    MANIFEST.write_text(json.dumps(man, ensure_ascii=False, indent=1))
    return len(assets)


# ---------------------------------------------------------------- backdrops
def build_backdrop(spec, qc_only=False):
    raw = Image.open(RAW_B / f"{spec['id']}.png")
    img = DB.grade(DB.cover(raw.convert("RGB"), BW, BH), **spec["grade"])
    if not qc_only:
        img.save(BANK / f"{spec['id']}.png", optimize=True)
    entry = dict(
        id=spec["id"], ko=spec["ko"], use=spec["use"],
        file=f"assets_docu/backdrops/{spec['id']}.png",
        raw=f"assets_docu/backdrops/raw/{spec['id']}.png",
        raw_size=list(raw.size), size=[BW, BH],
        stage_y=spec["stage_y"], horizon_y=spec["horizon_y"], light=list(spec["light"]),
        subtitle_safe_y=SAFE_Y, sub_scrim=DB.scrim_for(img), grade=spec["grade"],
        prompt=f"{DB.STYLE}, {spec['prompt']}.",
        qc=dict(opaque=True, text_free=VISUAL[spec["id"]]["text_free"],
                people_free=VISUAL[spec["id"]]["people_free"],
                note=VISUAL[spec["id"]]["note"]),
    )
    if spec.get("raw_note"):
        entry["raw_note"] = spec["raw_note"]
    return img, entry


def merge_backdrops(entries):
    """기존 6종은 건드리지 않고 id 병합 (없으면 신규 4종만으로 생성)."""
    man = json.loads(BANK_MANIFEST.read_text()) if BANK_MANIFEST.exists() else {}
    prev = man.get("assets") or []
    by_id = {e["id"]: e for e in prev}
    for e in entries:
        by_id[e["id"]] = e
    assets = list(by_id.values())
    man.update(
        name=man.get("name") or "flipcut_docu_backdrops",
        version=man.get("version") or "1.0",
        canvas=[BW, BH], aspect="9:16",
        convention=("빈 무대 — 인물·글자·배 0. 유닛은 stage_y에 발끝을 맞추고, "
                    f"y≥{SAFE_Y}에는 장면 요소를 두지 않는다(2줄 자막 안전대)."),
        grade="docu bank tone (chroma 0.44–0.66, gentle S, soft vignette)",
        generator="docu_backdrops.py / docu_modern_war_pack.py (images → cover → grade)",
        count=len(assets), subtitle_safe=[SAFE_Y, BH],
        assets=assets,
    )
    BANK_MANIFEST.write_text(json.dumps(man, ensure_ascii=False, indent=1))
    return len(assets), len(assets) - len(prev)


# ---------------------------------------------------------------- composites
# (배경, [(aid, cx, foot_y, h_px, sat, shadow, gain)], 자막 2줄, 오버라인, 캡션)
CUTS = [
    dict(tag="01", bg="bg_semiconductor_fab", overline="CLEANROOM · EUV BAY",
         ko="반도체 클린룸, 기술자 2인과 EUV 노광 장비",
         layers=[("char_engineer_analyst_docu", 318, 1530, 300, 0.62, 0.85, 0.92),
                 ("unit_euv_lithography_docu", 720, 1570, 470, 0.60, 0.80, 0.92)],
         sub=("클린룸 안, 웨이퍼 한 장이 3개월을 지난다", "92%는 이 안에서 나온다"),
         note="인물 300px(1.75m) · 장비 470px — 장비 몸체가 인물의 2배 이상인 실제 체급. "
              "발끝·캐스터 y1530/1570 < 안전대 1580."),
    dict(tag="02", bg="bg_modern_strait_port", overline="STRAIT PORT · DUSK",
         ko="황혼의 항만 수로와 원유 탱커(VLCC)",
         layers=[("unit_oil_tanker_docu", 430, 1500, 300, 0.52, 1.6, 0.80)],
         sub=("하루 2,090만 배럴이 이 물길로 지난다", "최협부는 21마일 — 34킬로미터 남짓"),
         note="탱커 300px · 수면 접지 4단(톤 0.80 · 선체 하단 암부 · 접지 그림자 · 수면 덮기) + "
              "선미 항적. 크레인·부두를 가리지 않는 수로에 얹었다."),
]


def place_water_ship(frame, bg, aid, cx, foot, h, sat, shadow, gain):
    """3/4 부감 선박을 수면에 얹는다 — 톤 감쇠 + 하단 암부 + 접지 그림자 + 수면 덮기 + 물보라·항적.

    `docu_backdrops.place(water=True)`만으로는 배가 뜬 것처럼 보인다(스프라이트가 스튜디오
    광으로 그려져 황혼 수면보다 밝고, 수평 시점 배경에서는 시점 자체가 어긋난다). 항공 부감
    (70° 전후) 배경에서 아래 5단 처리로 수면에 먹인다. 수평 시점·근경 대형 배는 이 방법으로도
    어색하므로 그런 컷에는 수평 시점 선박 스프라이트가 따로 필요하다.
    """
    from PIL import ImageFilter
    sp = Image.open(SPR / f"{aid}.png").convert("RGBA")
    a = np.asarray(sp).astype(np.float32)
    rgb, al = a[..., :3], a[..., 3:4]
    L = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    rgb = L[..., None] + (rgb - L[..., None]) * sat
    rgb = rgb * np.array((0.94, 1.00, 1.04), np.float32) * gain
    hh = rgb.shape[0]
    k = int(hh * 0.70)
    grad = np.ones((hh, 1, 1), np.float32)
    grad[k:, :, 0] = np.linspace(1.0, 0.55, hh - k)[:, None]
    sp = Image.fromarray(np.dstack([np.clip(rgb * grad, 0, 255), al]).astype(np.uint8), "RGBA")
    sp = sp.crop(sp.getbbox())
    sc = h / sp.height
    sp = sp.resize((max(1, round(sp.width * sc)), int(round(h))), Image.LANCZOS)
    px, py = int(round(cx - sp.width / 2)), int(round(foot - sp.height))

    # 1) 선체 밑 접지 그림자 — 선체 폭에 붙여 아래로 살짝
    sh = Image.new("L", frame.size, 0)
    ImageDraw.Draw(sh).ellipse([px + sp.width * 0.06, foot - 6,
                                px + sp.width * 0.94, foot + 14], fill=205)
    sh = sh.filter(ImageFilter.GaussianBlur(7))
    lay = Image.new("RGBA", frame.size, (8, 10, 12, 0))
    lay.putalpha(sh.point(lambda v: int(min(240, v * 0.62 * shadow))))
    frame.alpha_composite(lay)
    frame.alpha_composite(sp, (px, py))

    # 2) 수면이 선체 하단을 덮게 — 배가 물에 먹힌 자리
    x0, x1 = max(0, px - 4), min(frame.width, px + sp.width + 4)
    y0, y1 = max(0, foot - 16), min(frame.height, foot + 14)
    sl = bg.crop((x0, y0, x1, y1))
    m = np.zeros((sl.height, sl.width), np.float32)
    t = min(10, sl.height)
    m[:t, :] = np.linspace(0, 1, t)[:, None] ** 1.6
    m[t:, :] = 1.0
    frame.paste(sl, (x0, y0), Image.fromarray((m * 240).astype(np.uint8), "L"))

    # 3) 선수 물보라
    w = Image.new("RGBA", frame.size, (226, 232, 234, 0))
    d = ImageDraw.Draw(w)
    for i in range(6):
        d.ellipse([px - sp.width * 0.02 - i * 9, foot - 14 + i * 2,
                   px + sp.width * 0.10 + i * 4, foot - 2 + i * 2], fill=max(0, 70 - i * 11))
    w.putalpha(w.getchannel("A").filter(ImageFilter.GaussianBlur(4)))
    frame.alpha_composite(w)

    # 4) 선미 항적
    wl = Image.new("L", frame.size, 0)
    dw = ImageDraw.Draw(wl)
    for i in range(7):
        dw.ellipse([px - 6 - i * 13, foot - 4 - i * 2, px + 34 + i * 3, foot + 7 + i * 2],
                   fill=max(0, 60 - i * 9))
    wl = wl.filter(ImageFilter.GaussianBlur(5))
    wt = Image.new("RGBA", frame.size, (206, 214, 218, 0))
    wt.putalpha(wl)
    frame.alpha_composite(wt)
    return (px, py, px + sp.width, foot)


def compose(cut):
    spec = next(s for s in BACKDROP_SPECS if s["id"] == cut["bg"])
    frame = DB._load(BANK / f"{cut['bg']}.png").convert("RGBA")
    bg = frame.copy()
    boxes = []
    for (aid, cx, foot, h, sat, sh, gain) in cut["layers"]:
        water = aid.endswith(("tanker_docu", "carrier_docu", "ship_docu", "boat_docu"))
        if water:
            boxes.append(place_water_ship(frame, bg, aid, cx, foot, h, sat, sh, gain))
        else:
            boxes.append(DB.place(frame, aid, cx, foot, h, sat, sh,
                                  light=spec["light"], gain=gain))
    man = json.loads(BANK_MANIFEST.read_text())
    entry = next(e for e in man["assets"] if e["id"] == cut["bg"])
    DB.scrim(frame, strength=entry.get("sub_scrim", 150))
    d = ImageDraw.Draw(frame)
    for x in range(36, BW - 36, 26):
        d.line([(x, SAFE_Y), (x + 13, SAFE_Y)], fill=(232, 224, 206, 58), width=2)
    subs = DB.subtitles(frame, cut["sub"])
    return frame.convert("RGB"), boxes + subs


# ---------------------------------------------------------------- QC
def luma(im):
    a = np.asarray(im).astype(np.float32) / 255.0
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def qc_record(unit_entries, bg_entries):
    rows, ok = [], True
    for e in unit_entries:
        im = Image.open(SPR / f"{e['id']}.png").convert("RGBA")
        a = np.asarray(im)
        ar = np.where((a[..., 3] > 10).any(1))[0]
        row = dict(id=e["id"], ko=e["ko"], size=list(im.size), mode=im.mode,
                   base=e["base"], figure_h=e["figure_h"], foot=e["foot"],
                   alpha_top=int(ar.min()), alpha_bottom=int(ar.max()),
                   corner_px=float(a[0, 0, 3] / 255.0) + float(a[0, -1, 3] / 255.0),
                   **e["qc"])
        rows.append(row)
        ok &= bool(im.size == (CANVAS, CANVAS) and e["base"] == 0
                   and e["qc"]["halo_ratio"] == 0.0 and e["qc"]["corner_alpha"] == 0.0
                   and e["qc"]["edge_key"] < 0.02)
    brows = []
    for e in bg_entries:
        im = DB._load(BANK / f"{e['id']}.png")
        band = DB.band_stats(im, SAFE_Y, DB.SUB_BAND[1])
        bsc = DB.scrimmed_stats(im, e.get("sub_scrim", 150))
        cr = DB.contrast_ratio(0.93, bsc["mean"])
        brows.append(dict(id=e["id"], ko=e["ko"], size=list(im.size), mode=im.mode,
                          luma=round(float(luma(im).mean()), 4), stage_y=e["stage_y"],
                          horizon_y=e["horizon_y"], sub_scrim=e["sub_scrim"],
                          band_scrim=bsc, sub_contrast_scrim=cr,
                          text_free=e["qc"]["text_free"],
                          people_free=e["qc"]["people_free"],
                          note=e["qc"]["note"]))
        ok &= bool(im.size == (BW, BH) and im.mode == "RGB" and cr >= 4.5
                   and e["qc"]["text_free"] and e["qc"]["people_free"])
    cuts = []
    for cut in CUTS:
        frame, boxes = compose(cut)
        units = boxes[:len(cut["layers"])]
        subs = boxes[len(cut["layers"]):]
        cuts.append(dict(tag=cut["tag"], bg=cut["bg"], size=list(frame.size),
                         units=[dict(aid=l[0], box=[round(v) for v in b])
                                for l, b in zip(cut["layers"], units)],
                         unit_bottom=max(b[3] for b in units),
                         subtitle_boxes=[[round(v) for v in b] for b in subs],
                         subtitle_inside_band=all(b[1] >= SAFE_Y and b[3] <= 1900
                                                  and b[0] >= 40 and b[2] <= BW - 40
                                                  for b in subs),
                         scene_below_safe=any(b[3] >= SAFE_Y for b in units)))
        ok &= (max(b[3] for b in units) < SAFE_Y
               and all(b[1] >= SAFE_Y for b in subs))
    rep = dict(pack="flipcut_modern_war_pack", canvases=dict(unit=[CANVAS, CANVAS],
                                                              backdrop=[BW, BH]),
               subtitle_safe=[SAFE_Y, BH], units=rows, backdrops=brows, cuts=cuts,
               pass_=bool(ok))
    OUT.mkdir(parents=True, exist_ok=True)
    QC_PATH.write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    return rep


# ---------------------------------------------------------------- sheet
def sheet():
    import docu_sheet  # noqa: F401  (뱅크 관례 확인용)

    CREAM, MUTED, ACCENT, BG = DC.CREAM, DC.MUTED, DC.ACCENT, DC.BG
    KR, MONT, CINZEL = DC.KR, DC.MONT, DC.CINZEL

    uman = json.loads(MANIFEST.read_text())
    ue = [next(e for e in uman["assets"] if e["id"] == s[0]) for s in UNIT_SPECS]
    bman = json.loads(BANK_MANIFEST.read_text())
    be = [next(e for e in bman["assets"] if e["id"] == s["id"]) for s in BACKDROP_SPECS]

    M, GAP = 76, 44
    cw = (3 * BW - 2 * GAP) // 4
    ch = round(cw * BH / BW)
    PAGE_W = 2 * M + 3 * BW + 2 * GAP
    head_h = 392
    bg_lab = 240
    unit_y = head_h + ch + bg_lab + 100
    unit_h = 470
    cut_y = unit_y + unit_h + 306
    qc_y = cut_y + BH + 250
    tile_w, band_w = 420, 396
    band_h = round(band_w * 740 / BW)
    page_h = qc_y + max(tile_w + 112, band_h + 96) + 40
    page = Image.new("RGBA", (PAGE_W, page_h), BG + (255,))
    d = ImageDraw.Draw(page)
    qc: list = []

    def wrap(text, x, y, width, size, fill, tag, lead=25):
        line, ly = "", y
        for wd in text.split(" "):
            t = (line + " " + wd).strip()
            if line and DC.measure(t, size, KR, 0, "Medium")[0] > width:
                DC.TXT(page, line, x, ly, size, KR, fill, weight="Medium", qc=qc, tag=f"{tag}:{ly}")
                line, ly = wd, ly + lead
            else:
                line = t
        if line:
            DC.TXT(page, line, x, ly, size, KR, fill, weight="Medium", qc=qc, tag=f"{tag}:{ly}")

    # ---- header
    DC.TXT_tracked(page, "FLIPCUT · DOCU · PAST & MODERN PACK",
                   M, 60, 20, CINZEL, (183, 158, 122), tracking=0.32, qc=qc, tag="H1")
    DC.TXT(page, "과거·현대 컷인 배경 4종 + 현대 공백 에셋 3종", M, 102, 62, KR, CREAM,
           qc=qc, tag="H2")
    DC.TXT(page, "성경 / 그 이후 과거 / 현대 3대 재생목록 중 과거 전쟁·현대 테크를 덮는 팩. "
                 "배경은 인물·글자·배 0인 빈 무대(1080×1920), 유닛은 512 RGBA · base 0 · halo 0.0000.",
           M, 192, 23, KR, (204, 196, 184), weight="Medium", qc=qc, tag="H3")
    DC.TXT(page, f"배경 4 + 유닛 3 · 유닛 발끝은 y<{SAFE_Y} · 자막은 안전대 안에만 · "
                 "합성 예시 2컷은 실좌표 1080×1920 그대로",
           M, 230, 20, KR, (166, 160, 148), weight="Medium", qc=qc, tag="H4")
    DC.TXT(page, f"뱅크 현황 — 유닛 {uman['count']}종 · 배경 {bman['count']}종 "
                 f"(기존 배경 6장 보존, 이 팩에서 4장 추가)",
           M, 262, 18, MONT, (150, 176, 158), qc=qc, tag="H5")
    d.line([(M, head_h - 64), (PAGE_W - M, head_h - 64)], fill=(70, 68, 64), width=2)

    # ---- A. backdrops
    DC.TXT_tracked(page, "A · EMPTY STAGE BACKDROPS — NO PEOPLE · NO TEXT · NO SHIPS",
                   M, head_h - 44, 18, CINZEL, (183, 158, 122), tracking=0.26,
                   qc=qc, tag="A0")
    step = (3 * BW - 4 * cw) // 3
    for k, s in enumerate(be):
        x0 = M + k * (cw + step)
        im = DB._load(BANK / f"{s['id']}.png").resize((cw, ch), Image.LANCZOS)
        page.paste(im, (x0, head_h))
        d.rectangle([x0, head_h, x0 + cw - 1, head_h + ch - 1], outline=(78, 75, 70), width=2)
        DC.TXT(page, f"{k + 1:02d}  {s['id']}", x0, head_h + ch + 12, 16, MONT,
               (190, 184, 172), qc=qc, tag=f"A{k}:ID")
        DC.TXT(page, s["ko"], x0, head_h + ch + 40, 24, KR, CREAM, qc=qc, tag=f"A{k}:KO")
        wrap(s["use"], x0, head_h + ch + 78, cw - 6, 15, (156, 152, 144), f"A{k}:USE")
        DC.TXT(page, f"stage y{s['stage_y']} · horizon y{s['horizon_y']} · "
                     f"sub scrim {s['sub_scrim']} · opaque 255",
               x0, head_h + ch + 130, 14, MONT, (128, 126, 120), qc=qc, tag=f"A{k}:ST")
        DC.TXT(page, f"글자 {0 if s['qc']['text_free'] else 1} · 인물 "
                     f"{0 if s['qc']['people_free'] else 1} (위반 수)",
               x0, head_h + ch + 154, 14, KR, (126, 152, 128), weight="Medium",
               qc=qc, tag=f"A{k}:QC")
        wrap(s["qc"]["note"], x0, head_h + ch + 178, cw - 6, 14, (138, 150, 138), f"A{k}:N")

    # ---- B. units
    DC.TXT_tracked(page, "B · MODERN GAP ASSETS — 512 RGBA · BASE 0 · HALO 0.0000",
                   M, unit_y - 56, 18, CINZEL, (183, 158, 122), tracking=0.26,
                   qc=qc, tag="B0")
    card_w = (PAGE_W - 2 * M - 2 * 44) // 3
    for k, e in enumerate(ue):
        x0 = M + k * (card_w + 44)
        box = (x0, unit_y, x0 + card_w, unit_y + unit_h)
        DC.card(page, box, e, qc)
        wrap(e["use"], x0, unit_y + unit_h + 8, card_w - 40, 15, (156, 152, 144), f"B{k}:USE")

    # ---- C. composites (프레임 1080 + 캡션 열 300)
    DC.TXT_tracked(page, "C · CUT-IN COMPOSITE — 2 CUTS · 1:1 (1080×1920)",
                   M, cut_y - 48, 18, CINZEL, (183, 158, 122), tracking=0.26,
                   qc=qc, tag="C0")
    cut_qc = []
    for k, cut in enumerate(CUTS):
        x0 = M + k * (BW + 40 + 320)
        tx = x0 + BW + 30
        frame, rects = compose(cut)
        page.paste(frame, (x0, cut_y))
        d.rectangle([x0, cut_y, x0 + BW - 1, cut_y + BH - 1], outline=(84, 80, 74), width=2)
        for r, l in zip(rects[:len(cut["layers"])], cut["layers"]):
            cut_qc.append((f"{cut['tag']}:UNIT:{l[0]}", r))
        DC.TXT(page, f"CUT {cut['tag']}", tx, cut_y + 2, 18, CINZEL,
               (206, 197, 178), tracking=0.14, qc=qc, tag=f"CC{k}:T")
        DC.TXT(page, cut["overline"], tx, cut_y + 30, 14, MONT, (183, 158, 122),
               tracking=0.10, qc=qc, tag=f"CC{k}:OV")
        wrap(cut["ko"], tx, cut_y + 72, 290, 23, CREAM, f"CC{k}:KO", lead=32)
        wrap(cut["note"], tx, cut_y + 150, 290, 16, (152, 148, 140), f"CC{k}:N")
        DC.TXT(page, f"자막 {SAFE_Y}~1900 안전대 · 유닛 발끝 <{SAFE_Y}",
               tx, cut_y + BH - 40, 14, KR, (126, 152, 128), weight="Medium",
               qc=qc, tag=f"CC{k}:S")

    # ---- D. QC strip
    DC.TXT_tracked(page, "D · QC — ALPHA EDGE · BOTTOM BAND · MANIFEST",
                   M, qc_y - 40, 18, CINZEL, (183, 158, 122), tracking=0.26,
                   qc=qc, tag="D0")
    for k, e in enumerate(ue):
        x0 = M + k * (tile_w + 30)
        y0 = qc_y
        tile = Image.new("RGB", (tile_w, tile_w), (36, 37, 39))
        td = ImageDraw.Draw(tile)
        cs = 22
        for yy in range(0, tile_w, cs):
            for xx in range(0, tile_w, cs):
                if (xx // cs + yy // cs) % 2 == 0:
                    td.rectangle([xx, yy, xx + cs - 1, yy + cs - 1], fill=(58, 59, 62))
        sp = Image.open(SPR / f"{e['id']}.png").convert("RGBA")
        sc = min((tile_w - 24) / sp.width, (tile_w - 24) / sp.height)
        sp = sp.resize((round(sp.width * sc), round(sp.height * sc)), Image.LANCZOS)
        tile = tile.convert("RGBA")
        tile.alpha_composite(sp, ((tile_w - sp.width) // 2, (tile_w - sp.height) // 2))
        page.paste(tile.convert("RGB"), (x0, y0))
        d.rectangle([x0, y0, x0 + tile_w - 1, y0 + tile_w - 1], outline=(78, 75, 70), width=2)
        DC.TXT(page, e["id"], x0, y0 + tile_w + 8, 15, MONT, (190, 184, 172),
               qc=qc, tag=f"D{k}:ID")
        DC.TXT(page, f"halo {e['qc']['halo_ratio']:.4f} · corner {e['qc']['corner_alpha']:.1f} · "
                     f"edge_key {e['qc']['edge_key']:.4f}",
               x0, y0 + tile_w + 32, 14, MONT, (150, 196, 158), qc=qc, tag=f"D{k}:Q1")
        aa = np.asarray(Image.open(SPR / f"{e['id']}.png"))[..., 3]
        rr = np.where((aa > 10).any(1))[0]
        DC.TXT(page, f"{e['size'][0]}×{e['size'][1]} · figure_h {e['figure_h']} · base 0 · "
                     f"알파 y{int(rr.min())}~{int(rr.max())}",
               x0, y0 + tile_w + 54, 14, MONT, (134, 132, 126), qc=qc, tag=f"D{k}:Q2")

    bx = M + 3 * (tile_w + 30) + 40
    DC.TXT(page, "배경 하단 밴드(y1180~1920) — 자막 스크림 적용 후 대비",
           bx, qc_y - 2, 16, KR, (190, 184, 172), qc=qc, tag="D9:H")
    for k, e in enumerate(be):
        x0 = bx + k * (band_w + 24)
        im = DB._load(BANK / f"{e['id']}.png").crop((0, 1180, BW, BH)).resize(
            (band_w, band_h), Image.LANCZOS)
        page.paste(im, (x0, qc_y + 30))
        d.rectangle([x0, qc_y + 30, x0 + band_w - 1, qc_y + 30 + band_h - 1],
                    outline=(78, 75, 70), width=2)
        bst = DB.scrimmed_stats(DB._load(BANK / f"{e['id']}.png"), e.get("sub_scrim", 150))
        cr = DB.contrast_ratio(0.93, bst["mean"])
        DC.TXT(page, e["id"].replace("bg_", ""), x0, qc_y + 30 + band_h + 8, 14, MONT,
               (190, 184, 172), qc=qc, tag=f"D9:ID{k}")
        DC.TXT(page, f"band L {bst['mean']:.2f} · {cr:.1f}:1",
               x0, qc_y + 30 + band_h + 30, 14, MONT,
               (150, 196, 158) if cr >= 4.5 else (204, 130, 110), qc=qc, tag=f"D9:B{k}")

    # ---- overlap / bounds QC
    def inter(a, b):
        return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])

    hits, oob = [], []
    for i in range(len(qc)):
        a, ta = qc[i]
        if a[0] < 0 or a[2] > PAGE_W or a[1] < 0 or a[3] > page_h:
            oob.append(ta)
        for j in range(i + 1, len(qc)):
            b, tb = qc[j]
            if inter(a, b):
                hits.append((ta, tb))
    DOWN.mkdir(parents=True, exist_ok=True)
    page.convert("RGB").save(SHEET, optimize=True)
    return dict(sheet=list(page.size), text_overlaps=len(hits),
                text_overlap_pairs=hits[:10], out_of_bounds=len(oob), oob=oob[:10],
                cut_units=cut_qc)

# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen", action="store_true")
    ap.add_argument("--id", default="")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--sheet", action="store_true")
    a = ap.parse_args()

    if a.gen:
        gen_missing(a.id)
        return

    if a.sheet:
        rep = sheet()
        (OUT / "modern_war_pack_sheet_qc.json").write_text(
            json.dumps(rep, ensure_ascii=False, indent=1))
        print(json.dumps({k: v for k, v in rep.items()
                          if k not in ("cut_units", "text_overlap_pairs", "oob")},
                         ensure_ascii=False))
        if rep["text_overlaps"] or rep["out_of_bounds"]:
            raise SystemExit(2)
        return

    missing = [s[0] for s in UNIT_SPECS if not (RAW_U / f"{s[0]}.png").exists()]
    missing += [s["id"] for s in BACKDROP_SPECS if not (RAW_B / f"{s['id']}.png").exists()]
    if missing:
        raise SystemExit(f"raw missing: {missing} — run --gen")

    units, bad = [], []
    for spec in UNIT_SPECS:
        if a.id and spec[0] != a.id:
            continue
        _, e = build_unit(spec, a.check)
        units.append(e)
        if not e["qc"]["halo_ok"]:
            bad.append((e["id"], e["qc"]))
        print(f"  {e['id']:32s} {e['size'][0]:4d}x{e['size'][1]:<4d} "
              f"halo={e['qc']['halo_ratio']:.4f} corner={e['qc']['corner_alpha']:.1f} "
              f"edge_key={e['qc']['edge_key']:.4f} cover={e['qc']['cover']:.3f}")
    bgs = []
    for spec in BACKDROP_SPECS:
        if a.id and spec["id"] != a.id:
            continue
        img, e = build_backdrop(spec, a.check)
        bgs.append(e)
        print(f"  {e['id']:26s} {e['size'][0]}×{e['size'][1]} "
              f"sub_scrim={e['sub_scrim']:3d} L={luma(img).mean():.3f}")
    if bad:
        print("HALO FAILURES:", bad)
        if a.check:
            raise SystemExit(2)

    if a.check:
        man = json.loads(MANIFEST.read_text())
        ue = [e for e in man["assets"] if e["id"] in {s[0] for s in UNIT_SPECS}]
        bman = json.loads(BANK_MANIFEST.read_text())
        be = [e for e in bman["assets"] if e["id"] in {s["id"] for s in BACKDROP_SPECS}]
        rep = qc_record(ue, be)
        print(json.dumps(dict(units=len(rep["units"]), backdrops=len(rep["backdrops"]),
                              bank_units=man["count"], bank_backdrops=bman["count"],
                              pass_=rep["pass_"]), ensure_ascii=False))
        if not rep["pass_"]:
            raise SystemExit(2)
        return

    n_u = merge_units(units) if units else json.loads(MANIFEST.read_text())["count"]
    n_b, added_b = merge_backdrops(bgs) if bgs else (0, 0)
    print(f"\nmanifest: {n_u} units (merged {len(units)}) → {MANIFEST}")
    print(f"backdrops: {n_b} ({added_b} new) → {BANK_MANIFEST}")
    man = json.loads(MANIFEST.read_text())
    ue = [e for e in man["assets"] if e["id"] in {s[0] for s in UNIT_SPECS}]
    bman = json.loads(BANK_MANIFEST.read_text())
    be = [e for e in bman["assets"] if e["id"] in {s["id"] for s in BACKDROP_SPECS}]
    rep = qc_record(ue, be)
    print(f"QC: units {len(rep['units'])} · backdrops {len(rep['backdrops'])} · "
          f"pass {rep['pass_']} → {QC_PATH}")
    if not rep["pass_"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
