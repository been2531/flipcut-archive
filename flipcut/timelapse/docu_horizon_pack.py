#!/usr/bin/env python3
"""FlipCut · docu bank — HORIZON pack (수평 시점 선박 3종).

`bg_stormy_sea` 같은 **수평 시점 바다 배경**에 얹을 배가 없어서 만든 팩. 기존 뱅크의
배(갤리선·상선·캐러벨·항모·컨테이너선·VLCC·LNG선·2차대전 항모)는 전부 3/4 부감이라
지도 위에는 맞지만, 수평 바다 컷인에 얹으면 물 위에 떠 보인다.

이 팩의 3종은 규칙이 다르다 — **해수면 높이의 정측면(side elevation)**:
  * 선체 수선(waterline)이 캔버스 가로선과 나란하고, 그 선에서 **평평하게 잘린다**.
    수선 아래(물속·물보라·반사)는 그리지 않는다.
  * 그래서 `foot`(= 잉크 최하단)이 곧 **수면선**이다. 합성할 때 foot을 배경의
    물 표면 y에 맞추면 접지가 맞는다. `waterline` 필드에 같은 값을 적어 둔다.
  * `fit`은 스프라이트 **폭**이다(배는 가로로 길다) — `figure_h`(잉크 높이)가 작다.

  python3 docu_horizon_pack.py --gen            # raw 결손분 images 생성
  python3 docu_horizon_pack.py --id ship_x --gen --force
  python3 docu_horizon_pack.py                  # raw → 정규화 → manifest 병합 + QC
  python3 docu_horizon_pack.py --check          # QC만 (쓰기 없음)
  python3 docu_horizon_pack.py --sheet          # downloads/flipcut_horizon_ships_sheet.png

파일 격리: `assets_docu/manifest.json`은 **쓰기 직전에 다시 읽어** id로 병합한다.
다른 작업이 넣은 엔트리(스토리 인물·랜드마크·반도체 팩 등)는 그대로 남는다.
`docu_assets.py`·`docu_story_assets.py`·`docu_war.py`의 SPECS는 건드리지 않는다.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "assets_civ"))

from normalize import matte, clean_resize          # noqa: E402  (공용 매팅 코어)
import docu_backdrops as DB                        # noqa: E402  (cover·grade·scrim·place)
import docu_catalog as DC                          # noqa: E402  (TXT·폰트·ground)
from docu_war import defringe                      # noqa: E402  (경계 프린지 동일 규칙)

DOWN = Path("/workspace/downloads")
OUT = HERE / "out_docu"
SPR = HERE / "assets_docu"
RAW = SPR / "raw"
MANIFEST = SPR / "manifest.json"
SHEET = DOWN / "flipcut_horizon_ships_sheet.png"
QC_PATH = OUT / "horizon_pack_qc.json"

CANVAS, GROUND_Y, GROUND_X, FOOT_MARGIN = 512, 488, 256, 10
W, H = 1080, 1920
SAFE_Y = DB.SAFE_Y                       # 1580 — 2줄 자막 안전대

# ---------------------------------------------------------------- style block
HORIZON_STYLE = (
    "photorealistic documentary still, realistic vessel proportions, "
    "matte materials (weathered planking, painted steel, canvas, rope), "
    "muted desaturated natural palette, no glossy highlights, no gold ornament, "
    "soft overcast daylight from slightly above, crisp fine detail, "
    "strict side elevation: the camera is exactly level with the sea surface, looking "
    "straight at the ship's broadside, the ship's waterline perfectly horizontal and the "
    "hull cut off flat along one clean straight waterline, nothing drawn below that line, "
    "no sea, no water, no waves, no wake, no spray, no foam, no reflection, no horizon line, "
    "no coastline, no other ship, no aircraft, no people, no crew, "
    "isolated single subject centred with a small margin inside the frame, "
    "flat solid magenta #FF00FF background, no text, no letters, no numbers, "
    "no name on the hull, no hull number, no logos, no watermark, no border, "
    "no display base, no pedestal, no plinth, no stand, no pole, no flagpole, "
    "no flag, no scenery, no ground plane, no cast shadow"
)

# (id, era, category, fit, ko, use, prompt-body)
SHIP_SPECS = [
    ("ship_horizon_galley_docu", "ancient", "naval", 470,
     "고대 갤리선 — 수평 측면(해수면 시점)",
     "폭풍우 바다·항해 컷인. bg_stormy_sea 위 수면 y1180 접지",
     "an ancient Mediterranean war galley in broadside, a long low narrow wooden hull with "
     "a heavy bronze ram projecting forward at the bow and a tall curled sternpost at the "
     "other end, two banks of long oars swinging out along the near side with their blades "
     "ending exactly at the waterline, one mast carrying a square sail hanging in loose "
     "weathered folds from its yardarm, a row of round bronze-rimmed shields hung along the "
     "gunwale rail, an open deck with thwarts, a coiled rope and a clay water jar, dark "
     "weathered oak planking with visible caulking seams and iron nail heads, no figurehead, "
     "no pennant"),
    ("ship_horizon_tanker_docu", "modern", "naval_trade", 492,
     "현대 VLCC 원유 유조선 — 수평 측면",
     "해협·공급망 컷인. 수면선 접지, 선체는 폭이 길이의 6배",
     "a very large crude carrier (VLCC) supertanker in broadside, an extremely long low "
     "hull about six times longer than everything that rises above the water, deep red "
     "antifouling paint under a dark boot-top stripe and pale grey topsides streaked with "
     "rust running down from the deck edge, a wide flat main deck lined with long pipelines, "
     "catwalks and a central manifold of valve wheels, a few short vent masts, one compact "
     "white accommodation block with a single tall funnel and a small helideck at the stern, "
     "a simple bulbous bow meeting the waterline; no containers, no cranes, no deck cargo"),
    ("ship_horizon_warship_docu", "modern", "naval", 492,
     "현대 이지스 구축함 — 수평 측면",
     "해전·호위·항모전단 컷인. 수면선 접지",
     "a modern guided-missile destroyer in broadside, a long low haze-grey steel hull with "
     "a raked bow and a straight sheer line, a single enclosed five-inch gun turret forward, "
     "a blocky forward superstructure carrying a faceted mast with flat octagonal radar "
     "panels and a small navigation bridge, a deck array of closed vertical-launch hatches "
     "forward of the bridge, a low funnel block amidships with a closed canister launcher, "
     "a compact helicopter hangar and an empty flight deck aft, weathered grey paint with "
     "rust streaks along the waterline"),
]

SHIP_BY_ID = {s[0]: s for s in SHIP_SPECS}
ERA_ORDER = ["ancient", "medieval", "earlymodern", "worldwar", "modern", "future"]


def prompt_for(aid: str) -> str:
    return f"{HORIZON_STYLE} — {SHIP_BY_ID[aid][6]}."


# ---------------------------------------------------------------- generation
def gen(only_id: str = "", force: bool = False) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for spec in SHIP_SPECS:
        aid = spec[0]
        if only_id and aid != only_id:
            continue
        out = RAW / f"{aid}.png"
        if out.exists() and not (force or only_id):
            print(f"  skip {aid} (raw exists)")
            continue
        print(f"  gen  {aid} …", flush=True)
        r = subprocess.run(["images", prompt_for(aid), "--out", str(out)],
                           capture_output=True, text=True)
        ok = out.exists() and out.stat().st_size > 40000
        print(f"  {aid:30s} {'ok' if ok else 'FAIL'} {r.stdout.strip()[:130]}", flush=True)
        if not ok:
            print(r.stderr[:500])


# ---------------------------------------------------------------- build
def build(spec, qc_only: bool = False):
    aid, era, cat, fit, ko, use, body = spec
    raw = Image.open(RAW / f"{aid}.png")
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

    # 수선 자르기 — 선체의 넓은 질량이 끝나는 행이 수선이다. 그 아래(노끝·삐죽한 선미 등)는
    # 물속이므로 지운다: 규약대로 "수선에서 평평하게 잘린 배"로 만든다.
    cov0 = (np.asarray(canvas)[..., 3] > 40).sum(1).astype(np.float32)
    peak0 = cov0.max() if cov0.size else 0
    hull = np.where(cov0 >= max(3.0, peak0 * 0.35))[0]
    wl = int(hull.max()) if hull.size else GROUND_Y - 1
    arr0 = np.asarray(canvas).copy()
    arr0[wl + 1:, :, 3] = 0
    canvas = Image.fromarray(arr0, "RGBA")
    bb2 = canvas.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
    if bb2:
        ink = canvas.crop(bb2)
        canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
        x0 = int(round(GROUND_X - ink.width / 2))
        canvas.alpha_composite(ink, (x0, GROUND_Y - ink.height))
        w, h = ink.width, ink.height
    foot_y = GROUND_Y - 1 if bb2 else GROUND_Y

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
        view="side_elevation_sea_level",
        file=f"assets_docu/{aid}.png",
        canvas=[CANVAS, CANVAS], bbox=[x0, y0, x0 + w, y0 + h],
        size=[w, h], anchor=[GROUND_X, GROUND_Y], foot=[GROUND_X, foot_y],
        waterline=[GROUND_X, foot_y], waterline_y=foot_y,
        figure_h=h, base=0, style="docu",
        prompt=prompt_for(aid),
        raw=f"assets_docu/raw/{aid}.png",
        source="AI-generated with the `images` command (flat #FF00FF key, "
               "matted by assets_civ/normalize.matte)",
        license="AI-generated for this workspace — no third-party asset licence",
        qc=qc,
    )
    if not qc_only:
        canvas.save(SPR / f"{aid}.png", optimize=True)
    return canvas, entry


def merge(entries):
    """쓰기 직전 재읽기 → id 병합. 다른 파이프라인의 엔트리는 건드리지 않는다."""
    man = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    by_id = {e["id"]: e for e in (man.get("assets") or [])}
    before = len(by_id)
    for e in entries:
        by_id[e["id"]] = e
    assets = list(by_id.values())
    assets.sort(key=lambda e: (ERA_ORDER.index(e["era"]) if e.get("era") in ERA_ORDER else 99,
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
    return before, len(assets)


# ---------------------------------------------------------------- composite
CUT = dict(
    tag="01", bg="bg_stormy_sea", overline="THE SEA · STORM",
    ko="폭풍우 바다 위의 갤리선",
    aid="ship_horizon_galley_docu",
    cx=520, waterline_y=1180, width=740, sat=0.30, gain=0.55, shadow=1.0,
    sub=("노를 젓는 소리 말고는 아무것도 남지 않았다", "구름이 갈라지고, 물길이 열린다"),
)


def place_horizon_ship(frame, bg, aid, cx, waterline_y, width, sat, gain,
                       shadow=1.0, sink=7, band=34):
    """수평 시점 스프라이트를 수면선에 얹는다 — foot이 곧 수선.

    부감용 `place_water_ship`과 다르다: 배를 기울이거나 톤을 눌러 숨길 필요 없이
    수선을 배경의 물 표면에 맞추고, 앞쪽 물마루가 선체 하단을 살짝 덮게만 한다.
    """
    sp = Image.open(SPR / f"{aid}.png").convert("RGBA")
    a = np.asarray(sp).astype(np.float32)
    rgb, al = a[..., :3], a[..., 3:4]
    L = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    rgb = L[..., None] + (rgb - L[..., None]) * sat
    rgb = rgb * np.array((0.90, 0.98, 1.05), np.float32) * gain
    hh = rgb.shape[0]
    k = int(hh * 0.62)
    grad = np.ones((hh, 1, 1), np.float32)
    grad[k:, :, 0] = np.linspace(1.0, 0.78, hh - k)[:, None]
    sp = Image.fromarray(np.dstack([np.clip(rgb * grad, 0, 255), al]).astype(np.uint8), "RGBA")
    sp = sp.crop(sp.getbbox())
    sc = width / sp.width
    sp = sp.resize((int(round(width)), max(1, round(sp.height * sc))), Image.LANCZOS)
    px, py = int(round(cx - sp.width / 2)), int(round(waterline_y - sp.height))

    # 1) 수면 아래 접지 그림자 — 수선 바로 아래 얇게
    if shadow > 0:
        sh = Image.new("L", frame.size, 0)
        ImageDraw.Draw(sh).ellipse([px + sp.width * 0.04, waterline_y - 3,
                                    px + sp.width * 0.96, waterline_y + 13], fill=200)
        sh = sh.filter(ImageFilter.GaussianBlur(6))
        lay = Image.new("RGBA", frame.size, (6, 10, 12, 0))
        lay.putalpha(sh.point(lambda v: int(min(220, v * 0.55 * shadow))))
        frame.alpha_composite(lay)

    frame.alpha_composite(sp, (px, py))

    # 2) 앞쪽 물마루가 선체 하단을 덮게 — 배가 물에 먹힌 자리
    x0, x1 = max(0, px - 6), min(frame.width, px + sp.width + 6)
    y0, y1 = max(0, waterline_y - sink), min(frame.height, waterline_y - sink + band)
    sl = bg.crop((x0, y0, x1, y1))
    m = np.clip((np.arange(sl.height, dtype=np.float32) - band * 0.18) /
                (band * 0.82), 0, 1) ** 1.5
    mk = np.repeat((m * 236).astype(np.uint8)[:, None], sl.width, axis=1)
    frame.paste(sl, (x0, y0), Image.fromarray(mk, "L"))

    # 2b) 수선을 타는 가는 거품 줄 — 배가 물을 밀어낸 자리
    fl = Image.new("L", frame.size, 0)
    ImageDraw.Draw(fl).rounded_rectangle(
        [px + sp.width * 0.14, waterline_y - 4, px + sp.width * 0.88, waterline_y + 4],
        radius=4, fill=118)
    fl = fl.filter(ImageFilter.GaussianBlur(3.2))
    fll = Image.new("RGBA", frame.size, (216, 226, 228, 0))
    fll.putalpha(fl.point(lambda v: int(v * 0.30)))
    frame.alpha_composite(fll)

    # 3) 수선 위 물보라 — 선수·선미 두 점만, 낮게
    w = Image.new("RGBA", frame.size, (223, 230, 232, 0))
    d = ImageDraw.Draw(w)
    for i in range(5):
        d.ellipse([px + sp.width * 0.02 - i * 10, waterline_y - 12 + i * 2,
                   px + sp.width * 0.08 + i * 5, waterline_y - 2 + i * 2],
                  fill=max(0, 58 - i * 10))
        d.ellipse([px + sp.width * 0.90 + i * 6, waterline_y - 10 + i * 2,
                   px + sp.width * 0.99 + i * 14, waterline_y - 1 + i * 2],
                  fill=max(0, 44 - i * 8))
    w.putalpha(w.getchannel("A").filter(ImageFilter.GaussianBlur(4)))
    frame.alpha_composite(w)
    return (px, py, px + sp.width, waterline_y)


def compose(cut=CUT):
    spec = next(s for s in DB.SPECS if s["id"] == cut["bg"])
    man = json.loads((SPR / "backdrops_manifest.json").read_text())
    bg_entry = next(e for e in man["assets"] if e["id"] == cut["bg"])
    frame = DB._load(SPR / "backdrops" / f"{cut['bg']}.png").convert("RGBA")
    bg = frame.copy()
    box = place_horizon_ship(frame, bg, cut["aid"], cut["cx"], cut["waterline_y"],
                             cut["width"], cut["sat"], cut["gain"], cut["shadow"])
    DB.scrim(frame, strength=bg_entry.get("sub_scrim", 150))
    d = ImageDraw.Draw(frame)
    for x in range(36, W - 36, 26):
        d.line([(x, SAFE_Y), (x + 13, SAFE_Y)], fill=(232, 224, 206, 58), width=2)
    subs = DB.subtitles(frame, cut["sub"])
    return frame.convert("RGB"), box, subs


def old_side_frame(aid="unit_galley_docu", cx=520, h=300, sat=0.30, gain=0.55):
    """참고용 BEFORE — 기존 3/4 부감 배를 같은 수평 바다에 얹은 컷(폐기 방식).

    수평 시점 배경 위에서 부감 스프라이트가 어떻게 읽히는지 시트에 남기기 위한 것.
    새 스프라이트가 아니라 `assets_docu`의 기존 배이고, 납품 컷에는 쓰지 않는다.
    """
    man = json.loads((SPR / "backdrops_manifest.json").read_text())
    spec = next(s for s in DB.SPECS if s["id"] == "bg_stormy_sea")
    frame = DB._load(SPR / "backdrops" / "bg_stormy_sea.png").convert("RGBA")
    box = DB.place(frame, aid, cx, CUT["waterline_y"], h, sat, 0.9,
                   light=spec["light"], water=True, gain=gain)
    DB.scrim(frame, strength=150)
    return frame.convert("RGB"), box


# ---------------------------------------------------------------- QC
def luma(im):
    a = np.asarray(im).astype(np.float32) / 255.0
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def qc_record(entries, char_entry):
    rows, ok = [], True
    for e in entries:
        im = Image.open(SPR / f"{e['id']}.png").convert("RGBA")
        a = np.asarray(im)
        ar = np.where((a[..., 3] > 10).any(1))[0]
        bott = np.where(a[ar.max(), :, 3] > 40)[0]
        row = dict(id=e["id"], ko=e["ko"], size=list(im.size), mode=im.mode,
                   fit=e["fit"], figure_h=e["figure_h"], foot=e["foot"],
                   waterline=e["waterline_y"], base=e["base"], view=e["view"],
                   alpha_top=int(ar.min()), alpha_bottom=int(ar.max()),
                   waterline_row_ink_px=int(len(bott)),
                   waterline_row_span=[int(bott.min()), int(bott.max())] if len(bott) else [],
                   corner_px=float(a[0, 0, 3] / 255.0) + float(a[0, -1, 3] / 255.0),
                   **e["qc"])
        rows.append(row)
        ok &= bool(im.size == (CANVAS, CANVAS) and e["base"] == 0
                   and e["qc"]["halo_ratio"] == 0.0 and e["qc"]["corner_alpha"] == 0.0
                   and e["qc"]["edge_key"] < 0.02)
    crow = None
    if char_entry:
        im = Image.open(SPR / f"{char_entry['id']}.png").convert("RGBA")
        a = np.asarray(im)
        ar = np.where((a[..., 3] > 10).any(1))[0]
        crow = dict(id=char_entry["id"], ko=char_entry["ko"], size=list(im.size),
                    mode=im.mode, base=char_entry["base"], figure_h=char_entry["figure_h"],
                    foot=char_entry["foot"], alpha_top=int(ar.min()),
                    alpha_bottom=int(ar.max()),
                    corner_px=float(a[0, 0, 3] / 255.0) + float(a[0, -1, 3] / 255.0),
                    **char_entry["qc"])
        ok &= bool(im.size == (CANVAS, CANVAS) and char_entry["base"] == 0
                   and char_entry["qc"]["halo_ratio"] == 0.0
                   and char_entry["qc"]["corner_alpha"] == 0.0
                   and char_entry["qc"]["edge_key"] < 0.02)
    frame, box, subs = compose()
    cut = dict(tag=CUT["tag"], bg=CUT["bg"], size=list(frame.size),
               unit=dict(aid=CUT["aid"], box=[round(v) for v in box]),
               unit_bottom=round(box[3]), waterline_y=CUT["waterline_y"],
               scene_below_safe=bool(box[3] >= SAFE_Y),
               subtitle_boxes=[[round(v) for v in b] for b in subs],
               subtitle_inside_band=all(b[1] >= SAFE_Y and b[3] <= 1900
                                        and b[0] >= 40 and b[2] <= W - 40 for b in subs),
               unit_overlaps_subtitle=any(
                   not (box[2] <= b[0] or b[2] <= box[0] or box[3] <= b[1] or b[3] <= box[1])
                   for b in subs),
               bottom_band_scene_elements=0)
    ok &= (box[3] < SAFE_Y and cut["subtitle_inside_band"]
           and not cut["unit_overlaps_subtitle"])
    rep = dict(pack="flipcut_horizon_pack", canvas=[CANVAS, CANVAS],
               subtitle_safe=[SAFE_Y, H], ships=rows, char=crow, cut=cut,
               pass_=bool(ok))
    OUT.mkdir(parents=True, exist_ok=True)
    QC_PATH.write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    return rep


# ---------------------------------------------------------------- sheet
def checker(w, h, cs=24):
    im = Image.new("RGB", (w, h), (36, 37, 39))
    d = ImageDraw.Draw(im)
    for yy in range(0, h, cs):
        for xx in range(0, w, cs):
            if (xx // cs + yy // cs) % 2 == 0:
                d.rectangle([xx, yy, xx + cs - 1, yy + cs - 1], fill=(58, 59, 62))
    return im


def thumb(img, w, h, bg=(30, 31, 33)):
    """contain-fit into a w×h box, centred, with a hairline."""
    im = img.copy().convert("RGBA")
    sc = min((w - 12) / im.width, (h - 12) / im.height)
    im = im.resize((max(1, round(im.width * sc)), max(1, round(im.height * sc))),
                   Image.LANCZOS)
    box = Image.new("RGBA", (w, h), bg + (255,))
    box.alpha_composite(im, ((w - im.width) // 2, h - im.height - 10))
    return box.convert("RGB")


def raw_ink_bbox(path: Path):
    """원판(마젠타 키)에서 배가 그려진 영역 — 키색이 아닌 픽셀의 bbox."""
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.int16)
    key = (a[..., 0] > 190) & (a[..., 1] < 90) & (a[..., 2] > 190)
    ink = ~key
    rows = np.where(ink.any(1))[0]
    cols = np.where(ink.any(0))[0]
    if not len(rows) or not len(cols):
        return (0, 0) + Image.open(path).size
    return int(cols.min()), int(rows.min()), int(cols.max()) + 1, int(rows.max()) + 1


def raw_detail(path: Path, w: int, h: int, box=None, span=0.30):
    """원판 중앙부 확대 — 잉크가 가장 높은 열(선교·상부구조·돛대)을 중심으로 자른다.

    VLCC처럼 상부구조가 선미 끝에 몰린 배는 중심을 화면 중앙에 잡으면 빈 갑판만 나온다.
    그래서 열별 잉크 높이를 재서 가장 높은 곳을 기준으로 크롭한다.
    """
    im = Image.open(path).convert("RGB")
    x0, y0, x1, y1 = box or raw_ink_bbox(path)
    a = np.asarray(im).astype(np.int16)
    key = (a[..., 0] > 190) & (a[..., 1] < 90) & (a[..., 2] > 190)
    ink = ~key
    bw = x1 - x0
    col = ink[y0:y1, x0:x1]
    heights = (col.sum(0)).astype(np.float32)
    if heights.size:
        k = max(9, int(bw * 0.03)) | 1
        sm = np.convolve(heights, np.ones(k) / k, mode="same")
        peak = int(np.argmax(sm))
    else:
        peak = bw // 2
    bh = y1 - y0
    cw = int(min(max(bh * w / h, bw * 0.05), bw * 0.50))
    cx = int(x0 + peak - cw / 2)
    cx = max(x0, min(x1 - cw, cx))
    py = max(6, int(bh * 0.07))
    cy0, cy1 = max(0, y0 - py), min(im.height, y1 + py)
    crop = im.crop((cx, cy0, cx + cw, cy1))
    sc = min((w - 8) / crop.width, (h - 8) / crop.height)
    crop = crop.resize((max(1, round(crop.width * sc)), max(1, round(crop.height * sc))),
                       Image.LANCZOS)
    out = Image.new("RGB", (w, h), (30, 31, 33))
    out.paste(crop, ((w - crop.width) // 2, (h - crop.height) // 2))
    return out


def on_checker(aid, w, h, zoom=1.0):
    sp = Image.open(SPR / f"{aid}.png").convert("RGBA")
    sp = sp.crop(sp.getbbox())
    sc = min((w - 24) / sp.width, (h - 24) / sp.height) * zoom
    sp = sp.resize((max(1, round(sp.width * sc)), max(1, round(sp.height * sc))),
                   Image.LANCZOS)
    tile = checker(w, h).convert("RGBA")
    tile.alpha_composite(sp, ((w - sp.width) // 2, h - sp.height - 10))
    return tile.convert("RGB"), sp.size


def sheet(entries, char_entry):
    CREAM, MUTED, ACCENT, BG = DC.CREAM, DC.MUTED, DC.ACCENT, DC.BG
    KR, MONT, CINZEL = DC.KR, DC.MONT, DC.CINZEL

    M, GAP = 76, 44
    PAGE_W = 2 * M + 3 * W + 2 * GAP
    head_h = 404

    # ---- A: ships (3 columns × 1080)
    a_y = head_h
    tw, th = 512, 348
    a_h = 24 + th + 14 + 306
    # ---- B: replaced diplomat
    b_y = a_y + a_h + 54
    b_h = 24 + 430 + 178
    # ---- C: composite 1:1
    c_y = b_y + b_h + 70
    c_h = H + 118
    # ---- D: QC table
    d_y = c_y + c_h + 40
    rows = entries + ([char_entry] if char_entry else [])
    d_h = 40 + len(rows) * 34 + 120
    page_h = d_y + d_h + 40

    page = Image.new("RGBA", (PAGE_W, page_h), BG + (255,))
    d = ImageDraw.Draw(page)
    qc: list = []

    def wrap(text, x, y, width, size, fill, tag, lead=24, weight="Medium"):
        line, ly = "", y
        for wd in text.split(" "):
            t = (line + " " + wd).strip()
            if line and DC.measure(t, size, KR, 0, weight)[0] > width:
                DC.TXT(page, line, x, ly, size, KR, fill, weight=weight, qc=qc,
                       tag=f"{tag}:{ly}")
                line, ly = wd, ly + lead
            else:
                line = t
        if line:
            DC.TXT(page, line, x, ly, size, KR, fill, weight=weight, qc=qc,
                   tag=f"{tag}:{ly}")

    # ---- header
    DC.TXT_tracked(page, "FLIPCUT · DOCU · HORIZON SHIPS", M, 58, 20, CINZEL,
                   (183, 158, 122), tracking=0.32, qc=qc, tag="H1")
    DC.TXT(page, "수평 시점 선박 3종 + 외교관 2인 교체 — 접지·알파 QC", M, 100, 60, KR, CREAM,
           qc=qc, tag="H2")
    DC.TXT(page, "바다가 수평으로 놓인 컷인(bg_stormy_sea 등)에는 3/4 부감 배가 뜬 것처럼 보인다. "
                 "이 3종은 해수면 높이의 정측면이고, 수선(waterline)에서 평평하게 잘려 "
                 "foot = 수면선이다.",
           M, 190, 23, KR, (204, 196, 184), weight="Medium", qc=qc, tag="H3")
    DC.TXT(page, "512×512 RGBA · base 0 · halo 0.0000 · fit = 스프라이트 폭(배는 가로로 길다) · "
                 "교체 외교관은 3/4 반후면(얼굴 정면 노출 0)",
           M, 228, 20, KR, (166, 160, 148), weight="Medium", qc=qc, tag="H4")
    storm = next(s for s in DB.SPECS if s["id"] == "bg_stormy_sea")
    DC.TXT(page, f"합성 예시는 bg_stormy_sea(stage y{storm['stage_y']}) 위 1:1 1080×1920 · "
                 f"갤리선 수선 y{CUT['waterline_y']} · 하단 y≥{SAFE_Y} 비움",
           M, 264, 18, KR, (150, 176, 158), weight="Medium", qc=qc, tag="H5")
    d.line([(M, head_h - 58), (PAGE_W - M, head_h - 58)], fill=(70, 68, 64), width=2)

    # ---- A
    DC.TXT_tracked(page, "A · HORIZON SHIPS — SIDE ELEVATION AT SEA LEVEL · HULL CUT AT THE WATERLINE",
                   M, head_h - 40, 18, CINZEL, (183, 158, 122), tracking=0.24,
                   qc=qc, tag="A0")
    for k, e in enumerate(entries):
        x0 = M + k * (W + GAP)
        raw = Image.open(RAW / f"{e['id']}.png").convert("RGB")
        rb = raw_ink_bbox(RAW / f"{e['id']}.png")
        page.paste(thumb(raw.crop(rb), tw, th), (x0, a_y + 24))
        d.rectangle([x0, a_y + 24, x0 + tw - 1, a_y + 24 + th - 1], outline=(78, 75, 70), width=2)
        DC.TXT(page, "RAW PLATE", x0 + 2, a_y - 2, 14, MONT, (140, 136, 128),
               qc=qc, tag=f"A{k}:RAW")
        spr, sps = on_checker(e["id"], tw, th)
        page.paste(spr, (x0 + tw + 20, a_y + 24))
        d.rectangle([x0 + tw + 20, a_y + 24, x0 + 2 * tw + 19, a_y + 24 + th - 1],
                    outline=(78, 75, 70), width=2)
        DC.TXT(page, "MATTED · ALPHA", x0 + tw + 22, a_y - 2, 14, MONT, (140, 136, 128),
               qc=qc, tag=f"A{k}:ALP")

        ty = a_y + 24 + th + 14
        DC.TXT(page, e["id"], x0 + 2, ty, 16, MONT, (190, 184, 172), qc=qc, tag=f"A{k}:ID")
        DC.TXT(page, e["ko"], x0 + 2, ty + 24, 27, KR, CREAM, qc=qc, tag=f"A{k}:KO")
        wrap(e["use"], x0 + 2, ty + 66, 500, 16, (158, 154, 146), f"A{k}:USE")
        q = e["qc"]
        DC.TXT(page, f"{e['size'][0]}×{e['size'][1]}px · figure_h {e['figure_h']} · "
                     f"foot {e['foot'][1]} = waterline · alpha y{int(e['bbox'][1])}~{e['foot'][1]}",
               x0 + 2, ty + 120, 15, MONT, (134, 132, 126), qc=qc, tag=f"A{k}:M1")
        DC.TXT(page, f"halo {q['halo_ratio']:.4f} · corner {q['corner_alpha']:.1f} · "
                     f"edge_key {q['edge_key']:.4f} · cover {q['cover']:.3f} · base {e['base']}",
               x0 + 2, ty + 144, 15, MONT,
               (150, 196, 158) if q["halo_ok"] else (204, 130, 110), qc=qc, tag=f"A{k}:M2")
        al = np.asarray(Image.open(SPR / f"{e['id']}.png"))[..., 3]
        wl_row = np.where(al[e["foot"][1], :] > 40)[0]
        span = f"x{int(wl_row.min())}~{int(wl_row.max())}({len(wl_row)}px)" if len(wl_row) else "0"
        DC.TXT(page, f"수선 행(y{e['foot'][1]}) 잉크 {span} — 수선이 평평하게 잘렸는지 확인",
               x0 + 2, ty + 168, 15, KR, (150, 176, 158), weight="Medium", qc=qc, tag=f"A{k}:M3")

        det_w, det_h = 500, 290
        det = raw_detail(RAW / f"{e['id']}.png", det_w, det_h, box=rb)
        page.paste(det, (x0 + 560, ty + 16))
        d.rectangle([x0 + 560, ty + 16, x0 + 560 + det_w - 1, ty + 16 + det_h - 1],
                    outline=(78, 75, 70), width=2)
        DC.TXT(page, "RAW DETAIL — 원판 중앙부 확대", x0 + 560, ty - 4, 14, KR,
               (140, 136, 128), weight="Medium", qc=qc, tag=f"A{k}:DET")

    # ---- B: replaced diplomat
    DC.TXT_tracked(page, "B · CHAR_LEADER_MODERN_DOCU — REPLACED · 3/4 BACK-SIDE · NO FRONTAL FACE",
                   M, b_y - 40, 18, CINZEL, (183, 158, 122), tracking=0.22,
                   qc=qc, tag="B0")
    if char_entry:
        e = char_entry
        raw = Image.open(RAW / f"{e['id']}.png").convert("RGB")
        page.paste(thumb(raw, 344, 430), (M, b_y + 24))
        d.rectangle([M, b_y + 24, M + 343, b_y + 24 + 429], outline=(78, 75, 70), width=2)
        DC.TXT(page, "RAW PLATE", M + 2, b_y - 2, 14, MONT, (140, 136, 128), qc=qc, tag="B1")
        spr, sps = on_checker(e["id"], 430, 430)
        page.paste(spr, (M + 344 + 24, b_y + 24))
        d.rectangle([M + 344 + 24, b_y + 24, M + 344 + 24 + 429, b_y + 24 + 429],
                    outline=(78, 75, 70), width=2)
        DC.TXT(page, "MATTED · ALPHA", M + 344 + 26, b_y - 2, 14, MONT, (140, 136, 128),
               qc=qc, tag="B2")
        tx = M + 344 + 24 + 430 + 40
        DC.TXT(page, e["id"], tx, b_y + 26, 16, MONT, (190, 184, 172), qc=qc, tag="B3")
        DC.TXT(page, e["ko"], tx, b_y + 52, 30, KR, CREAM, qc=qc, tag="B4")
        wrap("정면 얼굴을 카메라로 돌리지 않은 3/4 반후면 회의 구도 — 실존 정치인과의 유사성 "
             "리스크를 없앤 교체본. 두 사람 모두 등을 카메라 쪽으로 반쯤 돌리고 회의 테이블을 "
             "향해 서 있다.", tx, b_y + 96, W - 60, 18, (206, 198, 186), "B5", lead=27)
        wrap("역할·크기·접지는 그대로다(512 RGBA · base 0 · halo 0.0000). 캐릭터의 방향만 바뀌어 "
             "현대 회담·브리핑 컷에서 뒤에서 잡는 카메라로 쓰인다.", tx, b_y + 178, W - 60, 17,
             (158, 154, 146), "B6", lead=25)
        q = e["qc"]
        DC.TXT(page, f"{e['size'][0]}×{e['size'][1]}px · figure_h {e['figure_h']} · "
                     f"foot {e['foot'][1]} · alpha y{int(e['bbox'][1])}~{e['foot'][1]}",
               tx, b_y + 268, 15, MONT, (134, 132, 126), qc=qc, tag="B7")
        DC.TXT(page, f"halo {q['halo_ratio']:.4f} · corner {q['corner_alpha']:.1f} · "
                     f"edge_key {q['edge_key']:.4f} · cover {q['cover']:.3f} · base {e['base']}",
               tx, b_y + 292, 15, MONT,
               (150, 196, 158) if q["halo_ok"] else (204, 130, 110), qc=qc, tag="B8")
        DC.TXT(page, "이전 정면 원판은 raw/_superseded/에 보존(뱅크·시트에서 미사용)",
               tx, b_y + 320, 15, KR, (176, 148, 120), weight="Medium", qc=qc, tag="B9")

    # ---- C: 1:1 composite
    DC.TXT_tracked(page, "C · CUT-IN COMPOSITE — 1:1 (1080×1920) ON bg_stormy_sea",
                   M, c_y - 46, 18, CINZEL, (183, 158, 122), tracking=0.24,
                   qc=qc, tag="C0")
    frame, box, subs = compose()
    page.paste(frame, (M, c_y))
    d.rectangle([M, c_y, M + W - 1, c_y + H - 1], outline=(84, 80, 74), width=2)
    tx = M + W + 44
    DC.TXT(page, f"CUT {CUT['tag']}", tx, c_y + 2, 18, CINZEL, (206, 197, 178),
           tracking=0.14, qc=qc, tag="C1")
    DC.TXT(page, CUT["overline"], tx, c_y + 30, 14, MONT, (183, 158, 122), tracking=0.10,
           qc=qc, tag="C2")
    DC.TXT(page, CUT["ko"], tx, c_y + 72, 28, KR, CREAM, qc=qc, tag="C3")
    wrap(f"{CUT['aid']} — 수선 y{CUT['waterline_y']}에 foot을 맞추고, 앞쪽 물마루가 선체 하단을 "
         f"7px 덮게 했다. 채도 {CUT['sat']:.2f} · 톤 {CUT['gain']:.2f}로 폭풍 수면에 먹임.",
         tx, c_y + 118, W + 120, 17, (160, 156, 148), "C4", lead=26)
    wrap(f"유닛 박스 x{box[0]}~{box[2]}, y{box[1]}~{box[3]} — 하단 y≥{SAFE_Y} 비움. "
         f"자막 2줄은 y{SAFE_Y}~1900 안전대 안에만.",
         tx, c_y + 200, W + 120, 17, (160, 156, 148), "C5", lead=26)

    # waterline detail 1.5x
    wx0, wy0, wx1, wy1 = 140, CUT["waterline_y"] - 130, 1000, CUT["waterline_y"] + 150
    det = frame.crop((wx0, wy0, wx1, wy1))
    det = det.resize((int(det.width * 1.55), int(det.height * 1.55)), Image.LANCZOS)
    page.paste(det, (tx, c_y + 300))
    d.rectangle([tx, c_y + 300, tx + det.width - 1, c_y + 300 + det.height - 1],
                outline=(78, 75, 70), width=2)
    DC.TXT(page, f"수면선 접지 확대 ×1.55 — crop x{wx0}~{wx1}, y{wy0}~{wy1}",
           tx, c_y + 300 + det.height + 10, 15, KR, (150, 196, 158), weight="Medium",
           qc=qc, tag="C6")

    # bottom band crop
    by0 = SAFE_Y
    band = frame.crop((0, by0, W, H))
    band = band.resize((int(band.width * 0.92), int(band.height * 0.92)), Image.LANCZOS)
    page.paste(band, (tx, c_y + 300 + det.height + 44))
    d.rectangle([tx, c_y + 300 + det.height + 44,
                 tx + band.width - 1, c_y + 300 + det.height + 44 + band.height - 1],
                outline=(78, 75, 70), width=2)
    DC.TXT(page, f"하단 밴드 crop y{by0}~{H} — 장면 요소 0 · 자막만",
           tx, c_y + 300 + det.height + 44 + band.height + 10, 15, KR,
           (150, 196, 158), weight="Medium", qc=qc, tag="C7")

    # ---- C-before: 기존 3/4 부감 배를 같은 배경에 얹은 참고 컷
    old, obox = old_side_frame()
    ox = tx + 1400
    osc = 0.46
    oi = old.resize((int(W * osc), int(H * osc)), Image.LANCZOS)
    page.paste(oi, (ox, c_y + 326))
    d.rectangle([ox, c_y + 326, ox + oi.width - 1, c_y + 326 + oi.height - 1],
                outline=(120, 96, 78), width=2)
    DC.TXT(page, "BEFORE — 이전 3/4 부감(unit_galley_docu) · 참고 컷(폐기)", ox, c_y + 300,
           15, KR, (204, 150, 120), weight="Medium", qc=qc, tag="C8")
    wrap("같은 배경·같은 수면 y1180에 기존 부감 갤리선을 얹으면, 시점이 위에서 내려다보는 "
         "부감이라 배가 물 위에 떠 보이고 노·돛이 물과 따로 논다. 이 자리를 대신하려고 "
         "수평 시점 3종을 만들었다.",
         ox, c_y + 326 + oi.height + 12, oi.width + 60, 15, (152, 148, 140), "C9", lead=23)

    # ---- D: QC table
    DC.TXT_tracked(page, "D · QC — ALPHA EDGE · WATERLINE · MANIFEST MERGE",
                   M, d_y - 34, 18, CINZEL, (183, 158, 122), tracking=0.24,
                   qc=qc, tag="D0")
    yy = d_y + 6
    for e in rows:
        q = e["qc"]
        DC.TXT(page, f"{e['id']:32s}  {e['size'][0]:4d}×{e['size'][1]:<4d} "
                     f"figure_h {e['figure_h']:4d}  foot {e['foot'][1]:3d}  "
                     f"halo {q['halo_ratio']:.4f}  corner {q['corner_alpha']:.1f}  "
                     f"edge_key {q['edge_key']:.4f}  base {e['base']}  "
                     f"{'PASS' if q['halo_ok'] else 'FAIL'}",
               M, yy, 16, MONT, (176, 196, 178) if q["halo_ok"] else (204, 130, 110),
               qc=qc, tag=f"D:{e['id']}")
        yy += 34
    yline = yy + 12
    DC.TXT(page, f"합성: 유닛 y{box[1]:.0f}~{box[3]:.0f} < 안전대 {SAFE_Y} · "
                 f"자막 y{subs[0][1]:.0f}~{subs[-1][3]:.0f} (안전대 안) · 유닛–자막 겹침 0 · "
                 f"y≥{SAFE_Y}에 유닛·장면 요소 0(배경 파도만)",
           M, yline, 16, KR, (150, 196, 158), weight="Medium", qc=qc, tag="DD1")
    DC.TXT(page, "뱅크 병합은 쓰기 직전 manifest 재읽기 + id 병합 — 다른 작업이 넣은 엔트리는 보존. "
                 "MP4 렌더·GitHub 푸시 없음.",
           M, yline + 30, 16, KR, (140, 138, 132), weight="Medium", qc=qc, tag="DD2")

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
                text_overlap_pairs=hits[:8], out_of_bounds=len(oob), oob=oob[:8],
                cut_boxes=dict(unit=[round(v) for v in box],
                               subs=[[round(v) for v in b] for b in subs]))


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen", action="store_true")
    ap.add_argument("--id", default="")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--sheet", action="store_true")
    a = ap.parse_args()

    if a.gen:
        gen(a.id, a.force)
        return

    if a.sheet:
        man = json.loads(MANIFEST.read_text())
        entries = [next(e for e in man["assets"] if e["id"] == s[0]) for s in SHIP_SPECS]
        char_entry = next((e for e in man["assets"] if e["id"] == "char_leader_modern_docu"), None)
        rep = sheet(entries, char_entry)
        (OUT / "horizon_pack_sheet_qc.json").write_text(
            json.dumps(rep, ensure_ascii=False, indent=1))
        print(json.dumps({k: v for k, v in rep.items()
                          if k not in ("text_overlap_pairs", "oob")}, ensure_ascii=False))
        if rep["text_overlaps"] or rep["out_of_bounds"]:
            print("overlaps:", rep["text_overlap_pairs"])
            raise SystemExit(2)
        return

    missing = [s[0] for s in SHIP_SPECS if not (RAW / f"{s[0]}.png").exists()]
    if missing:
        raise SystemExit(f"raw missing: {missing} — run --gen")

    entries, bad = [], []
    for spec in SHIP_SPECS:
        if a.id and spec[0] != a.id:
            continue
        _, e = build(spec, a.check)
        entries.append(e)
        if not e["qc"]["halo_ok"]:
            bad.append((e["id"], e["qc"]))
        print(f"  {e['id']:28s} {e['size'][0]:4d}x{e['size'][1]:<4d} "
              f"foot/waterline {e['waterline_y']:3d} halo={e['qc']['halo_ratio']:.4f} "
              f"corner={e['qc']['corner_alpha']:.1f} edge_key={e['qc']['edge_key']:.4f} "
              f"cover={e['qc']['cover']:.3f}")

    man = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {"assets": []}
    char_entry = next((e for e in man["assets"] if e["id"] == "char_leader_modern_docu"), None)

    if a.check:
        ue = [e for e in man["assets"] if e["id"] in SHIP_BY_ID]
        rep = qc_record(ue, char_entry)
        print(json.dumps(dict(ships=len(rep["ships"]), pass_=rep["pass_"]),
                         ensure_ascii=False))
        if not rep["pass_"]:
            raise SystemExit(2)
        return

    if bad:
        print("HALO FAILURES:", bad)
        raise SystemExit(2)
    before, after = merge(entries)
    print(f"\nmanifest: {before} → {after} assets (merged {len(entries)}) → {MANIFEST}")
    man = json.loads(MANIFEST.read_text())
    ue = [e for e in man["assets"] if e["id"] in SHIP_BY_ID]
    char_entry = next((e for e in man["assets"] if e["id"] == "char_leader_modern_docu"), None)
    rep = qc_record(ue, char_entry)
    print(f"QC: ships {len(rep['ships'])} · pass {rep['pass_']} → {QC_PATH}")
    if not rep["pass_"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
