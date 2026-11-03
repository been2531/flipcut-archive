import sys; sys.path.insert(0,"/workspace/lean_main/next6/eng_test/remake")
from lib2 import *
from ig import *
from lib import W as WW, H as HH
e,P,CH,LB=setup("e4-bear","ep.py"); T,Tw=e.T,e.Tw
KPUB="/workspace/wt-pair1/packages/kinetic/public/"; NP=KPUB+"host/ep/multitap/N1.jpg"
N1=e.asset(NP,"N1.jpg"); N2="host/ep/multitap/N2.png"; PAW="host/ep/multitap/paw.png"; AR=N1["aspect"]
def mp(ix,iy,z,fx,fy):
    cw=WW if WW/HH>AR else HH*AR; ch=cw/AR; iw,ih=cw*z,ch*z
    left=min(max(WW/2-fx*iw,WW-iw),0); top=min(max(HH/2-fy*ih,HH-ih),0)
    return round((left+ix*iw)/WW,4), round((top+iy*ih)/HH,4)
# ---- plates (room art in the lower half)
im=bga(NP,srcy=0.55); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"WHAT THE BEAR DID",40)
card(im,(X(0.04),Y(0.19),X(0.96),Y(0.55)),fill=(30,40,80),outline=(90,110,170)); d=ImageDraw.Draw(im)
icon(d,"heater",X(0.16),Y(0.30),200); text(d,(X(0.16),Y(0.395)),"HEATER",40,fill=ORG)
icon(d,"strip",X(0.52),Y(0.27),320,glow=True); text(d,(X(0.52),Y(0.31)),"STRIP",40,fill=YEL)
icon(d,"strip",X(0.52),Y(0.43),320); text(d,(X(0.52),Y(0.47)),"ANOTHER STRIP",40)
icon(d,"socket",X(0.86),Y(0.43),170); text(d,(X(0.86),Y(0.50)),"WALL",40)
CHAIN=P("chain.jpg",im)
im=bga(NP,srcy=0.55); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"SOUTH KOREA · 2018–2022",40)
text(d,(X(0.5),Y(0.255)),"2,390",250,fill=(255,61,69),stroke=8,sc=(90,10,20))
text(d,(X(0.5),Y(0.335)),"ELECTRIC HEATING FIRES",54)
card(im,(X(0.05),Y(0.37),X(0.95),Y(0.555)),fill=WHT,r=30); d=ImageDraw.Draw(im)
for i,(ic,t,v) in enumerate((("heater","ELECTRIC HEATERS",1211),("pill","HEATING PADS",1179))):
    y=Y(0.415+0.085*i)
    if ic=="heater": icon(d,"heater",X(0.12),y,95)
    else: d.rounded_rectangle([X(0.07),y-Y(0.018),X(0.17),y+Y(0.018)],radius=12*S,fill=(255,150,80),outline=(180,90,40),width=3*S)
    text(d,(X(0.21),y-Y(0.018)),t,36,fill=INK,anchor="lm"); bw=X(0.5)*v/1211
    d.rounded_rectangle([X(0.21),y+Y(0.004),X(0.21)+bw,y+Y(0.03)],radius=10*S,fill=RED if i==0 else ORG)
    text(d,(X(0.21)+bw+X(0.02),y+Y(0.017)),f"{v:,}",40,fill=INK,anchor="lm")
STAT=P("stat2390.jpg",im)
im=bga(NP,srcy=0.55); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"WHEN THEY HAPPEN",40)
card(im,(X(0.04),Y(0.19),X(0.96),Y(0.55)),fill=WHT); d=ImageDraw.Draw(im)
text(d,(X(0.5),Y(0.27)),"42%",200,fill=RED); text(d,(X(0.5),Y(0.335)),"in just 2 months",46,fill=INK,bold=False)
mo="JFMAMJJASOND"
for i,c in enumerate(mo):
    x=X(0.09+i*0.0745); hot=i in (0,11)
    d.rounded_rectangle([x,Y(0.37),x+X(0.062),Y(0.47)],radius=12*S,fill=RED if hot else (215,218,228))
    text(d,(x+X(0.031),Y(0.495)),c,40,fill=RED if hot else (130,130,140))
