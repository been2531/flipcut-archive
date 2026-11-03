import sys; sys.path.insert(0,"/workspace/lean_main/next6/eng_test/remake")
from lib2 import *
from ig import *
e,P,CH,LB=setup("e5-oyster","ep.py"); T,Tw=e.T,e.Tw
OI="/workspace/next6/new3/img/oyster-raw/OY%d.png"; M=[e.asset(OI%i) for i in range(9)]
def snow(d,cx,cy,s,col=(150,210,255)):
    s*=S
    for k in range(3):
        a=k*math.pi/3; d.line([(cx-math.cos(a)*s/2,cy-math.sin(a)*s/2),(cx+math.cos(a)*s/2,cy+math.sin(a)*s/2)],fill=col,width=int(s*0.08))
im=bga(OI%4,srcy=0.45); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"ON THE PACK",40)
card(im,(X(0.08),Y(0.19),X(0.92),Y(0.55)),fill=(225,235,245),outline=(160,175,195)); d=ImageDraw.Draw(im)
for k,(x,y) in enumerate(((0.3,0.29),(0.52,0.27),(0.72,0.30),(0.4,0.36),(0.62,0.37))): icon(d,"oyster",X(x),Y(y),170)
d.rounded_rectangle([X(0.14),Y(0.42),X(0.86),Y(0.52)],radius=20*S,fill=RED); text(d,(X(0.5),Y(0.455)),"FOR COOKING",72); text(d,(X(0.5),Y(0.497)),"heat before eating",36,bold=False)
PACK=P("pack.jpg",im)
im=bga(OI%5,srcy=0.45); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"WHY IT MATTERS",40)
card(im,(X(0.04),Y(0.19),X(0.96),Y(0.36)),fill=WHT,r=30); d=ImageDraw.Draw(im)
d.rounded_rectangle([X(0.08),Y(0.245),X(0.40),Y(0.305)],radius=16*S,fill=RED); text(d,(X(0.24),Y(0.275)),"FOR COOKING",36)
arrow(d,(X(0.44),Y(0.275)),(X(0.56),Y(0.275)),col=INK,w=12,head=36); icon(d,"pot",X(0.70),Y(0.27),150); text(d,(X(0.86),Y(0.275)),"COOK IT",40,fill=(20,150,70))
card(im,(X(0.04),Y(0.38),X(0.96),Y(0.55)),fill=(30,40,80),outline=(90,110,170),r=30); d=ImageDraw.Draw(im)
icon(d,"virus",X(0.2),Y(0.465),170); text(d,(X(0.36),Y(0.445)),"NOROVIRUS",64,fill=(140,230,110),anchor="lm"); text(d,(X(0.36),Y(0.495)),"vomiting · diarrhea",38,anchor="lm",bold=False)
WHY=P("why.jpg",im)
im=bga(OI%2,srcy=0.45); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"SOUTH KOREA · MFDS",40)
card(im,(X(0.04),Y(0.19),X(0.96),Y(0.55)),fill=WHT); d=ImageDraw.Draw(im)
text(d,(X(0.5),Y(0.235)),"FOOD-BORNE NOROVIRUS",46,fill=INK)
icon(d,"oyster",X(0.3),Y(0.35),280); arrow(d,(X(0.5),Y(0.35)),(X(0.62),Y(0.35)),col=RED,w=14,head=40); icon(d,"virus",X(0.76),Y(0.35),200)
chip(d,(X(0.5),Y(0.46)),"MAIN SOURCE: RAW SHELLFISH",40,bgc=RED)
text(d,(X(0.5),Y(0.515)),"like raw oysters",40,fill=(100,100,110),bold=False)
SRC_=P("source.jpg",im)
im=bga(OI%0,srcy=0.45); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"WHY WINTER",40)
for i,ttl in enumerate(("SURVIVES COLD","OUTBREAKS")):
    x0=X(0.04+0.48*i); card(im,(x0,Y(0.19),x0+X(0.44),Y(0.55)),fill=WHT); d=ImageDraw.Draw(im); chip(d,(x0+X(0.22),Y(0.19)),ttl,32,bgc=(70,130,220) if i==0 else RED)
