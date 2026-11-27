#!/usr/bin/env python3
"""Quantitative check of the 6 Lite stills: every painted box, every pair."""
import json, os, sys
from pathlib import Path
GGT = Path("/workspace/flipcut-archive/ggt_template")
sys.path.insert(0, str(GGT / "v2core")); sys.path.insert(0, str(GGT))
os.environ["GGT_EP"] = "/workspace/work/fb_lite/ep"
import episode, comp, globe
import render_lite as R

st, tl = episode.load_raw()
rep = []
for i, (b, tb) in enumerate(zip(st["beats"], tl["beats"])):
    s1 = dict(st, beats=[b]); tb1 = dict(tb, t0=0.0, t1=tb["t1"] - tb["t0"])
    tb1["clauses"] = [dict(c, t0=max(0.0, c["t0"] - tb["t0"]), t1=c["t1"] - tb["t0"]) for c in tb["clauses"]]
    t1 = dict(tl, beats=[tb1], total=tb1["t1"])
    cam = R.HoldCam(*b["cam"]["moves"][0][1:]); t = min(tb1["t1"] - 0.15, 4.7)
    comp.set_grade(s1); comp._PLAN.clear(); comp._PLAN_FOR = None; comp.ensure_plan(s1, t1, cam)
    c = globe.resolve(s1, t1, cam.at(t), t)
    items = comp.collect(s1, t1, c, t); comp.layout(items, c, t)
    boxes = comp.painted_bounds(items, c, t)
    worst, pair = 0.0, None
    for a in range(len(boxes)):
        for d in range(a + 1, len(boxes)):
            ka, la, ba = boxes[a]; kb, lb, bd = boxes[d]
            if not ba or not bd: continue
            ix = max(0.0, min(ba[2], bd[2]) - max(ba[0], bd[0]))
            iy = max(0.0, min(ba[3], bd[3]) - max(ba[1], bd[1]))
            if ix <= 0 or iy <= 0: continue
            ov = ix * iy / min(max(1.0, (ba[2]-ba[0])*(ba[3]-ba[1])), max(1.0, (bd[2]-bd[0])*(bd[3]-bd[1])))
            if ov > worst: worst, pair = ov, (la, lb)
    cap = [bx for k, l, bx in boxes if "cap" in str(l).lower() or k == "caption"]
    rep.append({"cut": i + 1, "painted": [(l, [round(v) for v in bx]) for k, l, bx in boxes if bx],
                "worst_pair": pair, "worst": round(worst, 3)})
    print(json.dumps({"cut": i + 1, "n_painted": len(boxes), "worst": round(worst, 3), "pair": pair}, ensure_ascii=False))
Path("/workspace/work/fb_lite/stills/qc.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
