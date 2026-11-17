"""B1 'Why Korea Spent 32 Years Changing Every Plug' → HostShort timeline (video plates + widgets) + subs + clip.json. Times in seconds."""
import json, copy, os
FPS=30; W,H=1080,1200; TOT=37.0
D="/workspace/next6/eng_test/b1"; K="/workspace/wt-pair1/packages/kinetic/public/host/ep/b1-plug"; P="/workspace/wt-pair1/video/projects/b1-plug"
os.makedirs(P,exist_ok=True)
A="host/ep/b1-plug/"
fr=lambda s: round(s*FPS)
T=[0,4.03,8.76,11.72,15.02,20.27,22.70,24.48,30.07,33.40,35.00]
def vplate(n): return {"src":A+f"s{n}.mp4","video":True,"aspect":W/H,"from":{"z":1,"x":0.5,"y":0.5}}
def img(src,at,w,keys,shadow=True,until=None):
    d=dict(kind="img",src=A+src,w=w,shadow=shadow,at=at,keys=[dict(k,t=fr(k["t"])) for k in keys])
    if until is not None: d["until"]=until
    return d
shots=[]
# 1 hook globe
shots.append(dict(t=(T[0],T[1]),noHost=True,bg="B04",plate=vplate(1)))
# 2 world split
shots.append(dict(t=(T[1],T[2]),noHost=True,bg="B04",plate=vplate(2)))
# 3 Korea 1970s — flat plug drops on 'flat plugs' (10.89)
s0=T[2]; a=10.80-s0
shots.append(dict(t=(T[2],T[3]),noHost=True,bg="B04",plate=vplate(3),
  widgets=[img("flatplug.png",a,0.36,[dict(t=0,x=0.64,y=-0.25,rot=-25),dict(t=0.28,x=0.64,y=0.60,rot=6),dict(t=0.40,x=0.64,y=0.57,rot=2),dict(t=0.5,x=0.64,y=0.60,rot=4)])],
  fx=[dict(kind="shake",at=a+0.28,dur=0.25,amt=10)]))
# 4 overload: TV + iron drop on 'appliances', gauge to 135 %, fuse blows
s0=T[3]; ta=12.05-s0; tl=12.97-s0; tf=14.05-s0
shots.append(dict(t=(T[3],T[4]),noHost=True,bg="B04",plate=vplate(4),
  widgets=[img("flatplug.png",0,0.36,[dict(t=0,x=0.64,y=0.60,rot=4),dict(t=0.4,x=0.70,y=0.66,rot=10)]),
           img("tv.png",ta,0.33,[dict(t=0,x=0.30,y=-0.3,rot=-12),dict(t=0.30,x=0.30,y=0.62,rot=-4),dict(t=0.42,x=0.30,y=0.60,rot=-2),dict(t=0.5,x=0.30,y=0.62,rot=-3)]),
           img("iron.png",ta+0.35,0.30,[dict(t=0,x=0.52,y=-0.3,rot=20),dict(t=0.30,x=0.50,y=0.70,rot=-8),dict(t=0.42,x=0.50,y=0.68,rot=-6),dict(t=0.5,x=0.50,y=0.70,rot=-7)]),
           dict(kind="gauge",at=tl-0.2,x=0.30,y=0.31,size=0.42,to=1.35,label="LOAD",warn="OVERLOAD"),
           dict(kind="sparkles",at=tf,x=0.84,y=0.20,size=0.16,n=8),
           dict(kind="stampX",at=tf+0.05,x=0.30,y=0.31,size=0.30,rot=-8)],
  fx=[dict(kind="shake",at=ta+0.3,dur=0.2,amt=8),dict(kind="shake",at=tf,dur=0.4,amt=14),dict(kind="punch",at=tf,amt=0.05)]))