text(d,(X(0.5),Y(0.53)),"DEC + JAN = 994 of 2,390",38,fill=INK)
MON=P("months.jpg",im)
im=bga(NP,srcy=0.55); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"TOP CAUSES",40)
card(im,(X(0.04),Y(0.19),X(0.96),Y(0.55)),fill=WHT); d=ImageDraw.Draw(im)
for i,(t,v,col) in enumerate((("CARELESSNESS",45,RED),("ELECTRICAL",31,(120,130,160)),("MECHANICAL",19,(160,165,185)))):
    y=Y(0.235+0.085*i); text(d,(X(0.09),y),t,46 if i==0 else 38,fill=col if i==0 else INK,anchor="lm")
    bw=X(0.62)*v/45; d.rounded_rectangle([X(0.09),y+Y(0.02),X(0.09)+bw,y+Y(0.05)],radius=12*S,fill=col); text(d,(X(0.09)+bw+X(0.02),y+Y(0.035)),f"{v}%",44,fill=INK,anchor="lm")
d.line([(X(0.08),Y(0.47)),(X(0.92),Y(0.47))],fill=(220,220,228),width=3*S)
icon(d,"heater",X(0.16),Y(0.51),80); arrow(d,(X(0.26),Y(0.51)),(X(0.36),Y(0.51)),col=RED,w=10,head=28); icon(d,"person",X(0.44),Y(0.51),80,col=(120,130,160))
text(d,(X(0.53),Y(0.51)),"left on, walked away",36,fill=INK,anchor="lm",bold=False)
CAUSE=P("cause.jpg",im)
FR=CH("c_fire.png","FIRE RISK",36,bgc=RED)
OFF=LB("c_off.png",["LEAVING? DONE?","switch it OFF"],size=46,w=470,accent=GRN)
BH=dict(keepHost=True,hostX=0.40,floorY=0.66,hostH=0.30)
s=[]
sx,sy=mp(0.665,0.60,1.6,0.66,0.55)
s.append(dict(start=0.0,plate=e.plate(N1,1.5,0.66,0.55,1.65,0.66,0.55),fx=[dict(kind="punch",at=0.0,amt=0.05)],
     widgets=[dict(kind="heat",at=0.0,x=sx,y=sy,w=0.42,h=0.3,strength=1.2),dict(kind="ripple",at=0.3,x=sx,y=sy,size=0.25,n=3,gap=6,color="#FF8A28")]))
s.append(dict(start=Tw("N1","asleep"),pose="P08",**BH,beats=[dict(at=Tw("N1","fire"),pose="P02",hostH=0.40)],
     emotes=[dict(kind="bang",at=Tw("N1","fire")+0.05),dict(kind="sweat",at=Tw("N1","fire")+0.4)],
     widgets=[pop(*FR,Tw("N1","fire"),0.62,0.2,rot=-4)],
     fx=[dict(kind="punch",at=Tw("N1","fire"),amt=0.1),dict(kind="shake",at=Tw("N1","fire"),dur=0.3,amt=12)]))
s.append(dict(start=T("N2"),plate=e.plate(CHAIN,1.0,0.5,0.4,1.05,0.5,0.4),
     widgets=[dict(kind="ripple",at=Tw("N2","heater"),x=0.16,y=0.30,size=0.18,n=2,gap=5,color="#FF8A28"),
              dict(kind="path",at=Tw("N2","in"),dur=0.5,pts=[[0.16,0.36],[0.30,0.30],[0.36,0.28]],color="#FFD400",width=1.0),
              dict(kind="path",at=Tw("N2","plugged"),dur=0.5,pts=[[0.52,0.30],[0.52,0.40]],color="#FFD400",width=1.0),
              dict(kind="stampX",at=Tw("N2","another")+0.1,x=0.52,y=0.37,size=0.5,rot=-8)],
     fx=[dict(kind="shake",at=Tw("N2","another")+0.15,dur=0.3,amt=12)]))
s.append(dict(start=T("N3"),plate=e.plate(STAT,1.0,0.5,0.4,1.04,0.5,0.4),
     widgets=[dict(kind="ripple",at=Tw("N3","two"),x=0.5,y=0.255,size=0.42,n=3,gap=5,color="#FF5A5A"),dict(kind="sparkles",at=Tw("N3","electric"),x=0.85,y=0.43,size=0.12,n=6)],
     fx=[dict(kind="punch",at=Tw("N3","two"),amt=0.05,ox=0.5,oy=0.255)]))
