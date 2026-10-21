"""A1 'In Korea, This Wall Is Made To Be Kicked' → HostShort timeline + subs + clip.json + envelope. Times in seconds."""
import json, copy, numpy as np, soundfile as sf, subprocess, os
FPS=30; W,H=1080,1200; TOT=32.5
D="/workspace/next6/eng_test/a1"; K="/workspace/wt-pair1/packages/kinetic/public/host/ep/a1-wall"; P="/workspace/wt-pair1/video/projects/a1-wall"
os.makedirs(P,exist_ok=True)
A="host/ep/a1-wall/"
fr=lambda s: round(s*FPS)
lines=json.load(open(f"{D}/tts/lines.json"))
# line placement (absolute start of the wav file)
PLACE={"L01":0.05,"L02":2.05,"L03":3.70,"L04":7.10,"L05":11.10,"L06":12.75,"L07":20.40,"L07b":23.62,"L08":24.50,"L08b":25.62,"L09":27.10,"L10":29.40}
def load48(i):
    p=f"{D}/tts/{i}.wav"; o=f"{D}/tts/{i}_48k.wav"
    if not os.path.exists(o): subprocess.run(["ffmpeg","-v","error","-y","-i",p,"-ar","48000","-ac","1",o],check=True)
    x,_=sf.read(o); return x
def flaps(i):
    """mouth-open intervals (abs seconds) from the line's energy"""
    x=load48(i); sr=48000; hop=int(sr/FPS); n=len(x)//hop
    e=np.array([np.sqrt(np.mean(x[k*hop:(k+1)*hop]**2)) for k in range(n)]); e=e/e.max()
    op=e>0.28
    # alternate open/close at least every 3 frames inside long voiced runs for a chattier flap
    segs=[];k=0
    while k<n:
        if op[k]:
            j=k
            while j<n and op[j]: j+=1
            s=k
            while s<j:
                L=min(4,j-s); segs.append((s,s+L)); s+=L+2
            k=j
        else: k+=1
    t0=PLACE[i]; return [(t0+a/FPS,t0+b/FPS) for a,b in segs]
def plate(src,z0=1.0,z1=None,x=0.5,y=0.5,x1=None,y1=None):
    p={"src":A+src,"aspect":W/H,"from":{"z":z0,"x":x,"y":y}}
    if z1: p["to"]={"z":z1,"x":x1 if x1 is not None else x,"y":y1 if y1 is not None else y}
    return p
def face(src,t0,t1,shot0):
    return dict(kind="img",src=A+src,w=1.0,shadow=False,at=t0-shot0,until=t1-shot0,keys=[dict(t=0,x=0.5,y=0.5)])
def talk(line,shot0,openf="wall_shout.jpg"):
    return [face(openf,a,b,shot0) for a,b in flaps(line)]
FX,FY=952/W,500/H   # Wally face centre
WASH=A+"washer_night.png"
shots=[]
# 1 0.0–2.0 Wally intro: smoke from the door, wall shouts. frame 0: face already there, no text.
s0=0.0
shots.append(dict(t=(0.0,2.0),noHost=True,bg="B04",plate=plate("wall_talkc.jpg"),
    widgets=[*[dict(kind="smoke",at=a,x=x,y=y,size=sz,dur=2.2) for a,x,y,sz in [(0,0.18,0.42,0.16),(0.0,0.30,0.30,0.12),(0.5,0.22,0.55,0.14)]],
             *talk("L01",s0)],
    fx=[dict(kind="punch",at=0.08,amt=0.06,ox=FX,oy=FY),dict(kind="shake",at=0.75,dur=0.25,amt=8)]))
# 2 2.0–3.6 bear jolts (P02)
shots.append(dict(t=(2.0,3.6),bg="B04",plate=plate("wall_grin.jpg"),cam="hold",pose="P01",hostX=0.40,floorY=0.97,hostH=0.50,
    beats=[dict(at=0.06,pose="P02",hostH=0.53)],
    emotes=[dict(kind="bang",at=0.1),dict(kind="sweat",at=0.6)],
    fx=[dict(kind="punch",at=0.06,amt=0.10),dict(kind="shake",at=0.06,dur=0.3,amt=12)]))
