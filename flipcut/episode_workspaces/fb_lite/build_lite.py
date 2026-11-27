#!/usr/bin/env python3
"""Build the FlipCut Lite (concept 2) 6-cut story + timeline from the episode's
own geometry (story_v2.json, border_geom.json). No repo file is touched: the
episode is written to work/fb_lite/ep/ and rendered with the repo's own modules.
"""
import json, os, sys
from pathlib import Path

SRC = Path("/workspace/flipcut-archive/ggt_template/episodes/v2/france_brazil_border")
sys.path.insert(0, "/workspace/flipcut-archive/ggt_template/v2core")
sys.path.insert(0, "/workspace/flipcut-archive/ggt_template")
import gv2  # noqa: E402  (the renderer's own projection)
OUT = Path("/workspace/work/fb_lite/ep")
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "out").mkdir(exist_ok=True)

src = json.loads((SRC / "story_v2.json").read_text())
beats_src = {b["id"]: b for b in src["beats"]}
border = json.loads((SRC / "border_geom.json").read_text())


def ov_of(bid, kind, want_text=None, oid=None):
    for o in beats_src[bid]["overlays"]:
        if o["kind"] != kind:
            continue
        if want_text is not None and o.get("text") != want_text:
            continue
        if oid is not None and o.get("id") != oid:
            continue
        return dict(o)
    raise KeyError((bid, kind, want_text, oid))


def simplify(pts, tol):
    """Ramer–Douglas–Peucker on a lon/lat polyline (degrees)."""
    if len(pts) < 3:
        return [list(map(float, p)) for p in pts]
    a = pts[0]; b = pts[-1]
    ax, ay = a; bx, by = b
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
    """Corner-cutting smoothing: a traced border reads as a drawn stroke."""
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
    """Simplify then smooth a physically traced line into one pen stroke."""
    return chaikin(simplify(pts, tol), 2)


def name(ov, cam, lon, lat, fs=None, box=(0.14, 0.86, 0.09, 0.62), pos=None):
    """A name set where this cut's camera puts it, not where the seat solver
    would put it. `region` is dropped on purpose: a region label is re-seated by
    the planner (it searches the polygon and ignores `geo`/`pos`), and on a fixed
    camera the authored seat is the whole point."""
    ov = dict(ov)
    ov.pop("region", None)
    ov.pop("geo", None)
    if fs is not None:
        ov["fs"] = fs
    if pos is not None:
        ov["pos"] = [round(pos[0], 4), round(pos[1], 4)]
        return ov
    x, y = cam(lon, lat)
    ov["pos"] = [round(min(box[1], max(box[0], x / 1080.0)), 4),
                 round(min(box[3], max(box[2], y / 1920.0)), 4)]
    return ov


def place(ov, cam, lon, lat, box=(0.13, 0.88, 0.10, 0.62)):
    """Seat a name at a geographic point, as a screen fraction.

    The seat planner searches a region on its own and ignores `geo`, so on a
    fixed camera the authored seat is written as `pos` (the planner honours
    that exactly) with the projection the frame will use.
    """
    x, y = cam(lon, lat)
    fx = min(box[1], max(box[0], x / 1080.0))
    fy = min(box[3], max(box[2], y / 1920.0))
    ov = dict(ov)
    ov.pop("geo", None)
    ov["pos"] = [round(fx, 4), round(fy, 4)]
    return ov


DUR = 5.0
CREAM = (255, 244, 220)
BLUE = (96, 208, 255)
GOLD = (246, 198, 104)

beats = []


def beat(i, bid, role, say, cam, overlays, fills, cap, plate="sat"):
    beats.append({
        "id": bid, "role": role, "say": say,
        "clauses": [{"say": say, "cap": cap}],
        # two identical keys: the cut holds its camera for its whole beat and
        # the next cut opens on its own frame (a cut, not a move)
        "cam": {"moves": [[0.0] + list(cam), [DUR - 0.02] + list(cam)]},
        "overlays": overlays,
        "plate": {"state": plate, "fills": fills},
    })


# ---------------------------------------------------------------- cut 1: Europe
C1 = gv2.Cam(4.0, 46.9, 44.0)
e1 = [name(dict(ov_of("b01_hook", "label", "France"), a=0.15, b=DUR - 0.05), C1, 2.0, 46.9),
      name(dict(ov_of("b01_hook", "label", "Germany"), a=0.45, b=DUR - 0.05), C1, 9.9, 51.3, fs=0.8),
      name(dict(ov_of("b01_hook", "label", "Spain"), a=0.75, b=DUR - 0.05), C1, -3.6, 39.6, fs=0.85)]
