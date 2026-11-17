import sys, json, os, subprocess, shutil
sys.path.insert(0,"/workspace/next6/eng_test/rebuild/lib"); sys.path.insert(0,"/workspace/next6/eng_test/remake")
import lib; lib.ROOT="/workspace/next6/eng_test/rebuild/e3-humid"; lib.TAIL=0.25; lib.END=0.0
from scene import *
from multiprocessing import Pool
exec(open(os.path.dirname(os.path.abspath(__file__))+"/lines.py").read())
e=lib.Ep("rb-e3",L,"",""); e.words(); T,Tw=e.T,e.Tw
ART="/workspace/next6/eng_test/rebuild/e3-humid/E3-%s.jpg"
KP="/workspace/wt-pair1/packages/kinetic/public/"; A="host/ep/rb-e3/"; os.makedirs(KP+A,exist_ok=True)
MAIN=e.MAIN
# ---------------- scene boundaries (absolute)
b=[0.0,T("N2"),T("N3"),T("N4"),T("N5"),T("N6"),T("N7"),T("N8"),T("N9"),MAIN]
C_OPEN=(1.10,0.47,0.38); C_OPEN_END=(1.22,0.50,0.36)
S={}
def sc(name,i,art,c0,c1): S[name]=(b[i],Scene(ART%art,round(b[i+1]-b[i],3),c0,c1)); return S[name][1]
def rel(name,t): return round(t-S[name][0],3)
# S1 hook
s=sc("s1",0,"G1_a",C_OPEN,C_OPEN_END)
s.add(Line([(0.645,0.315),(0.61,0.375),(0.50,0.425)],0.12,0.45,col=RED,w=12,dash=26,head=46,sfx="path"),
      Line([(0.56,0.215),(0.70,0.19)],0.25,0.2,col=WHT,w=6,dot=9,sfx=None),
      Sprite(chip("DISINFECTANT",32,bg=WHT,fg=RED),(0.745,0.18),0.4),
      Ring((0.40,0.235),0.205,rel("s1",Tw("N1","this")),0.3,w=24))
# S2 history (G1_b)
s=sc("s2",1,"G1_b",(1.0,0.5,0.5),(1.08,0.52,0.46))
s.add(Sprite(calendar("NOV","2011",250),(0.21,0.255),rel("s2",Tw("N2","twenty")),anim="swing",rot=-4,sfx="pop"),
      Sprite(chip("OFFICIALS: STOP USING IT",36,bg=RED,fg=WHT),(0.64,0.168),rel("s2",Tw("N2","urged")),sfx="pop"),
      Ring((0.665,0.262),0.165,rel("s2",Tw("N2","stop")),0.3,w=20),
      Line([(0.70,0.315),(0.76,0.365)],rel("s2",Tw("N2","disinfectant"))-0.15,0.2,col=WHT,w=5,dot=8,sfx=None),
      Sprite(chip("HUMIDIFIER DISINFECTANT",30),(0.74,0.385),rel("s2",Tw("N2","disinfectant")),sfx="pop"))
# S3 lung injuries: crash zoom on the mist (pattern interrupt at ~8.9 s)
s=sc("s3",2,"G1_b",(1.45,0.50,0.38),(1.55,0.50,0.35))
s.add(Particles(puff(95),(0.53,0.40),0.0,rate=7,life=1.8,vel=(-0.03,-0.11),spread=0.06,grow=2.2),
      Sprite(lungs(300),(0.40,0.29),rel("s3",Tw("N3","mysterious")),sfx="pop"),
      Pulse((0.40,0.29),0.13,rel("s3",Tw("N3","lung")),col=(255,255,255),n=2,w=5),
      Sprite(chip("UNEXPLAINED LUNG INJURIES",30,bg=WHT,fg=RED),(0.45,0.19),rel("s3",Tw("N3","lung")),sfx="pop"))
# S4 every day (G2_a)
s=sc("s4",3,"G2_a",(1.0,0.5,0.5),(1.1,0.56,0.47))
t_day=rel("s4",Tw("N4","day")); t_fr=rel("s4",Tw("N4","fresh")); t_ev=rel("s4",Tw("N4","even"))
s.add(Sprite(schedule(-1,w=780),(0.5,0.21),rel("s4",Tw("N4","rule")),t1=t_day-0.02,sfx="pop"),
      Sprite(schedule(0,w=780),(0.5,0.21),t_day-0.02,anim="none",sfx="tick"),
      Tint((0.525,0.452),0.19,0.042,t_day,col=(196,160,70),alpha=0.55,to=(110,190,255),tswap=t_fr),
      Line([(0.50,0.44),(0.42,0.335)],t_fr+0.05,0.2,t1=t_ev-0.1,col=WHT,w=5,dot=8,sfx=None),
      Sprite(chip("FRESH WATER",38,mark="ok"),(0.40,0.31),t_fr+0.15,t1=t_ev-0.1,sfx="pop"),
      Sprite(chip("LEFTOVER? DUMP IT",38,mark="no"),(0.42,0.31),t_ev,sfx="pop"))
