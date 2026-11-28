#!/usr/bin/env python3
"""Build the before / after comparison sheets for the five bot requests.

Before = the frame the request was written against (committed under
``flipcut/research/evidence/``). After = the frame from this branch's render at the same
(or nearest) moment. Reference = the GGT/Coggnize frame the request measured.

Run:
  python3 make_bot_requests_sheets.py --out OUT_DIR \
      --ours red_sea=red_sea.mp4 panama_canal=panama_canal.mp4
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
EV = REPO / "flipcut" / "research" / "evidence"
W, H = 380, 675  # cell size, portrait 9:16


def grab(mp4: Path, t: float, dst: Path) -> Path | None:
    import ggt_env as GE
    cmd = [GE.ffmpeg(), "-nostdin", "-v", "error", "-ss", f"{t:.3f}", "-i", str(mp4),
           "-frames:v", "1", "-vf", f"scale={W}:{H}", "-y", str(dst)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return dst if dst.exists() and r.returncode == 0 else None


def cell(img: Path | None, label: str, caption: str = "") -> Image.Image:
    out = Image.new("RGB", (W, H + 54), (18, 20, 24))
    if img and Path(img).exists():
        im = Image.open(img).convert("RGB")
        im.thumbnail((W, H))
        out.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    d = ImageDraw.Draw(out)
    try:
        f = ImageFont.truetype(str(HERE / "fonts" / "Inter-Variable.ttf"), 20)
        fs = ImageFont.truetype(str(HERE / "fonts" / "Inter-Variable.ttf"), 15)
    except Exception:
        f = fs = ImageFont.load_default()
    d.rectangle((0, H, W, H + 54), fill=(18, 20, 24))
    d.text((10, H + 4), label, font=f, fill=(240, 244, 248))
    if caption:
        d.text((10, H + 30), caption, font=fs, fill=(150, 200, 210))
    return out


def sheet(rows: list[list[tuple[Path | None, str, str]]], title: str, dst: Path) -> Path:
    cols = max(len(r) for r in rows)
    cw, ch = W + 12, H + 54 + 12
    head = 64
    out = Image.new("RGB", (cols * cw + 12, head + len(rows) * ch + 12), (10, 12, 15))
    d = ImageDraw.Draw(out)
    try:
        f = ImageFont.truetype(str(HERE / "fonts" / "Inter-Variable.ttf"), 26)
    except Exception:
        f = ImageFont.load_default()
    d.text((16, 18), title, font=f, fill=(245, 245, 245))
    for ri, row in enumerate(rows):
        for ci, (img, label, cap) in enumerate(row):
            out.paste(cell(img, label, cap), (12 + ci * cw, head + ri * ch))
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst, quality=92)
    return dst


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--ours", nargs="+", required=True, metavar="ID=MP4")
    ap.add_argument("--tmp", type=Path, default=Path("/tmp/bot_sheets"))
    args = ap.parse_args(argv)
    ours = {}
    for spec in args.ours:
        k, v = spec.split("=", 1)
        ours[k] = Path(v)
    args.tmp.mkdir(parents=True, exist_ok=True)
    made = []

    def g(vid: str, t: float) -> Path | None:
        if vid not in ours:
            return None
        return grab(ours[vid], t, args.tmp / f"{vid}_{t:.2f}.jpg")

    # 1. attack display
    made.append(sheet([
        [(EV / "asset_marking/ggt_RFJhzBwVFSs_t13.0s_gunfire_tracers.jpg", "reference  GGT RFJ t=13.0s", "short lime tracers + impact"),
         (EV / "asset_marking/ours_red_sea_t30.6s_two_red_arrows.jpg", "before  red_sea t=30.6s", "421 px red launch vector"),
         (g("red_sea", 30.6), "after  red_sea t=30.6s", "short burst + impact, no long vector")],
        [(EV / "asset_marking/ours_red_sea_t33.9s_long_red_shaft.jpg", "before  red_sea t=33.9s", "759 px shaft across the frame"),
         (g("red_sea", 33.9), "after  red_sea t=33.9s", "single-unit attackers, 168 deg nose fixed")],
    ], "1 · attack display — long red vector → tracer burst + impact", args.out / "1_attack_display.jpg"))

    # 2. vessel water
    made.append(sheet([
        [(EV / "vessel_water/ggt_RFJhzBwVFSs_t10.4s_fleet_on_water.jpg", "reference  GGT fleet on water", "5 individual hulls, offshore"),
         (EV / "vessel_water/ours_main_panama_t23.3s_hull_on_land.jpg", "before  panama t=23.3s", "hull centre 13.4 km inland"),
         (g("panama_canal", 23.3), "after  panama t=23.3s", "canal path, water marker mode, lake painted")],
        [(EV / "vessel_water/ours_main_red_sea_t20.40s_suez_over_egypt.jpg", "before  red_sea t=20.4s", "Suez chord cuts Egypt (196 km)"),
         (g("red_sea", 20.4), "after  red_sea t=20.4s", "route on the canal centreline")],
    ], "2 · vessels stay on navigable water — route snapped + scale vs channel", args.out / "2_vessel_water.jpg"))

    # 3. text typography
    made.append(sheet([
        [(EV / "text_typography/ev_ref_text_types.jpg", "reference  GGT text kinds", "country / water / value differ"),
         (EV / "text_typography/ev_numbers_ref_vs_ours.jpg", "before  our numbers", "Anton 2-line, 87 px, long dwell"),
         (g("red_sea", 20.4), "after  red_sea t=20.4s", "kind styles, 1.75 s dwell, no explainer caps")],
        [(EV / "text_typography/ev_labels_ref_vs_ours.jpg", "reference vs before labels", "thin ring vs black outline"),
         (g("red_sea", 18.0), "after  red_sea t=18.0s", "country / water body / place signatures")],
    ], "3 · non-caption typography — kind, style, placement, dwell", args.out / "3_text_typography.jpg"))

    # 4. asset placement
    made.append(sheet([
        [(EV / "asset_marking/ggt_RFJhzBwVFSs_t13.0s_individual_aircraft.jpg", "reference  GGT individual aircraft", "6 single units, varied noses"),
         (EV / "asset_marking/ours_pr23_red_sea_t33.9s_baked_groups_identical.jpg", "before  baked 3+3 packs", "identical layout repeated"),
         (g("red_sea", 33.9), "after  red_sea t=33.9s", "single units, nose on the path")],
        [(EV / "asset_marking/ggt_RFJhzBwVFSs_t10.4s_five_ships_individual.jpg", "reference  individual hulls", "nose + gold heading arrow"),
         (g("red_sea", 30.6), "after  red_sea t=30.6s", "hull on its lane, no baked pack")],
    ], "4 · asset placement — single units, heading, learned scale", args.out / "4_asset_placement.jpg"))

    # 5. reference extras
    made.append(sheet([
        [(EV / "reference_extras/ev_hook_first3s_ref_vs_ours.jpg", "reference vs before hook", "first move / first word"),
         (g("red_sea", 0.6), "after  red_sea t=0.6s", "first camera move 0.1 s")],
        [(EV / "reference_extras/ev_ending_first_vs_last.jpg", "reference  ending", "fade / payoff"),
         (g("red_sea", 85.9), "after  red_sea t=85.9s", "0.6 s fade to black")],
        [(EV / "reference_extras/ev_map_color_swatches.jpg", "reference  map colour", "ocean / land HSV"),
         (g("red_sea", 54.0), "after  red_sea t=54.0s", "palette + vignette tokens")],
    ], "5 · reference extras — hook, colour, path line, ending", args.out / "5_reference_extras.jpg"))

    manifest = {p.name: str(p) for p in made}
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    for p in made:
        print(p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
