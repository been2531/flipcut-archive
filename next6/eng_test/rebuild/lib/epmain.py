import sys, json, os, subprocess
from multiprocessing import Pool
from scene import Sprite, BW, BH
_S=None; _KP=None; _A=None
def _render(name):
    t0,s=_S[name]; s.render(_KP+_A+name+".mp4"); return name
def run(S,e,KP,A,T,Tw,extra,bear,badge_n):
    """extra(W,FX) adds widgets/fx; bear=(scene,abs_time,hostX,pose) or None."""
    global _S,_KP,_A; _S,_KP,_A=S,KP,A; MAIN=e.MAIN
    todo=sys.argv[1:] or list(S)
    if todo!=["plan"]:
        with Pool(4) as p: print(p.map(_render,todo))
    bad=[]
    for name,(t0,s) in S.items():
        for el in s.els:
            if isinstance(el,Sprite):
                for tt in (el.t0+0.3, s.dur-0.05):
                    if el.t1 is not None and tt>el.t1: continue
                    if tt>s.dur: continue
                    hw=el.img.width/BW/2; hh=el.img.height/BH/2
                    x0,y0=s.to_screen(tt,el.pos[0]-hw,el.pos[1]-hh); x1,y1=s.to_screen(tt,el.pos[0]+hw,el.pos[1]+hh)
                    if y0<0.125 or (y1>0.55 and y0<0.72) or x0<0.0 or x1>1.0: bad.append((name,round(tt,2),(round(x0,3),round(y0,3),round(x1,3),round(y1,3))))
    print("LAYOUT", "OK" if not bad else bad)
    cues=[]; sfx=[]; cuts=[]
    def fr(x): return round(x*30)
    names=list(S)
    for name,(t0,s) in S.items():
        c=dict(start=fr(t0),end=fr(t0+s.dur),cut=True,noHost=True,pose="P01",bg="B04",plate=dict(src=A+name+".mp4",video=True,aspect=0.5625,**{"from":dict(z=1,x=0.5,y=0.5)}),widgets=[],fx=[])
        cues.append(c); cuts.append(t0)
        for k,t in s.sfx(): sfx.append((k,t0+t))
    def W(name,w,t): i=names.index(name); w["at"]=fr(t)-cues[i]["start"]; cues[i]["widgets"].append(w); sfx.append((w["kind"],t))
    def FX(name,kind,t,**k): i=names.index(name); cues[i]["fx"].append(dict(kind=kind,at=fr(t)-cues[i]["start"],**k)); sfx.append(("fx_"+kind,t))
    extra(W,FX)
    if bear:
        bn,tb,hx,pose=bear[:4]; em=bear[4] if len(bear)>4 else "spark"; i=names.index(bn); c=cues[i]; cb=json.loads(json.dumps(c))
        c["end"]=fr(tb); cb["start"]=fr(tb); cb["cut"]=False; cb.pop("noHost")
        cb["widgets"]=[dict(w,at=w["at"]-(fr(tb)-c["start"])) for w in c["widgets"] if w["at"]>=fr(tb)-c["start"]]
        cb["fx"]=[dict(f,at=f["at"]-(fr(tb)-c["start"])) for f in c["fx"] if f["at"]>=fr(tb)-c["start"]]
        c["widgets"]=[w for w in c["widgets"] if w["at"]<fr(tb)-c["start"]]; c["fx"]=[f for f in c["fx"] if f["at"]<fr(tb)-c["start"]]
        if os.path.exists(KP+A+bn+".mp4"): subprocess.run(["ffmpeg","-v","error","-y","-ss",str(fr(tb)/30-S[bn][0]),"-i",KP+A+bn+".mp4","-c:v","libx264","-crf","15","-pix_fmt","yuv420p",KP+A+bn+"b.mp4"],check=True)
        cb["plate"]["src"]=A+bn+"b.mp4"; cb.update(pose=pose,hostX=hx,floorY=0.97,hostH=0.25,emotes=[dict(kind=em,at=8)])
        sfx.append(("emote_"+em,tb+8/30)); cues.insert(i+1,cb)
    cues[-1]["widgets"].append(dict(kind="img",src=A+f"badge{badge_n}.png",w=0.24,at=4,keys=[dict(t=0,x=0.155,y=0.165,s=0.3,rot=-4),dict(t=6,x=0.155,y=0.165,s=1.08,rot=2),dict(t=9,x=0.155,y=0.165,s=1.0,rot=0)]))
    sfx.append(("pop",S[names[-1]][0]+4/30))
    subprocess.run(["python3","/workspace/next6/eng_test/remake/badge.py",str(badge_n),KP+A+f"badge{badge_n}.png"],check=True,capture_output=True)
    tot=fr(MAIN)
    json.dump({"fps":30,"frames":tot,"values":[0.0]*tot},open(KP+A+"envelope.json","w"))
    tl={"fps":30,"width":1080,"height":1920,"durationInFrames":tot,"envelope":A+"envelope.json","label":None,"seed":7,"mouth":False,"cuts":True,"loopWhip":0,"cues":cues}
    json.dump(tl,open(KP+A+"timeline.json","w"),indent=1)
    e.subs()
    json.dump(dict(place={k:v["at"] for k,v in e.words().items()},sfx=sfx,cuts=cuts,MAIN=MAIN,TOT=MAIN,loop=True,subs=f"{e.P}/{e.slug}-en-tall.subs.json"),open(e.D+"/mixplan.json","w"))
    print("timeline ok",tot,"frames",MAIN,"s")
