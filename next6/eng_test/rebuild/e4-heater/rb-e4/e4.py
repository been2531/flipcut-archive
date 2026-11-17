import sys, json, os
sys.path.insert(0,"/workspace/next6/eng_test/rebuild/lib"); sys.path.insert(0,"/workspace/next6/eng_test/remake")
import lib; lib.ROOT="/workspace/next6/eng_test/rebuild/e4-heater"; lib.TAIL=0.25; lib.END=0.0
from scene import *
import epmain
exec(open(os.path.dirname(os.path.abspath(__file__))+"/lines.py").read())
e=lib.Ep("rb-e4",L,"",""); e.words(); T,Tw=e.T,e.Tw
ART="/workspace/next6/eng_test/rebuild/e4-heater/E4-%s.jpg"
KP="/workspace/wt-pair1/packages/kinetic/public/"; A="host/ep/rb-e4/"; os.makedirs(KP+A,exist_ok=True)
MAIN=e.MAIN
t_loop=Tw("N7","because")-0.05
b=[0.0,T("N2"),T("N3"),T("N4"),T("N5"),T("N6"),T("N7"),t_loop,MAIN]
C_OPEN=(1.30,0.42,0.50); C_OPEN_END=(1.42,0.52,0.48)
S={}
def sc(name,i,art,c0,c1): S[name]=(b[i],Scene(ART%art,round(b[i+1]-b[i],3),c0,c1)); return S[name][1]
def rel(name,t): return round(t-S[name][0],3)
MV=[5.8]*12; MV[11]=20; MV[0]=21   # MOIS: Dec 20%, Jan 21%; other months shown as their average share
# S1 hook: 42% ring on the wall of the winter bedroom (camera travels heater -> bed)
s=sc("s1",0,"G1_b",C_OPEN,C_OPEN_END)
s.add(Sprite(donut("42%",330,hl=(11,0),sub="DEC + JAN",col=RED),(0.60,0.345),rel("s1",Tw("N1","fortytwo")),sfx="stampbig"),
      Pulse((0.60,0.345),0.17,rel("s1",Tw("N1","months")),t1=rel("s1",Tw("N1","months"))+1.5,col=(232,50,60),n=2,w=6))
# S2 the count: big number, split bar, leaders to the heater and the heating pad
s=sc("s2",1,"G1_b",(1.06,0.50,0.50),(1.16,0.46,0.52))
t_n=rel("s2",Tw("N2","two")); steps=["0","400","900","1,400","1,900","2,390"]
for i,v in enumerate(steps):
    s.add(Sprite(bignum(v,170),(0.55,0.275),t_n+0.15*i,t1=(t_n+0.15*(i+1) if i+1<len(steps) else None),anim="pop" if i==0 else "none",sfx="tick" if i else "pop"))
s.add(Sprite(chip("FIRES",38,bg=RED,fg=WHT),(0.55,0.34),t_n+0.9,sfx="pop"),
      Sprite(stackbar(1211,1179,"1,211","1,179",w=640),(0.55,0.39),rel("s2",Tw("N2","heaters")),sfx="pop"),
      Line([(0.40,0.41),(0.26,0.46)],rel("s2",Tw("N2","heaters"))+0.1,0.3,col=(255,140,60),w=8,dot=10,sfx=None),
      Sprite(chip("HEATERS",34,bg=(255,140,60),fg=WHT),(0.24,0.45),rel("s2",Tw("N2","heaters"))+0.2,sfx="pop"),
      Line([(0.68,0.41),(0.70,0.47)],rel("s2",Tw("N2","pads")),0.3,col=(120,170,240),w=8,dot=10,sfx=None),
      Sprite(chip("HEATING PADS",34,bg=(120,170,240),fg=WHT),(0.70,0.46),rel("s2",Tw("N2","pads"))+0.1,sfx="pop"),
      Sprite(chip("2018–2022",30,bg=NAVY,fg=WHT),(0.27,0.34),rel("s2",Tw("N2","five")),sfx="pop"))
