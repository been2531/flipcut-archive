import sys; sys.path.insert(0,"/workspace/lean_main/next6/eng_test/remake")
from lib2 import *
from ig import *
e,P,CH,LB=setup("e2-flu","ep.py"); T,Tw=e.T,e.Tw
SRCF=["s0","s1","n2","s2","s3","n5","s4","s6","s5","n9"]
FI=[f"/workspace/next6/improve/fluimg/flu-{n}.png" for n in SRCF]
M=[e.asset(FI[i],f"f{i}.jpg") for i in range(10)]
# plates
im=bga(FI[3],srcy=0.45); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"SOUTH KOREA · KDCA",40)
card(im,(X(0.08),Y(0.19),X(0.92),Y(0.55)),fill=WHT); d=ImageDraw.Draw(im)
icon(d,"cal",X(0.5),Y(0.32),330,top="SEPTEMBER",num="11")
text(d,(X(0.5),Y(0.455)),"FLU SEASON DECLARED",54,fill=RED); text(d,(X(0.5),Y(0.505)),"2026 influenza advisory",40,fill=(110,110,120),bold=False)
icon(d,"virus",X(0.18),Y(0.24),120); icon(d,"virus",X(0.84),Y(0.40),90)
CAL=P("cal.jpg",im)
im=bga(FI[2],srcy=0.45); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"DURING FLU SEASON",40)
card(im,(X(0.08),Y(0.19),X(0.92),Y(0.55)),fill=(30,40,80),outline=(90,110,170)); d=ImageDraw.Draw(im)
d.rounded_rectangle([X(0.25),Y(0.25),X(0.75),Y(0.37)],radius=Y(0.06),fill=GRN); d.ellipse([X(0.53),Y(0.258),X(0.73),Y(0.362)],fill=WHT)
text(d,(X(0.38),Y(0.31)),"ON",70)
text(d,(X(0.5),Y(0.44)),"SPECIAL RULE",80,fill=YEL); text(d,(X(0.5),Y(0.505)),"for high-risk patients",44,fill=WHT,bold=False)
RULE=P("rule.jpg",im)
im=bga(FI[5],srcy=0.45); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"THE SPECIAL RULE",40)
for i,(ic,t1,t2,col) in enumerate((("person","HIGH-RISK","patient",YEL),("pill","FLU","antivirals",(80,170,255)),("shield","COVERED","national health insurance",GRN))):
    y0=Y(0.19+0.125*i); card(im,(X(0.06),y0,X(0.94),y0+Y(0.105)),fill=WHT,r=30); d=ImageDraw.Draw(im)
    icon(d,ic,X(0.17),y0+Y(0.0525),150,**({"col":(255,170,40)} if ic=="person" else {})); text(d,(X(0.30),y0+Y(0.035)),t1,56,fill=INK,anchor="lm"); text(d,(X(0.30),y0+Y(0.075)),t2,36,fill=(110,110,120),anchor="lm",bold=False)
    if i<2: arrow(d,(X(0.17),y0+Y(0.102)),(X(0.17),y0+Y(0.128)),col=YEL,w=12,head=30)
COV=P("cover.jpg",im)
im=bga(FI[1],srcy=0.45); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"WHAT IT'S BASED ON",40)
for i,(ttl,col,ic) in enumerate((("WAIT FOR A TEST",RED,"clock"),("SUSPECTED SYMPTOMS",GRN,"therm"))):
    x0=X(0.03+0.49*i); card(im,(x0,Y(0.19),x0+X(0.45),Y(0.55)),fill=WHT); d=ImageDraw.Draw(im)
    chip(d,(x0+X(0.225),Y(0.19)),ttl,30,bgc=col); icon(d,ic,x0+X(0.225),Y(0.36),230)
