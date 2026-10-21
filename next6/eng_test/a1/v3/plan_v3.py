"""A1 v3 narration-only → HostShort timeline_v2 + subs + clip.json + envelope. Times in seconds."""
import json, copy, os
FPS=30; W,H=1080,1200
D="/workspace/next6/eng_test/a1"; K="/workspace/wt-pair1/packages/kinetic/public/host/ep/a1-wall"; P="/workspace/wt-pair1/video/projects/a1-wall-v3"
os.makedirs(P,exist_ok=True); A="host/ep/a1-wall/"
fr=lambda s: round(s*FPS)
WD=json.load(open(f"{D}/v2/tts/words.json"))
SH=0.375  # N6/N7 pushed later so the washer clearly slides out first
MAIN=27.95; END=2.0; TOT=MAIN+END
def plate(src,z0=1.0,z1=None,x=0.5,y=0.5,x1=None,y1=None):
    p={"src":A+src,"aspect":W/H,"from":{"z":z0,"x":x,"y":y}}
    if z1: p["to"]={"z":z1,"x":x1 if x1 is not None else x,"y":y1 if y1 is not None else y}
    return p
BL="wall_blank.jpg"; WASH=A+"washer_night.png"
SIGN=lambda at,pop=True: dict(kind="img",src=A+"sign.png",w=0.24,shadow=True,at=at,keys=([dict(t=0,x=0.865,y=0.62,s=0.2,rot=-6),dict(t=fr(0.25),x=0.865,y=0.62,s=1.0,rot=-3)] if pop else [dict(t=0,x=0.865,y=0.62,s=1.0,rot=-3)]))
xs=json.load(open(f"{D}/gfx_anchors.json")); cx,cy=xs["xs"]["concrete"]; gx,gy=xs["xs"]["gypsum"]; fp=xs["fp"]
shots=[]
# S1a 0–1.95 push-in on the blank partition from frame 1 (narration starts at 0.0)
shots.append(dict(t=(0.0,1.95),noHost=True,bg="B04",plate=plate(BL,1.0,1.45,0.5,0.5,0.85,0.55),
    fx=[dict(kind="punch",at=0.0,amt=0.05,ox=0.85,oy=0.55)]))
# S1b 1.95–2.65 KICK impact: cracked plate at the same framing
shots.append(dict(t=(1.95,2.65),noHost=True,bg="B04",plate=plate("wall_crack.jpg",1.45,1.48,0.85,0.55,0.85,0.55),
    widgets=[dict(kind="ripple",at=0.0,x=0.82,y=0.60,size=0.22,n=3,gap=3,color="#FFFFFF"),dict(kind="smoke",at=0.0,x=0.82,y=0.64,size=0.14,dur=0.7,puff=True)],
    fx=[dict(kind="flash",at=0.0,dur=0.1),dict(kind="punch",at=0.0,amt=0.08),dict(kind="shake",at=0.0,dur=0.35,amt=16)]))
# S2 2.65–7.05 cross-section: not concrete / thin gypsum board
shots.append(dict(t=(2.65,7.05),noHost=True,bg="B04",plate=plate("xsection.png",1.0,1.05),
    widgets=[dict(kind="stampX",at=0.35,x=cx,y=cy,size=0.42,rot=-8),
             dict(kind="check",at=1.75,x=gx+0.15,y=gy-0.05,size=0.16),
             dict(kind="ripple",at=1.75,x=gx,y=gy,size=0.16,n=3,gap=5,color="#FAEC8C")],
    fx=[dict(kind="shake",at=0.4,dur=0.3,amt=10)]))
# S3 7.05–12.75 law card: requires it (breakable wall) / or an escape space / four floors and up
shots.append(dict(t=(7.05,12.75),noHost=True,bg="B04",plate=plate("lawcard.png",1.0,1.06,0.5,0.5,0.55,0.55),
    widgets=[dict(kind="check",at=1.2,x=0.93,y=0.735,size=0.12),dict(kind="sparkles",at=1.25,x=0.66,y=0.68,size=0.16,n=8),
             dict(kind="ripple",at=1.95,x=0.66,y=0.467,size=0.2,n=2,gap=6,color="#9FB4FF"),
             dict(kind="sparkles",at=3.8,x=0.36,y=0.40,size=0.14,n=7)],
    fx=[dict(kind="punch",at=1.2,amt=0.05,ox=0.66,oy=0.68),dict(kind="punch",at=1.95,amt=0.04,ox=0.66,oy=0.47),dict(kind="punch",at=3.8,amt=0.04,ox=0.36,oy=0.40)]))
