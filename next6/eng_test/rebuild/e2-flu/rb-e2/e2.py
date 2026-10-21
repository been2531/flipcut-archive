import sys, json, os
sys.path.insert(0,"/workspace/next6/eng_test/rebuild/lib"); sys.path.insert(0,"/workspace/next6/eng_test/remake")
import lib; lib.ROOT="/workspace/next6/eng_test/rebuild/e2-flu"; lib.TAIL=0.25; lib.END=0.0
from scene import *
import epmain
exec(open(os.path.dirname(os.path.abspath(__file__))+"/lines.py").read())
e=lib.Ep("rb-e2",L,"",""); e.words(); T,Tw=e.T,e.Tw
ART="/workspace/next6/eng_test/rebuild/e2-flu/E2-%s.jpg"
KP="/workspace/wt-pair1/packages/kinetic/public/"; A="host/ep/rb-e2/"; os.makedirs(KP+A,exist_ok=True)
MAIN=e.MAIN
t_loop=Tw("N6","because")-0.05
b=[0.0,T("N2"),T("N3"),T("N4"),T("N5"),T("N6"),t_loop,MAIN]
C_OPEN=(1.15,0.50,0.58); C_OPEN_END=(1.25,0.50,0.57)
S={}
def sc(name,i,art,c0,c1): S[name]=(b[i],Scene(ART%art,round(b[i+1]-b[i],3),c0,c1)); return S[name][1]
def rel(name,t): return round(t-S[name][0],3)
# S1 hook: covered without a test
s=sc("s1",0,"G1_a",C_OPEN,C_OPEN_END)
s.add(Sprite(chip("FLU MEDICINE",38,bg=WHT,fg=INK),(0.50,0.312),rel("s1",Tw("N1","flu")),sfx="pop"),
      Sprite(chip("COVERED",38,mark="ok"),(0.66,0.36),rel("s1",Tw("N1","covered")),sfx="pop"),
      Sprite(chip("TEST",38,bg=WHT,fg=INK),(0.33,0.36),rel("s1",Tw("N1","without")),sfx="pop"))
# S2 the switch + date
s=sc("s2",1,"G1_b",(1.10,0.50,0.55),(1.20,0.52,0.53))
t_on=rel("s2",Tw("N2","on"))
s.add(Sprite(switch(False,170),(0.24,0.32),0.05,t1=t_on,sfx="pop"),
      Sprite(switch(True,170),(0.24,0.32),t_on,anim="none",sfx="tick"),
      Sprite(chip("FLU SEASON DECLARED",32,bg=RED,fg=WHT),(0.60,0.26),rel("s2",Tw("N2","declared")),sfx="stampbig"),
      Sprite(calendar("SEP","11",250),(0.72,0.365),rel("s2",Tw("N2","september")),anim="swing",rot=4,sfx="pop"),
      Sprite(chip("2026",30,bg=NAVY,fg=WHT),(0.48,0.365),rel("s2",Tw("N2","september"))+0.25,sfx="pop"))
# S3 the rule: flow drawn above the pill box
s=sc("s3",2,"G2_b",(1.05,0.50,0.50),(1.12,0.52,0.48))
t_hr=rel("s3",Tw("N3","highrisk")); t_cov=rel("s3",Tw("N3","covers")); t_av=rel("s3",Tw("N3","antivirals")); t_sy=rel("s3",Tw("N3","suspected"))
s.add(Sprite(chip("HIGH-RISK",32,bg=NAVY,fg=WHT),(0.22,0.215),t_hr,sfx="pop"),
      Line([(0.345,0.215),(0.395,0.215)],t_av-0.25,0.2,col=INK,w=7,head=26,sfx="path"),
      Sprite(chip("ANTIVIRALS",32,bg=WHT,fg=INK),(0.52,0.215),t_av,sfx="pop"),
      Line([(0.645,0.215),(0.70,0.215)],t_av+0.15,0.2,col=INK,w=7,head=26,sfx=None),
      Sprite(chip("COVERED",32,mark="ok"),(0.81,0.215),t_cov,sfx="pop"),
      Line([(0.53,0.24),(0.55,0.34)],t_av+0.1,0.25,col=WHT,w=5,dot=8,sfx=None),
      Pulse((0.55,0.43),0.14,t_av,t1=t_av+1.8,col=(255,255,255),n=2,w=5),
      Sprite(chip("BASED ON SUSPECTED SYMPTOMS",32,bg=YEL,fg=INK),(0.50,0.285),t_sy,sfx="pop"))
