import sys; sys.path.insert(0,"/workspace/lean_main/next6/eng_test/remake")
from lib2 import *
from ig import *
e,P,CH,LB=setup("e3-humid","ep.py"); T,Tw=e.T,e.Tw
HI="/workspace/next6/new3/img/humid-mist/HU%d.png"; M=[e.asset(HI%i) for i in range(9)]
im=bga(HI%0,srcy=0.45); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"NEVER DO THIS",40)
card(im,(X(0.06),Y(0.19),X(0.94),Y(0.55)),fill=WHT); d=ImageDraw.Draw(im)
icon(d,"bottle",X(0.24),Y(0.33),260,col=(150,220,255),lab="!"); text(d,(X(0.24),Y(0.49)),"DISINFECTANT",42,fill=INK)
arrow(d,(X(0.42),Y(0.34)),(X(0.58),Y(0.34)),col=RED,w=16,head=50)
icon(d,"humid",X(0.76),Y(0.36),260); text(d,(X(0.76),Y(0.49)),"HUMIDIFIER",42,fill=INK)
NEV=P("never.jpg",im)
im=bga(HI%1,srcy=0.45); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"SOUTH KOREA · NOV 2011",40)
card(im,(X(0.06),Y(0.19),X(0.94),Y(0.55)),fill=(30,40,80),outline=(90,110,170)); d=ImageDraw.Draw(im)
icon(d,"cal",X(0.22),Y(0.285),230,top="NOV 2011",num="4")
text(d,(X(0.40),Y(0.25)),"HEALTH MINISTRY",44,anchor="lm",fill=WHT); text(d,(X(0.40),Y(0.285)),"+ KCDC (now KDCA)",36,anchor="lm",fill=(190,200,230),bold=False)
chip(d,(X(0.62),Y(0.33)),"STOP USING IT",40,bgc=RED)
d.line([(X(0.1),Y(0.38)),(X(0.9),Y(0.38))],fill=(90,110,170),width=3*S)
icon(d,"lungs",X(0.25),Y(0.465),190); text(d,(X(0.38),Y(0.44)),"unexplained",40,anchor="lm",bold=False,fill=(200,210,240)); text(d,(X(0.38),Y(0.485)),"LUNG INJURIES",52,anchor="lm",fill=(255,130,140))
text(d,(X(0.86),Y(0.46)),"?",120,fill=YEL)
WARN=P("warn2011.jpg",im)
def sched(hl,art):
    im=bga(HI%art,srcy=0.45); d=ImageDraw.Draw(im)
    chip(d,(X(0.5),Y(0.16)),"CLEANING RULES",40,bgc=GRN)
    rows=(("drop","EVERY DAY","change the water"),("sponge","EVERY 2 DAYS","wipe the tank, soft sponge"),("bottle","EVERY WEEK","neutral detergent · rinse 3×+"))
    for i,(ic,t1,t2) in enumerate(rows):
        y0=Y(0.19+0.123*i); on=i<=hl
        card(im,(X(0.05),y0,X(0.95),y0+Y(0.108)),fill=WHT if on else (190,195,210),outline=YEL if i==hl else None,width=8,r=30); d=ImageDraw.Draw(im)
        icon(d,ic,X(0.16),y0+Y(0.054),130,**({"lab":"pH 7","col":(170,230,190)} if ic=="bottle" else {}))
        text(d,(X(0.28),y0+Y(0.036)),t1,52,fill=RED if i==hl else INK,anchor="lm"); text(d,(X(0.28),y0+Y(0.076)),t2,36,fill=(90,90,100),anchor="lm",bold=False,maxw=600)
    return P(f"sched{hl}.jpg",im)
SC=[sched(i,a) for i,a in ((0,2),(1,4),(2,5))]
im=bga(HI%6,srcy=0.45); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"DON'T USE",40)
for i,(t,col,lab) in enumerate((("BLEACH",(240,240,200),"Cl"),("SOAP",(255,200,230),"SOAP"))):
    x0=X(0.04+0.48*i); card(im,(x0,Y(0.19),x0+X(0.44),Y(0.55)),fill=WHT); d=ImageDraw.Draw(im)
    icon(d,"bottle",x0+X(0.22),Y(0.34),250,col=col,lab=lab); text(d,(x0+X(0.22),Y(0.50)),t,52,fill=RED)