text(d,(X(0.255),Y(0.51)),"not required",40,fill=RED); text(d,(X(0.745),Y(0.51)),"enough",40,fill=(20,150,70))
SYM=P("symptoms.jpg",im)
im=bga(FI[7],srcy=0.45); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"WHO IS HIGH-RISK",40)
for i,(ic,t) in enumerate((("person","KIDS"),("person","PREGNANT WOMEN"),("person","65 AND OLDER"),("pill","CHRONIC ILLNESS"))):
    cx=X(0.27+0.46*(i%2)); y0=Y(0.19+0.18*(i//2)); card(im,(cx-X(0.22),y0,cx+X(0.22),y0+Y(0.16)),fill=WHT,r=30); d=ImageDraw.Draw(im)
    s_=110 if i==0 else 150; icon(d,ic,cx,y0+Y(0.06),s_,**({} if ic!="person" else {"col":[YEL,(255,150,190),(160,200,255)][i] if i<3 else WHT}))
    if i==1: d.ellipse([cx+X(0.0),y0+Y(0.06),cx+X(0.06),y0+Y(0.095)],fill=(255,150,190))
    text(d,(cx,y0+Y(0.135)),t,40,fill=INK,maxw=420)
WHO=P("who.jpg",im)
im=bga(FI[8],srcy=0.45); d=ImageDraw.Draw(im)
chip(d,(X(0.5),Y(0.16)),"SUSPECTED FLU =",40)
card(im,(X(0.06),Y(0.19),X(0.94),Y(0.34)),fill=WHT,r=30); d=ImageDraw.Draw(im)
icon(d,"therm",X(0.2),Y(0.265),190); text(d,(X(0.58),Y(0.25)),"38°C+",120,fill=RED); text(d,(X(0.58),Y(0.31)),"FEVER",44,fill=INK)
text(d,(X(0.5),Y(0.375)),"+",100,fill=YEL)
for i,(t,col) in enumerate((("COUGH",(80,170,255)),("SORE THROAT",(255,120,130)))):
    x0=X(0.05+0.51*i); card(im,(x0,Y(0.41),x0+X(0.39),Y(0.54)),fill=WHT,r=30); d=ImageDraw.Draw(im)
    icon(d,"person",x0+X(0.08),Y(0.475),120,col=col); text(d,(x0+X(0.235),Y(0.475)),t,44,fill=INK,maxw=230)
text(d,(X(0.5),Y(0.475)),"OR",44,fill=YEL)
ILI=P("ili.jpg",im)
SK=CH("c_sk.png","SOUTH KOREA",30)
DOC=LB("c_doc.png",["SEE A DOCTOR EARLY","the doctor still decides"],size=44,w=560,accent=GRN)
s=[
 dict(start=0.0,plate=e.plate(M[0],1.0,0.5,0.5,1.2,0.45,0.45),fx=[dict(kind="punch",at=0.0,amt=0.05)],
      widgets=[pop(*SK,0.2,0.5,0.14),dict(kind="heat",at=0.0,x=0.3,y=0.5,w=0.45,h=0.4,strength=1.0)]),
 dict(start=Tw("N1","flu"),plate=e.plate(CAL,1.0,0.5,0.4,1.05,0.5,0.4),
      widgets=[dict(kind="ripple",at=Tw("N1","september"),x=0.5,y=0.32,size=0.35,n=3,gap=5,color="#FF5A5A"),dict(kind="sparkles",at=Tw("N1","eleventh"),x=0.5,y=0.32,size=0.2,n=8)],
      fx=[dict(kind="punch",at=Tw("N1","september"),amt=0.05,ox=0.5,oy=0.32)]),
 dict(start=T("N2"),plate=e.plate(RULE,1.0,0.5,0.4,1.05,0.5,0.4),
      widgets=[dict(kind="ripple",at=Tw("N2","switches"),x=0.63,y=0.31,size=0.2,n=2,gap=5,color="#2BD46B"),dict(kind="sparkles",at=Tw("N2","special"),x=0.5,y=0.44,size=0.22,n=8)],
      fx=[dict(kind="punch",at=Tw("N2","switches"),amt=0.05,ox=0.63,oy=0.31)]),
 dict(start=T("N3"),plate=e.plate(COV,1.0,0.5,0.4,1.04,0.5,0.4),
      widgets=[dict(kind="check",at=T("N3")+0.2,x=0.88,y=0.24,size=0.08),dict(kind="check",at=Tw("N3","antivirals"),x=0.88,y=0.365,size=0.08),
               dict(kind="check",at=Tw("N3","covered"),x=0.88,y=0.49,size=0.08),dict(kind="sparkles",at=Tw("N3","national"),x=0.17,y=0.49,size=0.14,n=7)]),
 dict(start=T("N4"),plate=e.plate(SYM,1.0,0.5,0.4,1.04,0.5,0.4),
      widgets=[dict(kind="stampX",at=Tw("N4","on"),x=0.255,y=0.36,size=0.36,rot=-8),dict(kind="check",at=Tw("N4","suspected"),x=0.88,y=0.24,size=0.12),
               dict(kind="ripple",at=Tw("N4","symptoms"),x=0.745,y=0.36,size=0.2,n=3,gap=5,color="#2BD46B")]),
 dict(start=Tw("N4","alone")+0.2,pose="P01",hostX=0.5,floorY=0.95,hostH=0.55,beats=[dict(at=Tw("N4","alone")+0.25,pose="P02",hostH=0.58)],emotes=[dict(kind="bang",at=Tw("N4","alone")+0.3)]),
 dict(start=T("N5"),plate=e.plate(WHO,1.0,0.5,0.4,1.04,0.5,0.4),
      widgets=[dict(kind="check",at=Tw("N5","kids"),x=0.44,y=0.21,size=0.08),dict(kind="check",at=Tw("N5","pregnant"),x=0.90,y=0.21,size=0.08),
               dict(kind="check",at=Tw("N5","sixtyfive"),x=0.44,y=0.39,size=0.08),dict(kind="check",at=Tw("N5","chronic"),x=0.90,y=0.39,size=0.08)]),
 dict(start=T("N6"),plate=e.plate(ILI,1.0,0.5,0.4,1.04,0.5,0.4),
      widgets=[dict(kind="ripple",at=Tw("N6","thirtyeight"),x=0.58,y=0.25,size=0.3,n=3,gap=5,color="#FF5A5A"),dict(kind="heat",at=Tw("N6","fever"),x=0.2,y=0.26,w=0.25,h=0.12,strength=1.0),
               dict(kind="check",at=Tw("N6","cough"),x=0.40,y=0.42,size=0.07),dict(kind="check",at=Tw("N6","sore"),x=0.90,y=0.42,size=0.07)]),
 dict(start=T("N7"),plate=e.plate(M[9],1.0,0.5,0.5,1.12,0.5,0.45),widgets=[pop(*DOC,Tw("N7","see"),0.5,0.2,rot=-2),dict(kind="check",at=Tw("N7","early")-0.1,x=0.82,y=0.16,size=0.1)]),
 dict(start=Tw("N7","early")+0.15,pose="P01",hostX=0.5,floorY=0.95,hostH=0.55,beats=[dict(at=Tw("N7","early")+0.2,pose="P03")],emotes=[dict(kind="spark",at=Tw("N7","early")+0.3)]),
]
e.build_plan(s,bandaids=0)
if sys.argv[1]=="build": e.build(); finish(e,None)
