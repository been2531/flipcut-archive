import json,copy
K="/workspace/wt-pair1/packages/kinetic/public/"; A="host/ep/b1-plug/"; NA="host/ep/b1-plug-fb/"
OFF=206; my=lambda y:round((OFF+y*1200)/1920,4)
t=json.load(open(K+A+"timeline.json")); t["height"]=1920
for i,c in enumerate(t["cues"]):
    p=c.get("plate")
    if p: p["src"]=p["src"].replace(A,NA); p["aspect"]=1080/1920
    for w in c.get("widgets",[]) or []:
        if "y" in w: w["y"]=my(w["y"])
        for k in w.get("keys",[]): k["y"]=my(k["y"])
        if "pts" in w: w["pts"]=[[x,my(y)] for x,y in w["pts"]]
        if w.get("kind")=="stat": w["y"]={0.357:0.33,0.5325:0.47}.get(w["y"],w["y"]) if False else w["y"]
    if c.get("endCard"):
        c.update(hostX=0.74,floorY=0.80,hostH=0.30); c["endCard"].update(countTop=0.15,floorShadowY=0.80,countScale=1.3)
        c["beats"]=[dict(b,hostH=0.29 if b.get("hostH",0.6)<0.6 else 0.30) for b in c.get("beats",[])]
# payoff stats: keep clear of caption band
for c in t["cues"]:
    st=[w for w in c.get("widgets",[]) if w.get("kind")=="stat"]
    if len(st)==2: st[0]["y"]=0.315; st[1]["y"]=0.495
json.dump(t,open(K+NA+"timeline.json","w"),ensure_ascii=False,indent=1); print("ok",t["durationInFrames"])
