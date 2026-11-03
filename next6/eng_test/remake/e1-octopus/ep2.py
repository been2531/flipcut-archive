import sys; sys.path.insert(0,"/workspace/lean_main/next6/eng_test/remake")
from lib import Ep, KP
import ig
from ig import *
exec(open("ep.py").read().split("e=Ep(")[0])   # reuse L
e=Ep("e1-octopus",L,"",""); T,Tw=e.T,e.Tw; e.words()
OUT=f"{KP}/{e.A}"
def P(name,im): ig.save(im,OUT+name); return dict(src=e.A+name,aspect=1080/1920)
def CH(name,*a,**k): w=chip_png(OUT+name,*a,**k); return e.A+name,w
def LB(name,lines,**k): w=label_png(OUT+name,lines,**k); return e.A+name,w
def pop(src,w,at,x,y,rot=0,until=None):
    d=dict(kind="img",src=src,w=w,at=at,keys=[dict(t=0,x=x,y=y,s=0.3,rot=rot),dict(t=0.2,x=x,y=y,s=1.0,rot=rot)])
    if until: d["until"]=until
    return d
IMG="/workspace/next6/new3/img/multitap-heater/MU%d.png"; M=[e.asset(IMG%i) for i in range(9)]
# ---------- plates
def le(d,cx,cy,sz,col=RED):   # drawn "less than or equal"
    t=sz*S; d.line([(cx+t*0.3,cy-t*0.35),(cx-t*0.3,cy-t*0.05),(cx+t*0.3,cy+t*0.25)],fill=col,width=int(t*0.12),joint="curve"); d.line([(cx-t*0.3,cy+t*0.45),(cx+t*0.3,cy+t*0.45)],fill=col,width=int(t*0.12))
im=bga(IMG%1,srcy=0.42); d=ImageDraw.Draw(im)                                   # chain diagram
chip(d,(X(0.5),Y(0.16)),"HOW AN 'OCTOPUS' FORMS",40,bgc=RED)
card(im,(X(0.04),Y(0.19),X(0.96),Y(0.56)),fill=(30,40,80),outline=(90,110,170)); d=ImageDraw.Draw(im)
icon(d,"socket",X(0.15),Y(0.27),200); text(d,(X(0.15),Y(0.335)),"WALL",42)
icon(d,"strip",X(0.47),Y(0.27),330); text(d,(X(0.47),Y(0.315)),"STRIP 1",42)
icon(d,"strip",X(0.47),Y(0.43),330,glow=True); text(d,(X(0.47),Y(0.475)),"STRIP 2",42,fill=YEL)
icon(d,"heater",X(0.82),Y(0.43),230); text(d,(X(0.82),Y(0.52)),"HEATER",42,fill=ORG)
CHAIN=P("chain.jpg",im)
im=bga(IMG%3,srcy=0.42); d=ImageDraw.Draw(im)                                    # 387 stat card
chip(d,(X(0.5),Y(0.16)),"SOUTH KOREA · 2020–2024",40,bgc=RED)
text(d,(X(0.5),Y(0.26)),"387",320,fill=(255,61,69),stroke=8,sc=(90,10,20))
text(d,(X(0.5),Y(0.35)),"ACCIDENTS IN 5 YEARS",58)
for i,(n,lab) in enumerate((("strip","POWER STRIPS"),("socket","OUTLETS"),("plug","PLUGS"))):
    cx=X(0.18+0.32*i); card(im,(cx-X(0.15),Y(0.385),cx+X(0.15),Y(0.56)),fill=(34,44,86),outline=(90,110,170),r=30); d=ImageDraw.Draw(im)
    icon(d,n,cx,Y(0.45),200 if n=="strip" else 130); text(d,(cx,Y(0.53)),lab,32,fill=YEL)
