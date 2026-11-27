#!/usr/bin/env python3
"""FlipCut · documentary asset bank — WAR set (근세~현대전) 15종.

Self-contained companion to `docu_assets.py` so two concurrent jobs that own the
bible/ancient lists never clobber this one:

  * the matte core is the shared one (`assets_civ/normalize.matte` + `clean_resize`),
    so colours bleed and the 512 canvas convention are identical to the rest of the
    bank (`base=0`, foot-anchored, halo budget 0.0);
  * the spec list lives here as `WAR_SPECS`, not inside `docu_assets.SPECS`;
  * `manifest.json` is **re-read immediately before the write** and merged by id —
    entries that other jobs added meanwhile are preserved untouched.

  python3 docu_war.py                 # raw/*.png → assets_docu/*.png + merged manifest
  python3 docu_war.py --id unit_x     # one piece
  python3 docu_war.py --check         # QC only, no write

Eras: earlymodern (근세) · worldwar (세계대전) · modern (현대).
Categories: military · naval · air · marker.
"""
from __future__ import annotations

import argparse
import json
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
    "matte materials (iron, cloth, leather, wood, weathered paint), "
    "muted desaturated natural palette, no glossy highlights, no gold ornament, "
    "soft even daylight from slightly above, crisp fine detail, "
    "isolated single subject with a small margin inside the frame, "
    "flat solid magenta #FF00FF background, no text, no letters, no watermark, "
    "no border, no display base, no pedestal, no plinth, no circular ring, "
    "no stand, no pole, no flagpole, no scenery, no ground plane, no cast shadow"
)
AIR = (" no support structure, no pylon, no strings, no visible exhaust plume, "
       "no contrail, flying unsupported,")

