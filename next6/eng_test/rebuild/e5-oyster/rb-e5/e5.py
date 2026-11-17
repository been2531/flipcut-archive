import sys, json, os, subprocess, shutil
sys.path.insert(0,"/workspace/next6/eng_test/rebuild/lib"); sys.path.insert(0,"/workspace/next6/eng_test/remake")
import lib; lib.ROOT="/workspace/next6/eng_test/rebuild/e5-oyster"; lib.TAIL=0.25; lib.END=0.0
from scene import *
from multiprocessing import Pool
exec(open(os.path.dirname(os.path.abspath(__file__))+"/lines.py").read())
e=lib.Ep("rb-e5",L,"",""); e.words(); T,Tw=e.T,e.Tw
ART="/workspace/next6/eng_test/rebuild/e5-oyster/E5-%s.jpg"
KP="/workspace/wt-pair1/packages/kinetic/public/"; A="host/ep/rb-e5/"; os.makedirs(KP+A,exist_ok=True)
MAIN=e.MAIN
# ---------------- scene boundaries (absolute)
t_chk=Tw("N6","check")-0.05; t_30=Tw("N6","thirty")-0.05
b=[0.0,T("N2"),T("N3"),T("N4"),T("N5"),T("N6"),t_chk,MAIN]
C_OPEN=(1.12,0.48,0.42); C_OPEN_END=(1.24,0.49,0.43)
S={}
def sc(name,i,art,c0,c1): S[name]=(b[i],Scene(ART%art,round(b[i+1]-b[i],3),c0,c1)); return S[name][1]
def rel(name,t): return round(t-S[name][0],3)
# S1 hook: raw oysters, blank sticker
s=sc("s1",0,"G1_a",C_OPEN,C_OPEN_END)
s.add(Sprite(chip("RAW",40,bg=WHT,fg=INK),(0.30,0.245),rel("s1",Tw("N1","raw")),sfx="pop"),
      Line([(0.36,0.25),(0.52,0.29),(0.62,0.555)],rel("s1",Tw("N1","raw"))+0.1,0.4,col=WHT,w=6,dot=9,sfx=None),
      Sprite(chip("EAT THEM RAW?",40,mark="no",bg=RED,fg=WHT),(0.56,0.215),rel("s1",Tw("N1","eat")),sfx="stampbig"))
# S2 the label: zoom onto the sticker, label written onto it
s=sc("s2",1,"G1_a",(1.30,0.48,0.49),(1.45,0.48,0.50))
t_for=rel("s2",Tw("N2","for")); t_ck=rel("s2",Tw("N2","cook"))
s.add(Sprite(chip("IN KOREA",34,bg=NAVY,fg=WHT),(0.34,0.29),rel("s2",Tw("N2","packs"))-0.3,sfx="pop"),
      Sprite(sticker_text("FOR COOKING",w=600),(0.488,0.445),t_for,anim="drop",rot=-3,sfx="stampbig"),
      Line([(0.60,0.425),(0.70,0.34),(0.66,0.30)],t_ck-0.3,0.35,col=GRN,w=10,head=36,sfx="path"),
      Sprite(chip("COOK IT",42,mark="ok"),(0.62,0.275),t_ck,sfx="pop"))
# S3 pattern interrupt: crash zoom on the germs
s=sc("s3",2,"G2_a",(1.55,0.48,0.36),(1.30,0.48,0.37))
s.add(Pulse((0.48,0.37),0.16,rel("s3",Tw("N3","main")),t1=rel("s3",Tw("N3","main"))+1.8,col=(140,230,120),n=3,w=6),
      Sprite(chip("FOOD SAFETY MINISTRY",30,bg=NAVY,fg=WHT),(0.48,0.20),0.2,t1=rel("s3",Tw("N3","main"))-0.05,sfx="pop"),
      Sprite(chip("MAIN FOOD SOURCE: RAW SHELLFISH",28,bg=WHT,fg=INK),(0.48,0.20),rel("s3",Tw("N3","main")),sfx="pop"),
      Sprite(chip("NOROVIRUS",46,bg=RED,fg=WHT),(0.48,0.255),rel("s3",Tw("N3","norovirus")),sfx="stampbig"))
