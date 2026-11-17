"""STORYBOARD_v3 → HostShort timeline (shot-based, hard cuts, loop whip). Times below are SECONDS (cue-relative), converted to frames.
Writes: public/host/ep/multitap/timeline.json, video/projects/bear-ep-v3/{subs,voice,clip}.json, and prints bear screen time."""
import json, copy
FPS=30; W,H=1080,1200
K="/workspace/wt-pair1/packages/kinetic/public/host/ep/multitap"; P="/workspace/wt-pair1/video/projects/bear-ep-v3"
N1="host/ep/multitap/N1.jpg"; N2="host/ep/multitap/N2.png"; PAW="host/ep/multitap/paw.png"
fr=lambda s: round(s*FPS)
def mp(ix,iy,z,fx,fy,ar=1008/1792):
    """image point → frame fraction for a PlateView cam (cover then zoom z with (fx,fy) at centre, clamped)"""
    cw=W if W/H>ar else H*ar; ch=cw/ar; iw,ih=cw*z,ch*z
    left=min(max(W/2-fx*iw,W-iw),0); top=min(max(H/2-fy*ih,H-ih),0)
    return round((left+ix*iw)/W,4), round((top+iy*ih)/H,4)
def plate(z0,x0,y0,z1=None,x1=None,y1=None,br=None):
    p={"src":N1,"aspect":1008/1792,"from":{"z":z0,"x":x0,"y":y0}}
    if z1 is not None: p["to"]={"z":z1,"x":x1,"y":y1}
    if br: p["brightness"]=br
    return p
SL=dict(pose="P08",hostX=0.34,floorY=0.86,hostH=0.30)   # sleeping placement (shot 9b)
shots=[]
# 1  0.0–1.0  CU insert: plug glowing (frame 0 = no text). push-in.
sx,sy=mp(0.665,0.60,1.6,0.66,0.52)
shots.append(dict(t=(0.0,1.0),noHost=True,bg="B04",plate=plate(1.55,0.66,0.52,1.68,0.66,0.52),
    widgets=[dict(kind="heat",at=0,x=sx,y=sy,w=0.42,h=0.38,strength=1.2)]))
# 2  1.0–2.2  MS bear ①: asleep → jolts awake (P08→P02)
shots.append(dict(t=(1.0,2.2),bg="B04",cam="hold",pose="P08",hostX=0.36,floorY=0.84,hostH=0.30,
    beats=[dict(at=0.12,pose="P02",hostX=0.36,floorY=0.835,hostH=0.52)],
    emotes=[dict(kind="bang",at=0.16),dict(kind="lines",at=0.16),dict(kind="sweat",at=0.5)],
    fx=[dict(kind="punch",at=0.12,amt=0.12),dict(kind="shake",at=0.12,dur=0.3,amt=14)],
    widgets=[dict(kind="heat",at=0,x=0.79,y=0.50,w=0.22,h=0.28,strength=0.9)]))
# 3  2.2–4.2  WIDE: electric trace heater cable → plug → strip → strip → wall
z,fx_,fy_=1.0,0.5,0.55
ipts=[(1.0,0.52),(0.93,0.41),(0.80,0.395),(0.715,0.44),(0.675,0.54),(0.62,0.625),(0.52,0.60),(0.47,0.535),(0.40,0.49),(0.30,0.50),(0.15,0.55),(0.0,0.60)]
tp=[list(mp(x,y,z,fx_,fy_)) for x,y in ipts]
sx,sy=mp(0.665,0.60,z,fx_,fy_)
shots.append(dict(t=(2.2,4.2),noHost=True,bg="B04",plate=plate(1.0,fx_,fy_,1.04,fx_,0.56),
    widgets=[dict(kind="trace",at=0.05,dur=1.35,pts=tp,width=1.0),dict(kind="heat",at=0,x=sx,y=sy,w=0.25,h=0.22,strength=0.8)]))
# 4  4.2–6.3  ECU socket + rated-capacity gauge overshoot → warning
z0,gx,gy=2.4,0.64,0.585
sx,sy=mp(0.665,0.60,2.55,gx,gy)
shots.append(dict(t=(4.2,6.3),noHost=True,bg="B04",plate=plate(2.4,gx,gy,2.7,gx,gy,br=0.82),
    widgets=[dict(kind="heat",at=0,x=sx,y=sy,w=0.6,h=0.5,strength=1.3),dict(kind="gauge",at=0.12,x=0.33,y=0.34,size=0.52,to=1.22,label="정격 용량",warn="과부하")],
    fx=[dict(kind="shake",at=1.05,dur=0.35,amt=7)], alarm=0.0))
# 5  6.3–8.4  full-screen data card
shots.append(dict(t=(6.3,8.4),noHost=True,bg="B04",fullCard=dict(at=0.05,value=387,suffix="건",label="멀티탭·콘센트·플러그 안전사고",
    bars=[{"label":"'20","value":79},{"label":"'21","value":52},{"label":"'22","value":62},{"label":"'23","value":93},{"label":"'24","value":101}],barsAt=0.55,
    note="2020~2024 · 한국소비자원 CISS"), fx=[dict(kind="punch",at=1.0,amt=0.03,ox=0.5,oy=0.3)]))