# S5 every 2 days (G2_b)
s=sc("s5",4,"G2_b",(1.05,0.5,0.48),(1.18,0.53,0.45))
import math as _m
ell=[(0.45+0.215*_m.cos(_m.radians(a)),0.452+0.042*_m.sin(_m.radians(a))) for a in range(200,200+300,15)]
s.add(Sprite(schedule(1,w=740),(0.5,0.215),0.0,anim="fade",sfx="tick"),
      Line(ell,rel("s5",Tw("N5","wipe")),0.9,col=YEL,w=10,dash=22,head=40,sfx="path"),
      Line([(0.60,0.39),(0.70,0.315)],rel("s5",Tw("N5","soft"))-0.1,0.2,col=WHT,w=5,dot=8,sfx=None),
      Sprite(chip("SOFT SPONGE",38,mark="ok"),(0.70,0.295),rel("s5",Tw("N5","soft")),sfx="pop"))
# S6 weekly (G2_a, pan from the detergent pump to the tank)
s=sc("s6",5,"G2_a",(1.35,0.20,0.36),(1.18,0.52,0.42))
s.add(Sprite(note(["EVERY","WEEK"],paper=(255,236,140),w=210,size=36),(0.40,0.185),0.05,anim="swing",rot=5,sfx="pop"),
      Line([(0.135,0.31),(0.27,0.255)],rel("s6",Tw("N6","neutral"))-0.1,0.2,col=WHT,w=5,dot=8,sfx=None),
      Sprite(chip("NEUTRAL DETERGENT",34,mark="ok"),(0.36,0.245),rel("s6",Tw("N6","neutral")),sfx="pop"),
      *[Sprite(drop_num(i+1,150),(0.40+0.13*i,0.325-0.012*(i%2)),rel("s6",t),sfx="pop") for i,t in enumerate([Tw("N6","rinse"),Tw("N6","least"),Tw("N6","times")])])
# S7 no bleach, no soap: tank's thought bubble (G2_b)
s=sc("s7",6,"G2_b",(1.0,0.5,0.47),(1.06,0.5,0.45))
s.add(Sprite(bubble(780,400),(0.48,0.30),0.0,sfx="pop"),
      Sprite(jug("BLEACH",w=210),(0.35,0.285),0.1,anim="pop",sfx=None),
      Sprite(soapbar(250),(0.62,0.295),0.15,anim="pop",sfx=None))
# S8 keep it dry (G3_a)
s=sc("s8",7,"G3_a",(1.0,0.5,0.5),(1.1,0.54,0.48))
drop=drop_num("",34,col=(120,190,255))
s.add(Particles(drop,(0.42,0.42),0.0,rate=5,life=1.4,vel=(0.0,-0.09),spread=0.12,grow=0.2,seed=3),
      Particles(drop,(0.62,0.56),0.2,rate=4,life=1.4,vel=(0.0,-0.09),spread=0.14,grow=0.2,seed=5),
      Sprite(chip("NOT IN USE? KEEP IT DRY",34,mark="ok"),(0.40,0.205),rel("s8",Tw("N8","not")),sfx="pop"))
# S9 loop back to the opening frame
s=sc("s9",8,"G1_a",C_OPEN_END,C_OPEN)
def render(name):
    t0,s=S[name]; out=KP+A+name+".mp4"; s.render(out); return name