# S4 who is high-risk
s=sc("s4",3,"G3_a",(1.0,0.50,0.50),(1.04,0.50,0.49))
s.add(Sprite(chip("HIGH-RISK",36,bg=NAVY,fg=WHT),(0.50,0.215),0.1,sfx="pop"),
      Sprite(chip("KIDS",36,bg=YEL,fg=INK),(0.135,0.335),rel("s4",Tw("N4","kids")),sfx="pop"),
      Sprite(chip("PREGNANT",34,bg=YEL,fg=INK),(0.37,0.335),rel("s4",Tw("N4","pregnant")),sfx="pop"),
      Sprite(chip("65+",40,bg=YEL,fg=INK),(0.605,0.335),rel("s4",Tw("N4","sixtyfive")),sfx="pop"),
      Sprite(chip("CHRONIC ILLNESS",28,bg=YEL,fg=INK),(0.80,0.30),rel("s4",Tw("N4","chronic")),sfx="pop"))
# S5 definition: fever 38 + cough or sore throat
s=sc("s5",4,"G1_b",(1.25,0.47,0.47),(1.32,0.47,0.46))
t_f=rel("s5",Tw("N5","fever")); t_38=rel("s5",Tw("N5","degrees"))
vals=[34,35,36,37,38]; ts=[t_f+(t_38-t_f)*i/(len(vals)-1) for i in range(len(vals))]
for i,(v,tt) in enumerate(zip(vals,ts)):
    s.add(Sprite(thermo(v,380,goal=38,top_v=40.5),(0.70,0.33),tt,t1=(ts[i+1] if i+1<len(vals) else None),anim="pop" if i==0 else "none",sfx="tick" if i else "pop"))
s.add(Sprite(chip("FEVER 38°C+",34,bg=RED,fg=WHT),(0.36,0.27),t_38,sfx="stampbig"),
      Sprite(chip("+ COUGH",32,bg=WHT,fg=INK),(0.28,0.33),rel("s5",Tw("N5","cough")),sfx="pop"),
      Sprite(chip("OR SORE THROAT",32,bg=WHT,fg=INK),(0.36,0.385),rel("s5",Tw("N5","sore")),sfx="pop"))
# S6 the doctor decides: pan from the coat to the pill box
s=sc("s6",5,"G2_b",(1.30,0.70,0.40),(1.12,0.58,0.45))
s.add(Sprite(chip("THE DOCTOR DECIDES",32,bg=NAVY,fg=WHT),(0.62,0.215),rel("s6",Tw("N6","doctor")),sfx="pop"),
      Sprite(chip("SEE ONE EARLY",34,mark="ok"),(0.50,0.29),rel("s6",Tw("N6","see")),sfx="pop"))
# S7 loop
s=sc("s7",6,"G1_a",C_OPEN_END,C_OPEN)
def extra(W,FX):
    s1=S["s1"][1]; tt=Tw("N1","test"); x,y=s1.to_screen(rel("s1",tt),0.40,0.345); W("s1",dict(kind="stampX",x=x,y=y,size=0.085,rot=-8),tt+0.05)
    FX("s1","shake",tt+0.08,dur=8,amt=10)
    FX("s2","punch",T("N2")+0.0,amt=0.04)
    s2=S["s2"][1]; tt=Tw("N2","september"); x,y=s2.to_screen(rel("s2",tt),0.72,0.365); W("s2",dict(kind="ripple",x=x,y=y,size=0.16,n=2,gap=4,color="#E8323C"),tt+0.1)
    FX("s3","punch",T("N3"),amt=0.06); FX("s3","flash",T("N3")+0.02,dur=5)
    s3=S["s3"][1]; tt=Tw("N3","covers"); x,y=s3.to_screen(rel("s3",tt),0.80,0.215); W("s3",dict(kind="sparkles",x=min(0.86,x),y=y,size=0.12,n=6),tt+0.1)
    s4=S["s4"][1]
    for wd,ix in (("kids",0.135),("pregnant",0.37),("sixtyfive",0.605),("chronic",0.825)):
        tt=Tw("N4",wd); x,y=s4.to_screen(rel("s4",tt),ix,0.45); W("s4",dict(kind="ripple",x=x,y=y,size=0.12,n=1,gap=4,color="#FFD600"),tt+0.05)
    s5=S["s5"][1]; tt=Tw("N5","degrees"); x,y=s5.to_screen(rel("s5",tt),0.70,0.20); W("s5",dict(kind="sparkles",x=min(0.86,x),y=y,size=0.12,n=6),tt+0.1)
epmain.run(S,e,KP,A,T,Tw,extra,None,0)