# S3 the peak: month chart over the frosty window
s=sc("s3",2,"G1_b",(1.22,0.45,0.40),(1.30,0.48,0.40))
s.add(Particles(snowflake(30),(0.22,0.16),0.0,rate=8,life=1.6,vel=(0.01,0.06),spread=0.16,grow=0.0,seed=7),
      Sprite(months((11,0),w=480,vals=MV),(0.54,0.32),0.05,sfx="pop",drift=(-0.004,0.0)),
      Sprite(chip("PEAK",44,bg=RED,fg=WHT),(0.54,0.215),rel("s3",Tw("N3","peak")),sfx="stampbig"))
# S4 the cause: heater left on, door open; pan heater -> door
s=sc("s4",3,"G2_b",(1.35,0.33,0.52),(1.15,0.55,0.50))
t_br=rel("s4",Tw("N4","broken")); t_ca=rel("s4",Tw("N4","carelessness"))
s.add(Sprite(chip("BROKEN HEATER?",40,mark="no"),(0.42,0.27),t_br,t1=t_ca-0.05,sfx="pop"),
      Sprite(causebars(0,w=720),(0.50,0.315),t_ca,sfx="stampbig"))
# S5 leaving it on and walking away: footsteps to the open door
s=sc("s5",4,"G2_b",(1.20,0.55,0.52),(1.30,0.66,0.50))
s.add(Sprite(chip("LEFT ON",42,bg=RED,fg=WHT),(0.40,0.45),0.05,sfx="pop"),
      Pulse((0.30,0.62),0.10,0.05,t1=2.0,col=(255,150,60),n=2,w=6),
      Line([(0.38,0.66),(0.50,0.64),(0.62,0.60),(0.72,0.55)],rel("s5",Tw("N5","walking")),0.6,col=WHT,w=9,dash=20,head=34,sfx="whoosh"))
# S6 second cause: electrical (wide room)
s=sc("s6",5,"G2_a",(1.10,0.45,0.48),(1.18,0.52,0.47))
s.add(Sprite(causebars(1,w=720),(0.50,0.26),0.0,anim="fade",sfx=None),
      Pulse((0.33,0.27),0.07,rel("s6",Tw("N6","second")),t1=rel("s6",Tw("N6","second"))+1.2,col=(232,50,60),n=1,w=5))
# S7 the habit: paw switches it off, vent glow goes out
s=sc("s7",6,"G3_a",(1.10,0.50,0.50),(1.25,0.53,0.45))
t_off=rel("s7",Tw("N7","off"))
s.add(Tint((0.55,0.80),0.21,0.05,0.0,t1=t_off,col=(255,150,40),alpha=0.45),
      Sprite(chip("OFF",60,bg=INK,fg=WHT),(0.30,0.26),t_off,sfx="click"),
      Sprite(chip("WHEN YOU LEAVE",40,mark="ok"),(0.40,0.33),rel("s7",Tw("N7","leave")),sfx="pop"),
      Sprite(chip("WHEN YOU'RE DONE",40,mark="ok"),(0.42,0.39),rel("s7",Tw("N7","done")),sfx="pop"))
# S8 loop
s=sc("s8",7,"G1_b",C_OPEN_END,C_OPEN)
def extra(W,FX):
    FX("s1","punch",Tw("N1","fortytwo")+0.05,amt=0.05)
    FX("s3","punch",T("N3"),amt=0.06); FX("s3","flash",T("N3")+0.02,dur=5)
    FX("s4","shake",Tw("N4","carelessness")+0.05,dur=8,amt=10)
    s7=S["s7"][1]; tt=Tw("N7","off"); x,y=s7.to_screen(rel("s7",tt),0.30,0.26); W("s7",dict(kind="ripple",x=x,y=y,size=0.14,n=2,gap=4,color="#FFFFFF"),tt+0.05)
epmain.run(S,e,KP,A,T,Tw,extra,("s5",Tw("N5","walking")-0.05,0.18,"P02","sweat"),1)
