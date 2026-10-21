import sys, json, os
sys.path.insert(0,"/workspace/next6/eng_test/rebuild/lib"); sys.path.insert(0,"/workspace/next6/eng_test/remake")
import lib; lib.ROOT="/workspace/next6/eng_test/rebuild/e1-octopus"; lib.TAIL=0.25; lib.END=0.0
from scene import *
import epmain
exec(open(os.path.dirname(os.path.abspath(__file__))+"/lines.py").read())
e=lib.Ep("rb-e1",L,"",""); e.words(); T,Tw=e.T,e.Tw
ART="/workspace/next6/eng_test/rebuild/e1-octopus/E1-%s.jpg"
KP="/workspace/wt-pair1/packages/kinetic/public/"; A="host/ep/rb-e1/"; os.makedirs(KP+A,exist_ok=True)
MAIN=e.MAIN
t_loop=Tw("N7","because")-0.05
b=[0.0,T("N2"),T("N3"),T("N4"),T("N5"),T("N6"),T("N7"),t_loop,MAIN]
C_OPEN=(1.30,0.50,0.615); C_OPEN_END=(1.40,0.50,0.60)
CORDS=[[(0.36,0.50),(0.20,0.47),(0.12,0.42),(0.11,0.34),(0.09,0.30)],
       [(0.40,0.47),(0.33,0.45),(0.27,0.44)],
       [(0.62,0.47),(0.68,0.44),(0.73,0.40)],
       [(0.72,0.52),(0.82,0.48),(0.90,0.46)],
       [(0.33,0.62),(0.22,0.66),(0.20,0.72),(0.14,0.76)],
       [(0.30,0.56),(0.12,0.53),(0.04,0.57)]]
S={}
def sc(name,i,art,c0,c1): S[name]=(b[i],Scene(ART%art,round(b[i+1]-b[i],3),c0,c1)); return S[name][1]
def rel(name,t): return round(t-S[name][0],3)
# S1 hook: the octopus, cords light up like tentacles
s=sc("s1",0,"G1_a",C_OPEN,C_OPEN_END)
s.add(Pulse((0.52,0.555),0.20,0.15,t1=2.6,col=(232,50,60),n=2,w=7))
s.add(Sprite(chip("OCTOPUS?",44,bg=RED,fg=WHT),(0.50,0.41),rel("s1",Tw("N1","octopus")),sfx="stampbig"))
# S2 nickname: pull back, label + arrow
s=sc("s2",1,"G1_a",(1.12,0.50,0.56),(1.06,0.50,0.53))
s.add(Sprite(chip("\"OCTOPUS\" =",48,bg=NAVY,fg=WHT),(0.33,0.27),0.1,sfx="pop"),
      Line([(0.38,0.30),(0.46,0.36),(0.50,0.44)],0.35,0.3,col=WHT,w=9,head=34,sfx="path"),
      Sprite(chip("1 POWER STRIP",40,bg=WHT,fg=INK),(0.70,0.27),rel("s2",Tw("N2","one")),sfx="pop"),
      Sprite(chip("TOO MANY CORDS",40,mark="no"),(0.66,0.335),rel("s2",Tw("N2","cords")),sfx="pop"))
# S3 the count, big number over the room; the strip sits below the captions
s=sc("s3",2,"G1_b",(1.20,0.50,0.43),(1.28,0.50,0.42))
t_n=rel("s3",Tw("N3","three")); steps=[0,40,90,150,220,290,350,387]
for i,v in enumerate(steps):
    s.add(Sprite(bignum(str(v),150),(0.50,0.29),t_n+0.13*i,t1=(t_n+0.13*(i+1) if i+1<len(steps) else None),anim="pop" if i==0 else "none",sfx="tick" if i else "pop"))
s.add(Sprite(chip("ACCIDENTS",32,bg=RED,fg=WHT),(0.50,0.375),t_n+0.9,sfx="pop"),
      Sprite(chip("POWER STRIPS · OUTLETS · PLUGS",24,bg=WHT,fg=INK),(0.50,0.425),rel("s3",Tw("N3","power")),sfx="pop"),
      Sprite(chip("2020–2024",30,bg=NAVY,fg=WHT),(0.50,0.215),rel("s3",Tw("N3","five")),sfx="pop"))