f1 = [{"region": "France", "col": "#F6E4BC", "a": 0.10, "b": DUR - 0.05, "alpha": 0.52, "ease": 0.9},
      {"region": "Germany", "col": "#B3765E", "a": 0.35, "b": DUR - 0.05, "alpha": 0.18, "ease": 0.8},
      {"region": "Spain", "col": "#D8B37E", "a": 0.65, "b": DUR - 0.05, "alpha": 0.26, "ease": 0.8}]
beat(1, "c1_europe", "hook", "France has eight land borders. Germany? Spain?",
     (4.0, 46.9, 44.0), e1, f1, "France has eight land borders")

# ---------------------------------------------------------------- cut 2: Pyrenees
m623 = dict(ov_of("b02_spain", "measure", "623 km"), a=0.30, b=DUR - 0.05)
m623["pts"] = stroke(m623["pts"], 0.022)
C2 = gv2.Cam(0.3, 43.3, 15.0)
e2 = [name(dict(ov_of("b02_spain", "label", "Spain"), a=0.15, b=DUR - 0.05), C2, -3.3, 41.0, pos=(0.26, 0.605)),
      m623]
f2 = [{"region": "Spain", "col": "#D4B481", "a": 0.10, "b": DUR - 0.05, "alpha": 0.34, "ease": 0.9},
      {"region": "France", "col": "#F2E6C8", "a": 0.10, "b": DUR - 0.05, "alpha": 0.20, "ease": 0.9}]
beat(2, "c2_pyrenees", "setup", "Spain, along the Pyrenees. 623 km.",
     (0.3, 43.3, 15.0), e2, f2, "Spain, along the Pyrenees")

# ---------------------------------------------------------------- cut 3: Atlantic
route = dict(ov_of("b05_jump", "route"), a=0.20, b=DUR - 0.05, reveal=3.4)
route.pop("rider", None); route.pop("ride", None); route.pop("ride_speed", None)
e3 = [{"kind": "label", "text": "ATLANTIC OCEAN", "pos": [0.5, 0.155],
       "a": 0.55, "b": DUR - 0.05, "fs": 0.72},
      route]
f3 = [{"region": "France", "col": "#EDE3C8", "a": 0.10, "b": DUR - 0.05, "alpha": 0.55, "ease": 0.9},
      {"region": "France|Guyane française", "col": "#3A6BC4", "a": 0.10, "b": DUR - 0.05,
       "alpha": 0.62, "ease": 0.9}]
beat(3, "c3_atlantic", "turn", "Cross the Atlantic, France to French Guiana.",
     (-25.0, 16.0, 118.0), e3, f3, "France to French Guiana")

# ---------------------------------------------------------------- cut 4: Guiana
m730 = dict(ov_of("b08_730", "measure", "730 km"), a=0.30, b=DUR - 0.05)
m730["pts"] = stroke(m730["pts"], 0.016)
C4 = gv2.Cam(-52.8, 3.4, 9.0)
e4 = [name({"kind": "label", "text": "Guyane française", "a": 0.15, "b": DUR - 0.05},
            C4, -52.95, 3.95, fs=0.95, pos=(0.35, 0.335)),
      name(dict(ov_of("b08_730", "label", "Brazil"), a=0.55, b=DUR - 0.05), C4, -51.45, 3.15,
           fs=0.85, pos=(0.70, 0.625)),
      dict(m730, fs=44)]
f4 = [{"region": "France|Guyane française", "col": "#3A6BC4", "a": 0.10, "b": DUR - 0.05,
       "alpha": 0.52, "ease": 0.8},
      {"region": "Brazil", "col": "#C8A97A", "a": 0.10, "b": DUR - 0.05, "alpha": 0.10, "ease": 0.9}]
beat(4, "c4_guiana", "turn", "This is French Guiana. Seven hundred and thirty kilometres.",
     (-52.8, 3.4, 9.0), e4, f4, "Seven hundred and thirty kilometres")