# S4 cold + season
s=sc("s4",3,"G2_b",(1.15,0.50,0.40),(1.28,0.50,0.41))
s.add(Particles(snowflake(44),(0.5,0.12),0.0,rate=6,life=2.4,vel=(0.0,0.10),spread=0.45,grow=0.0,seed=2),
      Sprite(chip("SURVIVES THE COLD",36,mark="ok",bg=WHT,fg=BLU),(0.50,0.22),rel("s4",Tw("N4","cold"))-0.05,t1=rel("s4",Tw("N4","half"))-0.1,sfx="pop"),
      Sprite(donut("49%",300),(0.50,0.255),rel("s4",Tw("N4","half")),sfx="pop"),
      Pulse((0.50,0.255),0.115,rel("s4",Tw("N4","december")),t1=rel("s4",Tw("N4","december"))+1.8,col=(80,150,240),n=2,w=6),
      Sprite(chip("OF OUTBREAKS, 2019–23",26,bg=NAVY,fg=WHT),(0.50,0.355),rel("s4",Tw("N4","outbreaks")),sfx="pop"))
# S5 cook to 85 C for 1 min
s=sc("s5",4,"G3_a",(1.08,0.52,0.42),(1.18,0.56,0.42))
t_h=rel("s5",Tw("N5","heat")); t_85=rel("s5",Tw("N5","degrees")); t_min=rel("s5",Tw("N5","minute"))
vals=[20,32,45,58,70,80,85]; ts=[t_h+(t_85-t_h)*i/(len(vals)-1) for i in range(len(vals))]
for i,(v,tt) in enumerate(zip(vals,ts)):
    s.add(Sprite(thermo(v,440),(0.80,0.27),tt,t1=(ts[i+1] if i+1<len(vals) else None),anim="pop" if i==0 else "none",sfx="tick" if i else "pop"))
s.add(Line([(0.745,0.37),(0.64,0.44)],t_85-0.1,0.25,col=INK,w=8,sfx=None),
      Pulse((0.745,0.20),0.06,t_85+0.05,t1=t_85+1.6,col=(232,50,60),n=2,w=5),
      Sprite(chip("85°C",48,bg=RED,fg=WHT),(0.42,0.215),t_85,t1=rel("s5",Tw("N5","center"))-0.02,sfx="stampbig"),
      Sprite(chip("85°C AT THE CENTER",34,bg=RED,fg=WHT),(0.42,0.215),rel("s5",Tw("N5","center")),anim="none",sfx=None))
for i in range(5):
    s.add(Sprite(timer_ring(0.25*i if i<4 else 1.0,"1 MIN",200,col=RED),(0.33,0.31),t_min-0.3+0.15*i,t1=(t_min-0.3+0.15*(i+1) if i<4 else None),anim="pop" if i==0 else "none",sfx="tick" if i else "pop"))
# S6 hands 30 s (camera keeps hands above the caption band)
s=sc("s6",5,"G4_a",(1.30,0.52,0.60),(1.38,0.54,0.61))
t_th=rel("s6",Tw("N6","thirty"))
s.add(Particles(puff(30),(0.55,0.55),0.0,rate=6,life=1.6,vel=(0.0,-0.06),spread=0.10,grow=1.4,seed=4),
      Sprite(chip("SOAP + RUNNING WATER",30,mark="ok"),(0.53,0.385),rel("s6",Tw("N6","soap")),sfx="pop"))
for i in range(7):
    s.add(Sprite(timer_ring(i/6,"%ds"%(5*i) if i<6 else "30s",230),(0.32,0.50),t_th+0.11*i,t1=(t_th+0.11*(i+1) if i<6 else None),anim="pop" if i==0 else "none",sfx="tick" if i else "pop"))
# S7 loop: back to the opening frame, pulse on the label
s=sc("s7",6,"G1_a",C_OPEN_END,C_OPEN)
s.add(Pulse((0.485,0.45),0.17,rel("s7",Tw("N6","pack")),t1=rel("s7",Tw("N6","pack"))+0.85,col=(255,255,255),n=1,w=6))
def render(name):
    t0,s=S[name]; out=KP+A+name+".mp4"; s.render(out); return name