# 6  8.4–12.3  MS bear ②: 펑 → teary + band-aid +1 → 48.3% → 괜찮곰~ punch-in → facepalm
shots.append(dict(t=(8.4,12.3),bg="B04",cam="hold",pose="P10",hostX=0.64,floorY=0.84,hostH=0.50,bandaids=1,bandaidAt=0.62,
    beats=[dict(at=2.1,pose="P01",hostX=0.62,hostH=0.55),dict(at=2.95,pose="P09")],
    props=[dict(src=N2,x=0.26,y=0.86,w=0.36,rot=-4)],
    emotes=[dict(kind="sweat",at=0.3,until=2.0),dict(kind="lines",at=2.95),dict(kind="sweat",at=3.0)],
    bubble=dict(text="괜찮곰~",at=2.15,until=2.9,side="l"),
    fx=[dict(kind="flash",at=0.0,dur=0.14,amt=0.8),dict(kind="shake",at=0.0,dur=0.4,amt=18),dict(kind="punch",at=2.1,amt=0.16),dict(kind="shake",at=2.95,dur=0.25,amt=8)],
    widgets=[dict(kind="heat",at=0,x=0.31,y=0.66,w=0.22,h=0.25,strength=0.8,until=2.0),
             dict(kind="smoke",at=0.0,x=0.31,y=0.66,size=0.17,dur=1.6,puff=True),dict(kind="smoke",at=0.05,x=0.36,y=0.60,size=0.12,dur=1.4,puff=True),
             *[dict(kind="smoke",at=a,x=0.34,y=0.62,size=0.075,dur=1.8) for a in (0.7,1.5,2.3,3.0)],
             dict(kind="stat",at=0.5,until=2.05,x=0.30,y=0.24,value=48.3,decimals=1,suffix="%",label="다친 사람 중 화상",size=96)]))
# 7  12.3–14.7  CU: chained-strip junction + brush stamp X slam
jx,jy=mp(0.47,0.535,1.62,0.47,0.53)
shots.append(dict(t=(12.3,14.7),noHost=True,bg="B04",plate=plate(1.6,0.47,0.53,1.68,0.47,0.53,br=0.9),
    widgets=[dict(kind="stampX",at=0.3,x=jx,y=jy,size=0.62,rot=-8)],
    fx=[dict(kind="shake",at=0.4,dur=0.35,amt=22),dict(kind="punch",at=0.4,amt=0.04,ox=0.5,oy=0.5)]))
# 8  14.7–16.8  right way (no bear): heater alone into the wall socket → check badge
shots.append(dict(t=(14.7,16.8),noHost=True,bg="B06",cam="hold",
    props=[dict(src="host/ep/bear-demo-v2/heater.png",x=0.42,y=0.88,w=0.34,filter="brightness(0.74) saturate(0.72) contrast(0.96) hue-rotate(-8deg)",contact=dict(w=1.08,opacity=0.62))],
    widgets=[dict(kind="socket",at=0,x=0.80,y=0.50,size=0.15,gang=2,plugAt=0.33,cable="M 0 50 C 0 140, -40 250, -120 330 S -150 380, -155 395"),
             dict(kind="sparkles",at=0.36,x=0.735,y=0.50,size=0.09,n=7),dict(kind="check",at=0.5,x=0.80,y=0.25,size=0.22)],
    fx=[dict(kind="punch",at=0.33,amt=0.05,ox=0.74,oy=0.52)]))
# 9a 16.8–17.8  paw insert: switch OFF
z,swx,swy=2.1,0.30,0.665
ox,oy=mp(0.255,0.675,z,swx,swy)
WP=0.58; cxp=ox+0.113*WP; cyp=oy-0.585*WP*W/H   # paw tip (rotated 150°) lands on the switch; arm base stays above the frame
shots.append(dict(t=(16.8,17.8),noHost=True,bg="B04",plate=plate(2.1,swx,swy,2.15,swx,swy),
    widgets=[dict(kind="heat",at=0,until=0.38,x=ox,y=oy,w=0.3,h=0.2,strength=0.9),
             dict(kind="img",at=0,src=PAW,w=0.58,keys=[dict(t=0.0,x=cxp+0.06,y=cyp-0.42,rot=152),dict(t=0.28,x=cxp,y=cyp-0.025,rot=150),dict(t=0.36,x=cxp,y=cyp+0.008,rot=150,s=0.985),dict(t=0.72,x=cxp+0.03,y=cyp-0.24,rot=151)]),
             dict(kind="shade",at=0.38,to=0.38,dur=0.2)],
    fx=[dict(kind="punch",at=0.36,amt=0.04,ox=ox,oy=oy)]))