# ---------------------------------------------------------------- cut 5: 427 vs 303
m427 = dict(ov_of("b09_river", "measure", "427 km"), a=0.35, b=DUR - 0.05)
m427["pts"] = stroke(m427["pts"], 0.014)[:-6]      # stop short of the tripoint
m303 = dict(ov_of("b10_hills", "measure", "303 km"), a=1.90, b=DUR - 0.05)
m303["pts"] = stroke(m303["pts"], 0.014)[6:]        # start past the tripoint
e5 = [name({"kind": "label", "text": "Guyane française", "a": 0.15, "b": DUR - 0.05},
            C4, -52.95, 3.95, fs=0.9, pos=(0.34, 0.315)),
      name(dict(ov_of("b08_730", "label", "Brazil"), a=0.15, b=DUR - 0.05), C4, -51.45, 3.15,
           fs=0.8, pos=(0.71, 0.655)),
      dict(m427, fs=30), dict(m303, fs=30)]
f5 = [{"region": "France|Guyane française", "col": "#2E5AAC", "a": 0.10, "b": DUR - 0.05,
       "alpha": 0.42, "ease": 0.8},
      {"region": "Brazil", "col": "#C8A97A", "a": 0.10, "b": DUR - 0.05, "alpha": 0.08, "ease": 0.9}]
beat(5, "c5_two_legs", "turn", "Four hundred and twenty-seven of river, three hundred and three of watershed.",
     (-52.8, 3.4, 9.0), e5, f5, "River first, then the watershed")

# ---------------------------------------------------------------- cut 6: close
C6 = gv2.Cam(-52.8, 3.2, 17.5)
e6 = [name({"kind": "label", "text": "France", "a": 0.15, "b": DUR - 0.05},
            C6, -53.05, 3.95, pos=(0.60, 0.415), fs=0.9),
      name(dict(ov_of("b08_730", "label", "Brazil"), a=0.55, b=DUR - 0.05), C6, -52.0, 1.8,
           fs=0.9, pos=(0.60, 0.645)),
      dict(ov_of("b08_730", "measure", "730 km"), a=0.55, b=DUR - 0.05, fs=38,
           pts=stroke(ov_of("b08_730", "measure", "730 km")["pts"], 0.016))]
f6 = [{"region": "France|Guyane française", "col": "#F6E4BC", "a": 0.10, "b": DUR - 0.05,
       "alpha": 0.58, "ease": 0.8},
      {"region": "Brazil", "col": "#C8A97A", "a": 0.10, "b": DUR - 0.05, "alpha": 0.12, "ease": 0.9}]
beat(6, "c6_close", "payoff", "France's longest land border is with Brazil.",
     (-52.8, 3.2, 17.5), e6, f6, "France's longest border is with Brazil")

story = {
    "id": "france_brazil_lite",
    "title": "FlipCut Lite — France's longest land border (fixed camera)",
    "format": "lite-6cut",
    "total_hint": DUR * 6,
    "cam_range": "authored",
    "cam_drift": False,
    "autodirect": {"props": False, "cover": False, "gaps": False, "numbers": False, "crowds": False},
    "subjects": ["France", "Brazil", "Spain", "Germany", "France|Guyane française"],
    "projection": {"xs": 1.0},
    # a calmer plate than v5: brighter land, less olive mix, same sea teal
    "grade": {"land": [146, 142, 116], "sea": [30, 92, 111], "land_mix": 0.56},
    "cam_policy": {"long_hold_s": 6.0, "sub_gap_s": 3.0, "burst_max": 1.1, "target_dv": 2.2},
    "country_labels": False,
    "caption_fixed": True,          # halo on the type, never a dark box on the map
    "caption_fs": 60,
    "basemap": src["basemap"],
    "beats": beats,
}
(OUT / "story_v2.json").write_text(json.dumps(story, ensure_ascii=False, indent=1))

tl_beats = []
for i, b in enumerate(beats):
    t0 = i * DUR
    t1 = t0 + DUR - 0.10
    tl_beats.append({"id": b["id"], "role": b["role"], "say": b["say"], "t0": t0, "t1": t1,
                     "clauses": [{"i": 0, "say": b["say"], "cap": b["clauses"][0]["cap"],
                                  "t0": t0 + 0.08, "t1": t1 - 0.10, "words": []}]})
tl = {"total": DUR * 6, "voice": "", "speed": None, "gap_s": 0.0, "first_word_s": 0.08,
      "speech_s": DUR * 6, "words": 0, "wpm": 0, "spoken_wpm": 0, "alignment": "authored",
      "beats": tl_beats}
(OUT / "out" / "master_timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1))
print("wrote", OUT, "beats", len(beats))
for b in beats:
    print(" ", b["id"], "cam", b["cam"]["moves"], "layers", len(b["overlays"]) + len(b["plate"]["fills"]))