if __name__=="__main__":
    todo=sys.argv[1:] or list(S)
    if todo!=["plan"]:
        with Pool(4) as p: print(p.map(render,todo))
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
    for name,(t0,s) in S.items():
        c=dict(start=fr(t0),end=fr(t0+s.dur),cut=True,noHost=True,pose="P01",bg="B04",plate=dict(src=A+name+".mp4",video=True,aspect=0.5625,**{"from":dict(z=1,x=0.5,y=0.5)}),widgets=[],fx=[])
        cues.append(c); cuts.append(t0)
        for k,t in s.sfx(): sfx.append((k,t0+t))
    def W(name,w,t): w["at"]=fr(t)-cues[list(S).index(name)]["start"]; cues[list(S).index(name)]["widgets"].append(w); sfx.append((w["kind"],t))
    def FX(name,kind,t,**k): cues[list(S).index(name)]["fx"].append(dict(kind=kind,at=fr(t)-cues[list(S).index(name)]["start"],**k)); sfx.append(("fx_"+kind,t))
    FX("s1","shake",Tw("N1","eat")+0.05,dur=8,amt=10)
    FX("s3","punch",T("N3"),amt=0.07); FX("s3","flash",T("N3")+0.02,dur=6); FX("s3","shake",Tw("N3","norovirus")+0.05,dur=8,amt=12)
    s2=S["s2"][1]; x,y=s2.to_screen(rel("s2",Tw("N2","for")),0.488,0.445); W("s2",dict(kind="sparkles",x=x,y=y,size=0.2,n=8),Tw("N2","for")+0.15)
    s5=S["s5"][1]; x,y=s5.to_screen(rel("s5",Tw("N5","degrees")),0.86,0.20); W("s5",dict(kind="sparkles",x=min(0.88,x),y=y,size=0.14,n=7),Tw("N5","degrees")+0.1)
    # bear reaction (band-aid x1) on the hands scene from 'thirty'
    tb=t_30; i6=list(S).index("s6"); c6=cues[i6]; c6b=json.loads(json.dumps(c6))
    c6["end"]=fr(tb); c6b["start"]=fr(tb); c6b["cut"]=False; c6b.pop("noHost"); c6b["widgets"]=[dict(w,at=w["at"]-(fr(tb)-c6["start"])) for w in c6["widgets"] if w["at"]>=fr(tb)-c6["start"]]
    c6["widgets"]=[w for w in c6["widgets"] if w["at"]<fr(tb)-c6["start"]]
    if os.path.exists(KP+A+"s6.mp4"): subprocess.run(["ffmpeg","-v","error","-y","-ss",str(fr(tb)/30-S["s6"][0]),"-i",KP+A+"s6.mp4","-c:v","libx264","-crf","15","-pix_fmt","yuv420p",KP+A+"s6b.mp4"],check=True)
    c6b["plate"]["src"]=A+"s6b.mp4"; c6b.update(pose="P03",hostX=0.18,floorY=0.97,hostH=0.25,emotes=[dict(kind="spark",at=8)])
    sfx.append(("emote_spark",tb+8/30))
    cues.insert(i6+1,c6b)
    cues[-1]["widgets"].append(dict(kind="img",src=A+"badge1.png",w=0.24,at=4,keys=[dict(t=0,x=0.155,y=0.165,s=0.3,rot=-4),dict(t=6,x=0.155,y=0.165,s=1.08,rot=2),dict(t=9,x=0.155,y=0.165,s=1.0,rot=0)]))
    sfx.append(("pop",S["s7"][0]+4/30))
    subprocess.run(["python3","/workspace/next6/eng_test/remake/badge.py","1",KP+A+"badge1.png"],check=True,capture_output=True)
    tot=fr(MAIN)
    json.dump({"fps":30,"frames":tot,"values":[0.0]*tot},open(KP+A+"envelope.json","w"))
    tl={"fps":30,"width":1080,"height":1920,"durationInFrames":tot,"envelope":A+"envelope.json","label":None,"seed":7,"mouth":False,"cuts":True,"loopWhip":0,"cues":cues}
    json.dump(tl,open(KP+A+"timeline.json","w"),indent=1)
    e.subs()
    json.dump(dict(place={k:v["at"] for k,v in e.words().items()},sfx=sfx,cuts=cuts,MAIN=MAIN,TOT=MAIN,loop=True,subs=f"{e.P}/{e.slug}-en-tall.subs.json"),open(e.D+"/mixplan.json","w"))
    print("timeline ok",tot,"frames",MAIN,"s")