if __name__=="__main__":
    todo=sys.argv[1:] or list(S)
    if todo!=["plan"]:
        with Pool(4) as p: print(p.map(render,todo))
    # ---------------- safety check of every sprite: top>0.125, no text inside the caption band 0.55-0.72
    bad=[]
    for name,(t0,s) in S.items():
        for el in s.els:
            if isinstance(el,Sprite):
                for tt in (el.t0+0.3, s.dur-0.05):
                    if el.t1 is not None and tt>el.t1: continue
                    if tt>s.dur: continue
                    z=s.cam(tt)[0]; hw=el.img.width/BW/2; hh=el.img.height/BH/2
                    x0,y0=s.to_screen(tt,el.pos[0]-hw,el.pos[1]-hh); x1,y1=s.to_screen(tt,el.pos[0]+hw,el.pos[1]+hh)
                    if y0<0.125 or (y1>0.55 and y0<0.72) or x0<0.0 or x1>1.0: bad.append((name,round(tt,2),(round(x0,3),round(y0,3),round(x1,3),round(y1,3))))
    print("LAYOUT", "OK" if not bad else bad)
    # ---------------- timeline
    cues=[]; sfx=[]; cuts=[]
    def fr(x): return round(x*30)
    for name,(t0,s) in S.items():
        c=dict(start=fr(t0),end=fr(t0+s.dur),cut=True,noHost=True,pose="P01",bg="B04",plate=dict(src=A+name+".mp4",video=True,aspect=0.5625,**{"from":dict(z=1,x=0.5,y=0.5)}),widgets=[],fx=[])
        cues.append(c); cuts.append(t0)
        for k,t in s.sfx(): sfx.append((k,t0+t))
    def W(name,w,t): w["at"]=fr(t)-cues[list(S).index(name)]["start"]; cues[list(S).index(name)]["widgets"].append(w); sfx.append((w["kind"],t))
    def FX(name,kind,t,**k): cues[list(S).index(name)]["fx"].append(dict(kind=kind,at=fr(t)-cues[list(S).index(name)]["start"],**k)); sfx.append(("fx_"+kind,t))
    FX("s1","shake",Tw("N1","this")+0.05,dur=8,amt=10)
    FX("s3","punch",T("N3"),amt=0.06); FX("s3","flash",T("N3")+0.02,dur=6)
    s3=S["s3"][1]; x,y=s3.to_screen(rel("s3",Tw("N3","lung")),0.40,0.28)
    s4=S["s4"][1]; x,y=s4.to_screen(rel("s4",Tw("N4","fresh")),0.525,0.45); W("s4",dict(kind="sparkles",x=x,y=y,size=0.16,n=8),Tw("N4","fresh")+0.1)
    s6=S["s6"][1]
    for i,t in enumerate([Tw("N6","rinse"),Tw("N6","least"),Tw("N6","times")]):
        x,y=s6.to_screen(rel("s6",t),0.40+0.13*i,0.36); W("s6",dict(kind="ripple",x=x,y=y,size=0.10,n=2,gap=4,color="#7FC4FF"),t+0.05)
    s7=S["s7"][1]
    x,y=s7.to_screen(rel("s7",Tw("N7","bleach")),0.41,0.245); W("s7",dict(kind="stampX",x=x,y=y,size=0.16,rot=-8),Tw("N7","bleach")+0.05)
    x,y=s7.to_screen(rel("s7",Tw("N7","soap")),0.70,0.262); W("s7",dict(kind="stampX",x=x,y=y,size=0.16,rot=7),Tw("N7","soap")+0.12)
    s8=S["s8"][1]; x,y=s8.to_screen(rel("s8",Tw("N8","dry")),0.80,0.205); W("s8",dict(kind="check",x=min(0.86,x),y=y,size=0.09),Tw("N8","dry"))
    # bear thumbs-up on the dry scene: split s8 at 'keep'
    tb=Tw("N8","keep")-0.05; i8=list(S).index("s8"); c8=cues[i8]; c8b=json.loads(json.dumps(c8))
    c8["end"]=fr(tb); c8b["start"]=fr(tb); c8b["cut"]=False; c8b.pop("noHost"); c8b["widgets"]=[dict(w,at=w["at"]-(fr(tb)-c8["start"])) for w in c8["widgets"] if w["at"]>=fr(tb)-c8["start"]]
    c8["widgets"]=[w for w in c8["widgets"] if w["at"]<fr(tb)-c8["start"]]
    if os.path.exists(KP+A+"s8.mp4"): subprocess.run(["ffmpeg","-v","error","-y","-ss",str(fr(tb)/30-S["s8"][0]),"-i",KP+A+"s8.mp4","-c:v","libx264","-crf","15","-pix_fmt","yuv420p",KP+A+"s8b.mp4"],check=True)
    c8b["plate"]["src"]=A+"s8b.mp4"; c8b.update(pose="P03",hostX=0.20,floorY=0.97,hostH=0.27,emotes=[dict(kind="spark",at=8)])
    sfx.append(("emote_spark",tb+8/30))
    cues.insert(i8+1,c8b)
    # loop badge (screen space, top-left), band-aids x0
    cues[-1]["widgets"].append(dict(kind="img",src=A+"badge0.png",w=0.24,at=4,keys=[dict(t=0,x=0.155,y=0.165,s=0.3,rot=-4),dict(t=6,x=0.155,y=0.165,s=1.08,rot=2),dict(t=9,x=0.155,y=0.165,s=1.0,rot=0)]))
    sfx.append(("pop",S["s9"][0]+4/30))
    subprocess.run(["python3","/workspace/next6/eng_test/remake/badge.py","0",KP+A+"badge0.png"],check=True,capture_output=True)
    tot=fr(MAIN)
    json.dump({"fps":30,"frames":tot,"values":[0.0]*tot},open(KP+A+"envelope.json","w"))
    tl={"fps":30,"width":1080,"height":1920,"durationInFrames":tot,"envelope":A+"envelope.json","label":None,"seed":7,"mouth":False,"cuts":True,"loopWhip":0,"cues":cues}
    json.dump(tl,open(KP+A+"timeline.json","w"),indent=1)
    e.subs()
    json.dump(dict(place={k:v["at"] for k,v in e.words().items()},sfx=sfx,cuts=cuts,MAIN=MAIN,TOT=MAIN,loop=True,subs=f"{e.P}/{e.slug}-en-tall.subs.json"),open(e.D+"/mixplan.json","w"))
    print("timeline ok",tot,"frames",MAIN,"s")