STAT=P("stat387.jpg",im)
im=bga(IMG%4,srcy=0.42); d=ImageDraw.Draw(im)                                    # burns donut
chip(d,(X(0.5),Y(0.16)),"INJURIES, BY TYPE",40,bgc=RED)
cx,cy,r=X(0.5),Y(0.37),X(0.36)
d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=(60,70,110)); d.pieslice([cx-r,cy-r,cx+r,cy+r],-90,-90+360*0.483,fill=(255,90,40))
d.ellipse([cx-r*0.6,cy-r*0.6,cx+r*0.6,cy+r*0.6],fill=(22,30,66))
text(d,(cx,cy-Y(0.015)),"48.3%",120); text(d,(cx,cy+Y(0.045)),"BURNS",62,fill=ORG)
icon(d,"flame",X(0.87),Y(0.22),170)
BURN=P("burns.jpg",im)
im=bga(IMG%5,srcy=0.42); d=ImageDraw.Draw(im)                                    # compare: chained vs wall
for i,(ttl,col) in enumerate((("CHAINED",RED),("WALL OUTLET",GRN))):
    x0=X(0.03+0.49*i); card(im,(x0,Y(0.18),x0+X(0.45),Y(0.57)),fill=WHT); d=ImageDraw.Draw(im)
    chip(d,(x0+X(0.225),Y(0.18)),ttl,38,bgc=col)