s.append(dict(start=T("N4"),plate=e.plate(MON,1.0,0.5,0.4,1.04,0.5,0.4),
     widgets=[dict(kind="ripple",at=Tw("N4","december"),x=0.9,y=0.42,size=0.15,n=2,gap=5,color="#FF5A5A"),dict(kind="ripple",at=Tw("N4","january"),x=0.12,y=0.42,size=0.15,n=2,gap=5,color="#FF5A5A")],
     fx=[dict(kind="punch",at=T("N4"),amt=0.05,ox=0.5,oy=0.27)]))
gx,gy=0.64,0.585; sx,sy=mp(0.665,0.60,2.55,gx,gy)
s.append(dict(start=T("N5"),plate=e.plate(N1,2.4,gx,gy,2.7,gx,gy,br=0.82),
     widgets=[dict(kind="heat",at=T("N5"),x=sx,y=sy,w=0.6,h=0.35,strength=1.3),dict(kind="gauge",at=T("N5")+0.1,x=0.33,y=0.30,size=0.5,to=1.22,label="Rated load",warn="OVERLOAD")],
     fx=[dict(kind="shake",at=Tw("N5","overheat"),dur=0.35,amt=8)]))
t0=Tw("N5","overheat")+0.45
s.append(dict(start=t0,pose="P10",keepHost=True,hostX=0.64,floorY=0.66,hostH=0.32,bandaids=1,bandaidAt=12,
     props=[dict(src=N2,x=0.27,y=0.50,w=0.26,rot=-4)],emotes=[dict(kind="sweat",at=t0+0.2)],
     fx=[dict(kind="flash",at=t0,dur=0.14,amt=0.8),dict(kind="shake",at=t0,dur=0.4,amt=16)],
     widgets=[dict(kind="smoke",at=t0,x=0.27,y=0.42,size=0.15,dur=1.2,puff=True)]))
s.append(dict(start=T("N6"),plate=e.plate(CAUSE,1.0,0.5,0.4,1.04,0.5,0.4),
     widgets=[dict(kind="ripple",at=Tw("N6","carelessness"),x=0.5,y=0.255,size=0.3,n=2,gap=5,color="#FF5A5A"),dict(kind="check",at=Tw("N6","carelessness")+0.1,x=0.9,y=0.235,size=0.08),
              dict(kind="ripple",at=Tw("N6","walking"),x=0.44,y=0.51,size=0.12,n=2,gap=5,color="#FFD400")]))
z,swx,swy=2.1,0.30,0.665
ox,oy=mp(0.255,0.675,z,swx,swy); WP=0.58; cxp=ox+0.113*WP; cyp=oy-0.585*WP*WW/HH; ta=Tw("N7","off")-0.3
s.append(dict(start=T("N7"),plate=e.plate(N1,2.1,swx,swy,2.15,swx,swy),
     widgets=[dict(kind="heat",at=T("N7"),until=ta+0.38,x=ox,y=oy,w=0.3,h=0.14,strength=0.9),
              dict(kind="img",at=ta,src=PAW,w=0.58,keys=[dict(t=0.0,x=cxp+0.06,y=cyp-0.3,rot=152),dict(t=0.28,x=cxp,y=cyp-0.015,rot=150),dict(t=0.36,x=cxp,y=cyp+0.005,rot=150,s=0.985),dict(t=0.72,x=cxp+0.03,y=cyp-0.16,rot=151)]),
              dict(kind="shade",at=ta+0.38,to=0.38,dur=0.2),pop(*OFF,Tw("N7","off")+0.1,0.5,0.2,rot=-2)],
     fx=[dict(kind="punch",at=ta+0.36,amt=0.04,ox=ox,oy=oy)]))
s.append(dict(start=Tw("N7","done")-0.6,pose="P08",keepHost=True,hostX=0.42,floorY=0.66,hostH=0.24,bandaids=1,emotes=[dict(kind="zzz",at=Tw("N7","done")-0.4)],widgets=[pop(*OFF,Tw("N7","done")-0.6,0.5,0.2,rot=-2)]))
e.build_plan(s,bandaids=1)
if sys.argv[1]=="build": e.build(); finish(e,None)
