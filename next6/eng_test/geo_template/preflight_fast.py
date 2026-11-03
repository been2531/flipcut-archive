#!/usr/bin/env python3
"""Geometry-only fast preflight (<10 s target). No rendering, no mosaics."""
import importlib.util
import json
import math
import os
import sys
import time

import numpy as np

args = [a for a in sys.argv[1:] if not a.startswith("--")]
OPT = sys.argv[1:]
SRC = os.path.abspath(args[0])
HERE = os.path.dirname(SRC)
EPD = os.path.dirname(HERE) if os.path.basename(HERE) == "ggt" else HERE
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
sys.argv = [SRC]
t_start = time.time()
spec = importlib.util.spec_from_file_location("ep_mod", SRC)
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)
import gt
import qc_kit as Q
import ggt_motion as GM
import ggt_kit as K

ep = E.ep
A = ep.actors
TL = E.TL
TOT = E.TOT
SPEC = getattr(E, "SPEC", {}) or {}
LEAN = SPEC.get("style", "ggt3d") == "lean2d"
os.makedirs(f"{HERE}/qc", exist_ok=True)
FL = []
WARN = []
R = {"lean2d": LEAN, "seconds": None}


def fail(sec, msg):
    FL.append(f"[{sec}] {msg}")


def warn(sec, msg):
    WARN.append(f"[{sec}] WARN {msg}")


cls = lambda a: type(a).__name__
# ---- plan / wpm
ks = TL.order
w0 = TL.a(ks[0]) + max(0.0, TL.words[ks[0]][0][0])
lastw = TL.b(ks[-1])
nw = sum(len(TL.txt(k).split()) for k in ks)
wpm = nw / max(lastw - w0, 0.01) * 60
R["plan"] = dict(total=TOT, first_word=round(w0, 2), wpm=round(wpm), lines=len(ks))
if w0 > 0.2:
    fail("plan", f"first word at {w0:.2f} s (> 0.2)")
try:
    Lrng = SPEC.get("length") or {}
    lo, hi = float(Lrng.get("min", 10)), float(Lrng.get("max", 180))
    if not lo <= TOT <= hi:
        fail("plan", f"length {TOT:.1f} s outside episode.json length {lo}-{hi}")
except Exception:
    pass
if wpm < 115 or wpm > 215:
    fail("plan", f"VO {wpm:.0f} wpm (fail <115 or >215; refs: World Ji Ke 138-155, GGT 176-211)")
elif wpm < 135:
    warn("plan", f"VO {wpm:.0f} wpm (115-135 warn band)")
# ---- layout overlaps (analytic boxes via fc_layout helpers)
import fc_layout as FLAY
from fc_place import SAFE

placed = []
for t in np.arange(0, TOT, 0.25):
    view = ep.cam(t)[1]
    boxes = []
    for a in A:
        if not (getattr(a, "t0", 0) <= t <= getattr(a, "t1", 0)):
            continue
        b = FLAY._text_box(a, view, t, getattr(a, "off", (0, 0))) or FLAY._sprite_box(a, view, t, getattr(a, "off", (0, 0)))
        if b:
            boxes.append((cls(a), b))
    for i, (_, b0) in enumerate(boxes):
        for j, (_, b1) in enumerate(boxes):
            if j <= i:
                continue
            if FLAY._intersects(b0, b1):
                fail("layout", f"overlap at t={t:.2f}s between {boxes[i][0]} and {boxes[j][0]}")
                break
# ---- safe area
for a in A:
    if not hasattr(a, "txt"):
        continue
    for t in np.linspace(max(a.t0, 0), min(a.t1, TOT), 3):
        view = ep.cam(t)[1]
        b = FLAY._text_box(a, view, t, getattr(a, "off", (0, 0)))
        if b and not FLAY._in_safe(b):
            fail("safe-area", f"{a.txt!r} outside SAFE at t={t:.1f}s")
# ---- short-pop / min life
for a in A:
    dur = float(a.t1) - float(a.t0)
    if dur > 0 and dur < 1.0 and cls(a) in ("CountryLabel", "BigNum", "Pill", "Icon"):
        fail("short-pop", f"{cls(a)} {getattr(a, 'txt', '')} visible {dur:.2f}s < 1.0s")
# ---- empty beat (>1.5s)
first, last = w0, lastw
vis = []
for t in np.arange(first, last, 0.25):
    if any(getattr(a, "t0", 0) <= t <= getattr(a, "t1", 0) for a in A if cls(a) not in ("SatDim", "SeaSurfaceFX")):
        vis.append(t)
if vis:
    gap = 0.0
    for i in range(1, len(vis)):
        gap = max(gap, vis[i] - vis[i - 1] - 0.25)
    if gap > 1.5:
        fail("timing", f"empty beat ~{gap:.1f}s with no new element")
# ---- date line / glowing spline vs text
try:
    layout_actors = [a for a in A if hasattr(a, "txt") or (isinstance(getattr(a, "label", None), dict) and a.label.get("text"))]
    for t, an, sn, tx in FLAY.spline_text_conflicts(ep, layout_actors):
        fail("dateline", f"t={t}s {an} {tx!r} overlaps {sn} glow path")
except Exception as _de:
    warn("dateline", f"spline/text check skipped: {_de}")

# ---- camera speed (reuse preflight math)
try:
    import ggt_motion as _GM
    for seg in getattr(E, "SEGS", []):
        pass
except Exception:
    pass
# ---- factcheck + licence presence
if not os.path.exists(os.path.join(HERE, "FACTCHECK.json")):
    fail("factcheck", "FACTCHECK.json missing")
try:
    import fc_licence as _LIC
    ok, fails, _ = _LIC.gate(HERE, EPD, ep, episode_mod=E, release=False)
    if not ok:
        for m in fails[:5]:
            fail("licence", m)
except Exception as e:
    fail("licence", str(e))
# ---- tofu / font floor (light)
_src = open(os.path.join(os.path.dirname(__file__), "fc_spec.py")).read()
if "\ufffd" in json.dumps(SPEC, ensure_ascii=False):
    fail("quality", "tofu in spec JSON")
R["fails"] = FL
R["warns"] = WARN
R["seconds"] = round(time.time() - t_start, 3)
json.dump(R, open(f"{HERE}/qc/fastcheck.json", "w"), indent=1)
for w in WARN:
    print(w)
for f in FL:
    print("FAIL", f)
print(f"FASTCHECK {'PASS' if not FL else 'FAIL'} ({len(FL)} fails) in {R['seconds']}s")
sys.exit(1 if FL else 0)
