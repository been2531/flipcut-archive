#!/usr/bin/env python3
"""FlipCut Lite — 15 s motion test: fixed camera, five cuts, one singularity.

Cuts (all camera-locked, no pan, no pulse):
  1  Europe      France + Spain, fills build
  2  Pyrenees    623 km border drawn along the range
  3  Atlantic    route with a cream core and a dark keyline over dark water
  4  Guiana      730 km border drawn along the Oyapock and the watershed
  5  CUTOUT      both borders are peeled off the map and pulled straight, then
                 laid side by side at one scale (cutout_straighten.py)

The episode is written to work/fb_lite/ep15/; no repo file is touched.
"""
import json
import os
import sys
from pathlib import Path

SRC = Path("/workspace/flipcut-archive/ggt_template/episodes/v2/france_brazil_border")
sys.path.insert(0, "/workspace/flipcut-archive/ggt_template/v2core")
sys.path.insert(0, "/workspace/flipcut-archive/ggt_template")
import gv2  # noqa: E402

OUT = Path("/workspace/work/fb_lite/ep15")
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "out").mkdir(exist_ok=True)

src = json.loads((SRC / "story_v2.json").read_text())
beats_src = {b["id"]: b for b in src["beats"]}

# ---- cut plan (sums to 15.00 s); the last cut owns the peel, so the four
# map cuts are kept near their spoken length and the motion gets the rest.
CUTS = [
    dict(id="c1_europe", dur=1.90, cam=(4.0, 46.9, 44.0),
         say="France has eight land borders.",
         cap="Eight land borders"),
    dict(id="c2_pyrenees", dur=3.05, cam=(0.3, 43.3, 15.0),
         say="This one, with Spain, runs six hundred and twenty-three kilometres.",
         cap="623 km, with Spain"),
    dict(id="c3_atlantic", dur=2.35, cam=(-25.0, 16.0, 118.0),
         say="Now cross the Atlantic, to French Guiana.",
         cap="Cross the Atlantic"),
    dict(id="c4_guiana", dur=3.15, cam=(-52.8, 3.4, 9.0),
         say="Here, the border with Brazil is seven hundred and thirty kilometres.",
         cap="730 km, with Brazil"),
    dict(id="c5_cutout", dur=4.55, cam=(-52.8, 3.4, 9.0),
         say="Peeled off and straightened: Brazil is a hundred and seven kilometres longer.",
         cap="France's longest border is with Brazil"),
]
TOTAL = round(sum(c["dur"] for c in CUTS), 2)
assert abs(TOTAL - 15.0) < 1e-6, TOTAL

# ---------------------------------------------------------------- geometry
def ov_of(bid, kind, want_text=None):
    for o in beats_src[bid]["overlays"]:
        if o["kind"] != kind:
            continue
        if want_text is not None and o.get("text") != want_text:
            continue
        return dict(o)
    raise KeyError((bid, kind, want_text))


def simplify(pts, tol):
    """Ramer-Douglas-Peucker on a lon/lat polyline (degrees)."""
    if len(pts) < 3:
        return [list(map(float, p)) for p in pts]
    a, b = pts[0], pts[-1]
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    norm = (dx * dx + dy * dy) ** 0.5
    best, idx = -1.0, -1
    for i in range(1, len(pts) - 1):
        px, py = pts[i]
        d = abs(dy * px - dx * py + bx * ay - by * ax) / norm if norm > 1e-9 else \
            ((px - ax) ** 2 + (py - ay) ** 2) ** 0.5
        if d > best:
            best, idx = d, i
    if best <= tol:
        return [list(map(float, a)), list(map(float, b))]
    left = simplify(pts[:idx + 1], tol)
    right = simplify(pts[idx:], tol)
    return left[:-1] + right


def chaikin(pts, passes=2):
    out = [list(map(float, p)) for p in pts]
    for _ in range(passes):
        if len(out) < 3:
            return out
        new = [out[0]]
        for a, b in zip(out, out[1:]):
            new.append([0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]])
            new.append([0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]])
        new.append(out[-1])
        out = new
    return out


def stroke(pts, tol=0.006):
    return chaikin(simplify(pts, tol), 2)