# S4 12.75–17.15 floor plan: fire blocks the front door → kick through to the neighbor
shots.append(dict(t=(12.75,17.15),noHost=True,bg="B04",plate=plate("floorplan.png",1.0,1.04),
    widgets=[dict(kind="smoke",at=0.0,x=fp["door"][0],y=fp["door"][1]+0.02,size=0.10,dur=1.6),
             dict(kind="stampX",at=1.3,x=fp["door"][0],y=fp["door"][1]+0.03,size=0.22,rot=-6),
             dict(kind="path",at=2.15,dur=1.4,pts=[[0.27,0.27],[0.14,0.36],[0.135,0.60],[0.30,0.735],[0.685,0.733],[0.74,0.575]],color="#2BD46B",width=1.0),
             dict(kind="ripple",at=2.9,x=fp["partition"][0],y=fp["partition"][1],size=0.12,n=3,gap=4,color="#FAEC8C")],
    fx=[dict(kind="shake",at=1.35,dur=0.25,amt=8),dict(kind="shake",at=2.95,dur=0.3,amt=12)]))
# R1 17.15–18.35 bear reaction "The problem?"
shots.append(dict(t=(17.15,18.35),bg="B04",plate=plate(BL),cam="hold",pose="P06",hostX=0.40,floorY=0.97,hostH=0.50,
    emotes=[dict(kind="sweat",at=0.35)]))
# S5 18.35–21.55 washer + boxes slide in front of the wall
shots.append(dict(t=(18.35,21.95),noHost=True,bg="B04",plate=plate(BL,1.0,1.04,0.5,0.5,0.56,0.52),
    widgets=[dict(kind="img",src=WASH,w=0.56,shadow=True,at=0.15,keys=[dict(t=0,x=-0.45,y=0.79),dict(t=fr(0.5),x=0.76,y=0.79),
                  dict(t=fr(2.8),x=0.76,y=0.79),dict(t=fr(2.88),x=0.73,y=0.79,rot=-2),dict(t=fr(3.4),x=1.55,y=0.81,rot=10)]),
             dict(kind="stampX",at=2.2,x=0.76,y=0.80,size=0.40,rot=-8,until=fr(3.0)),
             dict(kind="img",src="host/ep/multitap/paw.png",w=0.36,shadow=True,at=2.7,keys=[dict(t=0,x=-0.25,y=0.95,rot=40),dict(t=fr(0.25),x=0.27,y=0.86,rot=45),dict(t=fr(0.5),x=0.38,y=0.86,rot=45),dict(t=fr(0.75),x=-0.25,y=0.95,rot=40)])],
    fx=[dict(kind="shake",at=0.65,dur=0.25,amt=10),dict(kind="shake",at=2.25,dur=0.3,amt=12),dict(kind="punch",at=2.98,amt=0.04,ox=0.7,oy=0.8)]))
# S6 21.55–25.0 cleared; paw knocks twice, hollow ripples
PX,PY=0.705,1.05; KN=(0.225,0.525)
pk=[dict(t=0,x=PX-0.25,y=PY+0.25,rot=4)]
for kt in KN: pk+=[dict(t=fr(kt)-2,x=PX-0.035,y=PY+0.01,rot=2),dict(t=fr(kt),x=PX,y=PY,rot=0),dict(t=fr(kt)+3,x=PX-0.04,y=PY+0.012,rot=2)]
pk+=[dict(t=fr(1.9),x=PX-0.05,y=PY+0.02,rot=3),dict(t=fr(2.4),x=PX-0.35,y=PY+0.30,rot=6)]
shots.append(dict(t=(21.95,25.0+SH),noHost=True,bg="B04",plate=plate(BL),
    widgets=[
             dict(kind="img",src="host/ep/multitap/paw.png",w=0.42,shadow=True,at=0,keys=pk),
             *[dict(kind="ripple",at=k,x=0.84,y=0.86,size=0.12,n=2,gap=4) for k in KN],
             dict(kind="ripple",at=1.75,x=0.86,y=0.55,size=0.2,n=3,gap=5,color="#FAEC8C")],
    fx=[dict(kind="shake",at=k,dur=0.12,amt=5) for k in KN]))
# S7 25.0–26.1 the sign pops on the wall
shots.append(dict(t=(25.0+SH,26.1+SH),noHost=True,bg="B04",plate=plate(BL,1.0,1.05,0.5,0.5,0.62,0.52),
    widgets=[SIGN(0.5),dict(kind="sparkles",at=0.65,x=0.865,y=0.62,size=0.16,n=7)]))
# R2 26.1–27.4 bear thumbs up: keep it clear
shots.append(dict(t=(26.1+SH,MAIN),bg="B04",plate=plate(BL),cam="hold",pose="P11",hostX=0.38,floorY=0.97,hostH=0.50,
    beats=[dict(at=0.4,pose="P03")],widgets=[SIGN(0,False),dict(kind="check",at=0.5,x=0.70,y=0.70,size=0.15)]))