# 3 3.6–7.0 cross-section
xs=json.load(open(f"{D}/gfx_anchors.json"))
cx,cy=xs["xs"]["concrete"]; gx,gy=xs["xs"]["gypsum"]
shots.append(dict(t=(3.6,7.0),noHost=True,bg="B04",plate=plate("xsection.png",1.0,1.05),
    widgets=[dict(kind="stampX",at=0.75,x=cx,y=cy,size=0.42,rot=-8),
             dict(kind="ripple",at=1.75,x=gx,y=gy,size=0.16,n=3,gap=5,color="#FAEC8C"),
             dict(kind="check",at=2.2,x=gx,y=gy-0.32,size=0.18)],
    fx=[dict(kind="shake",at=0.8,dur=0.3,amt=10)]))
# 4 7.0–11.0 floor plan: fire at the door → X → green route through the balcony partition
fp=xs["fp"]
shots.append(dict(t=(7.0,11.0),noHost=True,bg="B04",plate=plate("floorplan.png",1.0,1.04),
    widgets=[dict(kind="stampX",at=0.75,x=fp["door"][0],y=fp["door"][1]+0.03,size=0.26,rot=-6),
             dict(kind="path",at=1.4,dur=1.5,pts=fp["path"],color="#2BD46B",width=1.0),
             dict(kind="ripple",at=2.35,x=fp["partition"][0],y=fp["partition"][1],size=0.12,n=3,gap=4,color="#FAEC8C")],
    fx=[dict(kind="shake",at=0.8,dur=0.25,amt=8),dict(kind="shake",at=2.4,dur=0.3,amt=10)]))
# 5 11.0–13.2 bear wonders (P06 → P07)
shots.append(dict(t=(11.0,13.2),bg="B04",plate=plate("wall_grin.jpg"),cam="hold",pose="P06",hostX=0.40,floorY=0.97,hostH=0.50,
    beats=[dict(at=1.0,pose="P07")],emotes=[dict(kind="sweat",at=1.1)]))
# 6 13.2–20.3 law card (narrator)
lc=json.load(open(f"{D}/gfx_anchors.json"))["lc"]
shots.append(dict(t=(13.2,20.3),noHost=True,bg="B04",plate=plate("lawcard.png",1.0,1.06,0.5,0.5,0.55,0.55),
    widgets=[dict(kind="sparkles",at=1.2,x=0.36,y=0.40,size=0.14,n=7),
             dict(kind="ripple",at=2.6,x=0.66,y=0.467,size=0.2,n=2,gap=6,color="#9FB4FF"),
             dict(kind="check",at=4.9,x=0.86,y=0.62,size=0.15),
             dict(kind="sparkles",at=5.0,x=0.66,y=0.68,size=0.16,n=8)],
    fx=[dict(kind="punch",at=2.6,amt=0.04,ox=0.66,oy=0.47),dict(kind="punch",at=4.9,amt=0.05,ox=0.66,oy=0.68)]))
# 7 20.3–24.4 the problem: washer + boxes slide in front of Wally → muffled
s0=20.3
wkeys=[dict(t=0,x=-0.45,y=0.79),dict(t=fr(0.55),x=0.76,y=0.79)]
shots.append(dict(t=(20.3,24.4),noHost=True,bg="B04",plate=plate("wall_talkc.jpg"),
    widgets=[*talk("L07",s0),
             face("wall_muff.jpg",23.55,24.4,s0),
             dict(kind="img",src=WASH,w=0.56,shadow=True,at=1.25,keys=wkeys),
             dict(kind="stampX",at=3.35,x=0.76,y=0.80,size=0.40,rot=-8)],
    fx=[dict(kind="shake",at=1.85,dur=0.25,amt=10),dict(kind="shake",at=3.3,dur=0.35,amt=14)]))
