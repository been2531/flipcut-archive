#!/usr/bin/env python3
"""Merge <slug>.subs.json cue times + a pose/bg plan (YAML or JSON) into HostShort timeline.json.
usage: host_timeline.py SUBS.json PLAN.yaml OUT.json
PLAN: {episode: <slug>, envelope: host/ep/<slug>/envelope.json, label?: ..., seed?: int, mouth?: bool, loopEnd?: bool,
       cues: [ {full: host/ep/<slug>/E0.png, cam: punch} | {pose: P02, bg: B10, prop?: host/ep/<slug>/E1.png, propSlot?: hand|side|center, flip?: bool, cam?: in|out|panl|panr|punch} ... ]}
Exactly one plan entry per subtitle cue (10). Validates: pose used <=2x per episode, pose/bg ids exist in the manifest."""
import json, sys, collections, os
subs=json.load(open(sys.argv[1])); p=sys.argv[2]
plan=__import__("yaml").safe_load(open(p)) if p.endswith((".yaml",".yml")) else json.load(open(p))
FPS=30; cues=plan["cues"]
if len(cues)!=len(subs): sys.exit(f"plan has {len(cues)} cues, subs has {len(subs)}")
mf=json.load(open(os.path.join(os.path.dirname(__file__),"../../../wt-pair1/packages/kinetic/public/host/manifest.json")))
cnt=collections.Counter(c.get("pose") for c in cues if c.get("pose"))
bad=[k for k,v in cnt.items() if v>2]
if bad: sys.exit(f"pose used more than twice: {bad}")
for c in cues:
    if c.get("pose") and c["pose"] not in mf["poses"]: sys.exit(f"unknown pose {c['pose']}")
    if c.get("bg") and c["bg"] not in mf["bgs"]: sys.exit(f"unknown bg {c['bg']}")
end=round(subs[-1]["end"]*FPS)
out={"fps":FPS,"width":1080,"height":1200,"durationInFrames":end,"envelope":plan.get("envelope"),
     "label":plan.get("label"),"seed":plan.get("seed",7),"mouth":bool(plan.get("mouth",False)),
     "cues":[dict(c,start=round(s["start"]*FPS),end=round(s["end"]*FPS)) for s,c in zip(subs,cues)]}
json.dump(out,open(sys.argv[3],"w"),ensure_ascii=False,indent=1); print("timeline",len(out["cues"]),"cues",end,"frames ->",sys.argv[3])