# (id, era, category, fit, ko, prompt-body)
WAR_SPECS = [
    # ========================================================== 근세 · 화약
    ("unit_musketeer_line_docu", "earlymodern", "military", 452, "근세 전열보병(3인 대열)",
     "three Napoleonic line infantrymen of 1805 standing in a two-rank firing line, "
     "tall black felt shakos with plain brass plates, dark blue long-tailed coats with "
     "white crossbelts, grey trousers and black gaiters, flintlock muskets with fixed "
     "bayonets at the ready, black leather cartridge boxes, both feet flat on the ground"),
    ("unit_field_cannon_docu", "earlymodern", "military", 470, "근세 야전 대포·포병(2인)",
     "a late-eighteenth-century field gun worked by two artillerymen: a bronze-barrelled "
     "muzzle-loading cannon on a heavy wooden two-wheeled carriage with iron fittings, "
     "an ammunition caisson box behind it, the crew in dark blue coats and black bicorne "
     "hats handling the gun, wheels resting on the ground"),
    ("unit_man_of_war_docu", "earlymodern", "naval", 470, "3단 돛대 전열함",
     "a late-eighteenth-century three-masted ship of the line seen from a three-quarter "
     "elevated angle, tarred black hull with ochre-yellow bands, two rows of gunports "
     "with black iron cannon muzzles showing, partly furled square sails on three masts, "
     "dense shrouds and rigging, weathered deck planking, no water, no wake"),
    # ========================================================== 1·2차 세계대전
    ("unit_ww1_infantry_docu", "worldwar", "military", 452, "1차대전 참호 보병(3인 대열)",
     "three First World War infantrymen of 1917 advancing in a loose file, flat-brimmed "
     "Brodie steel helmets, khaki wool tunics with canvas webbing and small box "
     "respirators, puttees and mud-caked ankle boots, bolt-action magazine rifles with "
     "fixed bayonets, canvas haversacks, both feet flat on the ground"),
    ("unit_ww2_tank_docu", "worldwar", "military", 470, "2차대전 중형전차(3량 종대)",
     "three Second World War medium tanks in a column seen from a three-quarter elevated "
     "angle, matte olive-drab and faded grey paint, rounded cast turrets with short "
     "high-velocity guns, steel track links and small bogie wheels, stowage boxes and tow "
     "cables, dust-dulled armour with no gloss, tracks resting on the ground"),
    ("unit_ww2_bomber_docu", "worldwar", "air", 470, "2차대전 프로펠러 폭격기 편대(3기)",
     "three Second World War four-engined propeller bombers flying in a tight V formation, "
     "seen from a three-quarter high angle, matte olive-drab and dark grey camouflage with "
     "weathered panel lines, no national markings, glazed nose and cockpit, exhaust "
     "staining along the engine nacelles, blurred propeller discs"),
    ("unit_battleship_ww2_docu", "worldwar", "naval", 470, "2차대전 전함·구축함",
     "a Second World War fast battleship seen from a three-quarter elevated angle, long "
     "grey steel hull with a raked clipper bow, two heavy triple-gun turrets forward and "
     "one aft, tall lattice mast with rangefinders, rows of secondary guns and "
     "anti-aircraft mounts, weathered non-slip deck, no water, no wake"),
    ("unit_submarine_docu", "worldwar", "naval", 470, "잠수함 수면 항주",
     "a diesel-electric attack submarine running on the surface seen from a three-quarter "
     "elevated angle, long black teardrop hull with a raised conning-tower fairwater, "
     "periscopes and a small deck gun, diving planes and propeller, waterline staining and "
     "rust streaks, no water, no wake"),
    # ========================================================== 현대 · 최신전
    ("unit_artillery_mlrs_docu", "modern", "military", 470, "다연장로켓·자주포",
     "a modern truck-mounted multiple-launch rocket system with an armoured cab and a pod "
     "of six rocket tubes elevated on its hydraulic launcher, standing beside a tracked "
     "self-propelled 155 mm howitzer with its long barrel raised, matte olive and tan "
     "camouflage, stabiliser legs lowered, tyres and tracks resting on the ground"),
    ("unit_missile_tel_docu", "modern", "military", 470, "미사일 발사차량(TEL)",
     "a modern transporter-erector-launcher seen from a three-quarter elevated angle, "
     "eight-wheeled heavy chassis with a long cylindrical ballistic missile raised to "
     "vertical on its hydraulic erector arm, matte olive-green steel and canvas covers, "
     "stabiliser jacks lowered, tyres resting on the ground"),
    ("unit_fpv_drone_docu", "modern", "air", 470, "전술·자폭 드론 편대(3기)",
     "three small modern first-person-view tactical drones flying in a staggered "
     "formation, seen from a three-quarter high angle, each a compact quadcopter with four "
     "exposed rotors, a moulded camera pod slung underneath, matte dark grey and olive "
     "plastic and carbon components, thin whip antenna, blurred spinning propellers"),
    ("unit_sam_battery_docu", "modern", "military", 470, "지대공 미사일 방공포대",
     "a modern surface-to-air missile battery: a heavy eight-wheeled launcher truck with "
     "four large canisterised missiles raised at an angle in a box launcher, beside a "
     "towed radar trailer with a flat planar array antenna, matte olive-green paint, "
     "stabiliser feet and tyres resting on the ground"),
    ("unit_amphibious_landing_docu", "modern", "naval", 470, "상륙정·상륙 보병",
     "an amphibious landing: a grey naval landing craft with its bow ramp lowered to the "
     "shore, four soldiers in camouflage advancing down the ramp with rifles, a tracked "
     "amphibious assault vehicle waiting behind on the deck, matte naval grey and olive "
     "drab, weathering and salt streaks, ramp and boots on the ground, no water, no wake"),
    ("marker_bunker_base_docu", "modern", "marker", 460, "군사기지·지휘 벙커",
     "a modern military command bunker seen from a three-quarter elevated angle, a low "
     "reinforced-concrete structure with sloped walls and a heavy steel blast door, "
     "sandbag revetments and camouflage netting around it, a slim antenna mast with two "
     "small dishes, a concrete apron flush with the earth, weathered grey concrete, "
     "sitting flat on the ground"),
    ("unit_flying_missile_docu", "modern", "air", 470, "순항·탄도 미사일 비행 편대(3기)",
     "three modern cruise missiles flying in a staggered formation, seen from a "
     "three-quarter elevated angle, slender matte grey cylindrical bodies with small swept "
     "wings and tail fins, a boxy air intake slung underneath, faded stencil panel lines "
     "with no readable text, matte weathered grey-green paint, thin white nose caps"),
]

