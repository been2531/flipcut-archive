#!/usr/bin/env python3
"""Merge <slug>.subs.json cue times + a pose/bg plan (YAML or JSON) into HostShort timeline.json.
usage: host_timeline.py SUBS.json PLAN.yaml OUT.json
PLAN: {episode: <slug>, envelope: host/ep/<slug>/envelope.json, label?: ..., seed?: int, mouth?: bool, bandaid?: png,
       cues: [ {full: host/ep/<slug>/E0.png, cam: punch}
             | {pose?: P02, role?: hook|warning|wrong|right|number|tip|cta|sleep|neutral, bg: B04,
                prop?: host/ep/<slug>/E1.png, propSlot?: hand|side|center, flip?: bool, cam?: in|out|panl|panr|punch,
                bandaids?: 0..5, bandaidAt?: frames, dim?: 0..1} ... ]}
Exactly one plan entry per subtitle cue (10).
- 반창곰 library (manifest.json "character": "bancheonggom"): 12 poses P01..P12. A cue with `role` and no `pose` gets the
  first pose from manifest.roles[role] that is not used twice yet and differs from the previous cue's pose.
- `bandaids` (extra band-aids on the head, 0..5) is carried forward from the previous cue when omitted; a rise animates in.
Validates: pose used <=2x per episode, pose/bg/role ids exist in the manifest, bandaids within 0..overlay.maxExtra."""
import json, sys, collections, os
subs=json.load(open(sys.argv[1])); p=sys.argv[2]
plan=__import__("yaml").safe_load(open(p)) if p.endswith((".yaml",".yml")) else json.load(open(p))
FPS=30; cues=[dict(c) for c in plan["cues"]]
if len(cues)!=len(subs): sys.exit(f"plan has {len(cues)} cues, subs has {len(subs)}")
mf=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"../../../wt-pair1/packages/kinetic/public/host/manifest.json")))
roles=mf.get("roles",{}); maxb=mf.get("overlay",{}).get("maxExtra",5)
cnt=collections.Counter(c.get("pose") for c in cues if c.get("pose")); prev=None; b=0
for i,c in enumerate(cues):
    if c.get("full"): prev=None; continue
    if not c.get("pose") and c.get("role"):
        if c["role"] not in roles: sys.exit(f"cue {i}: unknown role {c['role']} (have {sorted(roles)})")
        pick=[k for k in roles[c["role"]] if cnt[k]<2 and k!=prev] or [k for k in roles[c["role"]] if cnt[k]<2]
        if not pick: sys.exit(f"cue {i}: every default pose for role {c['role']} already used twice")
        c["pose"]=pick[0]; cnt[pick[0]]+=1
    if not c.get("pose"): sys.exit(f"cue {i}: needs pose or role")
    if c["pose"] not in mf["poses"]: sys.exit(f"cue {i}: unknown pose {c['pose']} (library has {', '.join(mf['poses'])})")
    if c.get("bg") and c["bg"] not in mf["bgs"]: sys.exit(f"cue {i}: unknown bg {c['bg']}")
    if "bandaids" in c: b=int(c["bandaids"])
    if not 0<=b<=maxb: sys.exit(f"cue {i}: bandaids {b} outside 0..{maxb}")
    if b: c["bandaids"]=b
    prev=c["pose"]
bad=[k for k,v in cnt.items() if v>2]
if bad: sys.exit(f"pose used more than twice: {bad}")
ph=[k for k in cnt if mf["poses"][k].get("placeholder",True)]+[c["bg"] for c in cues if c.get("bg") and mf["bgs"][c["bg"]].get("placeholder",True)]
if ph: print("warning: placeholder art in this timeline:",sorted(set(ph)),file=sys.stderr)
end=round(subs[-1]["end"]*FPS)
out={"fps":FPS,"width":1080,"height":1200,"durationInFrames":end,"envelope":plan.get("envelope"),
     "label":plan.get("label"),"seed":plan.get("seed",7),"mouth":bool(plan.get("mouth",False)),
     "cues":[dict(c,start=round(s["start"]*FPS),end=round(s["end"]*FPS)) for s,c in zip(subs,cues)]}
if plan.get("bandaid"): out["bandaid"]=plan["bandaid"]
json.dump(out,open(sys.argv[3],"w"),ensure_ascii=False,indent=1)
print("timeline",len(out["cues"]),"cues",end,"frames | poses",[c.get("pose","E0") for c in cues],"| bandaids",[c.get("bandaids",0) for c in cues],"->",sys.argv[3])