# END 27.4–29.4 end-card; band-aid count carried over from 8nT7tqiR0Jo (bear_ep_v3_2 end-card shows × 1)
BAND=1; pr=[fr(0.2),fr(0.7),fr(1.2)]; beats=[]
for p in pr: beats+=[dict(at=(p-1)/FPS,hostH=0.585),dict(at=(p+3)/FPS,hostH=0.6)]
shots.append(dict(t=(MAIN,TOT),bg="B04",pose="P04",flip=True,hostX=0.80,floorY=0.965,hostH=0.6,bandaids=BAND,endCard=dict(bandaids=BAND,presses=pr,lang="en",countScale=1.3),beats=beats))
def conv(c):
    c=copy.deepcopy(c); t0,t1=c.pop("t"); c["start"],c["end"]=fr(t0),fr(t1); c["cut"]=True
    for k in ("beats","emotes","fx","widgets"):
        for e in c.get(k,[]):
            for kk in ("at","dur"):
                if kk in e and not (kk=="dur" and k not in ("fx","widgets")): e[kk]=fr(e[kk])
    if c.get("noHost"): c.setdefault("pose","P01")
    return c
cues=[conv(s) for s in shots]
# flat envelope (no bear lines): gentle idle
json.dump({"fps":FPS,"frames":fr(TOT),"values":[0.0]*fr(TOT)},open(f"{K}/envelope_v3.json","w"))
tl={"fps":FPS,"width":W,"height":H,"durationInFrames":fr(TOT),"envelope":A+"envelope_v3.json","label":None,"seed":11,"mouth":False,"cuts":True,"loopWhip":10,"cues":cues}
json.dump(tl,open(f"{K}/timeline_v3.json","w"),ensure_ascii=False,indent=1)
bear=sum(b-a for s in shots if not s.get("noHost") for a,b in [s["t"]])
print("total %.1fs, bear on screen %.1fs = %.0f%% (+paw 2.4s)"%(TOT,bear,bear/TOT*100))
# captions: exact narration words, chunked
subs=[(0.0,1.2,"In Korea, this wall"),(1.2,2.65,"is made to be [[kicked]]."),
 (2.65,4.0,"It's [[not concrete]]."),(4.0,5.1,"It's thin [[gypsum board]],"),(5.1,7.05,"between two balconies."),
 (7.05,8.85,"Korean law [[requires it]],"),(8.85,9.9,"or an [[escape space]],"),(9.9,10.85,"in apartments"),(10.85,12.75,"[[four floors and up]]."),
 (12.75,13.55,"If fire blocks"),(13.55,14.7,"your [[front door]],"),(14.7,15.6,"you [[kick through it]]"),(15.6,17.27,"to your neighbor's side."),
 (17.27,18.35,"The problem?"),(18.35,19.25,"People [[block it]]"),(19.25,20.3,"with [[washing machines]]"),(20.3,21.6+SH,"and [[boxes]]."),
 (21.6+SH,22.75+SH,"So [[knock]] on it."),(22.75+SH,24.0+SH,"If it sounds [[hollow]],"),(24.0+SH,25.0+SH,"that's the one."),
 (25.0+SH,25.9+SH,"Look for the [[sign]],"),(25.9+SH,27.4+SH,"and [[keep it clear]].")]
json.dump([{"start":a,"end":b,"text":t} for a,b,t in subs],open(f"{P}/a1-wall-v3-tall.subs.json","w"),ensure_ascii=False,indent=1)
clip=json.load(open("/workspace/wt-pair1/video/projects/a1-wall/a1-wall-tall.clip.json")); clip.setdefault("style",{})["creditFontSize"]=30
clip.update({"slug":"a1-wall-v3-tall","source":"../../refs/a1-wall/a1-wall-v3-tall-work.mp4","segment":{"start":0,"end":TOT},
  "subtitles":"a1-wall-v3-tall.subs.json","doNotUpload":True,"doNotUploadReason":"EN A1 v3 build for review — upload only after user approval",
  "audioNote":"EN A1 v3 narration-only (build: next6/eng_test/a1/v3/build_v3.sh)"})
clip["titleBar"]={"title":"In Korea, This Wall\nIs Made To Be Kicked","start":0.0,"end":MAIN}
clip["credit"]={"text":"Source: Korea Building Act Decree Art. 46 · Gyeongnam Fire HQ · Busan Fire HQ","position":"bottom-right","start":0.0,"seconds":MAIN}
json.dump(clip,open(f"{P}/a1-wall-v3-tall.clip.json","w"),ensure_ascii=False,indent=2)
json.dump({k:round(v["at"]+(SH if k in ("N6","N7") else 0),3) for k,v in WD.items()},open(f"{D}/v3/place.json","w"))
print("ok",len(cues))