# 8 24.4–27.0 bear: keep it clear → washer slides out, sign pops on the wall
s0=24.4
shots.append(dict(t=(24.4,27.0),bg="B04",plate=plate("wall_grin.jpg"),cam="hold",pose="P11",hostX=0.36,floorY=0.97,hostH=0.50,
    beats=[dict(at=1.25,pose="P03")],
    widgets=[dict(kind="img",src=WASH,w=0.56,shadow=True,at=0,keys=[dict(t=0,x=0.76,y=0.79),dict(t=fr(0.25),x=0.76,y=0.79),dict(t=fr(0.7),x=1.5,y=0.81,rot=8)]),
             dict(kind="check",at=0.85,x=0.70,y=0.70,size=0.15),
             *talk("L08b",s0,"wall_shout.jpg"),
             dict(kind="img",src=A+"sign.png",w=0.24,shadow=True,at=1.3,keys=[dict(t=0,x=0.865,y=0.70,s=0.2,rot=-6),dict(t=fr(0.25),x=0.865,y=0.70,s=1.0,rot=-3)]),
             dict(kind="sparkles",at=1.45,x=0.865,y=0.70,size=0.16,n=7)],
    emotes=[dict(kind="spark",at=0.2,x=0.36,y=0.42)]))
# 9 27.0–29.3 paw knock (insert) + hollow ripples
s0=27.0
PX,PY=0.705,1.05
pk=[dict(t=0,x=PX-0.25,y=PY+0.25,rot=4)]
for kt in (0.12,0.42):
    pk+= [dict(t=fr(kt)-2,x=PX-0.035,y=PY+0.01,rot=2),dict(t=fr(kt),x=PX,y=PY,rot=0),dict(t=fr(kt)+3,x=PX-0.04,y=PY+0.012,rot=2)]
pk+= [dict(t=fr(1.2),x=PX-0.05,y=PY+0.02,rot=3),dict(t=fr(1.7),x=PX-0.35,y=PY+0.30,rot=6)]
shots.append(dict(t=(27.0,29.3),noHost=True,bg="B04",plate=plate("wall_talkc.jpg"),
    widgets=[*talk("L09",s0),
             dict(kind="img",src=A+"sign.png",w=0.24,shadow=True,at=0,keys=[dict(t=0,x=0.865,y=0.70,s=1.0,rot=-3)]),
             dict(kind="img",src="host/ep/multitap/paw.png",w=0.42,shadow=True,at=0,keys=pk),
             dict(kind="ripple",at=0.12,x=0.84,y=0.86,size=0.12,n=2,gap=4),
             dict(kind="ripple",at=0.42,x=0.84,y=0.86,size=0.12,n=2,gap=4)],
    fx=[dict(kind="shake",at=0.12,dur=0.12,amt=5),dict(kind="shake",at=0.42,dur=0.12,amt=5)]))
# 10 29.3–30.5 loop setup: smoke again, "Now... kick me!"
s0=29.3
shots.append(dict(t=(29.3,30.5),noHost=True,bg="B04",plate=plate("wall_talkc.jpg"),
    widgets=[dict(kind="img",src=A+"sign.png",w=0.24,shadow=True,at=0,keys=[dict(t=0,x=0.865,y=0.70,s=1.0,rot=-3)]),
             *[dict(kind="smoke",at=a,x=x,y=y,size=sz,dur=2.0) for a,x,y,sz in [(0,0.18,0.42,0.16),(0.2,0.30,0.30,0.12)]],*talk("L10",s0)],
    fx=[dict(kind="punch",at=0.5,amt=0.06,ox=FX,oy=FY)]))
# END 30.5–32.5 fixed end-card (EN labels), presses at +0.2/+0.7/+1.2
pr=[fr(0.2),fr(0.7),fr(1.2)]
beats=[]
for p in pr: beats+= [dict(at=(p-1)/FPS,hostH=0.585),dict(at=(p+3)/FPS,hostH=0.6)]
BAND=0
shots.append(dict(t=(30.5,32.5),bg="B04",pose="P04",flip=True,hostX=0.80,floorY=0.965,hostH=0.6,bandaids=BAND,endCard=dict(bandaids=BAND,presses=pr,lang="en"),beats=beats))