# 9b 17.8–19.0  MS bear ③: safe nap, band-aid stays
shots.append(dict(t=(17.8,19.0),bg="B04",cam="hold",bandaids=1,**SL,emotes=[dict(kind="zzz",at=0.2)]))
# 10 19.0–21.0  fixed end-card (bear ④). presses 19.2 / 19.7 / 20.2
pr=[fr(0.2),fr(0.7),fr(1.2)]
beats=[]
for p in pr: beats+= [dict(at=(p-1)/FPS,hostH=0.585),dict(at=(p+3)/FPS,hostH=0.6)]
shots.append(dict(t=(19.0,21.0),bg="B04",pose="P04",flip=True,hostX=0.80,floorY=0.965,hostH=0.6,bandaids=1,endCard=dict(bandaids=1,presses=pr),beats=beats))

def conv(c):
    c=copy.deepcopy(c); t0,t1=c.pop("t"); c["start"],c["end"]=fr(t0),fr(t1); c["cut"]=True
    for k in ("beats","emotes","fx","widgets","props"):
        for e in c.get(k,[]):
            for kk in ("at","until","dur"):
                if kk in e and not (k=="widgets" and e.get("kind")=="shade" and kk=="dur" and False): e[kk]=fr(e[kk]) if kk!="dur" or k in ("fx","widgets") else e[kk]
            if k=="props":
                for kk in ("at","out"):
                    if kk in e: e[kk]=fr(e[kk])
            if e.get("kind")=="img": e["keys"]=[dict(kk,t=fr(kk["t"])) for kk in e["keys"]]
    if "bubble" in c: c["bubble"]=dict(c["bubble"],at=fr(c["bubble"]["at"]),until=fr(c["bubble"]["until"]))
    if "bandaidAt" in c: c["bandaidAt"]=fr(c["bandaidAt"])
    if "fullCard" in c: c["fullCard"]=dict(c["fullCard"],at=fr(c["fullCard"]["at"]),barsAt=fr(c["fullCard"]["barsAt"]))
    if c.get("noHost"): c.setdefault("pose","P01")
    return c
cues=[conv(s) for s in shots]
# carry band-aids forward on host cues so the +1 never disappears
tl={"fps":FPS,"width":W,"height":H,"durationInFrames":fr(21.0),"envelope":"host/ep/multitap/envelope.json","label":None,"seed":5,"mouth":False,
    "cuts":True,"loopWhip":10,"cues":cues}
json.dump(tl,open(f"{K}/timeline.json","w"),ensure_ascii=False,indent=1)
bear=[(s["t"],s.get("pose")) for s in shots if not s.get("noHost")]
bt=sum(b-a for (a,b),_ in bear); paw=1.0
print("bear on screen %.1fs = %.0f%% (+ paw %.1fs = %.0f%%)"%(bt,bt/21*100,paw,(bt+paw)/21*100))
subs=[(0.1,2.2,"반창곰, [[잠깐]]!"),(2.2,4.2,"멀티탭에 멀티탭, [[히터]]까지?"),(4.2,6.3,"용량 넘으면 [[과열]]돼"),(6.3,8.4,"5년간 사고 [[387건]]"),
      (8.4,10.5,"다친 사람 거의 절반이 [[화상]]"),(10.5,12.3,"괜찮곰? 이건 [[안 괜찮아]]"),(12.3,14.7,"멀티탭에 멀티탭 [[연결 금지]]"),
      (14.7,16.8,"히터는 [[벽 콘센트]]에 혼자"),(16.8,19.0,"자리 비우면 [[전원]] 꺼")]
json.dump([{"start":a,"end":b,"text":t} for a,b,t in subs],open(f"{P}/bear-ep-v3-tall.subs.json","w"),ensure_ascii=False,indent=1)
clip=json.load(open("/workspace/wt-pair1/video/projects/bear-demo-v2/bear-demo-v2-tall.clip.json"))
clip.update({"slug":"bear-ep-v3-tall","title":"[TEST] 반창곰 ep v3 (do not upload)","source":"../../refs/bear-ep-v3/bear-ep-v3-tall-work.mp4",
  "subtitles":"bear-ep-v3-tall.subs.json","endCta":False,"loopEnd":False,"doNotUpload":True,"doNotUploadReason":"test render v3 (STORYBOARD_v3); not an episode",
  "audioNote":"HostShort 반창곰 ep v3 — not for upload (build: next6/host/test/bear_ep_v3/build_bear_ep_v3.sh)"})
clip["titleBar"]={"title":"히터 꽂은 멀티탭, 괜찮곰?","start":1.0,"end":19.0}
clip["credit"]=dict(clip["credit"],start=1.0,seconds=19.0)
clip.pop("sourceLine",None)  # v3.2: host band layout — no in-picture source strip; single 출처 line in the bottom band
clip.setdefault("style",{})["hostLayout"]=True  # default for tall anyway; explicit for the bear format
clip["upload"]["title"]=clip["title"]
json.dump(clip,open(f"{P}/bear-ep-v3-tall.clip.json","w"),ensure_ascii=False,indent=2)
print("ok", len(cues), "cues")