# 5 Samcheok 1973: worker pops on 'workers' (17.67), sparkles on 'switching' (18.37)
s0=T[4]; tw=17.62-s0; ts=18.37-s0
an=json.load(open(f"{D}/build/anchors_s5.json"))["sam_s5end"]
shots.append(dict(t=(T[4],T[5]),noHost=True,bg="B04",plate=vplate(5),
  widgets=[img("worker.png",tw,0.33,[dict(t=0,x=0.205,y=0.66,s=0.2,rot=-10),dict(t=0.25,x=0.205,y=0.58,s=1.05,rot=3),dict(t=0.4,x=0.205,y=0.585,s=1.0,rot=0),
                                       dict(t=1.0,x=0.205,y=0.575,s=1.0,rot=1),dict(t=1.6,x=0.205,y=0.585,s=1.0,rot=-1),dict(t=2.4,x=0.205,y=0.575,s=1.0,rot=1)]),
           dict(kind="sparkles",at=ts,x=an[0],y=an[1],size=0.14,n=8),
           dict(kind="ripple",at=ts,x=an[0],y=an[1],size=0.10,n=3,gap=5,color="#FFD34D")]))
# 6 house by house
shots.append(dict(t=(T[5],T[6]),noHost=True,bg="B04",plate=vplate(6),widgets=[dict(kind="sparkles",at=1.9,x=0.5,y=0.18,size=0.2,n=8)]))
# 7 flat → round: flat plug shrinks away, round plug clicks into the Korean socket on 'round' (23.67); doran box bounces out
s0=T[6]; tr=23.62-s0
shots.append(dict(t=(T[6],T[7]),noHost=True,bg="B04",plate=vplate(7),
  widgets=[img("flatplug.png",0,0.34,[dict(t=0,x=0.27,y=0.55,rot=-6),dict(t=0.55,x=0.27,y=0.55,rot=-6),dict(t=0.80,x=0.27,y=0.55,rot=10,s=0.0)]),
           dict(kind="stampX",at=0.45,x=0.27,y=0.55,size=0.30,rot=-8,until=fr(0.8)),
           dict(kind="socket",at=0,x=0.72,y=0.55,size=0.36,plugAt=tr),
           dict(kind="sparkles",at=tr+0.05,x=0.72,y=0.55,size=0.18,n=8),
           img("doran.png",0.15,0.26,[dict(t=0,x=0.30,y=1.25,rot=0),dict(t=0.25,x=0.42,y=0.86,rot=-8),dict(t=0.5,x=0.55,y=0.93,rot=8),dict(t=0.75,x=0.70,y=0.86,rot=18),dict(t=1.1,x=1.35,y=1.10,rot=40)])],
  fx=[dict(kind="punch",at=tr+0.03,amt=0.05,ox=0.72,oy=0.55)]))
# 8 payoff: 2× / 75 % (word times 25.33, 27.59)
s0=T[7]
shots.append(dict(t=(T[7],T[8]),noHost=True,bg="B04",plate=vplate(8),
  widgets=[dict(kind="stat",at=25.30-s0,x=0.5,y=0.40,value=2,suffix="×",label="POWER, SAME WIRES",size=160,ring=False),
           dict(kind="stat",at=27.55-s0,x=0.5,y=0.68,value=75,suffix="%",label="LESS POWER LOSS",size=160,ring=False),
           dict(kind="sparkles",at=25.9-s0,x=0.62,y=0.36,size=0.14,n=7),dict(kind="sparkles",at=28.2-s0,x=0.62,y=0.58,size=0.14,n=7)],
  fx=[dict(kind="punch",at=25.33-s0,amt=0.03),dict(kind="punch",at=27.6-s0,amt=0.03)]))
# 9 a few refused
shots.append(dict(t=(T[8],T[9]),noHost=True,bg="B04",plate=vplate(9)))
# 10 back to globe
shots.append(dict(t=(T[9],T[10]),noHost=True,bg="B04",plate=vplate(10)))
# END fixed end-card (EN), presses at +0.2/+0.7/+1.2; band-aid count carried from the last bear episode (multitap: 1)
pr=[fr(0.2),fr(0.7),fr(1.2)]
beats=[]
for p in pr: beats+= [dict(at=(p-1)/FPS,hostH=0.585),dict(at=(p+3)/FPS,hostH=0.6)]
BAND=1
shots.append(dict(t=(T[10],TOT),bg="B04",pose="P04",flip=True,hostX=0.80,floorY=0.965,hostH=0.6,bandaids=BAND,endCard=dict(bandaids=BAND,presses=pr,lang="en"),beats=beats))
def conv(c):
    c=copy.deepcopy(c); t0,t1=c.pop("t"); c["start"],c["end"]=fr(t0),fr(t1); c["cut"]=True
    for k in ("beats","emotes","fx","widgets","props"):
        for e in c.get(k,[]):
            for kk in ("at","dur"):
                if kk in e and isinstance(e[kk],float) or (kk in e and isinstance(e[kk],int) and kk=="at"): e[kk]=fr(e[kk])
            if k=="widgets" and "plugAt" in e: e["plugAt"]=fr(e["plugAt"])
    if c.get("noHost"): c.setdefault("pose","P01")
    return c