# S4 burns: close on the strip's face, half-ring, heat shimmer
s=sc("s4",3,"G1_a",(1.60,0.47,0.62),(1.70,0.47,0.62))
s.add(Particles(puff(40),(0.47,0.56),0.0,rate=6,life=1.2,vel=(0.0,-0.07),spread=0.10,grow=1.2,seed=9),
      Sprite(donut("48.3%",200,frac=0.483,sub="BURNS",col=RED),(0.47,0.475),rel("s4",Tw("N4","half"))-0.1,sfx="pop"),
      Sprite(chip("OF INJURIES",28,bg=WHT,fg=INK),(0.47,0.545),rel("s4",Tw("N4","burns")),sfx="crackle"))
# S5 strip into strip: the chain, load meter climbs, joint crossed out
s=sc("s5",4,"G2_a",(1.12,0.50,0.554),(1.18,0.50,0.56))
t_cl=rel("s5",Tw("N5","classic")); t_an=rel("s5",Tw("N5","another"))
s.add(Line([(0.11,0.47),(0.32,0.47),(0.57,0.47),(0.80,0.44)],t_cl,0.9,col=YEL,w=10,dash=24,head=36,sfx="path"))
for i,f in enumerate([0.2,0.4,0.6,0.8,1.0]):
    s.add(Sprite(meter(f,"LOAD",400),(0.50,0.36),t_an-0.2+0.18*i,t1=(t_an-0.2+0.18*(i+1) if i<4 else None),anim="pop" if i==0 else "none",sfx="tick" if i else "pop"))
s.add(Sprite(chip("STRIP INTO STRIP",34,mark="no",bg=RED,fg=WHT),(0.50,0.29),t_an+0.7,sfx="zap"))
# S6 the fix: heater straight into the wall
s=sc("s6",5,"G3_b",(1.15,0.55,0.565),(1.22,0.58,0.56))
s.add(Sprite(chip("WALL OUTLET, ALONE",34,mark="ok"),(0.58,0.31),rel("s6",Tw("N6","wall")),sfx="pop"),
      Line([(0.75,0.335),(0.88,0.41)],rel("s6",Tw("N6","wall")),0.25,col=GRN,w=9,head=32,sfx=None))
# S7 check the rating + cords
s=sc("s7",6,"G4_a",(1.25,0.42,0.47),(1.15,0.45,0.50))
t_r=rel("s7",Tw("N7","rating"))
s.add(Sprite(sticker_text("MAX ? W",w=330,col=INK),(0.31,0.43),t_r,anim="drop",rot=-8,sfx="stampbig"),
      Sprite(chip("CHECK THE RATING",38,bg=YEL,fg=INK),(0.42,0.27),t_r-0.1,t1=rel("s7",Tw("N7","don't"))-0.05,sfx="pop"),
      Line([(0.36,0.29),(0.32,0.37)],t_r,0.2,t1=rel("s7",Tw("N7","don't"))-0.05,col=WHT,w=7,dot=10,sfx=None),
      Sprite(chip("DON'T CRUSH CORDS",38,mark="no"),(0.44,0.27),rel("s7",Tw("N7","don't")),sfx="pop"))
# S8 loop
s=sc("s8",7,"G1_a",C_OPEN_END,C_OPEN)
def extra(W,FX):
    FX("s1","shake",Tw("N1","octopus")+0.05,dur=8,amt=10)
    FX("s3","punch",T("N3"),amt=0.06); FX("s3","flash",T("N3")+0.02,dur=5)
    FX("s4","shake",Tw("N4","burns")+0.05,dur=10,amt=8)
    s5=S["s5"][1]; tt=Tw("N5","another")+0.7; x,y=s5.to_screen(rel("s5",tt),0.445,0.58); W("s5",dict(kind="stampX",x=x,y=y,size=0.12,rot=-6),tt); FX("s5","shake",tt+0.05,dur=8,amt=10)
    s6=S["s6"][1]; tt=Tw("N6","alone"); x,y=s6.to_screen(rel("s6",tt),0.18,0.60); W("s6",dict(kind="stampX",x=x,y=y,size=0.10,rot=6),tt)
    tt=Tw("N6","wall"); x,y=s6.to_screen(rel("s6",tt),0.90,0.47); W("s6",dict(kind="check",x=min(0.86,x),y=y-0.06,size=0.08),tt+0.2)
epmain.run(S,e,KP,A,T,Tw,extra,("s6",Tw("N6","wall")-0.05,0.20,"P03"),0)