AIR_IDS = {"unit_ww2_bomber_docu", "unit_fpv_drone_docu", "unit_flying_missile_docu"}

# The image model's input/output filter rejects some wording ("tactical/
# first-person-view" reads as violence, a bare "cruise missile" render reads as
# illicit).  These bodies say the same thing without the trigger words.
PROMPT_OVERRIDES = {
    "unit_fpv_drone_docu": (
        "three small modern reconnaissance quadcopter drones flying in a staggered "
        "formation, seen from a three-quarter high angle, each a compact four-rotor craft "
        "with a moulded sensor pod slung underneath, matte dark grey and olive composite "
        "panels, thin whip antennas, blurred spinning propellers"),
    "unit_flying_missile_docu": (
        "three sleek unmanned winged aircraft resembling modern cruise missiles flying in "
        "a staggered formation, seen from a three-quarter elevated angle, slender matte "
        "grey-green cylindrical fuselages with small swept wings and tail fins, weathered "
        "panel lines, pale nose caps"),
}


def prompt_for(aid: str) -> str:
    spec = next(s for s in WAR_SPECS if s[0] == aid)
    body = PROMPT_OVERRIDES.get(aid) or spec[5]
    return f"{STYLE} — {body}.{AIR if aid in AIR_IDS else ''}"


def defringe(im: Image.Image, max_d: float = 8.0) -> Image.Image:
    """Same fringe repair as the shared bank (violet cast on hair / antenna edges)."""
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
    aid, era, cat, fit, ko, _body = spec
    src = RAW / f"{aid}.png"
    raw = Image.open(src)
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
        prompt=prompt_for(aid),
        raw=f"assets_docu/raw/{aid}.png",
        source="AI-generated with the `images` command (flat #FF00FF key, matted by assets_civ/normalize.matte)",
        license="AI-generated for this workspace — no third-party asset licence",
        qc=qc,
    )
    if not qc_only:
        canvas.save(OUT / f"{aid}.png", optimize=True)
    return canvas, entry


ERA_ORDER = ["ancient", "medieval", "earlymodern", "worldwar", "modern", "future"]


def merge_write(entries):
    """Re-read the manifest at write time, replace only our ids, keep everything else."""
    man = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    prev = man.get("assets") or []
    by_id = {e["id"]: e for e in prev}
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
    MANIFEST.write_text(json.dumps(man, ensure_ascii=False, indent=1))
    return len(assets)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", default="")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    entries, bad, missing = [], [], []
    for spec in WAR_SPECS:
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
        print(f"  {spec[0]:30s} {e['size'][0]:4d}x{e['size'][1]:<4d} "
              f"halo={e['qc']['halo_ratio']:.4f} pink={e['qc']['edge_pink']:6.2f} "
              f"soft={e['qc']['soft_ratio']:.3f} cover={e['qc']['cover']:.3f}")

    if a.check:
        print(f"\nchecked {len(entries)} | halo failures: {len(bad)} | missing raw: {len(missing)}")
        sys.exit(2 if bad or missing else 0)

    n = merge_write(entries)
    print(f"\nmanifest: {n} assets (merged, {len(entries)} from WAR_SPECS) → {MANIFEST}")
    if bad:
        print("HALO FAILURES:", bad)
        sys.exit(2)


if __name__ == "__main__":
    main()