def trim_tail(pts, k=10.0):
    """Drop a trailing vertex that jumps away from the drawn line.

    The 730 km polyline ends with a 97 px hop that reads as a stray spike once
    the shape is off the plate; the border itself is the continuous part.
    """
    import math
    if len(pts) < 6:
        return pts
    segs = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    med = sorted(segs)[len(segs) // 2]
    while len(pts) > 4 and segs and segs[-1] > k * max(1.0, med):
        pts = pts[:-1]
        segs = segs[:-1]
    return pts


def name(ov, cam, lon, lat, fs=None, pos=None):
    ov = dict(ov)
    ov.pop("region", None)
    ov.pop("geo", None)
    if fs is not None:
        ov["fs"] = fs
    if pos is not None:
        ov["pos"] = [round(pos[0], 4), round(pos[1], 4)]
        return ov
    x, y = cam(lon, lat)
    ov["pos"] = [round(min(0.88, max(0.12, x / 1080.0)), 4),
                 round(min(0.62, max(0.10, y / 1920.0)), 4)]
    return ov


CREAM = (255, 244, 220)
beats = []


def beat(i, c, overlays, fills, plate="sat"):
    beats.append({
        "id": c["id"], "role": "hook" if i == 0 else ("payoff" if i == len(CUTS) - 1 else "turn"),
        "say": c["say"],
        "clauses": [{"say": c["say"], "cap": c["cap"]}],
        # two identical keys: the cut holds its camera for its whole beat and
        # the next cut opens on its own frame (a cut, never a move)
        "cam": {"moves": [[0.0] + list(c["cam"]), [c["dur"] - 0.02] + list(c["cam"])]},
        "overlays": overlays,
        "plate": {"state": plate, "fills": fills},
    })


# ---------------------------------------------------------------- 1  Europe
C1 = gv2.Cam(*CUTS[0]["cam"])
e1 = [name({"kind": "label", "text": "France", "a": 0.10, "b": CUTS[0]["dur"] - 0.04},
           C1, 2.0, 46.9, fs=1.0),
      name({"kind": "label", "text": "Spain", "a": 0.42, "b": CUTS[0]["dur"] - 0.04},
           C1, -3.6, 39.6, fs=0.85)]
f1 = [{"region": "France", "col": "#F6E4BC", "a": 0.06, "b": CUTS[0]["dur"] - 0.04,
       "alpha": 0.50, "ease": 0.55},
      {"region": "Spain", "col": "#D8B37E", "a": 0.30, "b": CUTS[0]["dur"] - 0.04,
       "alpha": 0.28, "ease": 0.55}]
beat(0, CUTS[0], e1, f1)

# ---------------------------------------------------------------- 2  Pyrenees
m623 = dict(ov_of("b02_spain", "measure", "623 km"), a=0.55, b=CUTS[1]["dur"] - 0.04,
            reveal=1.25)
m623["pts"] = trim_tail(stroke(m623["pts"], 0.022))
m623["col"] = list(CREAM)
C2 = gv2.Cam(*CUTS[1]["cam"])
e2 = [name({"kind": "label", "text": "Spain", "a": 0.12, "b": CUTS[1]["dur"] - 0.04},
           C2, -3.3, 41.0, pos=(0.26, 0.605)), m623]
f2 = [{"region": "Spain", "col": "#D4B481", "a": 0.06, "b": CUTS[1]["dur"] - 0.04,
       "alpha": 0.34, "ease": 0.55},
      {"region": "France", "col": "#F2E6C8", "a": 0.06, "b": CUTS[1]["dur"] - 0.04,
       "alpha": 0.20, "ease": 0.55}]
beat(1, CUTS[1], e2, f2)

# ---------------------------------------------------------------- 3  Atlantic
route = dict(ov_of("b05_jump", "route"), a=0.10, b=CUTS[2]["dur"] - 0.04, reveal=1.5)
for k in ("rider", "ride", "ride_speed", "thin", "glow", "style"):
    route.pop(k, None)
# cream core over dark water, held off it by a dark keyline (the red hairline
# the first Lite pass used disappeared into the Atlantic)
route.update(col=list(CREAM), w=0.0082, casing=[8, 10, 9], dash=[26, 16],
             fine=True, glow=0)   # `fine` keeps the authored width (a hero route
                                  # is forced to 22 px and glows, which over dark
                                  # water reads as a chain of white pills)
e3 = [{"kind": "label", "text": "ATLANTIC OCEAN", "pos": [0.5, 0.135],
       "a": 0.40, "b": CUTS[2]["dur"] - 0.04, "fs": 0.82}, route]
f3 = [{"region": "France", "col": "#EDE3C8", "a": 0.06, "b": CUTS[2]["dur"] - 0.04,
       "alpha": 0.55, "ease": 0.6},
      {"region": "France|Guyane française", "col": "#3A6BC4", "a": 0.06,
       "b": CUTS[2]["dur"] - 0.04, "alpha": 0.62, "ease": 0.6}]
beat(2, CUTS[2], e3, f3)

# ---------------------------------------------------------------- 4  Guiana
m730 = dict(ov_of("b08_730", "measure", "730 km"), a=0.50, b=CUTS[3]["dur"] - 0.04,
            reveal=1.30)
m730["pts"] = trim_tail(stroke(m730["pts"], 0.016))
m730["col"] = list(CREAM)
C4 = gv2.Cam(*CUTS[3]["cam"])
e4 = [name({"kind": "label", "text": "Guyane française", "a": 0.10,
            "b": CUTS[3]["dur"] - 0.04}, C4, -52.95, 3.95, fs=0.95, pos=(0.30, 0.325)),
      name(dict(ov_of("b08_730", "label", "Brazil"), a=0.45, b=CUTS[3]["dur"] - 0.04),
           C4, -51.45, 3.15, fs=0.85, pos=(0.70, 0.625)),
      m730]
f4 = [{"region": "France|Guyane française", "col": "#3A6BC4", "a": 0.06,
       "b": CUTS[4]["dur"] + 0.02, "alpha": 0.52, "ease": 0.6},
      {"region": "Brazil", "col": "#C8A97A", "a": 0.06, "b": CUTS[4]["dur"] + 0.02,
       "alpha": 0.10, "ease": 0.6}]
beat(3, CUTS[3], e4, f4)

# ---------------------------------------------------------------- 5  cutout
# The board: no map type at all — cutout_straighten owns every word here.
# The cut declares the board as data (`beat["cutout"]`), so the effect is not
# implemented per episode: any two borders an earlier cut measured can be the
# comparison, at any rows, times and scale.
e5 = []
f5 = [{"region": "France|Guyane française", "col": "#2E5AAC", "a": 0.0, "b": CUTS[4]["dur"],
       "alpha": 0.46, "ease": 0.6},
      {"region": "Brazil", "col": "#C8A97A", "a": 0.0, "b": CUTS[4]["dur"],
       "alpha": 0.10, "ease": 0.6}]
beat(4, CUTS[4], e5, f5)
beats[-1]["cutout"] = {
    "x0": 0.135, "px_per_km": 1.08, "dim": [0.08, 0.95, 0.80],
    "diff": ["SPAIN", "BRAZIL"], "gap_label": "107 km", "ghost": True,
    "ribbons": [
        {"measure": ["c4_guiana", "730 km"], "km": 730, "name": "BRAZIL",
         "row": 0.495, "cam": [-52.8, 3.4, 9.0], "from_map": True,
         "fly": [0.26, 0.72], "pull": [0.80, 1.55], "lift": [0.08, 0.28],
         "label_t": 1.30, "number_fs": 58, "name_fs": 54},
        {"measure": ["c2_pyrenees", "623 km"], "km": 623, "name": "SPAIN",
         "row": 0.325, "cam": [0.3, 43.3, 15.0], "from_map": False,
         "fly_from_px": [-320, 300], "fly": [1.55, 1.85], "pull": [1.85, 2.60],
         "label_t": 2.35, "lift": [0.0, 0.0], "number_fs": 58, "name_fs": 54},
    ],
}

story = {
    "id": "france_brazil_lite15",
    "title": "FlipCut Lite 15s — cutout & straighten",
    "format": "lite-5cut-15s",
    "total_hint": TOTAL,
    "cam_range": "authored",
    "cam_drift": False,
    "autodirect": {"props": False, "cover": False, "gaps": False, "numbers": False,
                   "crowds": False},
    "subjects": ["France", "Brazil", "Spain", "France|Guyane française"],
    "projection": {"xs": 1.0},
    "grade": {"land": [146, 142, 116], "sea": [30, 92, 111], "land_mix": 0.56},
    "cam_policy": {"long_hold_s": 6.0, "sub_gap_s": 3.0, "burst_max": 1.1, "target_dv": 2.2},
    "country_labels": False,
    "caption_fixed": True,
    "caption_fs": 60,
    "basemap": src["basemap"],
    "beats": beats,
}
(OUT / "story_v2.json").write_text(json.dumps(story, ensure_ascii=False, indent=1))

# ---------------------------------------------------------------- timeline
takes = json.loads(Path("/workspace/work/fb_lite/vo15/takes.json").read_text())["takes"]
dur = {t["i"]: t["dur"] for t in takes}
lead, tail = 0.10, 0.06
cap_lead = 0.03          # the line is on screen from the first frame of a cut
t0 = 0.0
tl_beats = []
for i, c in enumerate(CUTS):
    d = c["dur"]
    speech = dur[i]
    st = round(t0 + lead, 3)
    en = round(t0 + d - tail, 3)
    # never let a take run past its cut: fit inside the window, keep it centred
    if st + speech > en:
        st = max(t0 + 0.04, en - speech)
    tl_beats.append({
        "id": c["id"], "role": "hook" if i == 0 else "turn", "say": c["say"],
        "t0": round(t0, 3), "t1": round(t0 + d - 0.03, 3),
        "clauses": [{"i": 0, "say": c["say"], "cap": c["cap"],
                     "t0": round(t0 + cap_lead, 3), "t1": en, "words": []}],
        "speech": [round(st, 3), round(st + speech, 3)],
    })
    t0 += d

tl = {"total": TOTAL, "voice": "M1", "speed": 1.18, "gap_s": 0.0, "first_word_s": lead,
      "speech_s": round(sum(dur.values()), 3), "words": 34, "wpm": 0, "spoken_wpm": 0,
      "alignment": "authored", "beats": tl_beats}
(OUT / "out" / "master_timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1))

print("wrote", OUT, "cuts", len(beats), "total", TOTAL)
for c, tb in zip(CUTS, tl_beats):
    print(" ", c["id"], "%.2f-%.2f" % (tb["t0"], tb["t1"]), "vo %.2fs @%.2f" %
          (dur[tl_beats.index(tb)], tb["clauses"][0]["t0"]))