def conv(c):
    c=copy.deepcopy(c); t0,t1=c.pop("t"); c["start"],c["end"]=fr(t0),fr(t1); c["cut"]=True
    for k in ("beats","emotes","fx","widgets","props"):
        for e in c.get(k,[]):
            for kk in ("at","until","dur"):
                if kk in e and not (kk=="dur" and k not in ("fx","widgets")): e[kk]=fr(e[kk])
            if k=="fx" and "dur" in e: pass
    for e in c.get("widgets",[]):
        if e.get("kind")=="smoke" and "dur" in e: pass
    if c.get("noHost"): c.setdefault("pose","P01")
    return c
# fx dur / widget dur are seconds in the source above → frames (conv converts at/until/dur uniformly)
cues=[conv(s) for s in shots]
# envelope: bear lines only drive the bounce
N=int(TOT*48000); v=np.zeros(N)
for i in ("L02","L05","L08"):
    x=load48(i); s=int(PLACE[i]*48000); v[s:s+len(x)]+=x[:N-s]
hop=48000//FPS; e=np.array([np.sqrt(np.mean(v[k*hop:(k+1)*hop]**2)) for k in range(fr(TOT))]); e=np.clip(e/(e.max()+1e-9),0,1)
json.dump({"fps":FPS,"frames":len(e),"values":[round(float(a),3) for a in e]},open(f"{K}/envelope.json","w"))
tl={"fps":FPS,"width":W,"height":H,"durationInFrames":fr(TOT),"envelope":A+"envelope.json","label":None,"seed":11,"mouth":False,"cuts":True,"loopWhip":10,"cues":cues}
json.dump(tl,open(f"{K}/timeline.json","w"),ensure_ascii=False,indent=1)
bear=sum(b-a for s in shots if not s.get("noHost") for a,b in [s["t"]]); paw=2.3*0.5
print("bear on screen %.1fs (+paw/2 %.2fs) = %.0f%%"%(bear,paw,(bear+paw)/TOT*100))
SUBS_IN_CLIP=True
# subs: hand-timed from whisper word times, kept in video/projects/a1-wall/a1-wall-tall.subs.json
clip=json.load(open("/workspace/wt-pair1/video/projects/bear-ep-v3/bear-ep-v3-tall.clip.json"))
clip.update({"slug":"a1-wall-tall","title":"In Korea, This Wall Is Made To Be Kicked","source":"../../refs/a1-wall/a1-wall-tall-work.mp4",
  "segment":{"start":0,"end":TOT},"subtitles":"a1-wall-tall.subs.json","endCta":False,"loopEnd":False,"doNotUpload":True,"doNotUploadReason":"EN A1 v1 build for review — upload only after user approval",
  "audioNote":"EN A1 escape wall (build: next6/eng_test/a1/build_a1.sh)"})
clip.pop("doNotUploadReason",None)
clip["titleBar"]={"title":"In Korea, This Wall\nIs Made To Be Kicked","start":1.0,"end":30.5}
clip["credit"]={"text":"Source: Korea Building Act Decree Art. 46 · Gyeongnam Fire HQ · Busan Fire HQ","position":"bottom-right","start":1.0,"seconds":29.5}
clip.pop("sourceLine",None); clip.setdefault("style",{})["hostLayout"]=True
clip["upload"]={"title":"In Korea, This Wall Is Made To Be Kicked 😮","description":"see next6/eng_test/a1/meta.json","tags":["shorts"],"category":"Education","madeForKids":False,"visibility":"private"}
json.dump(clip,open(f"{P}/a1-wall-tall.clip.json","w"),ensure_ascii=False,indent=2)
[load48(i) for i in PLACE]
json.dump(PLACE,open(f"{D}/build/place.json","w"))
print("ok",len(cues),"cues")