snow(d,X(0.26),Y(0.33),240); text(d,(X(0.26),Y(0.47)),"low temps",40,fill=INK,bold=False)
cx,cy,r=X(0.74),Y(0.33),X(0.16)
d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=(215,218,228)); d.pieslice([cx-r,cy-r,cx+r,cy+r],-90,-90+360*0.49,fill=RED); d.ellipse([cx-r*0.58,cy-r*0.58,cx+r*0.58,cy+r*0.58],fill=WHT)
text(d,(cx,cy),"49%",64,fill=RED); text(d,(cx,Y(0.47)),"DEC – FEB",44,fill=INK); text(d,(cx,Y(0.51)),"2019–2023",34,fill=(110,110,120),bold=False)
WIN=P("winter.jpg",im)
im=bga(OI%5,srcy=0.45); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"OYSTERS FOR COOKING",40,bgc=GRN)
card(im,(X(0.04),Y(0.19),X(0.96),Y(0.55)),fill=WHT); d=ImageDraw.Draw(im)
icon(d,"therm",X(0.18),Y(0.31),220); text(d,(X(0.33),Y(0.29)),"85°C",150,fill=RED,anchor="lm"); text(d,(X(0.34),Y(0.355)),"at the center",42,fill=INK,anchor="lm",bold=False)
d.line([(X(0.08),Y(0.395)),(X(0.92),Y(0.395))],fill=(220,220,228),width=3*S)
icon(d,"clock",X(0.18),Y(0.47),150); text(d,(X(0.33),Y(0.46)),"1 MIN+",110,fill=INK,anchor="lm")
HEAT=P("heat85.jpg",im)
im=bga(OI%7,srcy=0.45); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"THEN WASH UP",40,bgc=GRN)
card(im,(X(0.04),Y(0.19),X(0.96),Y(0.55)),fill=WHT); d=ImageDraw.Draw(im)
icon(d,"hand",X(0.22),Y(0.33),260); icon(d,"drop",X(0.32),Y(0.24),70); icon(d,"drop",X(0.12),Y(0.25),55)
text(d,(X(0.66),Y(0.31)),"30 SEC",130,fill=(40,140,230)); text(d,(X(0.66),Y(0.37)),"or longer",42,fill=INK,bold=False)
icon(d,"bottle",X(0.2),Y(0.47),150,col=(170,230,190),lab="SOAP"); text(d,(X(0.62),Y(0.47)),"soap + running water",42,fill=INK)
HAND=P("hands.jpg",im)
SK=CH("c_sk.png","SOUTH KOREA",30)
LBL=LB("c_label.png",["CHECK THE LABEL","before you eat it raw"],size=46,w=520,accent=RED)
s=[
 dict(start=0.0,plate=e.plate(M[4],1.0,0.5,0.5,1.22,0.5,0.45),fx=[dict(kind="punch",at=0.0,amt=0.05)],widgets=[pop(*SK,0.2,0.5,0.14),dict(kind="ripple",at=1.0,x=0.5,y=0.45,size=0.2,n=2,gap=6,color="#FAEC8C")]),
 dict(start=Tw("N1","pack")-0.1,plate=e.plate(PACK,1.0,0.5,0.4,1.05,0.5,0.42),
      widgets=[dict(kind="ripple",at=Tw("N1","for"),x=0.5,y=0.47,size=0.4,n=3,gap=5,color="#FF5A5A"),dict(kind="sparkles",at=Tw("N1","cooking"),x=0.84,y=0.43,size=0.12,n=6)],
      fx=[dict(kind="punch",at=Tw("N1","for"),amt=0.05,ox=0.5,oy=0.47)]),
 dict(start=T("N2"),plate=e.plate(WHY,1.0,0.5,0.4,1.04,0.5,0.4),
      widgets=[dict(kind="check",at=Tw("N2","cook"),x=0.86,y=0.22,size=0.09),dict(kind="ripple",at=Tw("N2","norovirus"),x=0.2,y=0.465,size=0.2,n=3,gap=5,color="#8CE66E")],
      fx=[dict(kind="shake",at=Tw("N2","norovirus"),dur=0.3,amt=10)]),
 dict(start=T("N3"),plate=e.plate(SRC_,1.0,0.5,0.4,1.04,0.5,0.4),
      widgets=[dict(kind="ripple",at=Tw("N3","shellfish"),x=0.3,y=0.35,size=0.25,n=2,gap=5,color="#FFD400"),dict(kind="ripple",at=Tw("N3","main"),x=0.5,y=0.46,size=0.35,n=2,gap=5,color="#FF5A5A")],
      fx=[dict(kind="punch",at=Tw("N3","main"),amt=0.05,ox=0.5,oy=0.46)]),
 dict(start=T("N4"),plate=e.plate(WIN,1.0,0.5,0.4,1.04,0.5,0.4),
      widgets=[dict(kind="check",at=Tw("N4","cold"),x=0.4,y=0.22,size=0.08),dict(kind="sparkles",at=Tw("N4","survives"),x=0.26,y=0.33,size=0.16,n=7),
               dict(kind="ripple",at=Tw("N4","half"),x=0.74,y=0.33,size=0.3,n=3,gap=5,color="#FF5A5A")]),
 dict(start=Tw("N4","winter")+0.4,pose="P01",hostX=0.5,floorY=0.95,hostH=0.55,beats=[dict(at=Tw("N4","winter")+0.45,pose="P02",hostH=0.58)],emotes=[dict(kind="bang",at=Tw("N4","winter")+0.5)]),
 dict(start=T("N5"),plate=e.plate(HEAT,1.0,0.5,0.4,1.04,0.5,0.4),
      widgets=[dict(kind="heat",at=T("N5"),x=0.18,y=0.31,w=0.2,h=0.12,strength=1.0),dict(kind="ripple",at=Tw("N5","eightyfive"),x=0.5,y=0.29,size=0.35,n=3,gap=5,color="#FF5A5A"),
               dict(kind="check",at=Tw("N5","one"),x=0.88,y=0.46,size=0.09),dict(kind="ripple",at=Tw("N5","one"),x=0.18,y=0.47,size=0.15,n=2,gap=5,color="#FFD400")]),
 dict(start=T("N6"),plate=e.plate(HAND,1.0,0.5,0.4,1.04,0.5,0.4),
      widgets=[dict(kind="sparkles",at=Tw("N6","wash"),x=0.22,y=0.33,size=0.18,n=8),dict(kind="ripple",at=Tw("N6","thirty"),x=0.66,y=0.31,size=0.35,n=3,gap=5,color="#5AB4FF"),dict(kind="check",at=Tw("N6","soap"),x=0.88,y=0.47,size=0.08)]),
 dict(start=T("N7"),plate=e.plate(M[4],1.1,0.5,0.5,1.25,0.5,0.45),widgets=[pop(*LBL,Tw("N7","label"),0.5,0.2,rot=-2),dict(kind="sparkles",at=Tw("N7","label"),x=0.5,y=0.45,size=0.18,n=8)]),
 dict(start=Tw("N7","raw")+0.15,pose="P01",hostX=0.5,floorY=0.95,hostH=0.55,beats=[dict(at=Tw("N7","raw")+0.2,pose="P03")],emotes=[dict(kind="spark",at=Tw("N7","raw")+0.3)]),
]
e.build_plan(s,bandaids=1)
if sys.argv[1]=="build": e.build(); finish(e,None)
