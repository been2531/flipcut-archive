#!/usr/bin/env python3
"""FlipCut · documentary asset bank — STORY set (인물 6 + 시대별 도시·랜드마크 8).

스토리 중심 쇼츠("성경 읽듯이" · 과거/현대 지정학)용 대사·선택·협상 컷을 채우는 14종.
`docu_assets.py`(45종)·`docu_war.py`(15종) 와 같은 관례를 그대로 쓰는 자립 모듈이다.

  * 매팅 코어는 공용(`assets_civ/normalize.matte` + `clean_resize`) — 같은 색번짐,
    같은 512 캔버스, `base=0`(발판·기둥·깃대 0), foot-anchored, halo 예산 0.0.
  * spec 목록은 여기 `STORY_SPECS` 에만 있다 (다른 모듈의 SPECS 를 건드리지 않는다).
  * `manifest.json` 은 **쓰기 직전에 다시 읽어** id 로 병합한다 — 동시에 도는 다른
    작업(bible_story_hezekiah 등)이 그 사이 넣은 항목을 보존한다.

  python3 docu_story_assets.py --gen          # raw 결손분만 `images` 로 생성
  python3 docu_story_assets.py                # raw/*.png → assets_docu/*.png + 병합 manifest
  python3 docu_story_assets.py --id char_x    # 한 종
  python3 docu_story_assets.py --check        # QC 만, 쓰기 없음

Eras: ancient · medieval · modern
Categories: figure(인물 6) · landmark(랜드마크 8)
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "assets_civ"))

from normalize import matte, clean_resize  # noqa: E402

RAW = HERE / "assets_docu" / "raw"
OUT = HERE / "assets_docu"
MANIFEST = OUT / "manifest.json"
CANVAS, GROUND_Y, GROUND_X, FOOT_MARGIN = 512, 488, 256, 10

# ---------------------------------------------------------------- style block
STYLE = (
    "photorealistic documentary still, realistic human and machine proportions, "
    "matte materials (iron, cloth, leather, wood, weathered paint, stone), "
    "muted desaturated natural palette, no glossy highlights, no gold ornament, "
    "soft even daylight from slightly above, crisp fine detail, "
    "isolated single subject with a small margin inside the frame, "
    "flat solid magenta #FF00FF background, no text, no letters, no watermark, "
    "no border, no display base, no pedestal, no plinth, no circular ring, "
    "no stand, no pole, no flagpole, no scenery, no ground plane, no cast shadow"
)
GOLD_OK = {"char_king_ancient_docu"}
GOLD_ALT = "the only gold is a plain unadorned hammered band, no decorative gold trim, "

# (id, era, category, fit, ko, prompt-body, use, group)
#   use   — 이 자산을 쓰는 장면 (시트 캡션·기획 참조용)
#   group — 카탈로그 묶음: story-cast(인물) / story-landmark(도시·랜드마크)
STORY_SPECS = [
    # ================================================== 인물 6종 (대사·협상 주역)
    ("char_king_ancient_docu", "ancient", "figure", 452, "고대 왕 — 유다·근동", 
     "a single ancient Judahite king of the late eighth century BC standing full-length, "
     "facing slightly left of the viewer, a long ankle-length robe of deep indigo-dyed wool "
     "with a narrow woven hem band, a plain unadorned hammered gold band crown over a "
     "wrapped linen headcloth, a short curled black beard, a rolled parchment scroll held "
     "at his right side, the left hand open at his side as if speaking to a visitor, soft "
     "leather sandals, calm dignified posture, both feet flat on the ground; "
     "no throne, no sceptre, no crown jewels, no halo",
     "대사·선언·재판 컷의 발화자", "story-cast"),
    ("char_prophet_priest_docu", "ancient", "figure", 452, "선지자·제사장", 
     "a single ancient Israelite prophet-priest standing full-length facing the viewer, "
     "a plain undyed coarse linen tunic with a simple linen shoulder wrap, a long "
     "weathered wooden staff in his right hand, a rolled parchment scroll tucked under his "
     "left arm, a long grey-streaked beard, a strip of cloth binding his hair, gaunt "
     "sun-weathered face, bare feet flat on the ground, quiet authority; "
     "no mitre, no jewelled breastplate, no halo, no halo ring",
     "경고·예언·제단 장면의 발화자", "story-cast"),
    ("char_envoy_general_docu", "ancient", "figure", 452, "사신·지휘관 2인", 
     "two ancient Near Eastern men standing face to face about a metre apart in a tense "
     "negotiation: on the left an envoy in a plain traveller's cloak and wrapped "
     "headcloth holding out a small clay tablet sealed with a cord, on the right a "
     "commander in bronze scale armour, a crested bronze helmet and a short red cloak, "
     "arms folded, no weapon drawn, a scabbarded sword hanging at his belt, both men with "
     "trimmed dark beards, both pairs of feet flat on the ground; the men do not touch, "
     "no handshake, no fighting",
     "전령·선전포고·협상 대치 2인 컷", "story-cast"),
    ("char_scholar_scribe_docu", "ancient", "figure", 452, "서기관·역사가", 
     "a single ancient scribe standing full-length facing the viewer, a plain white linen "
     "kilt and a shoulder wrap, an unrolled papyrus scroll held open in both hands at "
     "chest height, a cut reed pen tucked behind one ear, a flat leather scribe's case and "
     "a small clay inkwell hanging from a cord at his belt, close-cropped black beard, "
     "alert attentive face, leather sandals, feet flat on the ground; "
     "the scroll surface is blank, no writing, no letters",
     "기록·연대기·해설 컷의 1인", "story-cast"),
    ("char_leader_modern_docu", "modern", "figure", 452, "현대 외교관 2인 — 3/4 반후면", 
     "two modern diplomats standing side by side about a metre apart, both turned away from "
     "the camera at a three-quarter rear angle: the camera sits behind their shoulders and "
     "slightly to the left, so we see the backs of both heads, both shoulders and the back "
     "of each suit, with at most a sliver of one cheek and ear in profile at the edge of "
     "each head; neither face is turned toward the viewer and neither head looks back over "
     "a shoulder; on the left a man of medium height in a dark navy suit with short grey "
     "hair, holding a slim leather document folder down at his side; on the right a woman "
     "in a charcoal suit with shoulder-length dark hair, both hands loosely clasped behind "
     "her back; plain shirts and ties with no lapel pins, no flags, no national insignia, "
     "no hats, no badges; dark leather shoes flat on the ground; generic anonymous "
     "officials, not a portrait of any real person, no resemblance to any known head of "
     "state, no front-facing face",
     "정상회담·외교 협상 2인 컷 — 3/4 반후면, 정면 얼굴 0 (실존 인물 비유사)", "story-cast"),
    ("char_engineer_analyst_docu", "modern", "figure", 452, "기술자·분석가 2인", 
     "two modern technical staff standing side by side facing the viewer: on the left an "
     "engineer in a white cleanroom coverall with the hood up and clear safety glasses "
     "holding a rugged tablet at chest height, on the right an analyst in a navy work "
     "shirt and a white hard hat holding a clipboard, plain lanyards with no logos, boots "
     "flat on the ground; no machinery, no cables, no scenery",
     "기술·공급망·시설 브리핑 2인 컷", "story-cast"),
    # ================================================== 랜드마크 8종 (시대·장소 정체성)
    ("landmark_babylon_gate_docu", "ancient", "landmark", 460, "바빌론 이슈타르 성문", 
     "the Ishtar Gate of Babylon seen from a three-quarter front angle: a massive "
     "gatehouse of deep lapis-blue glazed brick with a tall barrel-vaulted arch flanked by "
     "towers with crenellated tops, the facade covered in horizontal bands of glazed "
     "relief showing alternating aurochs and mušhuššu dragons in cream and ochre, "
     "warm sun on the brick, no people, no flag; the gate stands on its own, the stone "
     "foundation course of the gate is the lowest line, no paving, no road, no path, no "
     "ground plane",
     "메소포타미아·바빌론 편의 도시 정체성", "story-landmark"),
    ("landmark_nineveh_citadel_docu", "ancient", "landmark", 460, "니네베 성채·성문", 
     "the citadel of Nineveh seen from a three-quarter elevated angle: a massive Assyrian "
     "fortress wall of rubble stone and mud brick with a battered lower revetment, square "
     "crenellated merlons along the top, a projecting gate tower with a deep dark arched "
     "gateway and two colossal stone slabs flanking it, flat-roofed mud-brick houses and a "
     "stepped temple platform showing above the wall, sun-bleached ochre and grey masonry, "
     "no people, no flag, no siege equipment; the revetment meets the ground directly",
     "아시리아·니네베 편의 도시 정체성", "story-landmark"),
    ("landmark_roman_forum_docu", "ancient", "landmark", 460, "로마 원형경기장·포룸", 
     "a Roman monumental centre seen from a three-quarter elevated angle: an elliptical "
     "stone amphitheatre with three tiers of arched arcades and an attic storey, its "
     "travertine facade weathered and partly stripped, joined by a paved forum square "
     "lined with a colonnaded portico of Corinthian columns and a low basilica wall, "
     "broken column drums and paving slabs in the foreground, warm pale stone, no people, "
     "no flag; the arcade's ground-floor piers and the paving meet the ground directly",
     "신약·로마 시대 편의 도시 정체성", "story-landmark"),
    ("landmark_ancient_port_docu", "ancient", "landmark", 460, "지중해 고대 항구", 
     "an ancient Mediterranean harbour seen from a three-quarter elevated angle: a broad "
     "stone quay of fitted ashlar blocks with iron mooring rings and stone bollards along "
     "its edge, a tall square stepped stone lighthouse tower at the end of the breakwater, "
     "stacked clay amphorae and wooden crates under a timber awning, a wooden treadwheel "
     "crane, coiled rope and a stone water stair leading down to the quay edge, weathered "
     "limestone, no people, no flag, no water, no wake; the quay wall's foundation is the "
     "lowest line",
     "바울 항해·해상 무역 편의 항구", "story-landmark"),
    ("landmark_wilderness_camp_docu", "ancient", "landmark", 460, "광야 천막 진영", 
     "a wilderness encampment seen from a three-quarter elevated angle: a loose ring of "
     "low dark goat-hair tents of different sizes with wooden poles, guy ropes and pegs, a "
     "central circle of hearth stones with blackened clay cooking pots and a quern, a low "
     "dry-stone windbreak, bundles of firewood and waterskins on the ground, dusty ochre "
     "earth tones and weathered canvas, no people, no flag, no animals; tent skirts, ropes "
     "and pegs rest directly on the ground",
     "출애굽·광야 여정 편의 진영", "story-landmark"),
    ("landmark_medieval_keep_docu", "medieval", "landmark", 460, "중세 석조 성채·망루", 
     "a medieval stone castle seen from a three-quarter elevated angle: a tall square keep "
     "of coursed grey limestone with a projecting corner turret, crenellated parapets, a "
     "curtain wall with round flanking towers, a gatehouse with a raised iron portcullis "
     "and a lowered drawbridge over a dry ditch, narrow arrow slits, weathered stone with "
     "lichen and patched mortar, no people, no flag, no banners; the wall footings and the "
     "ditch slope meet the ground directly",
     "중세 전쟁·십자군 편의 성채", "story-landmark"),
    ("landmark_modern_capitol_docu", "modern", "landmark", 460, "현대 국회의사당·정부 청사", 
     "a modern national capitol complex seen from a three-quarter elevated angle: a broad "
     "assembly hall with a shallow dome and a colonnade of tall square piers in pale stone "
     "and bronze-tinted glass, a lower administration wing with a long horizontal window "
     "band, a wide graded stone plaza with shallow steps and two empty stone plinths, "
     "clean civic masonry with no ornament, cool overcast daylight, no people, no flag, "
     "no flagpole, no text; the building's plinth and the plaza steps meet the ground "
     "directly",
     "현대 지정학·정상회담 편의 수도", "story-landmark"),
    ("landmark_industrial_hub_docu", "modern", "landmark", 460, "현대 항만 크레인·물류 허브", 
     "a modern container terminal seen from a three-quarter elevated angle: three tall "
     "ship-to-shore gantry cranes on rails with their booms raised, long rows of stacked "
     "shipping containers in faded blue, red, green and grey, a paved quay of concrete "
     "slabs with lane markings, a steel warehouse and a row of refrigerated container "
     "plugs, tyre marks and rust streaks, no ships, no water, no people, no logos, no "
     "text; the crane rails and quay surface are the lowest line",
     "해협·공급망·물류 편의 항만", "story-landmark"),
]

STORY_BY_ID = {s[0]: s for s in STORY_SPECS}
ERA_ORDER = ["ancient", "medieval", "earlymodern", "worldwar", "modern", "future"]


def prompt_for(aid: str) -> str:
    spec = STORY_BY_ID[aid]
    style = STYLE.replace("no gold ornament, ", GOLD_ALT) if aid in GOLD_OK else STYLE
    return f"{style} — {spec[5]}."


# ------------------------------------------------------------------ matte core
def defringe(im: Image.Image, max_d: float = 8.0) -> Image.Image:
    """Kill violet fringe left on soft edges (hair, thin cords) — same as the bank core."""
    arr = np.asarray(im).astype(np.float32)
    rgb, al = arr[..., :3], arr[..., 3] / 255.0
    key = np.clip((np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1]) / 255.0, 0, 3)
    core = (al > 0.90) & (key < 0.02)
    if not core.any():
        return im
    dist, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
    band = (ndimage.binary_dilation((al > 0.02) & (al < 0.995), np.ones((5, 5)))
            & (key > 0.015) & (al > 0.05) & (dist <= max_d))
    if not band.any():
        return im
    out = rgb.copy()
    out[band] = rgb[iy[band], ix[band]]
    band2 = ((al > 0.02) & (al < 0.995)) | ndimage.binary_dilation(
        (al > 0.02) & (al < 0.995), np.ones((3, 3)))
    ex = np.clip(np.minimum(out[..., 0], out[..., 2]) - out[..., 1] - 2, 0, None)
    ex = np.where(band2, ex, 0)[..., None]
    out = out - np.dstack([ex * 0.55, ex * 0.05, ex * 0.95])
    return Image.fromarray(np.dstack([np.clip(out, 0, 255), arr[..., 3]]).astype(np.uint8), "RGBA")


def build(spec, qc_only=False):
    aid, era, cat, fit, ko = spec[0], spec[1], spec[2], spec[3], spec[4]
    raw = Image.open(RAW / f"{aid}.png")
    rgba, key = matte(raw)

    bb = rgba.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
    if not bb:
        raise RuntimeError(f"{aid}: empty matte")
    sprite = rgba.crop(bb)

    s = min(fit / max(sprite.width, sprite.height),
            (GROUND_Y - FOOT_MARGIN) / sprite.height,
            (CANVAS - 2 * FOOT_MARGIN) / sprite.width)
    w = max(1, round(sprite.width * s))
    h = max(1, round(sprite.height * s))
    sprite = clean_resize(sprite, (w, h))
    sprite = defringe(sprite)

    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    x0 = int(round(GROUND_X - w / 2))
    y0 = GROUND_Y - h
    canvas.alpha_composite(sprite, (x0, y0))

    cov = (np.asarray(canvas)[..., 3] > 40).sum(1).astype(np.float32)
    peak = cov.max() if cov.size else 0
    rows = np.where(cov >= max(3.0, peak * 0.22))[0]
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
        id=aid, era=era, category=cat, ko=ko, fit=fit,
        file=f"assets_docu/{aid}.png",
        canvas=[CANVAS, CANVAS], bbox=[x0, y0, x0 + w, y0 + h],
        size=[w, h], anchor=[GROUND_X, GROUND_Y], foot=[GROUND_X, foot_y],
        figure_h=h, base=0, style="docu",
        group=spec[7], use=spec[6],
        prompt=prompt_for(aid),
        raw=f"assets_docu/raw/{aid}.png",
        source="AI-generated with the `images` command (flat #FF00FF key, matted by assets_civ/normalize.matte)",
        license="AI-generated for this workspace — no third-party asset licence",
        qc=qc,
    )
    if not qc_only:
        canvas.save(OUT / f"{aid}.png", optimize=True)
    return canvas, entry


def merge_write(entries):
    """Re-read the manifest at write time, replace only our ids, keep everything else."""
    man = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    prev = man.get("assets") or []
    by_id = {e["id"]: e for e in prev}
    before = len(by_id)
    for e in entries:
        by_id[e["id"]] = e
    assets = list(by_id.values())
    assets.sort(key=lambda e: (ERA_ORDER.index(e["era"]) if e["era"] in ERA_ORDER else 99,
                               e["id"]))
    man.update(
        name=man.get("name") or "FlipCut documentary (실사 다큐) asset bank — pedestal-free sprites",
        version=man.get("version") or "1.0",
        canvas=[CANVAS, CANVAS], anchor=[GROUND_X, GROUND_Y],
        convention="feet on the alpha bottom (foot), centred; longest side = fit; base=0 means no plinth/ring/pole is baked in",
        lighting="soft even daylight from slightly above-left, matte surfaces, muted palette",
        generator="`images` command, flat #FF00FF key → matte() in assets_civ/normalize.py",
        halo_budget=0.0, count=len(assets),
        eras=sorted({e["era"] for e in assets}),
        categories=sorted({e["category"] for e in assets}),
        assets=assets,
    )
    if "groups" in man or any("group" in e for e in assets):
        man["groups"] = sorted({e["group"] for e in assets if e.get("group")})
    MANIFEST.write_text(json.dumps(man, ensure_ascii=False, indent=1))
    return before, len(assets)


def gen(only_id="", force=False):
    RAW.mkdir(parents=True, exist_ok=True)
    for spec in STORY_SPECS:
        aid = spec[0]
        if only_id and aid != only_id:
            continue
        out = RAW / f"{aid}.png"
        if out.exists() and not (force or only_id):
            print(f"  skip {aid} (raw exists)")
            continue
        r = subprocess.run(["images", prompt_for(aid), "--out", str(out)],
                           capture_output=True, text=True)
        ok = out.exists() and out.stat().st_size > 20000
        print(f"  {aid:32s} {'ok' if ok else 'FAIL'} {r.stdout.strip()[:110]}")
        if not ok:
            print(r.stderr[:400])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", default="")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--gen", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    if a.gen:
        gen(a.id, a.force)
        return

    entries, bad, missing = [], [], []
    for spec in STORY_SPECS:
        if a.id and spec[0] != a.id:
            continue
        if not (RAW / f"{spec[0]}.png").exists():
            missing.append(spec[0])
            print(f"  ! missing raw {spec[0]}")
            continue
        _, e = build(spec, a.check)
        entries.append(e)
        if not e["qc"]["halo_ok"]:
            bad.append((spec[0], e["qc"]))
        print(f"  {spec[0]:32s} {e['size'][0]:4d}x{e['size'][1]:<4d} "
              f"halo={e['qc']['halo_ratio']:.4f} pink={e['qc']['edge_pink']:6.2f} "
              f"soft={e['qc']['soft_ratio']:.3f} cover={e['qc']['cover']:.3f}")

    if a.check:
        print(f"\nchecked {len(entries)} | halo failures: {len(bad)} | missing raw: {len(missing)}")
        sys.exit(2 if bad or missing else 0)

    if missing:
        print(f"\nSTOP — raw 없음: {missing} (먼저 --gen)")
        sys.exit(3)

    before, after = merge_write(entries)
    print(f"\nmanifest: {before} → {after} assets "
          f"(merged {len(entries)} from STORY_SPECS) → {MANIFEST}")
    if bad:
        print("QC FAILURES:", bad)
        sys.exit(2)


if __name__ == "__main__":
    main()
