#!/usr/bin/env python3
"""Render one v3.1-look still per scenario cut on that cut's real plate.

The 12-scenario queue stores references only; this adapter turns a scenario cut
into the v3.1 `CUTS` shape that `bible3_civ.scene()` already draws (plate grade,
territory wash, route arrow, docu sprite, city banners, header, rail, caption),
so a QC still is the same picture the renderer would produce — not a mock-up.

  python3 render_still.py 10:6,7,8 11:6                # per-cut stills + QC numbers
  python3 render_still.py 10:6,7,8 11:6 --sheet s.png  # also compose a 4-cut sheet

Nothing outside out_bible/west_preview/ and the requested sheet is written.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TL = HERE.parent.parent
for p in (str(TL), str(TL / "assets_civ"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import bible3_civ as B3          # noqa: E402  (registers S1 cam, palettes)
import civ_sheet as C            # noqa: E402
import bible_empires as BE       # noqa: E402
import scenario_view as SV       # noqa: E402

OUT = TL / "out_bible" / "west_preview"
DOWNLOADS = Path("/workspace/downloads")
W, H, S = C.W, C.H, C.S

# territory key prefix → civ palette
PAL = {"rome": "rome", "babylon": "babylon", "persia": "persia", "assyria": "assyria",
       "macedon": "greece", "greece": "greece", "egypt": "egypt", "israel": "israel",
       "judah": "judah", "hasmonean": "judah", "seleucid": "greece", "ptolemy": "egypt"}

# cut → (sea label, lon, lat), (banner tweaks per place_key), accent key
SEA = {
    (10, 6): ("Mare Ionium", 19.00, 33.85),
    (10, 7): ("Mare Tyrrhenum", 13.30, 38.60),
    (10, 8): ("Mare Tyrrhenum", 11.05, 40.55),
    (11, 6): ("Mare Tyrrhenum", 12.15, 39.95),
}
BANNER = {
    (10, 6): {"malta": dict(below=True, size=22), "fair_havens": dict(size=21, dx=-78)},
    (10, 7): {"syracuse": dict(below=True, size=21), "rhegium": dict(size=20, dx=-140),
              "puteoli": dict(capital=True, size=22, dx=-8)},
    (10, 8): {"forum_of_appius": dict(size=19, dx=100), "rome": dict(capital=True, size=24)},
    (11, 6): {"rome": dict(capital=True, size=24), "puteoli": dict(below=True, size=20, dx=20)},
}


def load_cut(ep: int, n: int):
    f = next(HERE.glob(f"{ep:02d}_*.json"))
    doc = json.loads(f.read_text())
    cut = next(c for c in doc["cuts"] if c["n"] == n)
    return doc, cut


def register_cam(ep: int, n: int, cm: dict) -> str:
    key = f"{ep:02d}_{n:02d}"
    win = cm["window"]
    C.CAMS[key] = BE.Cam(win["lon0"], win["lon1"], win["top_lat"], w=C.CW, h=C.CH)
    C.META[key] = f"{cm['plate']}.json"
    return key


def trim_route(pts, win, gap_px=26.0):
    """Pull both arrow ends back off the pin dots by ~gap_px on the 1080 frame.

    The v3.1 rail counts a route sample inside a pin rect as a touch, and an arrow
    that begins and ends *on* the dots always fails that. Cutting the end control
    points back by a fixed screen distance keeps the arrow clear of every pin
    rect while still reading as a continuous line between them.
    """
    if not pts or len(pts) < 2:
        return pts
    deg_per_px = (win["lon1"] - win["lon0"]) / W
    d = gap_px * deg_per_px
    out = [list(p) for p in pts]
    for i, j in ((0, 1), (-1, -2)):
        a, b = out[i], out[j]
        seg = max(1e-9, ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5)
        f = min(0.45, d / seg)
        out[i] = [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]
    return [tuple(p) for p in out]


def to_v31(doc, cut):
    n = cut["n"]
    ep = int(doc["order"])
    cm = cut["camera_mode"]
    cam_key = register_cam(ep, n, cm)
    eor = cut["empire_or_route"]
    terr = []
    for k in eor.get("territory_keys") or []:
        pal = PAL.get(str(k).split("_")[0], "gold")
        terr.append((k, pal, 104))
    pts = trim_route(SV.polyline(cut), cm["window"], 26.0)
    units = []
    for u in cut["units"]:
        pl = SV.PLACES[u["place_key"]]
        lon = pl["coords"][0] + (u.get("offset") or [0, 0])[0]
        lat = pl["coords"][1] + (u.get("offset") or [0, 0])[1]
        units.append((u["asset_id"], lon, lat, float(u.get("h", 1.0))))
    bw = BANNER.get((ep, n), {})
    cities = []
    for pin in cut["pins"]:
        pl = SV.PLACES[pin["place_key"]]
        opt = dict(bw.get(pin["place_key"], {}))
        if pin.get("role") == "capital":
            opt["capital"] = True
        opt.setdefault("size", 22)
        cities.append((pl["coords"][0], pl["coords"][1], pin.get("label_en") or pl["ko"],
                       opt, 100))
    sea = SEA.get((ep, n))
    hook = (eor.get("label_en") or cut["title"]).replace("→", "TO").replace("  ", " ")
    words = [w for w in cut["subtitle_1line"].replace(",", "").split() if w]
    sub = [(w, 1 if i == len(words) - 1 else 0) for i, w in enumerate(words)]
    return dict(
        tag=f"{ep:02d}-{n}", ko=cut["title_ko"], name=cut["title"],
        year=cut["year_label"], year_num=cut["year_num"], hook=hook,
        overline=doc["title_en"], cam=cam_key, key=terr[0][1] if terr else "gold",
        terr=terr, route=pts, route_dashed=(eor.get("kind") != "route"),
        units=units, cities=cities, region=None, region2=None,
        sea=(sea[0], sea[1], sea[2], 24, 0.34, "SEA") if sea else None,
        clash=None, sub=sub, plate=cm["plate"],
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec", nargs="+", help="episode:cuts — e.g. 10:6,7,8 11:6")
    ap.add_argument("--sheet", default=None)
    a = ap.parse_args()

    jobs = []
    for tok in a.spec:
        e, cs = tok.split(":")
        jobs += [(int(e), int(c)) for c in cs.split(",")]

    # sea is required by scene(); every west cut in the queue has one
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for ep, n in jobs:
        doc, cut = load_cut(ep, n)
        c31 = to_v31(doc, cut)
        if c31["sea"] is None:
            raise SystemExit(f"{ep}/{n}: no sea label configured")
        img, info = B3.scene(c31)
        p = OUT / f"{ep:02d}_{n:02d}.png"
        img.save(p)
        # land coverage proof: land mask at the places this cut is about
        cam = C.CAMS[c31["cam"]]
        lm = BE.land_mask(cam)
        probe = {}
        for pin in cut["pins"]:
            pl = SV.PLACES[pin["place_key"]]
            x, y = cam.px(*pl["coords"])
            xi, yi = int(min(cam.w - 1, max(0, x))), int(min(cam.h - 1, max(0, y)))
            probe[pin["place_key"]] = int(lm.getpixel((xi, yi)))
        sea_pt = None
        if c31["sea"]:
            x, y = cam.px(c31["sea"][1], c31["sea"][2])
            sea_pt = int(lm.getpixel((int(min(cam.w - 1, x)), int(min(cam.h - 1, y)))))
        rows.append(dict(ep=ep, n=n, title=cut["title"], plate=c31["plate"],
                         still=str(p), qc=dict(overlaps=info["overlaps"],
                                               off_frame=info["off_frame"],
                                               arrow_hits=info["arrow_hits"],
                                               sub_band=info["sub_band"],
                                               sub_overlaps=info["sub_overlaps"]),
                         land_probe=probe, sea_probe=sea_pt,
                         sub=info["sub"]["size"]))
        print(f"{ep:02d}-{n}: {cut['title']}  plate={c31['plate']}  "
              f"overlaps={info['overlaps']} off={info['off_frame']} arrow={info['arrow_hits']} "
              f"subband={info['sub_band']} land={probe} sea={sea_pt} → {p}", flush=True)

    if a.sheet:
        make_sheet(rows, Path(a.sheet))
    print(json.dumps(rows, ensure_ascii=False))


def make_sheet(rows, path: Path):
    """2x2 contact sheet at 1080x1920 per cell + a caption bar per cell."""
    cols = 2
    cell_w, cell_h, cap = W, H, 46
    gut = 10
    nrow = (len(rows) + cols - 1) // cols
    top = 92
    sw = cols * cell_w + (cols + 1) * gut
    sh = top + nrow * (cell_h + cap) + (nrow + 1) * gut
    sheet = Image.new("RGB", (sw, sh), (10, 12, 16))
    d = ImageDraw.Draw(sheet)
    f_t = ImageFont.truetype(C.CINZEL, 40)
    f_c = ImageFont.truetype(C.CINZEL, 24)
    f_k = ImageFont.truetype(C.KR, 22)
    d.text((gut + 6, 26), "BIBLE WEST PLATE · bible_west_z8 · 6–27E / 27–46.5N · 4 CUTS",
           font=f_t, fill=(244, 226, 186))
    for i, r in enumerate(rows):
        cx = gut + (i % cols) * (cell_w + gut)
        cy = top + gut + (i // cols) * (cell_h + cap + gut)
        im = Image.open(r["still"]).convert("RGB").resize((cell_w, cell_h), Image.LANCZOS)
        sheet.paste(im, (cx, cy))
        d.rectangle([cx + 2, cy + cell_h + 2, cx + cell_w - 2, cy + cell_h + cap - 2],
                    fill=(18, 21, 27))
        d.text((cx + 14, cy + cell_h + 9), f"{r['ep']:02d}-{r['n']}  {r['title']}",
               font=f_c, fill=(246, 214, 158))
        d.text((cx + cell_w - 300, cy + cell_h + 11), f"overlap {len(r['qc']['overlaps'])}",
               font=f_k, fill=(180, 226, 180) if not r["qc"]["overlaps"] else (240, 150, 140))
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    print("sheet →", path, sheet.size)


if __name__ == "__main__":
    main()