NO=P("nobleach.jpg",im)
SK=CH("c_sk.png","SOUTH KOREA",30)
DRY=LB("c_dry.png",["NOT USING IT?","empty it, keep it dry"],size=46,w=470,accent=GRN)
s=[
 dict(start=0.0,plate=e.plate(M[7],1.0,0.5,0.5,1.22,0.5,0.5),fx=[dict(kind="punch",at=0.0,amt=0.05)],widgets=[pop(*SK,0.2,0.5,0.14)]),
 dict(start=Tw("N1","disinfectant")-0.05,plate=e.plate(NEV,1.0,0.5,0.4,1.05,0.5,0.4),
      widgets=[dict(kind="stampX",at=Tw("N1","humidifier"),x=0.5,y=0.36,size=0.55,rot=-8)],fx=[dict(kind="shake",at=Tw("N1","humidifier")+0.05,dur=0.3,amt=14)]),
 dict(start=T("N2"),plate=e.plate(WARN,1.0,0.5,0.4,1.04,0.5,0.4),
      widgets=[dict(kind="ripple",at=Tw("N2","twenty"),x=0.22,y=0.285,size=0.22,n=2,gap=5,color="#FFD400"),dict(kind="ripple",at=Tw("N2","stop"),x=0.62,y=0.33,size=0.25,n=2,gap=5,color="#FF5A5A"),
               dict(kind="ripple",at=Tw("N2","lung"),x=0.25,y=0.465,size=0.25,n=3,gap=5,color="#FF8A8A")],
      fx=[dict(kind="punch",at=Tw("N2","stop"),amt=0.05,ox=0.62,oy=0.33)]),
 dict(start=Tw("N2","injuries")+0.45,pose="P01",hostX=0.5,floorY=0.95,hostH=0.55,beats=[dict(at=Tw("N2","injuries")+0.5,pose="P10")],emotes=[dict(kind="sweat",at=Tw("N2","injuries")+0.6)]),
 dict(start=T("N3"),plate=e.plate(SC[0],1.0,0.5,0.4,1.04,0.5,0.4),
      widgets=[dict(kind="check",at=Tw("N3","every"),x=0.88,y=0.245,size=0.09),dict(kind="ripple",at=Tw("N3","change"),x=0.16,y=0.244,size=0.15,n=2,gap=5,color="#5AB4FF"),
               dict(kind="sparkles",at=Tw("N3","even"),x=0.16,y=0.244,size=0.12,n=6)]),
 dict(start=T("N4"),plate=e.plate(SC[1],1.0,0.5,0.4,1.04,0.5,0.4),
      widgets=[dict(kind="check",at=T("N4"),x=0.88,y=0.245,size=0.09),dict(kind="check",at=Tw("N4","wipe"),x=0.88,y=0.367,size=0.09),dict(kind="sparkles",at=Tw("N4","soft"),x=0.16,y=0.367,size=0.12,n=6)]),
 dict(start=T("N5"),plate=e.plate(SC[2],1.0,0.5,0.4,1.04,0.5,0.4),
      widgets=[dict(kind="check",at=T("N5"),x=0.88,y=0.245,size=0.09),dict(kind="check",at=T("N5"),x=0.88,y=0.367,size=0.09),dict(kind="check",at=Tw("N5","neutral"),x=0.88,y=0.49,size=0.09),
               dict(kind="ripple",at=Tw("N5","three"),x=0.5,y=0.49,size=0.3,n=2,gap=5,color="#FFD400")]),
 dict(start=T("N6"),plate=e.plate(NO,1.0,0.5,0.4,1.04,0.5,0.4),
      widgets=[dict(kind="stampX",at=Tw("N6","bleach"),x=0.26,y=0.36,size=0.36,rot=-8),dict(kind="stampX",at=Tw("N6","soap"),x=0.74,y=0.36,size=0.36,rot=6)],
      fx=[dict(kind="shake",at=Tw("N6","bleach")+0.05,dur=0.25,amt=12),dict(kind="shake",at=Tw("N6","soap")+0.05,dur=0.25,amt=12)]),
 dict(start=T("N7"),plate=e.plate(M[8],1.0,0.5,0.5,1.1,0.5,0.5),widgets=[pop(*DRY,Tw("N7","keep"),0.5,0.2,rot=-2),dict(kind="sparkles",at=Tw("N7","dry"),x=0.5,y=0.42,size=0.18,n=8)]),
 dict(start=Tw("N7","dry")+0.3,pose="P01",hostX=0.5,floorY=0.95,hostH=0.55,beats=[dict(at=Tw("N7","dry")+0.35,pose="P03")],emotes=[dict(kind="spark",at=Tw("N7","dry")+0.45)]),
]
e.build_plan(s,bandaids=0)
if sys.argv[1]=="build": e.build(); finish(e,None)