cues=[conv(s) for s in shots]
N=fr(TOT)
json.dump({"fps":FPS,"frames":N,"values":[0.0]*N},open(f"{K}/envelope.json","w"))
tl={"fps":FPS,"width":W,"height":H,"durationInFrames":N,"envelope":A+"envelope.json","label":None,"seed":12,"mouth":False,"cuts":True,"loopWhip":10,"cues":cues}
json.dump(tl,open(f"{K}/timeline.json","w"),ensure_ascii=False,indent=1)
SUBS=[(0.30,1.04,"This country rewired"),
 (1.06,2.60,"[[17 million homes]]."),
 (2.73,4.03,"It took [[32 years]]."),
 (4.08,5.32,"Most of the world runs on"),
 (5.34,6.95,"[[220 volts]] or more."),
 (7.00,7.84,"The [[US and Japan]]"),
 (7.86,8.76,"stayed lower."),
 (8.81,10.65,"Korea was a [[110]] country too,"),
 (10.70,11.72,"with [[flat plugs]]."),
 (11.77,12.60,"But new appliances"),
 (12.63,13.75,"made [[lights flicker]]"),
 (13.77,15.02,"and [[fuses blow]]."),
 (15.07,16.60,"In [[1973]],"),
 (16.65,17.62,"in [[Samcheok]],"),
 (17.67,18.75,"workers began switching"),
 (18.77,20.27,"homes to [[220]]."),
 (20.32,20.96,"House by house,"),
 (20.98,22.70,"until [[2005]]."),
 (22.81,23.65,"Flat plugs became"),
 (23.67,24.48,"[[round ones]]."),
 (24.53,25.30,"The payoff?"),
 (25.33,26.03,"[[Twice the power]]"),
 (26.05,27.15,"through the same wires,"),
 (27.17,30.05,"and [[75% less loss]]."),
 (30.12,31.95,"Almost every home switched."),
 (32.00,33.40,"A few simply [[refused]]."),
 (33.45,34.95,"So... what's in [[your wall]]?")]
json.dump([dict(start=a,end=b,text=t) for a,b,t in SUBS],open(f"{P}/b1-plug-tall.subs.json","w"),ensure_ascii=False,indent=1)
clip=json.load(open("/workspace/wt-pair1/video/projects/a1-wall/a1-wall-tall.clip.json"))
clip.update({"slug":"b1-plug-tall","title":"Why Korea Spent 32 Years Changing Every Plug","source":"../../refs/b1-plug/b1-plug-tall-work.mp4",
  "segment":{"start":0,"end":TOT},"subtitles":"b1-plug-tall.subs.json","endCta":False,"loopEnd":False,"doNotUpload":True,
  "audioNote":"EN B1 220V conversion map episode (build: next6/eng_test/b1/build_b1.sh)"})
clip["titleBar"]={"title":"Why Korea Spent 32 Years\nChanging Every Plug","start":1.0,"end":T[10]}
clip["credit"]={"text":"Sources: KEPCO · KBS 2005 · EPNews · US DOE/DOC · Map: Natural Earth, NASA","position":"bottom-right","start":1.0,"seconds":T[10]-1.0}
clip.pop("sourceLine",None); clip.setdefault("style",{})["hostLayout"]=True
clip["upload"]={"title":"Why Korea Spent 32 Years Changing Every Plug 🤔","description":"see next6/eng_test/b1/meta.json","tags":["shorts"],"category":"Education","madeForKids":False,"visibility":"private"}
json.dump(clip,open(f"{P}/b1-plug-tall.clip.json","w"),ensure_ascii=False,indent=2)
print("ok",len(cues),"cues",N,"frames")
