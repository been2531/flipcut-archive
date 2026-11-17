import json,copy,sys
K="/workspace/wt-pair1/packages/kinetic/public/"
def badge(at):
    x,y=0.155,0.165
    return dict(kind="img",src="host/ep/loop/badge1.png",w=0.24,at=at,keys=[dict(t=0,x=x,y=y,s=0.3,rot=-4),dict(t=6,x=x,y=y,s=1.08,rot=2),dict(t=9,x=x,y=y,s=1.0,rot=0)])
# A1
t=json.load(open(K+"host/ep/a1-wall/timeline_fb.json")); c=t["cues"]
assert c[-1].get("endCard"); c.pop()
END=868; LS=832; c[-1]["end"]=LS
p0=c[0]["plate"]
c.append(dict(start=LS,end=END,cut=True,noHost=True,pose="P01",bg=c[0].get("bg","B04"),plate=dict(src=p0["src"],aspect=p0["aspect"],**{"from":dict(p0["to"]),"to":dict(p0["from"])}),widgets=[badge(4)]))
t["durationInFrames"]=END
json.dump(t,open(K+"host/ep/a1-wall/timeline_loop.json","w"),indent=1)
# B1
t=json.load(open(K+"host/ep/b1-plug-fb/timeline.json")); c=t["cues"]
assert c[-1].get("endCard"); c.pop()
END=1097; c[-1]["end"]=END; c[-1].setdefault("widgets",[]).append(badge(1050-1002+6))
t["durationInFrames"]=END
json.dump(t,open(K+"host/ep/b1-plug-fb/timeline_loop.json","w"),indent=1)
print("ok")