cxL,cxR=X(0.255),X(0.745)
icon(d,"strip",cxL,Y(0.25),250); icon(d,"strip",cxL,Y(0.34),250,glow=True); icon(d,"heater",cxL,Y(0.46),170)
d.line([(cxL,Y(0.27)),(cxL,Y(0.32))],fill=INK,width=10*S); d.line([(cxL,Y(0.36)),(cxL,Y(0.415))],fill=INK,width=10*S)
icon(d,"socket",cxR,Y(0.27),200); icon(d,"heater",cxR,Y(0.46),170); d.line([(cxR,Y(0.32)),(cxR,Y(0.415))],fill=INK,width=10*S)
text(d,(cxL,Y(0.545)),"overload",40,fill=RED); text(d,(cxR,Y(0.545)),"heater alone",40,fill=(20,150,70))
CMP=P("compare.jpg",im)
im=bga(IMG%7,srcy=0.42); d=ImageDraw.Draw(im)                                    # wattage check
chip(d,(X(0.5),Y(0.16)),"BEFORE YOU PLUG IN",40,bgc=RED)
card(im,(X(0.04),Y(0.19),X(0.96),Y(0.56)),fill=WHT); d=ImageDraw.Draw(im)
icon(d,"heater",X(0.22),Y(0.32),250); text(d,(X(0.22),Y(0.45)),"HEATER",44,fill=INK); text(d,(X(0.22),Y(0.49)),"watts",38,fill=(120,120,130),bold=False)
le(d,X(0.45),Y(0.32),130)
icon(d,"strip",X(0.73),Y(0.33),380); text(d,(X(0.73),Y(0.45)),"STRIP RATING",44,fill=INK); text(d,(X(0.73),Y(0.49)),"on its label",38,fill=(120,120,130),bold=False)
WATT=P("watt.jpg",im)
# chips for art shots
SK=CH("c_sk.png","SOUTH KOREA",30,bgc=RED)
OCT=LB("c_oct.png",["\"OCTOPUS\"","= one outlet, too many plugs"],size=42,w=560)
OFF=LB("c_off.png",["LEAVING?","switch it OFF"],size=46,w=420,accent=GRN)
s=[
 dict(start=0.0,plate=e.plate(M[0],1.0,0.5,0.55,1.3,0.5,0.6),fx=[dict(kind="punch",at=0.0,amt=0.05)],
      widgets=[pop(*SK,0.25,0.5,0.14),pop(*OCT,Tw("N1","octopus"),0.5,0.47,rot=-2),dict(kind="sparkles",at=Tw("N1","octopus"),x=0.5,y=0.36,size=0.2,n=8)]),
 dict(start=T("N2"),plate=e.plate(CHAIN,1.0,0.5,0.4,1.06,0.5,0.4),
      widgets=[dict(kind="path",at=T("N2")+0.2,dur=0.5,pts=[[0.24,0.27],[0.30,0.27]],color="#FFD400",width=1.0),
               dict(kind="ripple",at=Tw("N2","strip"),x=0.47,y=0.27,size=0.2,n=2,gap=5,color="#FFD400"),
               dict(kind="path",at=Tw("N2","too"),dur=0.5,pts=[[0.47,0.33],[0.47,0.41]],color="#FFD400",width=1.0),
               dict(kind="path",at=Tw("N2","heater")-0.1,dur=0.5,pts=[[0.64,0.43],[0.72,0.43]],color="#FF8A28",width=1.0),
               dict(kind="heat",at=Tw("N2","heater"),x=0.82,y=0.43,w=0.3,h=0.14,strength=1.2)],
      fx=[dict(kind="punch",at=Tw("N2","heater"),amt=0.05,ox=0.8,oy=0.42)]),
 dict(start=T("N3"),plate=e.plate(STAT,1.0,0.5,0.35,1.05,0.5,0.35),
      widgets=[dict(kind="ripple",at=Tw("N3","three"),x=0.5,y=0.26,size=0.4,n=3,gap=5,color="#FF5A5A"),
               dict(kind="check",at=Tw("N3","power")+0.1,x=0.30,y=0.40,size=0.08),dict(kind="check",at=Tw("N3","outlet"),x=0.62,y=0.40,size=0.08),dict(kind="check",at=Tw("N3","plug"),x=0.94,y=0.40,size=0.08)],
      fx=[dict(kind="punch",at=Tw("N3","three"),amt=0.05,ox=0.5,oy=0.27)]),
 dict(start=T("N4"),plate=e.plate(BURN,1.0,0.5,0.35,1.06,0.5,0.35),
      widgets=[dict(kind="ripple",at=Tw("N4","burns"),x=0.5,y=0.37,size=0.45,n=3,gap=5,color="#FF8A28"),dict(kind="sparkles",at=Tw("N4","half"),x=0.87,y=0.22,size=0.16,n=6)],
      fx=[dict(kind="punch",at=Tw("N4","burns"),amt=0.06,ox=0.5,oy=0.35)]),
 dict(start=Tw("N4","burns")+0.4,pose="P01",hostX=0.5,floorY=0.95,hostH=0.55,beats=[dict(at=Tw("N4","burns")+0.45,pose="P10")],emotes=[dict(kind="sweat",at=Tw("N4","burns")+0.6)]),
 dict(start=T("N5"),plate=e.plate(CMP,1.1,0.3,0.36,1.14,0.3,0.36),
      widgets=[dict(kind="stampX",at=Tw("N5","another")+0.05,x=0.32,y=0.36,size=0.5,rot=-8)],fx=[dict(kind="shake",at=Tw("N5","another")+0.1,dur=0.3,amt=14)]),
 dict(start=T("N6"),plate=e.plate(CMP,1.0,0.5,0.37,1.04,0.5,0.37),
      widgets=[dict(kind="stampX",at=T("N6"),x=0.255,y=0.36,size=0.34,rot=-8),dict(kind="check",at=Tw("N6","wall"),x=0.90,y=0.22,size=0.14),
               dict(kind="ripple",at=Tw("N6","wall"),x=0.745,y=0.27,size=0.2,n=3,gap=5,color="#2BD46B"),dict(kind="sparkles",at=Tw("N6","alone"),x=0.745,y=0.46,size=0.16,n=7)]),
 dict(start=T("N7"),plate=e.plate(WATT,1.0,0.5,0.37,1.06,0.5,0.37),
      widgets=[dict(kind="ripple",at=Tw("N7","wattage"),x=0.22,y=0.32,size=0.2,n=2,gap=5,color="#FFD400"),dict(kind="ripple",at=Tw("N7","first"),x=0.73,y=0.33,size=0.24,n=2,gap=5,color="#FFD400"),
               dict(kind="check",at=Tw("N7","first")+0.2,x=0.45,y=0.42,size=0.11)]),
 dict(start=Tw("N7","and"),plate=e.plate(M[8],1.0,0.5,0.5,1.1,0.55,0.5),
      widgets=[pop(*OFF,Tw("N7","off"),0.5,0.24,rot=-2),dict(kind="shade",at=Tw("N7","off")+0.1,to=0.3,dur=0.3)]),
]
e.build_plan(s,bandaids=0)
if sys.argv[1]=="build": e.build(skip_video=len(sys.argv)>2)
